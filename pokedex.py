from dataclasses import dataclass
import json

@dataclass
class Golpe:
    nome: str
    dano: int
    precisao: int

@dataclass
class PokemonBase:
    id: int
    nome: str
    tipo: str
    hp_max: int
    golpes: list[Golpe]

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "tipo": self.tipo,
            "hp_max": self.hp_max,
            "golpes": [
                {
                    "nome": golpe.nome,
                    "dano": golpe.dano,
                    "precisao": golpe.precisao
                }
                for golpe in self.golpes
            ]
        }


    def carregar_pokedex(caminho: str = "server/pokedex.json") -> dict[int, PokemonBase]:
        """Carrega e valida os dados da Pokédex."""

        try:
            with open(caminho, "r", encoding="utf-8") as arquivo:
                dados = json.load(arquivo)

        except (FileNotFoundError, json.JSONDecodeError) as erro:
            raise ValueError("Não foi possível carregar a Pokédex.") from erro

        if not isinstance(dados, dict) or "pokemons" not in dados:
            raise ValueError("Formato inválido da Pokédex.")

        lista_pokemons = dados["pokemons"]

        if not isinstance(lista_pokemons, list) or len(lista_pokemons) != 10:
            raise ValueError("A Pokédex precisa ter exatamente 10 Pokémon.")

        pokedex = {}

        for dados_pokemon in lista_pokemons:
            if not isinstance(dados_pokemon, dict):
                raise ValueError("Dados de Pokémon inválidos.")

            try:
                id_pokemon = dados_pokemon["id"]
                nome = dados_pokemon["nome"]
                tipo = dados_pokemon["tipo"]
                hp_max = dados_pokemon["hp_max"]
                lista_golpes = dados_pokemon["golpes"]

                if type(id_pokemon) is not int or not 1 <= id_pokemon <= 10:
                    raise ValueError("ID inválido.")

                if id_pokemon in pokedex:
                    raise ValueError("Existem IDs repetidos.")

                if not isinstance(nome, str) or not nome.strip():
                    raise ValueError("Nome inválido.")

                if tipo not in ("FOGO", "PLANTA", "AGUA", "NORMAL"):
                    raise ValueError("Tipo de Pokémon inválido.")

                if type(hp_max) is not int or not 80 <= hp_max <= 130:
                    raise ValueError("HP máximo inválido.")

                if not isinstance(lista_golpes, list) or len(lista_golpes) != 4:
                    raise ValueError("Cada Pokémon precisa ter 4 golpes.")

                golpes = []

                for dados_golpe in lista_golpes:
                    if not isinstance(dados_golpe, dict):
                        raise ValueError("Dados de golpe inválidos.")

                    nome_golpe = dados_golpe["nome"]
                    dano = dados_golpe["dano"]
                    precisao = dados_golpe["precisao"]

                    if not isinstance(nome_golpe, str) or not nome_golpe.strip():
                        raise ValueError("Nome de golpe inválido.")

                    if type(dano) is not int or not 10 <= dano <= 50:
                        raise ValueError("Dano inválido.")

                    if type(precisao) is not int or not 50 <= precisao <= 100:
                        raise ValueError("Precisão inválida.")

                    golpes.append(Golpe(nome_golpe, dano, precisao))

                pokedex[id_pokemon] = PokemonBase(
                    id_pokemon, nome, tipo, hp_max, golpes
                )

            except KeyError as erro:
                raise ValueError("Faltam campos obrigatórios na Pokédex.") from erro

        return pokedex



    def catalogo_para_json(pokedex) -> list[dict]:

        return [
            pokemon.to_dict()
            for pokemon in pokedex.values()
        ]



    def validar_equipe_ids(ids, pokedex) -> tuple[bool, str]:

        if not isinstance(ids, list) or len(ids) != 3:
            return False, "A equipe precisa ter exatamente 3 Pokémon."

        for id_pokemon in ids:
            if type(id_pokemon) is not int:
                return False, "Os IDs precisam ser números inteiros."

        if len(set(ids)) != 3:
            return False, "Não é permitido repetir Pokémon."

        for id_pokemon in ids:
            if id_pokemon not in pokedex:
                return False, f"Pokémon com ID {id_pokemon} não existe."

        return True, "Equipe válida!"

    
