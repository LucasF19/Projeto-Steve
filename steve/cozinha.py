"""A cozinha do Steve: receitas feitas com o que tem na despensa, e o livro de receitas.

- O cérebro (brain.escolher_receita) inventa a receita a partir da despensa; se ele falhar,
  receita_reserva() escolhe uma das receitas simples abaixo que dê para fazer.
- Cozinhar gasta os ingredientes da despensa (steve/mercado.py).
- Cada receita fica guardada em dados/receitas.json (o livro de receitas dele).
- O tipo do prato (prato, doce, sopa, lanche) decide o que aparece no prato, na mesa da casa.
"""
import json
import random
import threading
from datetime import datetime

from .config import PASTA_DADOS
from . import mercado

ARQUIVO_RECEITAS = PASTA_DADOS / "receitas.json"
TIPOS = ("prato", "doce", "sopa", "lanche")

_trava = threading.RLock()

# Receitas simples que ele já sabe fazer: (nome, tipo, ingredientes, passos)
RECEITAS_BASE = [
    ("Bolo de fubá", "doce", ["fuba", "ovos", "leite", "acucar"],
     ["Misturar o fubá, o açúcar, os ovos e o leite", "Assar até dourar", "Esperar esfriar um pouquinho"]),
    ("Arroz com feijão", "prato", ["arroz", "feijao"],
     ["Cozinhar o feijão com calma", "Fazer o arroz soltinho", "Servir os dois juntos"]),
    ("Macarrão ao sugo", "prato", ["macarrao", "tomate"],
     ["Cozinhar o macarrão", "Fazer um molho de tomate", "Misturar tudo"]),
    ("Sopa de legumes", "sopa", ["batata", "cenoura"],
     ["Picar a batata e a cenoura", "Cozinhar em bastante água", "Temperar e servir quentinha"]),
    ("Omelete", "prato", ["ovos"],
     ["Bater os ovos", "Fritar na frigideira", "Dobrar ao meio"]),
    ("Panqueca", "doce", ["farinha", "ovos", "leite"],
     ["Misturar a farinha, os ovos e o leite", "Espalhar a massa na frigideira", "Virar e dourar"]),
    ("Salada colorida", "prato", ["alface", "tomate"],
     ["Lavar a alface", "Cortar o tomate", "Temperar com limão, se tiver"]),
    ("Pão na chapa com queijo", "lanche", ["pao", "queijo"],
     ["Abrir o pão", "Colocar o queijo", "Esquentar na frigideira até derreter"]),
    ("Pão com manteiga", "lanche", ["pao", "manteiga"],
     ["Abrir o pão", "Passar manteiga", "Tostar um pouco"]),
    ("Batata frita", "prato", ["batata", "oleo"],
     ["Cortar as batatas em palitos", "Fritar no óleo quente", "Salgar"]),
    ("Romeu e Julieta", "doce", ["queijo", "goiabada"],
     ["Cortar o queijo", "Cortar a goiabada", "Comer os dois juntos"]),
    ("Vitamina de banana", "lanche", ["banana", "leite"],
     ["Bater a banana com o leite", "Servir geladinho"]),
    ("Chá com mel", "lanche", ["cha", "mel"],
     ["Ferver a água", "Fazer o chá", "Adoçar com mel"]),
    ("Café com bolo", "lanche", ["cafe", "bolo"],
     ["Passar um café", "Cortar uma fatia de bolo"]),
]


def tem_ingredientes():
    return mercado.quantidade_na_despensa() > 0


def _na_despensa():
    return {i for i, q in mercado.despensa()["itens"].items() if q > 0 and i in mercado.POR_ID}


def receitas_possiveis():
    """Receitas da lista que dá para fazer com o que tem em casa."""
    tem = _na_despensa()
    return [r for r in RECEITAS_BASE if set(r[2]) <= tem]


def sugestoes_texto():
    """Para o prompt: o que dá para fazer com a despensa (ideias, não obrigação)."""
    return ", ".join(r[0] for r in receitas_possiveis()) or "nenhuma receita conhecida fecha certinho"


def receita_reserva(desejo=""):
    """Sem o cérebro: uma receita conhecida que dê para fazer ou, se nenhuma der, um lanche improvisado."""
    possiveis = receitas_possiveis()
    desejo = mercado._sem_acento(desejo)
    combinam = [r for r in possiveis if mercado._sem_acento(r[0]) in desejo or any(i in desejo for i in r[2])]
    if combinam or possiveis:
        nome, tipo, ingredientes, passos = random.choice(combinam or possiveis)
        return {"nome": nome, "tipo": tipo, "ingredientes": list(ingredientes), "passos": list(passos),
                "comentario": ""}
    tem = sorted(_na_despensa())
    if not tem:
        return None
    escolhidos = random.sample(tem, min(2, len(tem)))
    nomes = [mercado.POR_ID[i]["nome"].split(" (")[0].lower() for i in escolhidos]
    return {"nome": "Lanche improvisado de " + " e ".join(nomes), "tipo": "lanche", "ingredientes": escolhidos,
            "passos": ["Juntar o que tinha na despensa", "Arrumar bonito no prato"], "comentario": ""}


def validar(receita, desejo=""):
    """Confere o que o cérebro inventou: ingredientes que existem na despensa, tipo conhecido.
    Devolve a receita corrigida, ou a de reserva se não der para aproveitar."""
    if not isinstance(receita, dict):
        return receita_reserva(desejo)
    tem = _na_despensa()
    ids = []
    for i in receita.get("ingredientes") or []:
        i = mercado._sem_acento(str(i)).strip().replace(" ", "_")
        if i in tem and i not in ids:
            ids.append(i)
    nome = receita.get("nome") if isinstance(receita.get("nome"), str) else ""
    if not ids or not nome.strip():
        return receita_reserva(desejo)
    tipo = mercado._sem_acento(str(receita.get("tipo") or ""))
    passos = [p.strip() for p in receita.get("passos") or [] if isinstance(p, str) and p.strip()][:6]
    return {"nome": nome.strip()[:80], "tipo": tipo if tipo in TIPOS else "prato", "ingredientes": ids,
            "passos": passos, "comentario": receita.get("comentario") if isinstance(receita.get("comentario"), str) else ""}


def usar_ingredientes(ids):
    """Tira da despensa um de cada ingrediente usado."""
    mercado.usar(ids)


def nomes_ingredientes(ids):
    return [mercado.POR_ID[i]["nome"].split(" (")[0].lower() for i in ids if i in mercado.POR_ID]


# ------------------------------------------------------------------ livro de receitas
def livro():
    with _trava:
        try:
            return json.loads(ARQUIVO_RECEITAS.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []


def anotar(receita):
    """Guarda a receita no livro (as mais recentes primeiro)."""
    with _trava:
        lista = livro()
        lista.insert(0, {**receita, "data": datetime.now().isoformat(timespec="minutes")})
        try:
            ARQUIVO_RECEITAS.parent.mkdir(parents=True, exist_ok=True)
            ARQUIVO_RECEITAS.write_text(json.dumps(lista[:200], ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass


def ultimas(n=5):
    return [r.get("nome", "") for r in livro()[:n]]
