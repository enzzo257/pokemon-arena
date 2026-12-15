
class SessaoJogo:

    def __init__(self, conexao, pokedex):
        self.conexao = conexao
        self.pokedex = pokedex

    def executar(self):
        print("Sessão provisória iniciada!")

        self.conexao.enviar({
            "tipo": "ERRO",
            "codigo": "MENSAGEM_INESPERADA",
            "mensagem": "Sessão de jogo ainda não implementada."
        })
