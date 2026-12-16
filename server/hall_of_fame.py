import json
from datetime import datetime


def ler_hall(caminho="hall_da_fama.json"):
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return dados if isinstance(dados, list) else []


def registrar_partida(vencedor, treinador, equipe, turnos, caminho="hall_da_fama.json"):
    hall = ler_hall(caminho)
    hall.append({
        "data": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "vencedor": vencedor,
        "treinador": treinador,
        "equipe": equipe,
        "turnos": turnos,
    })
    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(hall, arquivo, ensure_ascii=False, indent=2)