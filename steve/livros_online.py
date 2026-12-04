"""Livros gratuitos da internet (Projeto Gutenberg, domínio público).

buscar(termo, so_portugues)  -> [{"id", "titulo", "autor"}]
baixar(livro, motivo)        -> nome do arquivo salvo em dados/books/
catalogo()                   -> {arquivo: {titulo, autor, url, motivo, encontrado_em}}

Usa o catálogo OPDS do gutenberg.org (a busca é pelo título/autor).
"""
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime

import requests

from .config import PASTA_LIVROS

BASE = "https://www.gutenberg.org"
ATOM = {"a": "http://www.w3.org/2005/Atom"}
CATALOGO = PASTA_LIVROS / "catalogo.json"
CABECALHO = {"User-Agent": "steve-leitor/1.0"}


def buscar(termo, so_portugues=True, limite=8):
    """Livros cujo título/autor combinam com o termo."""
    consulta = f"{termo} l.pt" if so_portugues else termo
    try:
        r = requests.get(f"{BASE}/ebooks/search.opds/", params={"query": consulta}, headers=CABECALHO, timeout=30)
        r.raise_for_status()
        raiz = ET.fromstring(r.content)
    except (requests.RequestException, ET.ParseError) as erro:
        print(f"Erro ao buscar livros: {erro}")
        return []
    livros = []
    for e in raiz.findall("a:entry", ATOM):
        m = re.search(r"/ebooks/(\d+)", e.findtext("a:id", "", ATOM))
        if not m:
            continue                                  # entradas de navegação ("ordenar por...")
        titulo = re.sub(r"\s+", " ", e.findtext("a:title", "", ATOM)).strip()
        titulo = re.sub(r"\s*\((Portuguese|English)\)$", "", titulo)
        autor = re.sub(r"\s+", " ", e.findtext("a:content", "", ATOM) or "").strip()
        livros.append({"id": int(m.group(1)), "titulo": titulo, "autor": autor,
                       "idioma": "português" if so_portugues else "outro idioma"})
        if len(livros) >= limite:
            break
    return livros


def _nome_arquivo(titulo, id_):
    base = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-zA-Z0-9]+", "_", base).strip("_").lower()[:50] or "livro"
    return f"{base}_{id_}.txt"


def catalogo():
    try:
        return json.loads(CATALOGO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def baixar(livro, motivo=""):
    """Baixa o texto do livro para a estante. Devolve o nome do arquivo (ou None)."""
    PASTA_LIVROS.mkdir(parents=True, exist_ok=True)
    arquivo = _nome_arquivo(livro["titulo"], livro["id"])
    caminho = PASTA_LIVROS / arquivo
    if not caminho.exists():
        try:
            r = requests.get(f"{BASE}/ebooks/{livro['id']}.txt.utf-8", headers=CABECALHO, timeout=60)
            r.raise_for_status()
        except requests.RequestException as erro:
            print(f"Erro ao baixar o livro: {erro}")
            return None
        r.encoding = "utf-8"
        if len(r.text) < 2000:                         # não veio um livro de verdade
            return None
        caminho.write_text(r.text, encoding="utf-8")

    cat = catalogo()
    cat[arquivo] = {"titulo": livro["titulo"], "autor": livro.get("autor", ""), "id": livro["id"],
                    "url": f"{BASE}/ebooks/{livro['id']}", "motivo": motivo,
                    "encontrado_em": datetime.now().isoformat(timespec="minutes")}
    CATALOGO.write_text(json.dumps(cat, ensure_ascii=False, indent=1), encoding="utf-8")
    return arquivo


def titulo_completo(livro):
    return livro["titulo"] + (f" — {livro['autor']}" if livro.get("autor") else "")
