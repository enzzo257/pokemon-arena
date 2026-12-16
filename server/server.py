
import socket

from common.protocol import Conexao, ProtocoloError, erro
from server.pokedex import carregar_pokedex
from server.session import SessaoJogo


def main():
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    conexao_cliente = None
    conexao = None

    try:
        # Solicita o endereço e a porta
        ip = input("Informe o IP do servidor: ")

        while True:
            try:
                porta = int(input("Informe a porta: "))

                if 1 <= porta <= 65535:
                    break

                print("A porta deve estar entre 1 e 65535.")

            except ValueError:
                print("Informe uma porta válida.")

        # Carrega os dados dos Pokémon
        pokedex = carregar_pokedex()

        # Configura o servidor
        servidor.bind((ip, porta))
        servidor.listen(1)

        print(f"\nServidor iniciado em {ip}:{porta}")
        print("Aguardando jogador...\n")

        # Aguarda a conexão de um cliente
        conexao_cliente, endereco = servidor.accept()

        print(f"Jogador conectado: {endereco}")

        # Cria o objeto de comunicação
        conexao = Conexao(conexao_cliente)

        # Inicia a sessão do jogo
        sessao = SessaoJogo(conexao, pokedex)
        sessao.executar()

    except ProtocoloError as erro_rede:
        print(f"Erro de comunicação: {erro_rede}")

        if conexao:
            try:
                conexao.enviar(
                    erro("JSON_INVALIDO", "Erro na comunicação.")
                )
            except ProtocoloError:
                pass

    except (OSError, ValueError) as erro_servidor:
        print(f"Erro no servidor: {erro_servidor}")

    finally:

        if conexao:
            conexao.fechar()
        elif conexao_cliente:
            conexao_cliente.close()

        servidor.close()

        print("Servidor encerrado.")


if __name__ == "__main__":
    main()
