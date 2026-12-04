
from .search import pesquisar_web
from .brain import (planejar_desenho, interpretar_memoria, interpretar_leitura,
                    sonhar, descansar_pensando, refletir_livremente,
                    termos_para_livros, escolher_livro_online)
from . import livros_online
from .memory import registrar_livro
from .drawing import executar_desenho
from .reading import sincronizar_livros, ler_trecho, escolher_livro
from .memory import salvar_memoria, atualizar_leitura

def executar_acao(acao):
    tipo = acao.get("tipo")

    if tipo == "refletir":
        reflexao, intencao = refletir_livremente()
        return reflexao + (f"\n\nDecidi: {intencao}" if intencao else "")

    elif tipo == "descansar":
        pensamento, intencao = descansar_pensando()
        return pensamento + (f"\n\nQuando levantar, quero: {intencao}" if intencao else "")

    elif tipo == "procurar_livro":
        return procurar_livro(acao.get("consulta", "").strip() or "histórias interessantes")

    elif tipo == "dormir":
        print("\nSteve foi dormir...")
        return sonhar()          # dict: sonho, sentimento, curiosidades, intencao
    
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


def procurar_livro(tema):
    """Busca livros gratuitos sobre o tema, deixa o Steve escolher um e o coloca na estante.
    Devolve {"texto", "fontes", "livro"}."""
    print(f"\nSteve está procurando um livro sobre: {tema}")
    ja_tem = {v["id"] for v in livros_online.catalogo().values()}
    termos_pt, termos_en = termos_para_livros(tema)

    candidatos, vistos = [], set(ja_tem)
    buscas = [(t, True) for t in termos_pt] + [(t, False) for t in termos_en]
    for termo, pt in buscas:
        for livro in livros_online.buscar(termo, so_portugues=pt, limite=5):
            if livro["id"] not in vistos:
                vistos.add(livro["id"]); candidatos.append(livro)
        if len(candidatos) >= 8:
            break
    sem_tema = not candidatos
    if sem_tema:                                     # nada sobre o tema: clássicos em português
        candidatos = [l for l in livros_online.buscar("", so_portugues=True, limite=12) if l["id"] not in ja_tem]
    if not candidatos:
        return {"texto": f"Procurei livros sobre {tema}, mas não consegui encontrar nenhum agora.", "fontes": []}

    i, motivo = escolher_livro_online(tema, candidatos[:8])
    livro = candidatos[i]
    arquivo = livros_online.baixar(livro, motivo)
    if not arquivo:
        return {"texto": f"Encontrei '{livro['titulo']}', mas não consegui baixá-lo.", "fontes": []}

    nome = livros_online.titulo_completo(livro)
    registrar_livro(arquivo, nome)
    salvar_memoria("livro", f"Encontrei o livro '{nome}' ao procurar sobre {tema}. {motivo}")
    salvar_memoria("intencao", f"Quero começar a ler '{livro['titulo']}'.")

    inicio, _, _ = ler_trecho(arquivo, 0)
    amostra = " ".join(inicio.split())[:400]
    texto = ((f"Não achei nada sobre {tema}, então fui olhar os clássicos. " if sem_tema else "")
             + f"Encontrei '{nome}' e coloquei na estante.\n\n{motivo}"
             + (f"\n\nAs primeiras linhas: “{amostra}…”" if amostra else ""))
    url = f"{livros_online.BASE}/ebooks/{livro['id']}"
    return {"texto": texto, "fontes": [{"titulo": f"{nome} (Projeto Gutenberg)", "url": url}], "livro": nome}
