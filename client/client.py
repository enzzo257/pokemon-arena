
import socket

from common.protocol import (
    Conexao,
    ProtocoloError,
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
    POCAO,
)


class ClienteBatalha:
    """Cliente responsável por participar de uma batalha Pokémon."""

    def __init__(self):
        self.conexao = None
        self.treinador = ""

    def conectar(self, ip, porta):
        """Conecta o cliente ao servidor."""
        sock = socket.create_connection((ip, porta))
        self.conexao = Conexao(sock)
        print("Conectado ao servidor!")

    def receber(self):
        """Recebe uma mensagem do servidor."""
        mensagem = self.conexao.receber()

        if mensagem is None:
            raise ConnectionError("O servidor encerrou a conexão.")

        return mensagem

    def mostrar_catalogo(self, pokemons):
        """Mostra os Pokémon disponíveis."""
        print("\n========== POKEDEX ==========")

        for pokemon in pokemons:
            print(
                f"ID: {pokemon['id']} | "
                f"{pokemon['nome']} | "
                f"Tipo: {pokemon['tipo']} | "
                f"HP: {pokemon['hp_max']}"
            )

            for i, golpe in enumerate(pokemon["golpes"], start=1):
                print(
                    f"   {i}. {golpe['nome']} "
                    f"- Dano: {golpe['dano']} "
                    f"- Precisão: {golpe['precisao']}"
                )

        print("=============================\n")

    def pedir_equipe(self, pokemons):
        """Solicita três Pokémon diferentes ao jogador."""
        ids_disponiveis = [p["id"] for p in pokemons]

        while True:
            print("Escolha 3 Pokémon pelo ID.")
            ids = []

            for numero in range(1, 4):
                while True:
                    try:
                        pokemon_id = int(
                            input(f"ID do Pokémon {numero}: ")
                        )

                        if pokemon_id not in ids_disponiveis:
                            print("ID inexistente. Tente novamente.")
                            continue

                        if pokemon_id in ids:
                            print("Você já escolheu esse Pokémon.")
                            continue

                        ids.append(pokemon_id)
                        break

                    except ValueError:
                        print("Digite um número válido.")

            self.conexao.enviar({
                "tipo": EQUIPE,
                "ids": ids
            })

            resposta = self.receber()

            if resposta["tipo"] == ERRO:
                print("Erro:", resposta.get("mensagem", "Equipe inválida."))
                continue

            if resposta["tipo"] == INICIO_BATALHA:
                return resposta

            raise RuntimeError(
                f"Mensagem inesperada: {resposta['tipo']}"
            )

    def mostrar_estado(self, estado):
        """Mostra a situação atual da batalha."""
        print("\n========== BATALHA ==========")
        print("Turno:", estado.get("turno", 0))

        for lado in ("jogador", "cpu"):
            equipe = estado[lado]
            print(f"\n{lado.upper()} - {equipe['treinador']}")
            print("Pokémon vivos:", equipe["vivos"])

            for indice, pokemon in enumerate(equipe["pokemons"]):
                marcador = " <-- ATIVO" if indice == equipe["ativo"] else ""

                print(
                    f"{pokemon['nome']} | "
                    f"HP: {pokemon['hp']}/{pokemon['hp_max']}"
                    f"{marcador}"
                )

        print("=============================\n")

    def pedir_acao(self, estado):
        """Solicita e valida uma ação do jogador."""
        jogador = estado["jogador"]
        pokemons = jogador["pokemons"]
        ativo = pokemons[jogador["ativo"]]

        while True:
            print("1 a 4 - Atacar")
            print("5 - Trocar Pokémon")
            print("6 - Usar poção")

            opcao = input("Escolha sua ação: ").strip()

            if opcao in ("1", "2", "3", "4"):
                golpe = int(opcao)

                print(
                    "Golpe escolhido:",
                    ativo["golpes"][golpe - 1]["nome"]
                )

                return {
                    "tipo": ACAO,
                    "acao": ATACAR,
                    "golpe": golpe
                }

            if opcao == "5":
                for i, pokemon in enumerate(pokemons):
                    print(
                        f"{i + 1} - {pokemon['nome']} "
                        f"(HP: {pokemon['hp']})"
                    )

                try:
                    indice = int(input("Escolha o Pokémon: ")) - 1

                    if indice < 0 or indice >= len(pokemons):
                        print("Índice inválido.")
                        continue

                    if indice == jogador["ativo"]:
                        print("Esse Pokémon já está ativo.")
                        continue

                    if not pokemons[indice]["vivo"]:
                        print("Esse Pokémon está derrotado.")
                        continue

                    return {
                        "tipo": ACAO,
                        "acao": TROCAR,
                        "indice": indice
                    }

                except ValueError:
                    print("Digite um número válido.")

            elif opcao == "6":
                if jogador["pocoes"] <= 0:
                    print("Você não possui poções.")
                    continue

                if ativo["hp"] >= ativo["hp_max"]:
                    print("O Pokémon já está com HP cheio.")
                    continue

                return {
                    "tipo": ACAO,
                    "acao": POCAO
                }

            else:
                print("Opção inválida.")

    def pedir_troca(self, estado):
        """Solicita uma troca obrigatória após um nocaute."""
        jogador = estado["jogador"]
        pokemons = jogador["pokemons"]

        print("\nSeu Pokémon foi derrotado! Escolha outro:")

        while True:
            for i, pokemon in enumerate(pokemons):
                if pokemon["vivo"] and i != jogador["ativo"]:
                    print(f"{i + 1} - {pokemon['nome']}")

            try:
                indice = int(input("Escolha o Pokémon: ")) - 1

                if indice < 0 or indice >= len(pokemons):
                    print("Índice inválido.")
                    continue

                if indice == jogador["ativo"]:
                    print("Escolha outro Pokémon.")
                    continue

                if not pokemons[indice]["vivo"]:
                    print("Esse Pokémon está derrotado.")
                    continue

                return indice

            except ValueError:
                print("Digite um número válido.")

    def mostrar_eventos(self, eventos):
        """Mostra os acontecimentos do turno."""
        for evento in eventos:
            print("\nEvento:", evento["evento"])

            for chave, valor in evento.items():
                if chave != "evento":
                    print(f"{chave}: {valor}")

    def executar(self):
        """Executa o fluxo completo da partida."""
        self.treinador = input("Nome do treinador: ").strip()

        if not self.treinador:
            self.treinador = "Jogador"

        self.conexao.enviar({
            "tipo": ENTRAR,
            "treinador": self.treinador
        })

        resposta = self.receber()

        if resposta["tipo"] != CATALOGO:
            raise RuntimeError("O servidor não enviou o catálogo.")

        pokemons = resposta["pokemons"]
        self.mostrar_catalogo(pokemons)

        inicio = self.pedir_equipe(pokemons)
        estado = inicio["estado"]

        print("\nSua equipe foi aceita!")
        print("Equipe da CPU:", inicio["equipe_cpu"])

        while True:
            self.mostrar_estado(estado)

            acao = self.pedir_acao(estado)
            self.conexao.enviar(acao)

            resposta = self.receber()

            # Ação inválida: o jogador pode tentar novamente.
            while resposta["tipo"] == ERRO:
                print("Erro:", resposta.get("mensagem"))
                acao = self.pedir_acao(estado)
                self.conexao.enviar(acao)
                resposta = self.receber()

            # Troca obrigatória após um nocaute.
                        # Troca obrigatória após um nocaute.
            if resposta["tipo"] == SOLICITAR_TROCA:
                estado = resposta["estado"]

                indice = self.pedir_troca(estado)

                while True:
                    self.conexao.enviar({
                        "tipo": ACAO,
                        "acao": TROCAR,
                        "indice": indice
                    })

                    resposta = self.receber()

                    if resposta["tipo"] != ERRO:
                        break

                    print("Erro:", resposta.get("mensagem"))
                    indice = self.pedir_troca(estado)

                if resposta["tipo"] not in (RESULTADO_TURNO, FIM):
                    raise RuntimeError(
                        f"Mensagem inesperada após troca: {resposta['tipo']}"
                    )

                if resposta["tipo"] == FIM:
                    print("\n", resposta["resultado"])
                    print("Total de turnos:", resposta["turnos"])
                    self.mostrar_estado(resposta["estado"])
                    break

                raise RuntimeError("Era esperada a mensagem FIM.")

    def main(self):
        """Inicia o programa cliente."""
        try:
            ip = input("IP do servidor (127.0.0.1): ").strip()
            if not ip:
                ip = "127.0.0.1"

            porta = int(input("Porta do servidor (5000): ") or "5000")

            self.conectar(ip, porta)
            self.executar()

        except (OSError, ConnectionError, ProtocoloError) as erro:
            print("\nErro de conexão:", erro)

        except (ValueError, RuntimeError) as erro:
            print("\nErro:", erro)

        finally:
            if self.conexao is not None:
                self.conexao.fechar()


if __name__ == "__main__":
    ClienteBatalha().main()
