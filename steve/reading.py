import re
from pathlib import Path

from .memory import registrar_livro, listar_livros

from .config import PASTA_LIVROS
TAMANHO_TRECHO = 2000


def sincronizar_livros():
    PASTA_LIVROS.mkdir(parents=True, exist_ok=True)

    for arquivo in PASTA_LIVROS.glob("*.txt"):
        titulo = arquivo.stem.replace("_", " ").replace("-", " ").title()
        registrar_livro(arquivo.name, titulo)


def _carregar_texto(arquivo):
    texto = (PASTA_LIVROS / arquivo).read_text(encoding="utf-8", errors="ignore")

    inicio = re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG.*?\*\*\*", texto, re.I | re.S)
    fim = re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG", texto, re.I)

    if inicio:
        texto = texto[inicio.end():]
    if fim:
        texto = texto[:fim.start()] if not inicio else texto[:texto.lower().rfind("*** end of")]

    return texto.replace("\r\n", "\n")


def ler_trecho(arquivo, posicao):
    texto = _carregar_texto(arquivo)

    if posicao >= len(texto.strip()):
        return "", posicao, True

    fim = min(posicao + TAMANHO_TRECHO, len(texto))

    if fim < len(texto):
        corte = texto.rfind("\n\n", posicao, fim)
        if corte == -1 or corte - posicao < TAMANHO_TRECHO // 2:
            corte = texto.rfind(". ", posicao, fim)
        if corte != -1 and corte > posicao:
            fim = corte + 1

    trecho = texto[posicao:fim].strip()
    terminou = fim >= len(texto)

    return trecho, fim, terminou


def escolher_livro(consulta=""):
    livros = [l for l in listar_livros() if not l[4]]

    if not livros:
        return None

    consulta = consulta.lower().strip()

    if consulta:
        for livro in livros:
            if consulta in livro[1].lower():
                return livro

    iniciados = [l for l in livros if l[2] > 0]
    return iniciados[0] if iniciados else livros[0]