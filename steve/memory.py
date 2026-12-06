
import re
import sqlite3
from pathlib import Path

from .config import DATABASE
from .necessidades import PALAVRAS_VAZIAS

# Tipos que não valem a pena numa busca por assunto (só o nome da atividade)
TIPOS_FORA_DA_BUSCA = ("decisao",)


def termos_busca(texto):
    """Transforma um texto numa busca FTS5 por prefixos: "abelhas, mel" -> "abelh"* OR "mel"*.
    Cortar o fim das palavras longas faz a busca achar plurais e variações (abelha, abelhudo)."""
    termos = []
    for palavra in re.findall(r"\w{3,}", (texto or "").lower()):
        if palavra in PALAVRAS_VAZIAS or palavra.isdigit():
            continue
        raiz = palavra[:max(4, len(palavra) - 2)] if len(palavra) >= 6 else palavra
        termos.append(f'"{raiz}"*')
    return " OR ".join(dict.fromkeys(termos))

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

        criar_busca_memorias(conexao)

        conexao.commit()

    finally:
        conexao.close()
        

def criar_busca_memorias(conexao):
    """Índice de texto (FTS5) das memórias, mantido em dia por gatilhos.
    Ignora acentos (música = musica). Na primeira vez, indexa as memórias que já existem."""
    ja_existia = conexao.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'memorias_busca'").fetchone()

    conexao.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS memorias_busca
        USING fts5(
            conteudo,
            content='memorias',
            content_rowid='id',
            tokenize='unicode61 remove_diacritics 2'
        )
    """)
    conexao.executescript("""
        CREATE TRIGGER IF NOT EXISTS memorias_busca_ai AFTER INSERT ON memorias BEGIN
            INSERT INTO memorias_busca (rowid, conteudo) VALUES (new.id, new.conteudo);
        END;
        CREATE TRIGGER IF NOT EXISTS memorias_busca_ad AFTER DELETE ON memorias BEGIN
            INSERT INTO memorias_busca (memorias_busca, rowid, conteudo) VALUES ('delete', old.id, old.conteudo);
        END;
        CREATE TRIGGER IF NOT EXISTS memorias_busca_au AFTER UPDATE ON memorias BEGIN
            INSERT INTO memorias_busca (memorias_busca, rowid, conteudo) VALUES ('delete', old.id, old.conteudo);
            INSERT INTO memorias_busca (rowid, conteudo) VALUES (new.id, new.conteudo);
        END;
    """)

    if not ja_existia:
        conexao.execute("INSERT INTO memorias_busca (memorias_busca) VALUES ('rebuild')")


def _buscar_memorias_simples(conexao, consulta, limite):
    """Busca antiga (LIKE), usada se o índice de texto não estiver disponível."""
    return conexao.execute("""
        SELECT m.tipo, m.conteudo, m.data
        FROM memorias m
        WHERE m.conteudo LIKE ?
        ORDER BY m.id DESC
        LIMIT ?
    """, (f"%{consulta}%", limite)).fetchall()


def buscar_memorias(consulta, limite=5, ignorar_recentes=0):
    """Memórias mais relacionadas ao assunto (da mais relevante para a menos).

    consulta: texto livre ou termos separados por vírgula ("abelhas, mel").
    ignorar_recentes: pula as N memórias mais novas (que já estão no prompt como
    lembranças recentes), para trazer de volta coisas mais antigas.
    """
    conexao = conectar()

    try:
        expressao = termos_busca(consulta)
        if not expressao:
            return []

        fora = ",".join("?" * len(TIPOS_FORA_DA_BUSCA))
        try:
            return conexao.execute(f"""
                SELECT m.tipo, m.conteudo, m.data
                FROM memorias_busca b
                JOIN memorias m ON m.id = b.rowid
                WHERE memorias_busca MATCH ?
                  AND m.tipo NOT IN ({fora})
                  AND m.id <= (SELECT COALESCE(MAX(id), 0) FROM memorias) - ?
                ORDER BY bm25(memorias_busca)
                LIMIT ?
            """, (expressao, *TIPOS_FORA_DA_BUSCA, ignorar_recentes, limite)).fetchall()
        except sqlite3.OperationalError:
            return _buscar_memorias_simples(conexao, consulta, limite)

    finally:
        conexao.close()


def memorias_desde(ultimo_id, limite=200):
    """Memórias guardadas depois de ultimo_id: [(id, tipo, conteudo, data)], em ordem."""
    conexao = conectar()

    try:
        return conexao.execute("""
            SELECT id, tipo, conteudo, data
            FROM memorias
            WHERE id > ?
            ORDER BY id
            LIMIT ?
        """, (ultimo_id, limite)).fetchall()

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
        expressao = termos_busca(consulta)

        if not expressao:
            return []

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
