# Pokémon Arena

Arena de batalha Pokémon 3v3 por turnos, jogada pelo terminal. O jogo usa o modelo cliente-servidor: um cliente se conecta a um servidor por **sockets TCP** e os dois trocam mensagens em **JSON**. O servidor é o árbitro da partida e o jogador enfrenta a CPU.

## Integrantes

| Nome completo | Responsabilidade |
|---|---|
| GUSTAVO SANTANA MARTINS | Motor de batalha (`battle.py`), sessão de jogo (`session.py`), CPU (`cpu.py`), hall da fama (`hall_of_fame.py`) e README |
| ENZZO MAURICIO COSTA | Protocolo (`common/protocol.py`), Pokédex (`pokedex.py`) e servidor (`server.py`) |
| JONE MAURICIO COSTA FILHO | Interface do terminal (`client/ui.py`) e testes (`tests/test_battle.py`) |
| ARTUR RIBEIRO DE CARVALHO | Cliente (`client/client.py`), `pokedex.json`, bot de teste (`tests/bot_cliente.py`) e repositório |

## Requisitos

- Python 3.10 ou superior
- Apenas a biblioteca padrão (não é preciso instalar nada)
- Recomendado: ambiente virtual (`python -m venv .venv`), como explicado abaixo

## Como executar

Todos os comandos são executados na pasta raiz do projeto (`pokemon-arena`).

### 0. Crie e ative o ambiente virtual

O projeto usa só a biblioteca padrão do Python, mas é recomendado rodar dentro de um ambiente virtual (`.venv`) para não misturar com o Python do sistema.

**Windows (PowerShell):**

```
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Se o PowerShell bloquear o script de ativação, libere só para a janela atual e ative de novo:

```
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

**Windows (CMD):**

```
python -m venv .venv
.venv\Scripts\activate.bat
```

**Linux / macOS:**

```
python3 -m venv .venv
source .venv/bin/activate
```

Quando o ambiente estiver ativo, o terminal mostra `(.venv)` no início da linha. Não há dependências para instalar. Para sair do ambiente, use `deactivate`.

Cada terminal novo (o do servidor e o do cliente) precisa ativar o ambiente antes dos comandos abaixo.

**1. Inicie o servidor (terminal 1):**

```
python -m server.server
```

O servidor pergunta o IP e a porta. Para jogar na mesma máquina, use `127.0.0.1` e `5000`.

**2. Inicie o cliente (terminal 2):**

```
python -m client.client
```

O cliente pergunta o IP e a porta do servidor (os mesmos do passo 1) e o nome do treinador. Em seguida mostra o catálogo e pede a escolha de 3 Pokémon.

Para jogar em duas máquinas, o servidor usa o IP da própria máquina na rede local (por exemplo `192.168.0.10`) e o cliente informa esse IP.

**Testes automáticos:**

```
python -m unittest tests.test_battle -v
```

**Bot de teste** (com o servidor já aberto):

```
python -m tests.bot_cliente
```

O bot joga uma partida sozinha, envia uma ação inválida de propósito e mostra o resultado.

## Estrutura do projeto

```
pokemon-arena/
├── common/
│   └── protocol.py        constantes das mensagens, Conexao (JSON por linha), erro()
├── server/
│   ├── server.py          abre o socket e aceita o cliente
│   ├── session.py         fluxo da partida pela rede
│   ├── battle.py          regras da batalha (não usa rede)
│   ├── cpu.py             sorteio do time e escolha de golpes da CPU
│   ├── pokedex.py         carrega e valida o pokedex.json
│   ├── pokedex.json       os 10 Pokémon e seus golpes
│   └── hall_of_fame.py    grava as partidas em hall_da_fama.json
├── client/
│   ├── client.py          lógica do cliente
│   └── ui.py              telas, cores e animações do terminal
├── tests/
│   ├── test_battle.py     testes automáticos
│   └── bot_cliente.py     cliente automático
└── hall_da_fama.json      histórico das partidas
```

## Regras do jogo

1. O jogador escolhe **3 Pokémon** do catálogo de 10. O servidor sorteia **3 Pokémon** diferentes para a CPU.
2. Em cada turno o jogador escolhe uma ação:
   - **Atacar:** usa um dos 4 golpes do Pokémon ativo.
   - **Trocar:** coloca outro Pokémon vivo em campo. Trocar gasta o turno.
   - **Poção:** cura 35 HP do Pokémon ativo, sem passar do HP máximo. Cada jogador tem **2 poções**. Não dá para usar com o HP cheio.
3. O jogador age primeiro. Depois a CPU ataca, escolhendo o golpe de maior dano esperado, e em 20% das vezes um golpe aleatório.
4. Cada golpe tem **dano** e **precisão**. Se o sorteio for maior que a precisão, o golpe erra.
5. **Vantagem elemental:** FOGO vence PLANTA, PLANTA vence AGUA e AGUA vence FOGO. O dano é multiplicado por **1.5** quando há vantagem e por **0.5** quando há desvantagem. NORMAL é neutro. O dano é arredondado para cima a partir de 0,5.
6. Quando o Pokémon da CPU é nocauteado, o próximo entra automaticamente e a CPU não ataca naquele turno.
7. Quando o Pokémon do jogador é nocauteado, o servidor pede uma troca. Essa troca não gasta turno e a CPU não ataca.
8. A partida termina com `[VITORIA]` quando todos os Pokémon da CPU são nocauteados, ou com `[DERROTA]` quando todos os do jogador são nocauteados.
9. Ao fim da partida o servidor grava o resultado em `hall_da_fama.json`.

### Pokémon disponíveis

| ID | Nome | Tipo | HP |
|---|---|---|---|
| 1 | Charmander | FOGO | 100 |
| 2 | Vulpix | FOGO | 95 |
| 3 | Growlithe | FOGO | 110 |
| 4 | Bulbasaur | PLANTA | 100 |
| 5 | Oddish | PLANTA | 90 |
| 6 | Bellsprout | PLANTA | 105 |
| 7 | Squirtle | AGUA | 100 |
| 8 | Psyduck | AGUA | 95 |
| 9 | Poliwag | AGUA | 85 |
| 10 | Pidgey | NORMAL | 90 |

## Protocolo de mensagens

Cada mensagem é um objeto JSON em **uma linha**, terminada por `\n`. O campo `"tipo"` identifica a mensagem. Os exemplos abaixo estão abreviados com `...`.

### Fluxo

```
Cliente                         Servidor
   |--- ENTRAR ------------------->|
   |<-------------- CATALOGO ------|
   |--- EQUIPE ------------------->|
   |<---------- INICIO_BATALHA ----|
   |--- ACAO --------------------->|   (repete a cada turno)
   |<--------- RESULTADO_TURNO ----|
   |<--------- SOLICITAR_TROCA ----|   (só se o Pokémon ativo caiu)
   |--- ACAO (TROCAR) ------------>|
   |<------------------- FIM ------|
```

### Cliente → servidor

**ENTRAR** informa o nome do treinador.

```json
{"tipo": "ENTRAR", "treinador": "Ash"}
```

**EQUIPE** envia os IDs de 3 Pokémon diferentes.

```json
{"tipo": "EQUIPE", "ids": [1, 4, 7]}
```

**ACAO** tem três formas:

```json
{"tipo": "ACAO", "acao": "ATACAR", "golpe": 1}
{"tipo": "ACAO", "acao": "TROCAR", "indice": 1}
{"tipo": "ACAO", "acao": "POCAO"}
```

`golpe` vai de 1 a 4. `indice` é a posição do Pokémon na equipe do jogador, começando em 0.

### Servidor → cliente

**CATALOGO** lista os Pokémon disponíveis.

```json
{"tipo": "CATALOGO", "pokemons": [
  {"id": 1, "nome": "Charmander", "tipo": "FOGO", "hp_max": 100,
   "golpes": [{"nome": "Brasa", "dano": 25, "precisao": 100}, ...]},
  ...
]}
```

**INICIO_BATALHA** mostra o time da CPU (só os nomes) e o estado inicial.

```json
{"tipo": "INICIO_BATALHA", "equipe_cpu": ["Squirtle", "Vulpix", "Bulbasaur"], "estado": {...}}
```

**RESULTADO_TURNO** traz os eventos do turno e o estado atualizado.

```json
{"tipo": "RESULTADO_TURNO", "turno": 1,
 "eventos": [
   {"evento": "ATAQUE", "lado": "JOGADOR", "pokemon": "Charmander", "golpe": "Brasa",
    "acertou": true, "dano": 13, "multiplicador": 0.5, "alvo": "Squirtle", "alvo_hp": 87},
   {"evento": "ERROU", "lado": "CPU", "pokemon": "Squirtle", "golpe": "Hidro Bomba",
    "acertou": false, "dano": 0}
 ],
 "estado": {...}}
```

**SOLICITAR_TROCA** é enviado depois do `RESULTADO_TURNO` quando o Pokémon ativo do jogador foi nocauteado. O cliente deve responder com `ACAO` do tipo `TROCAR`.

```json
{"tipo": "SOLICITAR_TROCA", "estado": {...}}
```

**FIM** encerra a partida.

```json
{"tipo": "FIM", "resultado": "[VITORIA]", "turnos": 14, "estado": {...}}
```

**ERRO** é enviado quando uma mensagem é rejeitada. A conexão continua aberta.

```json
{"tipo": "ERRO", "codigo": "ACAO_INVALIDA", "mensagem": "Golpe inválido (use 1 a 4)."}
```

| Código | Quando acontece |
|---|---|
| `JSON_INVALIDO` | A linha recebida não é um JSON válido |
| `MENSAGEM_INESPERADA` | A mensagem não faz sentido naquele momento do fluxo |
| `EQUIPE_INVALIDA` | IDs repetidos, fora do catálogo ou em quantidade diferente de 3 |
| `ACAO_INVALIDA` | Golpe inexistente, troca para Pokémon morto ou ativo, poção sem uso ou com HP cheio |

### Eventos de `RESULTADO_TURNO`

| Evento | Campos principais |
|---|---|
| `ATAQUE` | `lado`, `pokemon`, `golpe`, `acertou`, `dano`, `multiplicador`, `alvo`, `alvo_hp` |
| `ERROU` | `lado`, `pokemon`, `golpe`, `acertou`, `dano` |
| `TROCA` | `lado`, `de`, `para`, `forcada` (`true` quando foi pedida por `SOLICITAR_TROCA`) |
| `POCAO` | `lado`, `pokemon`, `cura`, `hp` |
| `NOCAUTE` | `lado`, `pokemon` |
| `TROCA_AUTOMATICA` | `lado`, `para` (a CPU coloca o próximo Pokémon em campo) |

### Objeto `estado`

```json
{
  "turno": 1,
  "jogador": {
    "treinador": "Ash", "ativo": 0, "pocoes": 2, "vivos": 3,
    "pokemons": [
      {"nome": "Charmander", "tipo": "FOGO", "hp": 100, "hp_max": 100, "vivo": true,
       "golpes": [{"nome": "Brasa", "dano": 25, "precisao": 100}, ...]},
      ...
    ]
  },
  "cpu": {
    "treinador": "CPU", "ativo": 0, "pocoes": 0, "vivos": 3,
    "pokemons": [
      {"nome": "Squirtle", "tipo": "AGUA", "hp": 87, "hp_max": 100, "vivo": true},
      ...
    ]
  }
}
```

`ativo` é o índice do Pokémon em campo. Os golpes só aparecem no time do jogador.

## Hall da Fama

Ao fim de cada partida o servidor acrescenta um registro em `hall_da_fama.json`:

```json
{
  "data": "2026-12-16 12:00:00",
  "vencedor": "JOGADOR",
  "treinador": "Ash",
  "equipe": ["Charmander", "Bulbasaur", "Squirtle"],
  "turnos": 14
}
```

## Funcionalidades extras

- Vantagem elemental entre FOGO, PLANTA e AGUA (multiplicadores 1.5 e 0.5).
- Poções de cura (35 HP, 2 por partida).
- Hall da Fama em `hall_da_fama.json`.
- Catálogo em cartões coloridos e animação dos ataques no terminal.
- Troca forçada quando o Pokémon ativo é nocauteado.
- Testes automáticos e bot de teste.