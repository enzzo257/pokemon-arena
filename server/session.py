import random

from common.protocol import (ACAO, CATALOGO, CPU, ENTRAR, EQUIPE, FIM,
                             INICIO_BATALHA, JOGADOR, RESULTADO_TURNO,
                             SOLICITAR_TROCA, Conexao, ProtocoloError, erro)
from server.battle import POCOES_INICIAIS, BattleEngine, Equipe, PokemonEmCampo
from server.cpu import escolher_golpe_cpu, sortear_equipe_cpu
from server.hall_of_fame import registrar_partida
from server.pokedex import catalogo_para_json, validar_equipe_ids


class SessaoJogo:
    def __init__(self, conexao, pokedex):
        self.conexao = conexao
        self.pokedex = pokedex
        self.treinador = "Treinador"

    def executar(self):
        try:
            if not self._handshake():
                return
            ids = self._selecionar_equipe()
            if ids is None:
                return
            engine = self._montar_batalha(ids)
            self._loop_batalha(engine)
        except (ConnectionError, OSError, ProtocoloError) as e:
            print(f"[sessao] conexão perdida: {e}")
        finally:
            self.conexao.fechar()

    def _receber(self):
        while True:
            try:
                return self.conexao.receber()
            except ProtocoloError as e:
                self.conexao.enviar(erro("JSON_INVALIDO", str(e)))

    def _handshake(self):
        while True:
            msg = self._receber()
            if msg is None:
                return False
            nome = msg.get("treinador")
            if msg.get("tipo") == ENTRAR and isinstance(nome, str) and nome.strip():
                self.treinador = nome.strip()[:30]
                break
            self.conexao.enviar(erro("MENSAGEM_INESPERADA",
                                     "Esperado ENTRAR com o nome do treinador."))
        self.conexao.enviar({"tipo": CATALOGO, "pokemons": catalogo_para_json(self.pokedex)})
        print(f"[sessao] treinador conectado: {self.treinador}")
        return True

    def _selecionar_equipe(self):
        while True:
            msg = self._receber()
            if msg is None:
                return None
            if msg.get("tipo") != EQUIPE:
                self.conexao.enviar(erro("MENSAGEM_INESPERADA", "Esperado EQUIPE."))
                continue
            ids = msg.get("ids")
            ok, texto = validar_equipe_ids(ids, self.pokedex)
            if ok:
                return ids
            self.conexao.enviar(erro("EQUIPE_INVALIDA", texto))

    def _montar_batalha(self, ids):
        def equipe(nome, lista, pocoes):
            return Equipe(nome, [PokemonEmCampo(self.pokedex[i]) for i in lista], pocoes)

        eq_jogador = equipe(self.treinador, ids, POCOES_INICIAIS)
        eq_cpu = equipe("CPU", sortear_equipe_cpu(self.pokedex), 0)
        engine = BattleEngine(eq_jogador, eq_cpu, random, escolher_golpe_cpu)
        self.conexao.enviar({"tipo": INICIO_BATALHA,
                             "equipe_cpu": [p.nome for p in eq_cpu.pokemons],
                             "estado": engine.estado()})
        return engine

    def _loop_batalha(self, engine):
        while not engine.fim:
            msg = self._receber()
            if msg is None:
                print("[sessao] cliente desconectou durante a batalha")
                return
            if msg.get("tipo") != ACAO:
                self.conexao.enviar(erro("MENSAGEM_INESPERADA", "Esperado ACAO."))
                continue
            ok, texto = engine.validar_acao(msg)
            if not ok:
                self.conexao.enviar(erro("ACAO_INVALIDA", texto))
                continue
            if engine.precisa_trocar:
                resultado = engine.trocar_forcado(msg["indice"])
            else:
                resultado = engine.executar_turno(msg)
            self.conexao.enviar({"tipo": RESULTADO_TURNO, **resultado})
            if not engine.fim and engine.precisa_trocar:
                self.conexao.enviar({"tipo": SOLICITAR_TROCA, "estado": engine.estado()})
        self._finalizar(engine)

    def _finalizar(self, engine):
        self.conexao.enviar({"tipo": FIM, "resultado": engine.resultado,
                             "turnos": engine.turno, "estado": engine.estado()})
        vencedor = JOGADOR if engine.resultado == "[VITORIA]" else CPU
        try:
            registrar_partida(vencedor, self.treinador,
                              [p.nome for p in engine.jogador.pokemons], engine.turno)
        except OSError as e:
            print(f"[sessao] não foi possível salvar o hall da fama: {e}")
        print(f"[sessao] fim: {engine.resultado} em {engine.turno} turnos")