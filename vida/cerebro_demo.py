"""Cérebro de mentira, para ver a casa funcionando sem Ollama nem internet.

Usado por:  python mundo.py --demo
Não lê nem grava nada na memória real do Steve. As necessidades funcionam
de verdade (só não são salvas), então dá para ver o Steve cansar, dormir,
sonhar e variar de atividade.
"""
import random
import time

from steve.necessidades import Necessidades, sementes

NECESSIDADES = Necessidades(persistir=False)
_ESTANTE = []          # livros "encontrados" nesta demonstração

_PESQUISAS = [
    ("Fiquei pensando em por que o céu fica laranja no fim da tarde.",
     "Por que o céu fica laranja ao entardecer?",
     "A luz do sol atravessa mais atmosfera no fim da tarde, e o azul se espalha antes de chegar até mim. "
     "Sobram os tons de laranja e vermelho. (texto de demonstração)",
     [{"titulo": "Espalhamento de Rayleigh — Wikipédia", "url": "https://pt.wikipedia.org/wiki/Espalhamento_Rayleigh"},
      {"titulo": "Por que o céu é azul? — NASA Space Place", "url": "https://spaceplace.nasa.gov/blue-sky/sp/"}]),
    ("Sonhei com abelhas e fiquei curioso: como elas se comunicam?",
     "Como as abelhas se comunicam?",
     "As abelhas fazem uma 'dança do requebrado' que indica a direção e a distância das flores. (demonstração)",
     [{"titulo": "Dança das abelhas — Wikipédia", "url": "https://pt.wikipedia.org/wiki/Dan%C3%A7a_das_abelhas"}]),
    ("Que bicho estranho é o polvo... quantos cérebros ele tem mesmo?",
     "Quantos cérebros tem um polvo?",
     "O polvo tem um cérebro central e gânglios nervosos em cada braço, que agem quase sozinhos. (demonstração)",
     [{"titulo": "Polvo — Wikipédia", "url": "https://pt.wikipedia.org/wiki/Polvo"}]),
]

_SONHOS = [
    ("Sonhei que o aquário tinha virado um oceano inteiro e eu nadava entre baleias feitas de vidro. "
     "Uma delas cantava uma música que eu conhecia do toca-discos.", "maravilhado",
     ["Como as baleias produzem seus cantos?", "O vidro é mesmo um líquido muito lento?"],
     "Quero desenhar aquela baleia de vidro."),
    ("Eu caminhava por um deserto de areia roxa e cada passo fazia soar uma nota de piano. "
     "No horizonte, uma estante de livros flutuava como uma miragem.", "curioso",
     ["Por que existem miragens no deserto?", "Areia pode fazer som?"],
     "Quero entender o que causa as miragens."),
]

_OUTRAS = {
    "desenhar": ("Estou com vontade de pintar alguma coisa.", "",
                 "Steve terminou seu desenho: Morros ao entardecer (demonstração)"),
    "ler": ("Faz tempo que não abro um livro.", "",
            "Lendo 'Livro de Exemplo':\nUm trecho curioso sobre um viajante perdido. (demonstração)"),
    "refletir": ("Tenho muita coisa na cabeça, quero pensar com calma.", "",
                 "Percebi que ando pulando de um assunto para outro, e gosto disso: cada coisa nova "
                 "acende outra. (demonstração)\n\nDecidi: aprender algo sobre música."),
    "revisitar_memoria": ("Lembrei daquela pesquisa sobre o céu.", "céu",
                          "Ainda acho curioso que a cor do céu dependa do caminho da luz. (demonstração)"),
    "descansar": ("Estou meio cansado, vou relaxar na poltrona.", "",
                  "Fiquei ouvindo os peixes do aquário e pensando no dia. (demonstração)\n\n"
                  "Quando levantar, quero: pintar alguma coisa."),
}


def preparar():
    pass


def necessidades():
    return NECESSIDADES.resumo()


def continuar_dormindo():
    return NECESSIDADES.continuar_dormindo()


def definir_relogio(funcao_hora):
    NECESSIDADES.hora = funcao_hora


def decidir(contexto_mundo=""):
    time.sleep(random.uniform(1.5, 3.0))
    disponiveis = {"pesquisar", "desenhar", "refletir", "revisitar_memoria", "descansar", "dormir", "procurar_livro"}
    if _ESTANTE:
        disponiveis.add("ler")
    opcoes = NECESSIDADES.acoes_possiveis(disponiveis, livros_pendentes=len(_ESTANTE))
    tipo = random.choices(opcoes, weights=[3, 2, 1][:len(opcoes)])[0]
    if tipo == "pesquisar":
        pensamento, consulta, _, _ = random.choice(_PESQUISAS)
    elif tipo == "dormir":
        pensamento, consulta = "Meus olhos estão pesando... vou para a cama.", ""
    elif tipo == "procurar_livro":
        pensamento, consulta = "Quero um livro de histórias para ler com calma, longe da internet.", "contos"
    else:
        pensamento, consulta, _ = _OUTRAS[tipo]
    return {"pensamento": pensamento, "tipo": tipo, "consulta": consulta}


def executar_decisao(decisao):
    tipo = decisao["tipo"]
    time.sleep(random.uniform(2.0, 4.0) if tipo != "dormir" else 8.0)
    saida = {"tipo": tipo, "texto": "", "fontes": [], "imagem": None}
    if tipo == "pesquisar":
        _, _, texto, fontes = next(p for p in _PESQUISAS if p[1] == decisao["consulta"])
        saida.update(texto=texto, fontes=fontes)
    elif tipo == "procurar_livro":
        _ESTANTE.append("Contos — Eça de Queirós")
        saida["texto"] = ("Encontrei 'Contos — Eça de Queirós' e coloquei na estante.\n\n"
                          "Contos curtos parecem perfeitos para ler um pouco por vez. (demonstração)")
        saida["fontes"] = [{"titulo": "Contos — Eça de Queirós (Projeto Gutenberg)",
                            "url": "https://www.gutenberg.org/ebooks/31347"}]
    elif tipo == "dormir":
        sonho, sentimento, curiosidades, intencao = random.choice(_SONHOS)
        saida["texto"] = sonho
        saida["sonho"] = {"sonho": sonho, "sentimento": sentimento, "curiosidades": curiosidades,
                          "intencao": intencao, "territorios": sementes(2)}
        saida["curiosidades"] = curiosidades
    else:
        saida["texto"] = _OUTRAS[tipo][2]
    NECESSIDADES.registrar(tipo, decisao.get("consulta", ""))
    saida["necessidades"] = NECESSIDADES.resumo()
    return saida
