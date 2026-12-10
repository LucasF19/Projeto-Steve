import re
from pathlib import Path

from .memory import registrar_livro, listar_livros

from .config import PASTA_LIVROS
TAMANHO_TRECHO = 2000
ETAPAS = 3    # cada livro é lido em 3 etapas (1/5, 2/5, ...)
AMOSTRAS_POR_ETAPA = 3     # trechos que o Steve realmente lê em cada etapa
TAMANHO_AMOSTRA = 1500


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


def _ajustar_fim(texto, inicio, fim):
    """Recua o fim até um parágrafo ou ponto final, para não cortar frases."""
    if fim >= len(texto):
        return len(texto)
    corte = texto.rfind("\n\n", inicio, fim)
    if corte == -1 or corte - inicio < (fim - inicio) // 2:
        corte = texto.rfind(". ", inicio, fim)
    return corte + 1 if corte != -1 and corte > inicio else fim


def etapa_atual(arquivo, posicao):
    """Número da etapa (1..ETAPAS) em que a posição está."""
    total = len(_carregar_texto(arquivo)) or 1
    return min(ETAPAS, int(posicao / total * ETAPAS) + 1)


def ler_etapa(arquivo, posicao):
    """Lê a etapa inteira em que a posição está, por amostras espalhadas nela.

    Devolve (trechos, nova_posicao, etapa, terminou)."""
    texto = _carregar_texto(arquivo)
    total = len(texto)

    if posicao >= len(texto.strip()):
        return [], posicao, ETAPAS, True

    etapa = min(ETAPAS, int(posicao / total * ETAPAS) + 1)
    fim_etapa = total if etapa == ETAPAS else int(total * etapa / ETAPAS)

    trechos = []
    passo = max(1, (fim_etapa - posicao) // AMOSTRAS_POR_ETAPA)
    for i in range(AMOSTRAS_POR_ETAPA):
        inicio = posicao + i * passo
        if inicio >= fim_etapa:
            break
        if i:  # começa num parágrafo, não no meio de uma frase
            limite = min(fim_etapa, inicio + 500)
            p = texto.find("\n\n", inicio, limite)
            if p == -1:
                p = texto.find(". ", inicio, limite)
            inicio = p + 2 if p != -1 else inicio
        fim = _ajustar_fim(texto, inicio, min(inicio + TAMANHO_AMOSTRA, fim_etapa))
        trecho = texto[inicio:fim].strip()
        if trecho:
            trechos.append(trecho)

    terminou = fim_etapa >= total
    return trechos, fim_etapa, etapa, terminou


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