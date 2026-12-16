import socket

from client import ui
from common.protocol import (
    Conexao,
    ProtocoloError,
    ENTRAR,
    CATALOGO,
    EQUIPE,
    INICIO_BATALHA,
    SOLICITAR_TROCA,
    RESULTADO_TURNO,
    ERRO,
    FIM,
    ACAO,
    TROCAR,
)


class ClienteBatalha:
    def __init__(self):
        self.conexao = None

    def conectar(self, ip, porta):
        sock = socket.create_connection((ip, porta), timeout=10)
        sock.settimeout(None)
        self.conexao = Conexao(sock)
        print("Conectado ao servidor!")

    def receber(self):
        mensagem = self.conexao.receber()
        if mensagem is None:
            raise ConnectionError("O servidor encerrou a conexão.")
        return mensagem

    def escolher_equipe(self, pokemons):
        while True:
            ids = ui.pedir_equipe(pokemons)
            if not ids:
                raise RuntimeError("Não foi possível montar a equipe.")

            self.conexao.enviar({"tipo": EQUIPE, "ids": ids})
            resposta = self.receber()

            if resposta["tipo"] == ERRO:
                print("Equipe recusada:", resposta.get("mensagem"))
                continue

            if resposta["tipo"] == INICIO_BATALHA:
                return resposta

            raise RuntimeError(f"Mensagem inesperada: {resposta['tipo']}")

    def batalhar(self, estado):
        troca_pendente = False

        while True:
            ui.mostrar_estado(estado)
            self.conexao.enviar(ui.pedir_acao(estado))

            while True:
                resposta = self.receber()
                tipo = resposta["tipo"]

                if tipo == ERRO:
                    print("Erro:", resposta.get("mensagem"))
                    if troca_pendente:
                        self.enviar_troca(estado)
                        continue
                    break

                if tipo == RESULTADO_TURNO:
                    ui.mostrar_eventos(resposta["eventos"])
                    estado = resposta["estado"]
                    jogador = estado["jogador"]
                    ativo_vivo = jogador["pokemons"][jogador["ativo"]]["vivo"]

                    if estado["cpu"]["vivos"] == 0 or jogador["vivos"] == 0 or not ativo_vivo:
                        continue

                    troca_pendente = False
                    break

                if tipo == SOLICITAR_TROCA:
                    estado = resposta["estado"]
                    troca_pendente = True
                    self.enviar_troca(estado)
                    continue

                if tipo == FIM:
                    ui.mostrar_fim(resposta)
                    return

                raise RuntimeError(f"Mensagem inesperada: {tipo}")

    def enviar_troca(self, estado):
        indice = ui.pedir_troca(estado)
        self.conexao.enviar({"tipo": ACAO, "acao": TROCAR, "indice": indice})

    def executar(self, treinador):
        self.conexao.enviar({"tipo": ENTRAR, "treinador": treinador})

        resposta = self.receber()
        if resposta["tipo"] != CATALOGO:
            raise RuntimeError("O servidor não enviou o catálogo.")

        pokemons = resposta["pokemons"]
        ui.mostrar_catalogo(pokemons)

        inicio = self.escolher_equipe(pokemons)
        print("\nSua equipe foi aceita!")
        print("Equipe da CPU:", ", ".join(inicio["equipe_cpu"]))

        self.batalhar(inicio["estado"])

    def main(self):
        try:
            ip, porta, treinador = ui.pedir_endereco()
            self.conectar(ip, porta)
            self.executar(treinador)
        except (OSError, ConnectionError, ProtocoloError) as erro:
            print("\nErro de conexão:", erro)
        except (ValueError, RuntimeError) as erro:
            print("\nErro:", erro)
        except (KeyboardInterrupt, EOFError):
            print("\nJogo encerrado.")
        finally:
            if self.conexao is not None:
                self.conexao.fechar()


if __name__ == "__main__":
    ClienteBatalha().main()