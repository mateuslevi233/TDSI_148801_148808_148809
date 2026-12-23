"""
utilizador.py - Classe Utilizador

Representa a conta de um utilizador: username, hash da password, salt e a
lista das suas notas (objetos da classe Nota).
A password verdadeira NUNCA é guardada aqui, apenas o seu hash.
"""

from nota import Nota


class Utilizador:#Vai buscar a classe Nota, porque cada utilizador guarda notas, e cria o modelo da ficha

    def __init__(self, username, hashPassword, salt):
        self.setUsername(username)
        self.setHashPassword(hashPassword)
        self.setSalt(salt)
        self.__notas = []#Corre quando se cria uma conta. Preenche os três primeiros campos com os setters e começa com uma lista de notas vazia, porque uma conta nova ainda não tem nenhuma

    # ---------- Getters ----------

    def getUsername(self):
        return self.__username

    def getHashPassword(self):
        return self.__hashPassword      #Os três primeiros devolvem o username, a hash e o salt

    def getSalt(self):
        return self.__salt

    def getNotas(self):
        return self.__notas.copy()#Devolve uma cópia da lista

    # ---------- Setters ----------

    def setUsername(self, username):
        if not isinstance(username, str) or username.strip() == "":
            raise ValueError("O username não pode estar vazio.")      #Se não for texto ou estiver vazio, dá erro e não guarda. Se estiver bem, guarda sem espaços nas pontas.
        self.__username = username.strip()

    def setHashPassword(self, hashPassword):
        if not isinstance(hashPassword, str) or hashPassword == "":
            raise ValueError("A hash da password não pode estar vazia.")
        self.__hashPassword = hashPassword
                                                                            #mesma verificação, mas sem o strip()
    def setSalt(self, salt):
        if not isinstance(salt, str) or salt == "":
            raise ValueError("O salt não pode estar vazio.")
        self.__salt = salt

    # ---------- Método operativo ----------

    def adicionarNota(self, nota):
        # Garante que a lista só contém objetos do tipo Nota
        if not isinstance(nota, Nota):
            raise TypeError("Só é possível adicionar objetos do tipo Nota.")
        self.__notas.append(nota)
        # Se não for, dá erro. Se for, o append junta-a ao fim da lista.

    # ---------- Métodos especiais e de conversão ----------
    #utilizador em texto
    def __str__(self):
        return f"Utilizador: {self.__username} | Notas guardadas: {len(self.__notas)}"
                                                                #conta as notas
       #preparar para gravar
    def to_dict(self):
        # Converte cada objeto Nota em dicionário e junta-os numa lista
        listaNotas = []
        for nota in self.__notas:
            listaNotas.append(nota.to_dict())#Depois devolve um dicionário com a hash, o salt e essa lista
            #É preciso converter também as notas, porque elas próprias são objetos e o JSON não as sabe gravar

        # O username não entra aqui porque, no cofre.json, ele é a CHAVE
        # do dicionário "utilizadores" (tal como no exemplo do enunciado).
        return {
            "hash_password": self.__hashPassword,
            "salt": self.__salt,
            "notas": listaNotas
        }

    @staticmethod#esta função não precisa de um objeto para funcionar
        #voltar a criar ao ler
    def from_dict(username, dicionario):
        # Reconstrói o utilizador e todas as suas notas a partir do JSON
        utilizador = Utilizador(username, dicionario["hash_password"], dicionario["salt"])#Cria o utilizador, ainda sem notas
        for dadosNota in dicionario["notas"]:
            utilizador.adicionarNota(Nota.from_dict(dadosNota))#Recria cada nota e junta-a ao utilizador
        return utilizador#Devolve o utilizador completo
