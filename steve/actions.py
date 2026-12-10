
from .search import pesquisar_web
from .brain import (planejar_desenho, interpretar_memoria, interpretar_leitura,
                    sonhar, descansar_pensando, refletir_livremente, consolidar_dia,
                    termos_para_livros, escolher_livro_online,
                    termos_para_musicas, escolher_musica, escolher_compras, escolher_receita)
from . import livros_online, musicas, mercado, cozinha
from . import interior
from .memory import registrar_livro
from .drawing import executar_desenho
from .reading import sincronizar_livros, ler_trecho, ler_etapa, escolher_livro, ETAPAS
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

    elif tipo == "procurar_musica":
        return procurar_musica(acao.get("consulta", "").strip() or "músicas calmas")

    elif tipo == "ir_ao_mercado":
        return ir_ao_mercado(acao.get("consulta", "").strip())

    elif tipo == "cozinhar":
        return cozinhar(acao.get("consulta", "").strip())

    elif tipo == "dormir":
        print("\nSteve foi dormir...")
        diario = consolidar_dia()    # antes de dormir, escreve no diário o que viveu
        sonho = sonhar()             # dict: sonho, sentimento, curiosidades, intencao
        if diario:
            sonho["diario"] = diario
        return sonho
    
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

        trechos, nova_posicao, etapa, terminou = ler_etapa(arquivo, posicao)

        if not trechos:
            atualizar_leitura(arquivo, nova_posicao, resumo, concluido=True)
            return f"Steve já tinha chegado ao fim de '{titulo}'."

        print(f"\nSteve está lendo: {titulo} (etapa {etapa}/{ETAPAS})")

        reacao, novo_resumo = interpretar_leitura(
            titulo, "\n\n[...]\n\n".join(trechos), resumo, etapa=etapa, total_etapas=ETAPAS)

        atualizar_leitura(arquivo, nova_posicao, novo_resumo, concluido=terminou)

        progresso = f"Etapa {etapa}/{ETAPAS} concluída"
        final = "\n\nSteve terminou o livro!" if terminou else ""

        return f"Lendo '{titulo}' — {progresso}:\n{reacao}{final}"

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


def _lista(nomes):
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


def ir_ao_mercado(desejo=""):
    """O Steve está no mercadinho: escolhe o que levar, paga e guarda na despensa.
    Devolve {"texto", "compras", "total", "fala_caixa", "plano"} (o corpo usa as compras para
    andar pelas seções e passar no caixa)."""
    print(f"\nSteve foi ao mercado: {desejo or 'dar uma volta'}")
    escolha = escolher_compras(desejo)
    compras, plano, fala = escolha["compras"], escolha["plano"], escolha["fala_caixa"]
    total = mercado.total(compras)
    mercado.guardar_compras(compras)

    nomes = [p["nome"].split(" (")[0].lower() for p in compras]
    memoria = f"Fui ao mercadinho do bairro e comprei {_lista(nomes)} ({mercado.preco(total)})."
    if plano:
        memoria += " " + plano
    if fala:
        memoria += f' No caixa, disse para a {mercado.CAIXA}: "{fala}"'
    salvar_memoria("mercado", memoria)

    texto = "Fui ao mercadinho do bairro!"
    if desejo:
        texto += f" Saí querendo: {desejo}."
    if plano:
        texto += f"\n\n{plano}"
    texto += "\n\nNa sacolinha:\n" + "\n".join(f"• {p['nome']}  ({mercado.preco(p['preco'])})" for p in compras)
    texto += f"\n\nTotal no caixa: {mercado.preco(total)}."
    if fala:
        texto += f"\n\nPara a {mercado.CAIXA}, no caixa: “{fala}”"
    return {"texto": texto, "compras": compras, "total": total, "fala_caixa": fala, "plano": plano}


def cozinhar(desejo=""):
    """O Steve está no fogão: escolhe a receita, usa os ingredientes da despensa e anota no livro de receitas.
    Devolve {"texto", "receita"} (o corpo serve o prato na mesa e come)."""
    print(f"\nSteve foi cozinhar: {desejo or 'o que tiver'}")
    receita = escolher_receita(desejo)
    if not receita:
        salvar_memoria("receita", "Fui à cozinha, mas a despensa estava vazia. Preciso ir ao mercado.")
        return {"texto": "Abri a despensa e... não tinha nada. Vou precisar passar no mercadinho.", "receita": None}
    cozinha.usar_ingredientes(receita["ingredientes"])
    cozinha.anotar(receita)

    ingredientes = cozinha.nomes_ingredientes(receita["ingredientes"])
    memoria = f"Cozinhei {receita['nome']} com {_lista(ingredientes)} e comi na mesa."
    if receita.get("comentario"):
        memoria += " " + receita["comentario"]
    salvar_memoria("receita", memoria)

    texto = f"Cozinhei: {receita['nome']}!"
    if desejo:
        texto += f" Estava com vontade de: {desejo}."
    texto += "\n\nIngredientes:\n" + "\n".join(f"• {n}" for n in ingredientes)
    if receita.get("passos"):
        texto += "\n\nModo de preparo:\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(receita["passos"], 1))
    if receita.get("comentario"):
        texto += f"\n\n{receita['comentario']}"
    texto += f"\n\nNa despensa agora: {mercado.descrever_despensa()}."
    return {"texto": texto, "receita": receita}


def procurar_musica(tema):
    """Busca músicas sobre o tema, deixa o Steve escolher uma e a coloca na playlist.
    Devolve {"texto", "fontes", "musica"}."""
    print(f"\nSteve está procurando músicas sobre: {tema}")
    ja_tem = musicas.ids_na_playlist()
    atuais = [musicas.nome(m) for m in musicas.playlist()[:15]]

    candidatos, vistos, nomes = [], set(ja_tem), set()
    for termo in termos_para_musicas(tema, atuais):
        por_artista = {}
        for m in musicas.buscar(termo, limite=8):
            chave = (m["titulo"].lower(), m["artista"].lower())
            if m["id"] in vistos or chave in nomes:        # a mesma faixa aparece em vários álbuns
                continue
            if por_artista.get(m["artista"], 0) >= 3:      # variedade: no máximo 3 por artista
                continue
            por_artista[m["artista"]] = por_artista.get(m["artista"], 0) + 1
            vistos.add(m["id"]); nomes.add(chave); candidatos.append(m)
        if len(candidatos) >= 10:
            break
    if not candidatos:
        return {"texto": f"Procurei músicas sobre {tema}, mas não encontrei nada agora.", "fontes": []}

    i, motivo = escolher_musica(tema, candidatos[:10])
    escolhida = musicas.adicionar(candidatos[i], motivo, tema)
    nome = musicas.nome(escolhida)
    if escolhida.get("genero"):                    # o que ele escolhe vai formando o gosto dele
        interior.atual().adicionar_gosto(f"música {escolhida['genero']}", forca=0.5)
    salvar_memoria("musica", f"Adicionei '{nome}' à minha playlist ao procurar músicas sobre {tema}. {motivo}")

    detalhes = ", ".join(x for x in (escolhida.get("album"), escolhida.get("ano"), escolhida.get("genero")) if x)
    texto = (f"Adicionei '{nome}' à minha playlist.\n\n{motivo}"
             + (f"\n\n({detalhes})" if detalhes else "")
             + (f"\n\nAgora são {n} músicas na playlist." if (n := len(musicas.playlist())) > 1
                else "\n\nÉ a primeira música da minha playlist!"))
    fontes = [{"titulo": f"{nome} (YouTube)", "url": escolhida["youtube"]}]
    if escolhida.get("url"):
        fontes.append({"titulo": f"{nome} (Apple Music)", "url": escolhida["url"]})
    return {"texto": texto, "fontes": fontes, "musica": escolhida}
