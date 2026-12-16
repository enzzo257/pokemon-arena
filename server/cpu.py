import random


def sortear_equipe_cpu(pokedex, rng=random):
    return rng.sample(list(pokedex), 3)


def escolher_golpe_cpu(atacante, alvo, rng=random):
    if rng.random() < 0.2:
        return rng.randrange(len(atacante.base.golpes))
    melhor = 0
    melhor_valor = -1
    for i, golpe in enumerate(atacante.base.golpes):
        valor = golpe.dano * golpe.precisao / 100
        if valor > melhor_valor:
            melhor = i
            melhor_valor = valor
    return melhor