"""Leitura (somente) do que o Steve já produziu, para as abas do painel.

- pesquisas(): dados/pesquisas.jsonl (com links) + pesquisas antigas do banco (sem links)
- desenhos():  dados/drawings/*.png
- memorias():  últimas memórias do banco
- playlist():  dados/playlist.json (músicas que o Steve adicionou)
Tudo em cache por alguns segundos, para não ler o disco a cada quadro.
"""
import json
import os
import re
import sqlite3
import sys
import time
import webbrowser
from datetime import datetime, timezone

from steve import pessoa
from steve.config import ARQUIVO_PESQUISAS, DATABASE, PASTA_DESENHOS

VALIDADE = 5.0      # segundos de cache
_cache = {}


def _cacheado(nome, fn):
    agora = time.monotonic()
    if nome not in _cache or agora - _cache[nome][0] > VALIDADE:
        try:
            _cache[nome] = (agora, fn())
        except Exception:
            _cache[nome] = (agora, [])
    return _cache[nome][1]


def invalidar():
    _cache.clear()


def _data_banco(txt):
    """O SQLite grava CURRENT_TIMESTAMP em UTC: converte para o horário local."""
    try:
        return datetime.fromisoformat(txt).replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None)
    except (TypeError, ValueError):
        return None


def _consultar(sql, args=()):
    if not os.path.exists(DATABASE):
        return []
    con = sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True, timeout=2)
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


# ------------------------------------------------------------------ pesquisas
def _ler_pesquisas():
    novas = []
    if os.path.exists(ARQUIVO_PESQUISAS):
        with open(ARQUIVO_PESQUISAS, encoding="utf-8") as arq:
            for linha in arq:
                try:
                    r = json.loads(linha)
                    r["data"] = datetime.fromisoformat(r["data"])
                    r["fontes"] = [f for f in r.get("fontes", []) if f.get("url")]
                    novas.append(r)
                except (ValueError, KeyError):
                    continue
    inicio = min((r["data"] for r in novas), default=None)

    antigas = []
    for conteudo, data in _consultar("SELECT conteudo, data FROM memorias WHERE tipo = 'pesquisa' ORDER BY id"):
        d = _data_banco(data)
        if inicio and d and d >= inicio:          # já está no arquivo novo, com links
            continue
        texto = (conteudo or "").strip()
        consulta = ""
        m = re.search(r"Pergunta:\s*(.+)", texto)
        if m:
            consulta = m.group(1).strip()
            c = re.search(r"Conclus\w+ de Steve:\s*(.*)", texto, re.S)
            texto = c.group(1).strip() if c else texto
        antigas.append({"data": d, "consulta": consulta or texto.split(".")[0][:90],
                        "texto": texto, "fontes": [], "pensamento": "", "antiga": True})
    todas = antigas + novas
    todas.sort(key=lambda r: r["data"] or datetime.min, reverse=True)
    return todas


def pesquisas():
    return _cacheado("pesquisas", _ler_pesquisas)


def _chave_pergunta(texto):
    return re.sub(r"[^\w ]", "", (texto or "").lower()).strip()


def _ler_pesquisas_unicas():
    """Uma entrada por pergunta (a mais recente, de preferência a que tem links), com "vezes"."""
    grupos = {}
    for p in pesquisas():                      # já vem da mais nova para a mais antiga
        chave = _chave_pergunta(p.get("consulta"))
        if chave not in grupos:
            grupos[chave] = {**p, "vezes": 1}
        else:
            g = grupos[chave]
            g["vezes"] += 1
            if not g.get("fontes") and p.get("fontes"):          # troca pela versão com links
                grupos[chave] = {**p, "vezes": g["vezes"], "data": g["data"]}
    return list(grupos.values())


def pesquisas_unicas():
    return _cacheado("pesquisas_unicas", _ler_pesquisas_unicas)


# ------------------------------------------------------------------ desenhos
def _ler_desenhos():
    if not os.path.isdir(PASTA_DESENHOS):
        return []
    out = []
    for nome in os.listdir(PASTA_DESENHOS):
        if not nome.lower().endswith(".png"):
            continue
        caminho = os.path.join(PASTA_DESENHOS, nome)
        m = re.search(r"(\d{8}_\d{6})", nome)
        try:
            data = datetime.strptime(m.group(1), "%Y%m%d_%H%M%S") if m else datetime.fromtimestamp(os.path.getmtime(caminho))
        except ValueError:
            data = datetime.fromtimestamp(os.path.getmtime(caminho))
        out.append({"caminho": caminho, "nome": nome, "data": data})
    out.sort(key=lambda d: d["data"], reverse=True)
    return out


def desenhos():
    return _cacheado("desenhos", _ler_desenhos)


def _ler_titulos_desenhos():
    """Título e motivo de cada desenho, pelo nome do arquivo (das memórias de criação)."""
    out = {}
    for (conteudo,) in _consultar("SELECT conteudo FROM memorias WHERE tipo = 'criacao'"):
        texto = str(conteudo or "")
        arq = re.search(r"Arquivo:\s*(.+)", texto)
        if not arq:
            continue
        titulo = re.search(r"T[íi]tulo:\s*(.+)", texto)
        motivo = re.search(r"Motivo:\s*(.+)", texto)
        out[os.path.basename(arq.group(1).strip())] = {
            "titulo": titulo.group(1).strip() if titulo else "",
            "motivo": motivo.group(1).strip() if motivo else ""}
    return out


def titulos_desenhos():
    return _cacheado("titulos_desenhos", _ler_titulos_desenhos)


# ------------------------------------------------------------------ memórias
NOMES_MEMORIA = {"pesquisa": "Pesquisa", "decisao": "Decisão", "curiosidade": "Curiosidade",
                 "steve": "Pensamento", "acao": "Ação", "leitura": "Leitura", "pesquisa_vazia": "Pesquisa sem resultado",
                 "sonho": "Sonho", "intencao": "Intenção", "reflexao": "Reflexão", "descanso": "Descanso",
                 "criacao": "Criação", "musica": "Música", "livro": "Livro", "diario": "Diário",
                 "gosto": "Gosto", "opiniao": "Opinião", "projeto": "Projeto", "conquista": "Conquista",
                 "usuario": "Você", "mercado": "Mercado", "receita": "Receita",
                 "acontecimento": "Acontecimento"}


# Grupos dos filtros da aba Memórias: (chave, nome, tipos). "conversa" é calculado (ver _ler_memorias).
GRUPOS_MEMORIA = [
    ("tudo", "Tudo", None),
    ("diario", "Diário", {"diario", "conquista", "projeto", "mercado", "acontecimento"}),
    ("ideias", "Ideias", {"steve", "reflexao", "descanso", "intencao", "gosto", "opiniao", "curiosidade"}),
    ("aprendeu", "Aprendeu", {"pesquisa", "pesquisa_vazia", "leitura", "livro"}),
    ("criou", "Criou", {"criacao", "acao", "musica", "receita"}),
    ("sonhos", "Sonhos", {"sonho"}),
    ("conversa", "Conversas", {"conversa"}),
    ("decisoes", "Decisões", {"decisao"}),
]


def _ler_memorias():
    out = []
    linhas = _consultar("SELECT tipo, conteudo, data FROM memorias ORDER BY id DESC LIMIT 200")
    for i, (tipo, conteudo, data) in enumerate(linhas):
        texto = re.sub(r"\s+", " ", str(conteudo or "")).strip()
        anterior = linhas[i + 1][0] if i + 1 < len(linhas) else None
        # a resposta do Steve é guardada logo depois da mensagem da pessoa
        conversa = tipo == "usuario" or (tipo == "steve" and (anterior == "usuario" or texto.startswith("(Puxei conversa")))
        rotulo = (pessoa.nome() or "Você") if tipo == "usuario" else "Steve respondeu" if conversa else NOMES_MEMORIA.get(tipo, (tipo or "").capitalize())
        if texto.startswith("(Puxei conversa"):
            rotulo, texto = "Steve puxou assunto", texto.split(")", 1)[-1].strip()
        out.append({"tipo": tipo, "grupo": "conversa" if conversa else tipo, "rotulo": rotulo,
                    "texto": texto, "data": _data_banco(data)})
    return out


def memorias_do_grupo(grupo):
    """Memórias de um filtro da aba Memórias ("tudo" esconde só as decisões)."""
    tipos = next((t for chave, _, t in GRUPOS_MEMORIA if chave == grupo), None)
    if tipos is None:
        return [m for m in memorias() if m["tipo"] != "decisao"]
    return [m for m in memorias() if m["grupo"] in tipos]


def memorias():
    return _cacheado("memorias", _ler_memorias)


# ------------------------------------------------------------------ livros
def _ler_livros():
    """Estante: livros encontrados (catálogo) + progresso de leitura (banco)."""
    from steve.config import PASTA_LIVROS
    from steve.livros_online import catalogo
    from steve.reading import _carregar_texto, ETAPAS
    cat = catalogo()
    progresso = {arq: (tit, pos, resumo, concl, quando) for arq, tit, pos, resumo, concl, quando in _consultar(
        "SELECT arquivo, titulo, posicao, resumo, concluido, ultima_leitura FROM livros")}
    arquivos = set(cat) | set(progresso)
    out = []
    for arq in arquivos:
        c = cat.get(arq, {})
        tit, pos, resumo, concl, quando = progresso.get(arq, (c.get("titulo", arq), 0, "", 0, None))
        try:
            tamanho = len(_carregar_texto(arq))   # mesma medida que a leitura usa
        except OSError:
            tamanho = 0
        frac = 1.0 if concl else (min(1.0, pos / tamanho) if tamanho else 0.0)
        etapas_lidas = ETAPAS if concl else min(ETAPAS, round(frac * ETAPAS))
        out.append({"arquivo": arq, "titulo": c.get("titulo") or tit, "autor": c.get("autor", ""),
                    "url": c.get("url", ""), "motivo": c.get("motivo", ""), "resumo": resumo or "",
                    "progresso": frac, "etapas": (etapas_lidas, ETAPAS), "concluido": bool(concl), "lendo": pos > 0 and not concl,
                    "data": _data_banco(quando) if quando else (
                        datetime.fromisoformat(c["encontrado_em"]) if c.get("encontrado_em") else None)})
    out.sort(key=lambda l: (not l["lendo"], l["concluido"], -(l["data"].timestamp() if l["data"] else 0)))
    return out


def livros():
    return _cacheado("livros", _ler_livros)


# ------------------------------------------------------------------ sonhos
def _ler_sonhos():
    """Sonhos + as perguntas e a intenção que cada um deixou (memórias gravadas logo depois)."""
    linhas = _consultar("""
        SELECT s.conteudo, s.data,
               (SELECT c.conteudo FROM memorias c WHERE c.id > s.id AND c.id <= s.id + 2
                  AND c.tipo = 'curiosidade' AND c.conteudo LIKE '%depois de um sonho%' LIMIT 1),
               (SELECT i.conteudo FROM memorias i WHERE i.id > s.id AND i.id <= s.id + 2
                  AND i.tipo = 'intencao' LIMIT 1),
               (SELECT d.conteudo FROM memorias d WHERE d.id < s.id AND d.id >= s.id - 4
                  AND d.tipo = 'diario' ORDER BY d.id DESC LIMIT 1)
        FROM memorias s WHERE s.tipo = 'sonho' ORDER BY s.id DESC LIMIT 30""")
    out = []
    for conteudo, data, curios, intencao, diario in linhas:
        texto, _, sentimento = str(conteudo or "").partition("Sentimento ao acordar:")
        perguntas = [l.strip("- ").strip() for l in str(curios or "").splitlines() if l.strip().startswith("-")]
        out.append({"sonho": texto.strip(), "sentimento": sentimento.strip(), "curiosidades": perguntas,
                    "intencao": (intencao or "").strip(), "diario": (diario or "").strip(),
                    "data": _data_banco(data)})
    return out


def sonhos():
    return _cacheado("sonhos", _ler_sonhos)


# ------------------------------------------------------------------ músicas
def _ler_playlist():
    """Músicas que o Steve adicionou à playlist (mais recentes primeiro)."""
    from steve.musicas import playlist
    out = []
    for m in playlist():
        try:
            data = datetime.fromisoformat(m["adicionada_em"]) if m.get("adicionada_em") else None
        except ValueError:
            data = None
        out.append({**m, "data": data})
    out.sort(key=lambda m: m["data"] or datetime.min, reverse=True)
    return out


def playlist():
    return _cacheado("playlist", _ler_playlist)


def duracao(segundos):
    """212 -> '3:32'."""
    try:
        s = int(segundos)
    except (TypeError, ValueError):
        return ""
    return f"{s // 60}:{s % 60:02d}" if s > 0 else ""


# ------------------------------------------------------------------ abrir coisas
def abrir_link(url):
    if url:
        webbrowser.open(url)


def abrir_arquivo(caminho):
    """Abre no programa padrão do sistema (visualizador de imagens, explorador...)."""
    if not caminho or not os.path.exists(caminho):
        return
    if sys.platform == "win32":
        os.startfile(caminho)
    else:
        webbrowser.open("file://" + os.path.abspath(caminho))


def dominio(url):
    m = re.match(r"https?://(?:www\.)?([^/]+)", url or "")
    return m.group(1) if m else ""


def quando(data):
    """'hoje 14:32', 'ontem 09:10' ou '02/12 17:39'."""
    if not data:
        return ""
    hoje = datetime.now().date()
    dias = (hoje - data.date()).days
    if dias == 0:
        return "hoje " + data.strftime("%H:%M")
    if dias == 1:
        return "ontem " + data.strftime("%H:%M")
    return data.strftime("%d/%m %H:%M")
