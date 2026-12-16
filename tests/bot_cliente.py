
"""Cliente automático para testar partidas da Pokémon Arena."""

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
    """Recebe uma mensagem e verifica se a conexão continua aberta."""
    mensagem = conexao.receber()

    if mensagem is None:
        raise ConnectionError("O servidor encerrou a conexão.")

    return mensagem


def executar_bot(ip="127.0.0.1", porta=5000):
    """Executa uma partida automática contra o servidor."""
    conexao = None

    try:
        # Conecta ao servidor.
        sock = socket.create_connection((ip, porta), timeout=10)
        conexao = Conexao(sock)

        print("Bot conectado ao servidor!")

        # Entra no jogo.
        conexao.enviar({
            "tipo": ENTRAR,
            "treinador": "Bot de Teste"
        })

        resposta = receber(conexao)

        if resposta["tipo"] != CATALOGO:
            raise RuntimeError("O servidor não enviou o catálogo.")

        pokemons = resposta["pokemons"]
        print(f"Catálogo recebido: {len(pokemons)} Pokémon.")

        # Escolhe os três primeiros Pokémon do catálogo.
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

        # Envia uma ação inválida de propósito para testar o servidor.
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

        # Loop automático da batalha.
        while True:

            # Se o jogador precisar trocar obrigatoriamente.
            if resposta["tipo"] == SOLICITAR_TROCA:
                estado = resposta["estado"]
                jogador = estado["jogador"]

                ativo = jogador["ativo"]
                pokemons_jogador = jogador["pokemons"]

                opcoes = [
                    i for i, pokemon in enumerate(pokemons_jogador)
                    if pokemon["vivo"] and i != ativo
                ]

                if not opcoes:
                    raise RuntimeError("Não há Pokémon para trocar.")

                indice = opcoes[0]

                conexao.enviar({
                    "tipo": ACAO,
                    "acao": TROCAR,
                    "indice": indice
                })

                resposta = receber(conexao)

                while resposta["tipo"] == ERRO:
                    print("Erro na troca:", resposta.get("mensagem"))
                    indice = random.choice(opcoes)

                    conexao.enviar({
                        "tipo": ACAO,
                        "acao": TROCAR,
                        "indice": indice
                    })

                    resposta = receber(conexao)

            # Recebe o resultado do turno.
            if resposta["tipo"] == RESULTADO_TURNO:
                estado = resposta["estado"]

                print(
                    "Turno:",
                    resposta.get("turno"),
                    "| Eventos:",
                    len(resposta.get("eventos", []))
                )

                jogador = estado["jogador"]
                cpu = estado["cpu"]

                # Verifica se a partida terminou.
                if jogador["vivos"] == 0 or cpu["vivos"] == 0:
                    resposta = receber(conexao)

                    if resposta["tipo"] == FIM:
                        print("Partida finalizada!")
                        print("Resultado:", resposta["resultado"])
                        print("Turnos:", resposta["turnos"])
                        break

                    raise RuntimeError("Mensagem inesperada após o fim.")

            elif resposta["tipo"] == FIM:
                print("Partida finalizada!")
                print("Resultado:", resposta["resultado"])
                break

            else:
                raise RuntimeError(
                    f"Mensagem inesperada: {resposta['tipo']}"
                )

            # Escolhe um golpe válido do Pokémon ativo.
            jogador = estado["jogador"]
            pokemon_ativo = jogador["pokemons"][jogador["ativo"]]

            golpe = random.randint(1, len(pokemon_ativo["golpes"]))

            conexao.enviar({
                "tipo": ACAO,
                "acao": ATACAR,
                "golpe": golpe
            })

            resposta = receber(conexao)

            # Trata erros sem encerrar a partida.
            while resposta["tipo"] == ERRO:
                print("Ação rejeitada:", resposta.get("mensagem"))

                golpe = random.randint(
                    1,
                    len(pokemon_ativo["golpes"])
                )

                conexao.enviar({
                    "tipo": ACAO,
                    "acao": ATACAR,
                    "golpe": golpe
                })

                resposta = receber(conexao)

    except (OSError, ConnectionError, RuntimeError) as erro:
        print("Erro no bot:", erro)

    finally:
        if conexao is not None:
            conexao.fechar()


def main():
    executar_bot()


if __name__ == "__main__":
    main()
