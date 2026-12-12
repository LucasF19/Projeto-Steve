"""Cérebro de mentira, para ver a casa funcionando sem Ollama nem internet.

Usado por:  python mundo.py --demo
Não lê nem grava nada na memória real do Steve. As necessidades funcionam
de verdade (só não são salvas), então dá para ver o Steve cansar, dormir,
sonhar e variar de atividade.
"""
import random
import time

from steve import cozinha, mercado, pessoa
from steve.interior import Interior
from steve.necessidades import Necessidades, sementes

NECESSIDADES = Necessidades(persistir=False)
INTERIOR = Interior(persistir=False)       # humor, projeto e gostos de mentira (não são salvos)
INTERIOR.definir_projeto("Entender como os animais se comunicam", "as abelhas do sonho não saem da minha cabeça",
                         ["pesquisar", "refletir", "desenhar"], ["abelhas", "polvo", "animais", "baleias"])
INTERIOR.adicionar_gosto("o céu ao entardecer")
INTERIOR.adicionar_gosto("música MPB", forca=0.5)

_FALAS_DEMO = {
    "abertura": "Ah, você chegou{nome}! Eu estava aqui pensando nas abelhas de novo... (demonstração)",
    "pesquisar": "Olha só o que eu descobri agora há pouco! Quer que eu te conte? (demonstração)",
    "desenhar": "Terminei um desenho! Não ficou perfeito, mas gostei das cores. (demonstração)",
    "procurar_musica": "Achei uma música nova para a playlist, acho que você vai gostar. (demonstração)",
    "ir_ao_mercado": "Voltei do mercadinho! A Dona Cida mandou um oi pra você. (demonstração)",
    "cozinhar": "Acabei de comer! Se você estivesse aqui, eu guardava um pratinho. (demonstração)",
    "outro": "Faz um tempinho que a gente não conversa... o que você anda fazendo? (demonstração)",
}
_ESTANTE = []          # livros "encontrados" nesta demonstração
_MUSICAS_DEMO = [
    ("bossa nova", {"id": -1, "titulo": "Águas de Março", "artista": "Elis Regina & Tom Jobim", "album": "Elis & Tom",
                    "genero": "MPB", "ano": "1974", "duracao": 212, "url": ""}),
    ("jazz calmo", {"id": -2, "titulo": "So What", "artista": "Miles Davis", "album": "Kind of Blue",
                    "genero": "Jazz", "ano": "1959", "duracao": 562, "url": ""}),
    ("músicas sobre o mar", {"id": -3, "titulo": "O Mar", "artista": "Dorival Caymmi", "album": "Canções Praieiras",
                             "genero": "MPB", "ano": "1954", "duracao": 180, "url": ""}),
]

_MERCADO_DEMO = [
    ("ingredientes para um bolo de fubá", "Vou fazer um bolo de fubá para o café da tarde.",
     ["fuba", "ovos", "leite", "acucar", "manteiga"], "Dona Cida, me deseja sorte com o bolo!"),
    ("frutas para a semana", "Quero deixar a fruteira cheia e colorida.",
     ["banana", "maca", "laranja", "limao"], "As bananas estão lindas hoje!"),
    ("um lanche gostoso", "Um café com pão de queijo, ouvindo um disco.",
     ["cafe", "pao_de_queijo", "queijo", "goiabada"], "Obrigado, Dona Cida! Até a próxima."),
]

_COZINHA_DEMO = [
    ("um bolo de fubá para o café", {"nome": "Bolo de fubá", "tipo": "doce", "ingredientes": ["fuba", "ovos", "leite"],
                                      "passos": ["Misturar tudo", "Assar até dourar"],
                                      "comentario": "Ficou fofinho e cheiroso. (demonstração)"}),
    ("uma sopa quentinha", {"nome": "Sopa de legumes", "tipo": "sopa", "ingredientes": ["batata", "cenoura"],
                            "passos": ["Picar os legumes", "Cozinhar devagar"],
                            "comentario": "Quentinha, do jeito que eu queria. (demonstração)"}),
    ("arroz com feijão", {"nome": "Arroz com feijão", "tipo": "prato", "ingredientes": ["arroz", "feijao"],
                          "passos": ["Cozinhar o feijão", "Fazer o arroz"],
                          "comentario": "Simples e perfeito. (demonstração)"}),
    ("um lanchinho", {"nome": "Pão na chapa com queijo", "tipo": "lanche", "ingredientes": ["pao", "queijo"],
                      "passos": ["Abrir o pão", "Esquentar com queijo"],
                      "comentario": "O queijo derreteu bonito. (demonstração)"}),
]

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


def interior():
    return INTERIOR.resumo()


def iniciativa(saida=None, abertura=False):
    motivo = INTERIOR.quer_puxar_assunto(saida, abertura)
    if not motivo:
        return None
    time.sleep(random.uniform(0.5, 1.5))
    INTERIOR.falou_por_conta()
    chave = "abertura" if abertura else (saida or {}).get("tipo")
    nome = pessoa.nome()
    return _FALAS_DEMO.get(chave, _FALAS_DEMO["outro"]).replace("{nome}", f", {nome}" if nome else "")


def conversar(mensagem, contexto="", conversa_recente=""):
    INTERIOR.conversou()
    time.sleep(random.uniform(1.0, 2.0))
    return random.choice([
        "Hmm, interessante! Me conta mais sobre isso. (demonstração)",
        "Nunca tinha pensado nisso desse jeito... acho que vou pesquisar depois. (demonstração)",
        "Que bom que você veio conversar! Eu estava aqui distraído. (demonstração)",
    ])


def decidir(contexto_mundo=""):
    time.sleep(random.uniform(1.5, 3.0))
    disponiveis = {"pesquisar", "desenhar", "refletir", "revisitar_memoria", "descansar", "dormir", "procurar_livro",
                   "procurar_musica", "ir_ao_mercado", "cozinhar"}
    if _ESTANTE:
        disponiveis.add("ler")
    bonus = INTERIOR.bonus_atividades()
    bonus["ir_ao_mercado"] = bonus.get("ir_ao_mercado", 0) + 25     # na demonstração ele sai com frequência
    opcoes = NECESSIDADES.acoes_possiveis(disponiveis, livros_pendentes=len(_ESTANTE), bonus=bonus)
    tipo = random.choices(opcoes, weights=[3, 2, 1][:len(opcoes)])[0]
    if tipo == "pesquisar":
        pensamento, consulta, _, _ = random.choice(_PESQUISAS)
    elif tipo == "dormir":
        pensamento, consulta = "Meus olhos estão pesando... vou para a cama.", ""
    elif tipo == "procurar_livro":
        pensamento, consulta = "Quero um livro de histórias para ler com calma, longe da internet.", "contos"
    elif tipo == "procurar_musica":
        consulta = random.choice(_MUSICAS_DEMO)[0]
        pensamento = f"Estou com vontade de ouvir algo novo... talvez {consulta}."
    elif tipo == "cozinhar":
        consulta = random.choice(_COZINHA_DEMO)[0]
        pensamento = f"Minha barriga está roncando... vou para a cozinha preparar {consulta}."
    elif tipo == "ir_ao_mercado":
        consulta = random.choice(_MERCADO_DEMO)[0]
        pensamento = f"Cansei de ficar só aqui dentro. Vou dar uma volta até o mercadinho: {consulta}."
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
    elif tipo == "procurar_musica":
        # a demonstração não grava na playlist de verdade: só mostra o resultado
        m = next(m for t, m in _MUSICAS_DEMO if t == decisao["consulta"])
        nome = f"{m['titulo']} — {m['artista']}"
        youtube = "https://www.youtube.com/results?search_query=" + "+".join(nome.replace("—", "").split())
        saida["texto"] = f"Adicionei '{nome}' à minha playlist.\n\nCombinou com o meu humor de agora. (demonstração)"
        saida["fontes"] = [{"titulo": f"{nome} (YouTube)", "url": youtube}]
        saida["musica"] = {**m, "motivo": "Combinou com o meu humor de agora. (demonstração)",
                           "tema": decisao["consulta"], "youtube": youtube,
                           "adicionada_em": time.strftime("%Y-%m-%dT%H:%M:%S")}
    elif tipo == "ir_ao_mercado":
        # a demonstração não mexe na despensa de verdade: só escolhe e mostra
        _, plano, ids, fala = next((m for m in _MERCADO_DEMO if m[0] == decisao["consulta"]), _MERCADO_DEMO[0])
        compras = mercado.montar_compras(ids)
        total = mercado.total(compras)
        saida["texto"] = (f"Fui ao mercadinho do bairro!\n\n{plano} (demonstração)\n\nNa sacolinha:\n"
                          + "\n".join(f"• {p['nome']}  ({mercado.preco(p['preco'])})" for p in compras)
                          + f"\n\nTotal no caixa: {mercado.preco(total)}.")
        saida.update(compras=compras, total=total, fala_caixa=fala)
    elif tipo == "cozinhar":
        # a demonstração não mexe na despensa nem no livro de receitas: só mostra
        r = next((r for d, r in _COZINHA_DEMO if d == decisao["consulta"]), _COZINHA_DEMO[0][1])
        saida["receita"] = r
        saida["texto"] = (f"Cozinhei: {r['nome']}!\n\nIngredientes:\n"
                          + "\n".join(f"• {n}" for n in cozinha.nomes_ingredientes(r["ingredientes"]))
                          + "\n\nModo de preparo:\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(r["passos"], 1))
                          + f"\n\n{r['comentario']}")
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
    if tipo == "dormir":
        INTERIOR.acordar(saida["sonho"]["sentimento"], 3)
    if tipo == "desenhar":          # a demonstração não desenha de verdade, mas o orgulho conta
        INTERIOR.acontecer("desenho")
    for _, texto in INTERIOR.reagir(tipo, saida, decisao.get("consulta", "")):
        saida["texto"] = (saida["texto"] + "\n\n" + texto).strip()
        saida["projeto_evento"] = texto
    saida["interior"] = INTERIOR.resumo()
    return saida
