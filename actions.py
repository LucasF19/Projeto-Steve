
from search import pesquisar_web
from brain import planejar_desenho, interpretar_memoria
from drawing import executar_desenho
from memory import salvar_memoria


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

        plano = planejar_desenho()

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


    else:
        return "Steve não conseguiu executar essa ação."
