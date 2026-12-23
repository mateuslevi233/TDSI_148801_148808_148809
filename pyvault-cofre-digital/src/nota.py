"""
nota.py - Classe Nota

Representa UMA nota secreta de um utilizador.
A nota só conhece o título e o conteúdo já CIFRADOS: o texto original nunca é
guardado no objeto, por isso também nunca pode ir parar ao disco por engano.
"""


class Nota: #Cria o modelo da ficha, ainda em branco. Cada nota que o utilizador escreve é uma ficha preenchida, ou seja, um objeto

    def __init__(self, tituloCifrado, conteudoCifrado):
        # Os dois underscores (__) tornam os atributos privados: fora da classe
        # só se acede a eles através dos getters e setters (encapsulamento).
        # O construtor usa os setters para aproveitar a validação deles.
        self.setTituloCifrado(tituloCifrado)
        self.setConteudoCifrado(conteudoCifrado)
        #Corre sozinho quando se cria uma nota
        #O self é esta nota que está a ser criada.

    # ---------- Getters (ler os atributos) ----------

    def getTituloCifrado(self):
        return self.__tituloCifrado
                                    #Devolve o título. É preciso porque o __ torna o campo privado: fora da classe não se chega a ele diretamente, tem de se pedir
    def getConteudoCifrado(self):
        return self.__conteudoCifrado

    # ---------- Setters (alterar os atributos, com validação) ----------

    def setTituloCifrado(self, tituloCifrado):
        # isinstance confirma o tipo: protege contra um cofre.json mal formado
        if not isinstance(tituloCifrado, str) or tituloCifrado == "":
            raise ValueError("O título cifrado não pode estar vazio.")
        self.__tituloCifrado = tituloCifrado

    def setConteudoCifrado(self, conteudoCifrado):
                #se não for texto               #ou se estiver vazio
        if not isinstance(conteudoCifrado, str) or conteudoCifrado == "":
            raise ValueError("O conteúdo cifrado não pode estar vazio.")
            #provoca um erro e pára ali, por isso o valor mau não é guardado
        self.__conteudoCifrado = conteudoCifrado #se passou na verificação, guarda o valor

    # ---------- Métodos especiais e de conversão ----------

    def __str__(self):
        # Chamado automaticamente por print(nota) ou str(nota).
        # A nota não tem a password, logo não consegue mostrar o texto original:
        # mostra só o início do título cifrado, para a identificar.
        return f"Nota secreta (título cifrado: {self.__tituloCifrado[:15]}...)" #O [:15] corta o texto e fica só com os primeiros 15 caracteres, porque o título cifrado é muito comprido

    def to_dict(self):
        # O módulo json não sabe gravar objetos nossos, só dicionários, listas,
        # textos e números. Este método faz essa conversão.
        return {
            "titulo_cifrado": self.__tituloCifrado,
            "conteudo_cifrado": self.__conteudoCifrado
        }

    @staticmethod #esta função não precisa de um objeto
        #de dicionário para objeto
    def from_dict(dicionario):
        return Nota(dicionario["titulo_cifrado"], dicionario["conteudo_cifrado"])
        #pega no que foi lido do ficheiro e cria uma Nota