import random
import socket

from common.protocol import (
    Conexao,
    ENTRAR,
    CATALOGO,
    EQUIPE,
    INICIO_BATALHA,
    ACAO,
    SOLICITAR_TROCA,
    RESULTADO_TURNO,
    ERRO,
    FIM,
    ATACAR,
    TROCAR,
)


def receber(conexao):
    mensagem = conexao.receber()

    if mensagem is None:
        raise ConnectionError("O servidor encerrou a conexão.")

    return mensagem


def opcoes_troca(estado):
    jogador = estado["jogador"]
    opcoes = [
        i for i, pokemon in enumerate(jogador["pokemons"])
        if pokemon["vivo"] and i != jogador["ativo"]
    ]

    if not opcoes:
        raise RuntimeError("Não há Pokémon para trocar.")

    return opcoes


def executar_bot(ip="127.0.0.1", porta=5000):
    conexao = None

    try:
        sock = socket.create_connection((ip, porta), timeout=10)
        conexao = Conexao(sock)

        print("Bot conectado ao servidor!")
        conexao.enviar({
            "tipo": ENTRAR,
            "treinador": "Bot de Teste"
        })

        resposta = receber(conexao)

        if resposta["tipo"] != CATALOGO:
            raise RuntimeError("O servidor não enviou o catálogo.")

        pokemons = resposta["pokemons"]
        print(f"Catálogo recebido: {len(pokemons)} Pokémon.")
        ids = [pokemon["id"] for pokemon in pokemons[:3]]

        while True:
            conexao.enviar({
                "tipo": EQUIPE,
                "ids": ids
            })

            resposta = receber(conexao)

            if resposta["tipo"] != ERRO:
                break

            print("Equipe rejeitada:", resposta.get("mensagem"))
            print("Tentando novamente...")

        if resposta["tipo"] != INICIO_BATALHA:
            raise RuntimeError("Não foi possível iniciar a batalha.")

        estado = resposta["estado"]
        print("Batalha iniciada!")
        conexao.enviar({
            "tipo": ACAO,
            "acao": ATACAR,
            "golpe": 99
        })

        resposta = receber(conexao)

        if resposta["tipo"] == ERRO:
            print("Teste aprovado: o servidor rejeitou a ação inválida.")
        else:
            raise RuntimeError(
                "O servidor não rejeitou a ação inválida."
            )

        troca_pendente = False

        while True:
            jogador = estado["jogador"]
            ativo = jogador["pokemons"][jogador["ativo"]]
            golpe = random.randint(1, len(ativo["golpes"]))

            conexao.enviar({
                "tipo": ACAO,
                "acao": ATACAR,
                "golpe": golpe
            })

            while True:
                resposta = receber(conexao)
                tipo = resposta["tipo"]

                if tipo == ERRO:
                    print("Ação rejeitada:", resposta.get("mensagem"))
                    if troca_pendente:
                        conexao.enviar({
                            "tipo": ACAO,
                            "acao": TROCAR,
                            "indice": random.choice(opcoes_troca(estado))
                        })
                        continue
                    break

                if tipo == RESULTADO_TURNO:
                    estado = resposta["estado"]
                    print(
                        "Turno:",
                        resposta.get("turno"),
                        "| Eventos:",
                        len(resposta.get("eventos", []))
                    )
                    jogador = estado["jogador"]
                    ativo_vivo = jogador["pokemons"][jogador["ativo"]]["vivo"]

                    if estado["cpu"]["vivos"] == 0 or jogador["vivos"] == 0 or not ativo_vivo:
                        continue

                    troca_pendente = False
                    break

                if tipo == SOLICITAR_TROCA:
                    estado = resposta["estado"]
                    troca_pendente = True
                    conexao.enviar({
                        "tipo": ACAO,
                        "acao": TROCAR,
                        "indice": opcoes_troca(estado)[0]
                    })
                    continue

                if tipo == FIM:
                    print("Partida finalizada!")
                    print("Resultado:", resposta["resultado"])
                    print("Turnos:", resposta["turnos"])
                    return

                raise RuntimeError(f"Mensagem inesperada: {tipo}")

    except (OSError, ConnectionError, RuntimeError) as erro:
        print("Erro no bot:", erro)

    finally:
        if conexao is not None:
            conexao.fechar()


def main():
    executar_bot()


if __name__ == "__main__":
    main()