"""Interface (HUD/painel) compartilhada: nitidez em telas com zoom, fontes e componentes.

Por que a tela ficava embaçada: no Windows com zoom de 125%/150%, um programa
que não declara suporte a DPI é desenhado pequeno e depois ESTICADO pelo
sistema. habilitar_dpi() avisa o Windows que nós mesmos cuidamos da escala, e
configurar_janela() escolhe um zoom inteiro para a cena que caiba no monitor.
"""
import math
import os
import sys

import pygame

# ---------------------------------------------------------------- tema
FUNDO_A = (16, 18, 26)
FUNDO_B = (11, 12, 18)
CARTAO = (24, 27, 38)
CARTAO_2 = (30, 34, 47)
BORDA = (44, 49, 66)
TEXTO = (234, 236, 244)
SUAVE = (140, 147, 168)
APAGADO = (92, 98, 118)
DESTAQUE = (255, 196, 99)
ERRO = (255, 120, 110)
OK = (110, 220, 160)

CORES_ATIVIDADE = {
    "pesquisar": (99, 179, 255),
    "desenhar": (255, 140, 180),
    "ler": (255, 196, 99),
    "refletir": (168, 146, 255),
    "revisitar_memoria": (110, 220, 190),
    "descansar": (140, 155, 190),
    "dormir": (130, 140, 245),
    "procurar_livro": (240, 170, 110),
}


# ---------------------------------------------------------------- janela
def habilitar_dpi():
    """Chame ANTES de pygame.init(). Evita o Windows esticar (borrar) a janela."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)      # por monitor
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def escala_ui():
    """Fator de zoom do sistema (1.0 = 100%, 1.5 = 150%...)."""
    if sys.platform == "win32":
        try:
            import ctypes
            return max(1.0, min(2.5, ctypes.windll.user32.GetDpiForSystem() / 96.0))
        except Exception:
            pass
    return 1.0


def configurar_janela(W, H, largura_painel_base=0, titulo="Steve"):
    """Cria a janela. Devolve (tela, zoom_da_cena, u, largura_painel).

    zoom_da_cena é inteiro (pixel art nítida); u é o fator para textos/painel."""
    u = escala_ui()
    painel = int(largura_painel_base * u)
    try:
        dw, dh = pygame.display.get_desktop_sizes()[0]
    except Exception:
        info = pygame.display.Info(); dw, dh = info.current_w, info.current_h
    util_h = dh - int(90 * u)                       # barra de tarefas + título
    zoom = max(2, min((dw - painel - int(24 * u)) // W, util_h // H))
    tela = pygame.display.set_mode((W * zoom + painel, H * zoom))
    pygame.display.set_caption(titulo)
    return tela, zoom, u, painel


# ---------------------------------------------------------------- fontes
class Fontes:
    """Fontes do sistema em cache. tamanho em pontos "lógicos" (multiplicado por u)."""

    def __init__(self, u=1.0):
        self.u = u
        self._cache = {}

    def __call__(self, tamanho, peso="normal", italico=False):
        chave = (tamanho, peso, italico)
        if chave not in self._cache:
            self._cache[chave] = self._carregar(int(round(tamanho * self.u)), peso, italico)
        return self._cache[chave]

    @staticmethod
    def _carregar(px, peso, italico):
        windir = os.environ.get("WINDIR", r"C:\Windows")
        nomes = {("normal", False): "segoeui.ttf", ("normal", True): "segoeuii.ttf",
                 ("semi", False): "seguisb.ttf", ("semi", True): "seguisbi.ttf",
                 ("bold", False): "segoeuib.ttf", ("bold", True): "segoeuiz.ttf"}
        caminho = os.path.join(windir, "Fonts", nomes[(peso, italico)])
        if os.path.exists(caminho):
            return pygame.font.Font(caminho, px)
        for nome in ("segoeui", "inter", "arial", "dejavusans"):
            c = pygame.font.match_font(nome, bold=peso != "normal", italic=italico)
            if c:
                return pygame.font.Font(c, px)
        f = pygame.font.Font(None, px + 4)
        f.set_bold(peso != "normal"); f.set_italic(italico)
        return f


# ---------------------------------------------------------------- desenho
def caixa(sup, rect, cor, raio=10, borda=None, larg_borda=1, sombra=0):
    """Retângulo arredondado com transparência opcional (cor RGBA) e sombra suave."""
    rect = pygame.Rect(rect)
    if sombra:
        s = pygame.Surface((rect.w + sombra * 4, rect.h + sombra * 4), pygame.SRCALPHA)
        for i in range(sombra, 0, -1):
            a = int(38 * (1 - i / (sombra + 1)))
            pygame.draw.rect(s, (0, 0, 0, a), pygame.Rect(sombra * 2 - i, sombra * 2 - i + sombra // 2,
                                                          rect.w + i * 2, rect.h + i * 2), border_radius=raio + i)
        sup.blit(s, (rect.x - sombra * 2, rect.y - sombra * 2))
    if len(cor) == 4 and cor[3] < 255:
        s = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(s, cor, s.get_rect(), border_radius=raio)
        if borda:
            pygame.draw.rect(s, borda, s.get_rect(), larg_borda, border_radius=raio)
        sup.blit(s, rect.topleft)
    else:
        pygame.draw.rect(sup, cor[:3], rect, border_radius=raio)
        if borda:
            pygame.draw.rect(sup, borda, rect, larg_borda, border_radius=raio)
    return rect


def gradiente_vertical(sup, rect, cor_a, cor_b):
    rect = pygame.Rect(rect)
    for i in range(rect.h):
        t = i / max(1, rect.h - 1)
        c = tuple(int(cor_a[k] + (cor_b[k] - cor_a[k]) * t) for k in range(3))
        pygame.draw.line(sup, c, (rect.x, rect.y + i), (rect.right - 1, rect.y + i))


def texto(sup, fonte, txt, cor, pos, ancora="topleft"):
    s = fonte.render(txt, True, cor)
    r = s.get_rect(**{ancora: pos})
    sup.blit(s, r)
    return r


def pilula(sup, fonte, txt, pos, cor_texto, cor_fundo, u=1.0, ancora="topleft", ponto=None):
    """Etiqueta arredondada. ponto=(cor) desenha uma bolinha antes do texto."""
    s = fonte.render(txt, True, cor_texto)
    px, py = int(10 * u), int(4 * u)
    extra = int(14 * u) if ponto else 0
    r = pygame.Rect(0, 0, s.get_width() + px * 2 + extra, s.get_height() + py * 2)
    setattr(r, ancora, pos)
    caixa(sup, r, cor_fundo, raio=r.h // 2)
    if ponto:
        pygame.draw.circle(sup, ponto, (r.x + px + int(4 * u), r.centery), max(2, int(4 * u)))
    sup.blit(s, (r.x + px + extra, r.y + py))
    return r


def tecla(sup, fonte, txt, pos, u=1.0):
    """Desenha uma tecla (keycap). Devolve o retângulo."""
    s = fonte.render(txt, True, TEXTO)
    r = pygame.Rect(pos, (max(s.get_width() + int(12 * u), int(22 * u)), s.get_height() + int(6 * u)))
    pygame.draw.rect(sup, (20, 22, 31), r.move(0, max(1, int(2 * u))), border_radius=int(5 * u))
    pygame.draw.rect(sup, (52, 57, 76), r, border_radius=int(5 * u))
    pygame.draw.rect(sup, (70, 76, 98), r, 1, border_radius=int(5 * u))
    sup.blit(s, s.get_rect(center=r.center))
    return r


def icone_ceu(sup, centro, raio, tipo, t=0.0):
    """Sol, sol se pondo ou lua (vetorial, nítido em qualquer tamanho)."""
    cx, cy = centro
    if tipo == "noite":
        pygame.draw.circle(sup, (236, 230, 200), centro, raio)
        pygame.draw.circle(sup, CARTAO_2, (cx + raio // 2, cy - raio // 3), int(raio * 0.85))
        for i, (dx, dy) in enumerate(((-1.6, -0.9), (1.4, 1.1), (-1.1, 1.4))):
            a = 0.5 + 0.5 * math.sin(t * 2 + i * 2)
            c = tuple(int(120 + 120 * a) for _ in range(3))
            pygame.draw.circle(sup, c, (cx + int(dx * raio), cy + int(dy * raio)), max(1, raio // 6))
        return
    cor = (255, 206, 92) if tipo == "dia" else (255, 145, 90)
    for i in range(8):
        ang = i * math.pi / 4 + t * 0.3
        a = (cx + math.cos(ang) * raio * 1.35, cy + math.sin(ang) * raio * 1.35)
        b = (cx + math.cos(ang) * raio * 1.75, cy + math.sin(ang) * raio * 1.75)
        pygame.draw.line(sup, cor, a, b, max(1, raio // 4))
    pygame.draw.circle(sup, cor, centro, raio)
    if tipo != "dia":                        # entardecer: horizonte cortando o sol
        pygame.draw.rect(sup, CARTAO_2, (cx - raio * 2, cy + raio // 3, raio * 4, raio * 2))
        pygame.draw.line(sup, cor, (cx - raio * 1.6, cy + raio // 3), (cx + raio * 1.6, cy + raio // 3), max(1, raio // 4))


def quebrar(txt, fonte, largura):
    """Quebra o texto em linhas que cabem na largura (respeita parágrafos)."""
    linhas = []
    for paragrafo in str(txt).replace("\r", "").split("\n"):
        palavras = paragrafo.split()
        if not palavras:
            linhas.append("")
            continue
        atual = ""
        for p in palavras:
            teste = (atual + " " + p).strip()
            if fonte.size(teste)[0] <= largura:
                atual = teste
            else:
                if atual:
                    linhas.append(atual)
                while fonte.size(p)[0] > largura and len(p) > 1:      # palavra gigante (URL)
                    corte = len(p)
                    while corte > 1 and fonte.size(p[:corte])[0] > largura:
                        corte -= 1
                    linhas.append(p[:corte]); p = p[corte:]
                atual = p
        linhas.append(atual)
    while linhas and not linhas[-1]:
        linhas.pop()
    return linhas


# ---------------------------------------------------------------- HUD sobre a cena
class HUD:
    """Relógio, avisos (toasts) e balão de fala desenhados por cima da cena, na resolução da tela."""

    def __init__(self, fontes):
        self.f = fontes
        self.u = fontes.u
        self._n_msgs = 0
        self._toasts = []            # [texto, tempo_restante]

    def avisos(self, world, dt):
        """Transforma novas mensagens do mundo em avisos que somem sozinhos."""
        msgs = world.messages
        if len(msgs) < self._n_msgs:
            self._n_msgs = 0
        for m in msgs[self._n_msgs:]:
            self._toasts.append([m, 4.0])
        self._n_msgs = len(msgs)
        for t in self._toasts:
            t[1] -= dt
        self._toasts = [t for t in self._toasts if t[1] > 0][-3:]

    def desenhar(self, sup, world, rapido=False, extra=None):
        u = self.u
        m = int(14 * u)
        # relógio
        f_hora, f_peq = self.f(20, "bold"), self.f(12, "semi")
        hora = f_hora.render(world.clock_text(), True, TEXTO)
        ceu = world.sky_kind()
        sub = f_peq.render(ceu + ("  ·  rápido" if rapido else ""), True, SUAVE)
        larg = int(36 * u) + max(hora.get_width(), sub.get_width()) + int(16 * u)
        alt = hora.get_height() + sub.get_height() + int(8 * u)
        r = caixa(sup, (m, m, larg, alt), (18, 20, 30, 200), raio=int(12 * u), borda=(255, 255, 255, 28), sombra=int(4 * u))
        icone_ceu(sup, (r.x + int(20 * u), r.centery), int(7 * u), ceu, world.t)
        sup.blit(hora, (r.x + int(36 * u), r.y + int(4 * u)))
        sup.blit(sub, (r.x + int(36 * u), r.y + int(4 * u) + hora.get_height() - int(2 * u)))
        # linha extra (ex.: ações disponíveis no modo manual)
        if extra:
            self._dica(sup, extra)
        # avisos
        y = sup.get_height() - m - (int(56 * u) if extra else 0)
        f = self.f(13, "semi")
        for txt, resta in reversed(self._toasts):
            a = min(1.0, resta / 0.5, (4.0 - resta) / 0.25 + 0.0001)
            s = f.render(txt, True, TEXTO)
            rr = pygame.Rect(0, 0, s.get_width() + int(28 * u), s.get_height() + int(12 * u))
            rr.midbottom = (sup.get_width() // 2, y - int((1 - min(1, a)) * 8 * u))
            camada = pygame.Surface(rr.size, pygame.SRCALPHA)
            caixa(camada, camada.get_rect(), (18, 20, 30, 215), raio=rr.h // 2, borda=(255, 255, 255, 30))
            pygame.draw.circle(camada, DESTAQUE, (int(12 * u), rr.h // 2), max(2, int(3 * u)))
            camada.blit(s, (int(20 * u), int(6 * u)))
            camada.set_alpha(int(255 * max(0, min(1, a))))
            sup.blit(camada, rr)
            y = rr.y - int(6 * u)

    def _dica(self, sup, itens):
        """itens: lista de (tecla, texto). Barra inferior com teclas."""
        u = self.u
        f, fk = self.f(13, "semi"), self.f(12, "bold")
        x = int(16 * u)
        partes = []
        for k, t in itens:
            partes.append((k, f.render(t, True, TEXTO)))
        larg = sum(fk.size(k)[0] + int(12 * u) + s.get_width() + int(26 * u) for k, s in partes) + int(16 * u)
        alt = int(40 * u)
        r = caixa(sup, (x, sup.get_height() - alt - int(14 * u), larg, alt), (18, 20, 30, 215), raio=int(12 * u),
                  borda=(255, 255, 255, 28), sombra=int(4 * u))
        cx = r.x + int(12 * u)
        for k, s in partes:
            kh = fk.get_height() + int(6 * u)
            kr = tecla(sup, fk, k, (cx, r.centery - kh // 2), u)
            sup.blit(s, (kr.right + int(8 * u), r.centery - s.get_height() // 2))
            cx = kr.right + int(8 * u) + s.get_width() + int(18 * u)

    def balao(self, sup, steve, zoom, txt):
        """Balão de pensamento sobre a cabeça do Steve."""
        if not txt or steve.mode == "sleeping":
            return
        u = self.u
        if txt == "...":
            txt = "." * (1 + int(pygame.time.get_ticks() / 400) % 3)
        s = self.f(14, "semi").render(txt, True, (36, 38, 52))
        w, h = max(s.get_width() + int(22 * u), int(36 * u)), s.get_height() + int(10 * u)
        cx = int(steve.x * zoom)
        base = int((steve.y - 34) * zoom)
        flutua = int(math.sin(pygame.time.get_ticks() / 500) * 2 * u)
        r = pygame.Rect(cx - w // 2, base - h + flutua, w, h)
        r.clamp_ip(sup.get_rect())
        caixa(sup, r, (252, 250, 245), raio=h // 2, sombra=int(4 * u))
        pygame.draw.polygon(sup, (252, 250, 245), [(cx - 6 * u, r.bottom - 1), (cx + 6 * u, r.bottom - 1), (cx, r.bottom + 8 * u)])
        sup.blit(s, s.get_rect(center=r.center))
