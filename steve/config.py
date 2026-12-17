"""Caminhos usados pelo cérebro do Steve (tudo que ele gera fica em dados/)."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = RAIZ / "dados"
DATABASE = PASTA_DADOS / "memories.db"
PASTA_LIVROS = PASTA_DADOS / "books"
PASTA_DESENHOS = PASTA_DADOS / "drawings"
ARQUIVO_PESQUISAS = PASTA_DADOS / "pesquisas.jsonl"   # histórico com as fontes (links)
ARQUIVO_PLAYLIST = PASTA_DADOS / "playlist.json"       # músicas que o Steve adicionou
ARQUIVO_PREFERENCIAS = PASTA_DADOS / "preferencias.json"  # tema do painel e nome de quem usa o app
ARQUIVO_CASA = PASTA_DADOS / "casa.json"                 # o que a casa guarda (regas da planta...)
ARQUIVO_COMBINADOS = PASTA_DADOS / "combinados.json"     # promessas da conversa e o que ele sabe da pessoa
ARQUIVO_ENV = RAIZ / ".env"
