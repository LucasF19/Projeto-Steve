"""O que o Steve combina na conversa, e o que ele sabe sobre quem conversa com ele.

Depois de cada conversa, em segundo plano, o modelo olha a troca e anota:
- uma promessa, se o Steve disse que ia fazer algo ("vou ouvir essa banda"): ela ganha
  prioridade nas próximas decisões e, quando ele cumpre, puxa assunto para contar;
- fatos que a pessoa contou sobre si ("gosta de NewJeans", "trabalha com dados"):
  entram nas conversas seguintes.

Fica em dados/combinados.json.
"""
import json
import re
import threading
from datetime import datetime, timedelta

from .config import ARQUIVO_COMBINADOS
from . import pessoa as _pessoa

ACOES = {
    "procurar_musica": "ouvir ou conhecer músicas, bandas, artistas ou discos",
    "procurar_livro": "procurar um livro para ler",
    "pesquisar": "investigar uma pergunta ou assunto na internet (que não seja música nem livro)",
    "desenhar": "fazer um desenho ou pintura",
    "cozinhar": "preparar uma receita",
    "ir_ao_mercado": "comprar algo no mercadinho",
}
_MUSICA = re.compile(r"\b(m[úu]sica|banda|cantor|cantora|artista|[áa]lbum|disco|ouvir|escutar|playlist)", re.I)
VALIDADE = timedelta(days=5)          # promessa que ele não cumpriu em 5 dias é esquecida
MAX_FATOS = 20

# só vale a pena perguntar ao modelo se a conversa tem cara de promessa ou de algo pessoal
_PROMESSA = re.compile(r"\b(vou|irei|talvez eu|quero (ouvir|ler|ver|conhecer|procurar|pesquisar|tentar)|"
                       r"prometo|dar uma olhada|vou procurar|vou ouvir|vou ler|vou pesquisar|vou desenhar)\b", re.I)
_PESSOAL = re.compile(r"\b(eu|meu|minha|meus|minhas|me chamo|adoro|amo|odeio|gosto|trabalho|moro|estudo|"
                      r"tenho|sou|estou|curto|prefiro)\b", re.I)

_trava = threading.Lock()


def _agora():
    return datetime.now()


def _ler():
    try:
        dados = json.loads(ARQUIVO_COMBINADOS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    dados.setdefault("promessas", [])
    dados.setdefault("fatos", [])
    return dados


def _salvar(dados):
    try:
        ARQUIVO_COMBINADOS.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO_COMBINADOS.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def _normalizar(texto):
    return re.sub(r"\W+", " ", texto.lower()).strip()


# ------------------------------------------------------------------ anotar
def _sem_sujeito(fato):
    """'A pessoa que me visita escuta NewJeans.' -> 'escuta NewJeans' (quem é fica implícito)."""
    fato = fato.strip().rstrip(".")
    nomes = [re.escape(n) for n in (_pessoa.nome(), _pessoa.SEM_NOME, "a pessoa que me visita", "a pessoa",
                                     "ele", "ela") if n]
    return re.sub(rf"^(?:{'|'.join(nomes)})\s+", "", fato, flags=re.I).strip()


def analisar_conversa(mensagem, resposta):
    """Anota promessa e fatos desta troca. Chama o modelo, então rode fora da thread da interface."""
    if not (_PROMESSA.search(resposta or "") or _PESSOAL.search(mensagem or "")):
        return
    from .brain import consultar_ia, extrair_json
    quem = _pessoa.como_chamar()
    opcoes = "\n       ".join(f"- {a}: {d}" for a, d in ACOES.items())
    prompt = f"""
    Veja este trecho de conversa:

    {quem} disse: "{mensagem}"
    Você (Steve) respondeu: "{resposta}"

    1. Na sua resposta, você disse que vai fazer (ou que talvez faça) algo concreto depois?
       Se sim, escolha a atividade que cumpre isso:
       {opcoes}
       Em "consulta", escreva o que buscar ou fazer (ex.: "músicas da banda NewJeans").
       Em "texto", escreva o combinado numa frase curta, em primeira pessoa
       (ex.: "Ouvir a banda NewJeans que {quem} me indicou").
       Se não prometeu nada, deixe os três campos vazios.

    2. O que {quem} contou sobre si que vale lembrar numa próxima conversa
       (gostos, trabalho, estudos, rotina, pessoas, planos)? Frases curtas que começam pelo verbo,
       sem dizer quem (ex.: "gosta de NewJeans", "trabalha com dados"). Só o que foi dito.
       Pode ser uma lista vazia.

    Responda só em JSON:
    {{"promessa": {{"acao": "", "consulta": "", "texto": ""}}, "fatos": []}}
    """
    try:
        r = extrair_json(consultar_ia(prompt, formato_json=True, num_predict=200, temperatura=0.2))
    except Exception as erro:          # anotar é um extra: nunca derruba a conversa
        print(f"Não consegui anotar a conversa: {erro}")
        return

    p = r.get("promessa") or {}
    acao = str(p.get("acao") or "").strip()
    texto = str(p.get("texto") or "").strip()
    if acao == "pesquisar" and _MUSICA.search(f"{texto} {p.get('consulta', '')}"):
        acao = "procurar_musica"            # o modelo às vezes chama "ouvir uma banda" de pesquisa
    fatos = [_sem_sujeito(str(f)) for f in (r.get("fatos") or [])]
    fatos = [f for f in fatos if f]

    with _trava:
        dados = _ler()
        if acao in ACOES and texto:
            dados["promessas"].append({"acao": acao, "consulta": str(p.get("consulta") or "").strip(),
                                       "texto": texto, "criada": _agora().isoformat(timespec="seconds"),
                                       "cumprida": None})
        conhecidos = {_normalizar(f["texto"]) for f in dados["fatos"]}
        for f in fatos:
            if _normalizar(f) not in conhecidos:
                dados["fatos"].append({"texto": f, "data": _agora().isoformat(timespec="seconds")})
                conhecidos.add(_normalizar(f))
        dados["fatos"] = dados["fatos"][-MAX_FATOS:]
        _salvar(dados)


def analisar_em_segundo_plano(mensagem, resposta):
    threading.Thread(target=analisar_conversa, args=(mensagem, resposta), daemon=True,
                     name="steve-anotando").start()


# ------------------------------------------------------------------ usar
def pendente():
    """A promessa mais antiga ainda não cumprida (as vencidas são esquecidas)."""
    with _trava:
        dados = _ler()
        validas = [p for p in dados["promessas"] if p["cumprida"] or
                   _agora() - datetime.fromisoformat(p["criada"]) < VALIDADE]
        if len(validas) != len(dados["promessas"]):
            dados["promessas"] = validas
            _salvar(dados)
    return next((p for p in validas if not p["cumprida"]), None)


def cumprir(tipo, consulta, resultado_texto):
    """Se esta atividade cumpre a promessa pendente, marca como cumprida e devolve o texto dela."""
    with _trava:
        dados = _ler()
        for p in dados["promessas"]:
            if not p["cumprida"] and p["acao"] == tipo:
                p["cumprida"] = _agora().isoformat(timespec="seconds")
                p["resultado"] = " ".join((resultado_texto or "").split())[:400]
                dados["promessas"] = [q for q in dados["promessas"] if not q["cumprida"] or q is p][-10:]
                _salvar(dados)
                return p["texto"]
    return None


def descrever_para_decisao(disponiveis):
    """Seção do prompt de decisão sobre o combinado pendente (ou "")."""
    p = pendente()
    if not p or p["acao"] not in disponiveis:
        return ""
    quando = _agora() - datetime.fromisoformat(p["criada"])
    ha = "hoje" if quando.days == 0 else "ontem" if quando.days == 1 else f"há {quando.days} dias"
    consulta = f' com a consulta "{p["consulta"]}"' if p["consulta"] else ""
    return (f"\n    VOCÊ COMBINOU COM {_pessoa.como_chamar().upper()} ({ha}): {p['texto']}.\n"
            f"    Seria um bom momento para cumprir: escolha {p['acao']}{consulta}.\n")


def sobre_pessoa():
    """O que ele sabe de quem conversa com ele, para os prompts de conversa (ou "")."""
    fatos = _ler()["fatos"]
    if not fatos:
        return ""
    linhas = "\n    ".join(f"- {f['texto']}" for f in fatos[-12:])
    return f"O QUE VOCÊ SABE SOBRE {_pessoa.como_chamar().upper()} (do que já conversaram):\n    {linhas}\n"
