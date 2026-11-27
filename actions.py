
from search import pesquisar_web
from brain import planejar_desenho, interpretar_memoria, interpretar_leitura
from drawing import executar_desenho
from reading import sincronizar_livros, ler_trecho, escolher_livro
from memory import salvar_memoria, atualizar_leitura

def executar_acao(acao):
    tipo = acao.get("tipo")

    if tipo == "refletir":
        return "Steve decidiu passar um tempo refletindo."

    elif tipo == "descansar":
        return "Steve decidiu descansar um pouco."
    
    elif tipo == "revisitar_memoria":
        consulta = acao.get("consulta", "").strip()

        if not consulta:
            return "Steve não informou qual lembrança deseja revisitar."

        print(f"\nSteve está recordando: {consulta}")

        reflexao = interpretar_memoria(consulta)

        return reflexao

    elif tipo == "observar":
        return "Steve observou o ambiente ao seu redor."

    elif tipo == "pesquisar":
        consulta = acao.get("consulta", "")

        if not consulta:
            return []

        return pesquisar_web(consulta)
    
    elif tipo == "desenhar":

        print("\nSteve está criando um desenho...")

        plano = planejar_desenho(acao.get("pensamento", ""))
        arquivo = executar_desenho(plano)

        titulo = plano.get("titulo", "Desenho sem título")
        motivo = plano.get("motivo", "Steve decidiu desenhar.")

        salvar_memoria(
            "criacao",
            f"Título: {titulo}\n"
            f"Motivo: {motivo}\n"
            f"Arquivo: {arquivo}"
        )

        return (
            f"Steve terminou seu desenho: {titulo}\n"
            f"Motivo: {motivo}\n"
            f"Arquivo: {arquivo}"
        )

    elif tipo == "ler":
        sincronizar_livros()

        livro = escolher_livro(acao.get("consulta", ""))

        if not livro:
            return "Steve procurou na estante, mas não havia nenhum livro para ler."

        arquivo, titulo, posicao, resumo, _ = livro

        trecho, nova_posicao, terminou = ler_trecho(arquivo, posicao)

        if not trecho:
            atualizar_leitura(arquivo, nova_posicao, resumo, concluido=True)
            return f"Steve já tinha chegado ao fim de '{titulo}'."

        print(f"\nSteve está lendo: {titulo}")

        reacao, novo_resumo = interpretar_leitura(titulo, trecho, resumo)

        atualizar_leitura(arquivo, nova_posicao, novo_resumo, concluido=terminou)

        final = "\n\nSteve terminou o livro!" if terminou else ""
        
        return f"Lendo '{titulo}':\n{reacao}{final}"

    else:
        return "Steve não conseguiu executar essa ação."
