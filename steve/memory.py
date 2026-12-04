
import sqlite3
from pathlib import Path

from .config import DATABASE

def conectar():
    conexao = sqlite3.connect(DATABASE, timeout=800)
    conexao.execute("PRAGMA busy_timeout=80000")
    return conexao


def criar_tabela():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)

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
        
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS livros (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                arquivo TEXT UNIQUE,
                titulo TEXT,
                posicao INTEGER DEFAULT 0,
                resumo TEXT DEFAULT '',
                concluido INTEGER DEFAULT 0,
                ultima_leitura DATETIME
            )
        """)
        
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS conhecimentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assunto TEXT NOT NULL,
                pergunta TEXT NOT NULL,
                resposta TEXT NOT NULL,
                palavras_chave TEXT DEFAULT '',
                origem TEXT DEFAULT 'pesquisa',
                data DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conexao.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS conhecimentos_busca
            USING fts5(
                assunto,
                pergunta,
                resposta,
                palavras_chave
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

def recuperar_decisoes(limite=8):
    conexao = conectar()

    try:
        resultado = conexao.execute("""
            SELECT conteudo
            FROM memorias
            WHERE tipo = 'decisao'
            ORDER BY id DESC
            LIMIT ?
        """, (limite,))

        return [linha[0] for linha in resultado.fetchall()]

    finally:
        conexao.close()

        
def ultimo_id():
    conexao = conectar()

    try:
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT MAX(id)
            FROM memorias
            WHERE tipo = 'steve'
        """)

        resultado = cursor.fetchone()[0]

        return resultado or 0

    finally:
        conexao.close()
        
def recuperar_pensamentos(limite=10):
    conexao = conectar()
    
    try:
        resultado = conexao.execute("""
            SELECT conteudo
            FROM memorias
            WHERE tipo = 'steve'
            ORDER BY id DESC
            LIMIT ?
        """, (limite,))
        return [linha[0] for linha in resultado.fetchall()]
    finally:
        conexao.close()
        
def registrar_livro(arquivo, titulo):
    conexao = conectar()
    
    try:
        conexao.execute(
            "INSERT OR IGNORE INTO livros (arquivo, titulo) VALUES (?, ?)",
            (arquivo, titulo)
        )
        
        conexao.commit()
    finally:
        conexao.close()
        
def listar_livros():
    conexao = conectar()
    
    try:
        resultado = conexao.execute("""
            SELECT arquivo, titulo, posicao, resumo, concluido
            FROM livros
            ORDER BY concluido ASC, ultima_leitura DESC
        """)
        
        return resultado.fetchall()
    finally:
        conexao.close()
        
def atualizar_leitura(arquivo, posicao, resumo, concluido=False):
    conexao = conectar()
    
    try:
        conexao.execute("""
            UPDATE livros
            SET posicao = ?, resumo = ?, concluido = ?,
                ultima_leitura = CURRENT_TIMESTAMP
            WHERE arquivo = ?
        """, (posicao, resumo, int(concluido), arquivo))
        conexao.commit()
        
    finally:
        conexao.close()
        
def salvar_conhecimento(
    assunto,
    pergunta,
    resposta,
    palavras_chave=""
):
    conexao = conectar()

    try:
        cursor = conexao.execute("""
            INSERT INTO conhecimentos
            (assunto, pergunta, resposta, palavras_chave)
            VALUES (?, ?, ?, ?)
        """, (assunto, pergunta, resposta, palavras_chave))

        conhecimento_id = cursor.lastrowid

        conexao.execute("""
            INSERT INTO conhecimentos_busca
            (rowid, assunto, pergunta, resposta, palavras_chave)
            VALUES (?, ?, ?, ?, ?)
        """, (
            conhecimento_id,
            assunto,
            pergunta,
            resposta,
            palavras_chave
        ))

        conexao.commit()

        return conhecimento_id

    except sqlite3.Error:
        conexao.rollback()
        raise

    finally:
        conexao.close()

        
def buscar_conhecimentos(consulta, limite=5):
    conexao = conectar()

    try:
        palavras = [
            palavra.strip()
            for palavra in consulta.split()
            if len(palavra.strip()) > 2
        ]

        if not palavras:
            return []

        expressao = " OR ".join(
            f'"{palavra.replace(chr(34), "")}"'
            for palavra in palavras
        )

        resultado = conexao.execute("""
            SELECT
                c.assunto,
                c.pergunta,
                c.resposta,
                c.palavras_chave
            FROM conhecimentos_busca b
            JOIN conhecimentos c ON c.id = b.rowid
            WHERE conhecimentos_busca MATCH ?
            ORDER BY rank
            LIMIT ?
        """, (expressao, limite))

        return resultado.fetchall()

    except sqlite3.OperationalError:
        return []

    finally:
        conexao.close()

def recuperar_por_tipo(tipo, limite=3):
    """Últimas memórias de um tipo (ex.: 'intencao', 'sonho'), da mais nova para a mais antiga."""
    conexao = conectar()

    try:
        resultado = conexao.execute("""
            SELECT conteudo
            FROM memorias
            WHERE tipo = ?
            ORDER BY id DESC
            LIMIT ?
        """, (tipo, limite))
        return [linha[0] for linha in resultado.fetchall()]
    finally:
        conexao.close()
