import ipaddress
def ler_inteiro(prompt: str, minimo: int, maximo: int) -> int:
    """Solicita um número inteiro dentro do intervalo permitido."""

    while True:
        try:
            valor = int(input(prompt))

        except ValueError:
            print("Entrada inválida! Digite um número inteiro.")
            continue

        if minimo <= valor <= maximo:
            return valor

        print(f"Digite um número entre {minimo} e {maximo}.")



def pedir_endereco() -> tuple[str, int, str]:
    """Solicita o IP, a porta e o nome do treinador."""

    # Solicita e valida o endereço IP
    while True:
        ip = input("Digite o IP do servidor: ").strip()

        try:
            ipaddress.IPv4Address(ip)
            break

        except ValueError:
            print("IP inválido! Digite um endereço IPv4 válido.")

    # Solicita a porta utilizando nossa função anterior
    porta = ler_inteiro("Digite a porta do servidor: ", 1, 65535)

    # Solicita o nome do treinador
    while True:
        treinador = input("Digite o nome do treinador: ").strip()

        if treinador:
            break

        print("O nome do treinador não pode ficar vazio.")

    return ip, porta, treinador


def mostrar_catalogo(pokemons: list[dict]) -> None:
    """Mostra o catálogo de Pokémon disponíveis."""

    print("\n========== CATÁLOGO DE POKÉMON ==========")

    if not pokemons:
        print("Nenhum Pokémon disponível.")
        return

    # Cabeçalho da tabela
    print(f"{'ID':<4} {'NOME':<16} {'TIPO':<10} {'HP MÁX.':<8}")
    print("-" * 45)

    # Percorre todos os Pokémon
    for pokemon in pokemons:
        id_pokemon = pokemon.get("id", "?")
        nome = pokemon.get("nome", "Sem nome")
        tipo = pokemon.get("tipo", "Desconhecido")
        hp_max = pokemon.get("hp_max", "?")

        print(f"{id_pokemon:<4} {nome:<16} {tipo:<10} {hp_max:<8}")

        # Mostra os golpes do Pokémon
        print("  Golpes:")

        golpes = pokemon.get("golpes", [])

        if golpes:
            for indice, golpe in enumerate(golpes, start=1):
                print(
                    f"    {indice}. {golpe.get('nome', 'Sem nome')} "
                    f"| Dano: {golpe.get('dano', '?')} "
                    f"| Precisão: {golpe.get('precisao', '?')}%"
                )
        else:
            print("    Nenhum golpe cadastrado.")

        print()

    print("-" * 45)


def pedir_equipe(pokemons: list[dict]) -> list[int]:
    """Solicita três Pokémon diferentes para formar a equipe."""

    # Guarda os IDs disponíveis no catálogo
    ids_disponiveis = [pokemon["id"] for pokemon in pokemons]

    # Verifica se existem pelo menos três IDs diferentes
    if len(set(ids_disponiveis)) < 3:
        print("O catálogo precisa ter pelo menos 3 Pokémon diferentes.")
        return []

    equipe = []

    print("\n========== ESCOLHA SUA EQUIPE ==========")

    # Continua enquanto a equipe não tiver três Pokémon
    while len(equipe) < 3:

        id_escolhido = ler_inteiro(
            f"Escolha o ID do Pokémon {len(equipe) + 1}/3: ",
            min(ids_disponiveis),
            max(ids_disponiveis)
        )

        # Verifica se o ID existe no catálogo
        if id_escolhido not in ids_disponiveis:
            print("Esse ID não existe no catálogo!")
            continue

        # Verifica se o Pokémon já foi escolhido
        if id_escolhido in equipe:
            print("Você já escolheu esse Pokémon!")
            continue

        # Adiciona o ID à equipe
        equipe.append(id_escolhido)

        pokemon = next(
            pokemon for pokemon in pokemons
            if pokemon["id"] == id_escolhido
        )

        print(f"{pokemon['nome']} adicionado à equipe!")

    print("\nEquipe escolhida:", equipe)

    return equipe


def mostrar_estado(estado: dict) -> None:
    """Mostra o placar e os Pokémon ativos da batalha."""

    print("\n========== ESTADO DA BATALHA ==========")

    # Mostra o turno atual
    print(f"Turno: {estado.get('turno', '?')}")

    # Percorre os dois lados da batalha
    for chave, nome_lado in [
        ("jogador", "JOGADOR"),
        ("cpu", "CPU")
    ]:

        lado = estado.get(chave, {})

        if not isinstance(lado, dict):
            print(f"\nDados do {nome_lado} indisponíveis.")
            continue

        treinador = lado.get("treinador", nome_lado)
        vivos = lado.get("vivos", "?")

        print(f"\n========== {nome_lado} ==========")
        print(f"Treinador: {treinador}")
        print(f"Pokémon vivos: {vivos}/3")

        # Obtém a lista de Pokémon
        pokemons = lado.get("pokemons", [])

        # Obtém o índice do Pokémon ativo
        ativo_idx = lado.get("ativo")

        if not isinstance(pokemons, list) or not pokemons:
            print("Equipe não disponível.")
            continue

        if not isinstance(ativo_idx, int) or not 0 <= ativo_idx < len(pokemons):
            print("Índice do Pokémon ativo inválido.")
            continue

        # Busca o Pokémon que está lutando
        ativo = pokemons[ativo_idx]

        if not isinstance(ativo, dict):
            print("Dados do Pokémon ativo inválidos.")
            continue

        nome = ativo.get("nome", "Desconhecido")
        tipo = ativo.get("tipo", "?")
        hp = ativo.get("hp", "?")
        hp_max = ativo.get("hp_max", "?")

        # Identifica se o Pokémon está vivo
        if ativo.get("vivo") is True:
            situacao = "VIVO"
        elif ativo.get("vivo") is False:
            situacao = "DERROTADO"
        else:
            situacao = "Não informado"

        print(f"Pokémon ativo: {nome} ({tipo})")
        print(f"HP: {hp}/{hp_max}")
        print(f"Situação: {situacao}")

    print("\n" + "=" * 40)



def pedir_acao(estado: dict) -> dict:
    """Mostra o menu e solicita a ação do jogador."""

    jogador = estado.get("jogador", {})
    pokemons = jogador.get("pokemons", [])
    ativo_idx = jogador.get("ativo", 0)

    if (
        not isinstance(pokemons, list)
        or not isinstance(ativo_idx, int)
        or not 0 <= ativo_idx < len(pokemons)
    ):
        raise ValueError("Não foi possível identificar o Pokémon ativo.")

    pokemon_ativo = pokemons[ativo_idx]
    golpes = pokemon_ativo.get("golpes", [])

    # Obtém a quantidade de poções restantes
    pocoes = jogador.get("pocoes", 0)

    if not isinstance(pocoes, int) or pocoes < 0:
        raise ValueError("Quantidade de poções inválida.")

    print("\n========== SUA VEZ ==========")
    print(f"Pokémon ativo: {pokemon_ativo.get('nome', 'Desconhecido')}")

    # Mostra os golpes
    for indice, golpe in enumerate(golpes, start=1):
        print(
            f"{indice}. {golpe.get('nome', 'Sem nome')} "
            f"| Dano: {golpe.get('dano', '?')} "
            f"| Precisão: {golpe.get('precisao', '?')}%"
        )

    print("5. Trocar Pokémon")
    print(f"6. Usar poção ({pocoes} restantes)")

    # Repete a solicitação caso a ação não possa ser realizada
    while True:

        opcao = ler_inteiro("Escolha sua ação: ", 1, 6)

        # Ataque
        if 1 <= opcao <= 4:
            return {
                "tipo": "ACAO",
                "acao": "ATACAR",
                "golpe": opcao
            }

        # Troca
        elif opcao == 5:
            if not any(i != ativo_idx and p.get("vivo") is True for i, p in enumerate(pokemons)):
                print("Você não tem outro Pokémon vivo para trocar!")
                continue

            indice = pedir_troca(estado)

        # Poção
        elif opcao == 6:

            if pocoes <= 0:
                print("Você não possui poções restantes!")
                continue

            hp = pokemon_ativo.get("hp", 0)
            hp_max = pokemon_ativo.get("hp_max", 0)

            if hp >= hp_max:
                print("Seu Pokémon já está com HP cheio!")
                continue

            return {
                "tipo": "ACAO",
                "acao": "POCAO"
            }


def pedir_troca(estado: dict) -> int:
    """Solicita a troca para outro Pokémon vivo."""

    # Obtém os dados da equipe do jogador
    jogador = estado.get("jogador", {})
    pokemons = jogador.get("pokemons", [])
    ativo_idx = jogador.get("ativo")

    # Valida a lista de Pokémon
    if not isinstance(pokemons, list) or not pokemons:
        raise ValueError("Equipe de Pokémon inválida.")

    # Valida o índice do Pokémon ativo
    if (
        not isinstance(ativo_idx, int)
        or not 0 <= ativo_idx < len(pokemons)
    ):
        raise ValueError("Índice do Pokémon ativo inválido.")

    # Guarda apenas Pokémon vivos e diferentes do ativo
    disponiveis = []

    for indice, pokemon in enumerate(pokemons):

        if indice == ativo_idx:
            continue

        if isinstance(pokemon, dict) and pokemon.get("vivo") is True:
            disponiveis.append((indice, pokemon))

    # Verifica se existe algum Pokémon disponível
    if not disponiveis:
        raise ValueError("Não existem outros Pokémon vivos para trocar.")

    print("\n========== TROCAR POKÉMON ==========")
    print("Escolha um Pokémon vivo:")

    # Mostra somente os Pokémon disponíveis
    for opcao, (indice, pokemon) in enumerate(disponiveis, start=1):
        print(
            f"{opcao}. {pokemon.get('nome', 'Desconhecido')} "
            f"({pokemon.get('tipo', '?')}) "
            f"| HP: {pokemon.get('hp', '?')}/"
            f"{pokemon.get('hp_max', '?')}"
        )

    # Solicita a escolha
    opcao = ler_inteiro(
        "Escolha um Pokémon para trocar: ",
        1,
        len(disponiveis)
    )

    # Recupera o índice original da equipe
    indice_escolhido, pokemon_escolhido = disponiveis[opcao - 1]

    print(f"Você escolheu {pokemon_escolhido.get('nome', 'Desconhecido')}!")

    return indice_escolhido


def mostrar_eventos(eventos: list[dict]) -> None:
    """Mostra os acontecimentos de um turno da batalha."""

    print("\n========== EVENTOS DA BATALHA ==========")

    if not eventos:
        print("Nenhum evento registrado.")
        return

    # Percorre todos os eventos recebidos do servidor
    for evento in eventos:

        if not isinstance(evento, dict):
            print("Evento inválido recebido.")
            continue

        tipo_evento = evento.get("evento", "DESCONHECIDO")
        lado = evento.get("lado", "Desconhecido")

        # Evento de ataque bem-sucedido
        if tipo_evento == "ATAQUE":
            pokemon = evento.get("pokemon", "Desconhecido")
            golpe = evento.get("golpe", "Desconhecido")
            dano = evento.get("dano", 0)
            alvo = evento.get("alvo", "Desconhecido")
            hp = evento.get("alvo_hp", "?")
            multiplicador = evento.get("multiplicador", 1.0)

            print(
                f"{lado}: {pokemon} usou {golpe} contra {alvo}!"
            )
            print(
                f"Dano causado: {dano} | "
                f"Multiplicador: {multiplicador} | HP restante do alvo: {hp}"
            )

        # Evento de ataque errado
        elif tipo_evento == "ERROU":
            pokemon = evento.get("pokemon", "Desconhecido")
            golpe = evento.get("golpe", "Desconhecido")

            print(f"{lado}: {pokemon} usou {golpe}, mas errou o ataque!")

        # Evento de troca de Pokémon
        elif tipo_evento == "TROCA":
            de = evento.get("de", "Desconhecido")
            para = evento.get("para", "Desconhecido")
            forcada = evento.get("forcada", False)

            if forcada:
                print(
                    f"{lado}: {de} foi substituído à força por {para}!"
                )
            else:
                print(f"{lado}: trocou {de} por {para}!")

        # Evento de utilização de poção
        elif tipo_evento == "POCAO":
            pokemon = evento.get("pokemon", "Desconhecido")
            cura = evento.get("cura", 0)
            hp = evento.get("hp", "?")

            print(
                f"{lado}: usou uma poção em {pokemon}!"
            )
            print(f"HP recuperado: {cura} | HP atual: {hp}")

        # Evento de nocaute
        elif tipo_evento == "NOCAUTE":
            pokemon = evento.get("pokemon", "Desconhecido")

            print(f"{lado}: {pokemon} foi derrotado!")

        # Troca automática da CPU
        elif tipo_evento == "TROCA_AUTOMATICA":
            para = evento.get("para", "Desconhecido")

            print(f"{lado}: entrou automaticamente {para}!")

        else:
            print(f"Evento desconhecido: {tipo_evento}")

    print("=" * 42)


def mostrar_fim(msg: dict) -> None:
    """Mostra o resultado e o placar final da partida."""

    if not isinstance(msg, dict):
        print("Mensagem final inválida.")
        return

    print("\n========== FIM DE JOGO ==========")

    resultado = msg.get("resultado", "DESCONHECIDO")
    turnos = msg.get("turnos", "?")

    # Identifica o resultado da partida
    if resultado == "[VITORIA]":
        print("PARABÉNS! VOCÊ VENCEU A BATALHA!")

    elif resultado == "[DERROTA]":
        print("VOCÊ FOI DERROTADO!")

    else:
        print(f"Resultado desconhecido: {resultado}")

    print(f"Total de turnos: {turnos}")

    # Mostra o estado final das duas equipes
    estado = msg.get("estado")

    if isinstance(estado, dict):
        print("\n========== PLACAR FINAL ==========")
        mostrar_estado(estado)

    else:
        print("Estado final da batalha indisponível.")

    print("\nObrigado por jogar Pokémon Arena!")
    print("=" * 35)
