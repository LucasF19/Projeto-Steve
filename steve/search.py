
from tavily import TavilyClient
import os
from dotenv import load_dotenv

from .config import ARQUIVO_ENV

load_dotenv(ARQUIVO_ENV)

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

def pesquisar_web(consulta):
    print(f"\n🤓 Steve está pesquisando: {consulta}")

    try:
        resposta = client.search(
            query=f"{consulta}",
            search_depth="basic",
            max_results=5,
            topic="general",
            country="Brazil"
        )
        
        informacoes = []

        for resultado in resposta.get("results", []):
            informacoes.append({
                "titulo": resultado.get("title", "Sem título"),
                "descricao": resultado.get("content", "Sem descrição"),
                "url": resultado.get("url", "")
            })

        if not informacoes:
            print("Nenhum resultado encontrado.")
            return []

        return informacoes

    except Exception as erro:
        print(f"Erro durante a pesquisa: {erro}")
        return []