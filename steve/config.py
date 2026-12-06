"""Caminhos usados pelo cérebro do Steve (tudo que ele gera fica em dados/)."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = RAIZ / "dados"
DATABASE = PASTA_DADOS / "memories.db"
PASTA_LIVROS = PASTA_DADOS / "books"
PASTA_DESENHOS = PASTA_DADOS / "drawings"
ARQUIVO_PESQUISAS = PASTA_DADOS / "pesquisas.jsonl"   # histórico com as fontes (links)
ARQUIVO_PLAYLIST = PASTA_DADOS / "playlist.json"       # músicas que o Steve adicionou
ARQUIVO_PREFERENCIAS = PASTA_DADOS / "preferencias.json"  # escolhas da interface (tema claro/escuro)
ARQUIVO_ENV = RAIZ / ".env"
