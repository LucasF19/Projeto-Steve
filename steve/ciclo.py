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

from .brain import decidir as _decidir, interpretar_pesquisa
from .actions import executar_acao
from .memory import criar_tabela, salvar_memoria
from .config import ARQUIVO_PESQUISAS
from .necessidades import Necessidades

NECESSIDADES = Necessidades()

__all__ = ["preparar", "decidir", "executar_decisao", "necessidades", "definir_relogio", "continuar_dormindo"]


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

    elif tipo == "procurar_livro":
        saida["texto"] = resultado.get("texto", "")
        saida["fontes"] = resultado.get("fontes", [])

    elif tipo in ("refletir", "descansar"):
        saida["texto"] = str(resultado)      # já registrados na memória pelo cérebro

    else:
        saida["texto"] = str(resultado)
        salvar_memoria("acao", resultado)

        if tipo == "desenhar":
            achado = re.search(r"Arquivo: (.+)", saida["texto"])
            if achado:
                saida["imagem"] = achado.group(1).strip()

    NECESSIDADES.registrar(tipo, decisao.get("consulta", ""))
    saida["necessidades"] = NECESSIDADES.resumo()
    return saida
