"""O mercadinho do bairro: catálogo de produtos e a despensa do Steve.

O catálogo é a única fonte de verdade sobre o que existe no mercado:
  - o cérebro (brain.ir_ao_mercado) escolhe os itens daqui;
  - o corpo (vida/corpo.py) sabe em que seção/móvel cada item fica;
  - o gerador de pixel art (casa/tools/build_mercado.py) desenha os ícones a partir da forma e das cores.

A despensa (dados/despensa.json) guarda o que ele comprou. Com o tempo ele vai usando
as coisas, e uma despensa vazia dá mais vontade de sair para fazer compras.
"""
import json
import random
import threading
import unicodedata
from datetime import datetime

from .config import PASTA_DADOS

ARQUIVO_DESPENSA = PASTA_DADOS / "despensa.json"

ABRE, FECHA = 7, 21            # horário do mercadinho (hora do mundo)
CAIXA = "Dona Cida"            # a capivara que trabalha no caixa

# seção -> (nome para o Steve, objeto do mapa onde os produtos ficam)
SECOES = {
    "hortifruti": ("Hortifrúti", "banca_hortifruti"),
    "mercearia": ("Mercearia", "prateleira_mercearia"),
    "laticinios": ("Frios e laticínios", "geladeira"),
    "padaria": ("Padaria", "balcao_padaria"),
    "doces": ("Doces e café", "gondola"),
}

# id, nome, seção, preço (R$), forma do ícone, cores (principal, detalhe)
_P = [
    ("banana", "Banana (cacho)", "hortifruti", 6.90, "banana", ("ffd84a", "8a6a1c")),
    ("maca", "Maçã", "hortifruti", 2.50, "fruta", ("e2423f", "2f7a52")),
    ("laranja", "Laranja", "hortifruti", 1.80, "fruta", ("ff9a2e", "2f7a52")),
    ("limao", "Limão", "hortifruti", 1.20, "fruta", ("8fd14f", "2f7a52")),
    ("tomate", "Tomate", "hortifruti", 1.90, "fruta", ("e8503a", "2f7a52")),
    ("cenoura", "Cenoura", "hortifruti", 1.50, "cenoura", ("ff8a2a", "6fb86a")),
    ("batata", "Batata", "hortifruti", 1.30, "batata", ("c8995a", "8a5a3c")),
    ("alface", "Alface", "hortifruti", 3.50, "folhas", ("6fb86a", "2f7a52")),
    ("arroz", "Arroz (1 kg)", "mercearia", 6.80, "pacote", ("f4f1e8", "3a6fd8")),
    ("feijao", "Feijão (1 kg)", "mercearia", 8.90, "pacote", ("7a3b2e", "f4c542")),
    ("macarrao", "Macarrão", "mercearia", 4.90, "pacote", ("ffd86a", "c8382c")),
    ("farinha", "Farinha de trigo", "mercearia", 5.40, "pacote", ("ffffff", "e8a23a")),
    ("acucar", "Açúcar", "mercearia", 4.70, "pacote", ("ffffff", "e86aa0")),
    ("fuba", "Fubá", "mercearia", 3.90, "pacote", ("ffd23a", "2f7a52")),
    ("oleo", "Óleo", "mercearia", 7.50, "garrafa", ("ffd84a", "e2423f")),
    ("leite", "Leite (1 L)", "laticinios", 5.20, "caixinha", ("ffffff", "3fa7ff")),
    ("ovos", "Ovos (dúzia)", "laticinios", 11.90, "ovos", ("f2e2c4", "c08a52")),
    ("queijo", "Queijo minas", "laticinios", 14.90, "queijo", ("fff2c0", "e8d38a")),
    ("manteiga", "Manteiga", "laticinios", 9.80, "bloco", ("ffe27a", "3a6fd8")),
    ("iogurte", "Iogurte", "laticinios", 3.40, "copinho", ("ffb3c7", "ffffff")),
    ("pao", "Pão francês", "padaria", 1.00, "pao", ("e0a458", "b8742e")),
    ("pao_de_queijo", "Pão de queijo", "padaria", 9.90, "bolinhas", ("f2c35a", "c8913a")),
    ("bolo", "Bolo de fubá", "padaria", 16.00, "bolo", ("f2c35a", "c8913a")),
    ("broa", "Broa de milho", "padaria", 4.50, "pao", ("e8b84a", "a8742a")),
    ("cafe", "Café em pó", "doces", 18.90, "pacote", ("5c3d2e", "e2423f")),
    ("cha", "Chá de camomila", "doces", 6.50, "caixinha", ("ffe8a0", "2f7a52")),
    ("chocolate", "Chocolate", "doces", 7.90, "barra", ("6b3a22", "e2423f")),
    ("biscoito", "Biscoito de polvilho", "doces", 4.20, "caixinha", ("ffffff", "ff9a2e")),
    ("goiabada", "Goiabada", "doces", 6.90, "bloco", ("c8303e", "ffd84a")),
    ("mel", "Mel", "doces", 15.00, "pote", ("ffb020", "8a5a3c")),
]
PRODUTOS = [{"id": i, "nome": n, "secao": s, "preco": p, "forma": f, "cores": c} for i, n, s, p, f, c in _P]
POR_ID = {p["id"]: p for p in PRODUTOS}

MIN_ITENS, MAX_ITENS = 3, 7

_trava = threading.RLock()


def _sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t or "") if unicodedata.category(c) != "Mn").lower()


def aberto(hora):
    return ABRE <= (hora % 24) < FECHA


def preco(valor):
    return "R$ " + f"{valor:.2f}".replace(".", ",")


def catalogo_texto():
    """Para o prompt: produtos por seção, com id e preço."""
    linhas = []
    for secao, (nome, _) in SECOES.items():
        itens = ", ".join(f"{p['id']} ({p['nome']}, {preco(p['preco'])})" for p in PRODUTOS if p["secao"] == secao)
        linhas.append(f"- {nome}: {itens}")
    return "\n    ".join(linhas)


def montar_compras(ids):
    """Lista de ids (pode ter repetidos e lixo) -> compras válidas, sem repetir, na ordem do caminho pelo mercado."""
    vistos, out = set(), []
    for i in ids or []:
        i = _sem_acento(str(i)).strip().replace(" ", "_")
        if i in POR_ID and i not in vistos:
            vistos.add(i)
            out.append(dict(POR_ID[i]))
    out = out[:MAX_ITENS]                      # corta pela prioridade, depois ordena pelo caminho
    ordem = list(SECOES)
    out.sort(key=lambda p: ordem.index(p["secao"]))
    return out


def total(compras):
    return round(sum(p["preco"] for p in compras), 2)


def sortear_compras(desejo=""):
    """Sem o cérebro (ou se ele errar): pega o que combina com o desejo e completa com o que falta na despensa."""
    def palavras(t):
        return {p for p in _sem_acento(t).replace(",", " ").replace("(", " ").replace(")", " ").split() if len(p) >= 3}
    desejo_p = palavras(desejo) - {"para", "com", "uns", "umas", "algo", "coisas"}
    combinam = [p["id"] for p in PRODUTOS if desejo_p & palavras(p["nome"])]
    if "bolo" in desejo_p:                       # um bolo pede os ingredientes de bolo
        combinam += ["farinha", "ovos", "leite", "acucar", "manteiga"]
    tem = despensa()["itens"]
    faltam = [p["id"] for p in PRODUTOS if not tem.get(p["id"])]
    random.shuffle(faltam)
    n = max(random.randint(MIN_ITENS, MIN_ITENS + 2), min(len(combinam), MAX_ITENS))
    # prioridade: o que combina com o desejo, depois o que falta em casa, depois qualquer coisa
    prioridade = list(dict.fromkeys(combinam + faltam + [p["id"] for p in random.sample(PRODUTOS, len(PRODUTOS))]))
    return montar_compras(prioridade[:n])


# ------------------------------------------------------------------ despensa
def despensa():
    with _trava:
        try:
            d = json.loads(ARQUIVO_DESPENSA.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
    d.setdefault("itens", {})
    d.setdefault("ultima_ida", None)
    d.setdefault("idas", 0)
    return d


def _salvar(d):
    with _trava:
        try:
            ARQUIVO_DESPENSA.parent.mkdir(parents=True, exist_ok=True)
            ARQUIVO_DESPENSA.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass


def guardar_compras(compras):
    with _trava:
        d = despensa()
        for p in compras:
            d["itens"][p["id"]] = d["itens"].get(p["id"], 0) + 1
        d["ultima_ida"] = datetime.now().isoformat(timespec="minutes")
        d["idas"] += 1
        _salvar(d)


def usar_algo(chance=0.3):
    """Depois de cada atividade, às vezes ele come ou usa alguma coisa da despensa."""
    if random.random() > chance:
        return None
    with _trava:
        d = despensa()
        tem = [i for i, q in d["itens"].items() if q > 0 and i in POR_ID]
        if not tem:
            return None
        i = random.choice(tem)
        d["itens"][i] -= 1
        if d["itens"][i] <= 0:
            del d["itens"][i]
        _salvar(d)
    return POR_ID[i]["nome"]


def usar(ids):
    """Cozinhando: tira da despensa um de cada produto usado."""
    with _trava:
        d = despensa()
        for i in ids:
            if d["itens"].get(i, 0) > 0:
                d["itens"][i] -= 1
                if d["itens"][i] <= 0:
                    del d["itens"][i]
        _salvar(d)


def quantidade_na_despensa():
    return sum(q for q in despensa()["itens"].values() if q > 0)


def descrever_despensa():
    itens = despensa()["itens"]
    nomes = [POR_ID[i]["nome"] + (f" (x{q})" if q > 1 else "") for i, q in itens.items() if q > 0 and i in POR_ID]
    return ", ".join(nomes) if nomes else "vazia"


PALAVRAS_SAIR = ("mercado", "comprar", "compras", "sair", "la fora", "rua", "passear", "padaria", "ingrediente",
                 "despensa", "feira", "bairro")


def quer_sair(texto):
    t = _sem_acento(texto)
    return any(p in t for p in PALAVRAS_SAIR)


PALAVRAS_COZINHAR = ("cozinhar", "receita", "bolo", "cozinha", "comer", "almoco", "jantar", "lanche", "fome",
                     "preparar", "fogao", "sopa", "panqueca")


def vontade(intencao="", fome=0.0):
    """Peso extra para ir ao mercado: despensa vazia, fome sem nada em casa e intenção de sair/comprar.
    Querer cozinhar só leva ao mercado se faltar o que cozinhar."""
    tem = quantidade_na_despensa()
    extra = max(0, 8 - tem) * 4
    if quer_sair(intencao):
        extra += 40
    t = _sem_acento(intencao)
    if tem < 3 and any(p in t for p in PALAVRAS_COZINHAR):
        extra += 30
    if tem == 0 and fome >= 50:              # com fome e nada em casa
        extra += fome * 0.5
    return extra


def quer_cozinhar(texto):
    t = _sem_acento(texto)
    return any(p in t for p in PALAVRAS_COZINHAR)
