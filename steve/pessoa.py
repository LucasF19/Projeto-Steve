"""Quem conversa com o Steve: o nome é perguntado na primeira vez que o app abre.

Fica em dados/preferencias.json (fora do git), junto com as escolhas da interface:
quem clona o repositório começa sem nome e diz o seu.
"""
import json
import re

from .config import ARQUIVO_PREFERENCIAS

TAMANHO_MAX = 30
SEM_NOME = "a pessoa que te visita"      # para os prompts, quando ela preferiu não dizer


def ler_preferencias():
    try:
        prefs = json.loads(ARQUIVO_PREFERENCIAS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return prefs if isinstance(prefs, dict) else {}


def salvar_preferencia(chave, valor):
    prefs = ler_preferencias()
    prefs[chave] = valor
    try:
        ARQUIVO_PREFERENCIAS.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO_PREFERENCIAS.write_text(json.dumps(prefs, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def limpar_nome(texto):
    """Só letras, números, espaço, hífen, ponto e apóstrofo (o nome entra nos prompts e nas memórias)."""
    texto = re.sub(r"[^\w\s'’.-]|_", "", str(texto or ""))
    return re.sub(r"\s+", " ", texto).strip()[:TAMANHO_MAX].strip()


def ja_respondeu():
    """Já perguntamos? (vale também se ela preferiu não dizer: não pergunta de novo)"""
    return "nome" in ler_preferencias()


def nome():
    """O nome da pessoa, ou "" se ela não disse."""
    return limpar_nome(ler_preferencias().get("nome"))


def definir_nome(texto):
    salvar_preferencia("nome", limpar_nome(texto))


def como_chamar():
    """Para os prompts: o nome ou, sem ele, uma descrição."""
    return nome() or SEM_NOME
