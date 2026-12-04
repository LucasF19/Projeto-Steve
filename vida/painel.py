"""Painel lateral: o que o Steve pensa, faz e já produziu.

Abas (clicáveis, com ícone): Agora · Pesquisa · Histórico · Desenhos · Memórias.
Links das fontes abrem no navegador; desenhos abrem no visualizador de imagens.
"""
import math
import os
import re
from datetime import datetime

import pygame

from casa.engine import ui
from casa.engine.ui import (BORDA, CARTAO, CARTAO_2, CORES_ATIVIDADE, DESTAQUE, ERRO, FUNDO_A, FUNDO_B,
                            OK, SUAVE, TEXTO, APAGADO, caixa, quebrar)
from . import acervo

LARGURA = 460          # largura base (multiplicada pelo zoom do sistema)
LINK = (120, 180, 255)

ROTULOS = {
    "pesquisar": "Pesquisando",
    "desenhar": "Pintando",
    "ler": "Lendo",
    "refletir": "Refletindo",
    "revisitar_memoria": "Relembrando",
    "descansar": "Descansando",
    "dormir": "Dormindo",
    "procurar_livro": "Procurando livro",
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
}

CORES_MEMORIA = {"pesquisa": CORES_ATIVIDADE["pesquisar"], "decisao": DESTAQUE, "curiosidade": (255, 150, 120),
                 "steve": CORES_ATIVIDADE["refletir"], "acao": OK, "leitura": CORES_ATIVIDADE["ler"],
                 "sonho": CORES_ATIVIDADE["dormir"], "intencao": (255, 214, 120), "reflexao": CORES_ATIVIDADE["refletir"],
                 "descanso": CORES_ATIVIDADE["descansar"], "criacao": CORES_ATIVIDADE["desenhar"]}

CORES_NECESSIDADE = {"curiosidade": CORES_ATIVIDADE["pesquisar"], "criatividade": CORES_ATIVIDADE["desenhar"],
                     "reflexao": CORES_ATIVIDADE["refletir"], "novidade": DESTAQUE}

ABAS = [("agora", "Agora"), ("pesquisa", "Pesquisa"), ("livros", "Livros"), ("historico", "Histórico"),
        ("desenhos", "Desenhos"), ("sonhos", "Sonhos"), ("memorias", "Memórias")]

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
    elif nome == "voltar":
        pygame.draw.line(sup, cor, (cx - r * .7, cy), (cx + r * .7, cy), lw)
        pygame.draw.lines(sup, cor, False, [(cx - r * .1, cy - r * .6), (cx - r * .7, cy), (cx - r * .1, cy + r * .6)], lw)
    elif nome == "abrir":                                   # seta saindo da caixa
        pygame.draw.lines(sup, cor, False, [(cx + r * .1, cy - r * .7), (cx - r * .7, cy - r * .7), (cx - r * .7, cy + r * .7),
                                            (cx + r * .7, cy + r * .7), (cx + r * .7, cy - r * .1)], lw)
        pygame.draw.line(sup, cor, (cx - r * .05, cy + r * .05), (cx + r * .8, cy - r * .8), lw)
        pygame.draw.lines(sup, cor, False, [(cx + r * .25, cy - r * .8), (cx + r * .8, cy - r * .8), (cx + r * .8, cy - r * .25)], lw)
    elif nome == "pasta":
        pygame.draw.lines(sup, cor, True, [(cx - r * .85, cy - r * .55), (cx - r * .25, cy - r * .55), (cx - r * .05, cy - r * .3),
                                           (cx + r * .85, cy - r * .3), (cx + r * .85, cy + r * .6), (cx - r * .85, cy + r * .6)], lw)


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
        self.diario = []                # (hora, rótulo, tipo)
        self.balao = "..."
        self.ciclo = 0
        # navegação
        self.aba = "agora"
        self.rolagem = {}               # chave da tela -> deslocamento (px)
        self._altura_conteudo = {}
        self.pesquisa_aberta = None     # índice no histórico
        self.desenho_aberto = None      # caminho do desenho
        self.alvos = []                 # [(rect, ação)] clicáveis neste quadro
        self._mouse = (-1, -1)
        self._cursor_mao = False
        self._area = pygame.Rect(0, 0, 0, 0)
        self._avatar = None
        self._miniaturas = {}

    # ------------------------------------------------------------------ eventos da mente
    def receber(self, ev):
        fase = ev["fase"]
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
            self.fontes = [f for f in (s.get("fontes") or []) if f.get("url")]
            self.imagem_caminho = s.get("imagem")
            self.imagem = self._carregar_imagem(self.imagem_caminho)
            self.status = {"dormir": "Dormindo profundamente", "descansar": "Relaxando na poltrona"}.get(
                s["tipo"], "Aproveitando o momento")
            self.cor_status, self.ocupado = (CORES_ATIVIDADE["dormir"] if s["tipo"] == "dormir" else OK), False
            rot = self.atividade + (f": {self.consulta}" if self.consulta else "")
            self.diario.append((datetime.now().strftime("%H:%M"), rot or s["tipo"], s["tipo"]))
            self.diario = self.diario[-4:]
            self.balao = "zzz" if s["tipo"] == "descansar" else None
            self.sonho = s.get("sonho") if s["tipo"] == "dormir" else None
            if s.get("necessidades"):
                self.necessidades = s["necessidades"]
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

    def ir_para(self, aba):
        if aba == self.aba:                       # clicar na aba de novo volta para a lista
            self.pesquisa_aberta = self.desenho_aberto = None
        self.aba = aba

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
        self.alvos = []

        ui.gradiente_vertical(tela, (x0, 0, W, self.altura), FUNDO_A, FUNDO_B)
        pygame.draw.line(tela, BORDA, (x0, 0), (x0, self.altura))

        y = self._cabecalho(tela, x, pad, larg, x0 + W - pad)
        y = self._status(tela, x, y, larg, corpo_txt)
        y = self._abas(tela, x, y, larg)

        rodape = self._teclas(tela, x, self.altura - pad, larg)
        self._area = pygame.Rect(x0, y, W, rodape - int(12 * u) - y)

        # conteúdo da aba, com rolagem e recorte
        k = self._tela_atual
        rol = self.rolagem.get(k, 0)
        tela.set_clip(self._area)
        fim = {"agora": self._aba_agora, "pesquisa": self._aba_pesquisa, "historico": self._aba_historico,
               "desenhos": self._aba_desenhos, "sonhos": self._aba_sonhos, "livros": self._aba_livros,
               "memorias": self._aba_memorias}[self.aba](tela, x, y - rol, larg)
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
        h = int(18 * self.u)
        s = pygame.Surface((self._area.w - 2, h), pygame.SRCALPHA)
        for i in range(h):
            a = int(200 * (1 - i / h)) if em_cima else int(200 * (i / h))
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
        u, f = self.u, self.f
        lado = int(46 * u)
        av = caixa(tela, (x, y, lado, lado), CARTAO_2, raio=int(14 * u), borda=BORDA)
        img = self._avatar_img(int(38 * u))
        if img:
            tela.blit(img, img.get_rect(midbottom=(av.centerx, av.bottom - int(2 * u))))
        ui.texto(tela, f(21, "bold"), "Steve", TEXTO, (av.right + int(12 * u), y - int(1 * u)))
        ui.texto(tela, f(12), f"pato pensador  ·  ciclo {self.ciclo}", SUAVE, (av.right + int(12 * u), y + int(26 * u)))
        estado = ("dormindo", CORES_ATIVIDADE["dormir"]) if self.tipo == "dormir" and not self.ocupado else \
                 ("pensando", DESTAQUE) if self.ocupado and self.balao == "..." else \
                 ("ocupado", self._cor()) if self.ocupado else \
                 ("erro", ERRO) if self.cor_status == ERRO else ("livre", OK)
        pulso = 0.55 + 0.45 * math.sin(self._t * 4) if estado[0] in ("pensando", "ocupado") else 1
        ponto = tuple(int(c * pulso + 30 * (1 - pulso)) for c in estado[1])
        ui.pilula(tela, f(12, "semi"), estado[0], (direita, y + lado // 2), estado[1],
                  tuple(int(c * 0.18) for c in estado[1]), u, ancora="midright", ponto=ponto)
        return y + lado + int(14 * u)

    def _status(self, tela, x, y, larg, corpo_txt):
        u, f = self.u, self.f
        f_st = f(15, "semi")
        linhas = quebrar(self.status, f_st, larg - int(48 * u))[:2]
        corpo_l = quebrar(corpo_txt, f(13), larg - int(48 * u))[:1] if corpo_txt else []
        alt = int(16 * u) + f_st.get_linesize() * len(linhas) + (f(13).get_linesize() + int(2 * u)) * len(corpo_l) + int(16 * u)
        r = caixa(tela, (x, y, larg, alt), CARTAO, raio=int(14 * u), borda=BORDA)
        pygame.draw.circle(tela, self.cor_status, (r.x + int(22 * u), r.y + int(16 * u) + f_st.get_linesize() // 2),
                           max(3, int(5 * u)))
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
        """Barra de abas com ícones clicáveis."""
        u, f = self.u, self.f
        alt = int(58 * u)
        barra = caixa(tela, (x, y, larg, alt), CARTAO, raio=int(14 * u), borda=BORDA)
        n = len(ABAS)
        w = (barra.w - int(8 * u)) // n
        contagem = {"historico": len(acervo.pesquisas()), "desenhos": len(acervo.desenhos()),
                    "sonhos": len(acervo.sonhos()), "livros": len(acervo.livros())}
        for i, (chave, nome) in enumerate(ABAS):
            r = pygame.Rect(barra.x + int(4 * u) + i * w, barra.y + int(4 * u), w, alt - int(8 * u))
            ativa = chave == self.aba
            em_cima = self._alvo(r, lambda c=chave: self.ir_para(c), clip=False)
            if ativa:
                caixa(tela, r, CARTAO_2, raio=int(10 * u), borda=(70, 76, 98))
            elif em_cima:
                caixa(tela, r, (34, 38, 52), raio=int(10 * u))
            cor = DESTAQUE if ativa else (TEXTO if em_cima else SUAVE)
            icone(chave, tela, (r.centerx, r.y + int(17 * u)), int(20 * u), cor)
            ui.texto(tela, f(11, "semi" if ativa else "normal"), nome, cor, (r.centerx, r.bottom - int(4 * u)), "midbottom")
            if chave == "pesquisa" and self.tipo == "pesquisar" and self.ocupado:      # pesquisando agora
                a = 0.5 + 0.5 * math.sin(self._t * 5)
                pygame.draw.circle(tela, tuple(int(c * (0.5 + 0.5 * a)) for c in CORES_ATIVIDADE["pesquisar"]),
                                   (r.centerx + int(13 * u), r.y + int(7 * u)), max(3, int(4 * u)))
            elif contagem.get(chave):
                ui.pilula(tela, f(9, "bold"), str(contagem[chave]), (r.centerx + int(10 * u), r.y + int(2 * u)),
                          TEXTO, (60, 66, 88), u * 0.6)
        return barra.bottom + int(12 * u)

    def _teclas(self, tela, x, base, larg):
        u = self.u
        fk, ft = self.f(11, "bold"), self.f(12)
        itens = [("Espaço", "decidir"), ("T", "tempo"), ("[ ]", "hora"), ("1-7", "abas")]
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
    def _titulo(self, tela, txt, pos, cor=SUAVE):
        f = self.f(11, "bold")
        x, y = pos
        for ch in txt:                                     # leve espaçamento entre letras
            s = f.render(ch, True, cor)
            tela.blit(s, (x, y)); x += s.get_width() + max(1, int(1.2 * self.u))
        return x

    def _paragrafos(self, tela, x, y, larg, txt, fonte, cor=TEXTO):
        lh = fonte.get_linesize()
        for ln in quebrar(limpar(txt) or "—", fonte, larg):
            if self._area.top - lh < y < self._area.bottom:
                ui.texto(tela, fonte, ln, cor, (x, y))
            y += lh
        return y

    def _fonte_link(self, tela, x, y, larg, fonte):
        """Cartão de uma fonte da pesquisa: clicável, abre o link no navegador."""
        u, f = self.u, self.f
        url = fonte.get("url", "")
        alt = int(50 * u)
        r = pygame.Rect(x, y, larg, alt)
        em_cima = self._alvo(r, lambda: acervo.abrir_link(url))
        caixa(tela, r, (38, 44, 62) if em_cima else CARTAO_2, raio=int(10 * u),
              borda=LINK if em_cima else BORDA)
        dom = acervo.dominio(url)
        bola = (r.x + int(22 * u), r.centery)
        pygame.draw.circle(tela, (44, 70, 110), bola, int(12 * u))
        ui.texto(tela, f(12, "bold"), (dom[:1] or "?").upper(), LINK, bola, "center")
        tx = r.x + int(42 * u)
        tw = r.w - int(42 * u) - int(34 * u)
        titulo = quebrar(fonte.get("titulo") or dom or url, f(13, "semi"), tw)[0]
        ui.texto(tela, f(13, "semi"), titulo, TEXTO if not em_cima else LINK, (tx, r.y + int(7 * u)))
        ui.texto(tela, f(11), dom, LINK if em_cima else SUAVE, (tx, r.y + int(27 * u)))
        icone("abrir", tela, (r.right - int(18 * u), r.centery), int(14 * u), LINK if em_cima else SUAVE)
        return r.bottom + int(8 * u)

    def _botao(self, tela, x, y, txt, nome_icone, acao, cor=TEXTO):
        u, f = self.u, self.f
        s = f(13, "semi").render(txt, True, cor)
        r = pygame.Rect(x, y, s.get_width() + int(44 * u), int(34 * u))
        em_cima = self._alvo(r, acao)
        caixa(tela, r, (44, 50, 70) if em_cima else CARTAO_2, raio=int(10 * u), borda=(80, 88, 112) if em_cima else BORDA)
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
    def _necessidades(self, tela, x, y, larg):
        """Barras do que o Steve está precisando agora."""
        u, f = self.u, self.f
        itens = list(self.necessidades.items())
        lh = int(22 * u)
        r = caixa(tela, (x, y, larg, int(38 * u) + lh * len(itens) + int(6 * u)), CARTAO, raio=int(14 * u), borda=BORDA)
        self._titulo(tela, "NECESSIDADES", (r.x + int(16 * u), r.y + int(14 * u)))
        yy = r.y + int(36 * u)
        col = int(128 * u)
        for chave, (nome, valor, bom) in itens:
            ui.texto(tela, f(12), nome, TEXTO if not bom else SUAVE, (r.x + int(16 * u), yy + lh // 2), "midleft")
            barra = pygame.Rect(r.x + col, yy + lh // 2 - int(3 * u), r.w - col - int(56 * u), max(4, int(6 * u)))
            pygame.draw.rect(tela, CARTAO_2, barra, border_radius=barra.h)
            if chave == "energia":
                cor = OK if valor >= 60 else DESTAQUE if valor >= 30 else ERRO
            else:
                cor = CORES_NECESSIDADE.get(chave, SUAVE)
            cheio = barra.copy(); cheio.w = max(barra.h, int(barra.w * valor / 100))
            pygame.draw.rect(tela, cor, cheio, border_radius=barra.h)
            ui.texto(tela, f(11, "semi"), f"{valor:.0f}%", cor if not bom else SUAVE,
                     (r.right - int(14 * u), yy + lh // 2), "midright")
            yy += lh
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
        alt = (int(42 * u) + f_s.get_linesize() * len(texto_l) + int(10 * u)
               + ((int(26 * u) + sum(len(l) for l in perg_l) * f_c.get_linesize()) if pergs else 0)
               + ((int(26 * u) + len(int_l) * f(13, "semi").get_linesize()) if int_l else 0) + int(8 * u))
        r = caixa(tela, (x, y, larg, alt), (24, 26, 46), raio=int(14 * u), borda=(70, 78, 140))
        icone("sonhos", tela, (r.x + int(24 * u), r.y + int(20 * u)), int(16 * u), cor)
        self._titulo(tela, titulo, (r.x + int(40 * u), r.y + int(14 * u)), cor)
        meta = sonho.get("sentimento") or ""
        if sonho.get("data"):
            meta = acervo.quando(sonho["data"]) + ("  ·  " + meta if meta else "")
        if meta:
            ui.texto(tela, f(11), meta, SUAVE, (r.right - int(14 * u), r.y + int(14 * u)), "topright")
        yy = self._paragrafos(tela, r.x + int(16 * u), r.y + int(40 * u), larg - int(32 * u), sonho.get("sonho", ""), f_s)
        yy += int(10 * u)
        if pergs:
            self._titulo(tela, "CURIOSIDADES QUE O SONHO DEIXOU", (r.x + int(16 * u), yy)); yy += int(22 * u)
            for p in pergs:
                yy = self._paragrafos(tela, r.x + int(16 * u), yy, larg - int(32 * u), "• " + p, f_c, (190, 196, 255))
            yy += int(4 * u)
        if int_l:
            self._titulo(tela, "AO ACORDAR, QUER", (r.x + int(16 * u), yy)); yy += int(22 * u)
            self._paragrafos(tela, r.x + int(16 * u), yy, larg - int(32 * u), "→ " + sonho["intencao"],
                             f(13, "semi"), (255, 214, 120))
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
        self._titulo(tela, f"{len(lista)} LIVROS NA ESTANTE  ·  CLIQUE PARA ABRIR", (x + int(4 * u), y))
        y += int(24 * u)
        cor_livro = CORES_ATIVIDADE["ler"]
        f_t, f_r = f(14, "semi"), f(12, italico=True)
        for l in lista:
            tit = quebrar(l["titulo"], f_t, larg - int(40 * u))[:2]
            extra = l["resumo"] or l["motivo"]
            ext = quebrar(limpar(extra), f_r, larg - int(32 * u))[:3] if extra else []
            alt = (int(14 * u) + f_t.get_linesize() * len(tit) + int(22 * u) + int(26 * u)
                   + (f_r.get_linesize() * len(ext) + int(6 * u) if ext else 0) + int(6 * u))
            r = pygame.Rect(x, y, larg, alt)
            if r.bottom > self._area.top and r.top < self._area.bottom:
                em_cima = self._alvo(r, lambda url=l["url"]: acervo.abrir_link(url)) if l["url"] else False
                caixa(tela, r, (34, 38, 54) if em_cima else CARTAO, raio=int(12 * u),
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
                barra = pygame.Rect(r.x + int(16 * u), yy + int(6 * u), r.w - int(130 * u), max(4, int(5 * u)))
                pygame.draw.rect(tela, CARTAO_2, barra, border_radius=barra.h)
                cheio = barra.copy(); cheio.w = max(barra.h, int(barra.w * l["progresso"]))
                pygame.draw.rect(tela, cor, cheio, border_radius=barra.h)
                ui.texto(tela, f(11, "semi"), f"{l['progresso'] * 100:.0f}%  ·  {estado}", cor,
                         (r.right - int(16 * u), barra.centery), "midright")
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
        self._titulo(tela, f"{len(lista)} SONHOS", (x + int(4 * u), y)); y += int(24 * u)
        for i, sonho in enumerate(lista):
            y = self._cartao_sonho(tela, x, y, larg, sonho, "SONHO" if i else "ÚLTIMO SONHO")
        return y

    def _aba_agora(self, tela, x, y, larg):
        u, f = self.u, self.f
        c = self._cor()
        if self.necessidades:
            y = self._necessidades(tela, x, y, larg)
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
                          tuple(int(k * 0.2) for k in c), u, ancora="topright", ponto=c)
            yy = self._paragrafos(tela, r.x + int(22 * u), r.y + int(40 * u), larg - int(36 * u), self.pensamento or "—", f_p)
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
        self._paragrafos(tela, r.x + int(16 * u), yy, larg - int(32 * u), self.resultado or "—", f_t)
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
                pygame.draw.circle(tela, cor if i == 0 else tuple(int(k * 0.6) for k in cor), (cx, cy), max(3, int(4 * u)))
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
            r = caixa(tela, (x, y, larg, int(64 * u) + alt_txt), (24, 34, 52), raio=int(14 * u), borda=cor)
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
        lista = acervo.pesquisas()
        if self.pesquisa_aberta is not None and self.pesquisa_aberta < len(lista):
            r = self._botao(tela, x, y, "Voltar", "voltar", lambda: setattr(self, "pesquisa_aberta", None))
            return self._detalhe_pesquisa(tela, x, r.bottom + int(14 * u), larg, lista[self.pesquisa_aberta])
        self.pesquisa_aberta = None
        if not lista:
            ui.texto(tela, f(14), "Nenhuma pesquisa ainda.", SUAVE, (x, y))
            return y + int(30 * u)
        self._titulo(tela, f"{len(lista)} PESQUISAS  ·  CLIQUE PARA VER", (x + int(4 * u), y)); y += int(24 * u)
        f_t = f(14, "semi")
        for i, p in enumerate(lista):
            linhas = quebrar(p.get("consulta") or "Pesquisa", f_t, larg - int(60 * u))[:2]
            alt = int(16 * u) + f_t.get_linesize() * len(linhas) + int(28 * u)
            r = pygame.Rect(x, y, larg, alt)
            if r.bottom > self._area.top and r.top < self._area.bottom:
                em_cima = self._alvo(r, lambda i=i: self._abrir_pesquisa(i))
                caixa(tela, r, (34, 38, 54) if em_cima else CARTAO, raio=int(12 * u),
                      borda=CORES_ATIVIDADE["pesquisar"] if em_cima else BORDA)
                icone("pesquisa", tela, (r.x + int(22 * u), r.y + int(24 * u)), int(18 * u),
                      CORES_ATIVIDADE["pesquisar"] if p.get("fontes") else APAGADO)
                yy = r.y + int(12 * u)
                for ln in linhas:
                    ui.texto(tela, f_t, ln, TEXTO, (r.x + int(42 * u), yy)); yy += f_t.get_linesize()
                n = len(p.get("fontes") or [])
                meta = acervo.quando(p.get("data")) + (f"  ·  {n} link" + ("s" if n > 1 else "") if n else "  ·  sem links")
                ui.texto(tela, f(12), meta, SUAVE, (r.x + int(42 * u), yy + int(4 * u)))
            y += alt + int(8 * u)
        return y

    def _abrir_pesquisa(self, i):
        self.pesquisa_aberta = i
        self.rolagem[f"historico/{i}"] = 0

    def _aba_desenhos(self, tela, x, y, larg):
        u, f = self.u, self.f
        lista = acervo.desenhos()
        if self.desenho_aberto:
            d = next((d for d in lista if d["caminho"] == self.desenho_aberto), None)
            if d:
                r = self._botao(tela, x, y, "Voltar", "voltar", lambda: setattr(self, "desenho_aberto", None))
                y = r.bottom + int(14 * u)
                img = self._miniatura(d["caminho"], larg)
                if img:
                    ir = img.get_rect(topleft=(x, y))
                    em_cima = self._alvo(ir, lambda: acervo.abrir_arquivo(d["caminho"]))
                    tela.blit(img, ir)
                    pygame.draw.rect(tela, DESTAQUE if em_cima else BORDA, ir.inflate(2, 2), 1, border_radius=int(4 * u))
                    y = ir.bottom + int(12 * u)
                ui.texto(tela, f(14, "semi"), "Desenho de " + acervo.quando(d["data"]), TEXTO, (x, y)); y += int(30 * u)
                b1 = self._botao(tela, x, y, "Abrir imagem", "abrir", lambda: acervo.abrir_arquivo(d["caminho"]))
                self._botao(tela, b1.right + int(10 * u), y, "Abrir pasta", "pasta",
                            lambda: acervo.abrir_arquivo(os.path.dirname(d["caminho"])))
                return b1.bottom + int(12 * u)
            self.desenho_aberto = None
        if not lista:
            ui.texto(tela, f(14), "Steve ainda não desenhou nada.", SUAVE, (x, y))
            return y + int(30 * u)
        self._titulo(tela, f"{len(lista)} DESENHOS  ·  CLIQUE PARA AMPLIAR", (x + int(4 * u), y)); y += int(24 * u)
        gap = int(10 * u)
        lado = (larg - gap) // 2
        for i, d in enumerate(lista):
            col, lin = i % 2, i // 2
            r = pygame.Rect(x + col * (lado + gap), y + lin * (lado + int(34 * u) + gap), lado, lado + int(34 * u))
            if r.bottom > self._area.top and r.top < self._area.bottom:
                em_cima = self._alvo(r, lambda c=d["caminho"]: self._abrir_desenho(c))
                caixa(tela, r, (34, 38, 54) if em_cima else CARTAO, raio=int(12 * u),
                      borda=CORES_ATIVIDADE["desenhar"] if em_cima else BORDA)
                img = self._miniatura(d["caminho"], lado - int(12 * u))
                if img:
                    tela.blit(img, img.get_rect(midtop=(r.centerx, r.y + int(6 * u))), pygame.Rect(0, 0, lado - int(12 * u), lado - int(12 * u)))
                ui.texto(tela, f(12), acervo.quando(d["data"]), TEXTO if em_cima else SUAVE,
                         (r.centerx, r.bottom - int(17 * u)), "center")
        linhas = (len(lista) + 1) // 2
        return y + linhas * (lado + int(34 * u) + gap)

    def _abrir_desenho(self, caminho):
        self.desenho_aberto = caminho
        self.rolagem["desenhos/aberto"] = 0

    def _aba_memorias(self, tela, x, y, larg):
        u, f = self.u, self.f
        lista = acervo.memorias()
        if not lista:
            ui.texto(tela, f(14), "Nenhuma memória ainda.", SUAVE, (x, y))
            return y + int(30 * u)
        self._titulo(tela, "O QUE STEVE GUARDOU NA MEMÓRIA", (x + int(4 * u), y)); y += int(24 * u)
        f_t = f(13)
        for m in lista:
            linhas = quebrar(limpar(m["texto"]), f_t, larg - int(32 * u))
            if len(linhas) > 4:
                linhas = linhas[:4]; linhas[-1] = linhas[-1].rstrip(".") + "…"
            alt = int(44 * u) + f_t.get_linesize() * len(linhas) + int(8 * u)
            r = pygame.Rect(x, y, larg, alt)
            if r.bottom > self._area.top and r.top < self._area.bottom:
                caixa(tela, r, CARTAO, raio=int(12 * u), borda=BORDA)
                cor = CORES_MEMORIA.get(m["tipo"], SUAVE)
                ui.pilula(tela, f(11, "semi"), m["rotulo"], (r.x + int(12 * u), r.y + int(10 * u)), cor,
                          tuple(int(k * 0.2) for k in cor), u * 0.85)
                ui.texto(tela, f(11), acervo.quando(m["data"]), APAGADO, (r.right - int(14 * u), r.y + int(14 * u)), "topright")
                yy = r.y + int(40 * u)
                for ln in linhas:
                    ui.texto(tela, f_t, ln, TEXTO, (r.x + int(16 * u), yy)); yy += f_t.get_linesize()
            y += alt + int(8 * u)
        return y
