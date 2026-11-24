
import sqlite3
from pathlib import Path

DATABASE = Path(__file__).parent / "database" / "memories.db"

def conectar():
    conexao = sqlite3.connect(DATABASE, timeout=800)
    conexao.execute("PRAGMA busy_timeout=80000")
    return conexao


def criar_tabela():
    DATABASE.parent.mkdir(exist_ok=True)

    conexao = conectar()

    try:
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS memorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo TEXT,
                conteudo TEXT,
                data DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conexao.commit()

    finally:
        conexao.close()
        

def buscar_memorias(consulta, limite=5):
    conexao = conectar()

    try:
        resultado = conexao.execute("""
            SELECT m.tipo, m.conteudo, m.data
            FROM memorias m
            WHERE m.conteudo LIKE ?
            ORDER BY m.id DESC
            LIMIT ?
        """, (f"%{consulta}%", limite))

        return resultado.fetchall()

    finally:
        conexao.close()


def salvar_memoria(tipo, conteudo):
    conexao = conectar()

    try:
        cursor = conexao.execute(
            "INSERT INTO memorias (tipo, conteudo) VALUES (?, ?)",
            (tipo, str(conteudo))
        )

        conexao.commit()

        return cursor.lastrowid

    finally:
        conexao.close()


def recuperar_memorias(limite=8):
    conexao = conectar()

    try:
        resultado = conexao.execute("""
            SELECT tipo, conteudo
            FROM memorias
            ORDER BY id DESC
            LIMIT ?
        """, (limite,))

        memorias = resultado.fetchall()

        return list(reversed(memorias))

    finally:
        conexao.close()
        
def ultimo_id():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT MAX(id) FROM memorias")
    resultado = cursor.fetchone()[0]

    conexao.close()
    return resultado or 0
