import random
import socket
import threading
import unittest
from unittest import mock

from common.protocol import Conexao
from server.battle import (BattleEngine, Equipe, PokemonEmCampo,
                           multiplicador_tipo)
from server.pokedex import Golpe, PokemonBase, carregar_pokedex
from server.session import SessaoJogo


class RngFixo:
    def __init__(self, valor=0.0):
        self.valor = valor
    def uniform(self, a, b):
        return self.valor
    def randrange(self, n):
        return 0


def mon(nome, tipo, hp=100, golpes=None):
    golpes = golpes or [Golpe("A", 20, 100), Golpe("B", 30, 50), Golpe("C", 10, 100), Golpe("D", 100, 100)]
    return PokemonEmCampo(PokemonBase(1, nome, tipo, hp, golpes))


def engine(j, c, rng=None, pocoes=2):
    return BattleEngine(Equipe("Ash", j, pocoes), Equipe("CPU", c, 0), rng or RngFixo())


class TestTipos(unittest.TestCase):
    def test_ciclo(self):
        self.assertEqual(multiplicador_tipo("FOGO", "PLANTA"), 1.5)
        self.assertEqual(multiplicador_tipo("PLANTA", "AGUA"), 1.5)
        self.assertEqual(multiplicador_tipo("AGUA", "FOGO"), 1.5)
        self.assertEqual(multiplicador_tipo("PLANTA", "FOGO"), 0.5)
        self.assertEqual(multiplicador_tipo("FOGO", "AGUA"), 0.5)
        self.assertEqual(multiplicador_tipo("FOGO", "FOGO"), 1.0)
        self.assertEqual(multiplicador_tipo("NORMAL", "FOGO"), 1.0)
        self.assertEqual(multiplicador_tipo("FOGO", "NORMAL"), 1.0)


class TestTurno(unittest.TestCase):
    def test_ataque_e_contra_ataque(self):
        e = engine([mon("A", "NORMAL")], [mon("B", "NORMAL")])
        r = e.executar_turno({"acao": "ATACAR", "golpe": 1})
        self.assertEqual([x["evento"] for x in r["eventos"]], ["ATAQUE", "ATAQUE"])
        self.assertEqual(e.cpu.ativo.hp, 80)
        self.assertEqual(e.jogador.ativo.hp, 80)
        self.assertEqual(r["turno"], 1)

    def test_vantagem_elemental_no_dano(self):
        e = engine([mon("A", "FOGO")], [mon("B", "PLANTA")])
        r = e.executar_turno({"acao": "ATACAR", "golpe": 1})
        self.assertEqual(r["eventos"][0]["dano"], 30)
        self.assertEqual(r["eventos"][0]["multiplicador"], 1.5)
        self.assertEqual(r["eventos"][1]["multiplicador"], 0.5)

    def test_erro_de_precisao(self):
        e = engine([mon("A", "NORMAL")], [mon("B", "NORMAL")], RngFixo(60))
        r = e.executar_turno({"acao": "ATACAR", "golpe": 2})
        self.assertEqual(r["eventos"][0]["evento"], "ERROU")
        self.assertEqual(e.cpu.ativo.hp, 100)

    def test_nocaute_cpu_troca_auto_e_cpu_nao_ataca(self):
        e = engine([mon("A", "NORMAL")], [mon("B", "NORMAL", 50), mon("C", "NORMAL")])
        r = e.executar_turno({"acao": "ATACAR", "golpe": 4})
        tipos = [x["evento"] for x in r["eventos"]]
        self.assertEqual(tipos, ["ATAQUE", "NOCAUTE", "TROCA_AUTOMATICA"])
        self.assertEqual(e.cpu.ativo.nome, "C")
        self.assertEqual(e.jogador.ativo.hp, 100)
        self.assertFalse(e.fim)

    def test_dano_nao_passa_do_hp(self):
        e = engine([mon("A", "NORMAL")], [mon("B", "NORMAL", 5), mon("C", "NORMAL")])
        r = e.executar_turno({"acao": "ATACAR", "golpe": 4})
        self.assertEqual(r["eventos"][0]["dano"], 5)
        self.assertEqual(r["eventos"][0]["alvo_hp"], 0)

    def test_vitoria(self):
        e = engine([mon("A", "NORMAL")], [mon("B", "NORMAL", 10)])
        r = e.executar_turno({"acao": "ATACAR", "golpe": 4})
        self.assertTrue(e.fim)
        self.assertEqual(e.resultado, "[VITORIA]")
        self.assertEqual(r["eventos"][-1]["evento"], "NOCAUTE")

    def test_derrota(self):
        e = engine([mon("A", "NORMAL", 10)], [mon("B", "NORMAL")], RngFixo(0))
        e._escolher_golpe_cpu = lambda a, b, rng: 3
        e.executar_turno({"acao": "ATACAR", "golpe": 1})
        self.assertEqual(e.resultado, "[DERROTA]")

    def test_nocaute_jogador_exige_troca_forcada(self):
        e = engine([mon("A", "NORMAL", 10), mon("A2", "NORMAL")], [mon("B", "NORMAL")])
        e._escolher_golpe_cpu = lambda a, b, rng: 3
        e.executar_turno({"acao": "ATACAR", "golpe": 1})
        self.assertTrue(e.precisa_trocar)
        ok, _ = e.validar_acao({"acao": "ATACAR", "golpe": 1})
        self.assertFalse(ok)
        hp_cpu = e.cpu.ativo.hp
        r = e.trocar_forcado(1)
        self.assertEqual(r["eventos"][0]["forcada"], True)
        self.assertEqual(e.cpu.ativo.hp, hp_cpu)
        self.assertEqual(r["turno"], 1)
        self.assertFalse(e.precisa_trocar)

    def test_forcada_nao_aceita_morto(self):
        e = engine([mon("A", "NORMAL", 10), mon("A2", "NORMAL", 0), mon("A3", "NORMAL")], [mon("B", "NORMAL")])
        e._escolher_golpe_cpu = lambda a, b, rng: 3
        e.executar_turno({"acao": "ATACAR", "golpe": 1})
        self.assertFalse(e.validar_acao({"acao": "TROCAR", "indice": 1})[0])
        self.assertFalse(e.validar_acao({"acao": "TROCAR", "indice": 0})[0])
        self.assertTrue(e.validar_acao({"acao": "TROCAR", "indice": 2})[0])


class TestTrocaEPocao(unittest.TestCase):
    def test_trocar_perde_ataque_e_cpu_ataca_novo(self):
        e = engine([mon("A", "NORMAL"), mon("A2", "NORMAL")], [mon("B", "NORMAL")])
        r = e.executar_turno({"acao": "TROCAR", "indice": 1})
        self.assertEqual(r["eventos"][0]["evento"], "TROCA")
        self.assertEqual(e.cpu.ativo.hp, 100)
        self.assertEqual(e.jogador.pokemons[1].hp, 80)
        self.assertEqual(e.jogador.pokemons[0].hp, 100)

    def test_trocas_invalidas(self):
        e = engine([mon("A", "NORMAL"), mon("A2", "NORMAL", 0)], [mon("B", "NORMAL")])
        for acao in ({"acao": "TROCAR", "indice": 0}, {"acao": "TROCAR", "indice": 1},
                     {"acao": "TROCAR", "indice": 5}, {"acao": "TROCAR", "indice": "1"},
                     {"acao": "TROCAR"}):
            self.assertFalse(e.validar_acao(acao)[0], acao)

    def test_pocao_cura_35_e_limita_usos(self):
        e = engine([mon("A", "NORMAL", 100)], [mon("B", "NORMAL")])
        e.jogador.ativo.hp = 40
        self.assertTrue(e.validar_acao({"acao": "POCAO"})[0])
        r = e.executar_turno({"acao": "POCAO"})
        self.assertEqual(r["eventos"][0]["cura"], 35)
        self.assertEqual(e.jogador.pocoes, 1)
        self.assertEqual(e.jogador.ativo.hp, 75 - 20)
        e.executar_turno({"acao": "POCAO"})
        self.assertEqual(e.jogador.pocoes, 0)
        self.assertFalse(e.validar_acao({"acao": "POCAO"})[0])

    def test_pocao_nao_passa_do_maximo_e_hp_cheio(self):
        e = engine([mon("A", "NORMAL", 100)], [mon("B", "NORMAL")])
        self.assertFalse(e.validar_acao({"acao": "POCAO"})[0])
        e.jogador.ativo.hp = 90
        r = e.executar_turno({"acao": "POCAO"})
        self.assertEqual(r["eventos"][0]["cura"], 10)

    def test_acoes_mal_formadas(self):
        e = engine([mon("A", "NORMAL")], [mon("B", "NORMAL")])
        for acao in (None, [], {}, {"acao": "DANCAR"}, {"acao": "ATACAR"},
                     {"acao": "ATACAR", "golpe": 0}, {"acao": "ATACAR", "golpe": 5},
                     {"acao": "ATACAR", "golpe": "1"}, {"acao": "ATACAR", "golpe": True},
                     {"acao": "ATACAR", "golpe": 1.5}):
            self.assertFalse(e.validar_acao(acao)[0], acao)
        with self.assertRaises(ValueError):
            e.executar_turno({"acao": "ATACAR", "golpe": 9})
        self.assertEqual(e.turno, 0)


class TestPartidaCompleta(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch("server.session.registrar_partida")
        patcher.start()
        self.addCleanup(patcher.stop)

    def jogar(self, acoes_ruins=False):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0)); srv.listen(1)
        porta = srv.getsockname()[1]
        def servidor():
            c, _ = srv.accept()
            SessaoJogo(Conexao(c), carregar_pokedex()).executar()
        t = threading.Thread(target=servidor); t.start()

        cli = Conexao(socket.create_connection(("127.0.0.1", porta)))
        cli.enviar({"tipo": "ENTRAR", "treinador": "Ash"})
        cat = cli.receber()
        self.assertEqual(cat["tipo"], "CATALOGO"); self.assertEqual(len(cat["pokemons"]), 10)
        cli.enviar({"tipo": "EQUIPE", "ids": [1, 1, 2]})
        self.assertEqual(cli.receber()["codigo"], "EQUIPE_INVALIDA")
        cli.sock.sendall(b"isto nao e json\n")
        self.assertEqual(cli.receber()["codigo"], "JSON_INVALIDO")
        cli.enviar({"tipo": "EQUIPE", "ids": [1, 4, 7]})
        ini = cli.receber()
        self.assertEqual(ini["tipo"], "INICIO_BATALHA"); self.assertEqual(len(ini["equipe_cpu"]), 3)
        estado = ini["estado"]
        fim = None
        for _ in range(500):
            if acoes_ruins:
                cli.enviar({"tipo": "ACAO", "acao": "ATACAR", "golpe": 9})
                self.assertEqual(cli.receber()["codigo"], "ACAO_INVALIDA")
            ativo = estado["jogador"]["ativo"]
            msg = {"tipo": "ACAO", "acao": "ATACAR", "golpe": random.randint(1, 4)}
            cli.enviar(msg)
            while True:
                r = cli.receber()
                if r["tipo"] == "RESULTADO_TURNO":
                    estado = r["estado"]
                    j = estado["jogador"]
                    if estado["cpu"]["vivos"] == 0 or j["vivos"] == 0 \
                            or not j["pokemons"][j["ativo"]]["vivo"]:
                        continue
                elif r["tipo"] == "SOLICITAR_TROCA":
                    est = r["estado"]
                    idx = next(i for i, p in enumerate(est["jogador"]["pokemons"]) if p["vivo"])
                    cli.enviar({"tipo": "ACAO", "acao": "TROCAR", "indice": idx})
                    continue
                elif r["tipo"] == "FIM":
                    fim = r
                break
            if fim:
                break
        t.join(5); srv.close()
        self.assertIsNotNone(fim)
        self.assertIn(fim["resultado"], ("[VITORIA]", "[DERROTA]"))
        self.assertIsNone(cli.receber())

    def test_partidas_aleatorias(self):
        for _ in range(15):
            self.jogar()

    def test_com_acoes_invalidas(self):
        self.jogar(acoes_ruins=True)


if __name__ == "__main__":
    unittest.main()