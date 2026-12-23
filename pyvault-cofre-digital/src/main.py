"""
main.py - PyVault: Cofre Digital em CLI

Ficheiro principal: menus, registo, login, notas e leitura/escrita do cofre.

Estrutura dos dados em memória:
    dados = {"utilizadores": {"ana_silva": <objeto Utilizador>, ...}}
Ao gravar, cada objeto é convertido em dicionário com o método to_dict().

Para executar:  python main.py
"""
#usar código que está noutro ficheiro
import json  #lê e grava o cofre
import os    #trata de pastas e ficheiros
import time  #dá a hora

from cryptography.fernet import InvalidToken 

import segurancaHelper
from gestorThreads import TemporizadorBloqueio, limpar_ecra
from nota import Nota
from utilizador import Utilizador

# ---------- Constantes ----------

# O caminho é calculado a partir da localização deste ficheiro (e não da pasta
# onde o terminal está aberto), por isso o cofre é sempre encontrado.
PASTA_SRC = os.path.dirname(os.path.abspath(__file__))#descobre a pasta onde está o main.py
PASTA_DATA = os.path.join(PASTA_SRC, "..", "data")#sai dessa pasta e entra na data
FICHEIRO_COFRE = os.path.join(PASTA_DATA, "cofre.json") # o caminho completo do cofre.json
#Estão em maiúsculas porque é a convenção para o que não muda
MAX_TENTATIVAS = 3
SEGUNDOS_BLOQUEIO = 30
TAMANHO_MIN_PASSWORD = 8
LARGURA = 40 #tamanho das linhas

# Contador de falhas consecutivas. Fica fora da função de login para não voltar
# a zero de cada vez que se regressa ao menu. Está num dicionário porque assim
# a função pode alterar o valor sem precisar da instrução "global".
tentativas = {"falhadas": 0}


# ---------- Funções auxiliares de interface ----------

def mostrarCabecalho(titulo):
    """Limpa o ecrã e mostra o título do menu ou da operação."""
    limpar_ecra()
    print("=" * LARGURA)
    print(titulo.center(LARGURA))
    print("=" * LARGURA)


def pausar():
    """Pausa para o utilizador conseguir ler a mensagem ."""
    # Sem esta pausa, o limpar_ecra() do menu seguinte apagava logo a mensagem
    input("\nPrima ENTER para continuar...")


# ---------- Leitura e escrita do ficheiro ----------

def carregarDados():
    """
    Lê o cofre.json e devolve o dicionário principal.
    Devolve None se o ficheiro existir mas não puder ser aberto.
    """
    dados = {"utilizadores": {}} #Cria um cofre vazio em memória. É aqui que vão entrar os utilizadores lidos do ficheiro.

    try:                               #faz com que os acentos sejam bem lidos tais como á, à entre outros
        with open(FICHEIRO_COFRE, "r", encoding="utf-8") as ficheiro:
            conteudo = json.load(ficheiro)
            #Transforma o texto do ficheiro num dicionário Python
        #Percorre os utilizadores um a um. O .items() dá duas coisas de cada vez: o nome (username) e os dados dele (info: hash, salt e notas)
        for username, info in conteudo["utilizadores"].items():
            dados["utilizadores"][username] = Utilizador.from_dict(username, info)
        #Transforma esses dados num objeto Utilizador e guarda-o em dados, com o username como chave.
        return dados
        #devolve tudo ao main()
    except FileNotFoundError:
        return {"utilizadores": {}}
        #Se o ficheiro ainda não existir, como na primeira vez que se usa o programa, devolve um cofre vazio em vez de dar erro
    

    except (ValueError, KeyError, TypeError, AttributeError):
        # O ficheiro existe mas não é JSON válido ou não tem a estrutura certa.
        # Muda-se o nome em vez de o apagar, para não perder dados.
        copia = os.path.join(PASTA_DATA, f"cofre_corrompido_{int(time.time())}.json")
        #Prepara um nome novo para o ficheiro estragado, o número vem da hora atual, para o nome não se repetir.
        try:
            os.replace(FICHEIRO_COFRE, copia)#Muda o nome do ficheiro. Não o apaga, porque ainda pode dar para recuperar alguma coisa.
        except OSError:
            print("[ERRO] O cofre.json está danificado e não pode ser movido.")
            return None #Se nem o nome conseguir mudar, avisa e devolve None, e o main() termina o programa
        print("[AVISO] O cofre.json estava danificado.")
        print(f"        Foi guardado como {os.path.basename(copia)}.")
        pausar()
        return {"utilizadores": {}} #Se conseguiu, avisa, espera pelo ENTER e começa com um cofre vazio. O basename mostra só o nome do ficheiro, sem o caminho todo.

    except OSError as erro:#OSError é um erro do sistema, como não ter permissão para abrir o ficheiro. O as erro guarda a mensagem, para a mostrar no ecrã.
        print(f"[ERRO] Não foi possível abrir o cofre: {erro}")
        return None #Aqui não se começa com um cofre vazio: os dados verdadeiros ainda podem estar bons, e a próxima gravação apagava-os


def guardarDados(dados):
    """Grava o dicionário principal no cofre.json. Devolve True se conseguiu."""
    # Converte os objetos em dicionários simples, que o json consegue gravar
    conteudo = {"utilizadores": {}}
    for username, utilizador in dados["utilizadores"].items(): #Cria um dicionário vazio e percorre os utilizadores um a um
        conteudo["utilizadores"][username] = utilizador.to_dict() #O to_dict() transforma cada objeto num dicionário, porque o JSON não sabe gravar objetos nossos

    # Escreve-se primeiro num ficheiro temporário e só depois se troca pelo
    # verdadeiro. Se o programa falhar a meio, o cofre anterior fica intacto.
    temporario = FICHEIRO_COFRE + ".tmp"
    try:                       #se já existir, não dês erro
        os.makedirs(PASTA_DATA, exist_ok=True)  # cria a pasta data se faltar
        with open(temporario, "w", encoding="utf-8") as ficheiro:
            # indent=4 torna o ficheiro legível; ensure_ascii=False mantém acentos
         json.dump(conteudo, ficheiro, indent=4, ensure_ascii=False)
        #Escreve o dicionário no ficheiro
        os.replace(temporario, FICHEIRO_COFRE) #Troca o cofre antigo pelo novo e devolve
        return True
    except OSError as erro:
        print(f"[ERRO] Não foi possível gravar o cofre: {erro}")
        return False #Se falhar, por exemplo com o disco cheio, mostra o erro e devolve False


# ---------- Registo e login ----------

def registarUtilizador(dados):
    """Cria uma nova conta, depois de validar o username e a password."""
    mostrarCabecalho("REGISTO DE UTILIZADOR")

    # lower() faz com que "Ana" e "ana" sejam a mesma conta
    username = input("Username: ").strip().lower()
                                   #tira os espaços das pontas
    if username == "" or " " in username:
        print("[ERRO] O username não pode estar vazio nem ter espaços.")
        return
    if username in dados["utilizadores"]:
        print("[ERRO] Esse username já está registado.")
        return

    # A função do módulo de segurança mostra • em vez dos caracteres escritos
    password = segurancaHelper.pedir_password_com_asteriscos(
        f"Password (mínimo {TAMANHO_MIN_PASSWORD} caracteres): ")
    if len(password) < TAMANHO_MIN_PASSWORD:
        print("[ERRO] A password é demasiado curta.")
        return
    # Pede-se duas vezes porque, ao escrever às escuras, é fácil enganar-se
    confirmacao = segurancaHelper.pedir_password_com_asteriscos("Confirme a password: ")
    if password != confirmacao:
        print("[ERRO] As passwords não coincidem.")
        return

    # A função devolve um tuplo com dois valores: a hash(um código feito a partir da password, que não dá para reverter) e o salt (aleatório e
    # diferente para cada utilizador). A password em si nunca é guardada.
    hashPassword, salt = segurancaHelper.criar_hash_password(password)
    dados["utilizadores"][username] = Utilizador(username, hashPassword, salt)
    #Cria o objeto Utilizador e guarda-o em memória. Leva a hash e o salt, nunca a password

    if guardarDados(dados): # devolve true se conseguiu gravar em disco, False se falhou
        print(f"[OK] Utilizador '{username}' registado com sucesso.")
    else:
        # Se não ficou em disco, desfaz-se o registo também em memória
        del dados["utilizadores"][username]


def autenticarUtilizador(dados, bloqueio):
    """
    Faz UMA tentativa de login.
    Devolve (username, password) se correr bem ou (None, None) se falhar.
    A password é devolvida porque é necessária para cifrar e decifrar as notas.
    """
    mostrarCabecalho("INICIAR SESSÃO")

    # Se houver bloqueio ativo, nem sequer se pedem as credenciais
    if bloqueio.esta_bloqueado():
        print("[BLOQUEADO] O login está temporariamente bloqueado.")
        print(f"O bloqueio dura {SEGUNDOS_BLOQUEIO} segundos. Aguarde e tente de novo.")
        return None, None #nada

    username = input("Username: ").strip().lower()
    password = segurancaHelper.pedir_password_com_asteriscos("Password: ")

    # get() devolve None se o username não existir, em vez de dar erro
    utilizador = dados["utilizadores"].get(username)

    if utilizador is not None and segurancaHelper.verificar_password(
            password, utilizador.getHashPassword(), utilizador.getSalt()):#Só entra se as duas condições forem verdade: o utilizador existe e a password está certa. 
                                                                        #O verificar_password calcula a hash da password escrita e compara-a com a hash guardada.
        tentativas["falhadas"] = 0  # sucesso: as falhas deixam de ser consecutivas
        print(f"[OK] Bem-vindo(a), {username}!")
        return username, password #A password é devolvida porque é precisa para cifrar e decifrar as notas.

    # A mensagem é igual quer falhe o username quer a password, para não
    # revelar a um atacante quais são os usernames que existem.
    tentativas["falhadas"] += 1
    print("[ERRO] Username ou password incorretos.")

    if tentativas["falhadas"] >= MAX_TENTATIVAS:
        # Arranca a thread que conta os 30 segundos em segundo plano. O aviso
        # no ecrã é mostrado pelo próprio módulo gestorThreads.
        bloqueio.iniciar_bloqueio(SEGUNDOS_BLOQUEIO)
        tentativas["falhadas"] = 0  # depois do bloqueio há novamente 3 tentativas
    else:
        print(f"Tentativas restantes: {MAX_TENTATIVAS - tentativas['falhadas']}")

    return None, None


# ---------- Notas ----------

def adicionarNota(dados, username, password):
    """Pede uma nota, cifra o título e o conteúdo e guarda-a no cofre."""
    mostrarCabecalho("NOVA NOTA SECRETA")

    titulo = input("Título: ").strip()
    if titulo == "":
        print("[ERRO] O título não pode estar vazio.")
        return

    conteudo = input("Conteúdo: ").strip()
    if conteudo == "":
        print("[ERRO] O conteúdo não pode estar vazio.")
        return

    utilizador = dados["utilizadores"][username]
    #Vai buscar a conta de quem tem a sessão aberta e transforma-a em dicionário, porque a função de cifrar dos docentes precisa de lá ir buscar o salt
    dicionario = utilizador.to_dict()
    # A cifragem é feita ANTES de criar a Nota: o texto limpo nunca é guardado.
    # O título também é cifrado, porque só por si já pode revelar informação.
    tituloCifrado = segurancaHelper.cifrar_para_utilizador(titulo, password, dicionario)
    conteudoCifrado = segurancaHelper.cifrar_para_utilizador(conteudo, password, dicionario)
    #Transforma os dois textos em código ilegível, usando a password e o salt.
    # Por exemplo, Wi-Fi passa a algo como gAAAAABq6R7X
    utilizador.adicionarNota(Nota(tituloCifrado, conteudoCifrado)) #cria o objeto Nota já cifrado e junta-o à lista do utilizador

    if guardarDados(dados):
        print("[OK] Nota cifrada e guardada com sucesso.")
    else:
        print("[AVISO] A nota só existe em memória; perde-se se sair do programa.")


def obterTitulo(linha):
    """Indica ao sort() que as linhas se ordenam pelo título (coluna 0)."""
    return linha[0].lower()#Serve para ordenar as notas por ordem alfabética, sem distinguir maiúsculas de minúsculas


def listarNotas(dados, username, password):
    """Decifra e mostra as notas do utilizador, por ordem alfabética."""
    mostrarCabecalho("AS MINHAS NOTAS")

    utilizador = dados["utilizadores"][username]
    notas = utilizador.getNotas()
    #Vai buscar a conta de quem tem a sessão aberta e a lista de notas dela, ainda cifradas
    if len(notas) == 0:
        print("Ainda não tem notas guardadas.")
        return

    dicionario = utilizador.to_dict()

    # Matriz (lista de listas): cada linha é uma nota -> [título, conteúdo].
    # É preciso decifrar tudo primeiro, porque não dá para ordenar por título
    # enquanto os títulos estão cifrados. A matriz só existe em memória.
    tabela = []
    danificadas = 0
    #Cria uma lista vazia para as notas decifradas e um contador para as que derem erro.
    for nota in notas:
        try:
            titulo = segurancaHelper.decifrar_para_utilizador(
                nota.getTituloCifrado(), password, dicionario)
            conteudo = segurancaHelper.decifrar_para_utilizador(
                nota.getConteudoCifrado(), password, dicionario)
            tabela.append([titulo, conteudo])#Para cada nota, decifra o título e o conteúdo com a password e junta os dois à tabela
        except InvalidToken:
            danificadas += 1
            #Se alguém mexeu no texto cifrado, essa nota não se consegue decifrar. 
            # Soma 1 e passa à seguinte, em vez de o programa parar.

    tabela.sort(key=obterTitulo) #põe as notas por ordem alfabética do título
    print(utilizador)  

    for numero, linha in enumerate(tabela, start=1):#Percorre a tabela. O enumerate dá duas coisas de cada vez: o número e a nota. 
        #O start=1 faz a contagem começar em 1, porque o Python normalmente começa em 0
        print("-" * LARGURA)#separar notas
        print(f"{numero}. {linha[0]}")
        print(f"   {linha[1]}")#Escreve o número e o título e, por baixo, o conteúdo.
        # O f antes das aspas permite pôr variáveis dentro do texto, entre { }
    print("-" * LARGURA)#Como está fora do for só corre uma vez, no fim

    if danificadas > 0:
        print(f"[AVISO] Não foi possível decifrar {danificadas} nota(s).")#Se alguma nota deu erro ao decifrar, avisa quantas foram


# ---------- Menus ----------

def menuCofre(dados, username, password):
    """Menu da área privada. Só é chamado depois de um login com sucesso."""
    sessaoAtiva = True
    while sessaoAtiva:
        mostrarCabecalho("PYVAULT: COFRE DIGITAL CLI")
        print("--- MENU DO COFRE (Área Autenticada) ---")
        print(f"Sessão de: {username}")
        print("1. Criar Nova Nota Secreta")
        print("2. Listar e Decifrar Notas")
        print("3. Terminar Sessão (Logout)")
        print("-" * LARGURA)
        opcao = input("Opção: ").strip()#Mostra as opções e lê a escolha como texto

        if opcao == "1":
            adicionarNota(dados, username, password)
        elif opcao == "2":
            listarNotas(dados, username, password)
        elif opcao == "3":
            # Termina o ciclo e regressa ao menu principal 
            sessaoAtiva = False
            print("[OK] Sessão terminada.")
        else:
            print("[ERRO] Opção inválida. Escolha 1, 2 ou 3.")
        pausar()


def main():
    """Menu principal (público) e ciclo de vida do programa."""
    dados = carregarDados()
    if dados is None:
        return  #Se não o conseguiu abrir, o programa acaba aqui
    bloqueio = TemporizadorBloqueio()

    try:
        aExecutar = True
        while aExecutar:#Repete o menu até alguém escolher sair
            mostrarCabecalho("PYVAULT: COFRE DIGITAL CLI")
            print("--- MENU PRINCIPAL ---")
            print("1. Registo de Utilizador")
            print("2. Iniciar Sessão (Login)")
            print("0. Sair do Programa")
            print("-" * LARGURA)
            opcao = input("Opção: ").strip()#Mostra as opções e lê a escolha como texto

            if opcao == "1":
                registarUtilizador(dados)
                pausar()
            elif opcao == "2":
                username, password = autenticarUtilizador(dados, bloqueio)
                pausar()
                if username is not None:
                    menuCofre(dados, username, password)
            elif opcao == "0":
                aExecutar = False
            else:
                print("[ERRO] Opção inválida. Escolha 0, 1 ou 2.")
                pausar()

    except (KeyboardInterrupt, EOFError):
        # sai de forma controlada, sem mostrar erros
        print("\nPrograma interrompido pelo utilizador.")

    finally:
        # O finally corre SEMPRE, saia-se do programa como se sair.
        # A thread do bloqueio é "daemon": termina juntamente com o programa,
        # por isso nunca fica esquecida em segundo plano 
        bloqueio.parar_forcado()
        print("Até à próxima!")


# Só arranca o programa se este ficheiro for executado diretamente
# (e não quando é importado por outro ficheiro, por exemplo para testes).
if __name__ == "__main__":
    main()
