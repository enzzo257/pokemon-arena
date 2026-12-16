import math
import random

JOGADOR = "JOGADOR"
CPU = "CPU"
ATACAR = "ATACAR"
TROCAR = "TROCAR"
POCAO = "POCAO"

CURA_POCAO = 35
POCOES_INICIAIS = 2

_VENCE = {"FOGO": "PLANTA", "PLANTA": "AGUA", "AGUA": "FOGO"}


def multiplicador_tipo(tipo_atacante, tipo_defensor):
    if _VENCE.get(tipo_atacante) == tipo_defensor:
        return 1.5
    if _VENCE.get(tipo_defensor) == tipo_atacante:
        return 0.5
    return 1.0


def _arredondar(valor):
    return int(math.floor(valor + 0.5))


def _eh_int(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _golpe_aleatorio(atacante, alvo, rng=random):
    return rng.randrange(len(atacante.base.golpes))


class PokemonEmCampo:
    def __init__(self, base, hp=None):
        self.base = base
        self.hp = base.hp_max if hp is None else hp

    @property
    def nome(self):
        return self.base.nome

    @property
    def tipo(self):
        return self.base.tipo

    @property
    def hp_max(self):
        return self.base.hp_max

    @property
    def vivo(self):
        return self.hp > 0

    def receber_dano(self, n):
        aplicado = min(max(n, 0), self.hp)
        self.hp -= aplicado
        return aplicado

    def curar(self, n):
        curado = min(max(n, 0), self.hp_max - self.hp)
        self.hp += curado
        return curado

    def to_dict(self, incluir_golpes=False):
        d = {"nome": self.nome, "tipo": self.tipo, "hp": self.hp,
             "hp_max": self.hp_max, "vivo": self.vivo}
        if incluir_golpes:
            d["golpes"] = [{"nome": g.nome, "dano": g.dano, "precisao": g.precisao}
                           for g in self.base.golpes]
        return d


class Equipe:
    def __init__(self, treinador, pokemons, pocoes=0):
        self.treinador = treinador
        self.pokemons = pokemons
        self.ativo_idx = 0
        self.pocoes = pocoes

    @property
    def ativo(self):
        return self.pokemons[self.ativo_idx]

    @property
    def vivos(self):
        return sum(1 for p in self.pokemons if p.vivo)

    @property
    def derrotada(self):
        return self.vivos == 0

    def trocar(self, idx):
        self.ativo_idx = idx

    def proximo_vivo(self):
        for i, p in enumerate(self.pokemons):
            if p.vivo and i != self.ativo_idx:
                return i
        return None

    def to_dict(self, incluir_golpes=False):
        return {"treinador": self.treinador, "ativo": self.ativo_idx,
                "pocoes": self.pocoes, "vivos": self.vivos,
                "pokemons": [p.to_dict(incluir_golpes) for p in self.pokemons]}


class BattleEngine:
    def __init__(self, equipe_jogador, equipe_cpu, rng=random, escolher_golpe_cpu=None):
        self.jogador = equipe_jogador
        self.cpu = equipe_cpu
        self.rng = rng
        self._escolher_golpe_cpu = escolher_golpe_cpu or _golpe_aleatorio
        self.turno = 0
        self._precisa_trocar = False
        self._resultado = None

    @property
    def precisa_trocar(self):
        return self._precisa_trocar

    @property
    def fim(self):
        return self._resultado is not None

    @property
    def resultado(self):
        return self._resultado

    def estado(self):
        return {"turno": self.turno,
                "jogador": self.jogador.to_dict(incluir_golpes=True),
                "cpu": self.cpu.to_dict()}

    def validar_acao(self, acao):
        if self.fim:
            return False, "A batalha já terminou."
        if not isinstance(acao, dict):
            return False, "A ação deve ser um objeto JSON."
        tipo = acao.get("acao")
        if tipo not in (ATACAR, TROCAR, POCAO):
            return False, "Ação desconhecida (use ATACAR, TROCAR ou POCAO)."
        if self._precisa_trocar and tipo != TROCAR:
            return False, "Seu Pokémon foi derrotado: escolha outro Pokémon para entrar."
        ativo = self.jogador.ativo

        if tipo == ATACAR:
            golpe = acao.get("golpe")
            if not _eh_int(golpe) or not 1 <= golpe <= len(ativo.base.golpes):
                return False, f"Golpe inválido (use 1 a {len(ativo.base.golpes)})."
        elif tipo == TROCAR:
            idx = acao.get("indice")
            if not _eh_int(idx) or not 0 <= idx < len(self.jogador.pokemons):
                return False, "Índice de Pokémon inválido."
            alvo = self.jogador.pokemons[idx]
            if not alvo.vivo:
                return False, f"{alvo.nome} está derrotado."
            if idx == self.jogador.ativo_idx and not self._precisa_trocar:
                return False, f"{alvo.nome} já está em campo."
        else:
            if self.jogador.pocoes <= 0:
                return False, "Suas poções acabaram."
            if ativo.hp >= ativo.hp_max:
                return False, f"{ativo.nome} já está com o HP cheio."
        return True, ""

    def executar_turno(self, acao):
        ok, msg = self.validar_acao(acao)
        if not ok:
            raise ValueError(msg)
        if self._precisa_trocar:
            return self.trocar_forcado(acao["indice"])

        self.turno += 1
        eventos = []

        tipo = acao["acao"]
        if tipo == ATACAR:
            self._atacar(JOGADOR, self.jogador, self.cpu, acao["golpe"] - 1, eventos)
        elif tipo == TROCAR:
            antigo = self.jogador.ativo.nome
            self.jogador.trocar(acao["indice"])
            eventos.append({"evento": "TROCA", "lado": JOGADOR, "de": antigo,
                            "para": self.jogador.ativo.nome, "forcada": False})
        else:
            ativo = self.jogador.ativo
            cura = ativo.curar(CURA_POCAO)
            self.jogador.pocoes -= 1
            eventos.append({"evento": "POCAO", "lado": JOGADOR, "pokemon": ativo.nome,
                            "cura": cura, "hp": ativo.hp})

        if not self.cpu.ativo.vivo:
            eventos.append({"evento": "NOCAUTE", "lado": CPU, "pokemon": self.cpu.ativo.nome})
            proximo = self.cpu.proximo_vivo()
            if proximo is None:
                self._resultado = "[VITORIA]"
            else:
                self.cpu.trocar(proximo)
                eventos.append({"evento": "TROCA_AUTOMATICA", "lado": CPU,
                                "para": self.cpu.ativo.nome})
            return self._resultado_turno(eventos)

        idx = self._escolher_golpe_cpu(self.cpu.ativo, self.jogador.ativo, self.rng)
        self._atacar(CPU, self.cpu, self.jogador, idx, eventos)
        if not self.jogador.ativo.vivo:
            eventos.append({"evento": "NOCAUTE", "lado": JOGADOR,
                            "pokemon": self.jogador.ativo.nome})
            if self.jogador.derrotada:
                self._resultado = "[DERROTA]"
            else:
                self._precisa_trocar = True
        return self._resultado_turno(eventos)

    def trocar_forcado(self, indice):
        if not self._precisa_trocar:
            raise ValueError("Não há troca forçada pendente.")
        ok, msg = self.validar_acao({"acao": TROCAR, "indice": indice})
        if not ok:
            raise ValueError(msg)
        antigo = self.jogador.ativo.nome
        self.jogador.trocar(indice)
        self._precisa_trocar = False
        evento = {"evento": "TROCA", "lado": JOGADOR, "de": antigo,
                  "para": self.jogador.ativo.nome, "forcada": True}
        return self._resultado_turno([evento])

    def _atacar(self, lado, atacante_eq, defensor_eq, idx_golpe, eventos):
        atacante = atacante_eq.ativo
        alvo = defensor_eq.ativo
        golpe = atacante.base.golpes[idx_golpe]
        if not self.rng.uniform(0, 100) < golpe.precisao:
            eventos.append({"evento": "ERROU", "lado": lado, "pokemon": atacante.nome,
                            "golpe": golpe.nome, "acertou": False, "dano": 0})
            return
        mult = multiplicador_tipo(atacante.tipo, alvo.tipo)
        dano = alvo.receber_dano(_arredondar(golpe.dano * mult))
        eventos.append({"evento": "ATAQUE", "lado": lado, "pokemon": atacante.nome,
                        "golpe": golpe.nome, "acertou": True, "dano": dano,
                        "multiplicador": mult, "alvo": alvo.nome, "alvo_hp": alvo.hp})

    def _resultado_turno(self, eventos):
        return {"turno": self.turno, "eventos": eventos, "estado": self.estado()}