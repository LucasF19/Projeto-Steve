"""Um ciclo de vida do Steve, dividido em duas etapas:

1. decidir()           -> a IA escolhe o que fazer (pensamento, tipo, consulta)
2. executar_decisao()  -> a ação acontece e o resultado é guardado na memória

Ficam separadas para que o mundo visual possa levar o Steve até o lugar
certo (computador, estante, janela...) entre a decisão e a execução.
Usado por autonomo.py (terminal) e por vida/ (mundo visual).
"""
import json
import re
from datetime import datetime

from .brain import decidir as _decidir, interpretar_pesquisa, pensar, puxar_assunto
from .actions import executar_acao
from .memory import criar_tabela, salvar_memoria
from .config import ARQUIVO_PESQUISAS
from .necessidades import Necessidades
from . import interior as _interior
from . import mercado as _mercado
from . import combinados as _combinados

NECESSIDADES = Necessidades()

__all__ = ["preparar", "decidir", "executar_decisao", "necessidades", "definir_relogio", "continuar_dormindo",
           "conversar", "interior", "iniciativa", "registrar_acontecimento"]


def conversar(mensagem, contexto="", conversa_recente=""):
    """A pessoa falou com o Steve: ele responde (e guarda a conversa na memória)."""
    _interior.atual().conversou()
    resposta = pensar(mensagem, contexto, conversa_recente).strip()
    _combinados.analisar_em_segundo_plano(mensagem, resposta)    # promessas e o que ele aprendeu da pessoa
    return resposta


def interior():
    """Humor, projeto e gostos, para a interface."""
    return _interior.atual().resumo()


def iniciativa(saida=None, abertura=False):
    """Se o Steve quiser puxar conversa agora, devolve o que ele diz; senão, None.
    abertura=True: o programa acabou de abrir (a pessoa chegou)."""
    it = _interior.atual()
    motivo = it.quer_puxar_assunto(saida, abertura)
    if not motivo:
        return None
    fala = puxar_assunto(motivo, (saida or {}).get("texto", ""))
    if fala:
        it.falou_por_conta()
    return fala or None


def preparar():
    """Cria as tabelas do banco, se ainda não existirem."""
    criar_tabela()


def decidir(contexto_mundo=""):
    """A IA escolhe o que fazer, entre o que as necessidades permitem agora."""
    return _decidir(contexto_mundo, NECESSIDADES)


def necessidades():
    """Estado atual das necessidades, para a interface."""
    return NECESSIDADES.resumo()


def continuar_dormindo():
    return NECESSIDADES.continuar_dormindo()


def registrar_acontecimento(texto):
    """Algo aconteceu na casa (chuva, carta, passarinho): fica na memória para ele comentar depois."""
    salvar_memoria("acontecimento", texto)


def definir_relogio(funcao_hora):
    """O mundo visual informa a hora dele (noite = mais vontade de dormir)."""
    NECESSIDADES.hora = funcao_hora


def registrar_pesquisa(decisao, saida):
    """Guarda a pesquisa com as fontes (título + link) para o histórico da interface."""
    registro = {
        "data": datetime.now().isoformat(timespec="seconds"),
        "consulta": decisao.get("consulta", ""),
        "pensamento": decisao.get("pensamento", ""),
        "texto": saida["texto"],
        "fontes": [{"titulo": f.get("titulo", ""), "url": f.get("url", "")} for f in saida["fontes"]],
    }
    try:
        ARQUIVO_PESQUISAS.parent.mkdir(parents=True, exist_ok=True)
        with open(ARQUIVO_PESQUISAS, "a", encoding="utf-8") as arq:
            arq.write(json.dumps(registro, ensure_ascii=False) + "\n")
    except OSError:
        pass        # o histórico é só para a interface; não pode derrubar o ciclo


def executar_decisao(decisao):
    """Executa a decisão e devolve um resumo para exibir:

    {"tipo", "texto", "fontes": [{"titulo", "url"}], "imagem": caminho|None}
    """
    tipo = decisao["tipo"]
    resultado = executar_acao(decisao)
    saida = {"tipo": tipo, "texto": "", "fontes": [], "imagem": None}

    if tipo == "pesquisar":
        if resultado:
            # interpretar_pesquisa já salva a pesquisa e o conhecimento na memória
            saida["texto"] = interpretar_pesquisa(decisao["consulta"], resultado)
            saida["fontes"] = resultado
            registrar_pesquisa(decisao, saida)
        else:
            saida["texto"] = "Nenhum resultado encontrado."
            salvar_memoria("pesquisa_vazia", decisao["consulta"])

    elif tipo in ("revisitar_memoria", "ler"):
        # essas ações já registram a própria memória
        saida["texto"] = str(resultado)

    elif tipo == "dormir":
        sonho = resultado if isinstance(resultado, dict) else {"sonho": str(resultado)}
        saida["texto"] = sonho.get("sonho", "")
        saida["sonho"] = sonho
        saida["curiosidades"] = sonho.get("curiosidades", [])

    elif tipo in ("procurar_livro", "procurar_musica"):
        saida["texto"] = resultado.get("texto", "")
        saida["fontes"] = resultado.get("fontes", [])
        if resultado.get("livro"):
            saida["livro"] = resultado["livro"]
        if resultado.get("musica"):
            saida["musica"] = resultado["musica"]

    elif tipo in ("refletir", "descansar"):
        saida["texto"] = str(resultado)      # já registrados na memória pelo cérebro

    elif tipo == "ir_ao_mercado":            # a memória já foi salva; o corpo usa as compras
        for chave in ("texto", "compras", "total", "fala_caixa"):
            saida[chave] = resultado.get(chave, saida.get(chave))

    elif tipo == "cozinhar":                 # a memória já foi salva; o corpo serve o prato e come
        saida["texto"] = resultado.get("texto", "")
        saida["receita"] = resultado.get("receita")

    else:
        saida["texto"] = str(resultado)
        salvar_memoria("acao", resultado)

        if tipo == "desenhar":
            achado = re.search(r"Arquivo: (.+)", saida["texto"])
            if achado:
                saida["imagem"] = achado.group(1).strip()

    if tipo not in ("ir_ao_mercado", "dormir", "cozinhar") and _mercado.usar_algo():
        NECESSIDADES.beliscou()              # de vez em quando ele come ou usa algo da despensa
    NECESSIDADES.registrar(tipo, decisao.get("consulta", ""))
    saida["necessidades"] = NECESSIDADES.resumo()

    # humor e projeto reagem ao que aconteceu
    for tipo_memoria, texto in _interior.atual().reagir(tipo, saida, decisao.get("consulta", "")):
        salvar_memoria(tipo_memoria, texto)
        saida["texto"] = (saida["texto"] + "\n\n" + texto).strip()
        saida["projeto_evento"] = texto
    saida["interior"] = _interior.atual().resumo()

    combinado = _combinados.cumprir(tipo, decisao.get("consulta", ""), saida["texto"])
    if combinado:                            # fez o que tinha prometido na conversa
        saida["combinado"] = combinado
        salvar_memoria("acao", f"Cumpri o que tinha combinado: {combinado}.")
    return saida
