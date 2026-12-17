import math
import os
import re
from datetime import datetime

import pygame

from casa.engine import ui
from casa.engine.ui import caixa, quebrar, tingir
from steve import pessoa
from . import acervo

LARGURA = 460

ROTULOS = {
    "pesquisar": "Pesquisando",
    "desenhar": "Pintando",
    "ler": "Lendo",
    "refletir": "Refletindo",
    "revisitar_memoria": "Relembrando",
    "descansar": "Descansando",
    "dormir": "Dormindo",
    "procurar_livro": "Procurando livro",
    "procurar_musica": "Procurando música",
    "ir_ao_mercado": "No mercado",
    "cozinhar": "Cozinhando",
}

BALAO = {
    "pesquisar": "pesquisando...",
    "desenhar": "pintando...",
    "ler": "lendo...",
    "refletir": "hmm...",
    "revisitar_memoria": "lembrando...",
    "descansar": "zzz",
    "dormir": "zzz",
    "procurar_livro": "que livro ler?",
    "procurar_musica": "que música ouvir?",
    "ir_ao_mercado": "o que levar?",
    "cozinhar": "o que cozinhar?",
}

ABAS = [("agora", "Agora"), ("pesquisa", "Pesquisa"), ("historico", "Histórico"),
        ("livros", "Livros"), ("musicas", "Músicas"), ("desenhos", "Desenhos"),
        ("sonhos", "Sonhos"), ("memorias", "Memórias"), ("conversa", "Conversa")]
COLUNAS_ABAS = 3

CORES_DISCO_BASE = [(120, 214, 140), (255, 160, 120), (168, 146, 255), (99, 179, 255), (255, 196, 99),
                    (255, 140, 180), (110, 220, 190)]


# atividades em que o cartão continua descrevendo algo em andamento depois do resultado
AINDA_FAZENDO = {"dormir", "descansar", "ir_ao_mercado", "cozinhar"}

def aplicar_tema(nome=None):
    global BORDA, BORDA_FORTE, CARTAO, CARTAO_2, HOVER, HOVER_2, CORES_ATIVIDADE, DESTAQUE, ERRO, OK
    global FUNDO_A, FUNDO_B, SUAVE, TEXTO, TEXTO_2, APAGADO, SOBRE_COR, LINK, COR_PESSOA
    global CORES_MEMORIA, CORES_NECESSIDADE, COR_ABA, COR_MUSICA, CORES_DISCO, COR_SONHO_TEXTO, COR_INTENCAO
    if nome:
        ui.definir_tema(nome)
    BORDA, BORDA_FORTE, CARTAO, CARTAO_2 = ui.BORDA, ui.BORDA_FORTE, ui.CARTAO, ui.CARTAO_2
    HOVER, HOVER_2, FUNDO_A, FUNDO_B = ui.HOVER, ui.HOVER_2, ui.FUNDO_A, ui.FUNDO_B
    TEXTO, TEXTO_2, SUAVE, APAGADO, SOBRE_COR = ui.TEXTO, ui.TEXTO_2, ui.SUAVE, ui.APAGADO, ui.SOBRE_COR
    DESTAQUE, ERRO, OK, LINK = ui.DESTAQUE, ui.ERRO, ui.OK, ui.LINK
    COR_PESSOA = LINK
    CORES_ATIVIDADE = ui.CORES_ATIVIDADE
    extra = ui.CORES_EXTRA
    COR_SONHO_TEXTO, COR_INTENCAO = extra["sonho_texto"], extra["intencao"]
    CORES_MEMORIA = {"pesquisa": CORES_ATIVIDADE["pesquisar"], "decisao": DESTAQUE, "curiosidade": extra["curiosidade"],
                     "steve": CORES_ATIVIDADE["refletir"], "acao": OK, "leitura": CORES_ATIVIDADE["ler"],
                     "sonho": CORES_ATIVIDADE["dormir"], "intencao": extra["intencao"],
                     "reflexao": CORES_ATIVIDADE["refletir"], "descanso": CORES_ATIVIDADE["descansar"],
                     "criacao": CORES_ATIVIDADE["desenhar"], "musica": CORES_ATIVIDADE["procurar_musica"],
                     "livro": CORES_ATIVIDADE["procurar_livro"], "diario": extra["diario"], "gosto": extra["gosto"],
                     "mercado": CORES_ATIVIDADE["ir_ao_mercado"], "receita": CORES_ATIVIDADE["cozinhar"],
                     "opiniao": extra["opiniao"], "projeto": extra["intencao"], "conquista": OK, "usuario": LINK}
    CORES_NECESSIDADE = {"fome": CORES_ATIVIDADE["cozinhar"], "curiosidade": CORES_ATIVIDADE["pesquisar"], "criatividade": CORES_ATIVIDADE["desenhar"],
                         "reflexao": CORES_ATIVIDADE["refletir"], "novidade": DESTAQUE}
    # cor de cada aba quando selecionada
    COR_ABA = {"agora": DESTAQUE, "pesquisa": CORES_ATIVIDADE["pesquisar"],
               "historico": CORES_ATIVIDADE["revisitar_memoria"], "livros": CORES_ATIVIDADE["ler"],
               "musicas": CORES_ATIVIDADE["procurar_musica"], "desenhos": CORES_ATIVIDADE["desenhar"],
               "sonhos": CORES_ATIVIDADE["dormir"], "memorias": CORES_ATIVIDADE["refletir"], "conversa": LINK}
    COR_MUSICA = CORES_ATIVIDADE["procurar_musica"]
    # selos dos discos: no claro, um pouco mais escuros para não sumirem no papel
    CORES_DISCO = CORES_DISCO_BASE if ui.TEMA == "escuro" else \
        [ui.misturar(c, (0, 0, 0), 0.18) for c in CORES_DISCO_BASE]


aplicar_tema()

AVATAR = os.path.join(os.path.dirname(__file__), "..", "casa", "assets", "characters", "steve", "steve_sheet.png")


# ---------------------------------------------------------------- ícones (vetoriais)
def icone(nome, sup, centro, tam, cor):
    """Desenha um ícone simples de traço, centrado, com 'tam' de lado."""
    cx, cy = centro
    r = tam / 2
    lw = max(2, int(tam / 11))
    if nome == "agora":                                     # pulso / atividade
        pts = [(cx - r, cy), (cx - r * .45, cy), (cx - r * .2, cy - r * .7), (cx + r * .15, cy + r * .7),
               (cx + r * .4, cy - r * .2), (cx + r * .55, cy), (cx + r, cy)]
        pygame.draw.lines(sup, cor, False, pts, lw)
    elif nome == "pesquisa":                                # lupa
        pygame.draw.circle(sup, cor, (cx - r * .15, cy - r * .15), r * .58, lw)
        pygame.draw.line(sup, cor, (cx + r * .28, cy + r * .28), (cx + r * .85, cy + r * .85), lw + 1)
    elif nome == "historico":                               # relógio com seta
        pygame.draw.circle(sup, cor, centro, r * .8, lw)
        pygame.draw.line(sup, cor, centro, (cx, cy - r * .45), lw)
        pygame.draw.line(sup, cor, centro, (cx + r * .35, cy + r * .2), lw)
        pygame.draw.polygon(sup, cor, [(cx - r * .95, cy - r * .55), (cx - r * .55, cy - r * .2), (cx - r * 1.05, cy - r * .05)])
    elif nome == "desenhos":                                # quadro com montanha
        rr = pygame.Rect(0, 0, tam * .9, tam * .72); rr.center = centro
        pygame.draw.rect(sup, cor, rr, lw, border_radius=max(2, int(tam / 8)))
        pygame.draw.lines(sup, cor, False, [(rr.x + lw, rr.bottom - lw * 1.5), (rr.x + rr.w * .38, rr.y + rr.h * .45),
                                            (rr.x + rr.w * .6, rr.y + rr.h * .7), (rr.x + rr.w * .75, rr.y + rr.h * .55),
                                            (rr.right - lw, rr.bottom - lw * 1.5)], lw)
        pygame.draw.circle(sup, cor, (rr.x + rr.w * .72, rr.y + rr.h * .3), max(2, tam / 12))
    elif nome == "memorias":                                # livro aberto
        pygame.draw.lines(sup, cor, False, [(cx, cy + r * .6), (cx - r * .9, cy + r * .45), (cx - r * .9, cy - r * .6),
                                            (cx, cy - r * .45), (cx, cy + r * .6)], lw)
        pygame.draw.lines(sup, cor, False, [(cx, cy + r * .6), (cx + r * .9, cy + r * .45), (cx + r * .9, cy - r * .6),
                                            (cx, cy - r * .45)], lw)
    elif nome == "livros":                                  # livros em pé na estante
        for i, (dx, h, inc) in enumerate(((-.7, 1.3, 0), (-.25, 1.5, 0), (.25, 1.15, 0), (.55, 1.35, .35))):
            x0 = cx + dx * r
            base = cy + r * .75
            pygame.draw.line(sup, cor, (x0, base), (x0 + inc * r, base - h * r), lw + 1)
        pygame.draw.line(sup, cor, (cx - r * .95, cy + r * .9), (cx + r * .95, cy + r * .9), lw)
    elif nome == "sonhos":                                  # lua e estrelinha
        lua = pygame.Rect(0, 0, r * 1.5, r * 1.5); lua.center = (cx - r * .1, cy + r * .05)
        pygame.draw.arc(sup, cor, lua, math.radians(75), math.radians(345), lw)
        pygame.draw.arc(sup, cor, lua.move(r * .38, -r * .3).inflate(-r * .35, -r * .35), math.radians(150), math.radians(290), lw)
        pygame.draw.circle(sup, cor, (cx + r * .7, cy - r * .65), max(1, tam / 12))
        pygame.draw.circle(sup, cor, (cx + r * .45, cy + r * .5), max(1, tam / 16))
    elif nome == "conversa":                                # balão de fala
        rr = pygame.Rect(0, 0, tam * .9, tam * .64); rr.center = (cx, cy - r * .12)
        pygame.draw.rect(sup, cor, rr, lw, border_radius=max(3, int(tam / 4)))
        pygame.draw.polygon(sup, cor, [(rr.x + rr.w * .25, rr.bottom - 1), (rr.x + rr.w * .2, rr.bottom + r * .42),
                                       (rr.x + rr.w * .48, rr.bottom - 1)])
        for i in (-1, 0, 1):
            pygame.draw.circle(sup, cor, (rr.centerx + i * rr.w * .22, rr.centery), max(1, tam / 14))
    elif nome == "enviar":                                  # aviãozinho de papel
        pygame.draw.polygon(sup, cor, [(cx - r * .8, cy - r * .7), (cx + r * .85, cy), (cx - r * .8, cy + r * .7),
                                       (cx - r * .45, cy)], lw)
    elif nome == "voltar":
        pygame.draw.line(sup, cor, (cx - r * .7, cy), (cx + r * .7, cy), lw)
        pygame.draw.lines(sup, cor, False, [(cx - r * .1, cy - r * .6), (cx - r * .7, cy), (cx - r * .1, cy + r * .6)], lw)
    elif nome == "abrir":                                   # seta saindo da caixa
        pygame.draw.lines(sup, cor, False, [(cx + r * .1, cy - r * .7), (cx - r * .7, cy - r * .7), (cx - r * .7, cy + r * .7),
                                            (cx + r * .7, cy + r * .7), (cx + r * .7, cy - r * .1)], lw)
        pygame.draw.line(sup, cor, (cx - r * .05, cy + r * .05), (cx + r * .8, cy - r * .8), lw)
        pygame.draw.lines(sup, cor, False, [(cx + r * .25, cy - r * .8), (cx + r * .8, cy - r * .8), (cx + r * .8, cy - r * .25)], lw)
    elif nome == "musicas":                                 # duas colcheias unidas
        topos = (cy - r * .72, cy - r * .9)                       # viga levemente inclinada
        hastes = []
        for (hx, hy), topo in zip(((cx - r * .5, cy + r * .62), (cx + r * .5, cy + r * .45)), topos):
            cab = pygame.Rect(0, 0, r * .66, r * .5); cab.center = (hx, hy)
            pygame.draw.ellipse(sup, cor, cab)
            xs = cab.right - lw / 2
            hastes.append(xs)
            pygame.draw.line(sup, cor, (xs, hy), (xs, topo), lw)
        pygame.draw.polygon(sup, cor, [(hastes[0] - lw / 2, topos[0]), (hastes[1] + lw / 2, topos[1]),
                                       (hastes[1] + lw / 2, topos[1] + lw * 1.7),
                                       (hastes[0] - lw / 2, topos[0] + lw * 1.7)])
    elif nome == "disco":                                   # vinil
        pygame.draw.circle(sup, (14, 15, 20), centro, r)
        pygame.draw.circle(sup, tuple(int(c * .45) for c in cor), centro, r, max(1, int(lw / 2)))
        for k in (.82, .66):                                # sulcos
            pygame.draw.circle(sup, (44, 47, 60), centro, r * k, 1)
        pygame.draw.arc(sup, (90, 96, 120), pygame.Rect(cx - r * .9, cy - r * .9, r * 1.8, r * 1.8),
                        math.radians(100), math.radians(160), max(1, int(lw / 2)))   # brilho
        pygame.draw.circle(sup, cor, centro, r * .38)          # selo
        pygame.draw.circle(sup, (14, 15, 20), centro, max(1, r * .08))
    elif nome == "play":
        pygame.draw.polygon(sup, cor, [(cx - r * .45, cy - r * .65), (cx + r * .65, cy), (cx - r * .45, cy + r * .65)])
    elif nome == "pasta":
        pygame.draw.lines(sup, cor, True, [(cx - r * .85, cy - r * .55), (cx - r * .25, cy - r * .55), (cx - r * .05, cy - r * .3),
                                           (cx + r * .85, cy - r * .3), (cx + r * .85, cy + r * .6), (cx - r * .85, cy + r * .6)], lw)


HUMOR_BEM, HUMOR_MAL = 8, -4


def rosto(sup, centro, raio, valor, cor):
    """Carinha do humor: sorriso (bem), boca reta (neutro) ou boca triste (para baixo)."""
    cx, cy = centro
    lw = max(2, int(raio / 6))
    pygame.draw.circle(sup, cor, centro, raio, lw)
    olho = max(2, int(raio / 7))
    for dx in (-0.36, 0.36):
        pygame.draw.circle(sup, cor, (cx + dx * raio, cy - raio * 0.2), olho)
    boca = pygame.Rect(0, 0, raio * 1.0, raio * 0.75)
    if valor >= HUMOR_BEM:                                  # sorriso
        boca.center = (cx, cy + raio * 0.05)
        pygame.draw.arc(sup, cor, boca, math.radians(200), math.radians(340), lw)
    elif valor <= HUMOR_MAL:                                # tristinho
        boca.center = (cx, cy + raio * 0.62)
        pygame.draw.arc(sup, cor, boca, math.radians(25), math.radians(155), lw)
    else:
        pygame.draw.line(sup, cor, (cx - raio * 0.32, cy + raio * 0.38), (cx + raio * 0.32, cy + raio * 0.38), lw)


def cor_humor(valor):
    return OK if valor >= HUMOR_BEM else ERRO if valor <= HUMOR_MAL else SUAVE


def cortar(txt, fonte, larg):
    """Uma linha só: corta com reticências se não couber."""
    linhas = quebrar(txt, fonte, larg)
    if len(linhas) <= 1:
        return linhas[0] if linhas else ""
    linha = linhas[0]
    while linha and fonte.size(linha + "…")[0] > larg:
        linha = linha[:-1]
    return linha.rstrip(" ,.;—") + "…"


def quebrar_max(txt, fonte, larg, max_linhas):
    """Quebra em até max_linhas; se sobrar texto, a última linha termina em reticências."""
    linhas = quebrar(txt, fonte, larg)
    if len(linhas) <= max_linhas:
        return linhas
    ultima = linhas[max_linhas - 1]
    while ultima and fonte.size(ultima + "…")[0] > larg:
        ultima = ultima[:-1]
    return linhas[:max_linhas - 1] + [ultima.rstrip(" ,.;:—") + "…"]


# cor de cada filtro da aba Memórias
def cor_grupo(chave):
    return {"diario": CORES_MEMORIA["diario"], "ideias": CORES_ATIVIDADE["refletir"],
            "aprendeu": CORES_ATIVIDADE["pesquisar"], "criou": CORES_ATIVIDADE["desenhar"],
            "sonhos": CORES_ATIVIDADE["dormir"], "conversa": LINK, "decisoes": DESTAQUE}.get(chave, TEXTO)


PAGINA_MEMORIAS = 20           # memórias mostradas por vez (o resto vem no "Carregar mais")
VELOCIDADE_PENSAMENTO = 45     # letras por segundo: o pensamento "sendo escrito"
VELOCIDADE_RESULTADO = 110
DURACAO_FALA = 12              # segundos que o balão grande fica na casa quando ele puxa assunto


def limpar(txt):
    """Tira a marcação markdown que o modelo usa (**negrito**, # títulos)."""
    txt = re.sub(r"\*\*(.+?)\*\*", lambda m: m.group(1), str(txt or ""))
    return re.sub(r"(?m)^\s*#+\s*", "", txt).replace("**", "")


class Painel:
    def __init__(self, altura, fontes, largura):
        self.altura = altura
        self.f = fontes
        self.u = fontes.u
        self.largura = largura
        self.status = "Acordando..."
        self.cor_status = SUAVE
        self.ocupado = True             # barra de progresso animada
        self.tipo = None
        self.fase = None
        self.pensamento = ""
        self.atividade = ""
        self.consulta = ""
        self.resultado = ""
        self.fontes = []
        self.imagem = None
        self.imagem_caminho = None
        self.ultima_pesquisa = None     # {data, consulta, texto, fontes, pensamento}
        self.sonho = None               # sonho da última noite (se a última atividade foi dormir)
        self.necessidades = None        # {chave: (nome, valor, bom)}
        self.interior = None            # {"humor": (rótulo, valor, motivo), "projeto", "gostos", "opinioes"}
        self.nao_lidas = 0              # falas do Steve (por iniciativa dele) ainda não vistas
        self.diario = []                # (hora, rótulo, tipo)
        self.balao = "..."
        self.ciclo = 0
        # navegação
        self.aba = "agora"
        self.rolagem = {}               # chave da tela -> deslocamento (px)
        self._altura_conteudo = {}
        self.pesquisa_aberta = None     # índice no histórico
        self.desenho_aberto = None      # caminho do desenho
        self.memorias_abertas = set()   # memórias expandidas (texto completo)
        self.alvos = []                 # [(rect, ação)] clicáveis neste quadro
        self.alvos_extra = []           # clicáveis de fora do painel (ex.: botão de espiar na cena)
        self._mouse = (-1, -1)
        self._cursor_mao = False
        self._area = pygame.Rect(0, 0, 0, 0)
        self._avatar = None
        self._miniaturas = {}
        # conversa com a pessoa
        self.conversa = []              # (autor, texto, hora)  autor: "pessoa" | "steve" | "erro"
        self.digitando = ""
        self.esperando_resposta = False
        self._caixa_texto = pygame.Rect(0, 0, 0, 0)
        self.pedido_envio = False       # o botão de enviar foi clicado
        self.musicas_sessao = []        # músicas adicionadas nesta execução (o cérebro de demonstração não grava)
        self.filtro_memoria = "tudo"    # filtro da aba Memórias (ver acervo.GRUPOS_MEMORIA)
        self.memorias_visiveis = PAGINA_MEMORIAS
        self._quebras = {}              # (texto, largura) -> linhas já quebradas (quebrar é caro)
        self.fala_destaque = None       # (texto, até quando) balão grande na casa: ele puxou assunto
        self._t_pensamento = 0.0        # quando o pensamento/resultado chegaram (para "escrever" aos poucos)
        self._t_resultado = 0.0

    # ------------------------------------------------------------------ eventos da mente
    def receber(self, ev):
        fase = ev["fase"]
        if fase == "fala":                                  # resposta do Steve na conversa
            if ev.get("iniciativa"):                        # ele puxou assunto sozinho
                if self.aba != "conversa":
                    self.nao_lidas += 1
                self.fala_destaque = (limpar(ev["texto"]).strip(), self._agora() + DURACAO_FALA)
            else:
                self.esperando_resposta = False
            self.conversa.append(("erro" if ev.get("erro") else "steve", ev["texto"], datetime.now().strftime("%H:%M")))
            self.conversa = self.conversa[-60:]
            self.rolagem["conversa"] = 10 ** 9              # desce até a última mensagem
            if not ev.get("erro"):
                curta = limpar(ev["texto"]).strip()
                self.balao = curta if len(curta) <= 40 else curta[:38].rstrip() + "…"
            return
        self.fase = fase
        if fase == "decidindo":
            self.ciclo = ev.get("ciclo", self.ciclo)
            self.status, self.cor_status, self.ocupado = "Pensando no que fazer...", DESTAQUE, True
            self.balao = "..."
        elif fase == "decidiu":
            d = ev["decisao"]
            self.tipo = d["tipo"]
            self.pensamento = d.get("pensamento", "")
            self.atividade = ROTULOS.get(d["tipo"], d["tipo"])
            self.consulta = d.get("consulta") or ""
            self._t_pensamento = self._agora()
            self.status, self.cor_status, self.ocupado = f"Indo {self._verbo(d['tipo'])}", self._cor(), True
            self.resultado, self.fontes, self.imagem, self.imagem_caminho = "", [], None, None
            self.sonho = None
            self.rolagem["agora"] = 0
            self.balao = "!"
        elif fase == "executando":
            d = ev["decisao"]
            self.status, self.cor_status, self.ocupado = ROTULOS.get(d["tipo"], d["tipo"]) + "...", self._cor(), True
            self.balao = BALAO.get(d["tipo"], "...")
        elif fase == "resultado":
            s = ev["saida"]
            self.resultado = s.get("texto", "")
            self._t_resultado = self._agora()
            self.fontes = [f for f in (s.get("fontes") or []) if f.get("url")]
            self.imagem_caminho = s.get("imagem")
            self.imagem = self._carregar_imagem(self.imagem_caminho)
            self.status = {"dormir": "Dormindo profundamente", "descansar": "Relaxando na poltrona",
                           "ir_ao_mercado": "Fazendo as compras", "cozinhar": "Comendo na mesa"}.get(
                s["tipo"], "Aproveitando o momento")
            self.cor_status, self.ocupado = (CORES_ATIVIDADE["dormir"] if s["tipo"] == "dormir" else OK), False
            rot = self.atividade + (f": {self.consulta}" if self.consulta else "")
            self.diario.append((datetime.now().strftime("%H:%M"), rot or s["tipo"], s["tipo"]))
            self.diario = self.diario[-4:]
            self.balao = "zzz" if s["tipo"] == "descansar" else None
            self.sonho = s.get("sonho") if s["tipo"] == "dormir" else None
            if s.get("necessidades"):
                self.necessidades = s["necessidades"]
            if s.get("interior"):
                self.interior = s["interior"]
            if s.get("musica"):
                self.musicas_sessao.insert(0, s["musica"])
            if s["tipo"] == "pesquisar":
                self.ultima_pesquisa = {"data": datetime.now(), "consulta": self.consulta, "texto": self.resultado,
                                        "fontes": self.fontes, "pensamento": self.pensamento}
            acervo.invalidar()
        elif fase == "erro":
            self.status, self.cor_status, self.ocupado = ev["mensagem"], ERRO, False
            self.balao = "?"

    def _cor(self):
        return CORES_ATIVIDADE.get(self.tipo, DESTAQUE)

    @staticmethod
    def _agora():
        return pygame.time.get_ticks() / 1000

    def _revelar(self, inicio, velocidade):
        """Quantas letras já "foram escritas" (None = texto inteiro)."""
        if not inicio:
            return None
        n = int((self._agora() - inicio) * velocidade)
        return None if n > 4000 else n

    def humor(self):
        """Valor do humor (-100 a 100), ou 0 se o cérebro não tem vida interior."""
        return self.interior["humor"][1] if self.interior else 0.0

    def balao_atual(self):
        """O que aparece sobre a cabeça do Steve: (texto, destaque).
        destaque=True: balão grande, ele está falando com a pessoa."""
        agora = self._agora()
        if self.fala_destaque:
            if agora < self.fala_destaque[1]:
                return self.fala_destaque[0], True
            self.fala_destaque = None
        if self.balao:
            return self.balao, False
        if self.interior and not self.ocupado and self.tipo != "dormir" and agora % 10 < 3:
            v = self.humor()                       # de vez em quando o humor escapa
            if v >= 25:
                return "♪", False
            if v <= -20:
                return "suspiro...", False
        return None, False

    @staticmethod
    def _verbo(tipo):
        from .corpo import NOMES_ATIVIDADE
        return NOMES_ATIVIDADE.get(tipo, tipo)

    def _carregar_imagem(self, caminho, lado=None):
        if not caminho or not os.path.exists(caminho):
            return None
        try:
            img = pygame.image.load(caminho).convert()
            lado = lado or int(150 * self.u)
            return pygame.transform.smoothscale(img, (lado, int(lado * img.get_height() / img.get_width())))
        except pygame.error:
            return None

    def _miniatura(self, caminho, lado):
        chave = (caminho, lado)
        if chave not in self._miniaturas:
            self._miniaturas[chave] = self._carregar_imagem(caminho, lado)
        return self._miniaturas[chave]

    # ------------------------------------------------------------------ entrada (mouse/teclado)
    @property
    def _tela_atual(self):
        if self.aba == "historico" and self.pesquisa_aberta is not None:
            return f"historico/{self.pesquisa_aberta}"
        if self.aba == "desenhos" and self.desenho_aberto:
            return "desenhos/aberto"
        return self.aba

    def rolar(self, dy):
        k = self._tela_atual
        maximo = max(0, self._altura_conteudo.get(k, 0) - self._area.h)
        self.rolagem[k] = max(0, min(maximo, self.rolagem.get(k, 0) - dy * int(48 * self.u)))

    # ---- conversa
    def digitar(self, txt):
        if len(self.digitando) < 500:
            self.digitando += txt

    def apagar(self):
        self.digitando = self.digitando[:-1]

    def enviar(self):
        """Tira a mensagem da caixa de texto. Devolve o texto (ou None se não há o que enviar)."""
        msg = self.digitando.strip()
        if not msg or self.esperando_resposta:
            return None
        self.digitando = ""
        self.fala_destaque = None                # ele já foi respondido
        self.conversa.append(("pessoa", msg, datetime.now().strftime("%H:%M")))
        self.esperando_resposta = True
        self.rolagem["conversa"] = 10 ** 9
        return msg

    def conversa_recente(self, n=8):
        """As últimas falas, para o Steve lembrar do que acabaram de conversar."""
        nomes = {"pessoa": pessoa.nome() or "Visita", "steve": "Você (Steve)"}
        return "\n".join(f"{nomes[a]}: {t}" for a, t, _ in self.conversa[-n:] if a in nomes)

    def ir_para(self, aba):
        if aba == self.aba:                       # clicar na aba de novo volta para a lista
            self.pesquisa_aberta = self.desenho_aberto = None
            if aba == "memorias":
                self.filtro_memoria = "tudo"
                self.memorias_visiveis = PAGINA_MEMORIAS
        self.aba = aba
        if aba == "conversa":
            self.nao_lidas = 0

    def clicar(self, pos):
        """Clique do mouse. Devolve True se acertou algo do painel."""
        for rect, acao in reversed(self.alvos):
            if rect.collidepoint(pos):
                acao()
                return True
        return False

    def _alvo(self, rect, acao, clip=True):
        """Registra uma área clicável (cortada pela área de conteúdo, se clip). Devolve se o mouse está em cima."""
        r = pygame.Rect(rect)
        if clip:
            r = r.clip(self._area)
        if r.w <= 0 or r.h <= 0:
            return False
        self.alvos.append((r, acao))
        return r.collidepoint(self._mouse)

    # ------------------------------------------------------------------ desenho
    def desenhar(self, tela, x0, corpo_txt=""):
        u, f = self.u, self.f
        W = self.largura
        pad = int(20 * u)
        larg = W - pad * 2
        x = x0 + pad
        self._t = pygame.time.get_ticks() / 1000
        self._mouse = pygame.mouse.get_pos()
        self.alvos = list(self.alvos_extra)

        ui.gradiente_vertical(tela, (x0, 0, W, self.altura), FUNDO_A, FUNDO_B)
        pygame.draw.line(tela, BORDA, (x0, 0), (x0, self.altura))

        y = self._cabecalho(tela, x, pad, larg, x0 + W - pad)
        y = self._status(tela, x, y, larg, corpo_txt)
        y = self._abas(tela, x, y, larg)

        rodape = self._teclas(tela, x, self.altura - pad, larg)
        if self.aba == "conversa":
            rodape = self._entrada(tela, x, rodape - int(12 * u), larg)
        self._area = pygame.Rect(x0, y, W, rodape - int(12 * u) - y)

        # conteúdo da aba, com rolagem e recorte
        k = self._tela_atual
        rol = self.rolagem.get(k, 0)
        tela.set_clip(self._area)
        fim = {"agora": self._aba_agora, "pesquisa": self._aba_pesquisa, "historico": self._aba_historico,
               "desenhos": self._aba_desenhos, "sonhos": self._aba_sonhos, "livros": self._aba_livros,
               "memorias": self._aba_memorias, "conversa": self._aba_conversa,
               "musicas": self._aba_musicas}[self.aba](tela, x, y - rol, larg)
        tela.set_clip(None)
        total = fim + rol - y
        self._altura_conteudo[k] = total
        self.rolagem[k] = max(0, min(rol, total - self._area.h))
        self._barra_rolagem(tela, total, self.rolagem[k])
        # sombras de "tem mais conteúdo" em cima/embaixo
        if self.rolagem[k] > 0:
            self._esmaecer(tela, self._area.top, True)
        if total - self.rolagem[k] > self._area.h + 1:
            self._esmaecer(tela, self._area.bottom, False)

        mao = any(r.collidepoint(self._mouse) for r, _ in self.alvos)
        if mao != self._cursor_mao:
            self._cursor_mao = mao
            try:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if mao else pygame.SYSTEM_CURSOR_ARROW)
            except pygame.error:
                pass

    def _esmaecer(self, tela, y, em_cima):
        h = int((18 if em_cima else 34) * self.u)     # embaixo mais longo: o corte some antes do rodapé
        s = pygame.Surface((self._area.w - 2, h), pygame.SRCALPHA)
        for i in range(h):
            t = (1 - i / h) if em_cima else (i / h)
            a = int(255 * t ** 1.5) if not em_cima else int(200 * t)
            pygame.draw.line(s, (*FUNDO_B, a), (0, i), (s.get_width(), i))
        tela.blit(s, (self._area.x + 1, y if em_cima else y - h))

    def _barra_rolagem(self, tela, total, rol):
        a = self._area
        if total <= a.h:
            return
        u = self.u
        trilho = pygame.Rect(a.right - int(7 * u), a.y + int(4 * u), max(2, int(3 * u)), a.h - int(8 * u))
        h = max(int(24 * u), trilho.h * a.h // total)
        yt = trilho.y + (trilho.h - h) * rol // max(1, total - a.h)
        pygame.draw.rect(tela, APAGADO, (trilho.x, yt, trilho.w, h), border_radius=trilho.w)

    # ---- partes fixas
    def _cabecalho(self, tela, x, y, larg, direita):
        """Avatar, nome e como ele está se sentindo (o estado da atividade fica no cartão abaixo)."""
        u, f = self.u, self.f
        lado = int(46 * u)
        av = caixa(tela, (x, y, lado, lado), CARTAO_2, raio=int(14 * u), borda=BORDA)
        img = self._avatar_img(int(38 * u))
        if img:
            tela.blit(img, img.get_rect(midbottom=(av.centerx, av.bottom - int(2 * u))))
        tx = av.right + int(12 * u)
        ui.texto(tela, f(21, "bold"), "Steve", TEXTO, (tx, y - int(1 * u)))
        if self.interior:
            rot, valor, motivo = self.interior["humor"]
            cor = cor_humor(valor)
            raio = int(15 * u)
            rosto(tela, (direita - raio, y + lado // 2), raio, valor, cor)
            sub = rot.capitalize() + (f" — {motivo}" if motivo else "")
            ui.texto(tela, f(12), cortar(sub, f(12), direita - raio * 2 - int(12 * u) - tx), SUAVE,
                     (tx, y + int(26 * u)))
        else:
            ui.texto(tela, f(12), f"pato pensador  ·  ciclo {self.ciclo}", SUAVE, (tx, y + int(26 * u)))
        return y + lado + int(14 * u)

    def _status(self, tela, x, y, larg, corpo_txt):
        u, f = self.u, self.f
        if corpo_txt and corpo_txt.rstrip(".") == self.status.rstrip("."):   # não repetir a mesma frase
            corpo_txt = ""
        if not self.ocupado and corpo_txt and self.tipo not in AINDA_FAZENDO:
            from .corpo import FAZENDO
            if corpo_txt == FAZENDO.get(self.tipo):       # a atividade já acabou: não repetir o que ele "está" fazendo
                corpo_txt = ""
        f_st = f(15, "semi")
        linhas = quebrar_max(self.status, f_st, larg - int(48 * u), 2)
        corpo_l = quebrar_max(corpo_txt, f(13), larg - int(48 * u), 1) if corpo_txt else []
        # a linha do corpo tem espaço sempre reservado: quando ela some/aparece o cartão não muda
        # de altura e o conteúdo abaixo não pula
        alt = int(16 * u) + f_st.get_linesize() * len(linhas) + (f(13).get_linesize() + int(2 * u)) + int(16 * u)
        r = caixa(tela, (x, y, larg, alt), CARTAO, raio=int(14 * u), borda=BORDA)
        centro = (r.x + int(22 * u), r.y + int(16 * u) + f_st.get_linesize() // 2)
        if self.ocupado:                                   # pulsando enquanto pensa/faz algo
            a = 0.5 + 0.5 * math.sin(self._t * 4)
            pygame.draw.circle(tela, tingir(self.cor_status, 0.25 * a), centro, int((5 + 5 * a) * u))
        pygame.draw.circle(tela, self.cor_status, centro, max(3, int(5 * u)))
        yy = r.y + int(16 * u)
        for ln in linhas:
            ui.texto(tela, f_st, ln, TEXTO, (r.x + int(40 * u), yy)); yy += f_st.get_linesize()
        for ln in corpo_l:
            ui.texto(tela, f(13), ln, SUAVE, (r.x + int(40 * u), yy + int(2 * u)))
        if self.ocupado:                                   # barra indeterminada
            bar = pygame.Rect(r.x + int(14 * u), r.bottom - int(7 * u), r.w - int(28 * u), max(2, int(3 * u)))
            pygame.draw.rect(tela, CARTAO_2, bar, border_radius=bar.h)
            seg = bar.w // 3
            sx = bar.x + int((bar.w + seg) * ((self._t * 0.7) % 1.0)) - seg
            vis = pygame.Rect(sx, bar.y, seg, bar.h).clip(bar)
            if vis.w > 0:
                pygame.draw.rect(tela, self.cor_status, vis, border_radius=bar.h)
        return r.bottom + int(12 * u)

    def _abas(self, tela, x, y, larg):
        """Abas numa grade (3 colunas): ícone + nome lado a lado, com contador à direita."""
        u, f = self.u, self.f
        pad, gap = int(5 * u), int(4 * u)
        alt_cel = int(34 * u)
        linhas = math.ceil(len(ABAS) / COLUNAS_ABAS)
        alt = pad * 2 + linhas * alt_cel + (linhas - 1) * gap
        barra = caixa(tela, (x, y, larg, alt), CARTAO, raio=int(14 * u), borda=BORDA)
        w = (barra.w - pad * 2 - gap * (COLUNAS_ABAS - 1)) / COLUNAS_ABAS
        contagem = {"historico": len(acervo.pesquisas_unicas()), "desenhos": len(acervo.desenhos()),
                    "sonhos": len(acervo.sonhos()), "livros": len(acervo.livros()),
                    "musicas": len(self._playlist())}
        ativo_agora = {"pesquisa": "pesquisar", "livros": "procurar_livro", "musicas": "procurar_musica"}
        for i, (chave, nome) in enumerate(ABAS):
            col, lin = i % COLUNAS_ABAS, i // COLUNAS_ABAS
            x0 = barra.x + pad + round(col * (w + gap))
            x1 = barra.x + pad + round(col * (w + gap) + w)
            r = pygame.Rect(x0, barra.y + pad + lin * (alt_cel + gap), x1 - x0, alt_cel)
            ativa = chave == self.aba
            em_cima = self._alvo(r, lambda c=chave: self.ir_para(c), clip=False)
            cor_aba = COR_ABA.get(chave, DESTAQUE)
            if ativa:
                caixa(tela, r, tingir(cor_aba, 0.14), raio=int(9 * u),
                      borda=tingir(cor_aba, 0.55))
            elif em_cima:
                caixa(tela, r, HOVER_2, raio=int(9 * u))
            cor = cor_aba if ativa else (TEXTO if em_cima else SUAVE)
            icone(chave, tela, (r.x + int(17 * u), r.centery), int(16 * u), cor)
            fonte = f(12, "semi" if ativa else "normal")
            # contador / indicador à direita
            direita = r.right - int(7 * u)
            if self.ocupado and self.tipo and self.tipo == ativo_agora.get(chave):   # fazendo isso agora
                a = 0.5 + 0.5 * math.sin(self._t * 5)
                cor_at = CORES_ATIVIDADE[self.tipo]
                pygame.draw.circle(tela, tingir(cor_at, 0.45 + 0.55 * a),
                                   (direita - int(4 * u), r.centery), max(3, int(4 * u)))
                direita -= int(14 * u)
            elif chave == "conversa" and self.nao_lidas:                   # o Steve puxou assunto
                a = 0.6 + 0.4 * math.sin(self._t * 4)
                pr = ui.pilula(tela, f(10, "bold"), str(self.nao_lidas), (direita, r.centery), SOBRE_COR,
                               tingir(cor_aba, 0.75 + 0.25 * a), u * 0.55, ancora="midright")
                direita = pr.x - int(4 * u)
            elif contagem.get(chave):
                n = contagem[chave]
                pr = ui.pilula(tela, f(10, "bold"), str(n) if n < 1000 else "999+", (direita, r.centery),
                               TEXTO if ativa else SUAVE, HOVER_2 if ativa else CARTAO_2, u * 0.55,
                               ancora="midright")
                direita = pr.x - int(4 * u)
            tx = r.x + int(31 * u)
            rotulo = nome
            while rotulo and fonte.size(rotulo)[0] > direita - tx:
                rotulo = rotulo[:-1]
            if rotulo != nome:
                rotulo = rotulo[:-1].rstrip() + "…"
            ui.texto(tela, fonte, rotulo, TEXTO if ativa else cor, (tx, r.centery), "midleft")
        return barra.bottom + int(12 * u)

    def _teclas(self, tela, x, base, larg):
        u = self.u
        fk, ft = self.f(11, "bold"), self.f(12)
        if self.aba == "conversa":
            itens = [("Enter", "enviar"), ("Esc", "sair da conversa")]
        else:
            itens = [("Espaço", "decidir"), ("Enter", "conversar"), ("T", "tempo"), ("1-9", "abas"),
                     ("Esc", "menu")]
        alt = fk.get_height() + int(6 * u)
        y = base - alt
        cx = x
        for k, txt in itens:
            kr = ui.tecla(tela, fk, k, (cx, y), u)
            s = ft.render(txt, True, APAGADO)
            tela.blit(s, (kr.right + int(6 * u), kr.centery - s.get_height() // 2))
            cx = kr.right + int(6 * u) + s.get_width() + int(14 * u)
        return y

    def _avatar_img(self, lado):
        if self._avatar is None:
            try:
                sheet = pygame.image.load(AVATAR).convert_alpha()
                rosto = sheet.subsurface(pygame.Rect(4, 4 * 32, 24, 22))          # idle_down, cabeça e peito
                self._avatar = pygame.transform.scale(rosto, (lado, int(lado * 22 / 24)))
            except (pygame.error, ValueError):
                self._avatar = False
        return self._avatar

    # ---- blocos reutilizáveis (todos devolvem o y seguinte)
    def _titulo(self, tela, txt, pos, cor=None):
        cor = cor or SUAVE                                 # lida aqui: o tema pode ter mudado
        f = self.f(11, "bold")
        x, y = pos
        for ch in txt:                                     # leve espaçamento entre letras
            s = f.render(ch, True, cor)
            tela.blit(s, (x, y)); x += s.get_width() + max(1, int(1.2 * self.u))
        return x

    def _paragrafos(self, tela, x, y, larg, txt, fonte, cor=None, revelar=None):
        """Parágrafos com quebra de linha. revelar=N: só as N primeiras letras (texto sendo
        escrito); o espaço do texto inteiro já fica reservado, para nada pular de lugar."""
        cor = cor or TEXTO
        lh = fonte.get_linesize()
        resta = revelar
        for ln in quebrar(limpar(txt) or "—", fonte, larg):
            parte = ln
            if resta is not None:
                parte = ln[:max(0, resta)]
                resta -= len(ln) + 1
            if parte and self._area.top - lh < y < self._area.bottom:
                ui.texto(tela, fonte, parte, cor, (x, y))
            y += lh
        return y

    def _fonte_link(self, tela, x, y, larg, fonte):
        """Cartão de uma fonte da pesquisa: clicável, abre o link no navegador."""
        u, f = self.u, self.f
        url = fonte.get("url", "")
        alt = int(50 * u)
        r = pygame.Rect(x, y, larg, alt)
        em_cima = self._alvo(r, lambda: acervo.abrir_link(url))
        caixa(tela, r, HOVER_2 if em_cima else CARTAO_2, raio=int(10 * u),
              borda=LINK if em_cima else BORDA)
        dom = acervo.dominio(url)
        bola = (r.x + int(22 * u), r.centery)
        pygame.draw.circle(tela, tingir(LINK, 0.25), bola, int(12 * u))
        ui.texto(tela, f(12, "bold"), (dom[:1] or "?").upper(), LINK, bola, "center")
        tx = r.x + int(42 * u)
        tw = r.w - int(42 * u) - int(34 * u)
        titulo = quebrar(fonte.get("titulo") or dom or url, f(13, "semi"), tw)[0]
        ui.texto(tela, f(13, "semi"), titulo, TEXTO if not em_cima else LINK, (tx, r.y + int(7 * u)))
        ui.texto(tela, f(11), dom, LINK if em_cima else SUAVE, (tx, r.y + int(27 * u)))
        icone("abrir", tela, (r.right - int(18 * u), r.centery), int(14 * u), LINK if em_cima else SUAVE)
        return r.bottom + int(8 * u)

    def _botao(self, tela, x, y, txt, nome_icone, acao, cor=None):
        cor = cor or TEXTO
        u, f = self.u, self.f
        s = f(13, "semi").render(txt, True, cor)
        r = pygame.Rect(x, y, s.get_width() + int(44 * u), int(34 * u))
        em_cima = self._alvo(r, acao)
        caixa(tela, r, HOVER_2 if em_cima else CARTAO_2, raio=int(10 * u), borda=BORDA_FORTE if em_cima else BORDA)
        icone(nome_icone, tela, (r.x + int(18 * u), r.centery), int(14 * u), cor)
        tela.blit(s, (r.x + int(32 * u), r.centery - s.get_height() // 2))
        return r

    def _detalhe_pesquisa(self, tela, x, y, larg, p):
        """Pergunta, data, conclusão e as fontes clicáveis."""
        u, f = self.u, self.f
        y = self._paragrafos(tela, x, y, larg, p.get("consulta") or "Pesquisa", f(17, "bold"))
        meta = acervo.quando(p.get("data"))
        if p.get("fontes"):
            meta += f"  ·  {len(p['fontes'])} fonte" + ("s" if len(p["fontes"]) > 1 else "")
        ui.texto(tela, f(12), meta, SUAVE, (x, y + int(2 * u)))
        y += int(26 * u)
        if p.get("pensamento"):
            y = self._paragrafos(tela, x, y, larg, p["pensamento"], f(13, italico=True), SUAVE) + int(10 * u)
        y = self._paragrafos(tela, x, y, larg, p.get("texto", ""), f(14)) + int(14 * u)
        if p.get("fontes"):
            self._titulo(tela, "FONTES  ·  CLIQUE PARA ABRIR", (x, y)); y += int(22 * u)
            for fo in p["fontes"]:
                y = self._fonte_link(tela, x, y, larg, fo)
        elif p.get("antiga"):
            ui.texto(tela, f(12, italico=True), "Pesquisa antiga: os links não foram guardados.", APAGADO, (x, y))
            y += int(24 * u)
        return y

    # ---- abas
    def _como_esta(self, tela, x, y, larg):
        """Necessidades (uma por linha, com %), projeto e gostos num cartão só (o humor fica no cabeçalho)."""
        u, f = self.u, self.f
        nec = list((self.necessidades or {}).items())
        d = self.interior or {}
        p = d.get("projeto")
        gostos = d.get("gostos") or []
        pad = int(16 * u)
        f_p, f_g = f(13, "semi"), f(12)
        lh = int(22 * u)
        alt = int(36 * u)
        if nec:
            alt += lh * len(nec) + int(10 * u)
        if p:
            alt += f_p.get_linesize() + int(8 * u)
        if gostos:
            alt += f_g.get_linesize() + int(4 * u)
        alt += int(8 * u)
        r = caixa(tela, (x, y, larg, alt), CARTAO, raio=int(14 * u), borda=BORDA)
        self._titulo(tela, "COMO ELE ESTÁ", (r.x + pad, r.y + int(14 * u)))
        yy = r.y + int(36 * u)

        if nec:                                     # uma necessidade por linha: nome, barra e porcentagem
            col = int(128 * u)
            for chave, (nome, valor, bom) in nec:
                if chave == "energia":
                    cor = OK if valor >= 60 else DESTAQUE if valor >= 30 else ERRO
                else:
                    cor = CORES_NECESSIDADE.get(chave, SUAVE)
                ui.texto(tela, f(12), nome, TEXTO if not bom else SUAVE, (r.x + pad, yy + lh // 2), "midleft")
                barra = pygame.Rect(r.x + col, yy + lh // 2 - int(3 * u), r.w - col - int(56 * u), max(4, int(6 * u)))
                pygame.draw.rect(tela, CARTAO_2, barra, border_radius=barra.h)
                cheio = barra.copy(); cheio.w = max(barra.h, int(barra.w * valor / 100))
                pygame.draw.rect(tela, cor, cheio, border_radius=barra.h)
                ui.texto(tela, f(11, "semi"), f"{valor:.0f}%", cor if not bom else SUAVE,
                         (r.right - int(14 * u), yy + lh // 2), "midright")
                yy += lh
            yy += int(10 * u)

        if p:                                       # projeto + bolinhas de progresso
            cor_p = CORES_MEMORIA["projeto"]
            raio_b, gap_b = max(3, int(4 * u)), int(12 * u)
            larg_b = gap_b * p["total"]
            ui.texto(tela, f_p, cortar("Projeto: " + p["titulo"], f_p, r.w - pad * 2 - larg_b - int(10 * u)), TEXTO,
                     (r.x + pad, yy))
            cy = yy + f_p.get_linesize() // 2
            for k in range(p["total"]):
                c = (r.right - pad - larg_b + gap_b // 2 + k * gap_b, cy)
                if k < p["passos"]:
                    pygame.draw.circle(tela, cor_p, c, raio_b)
                else:
                    pygame.draw.circle(tela, BORDA_FORTE, c, raio_b, max(1, int(1.5 * u)))
            yy += f_p.get_linesize() + int(8 * u)

        if gostos:
            ui.texto(tela, f_g, cortar("Gosta de: " + "; ".join(gostos), f_g, r.w - pad * 2), SUAVE, (r.x + pad, yy))
        return r.bottom + int(12 * u)

    def _cartao_sonho(self, tela, x, y, larg, sonho, titulo="SONHO DESTA NOITE"):
        """Texto do sonho + sentimento + perguntas novas + intenção ao acordar."""
        u, f = self.u, self.f
        cor = CORES_ATIVIDADE["dormir"]
        f_s, f_c = f(14, italico=True), f(13)
        pergs = sonho.get("curiosidades") or []
        texto_l = quebrar(limpar(sonho.get("sonho", "")), f_s, larg - int(32 * u))
        perg_l = [quebrar("• " + p, f_c, larg - int(32 * u)) for p in pergs]
        int_l = quebrar("→ " + sonho["intencao"], f(13, "semi"), larg - int(32 * u)) if sonho.get("intencao") else []
        f_d = f(13, italico=True)
        diario_l = quebrar(limpar(sonho["diario"]), f_d, larg - int(32 * u)) if sonho.get("diario") else []
        alt = (int(42 * u) + f_s.get_linesize() * len(texto_l) + int(10 * u)
               + ((int(26 * u) + len(diario_l) * f_d.get_linesize() + int(6 * u)) if diario_l else 0)
               + ((int(26 * u) + sum(len(l) for l in perg_l) * f_c.get_linesize()) if pergs else 0)
               + ((int(26 * u) + len(int_l) * f(13, "semi").get_linesize()) if int_l else 0) + int(8 * u))
        r = caixa(tela, (x, y, larg, alt), tingir(cor, 0.07), raio=int(14 * u), borda=tingir(cor, 0.45))
        icone("sonhos", tela, (r.x + int(24 * u), r.y + int(20 * u)), int(16 * u), cor)
        self._titulo(tela, titulo, (r.x + int(40 * u), r.y + int(14 * u)), cor)
        meta = sonho.get("sentimento") or ""
        if sonho.get("data"):
            meta = acervo.quando(sonho["data"]) + ("  ·  " + meta if meta else "")
        if meta:
            ui.texto(tela, f(11), meta, SUAVE, (r.right - int(14 * u), r.y + int(14 * u)), "topright")
        yy = self._paragrafos(tela, r.x + int(16 * u), r.y + int(40 * u), larg - int(32 * u), sonho.get("sonho", ""), f_s)
        yy += int(10 * u)
        if diario_l:                                   # a página que ele escreveu antes de deitar
            self._titulo(tela, "ANTES DE DORMIR, ESCREVEU NO DIÁRIO", (r.x + int(16 * u), yy)); yy += int(22 * u)
            yy = self._paragrafos(tela, r.x + int(16 * u), yy, larg - int(32 * u), sonho["diario"], f_d, SUAVE)
            yy += int(10 * u)
        if pergs:
            self._titulo(tela, "CURIOSIDADES QUE O SONHO DEIXOU", (r.x + int(16 * u), yy)); yy += int(22 * u)
            for p in pergs:
                yy = self._paragrafos(tela, r.x + int(16 * u), yy, larg - int(32 * u), "• " + p, f_c, COR_SONHO_TEXTO)
            yy += int(4 * u)
        if int_l:
            self._titulo(tela, "AO ACORDAR, QUER", (r.x + int(16 * u), yy)); yy += int(22 * u)
            self._paragrafos(tela, r.x + int(16 * u), yy, larg - int(32 * u), "→ " + sonho["intencao"],
                             f(13, "semi"), COR_INTENCAO)
        return r.bottom + int(12 * u)

    def _aba_livros(self, tela, x, y, larg):
        """Estante: o que ele está lendo, o que encontrou e o que já terminou."""
        u, f = self.u, self.f
        lista = acervo.livros()
        if not lista:
            ui.texto(tela, f(14), "A estante está vazia.", SUAVE, (x, y))
            ui.texto(tela, f(12), "Quando Steve procurar livros na internet, eles aparecem aqui.", APAGADO,
                     (x, y + int(24 * u)))
            return y + int(54 * u)
        self._titulo(tela, f"{len(lista)} {'LIVRO' if len(lista) == 1 else 'LIVROS'} NA ESTANTE  ·  CLIQUE PARA ABRIR", (x + int(4 * u), y))
        y += int(24 * u)
        cor_livro = CORES_ATIVIDADE["ler"]
        f_t, f_r = f(14, "semi"), f(12, italico=True)
        for l in lista:
            tit = quebrar_max(l["titulo"], f_t, larg - int(40 * u), 2)
            extra = l["resumo"] or l["motivo"]
            ext = quebrar_max(limpar(extra), f_r, larg - int(32 * u), 3) if extra else []
            alt = (int(14 * u) + f_t.get_linesize() * len(tit) + int(22 * u) + int(26 * u)
                   + (f_r.get_linesize() * len(ext) + int(6 * u) if ext else 0) + int(6 * u))
            r = pygame.Rect(x, y, larg, alt)
            if r.bottom > self._area.top and r.top < self._area.bottom:
                em_cima = self._alvo(r, lambda url=l["url"]: acervo.abrir_link(url)) if l["url"] else False
                caixa(tela, r, HOVER if em_cima else CARTAO, raio=int(12 * u),
                      borda=cor_livro if em_cima else BORDA)
                yy = r.y + int(12 * u)
                for ln in tit:
                    ui.texto(tela, f_t, ln, TEXTO, (r.x + int(16 * u), yy)); yy += f_t.get_linesize()
                if l["url"]:
                    icone("abrir", tela, (r.right - int(20 * u), r.y + int(20 * u)), int(13 * u),
                          cor_livro if em_cima else SUAVE)
                ui.texto(tela, f(12), l["autor"] or "autor desconhecido", SUAVE, (r.x + int(16 * u), yy))
                yy += int(24 * u)
                estado = "terminado" if l["concluido"] else "lendo" if l["lendo"] else "na estante"
                cor = OK if l["concluido"] else cor_livro if l["lendo"] else SUAVE
                rotulo = f"{l['etapas'][0]}/{l['etapas'][1]} etapas  ·  {estado}"
                f_rot = f(11, "semi")
                # a barra vai até onde começa o texto (medido), com um respiro entre os dois
                larg_barra = r.w - int(32 * u) - f_rot.size(rotulo)[0] - int(12 * u)
                barra = pygame.Rect(r.x + int(16 * u), yy + int(6 * u), max(int(20 * u), larg_barra), max(4, int(5 * u)))
                pygame.draw.rect(tela, CARTAO_2, barra, border_radius=barra.h)
                cheio = barra.copy(); cheio.w = max(barra.h, int(barra.w * l["progresso"]))
                pygame.draw.rect(tela, cor, cheio, border_radius=barra.h)
                ui.texto(tela, f_rot, rotulo, cor, (r.right - int(16 * u), barra.centery), "midright")
                yy += int(22 * u)
                for ln in ext:
                    ui.texto(tela, f_r, ln, SUAVE, (r.x + int(16 * u), yy)); yy += f_r.get_linesize()
            y += alt + int(8 * u)
        return y

    def _aba_sonhos(self, tela, x, y, larg):
        u, f = self.u, self.f
        lista = acervo.sonhos()
        if not lista:
            ui.texto(tela, f(14), "Steve ainda não sonhou.", SUAVE, (x, y))
            ui.texto(tela, f(12), "Quando ele dormir na cama, os sonhos aparecem aqui.", APAGADO, (x, y + int(24 * u)))
            return y + int(54 * u)
        self._titulo(tela, f"{len(lista)} {'SONHO' if len(lista) == 1 else 'SONHOS'}", (x + int(4 * u), y)); y += int(24 * u)
        for i, sonho in enumerate(lista):
            y = self._cartao_sonho(tela, x, y, larg, sonho, "SONHO" if i else "ÚLTIMO SONHO")
        return y

    def _aba_agora(self, tela, x, y, larg):
        u, f = self.u, self.f
        c = self._cor()
        if self.necessidades or self.interior:
            y = self._como_esta(tela, x, y, larg)
        if self.pensamento or self.atividade:
            f_p = f(15, italico=True)
            linhas = quebrar(limpar(self.pensamento) or "—", f_p, larg - int(36 * u))
            consulta = quebrar("→ " + self.consulta, f(13, "semi"), larg - int(36 * u)) if self.consulta else []
            alt = (int(40 * u) + f_p.get_linesize() * len(linhas) + int(12 * u)
                   + (f(13, "semi").get_linesize() * len(consulta) + int(6 * u) if consulta else 0))
            r = caixa(tela, (x, y, larg, alt), CARTAO, raio=int(14 * u), borda=BORDA)
            pygame.draw.rect(tela, c, (r.x + int(10 * u), r.y + int(14 * u), max(2, int(3 * u)), r.h - int(28 * u)),
                             border_radius=int(2 * u))
            self._titulo(tela, "PENSAMENTO", (r.x + int(22 * u), r.y + int(14 * u)))
            if self.atividade:
                ui.pilula(tela, f(12, "semi"), self.atividade, (r.right - int(12 * u), r.y + int(10 * u)), c,
                          tingir(c, 0.16), u, ancora="topright", ponto=c)
            yy = self._paragrafos(tela, r.x + int(22 * u), r.y + int(40 * u), larg - int(36 * u), self.pensamento or "—",
                                  f_p, revelar=self._revelar(self._t_pensamento, VELOCIDADE_PENSAMENTO))
            if consulta:
                self._paragrafos(tela, r.x + int(22 * u), yy + int(6 * u), larg - int(36 * u), "→ " + self.consulta,
                                 f(13, "semi"), c)
            y = r.bottom + int(12 * u)

        if self.sonho:
            return self._fim_agora(tela, x, self._cartao_sonho(tela, x, y, larg, self.sonho), larg)

        # resultado
        f_t = f(14)
        corpo = quebrar(limpar(self.resultado) or "—", f_t, larg - int(32 * u))
        alt = int(40 * u) + f_t.get_linesize() * len(corpo) + int(14 * u)
        if self.imagem:
            alt += self.imagem.get_height() + int(12 * u)
        r = caixa(tela, (x, y, larg, alt), CARTAO, raio=int(14 * u), borda=BORDA)
        self._titulo(tela, "RESULTADO", (r.x + int(16 * u), r.y + int(14 * u)))
        yy = r.y + int(40 * u)
        if self.imagem:
            ir = self.imagem.get_rect(midtop=(r.centerx, yy))
            em_cima = self._alvo(ir, lambda: acervo.abrir_arquivo(self.imagem_caminho))
            tela.blit(self.imagem, ir)
            pygame.draw.rect(tela, DESTAQUE if em_cima else BORDA, ir.inflate(2, 2), 1, border_radius=int(4 * u))
            yy = ir.bottom + int(12 * u)
        self._paragrafos(tela, r.x + int(16 * u), yy, larg - int(32 * u), self.resultado or "—", f_t,
                         revelar=self._revelar(self._t_resultado, VELOCIDADE_RESULTADO))
        y = r.bottom + int(12 * u)

        if self.fontes:
            self._titulo(tela, "FONTES  ·  CLIQUE PARA ABRIR", (x + int(4 * u), y)); y += int(22 * u)
            for fo in self.fontes:
                y = self._fonte_link(tela, x, y, larg, fo)
            y += int(4 * u)
        return self._fim_agora(tela, x, y, larg)

    def _fim_agora(self, tela, x, y, larg):
        u, f = self.u, self.f
        if self.diario:
            lh = int(24 * u)
            alt = int(40 * u) + lh * len(self.diario)
            r = caixa(tela, (x, y, larg, alt), CARTAO, raio=int(14 * u), borda=BORDA)
            self._titulo(tela, "DIÁRIO DE HOJE", (r.x + int(16 * u), r.y + int(14 * u)))
            yy = r.y + int(38 * u)
            cx = r.x + int(22 * u)
            if len(self.diario) > 1:
                pygame.draw.line(tela, BORDA, (cx, yy + lh // 2), (cx, yy + lh * (len(self.diario) - 1) + lh // 2), max(1, int(2 * u)))
            for i, (hora, rot, tipo) in enumerate(reversed(self.diario)):
                cor = CORES_ATIVIDADE.get(tipo, SUAVE)
                cy = yy + lh // 2
                pygame.draw.circle(tela, CARTAO, (cx, cy), max(4, int(6 * u)))
                pygame.draw.circle(tela, cor if i == 0 else tingir(cor, 0.6), (cx, cy), max(3, int(4 * u)))
                ui.texto(tela, f(12, "semi"), hora, SUAVE, (cx + int(14 * u), cy), "midleft")
                txt = quebrar(rot, f(13), larg - int(100 * u))[0]
                ui.texto(tela, f(13), txt, TEXTO if i == 0 else SUAVE, (cx + int(60 * u), cy), "midleft")
                yy += lh
            y = r.bottom + int(12 * u)
        return y

    def _aba_pesquisa(self, tela, x, y, larg):
        u, f = self.u, self.f
        cor = CORES_ATIVIDADE["pesquisar"]
        if self.tipo == "pesquisar" and self.ocupado:
            alt_txt = len(quebrar(self.consulta, f(16, "bold"), larg - int(32 * u))) * f(16, "bold").get_linesize()
            r = caixa(tela, (x, y, larg, int(64 * u) + alt_txt), tingir(cor, 0.07), raio=int(14 * u), borda=cor)
            ang = self._t * 5
            centro = (r.right - int(24 * u), r.y + int(20 * u))
            pygame.draw.arc(tela, cor, pygame.Rect(0, 0, int(18 * u), int(18 * u)).move(centro[0] - int(9 * u), centro[1] - int(9 * u)),
                            ang, ang + 4.2, max(2, int(3 * u)))
            self._titulo(tela, "PESQUISANDO AGORA", (r.x + int(16 * u), r.y + int(14 * u)), cor)
            self._paragrafos(tela, r.x + int(16 * u), r.y + int(38 * u), larg - int(32 * u), self.consulta, f(16, "bold"))
            y = r.bottom + int(18 * u)
            self._titulo(tela, "PESQUISA ANTERIOR", (x + int(4 * u), y)); y += int(24 * u)

        p = self.ultima_pesquisa or next(iter(acervo.pesquisas()), None)
        if not p:
            ui.texto(tela, f(14), "Steve ainda não fez nenhuma pesquisa.", SUAVE, (x, y))
            return y + int(30 * u)
        return self._detalhe_pesquisa(tela, x, y, larg, p)

    def _aba_historico(self, tela, x, y, larg):
        u, f = self.u, self.f
        lista = acervo.pesquisas_unicas()          # a mesma pergunta feita de novo aparece uma vez só
        if self.pesquisa_aberta is not None and self.pesquisa_aberta < len(lista):
            r = self._botao(tela, x, y, "Voltar", "voltar", lambda: setattr(self, "pesquisa_aberta", None))
            return self._detalhe_pesquisa(tela, x, r.bottom + int(14 * u), larg, lista[self.pesquisa_aberta])
        self.pesquisa_aberta = None
        if not lista:
            ui.texto(tela, f(14), "Nenhuma pesquisa ainda.", SUAVE, (x, y))
            return y + int(30 * u)
        self._titulo(tela, f"{len(lista)} {'PERGUNTA' if len(lista) == 1 else 'PERGUNTAS'}  ·  CLIQUE PARA VER", (x + int(4 * u), y)); y += int(24 * u)
        f_t = f(14, "semi")
        for i, p in enumerate(lista):
            linhas = quebrar_max(p.get("consulta") or "Pesquisa", f_t, larg - int(60 * u), 2)
            alt = int(16 * u) + f_t.get_linesize() * len(linhas) + int(28 * u)
            r = pygame.Rect(x, y, larg, alt)
            if r.bottom > self._area.top and r.top < self._area.bottom:
                em_cima = self._alvo(r, lambda i=i: self._abrir_pesquisa(i))
                caixa(tela, r, HOVER if em_cima else CARTAO, raio=int(12 * u),
                      borda=CORES_ATIVIDADE["pesquisar"] if em_cima else BORDA)
                icone("pesquisa", tela, (r.x + int(22 * u), r.y + int(24 * u)), int(18 * u),
                      CORES_ATIVIDADE["pesquisar"] if p.get("fontes") else APAGADO)
                yy = r.y + int(12 * u)
                for ln in linhas:
                    ui.texto(tela, f_t, ln, TEXTO, (r.x + int(42 * u), yy)); yy += f_t.get_linesize()
                n = len(p.get("fontes") or [])
                meta = acervo.quando(p.get("data")) + (f"  ·  {n} link" + ("s" if n > 1 else "") if n else "  ·  sem links")
                if p.get("vezes", 1) > 1:
                    meta += f"  ·  pesquisou {p['vezes']} vezes"
                ui.texto(tela, f(12), meta, SUAVE, (r.x + int(42 * u), yy + int(4 * u)))
            y += alt + int(8 * u)
        return y

    def _abrir_pesquisa(self, i):
        self.pesquisa_aberta = i
        self.rolagem[f"historico/{i}"] = 0

    def _aba_desenhos(self, tela, x, y, larg):
        u, f = self.u, self.f
        lista = acervo.desenhos()
        titulos = acervo.titulos_desenhos()
        if self.desenho_aberto:
            d = next((d for d in lista if d["caminho"] == self.desenho_aberto), None)
            if d:
                info = titulos.get(d["nome"], {})
                r = self._botao(tela, x, y, "Voltar", "voltar", lambda: setattr(self, "desenho_aberto", None))
                y = r.bottom + int(14 * u)
                img = self._miniatura(d["caminho"], larg)
                if img:
                    ir = img.get_rect(topleft=(x, y))
                    em_cima = self._alvo(ir, lambda: acervo.abrir_arquivo(d["caminho"]))
                    tela.blit(img, ir)
                    pygame.draw.rect(tela, DESTAQUE if em_cima else BORDA, ir.inflate(2, 2), 1, border_radius=int(4 * u))
                    y = ir.bottom + int(12 * u)
                y = self._paragrafos(tela, x, y, larg, info.get("titulo") or "Sem título", f(17, "bold"))
                ui.texto(tela, f(12), acervo.quando(d["data"]), SUAVE, (x, y + int(2 * u))); y += int(26 * u)
                if info.get("motivo"):
                    y = self._paragrafos(tela, x, y, larg, info["motivo"], f(14, italico=True), TEXTO_2) + int(12 * u)
                b1 = self._botao(tela, x, y, "Abrir imagem", "abrir", lambda: acervo.abrir_arquivo(d["caminho"]))
                self._botao(tela, b1.right + int(10 * u), y, "Abrir pasta", "pasta",
                            lambda: acervo.abrir_arquivo(os.path.dirname(d["caminho"])))
                return b1.bottom + int(12 * u)
            self.desenho_aberto = None
        if not lista:
            ui.texto(tela, f(14), "Steve ainda não desenhou nada.", SUAVE, (x, y))
            return y + int(30 * u)
        self._titulo(tela, f"{len(lista)} {'DESENHO' if len(lista) == 1 else 'DESENHOS'}  ·  CLIQUE PARA VER TUDO", (x + int(4 * u), y)); y += int(24 * u)
        # grade de 2 colunas: miniatura quadrada, título logo abaixo (até 2 linhas) e a data
        gap, pad = int(10 * u), int(6 * u)
        f_tit, f_data = f(13, "semi"), f(11)
        lado = (larg - gap) // 2
        img_lado = lado - pad * 2
        alt = pad + img_lado + int(8 * u) + f_tit.get_linesize() * 2 + f_data.get_linesize() + int(10 * u)
        for i, d in enumerate(lista):
            col, lin = i % 2, i // 2
            r = pygame.Rect(x + col * (lado + gap), y + lin * (alt + gap), lado, alt)
            if r.bottom > self._area.top and r.top < self._area.bottom:
                info = titulos.get(d["nome"], {})
                em_cima = self._alvo(r, lambda c=d["caminho"]: self._abrir_desenho(c))
                caixa(tela, r, HOVER if em_cima else CARTAO, raio=int(12 * u),
                      borda=CORES_ATIVIDADE["desenhar"] if em_cima else BORDA)
                img = self._miniatura(d["caminho"], img_lado)
                if img:
                    tela.blit(img, (r.x + pad, r.y + pad), pygame.Rect(0, 0, img_lado, img_lado))
                yy = r.y + pad + img_lado + int(8 * u)
                linhas = quebrar(info.get("titulo") or "Sem título", f_tit, lado - pad * 2 - int(4 * u))
                if len(linhas) > 2:
                    linhas = [linhas[0], cortar(" ".join(linhas[1:]), f_tit, lado - pad * 2 - int(4 * u))]
                for ln in linhas:
                    ui.texto(tela, f_tit, ln, CORES_ATIVIDADE["desenhar"] if em_cima else TEXTO,
                             (r.x + pad + int(2 * u), yy))
                    yy += f_tit.get_linesize()
                ui.texto(tela, f_data, acervo.quando(d["data"]), SUAVE,
                         (r.x + pad + int(2 * u), r.y + pad + img_lado + int(8 * u) + f_tit.get_linesize() * 2))
        linhas_grade = (len(lista) + 1) // 2
        return y + linhas_grade * (alt + gap)

    def _abrir_desenho(self, caminho):
        self.desenho_aberto = caminho
        self.rolagem["desenhos/aberto"] = 0

    def _aba_memorias(self, tela, x, y, larg):
        u, f = self.u, self.f
        if not acervo.memorias():
            ui.texto(tela, f(14), "Nenhuma memória ainda.", SUAVE, (x, y))
            return y + int(30 * u)
        y = self._filtros_memoria(tela, x, y, larg)
        lista = acervo.memorias_do_grupo(self.filtro_memoria)
        if not lista:
            ui.texto(tela, f(14), "Nada guardado deste tipo por enquanto.", SUAVE, (x + int(4 * u), y))
            return y + int(30 * u)
        f_t, f_dica = f(13), f(11, "semi")
        total = len(lista)
        for m in lista[:self.memorias_visiveis]:
            chave = (m["tipo"], str(m["data"]), m["texto"][:80])
            aberta = chave in self.memorias_abertas
            linhas = list(self._quebrar_cache(m["texto"], f_t, larg - int(32 * u)))
            longa = len(linhas) > 4
            if longa and not aberta:
                linhas = linhas[:4]; linhas[-1] = linhas[-1].rstrip(".") + "…"
            alt = int(44 * u) + f_t.get_linesize() * len(linhas) + int(8 * u)
            if longa:
                alt += f_dica.get_linesize() + int(4 * u)
            r = pygame.Rect(x, y, larg, alt)
            if r.bottom > self._area.top and r.top < self._area.bottom:
                cor = CORES_MEMORIA.get(m["tipo"], SUAVE)
                em_cima = longa and self._alvo(r, lambda c=chave: self._alternar_memoria(c))
                caixa(tela, r, HOVER if em_cima else CARTAO, raio=int(12 * u),
                      borda=cor if (em_cima or aberta) else BORDA)
                ui.pilula(tela, f(11, "semi"), m["rotulo"], (r.x + int(12 * u), r.y + int(10 * u)), cor,
                          tingir(cor, 0.16), u * 0.85)
                ui.texto(tela, f(11), acervo.quando(m["data"]), APAGADO, (r.right - int(14 * u), r.y + int(14 * u)), "topright")
                yy = r.y + int(40 * u)
                for ln in linhas:
                    ui.texto(tela, f_t, ln, TEXTO, (r.x + int(16 * u), yy)); yy += f_t.get_linesize()
                if longa:
                    ui.texto(tela, f_dica, "mostrar menos" if aberta else "clique para ler tudo →",
                             cor if em_cima else APAGADO, (r.x + int(16 * u), yy + int(4 * u)))
            y += alt + int(8 * u)

        restantes = total - self.memorias_visiveis
        if restantes > 0:                                   # botão "Carregar mais" no fim da lista
            r = pygame.Rect(x, y + int(4 * u), larg, int(40 * u))
            em_cima = self._alvo(r, self._carregar_mais_memorias)
            caixa(tela, r, HOVER_2 if em_cima else CARTAO, raio=int(12 * u), borda=BORDA_FORTE if em_cima else BORDA)
            txt = f"Carregar mais  ·  {min(PAGINA_MEMORIAS, restantes)} de {restantes} restantes"
            ui.texto(tela, f(13, "semi"), txt, TEXTO if em_cima else SUAVE, r.center, "center")
            y = r.bottom + int(8 * u)
        return y

    def _filtros_memoria(self, tela, x, y, larg):
        """Etiquetas clicáveis para filtrar as memórias por tipo."""
        u, f = self.u, self.f
        fonte = f(12, "semi")
        h, gap = int(28 * u), int(6 * u)
        cx = x
        for chave, nome, _ in acervo.GRUPOS_MEMORIA:
            w = fonte.size(nome)[0] + int(24 * u)
            if cx + w > x + larg:
                cx, y = x, y + h + gap
            r = pygame.Rect(cx, y, w, h)
            ativo = chave == self.filtro_memoria
            cor = cor_grupo(chave)
            em_cima = self._alvo(r, lambda c=chave: self._filtrar_memorias(c))
            caixa(tela, r, tingir(cor, 0.16) if ativo else (HOVER_2 if em_cima else CARTAO), raio=h // 2,
                  borda=cor if ativo else BORDA)
            ui.texto(tela, fonte, nome, cor if ativo else (TEXTO if em_cima else SUAVE), r.center, "center")
            cx += w + gap
        return y + h + int(14 * u)

    def _filtrar_memorias(self, chave):
        self.filtro_memoria = chave
        self.memorias_visiveis = PAGINA_MEMORIAS
        self.rolagem["memorias"] = 0

    def _carregar_mais_memorias(self):
        self.memorias_visiveis += PAGINA_MEMORIAS

    def _quebrar_cache(self, texto, fonte, larg):
        """quebrar() guardado: a aba Memórias é desenhada 60 vezes por segundo."""
        chave = (texto, id(fonte), larg)
        if chave not in self._quebras:
            if len(self._quebras) > 600:
                self._quebras.clear()
            self._quebras[chave] = quebrar(limpar(texto), fonte, larg)
        return self._quebras[chave]

    def _alternar_memoria(self, chave):
        if chave in self.memorias_abertas:
            self.memorias_abertas.discard(chave)
        else:
            self.memorias_abertas.add(chave)

    # ---- músicas
    def _playlist(self):
        """Playlist do disco + músicas desta execução que ainda não estão nela (cérebro de demonstração)."""
        lista = acervo.playlist()
        ids = {m.get("id") for m in lista}
        extras = []
        for m in self.musicas_sessao:
            if m.get("id") not in ids:
                try:
                    data = datetime.fromisoformat(m.get("adicionada_em", ""))
                except ValueError:
                    data = None
                extras.append({**m, "data": data})
        return extras + lista if extras else lista

    def _aba_musicas(self, tela, x, y, larg):
        """Playlist: as músicas que o Steve encontrou e adicionou."""
        u, f = self.u, self.f
        lista = self._playlist()

        if self.tipo == "procurar_musica" and self.ocupado:                     # procurando agora
            f_c = f(16, "bold")
            alt_txt = len(quebrar(self.consulta or "algo para ouvir", f_c, larg - int(32 * u))) * f_c.get_linesize()
            r = caixa(tela, (x, y, larg, int(64 * u) + alt_txt), tingir(COR_MUSICA, 0.07), raio=int(14 * u), borda=COR_MUSICA)
            # equalizador animado
            for i in range(4):
                h = int((6 + 8 * abs(math.sin(self._t * 4 + i * 1.3))) * u)
                bx = r.right - int(40 * u) + i * int(7 * u)
                pygame.draw.rect(tela, COR_MUSICA, (bx, r.y + int(28 * u) - h, max(2, int(4 * u)), h),
                                 border_radius=int(2 * u))
            self._titulo(tela, "PROCURANDO MÚSICAS AGORA", (r.x + int(16 * u), r.y + int(14 * u)), COR_MUSICA)
            self._paragrafos(tela, r.x + int(16 * u), r.y + int(38 * u), larg - int(32 * u),
                             self.consulta or "algo para ouvir", f_c)
            y = r.bottom + int(14 * u)

        if not lista:
            ui.texto(tela, f(14), "A playlist ainda está vazia.", SUAVE, (x, y))
            ui.texto(tela, f(12), "Quando Steve procurar músicas na internet, elas aparecem aqui.", APAGADO,
                     (x, y + int(24 * u)))
            return y + int(54 * u)

        # resumo da playlist
        total = sum(int(m.get("duracao") or 0) for m in lista)
        generos = {}
        for m in lista:
            if m.get("genero"):
                generos[m["genero"]] = generos.get(m["genero"], 0) + 1
        top = sorted(generos, key=lambda g: -generos[g])[:3]
        r = caixa(tela, (x, y, larg, int(64 * u)), CARTAO, raio=int(14 * u), borda=BORDA)
        icone("disco", tela, (r.x + int(32 * u), r.centery), int(38 * u), COR_MUSICA)
        ui.texto(tela, f(16, "bold"), "Playlist do Steve", TEXTO, (r.x + int(62 * u), r.y + int(11 * u)))
        meta = f"{len(lista)} música" + ("s" if len(lista) != 1 else "")
        if total:
            meta += f"  ·  {total // 3600}h {total % 3600 // 60:02d}min" if total >= 3600 else f"  ·  {total // 60} min"
        if top:
            meta += "  ·  " + ", ".join(top)
        meta = quebrar(meta, f(12), r.w - int(76 * u))[0]
        ui.texto(tela, f(12), meta, SUAVE, (r.x + int(62 * u), r.y + int(36 * u)))
        y = r.bottom + int(14 * u)

        self._titulo(tela, "ADICIONADAS POR ELE  ·  CLIQUE PARA OUVIR", (x + int(4 * u), y)); y += int(24 * u)
        f_t, f_m = f(14, "semi"), f(12, italico=True)
        disco = int(36 * u)
        tx_off = int(16 * u) + disco + int(12 * u)
        for i, m in enumerate(lista):
            w_txt = larg - tx_off - int(14 * u)
            tit = quebrar_max(m.get("titulo") or "Sem título", f_t, w_txt, 2)
            sub = " · ".join(v for v in (m.get("artista"), m.get("album")) if v)
            sub = quebrar(sub, f(12), w_txt)[0] if sub else ""
            motivo = quebrar_max(limpar(m.get("motivo", "")), f_m, larg - int(32 * u), 3) if m.get("motivo") else []
            alt = (int(12 * u) + f_t.get_linesize() * len(tit) + (f(12).get_linesize() if sub else 0)
                   + int(10 * u) + (f_m.get_linesize() * len(motivo) + int(8 * u) if motivo else 0)
                   + int(30 * u) + int(10 * u))
            alt = max(alt, disco + int(64 * u))
            r = pygame.Rect(x, y, larg, alt)
            if r.bottom > self._area.top and r.top < self._area.bottom:
                link = m.get("youtube") or m.get("url")
                em_cima = self._alvo(r, lambda l=link: acervo.abrir_link(l)) if link else False
                caixa(tela, r, tingir(COR_MUSICA, 0.06) if em_cima else CARTAO, raio=int(12 * u),
                      borda=COR_MUSICA if em_cima else BORDA)
                cor_d = CORES_DISCO[sum(map(ord, m.get("genero") or m.get("artista") or "")) % len(CORES_DISCO)]
                centro = (r.x + int(16 * u) + disco // 2, r.y + int(12 * u) + disco // 2)
                icone("disco", tela, centro, disco, cor_d)
                if i == 0:                                                       # a mais nova
                    ui.pilula(tela, f(9, "bold"), "NOVA", (centro[0], r.y + int(12 * u) + disco + int(4 * u)),
                              SOBRE_COR, COR_MUSICA, u * 0.5, ancora="midtop")
                yy = r.y + int(12 * u)
                for ln in tit:
                    ui.texto(tela, f_t, ln, COR_MUSICA if em_cima else TEXTO, (r.x + tx_off, yy)); yy += f_t.get_linesize()
                if sub:
                    ui.texto(tela, f(12), sub, SUAVE, (r.x + tx_off, yy)); yy += f(12).get_linesize()
                yy = max(yy + int(10 * u), r.y + int(12 * u) + disco + (int(20 * u) if i == 0 else int(8 * u)))
                for ln in motivo:
                    ui.texto(tela, f_m, ln, TEXTO_2, (r.x + int(16 * u), yy)); yy += f_m.get_linesize()
                if motivo:
                    yy += int(8 * u)
                # rodapé do cartão: quando, tema, duração | botões
                meta = [acervo.quando(m.get("data"))]
                if m.get("tema"):
                    meta.append("tema: " + m["tema"])
                if acervo.duracao(m.get("duracao")):
                    meta.append(acervo.duracao(m.get("duracao")))
                by = r.bottom - int(10 * u) - int(26 * u)
                bx = r.right - int(12 * u)
                if m.get("url"):
                    bx = self._mini_botao(tela, bx, by, "Apple", "abrir", lambda l=m["url"]: acervo.abrir_link(l)).x - int(6 * u)
                if m.get("youtube"):
                    bx = self._mini_botao(tela, bx, by, "YouTube", "play", lambda l=m["youtube"]: acervo.abrir_link(l)).x - int(6 * u)
                txt_meta = quebrar("  ·  ".join(v for v in meta if v), f(11), bx - r.x - int(24 * u))[0]
                ui.texto(tela, f(11), txt_meta, APAGADO, (r.x + int(16 * u), by + int(13 * u)), "midleft")
            y += alt + int(8 * u)
        return y

    def _mini_botao(self, tela, direita, y, txt, nome_icone, acao):
        """Botãozinho alinhado pela direita. Devolve o retângulo."""
        u, f = self.u, self.f
        s = f(11, "semi").render(txt, True, TEXTO)
        r = pygame.Rect(0, y, s.get_width() + int(30 * u), int(26 * u))
        r.right = direita
        em_cima = self._alvo(r, acao)
        caixa(tela, r, tingir(COR_MUSICA, 0.15) if em_cima else CARTAO_2, raio=r.h // 2,
              borda=COR_MUSICA if em_cima else BORDA)
        icone(nome_icone, tela, (r.x + int(13 * u), r.centery), int(11 * u), COR_MUSICA if em_cima else SUAVE)
        tela.blit(s, (r.x + int(22 * u), r.centery - s.get_height() // 2))
        return r

    # ---- conversa
    def _entrada(self, tela, x, base, larg):
        """Caixa de texto fixa no rodapé da aba Conversa. Devolve o topo dela."""
        u, f = self.u, self.f
        fonte = f(14)
        alt = int(46 * u)
        r = pygame.Rect(x, base - alt, larg, alt)
        lado = alt
        campo = pygame.Rect(r.x, r.y, r.w - lado - int(8 * u), alt)
        self._caixa_texto = campo
        caixa(tela, campo, CARTAO_2, raio=int(12 * u), borda=COR_PESSOA if self.digitando else BORDA)
        livre = campo.w - int(28 * u)
        if self.digitando:
            txt = self.digitando
            while txt and fonte.size(txt)[0] > livre:            # mostra o fim do texto
                txt = txt[1:]
            s = fonte.render(txt, True, TEXTO)
        else:
            s = fonte.render("Escreva para o Steve...", True, APAGADO)
        tela.blit(s, (campo.x + int(14 * u), campo.centery - s.get_height() // 2))
        if int(self._t * 2) % 2 == 0:                            # cursor piscando
            cx = campo.x + int(14 * u) + (s.get_width() if self.digitando else 0) + int(1 * u)
            pygame.draw.line(tela, TEXTO, (cx, campo.centery - int(9 * u)), (cx, campo.centery + int(9 * u)),
                             max(1, int(2 * u)))
        botao = pygame.Rect(campo.right + int(8 * u), r.y, lado, alt)
        pode = bool(self.digitando.strip()) and not self.esperando_resposta
        em_cima = self._alvo(botao, lambda: setattr(self, "pedido_envio", True), clip=False) and pode
        caixa(tela, botao, tingir(COR_PESSOA, 0.3) if em_cima else tingir(COR_PESSOA, 0.18) if pode else CARTAO_2, raio=int(12 * u),
              borda=COR_PESSOA if pode else BORDA)
        icone("enviar", tela, botao.center, int(18 * u), COR_PESSOA if pode else APAGADO)
        return r.y

    def _aba_conversa(self, tela, x, y, larg):
        u, f = self.u, self.f
        fonte = f(14)
        lh = fonte.get_linesize()
        if not self.conversa and not self.esperando_resposta:
            y = self._paragrafos(tela, x, y, larg, "Converse com o Steve!", f(16, "bold"))
            y = self._paragrafos(tela, x, y + int(6 * u), larg,
                                 "Escreva na caixa abaixo e aperte Enter. Ele responde sem parar o que está fazendo, "
                                 "e a conversa fica guardada na memória dele.", f(13), SUAVE)
            return y + int(8 * u)
        max_balao = int(larg * 0.82)
        for autor, texto, hora in self.conversa:
            cor_borda = {"pessoa": COR_PESSOA, "steve": CORES_ATIVIDADE["refletir"], "erro": ERRO}[autor]
            fundo = tingir(COR_PESSOA, 0.1) if autor == "pessoa" else CARTAO
            linhas = quebrar(limpar(texto) or "—", fonte, max_balao - int(28 * u))
            w = max(fonte.size(l)[0] for l in linhas) + int(28 * u)
            w = max(w, int(90 * u))
            alt = int(30 * u) + lh * len(linhas) + int(10 * u)
            bx = x + larg - w if autor == "pessoa" else x
            r = pygame.Rect(bx, y, w, alt)
            if r.bottom > self._area.top and r.top < self._area.bottom:
                caixa(tela, r, fundo, raio=int(12 * u), borda=tingir(cor_borda, 0.6))
                nome = {"pessoa": "Você", "steve": "Steve", "erro": "Erro"}[autor]
                ui.texto(tela, f(11, "bold"), nome, cor_borda, (r.x + int(14 * u), r.y + int(8 * u)))
                ui.texto(tela, f(11), hora, APAGADO, (r.right - int(12 * u), r.y + int(8 * u)), "topright")
                yy = r.y + int(28 * u)
                for ln in linhas:
                    ui.texto(tela, fonte, ln, TEXTO, (r.x + int(14 * u), yy)); yy += lh
            y = r.bottom + int(10 * u)
        if self.esperando_resposta:
            pontos = "." * (1 + int(self._t * 2.5) % 3)
            ui.texto(tela, f(13, italico=True), "Steve está pensando" + pontos, SUAVE, (x + int(4 * u), y))
            y += int(26 * u)
        return y
