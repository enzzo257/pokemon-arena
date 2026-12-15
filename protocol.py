import json

#mensagens
ENTRAR = "ENTRAR"
CATALOGO = "CATALOGO"
EQUIPE = "EQUIPE"
INICIO_BATALHA = "INICIO_BATALHA"
ACAO = "ACAO"
SOLICITAR_TROCA = "SOLICITAR_TROCA"
RESULTADO_TURNO = "RESULTADO_TURNO"
ERRO = "ERRO"
FIM = "FIM"

#acoes
ATACAR = "ATACAR"
TROCAR = "TROCAR"
POCAO = "POCAO"

#Lados da batalha
JOGADOR = "JOGADOR"
CPU = "CPU"

class protocoloError(Exception):
    pass

class conexao:
    def __init__(self,sock):
        self.sock = sock
        self.arquivo = sock.makefile("r", encoding = "utf-8")

    def enviar(self,msg: dict) -> None:
        
        try:
            mensagem = json.dumps(msg, ensure_ascii=False) + "\n"
            self.sock.sendall(mensagem.encode("utf-8"))

        except (TypeError, ValueError, OSError) as erro:
            raise protocoloError("Não foi possível enviar a mensagem.") from erro

    def receber(self) -> dict | None:

        try:
            linha = self.arquivo.readline()

            if not linha:
                return None

            mensagem = json.loads(linha)

            if not isinstance(mensagem, dict):
                raise protocoloError("A mensagem recebida não é um objeto JSON.")
            return mensagem

        except (json.JSONDecodeError, UnicodeDecodeError) as erro:
             raise protocoloError("A mensagem recebida contém JSON inválido.") from erro

    def fechar(self) -> None:
        """Fecha o arquivo de leitura e o socket."""
        try:
            self.arquivo.close()
        finally:
            self.sock.close()

    def erro(codigo: str, mensagem: str) -> dict:
        return {
            "tipo": ERRO,
            "codigo": codigo,
            "mensagem": mensagem
    }



