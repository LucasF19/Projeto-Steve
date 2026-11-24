
from ddgs import DDGS

def pesquisar_web(consulta):
    print(f"\n🤓 Steve está pesquisando: {consulta}")

    try:
        resultados = DDGS().text(
            consulta,
            max_results=5
        )

        if not resultados:
            return []

        informacoes = []

        for resultado in resultados:
            informacoes.append({
                "titulo": resultado.get("title", "Sem título"),
                "descricao": resultado.get("body", "Sem descrição"),
                "url": resultado.get("href", "")
            })

        return informacoes

    except Exception as erro:
        print(f"Erro durante a pesquisa: {erro}")
        return []
