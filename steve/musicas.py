"""Músicas da internet e a playlist do Steve.

buscar(termo)            -> [{"id", "titulo", "artista", "album", "genero", "ano", "duracao", "url"}]
adicionar(musica, ...)   -> grava a música em dados/playlist.json
playlist()               -> lista das músicas que o Steve adicionou (mais recentes primeiro)

Usa a API pública de busca do iTunes (não precisa de chave).
"""
import json
from datetime import datetime
from urllib.parse import quote_plus

import requests

from .config import ARQUIVO_PLAYLIST

API = "https://itunes.apple.com/search"
CABECALHO = {"User-Agent": "steve-musico/1.0"}


def buscar(termo, limite=10):
    """Músicas cujo nome, artista ou álbum combinam com o termo."""
    try:
        r = requests.get(API, params={"term": termo, "media": "music", "entity": "song", "limit": limite,
                                      "country": "BR"}, headers=CABECALHO, timeout=20)
        r.raise_for_status()
        resultados = r.json().get("results", [])
    except (requests.RequestException, ValueError) as erro:
        print(f"Erro ao buscar músicas: {erro}")
        return []
    musicas = []
    for x in resultados:
        if not x.get("trackId") or not x.get("trackName"):
            continue
        musicas.append({
            "id": x["trackId"],
            "titulo": x["trackName"],
            "artista": x.get("artistName", ""),
            "album": x.get("collectionName", ""),
            "genero": x.get("primaryGenreName", ""),
            "ano": (x.get("releaseDate") or "")[:4],
            "duracao": int((x.get("trackTimeMillis") or 0) / 1000),
            "url": x.get("trackViewUrl", ""),
        })
    return musicas


def playlist():
    try:
        lista = json.loads(ARQUIVO_PLAYLIST.read_text(encoding="utf-8"))
        return lista if isinstance(lista, list) else []
    except (OSError, ValueError):
        return []


def ids_na_playlist():
    return {m.get("id") for m in playlist()}


def link_youtube(musica):
    return "https://www.youtube.com/results?search_query=" + quote_plus(f"{musica['titulo']} {musica['artista']}")


def adicionar(musica, motivo="", tema=""):
    """Coloca a música no topo da playlist (sem repetir). Devolve o registro gravado."""
    registro = {**musica, "motivo": motivo, "tema": tema, "youtube": link_youtube(musica),
                "adicionada_em": datetime.now().isoformat(timespec="seconds")}
    lista = [m for m in playlist() if m.get("id") != musica["id"]]
    lista.insert(0, registro)
    try:
        ARQUIVO_PLAYLIST.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO_PLAYLIST.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError as erro:
        print(f"Não consegui salvar a playlist: {erro}")
    return registro


def nome(musica):
    return f"{musica['titulo']} — {musica['artista']}" if musica.get("artista") else musica["titulo"]
