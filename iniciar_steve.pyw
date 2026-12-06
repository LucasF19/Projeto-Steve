"""Abre o Steve com dois cliques (usado pelo atalho da Área de Trabalho).

- roda sem janela de terminal (.pyw)
- liga o Ollama se ele ainda não estiver rodando
- o que o Steve escreveria no terminal vai para dados/steve.log
- se algo der errado, mostra uma mensagem em vez de fechar em silêncio
"""
import os
import subprocess
import sys
import time
import traceback
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
os.chdir(RAIZ)
sys.path.insert(0, str(RAIZ))

LOG = RAIZ / "dados" / "steve.log"
LOG.parent.mkdir(parents=True, exist_ok=True)
_log = open(LOG, "w", encoding="utf-8", buffering=1)
sys.stdout = sys.stderr = _log          # pythonw não tem terminal: os prints vão para o log

OLLAMA_URL = "http://localhost:11434/api/tags"


def avisar(titulo, texto):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, texto, titulo, 0x10)
    except Exception:
        pass


def ollama_ligado():
    try:
        with urllib.request.urlopen(OLLAMA_URL, timeout=2):
            return True
    except Exception:
        return False


def ligar_ollama():
    """Inicia 'ollama serve' escondido e espera até 30 s ele responder."""
    if ollama_ligado():
        return True
    print("Ligando o Ollama...")
    try:
        subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as erro:
        print(f"Não consegui iniciar o Ollama: {erro}")
        return False
    for _ in range(60):
        if ollama_ligado():
            return True
        time.sleep(0.5)
    return False


if __name__ == "__main__":
    try:
        if not ligar_ollama():
            avisar("Steve", "Não consegui ligar o Ollama.\n\nAbra um terminal e rode:  ollama serve\n"
                            "Depois clique no ícone do Steve de novo.")
            sys.exit(1)
        from vida.app import main
        main()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        avisar("Steve", "O Steve encontrou um problema e precisou fechar.\n\n"
                        f"{traceback.format_exc(limit=3)}\n\nDetalhes em: {LOG}")
