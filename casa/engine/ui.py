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
# Dois temas para o painel. O claro imita papel (creme, texto grafite, sem branco
# puro nem preto puro) para leituras longas; as cores de destaque são mais
# escuras que no tema escuro, para terem contraste sobre o fundo claro.
# Use definir_tema() para trocar: ele reescreve as constantes abaixo.
TEMAS = {
    "escuro": {
        "FUNDO_A": (16, 18, 26), "FUNDO_B": (11, 12, 18),
        "CARTAO": (24, 27, 38), "CARTAO_2": (30, 34, 47),
        "HOVER": (34, 38, 54), "HOVER_2": (40, 46, 64),
        "BORDA": (44, 49, 66), "BORDA_FORTE": (80, 88, 112),
        "TEXTO": (234, 236, 244), "TEXTO_2": (200, 206, 222),
        "SUAVE": (140, 147, 168), "APAGADO": (92, 98, 118),
        "SOBRE_COR": (20, 24, 36),          # texto escrito em cima de uma cor de destaque
        "DESTAQUE": (255, 196, 99), "ERRO": (255, 120, 110), "OK": (110, 220, 160),
        "LINK": (120, 180, 255),
        "TECLA": ((20, 22, 31), (52, 57, 76), (70, 76, 98)),     # sombra, tampa, borda
        "CORES_ATIVIDADE": {
            "pesquisar": (99, 179, 255), "desenhar": (255, 140, 180), "ler": (255, 196, 99),
            "refletir": (168, 146, 255), "revisitar_memoria": (110, 220, 190), "descansar": (140, 155, 190),
            "dormir": (130, 140, 245), "procurar_livro": (240, 170, 110), "procurar_musica": (120, 214, 140),
            "ir_ao_mercado": (196, 222, 96), "cozinhar": (255, 150, 90),
        },
        "CORES_EXTRA": {"curiosidade": (255, 150, 120), "intencao": (255, 214, 120), "diario": (200, 170, 255),
                        "gosto": (255, 150, 190), "opiniao": (150, 210, 255), "sonho_texto": (190, 196, 255)},
    },
    "claro": {
        "FUNDO_A": (244, 241, 234), "FUNDO_B": (236, 232, 224),
        "CARTAO": (252, 250, 245), "CARTAO_2": (240, 236, 228),
        "HOVER": (246, 241, 231), "HOVER_2": (233, 228, 218),
        "BORDA": (220, 214, 202), "BORDA_FORTE": (178, 170, 156),
        "TEXTO": (40, 42, 50), "TEXTO_2": (64, 67, 78),
        "SUAVE": (98, 101, 113), "APAGADO": (146, 146, 152),
        "SOBRE_COR": (255, 255, 255),
        "DESTAQUE": (168, 102, 0), "ERRO": (190, 50, 42), "OK": (28, 128, 76),
        "LINK": (30, 96, 190),
        "TECLA": ((206, 199, 186), (250, 248, 243), (196, 189, 176)),
        "CORES_ATIVIDADE": {
            "pesquisar": (30, 108, 192), "desenhar": (190, 56, 112), "ler": (168, 102, 0),
            "refletir": (106, 76, 200), "revisitar_memoria": (14, 128, 106), "descansar": (82, 96, 132),
            "dormir": (70, 80, 190), "procurar_livro": (176, 92, 22), "procurar_musica": (30, 132, 64),
            "ir_ao_mercado": (104, 124, 8), "cozinhar": (200, 82, 30),
        },
        "CORES_EXTRA": {"curiosidade": (196, 84, 50), "intencao": (156, 104, 0), "diario": (124, 84, 190),
                        "gosto": (186, 60, 110), "opiniao": (36, 110, 170), "sonho_texto": (70, 80, 170)},
    },
}
TEMA = "escuro"


def definir_tema(nome):
    """Troca as cores do painel ("claro" ou "escuro"). Quem importou as constantes
    com "from ui import ..." precisa reler (ver vida/painel.py: aplicar_tema)."""
    global TEMA
    TEMA = nome if nome in TEMAS else "escuro"
    globals().update(TEMAS[TEMA])


def misturar(a, b, t):
    """Cor entre a (t=0) e b (t=1)."""
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def tingir(cor, t, base=None):
    """Um toque da cor sobre o fundo do cartão (fundos de etiquetas, bordas, hover).
    Funciona nos dois temas: no escuro escurece a cor, no claro a clareia."""
    return misturar(base or CARTAO, cor, t)


definir_tema(TEMA)

# HUD por cima da cena (relógio, avisos, teclas): sempre escuro e translúcido,
# porque fica em cima da pixel art, que tem todo tipo de cor.
HUD_FUNDO = (18, 20, 30)
HUD_TEXTO = (234, 236, 244)
HUD_SUAVE = (160, 166, 186)
HUD_DESTAQUE = (255, 196, 99)
HUD_TECLA = TEMAS["escuro"]["TECLA"]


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


def area_util(dw, dh):
    """Parte da tela que não é barra de tarefas: (x, y, largura, altura)."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            r = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0):   # SPI_GETWORKAREA
                return r.left, r.top, r.right - r.left, r.bottom - r.top
        except Exception:
            pass
    return 0, 0, dw, dh - 60


def configurar_janela(W, H, largura_painel_base=0, titulo="Steve", sem_borda=False):
    """Cria a janela. Devolve (tela, zoom_da_cena, u, largura_painel).

    zoom_da_cena é inteiro (pixel art nítida); u é o fator para textos/painel.
    sem_borda=True: sem barra de título nem botões de minimizar/maximizar/fechar
    (a janela fica centralizada; para sair, o programa precisa de um menu próprio)."""
    u = escala_ui()
    painel = int(largura_painel_base * u)
    try:
        dw, dh = pygame.display.get_desktop_sizes()[0]
    except Exception:
        info = pygame.display.Info(); dw, dh = info.current_w, info.current_h
    if sem_borda:
        ax, ay, aw, ah = area_util(dw, dh)
        zoom = max(2, min((aw - painel - int(24 * u)) // W, (ah - int(16 * u)) // H))
        largura, altura = W * zoom + painel, H * zoom
        # sem barra de título não dá para arrastar: centraliza na área livre (fora da barra de tarefas)
        os.environ["SDL_VIDEO_WINDOW_POS"] = f"{ax + max(0, (aw - largura) // 2)},{ay + max(0, (ah - altura) // 2)}"
        tela = pygame.display.set_mode((largura, altura), pygame.NOFRAME)
    else:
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


def tecla(sup, fonte, txt, pos, u=1.0, cores=None, cor_texto=None):
    """Desenha uma tecla (keycap). cores=(sombra, tampa, borda); padrão: as do tema. Devolve o retângulo."""
    sombra, tampa, borda = cores or TECLA
    s = fonte.render(txt, True, cor_texto or TEXTO)
    r = pygame.Rect(pos, (max(s.get_width() + int(12 * u), int(22 * u)), s.get_height() + int(6 * u)))
    pygame.draw.rect(sup, sombra, r.move(0, max(1, int(2 * u))), border_radius=int(5 * u))
    pygame.draw.rect(sup, tampa, r, border_radius=int(5 * u))
    pygame.draw.rect(sup, borda, r, 1, border_radius=int(5 * u))
    sup.blit(s, s.get_rect(center=r.center))
    return r


def icone_ceu(sup, centro, raio, tipo, t=0.0, fundo=HUD_FUNDO):
    """Sol, sol se pondo ou lua (vetorial, nítido em qualquer tamanho). fundo: cor atrás do ícone."""
    cx, cy = centro
    if tipo == "noite":
        pygame.draw.circle(sup, (236, 230, 200), centro, raio)
        pygame.draw.circle(sup, fundo, (cx + raio // 2, cy - raio // 3), int(raio * 0.85))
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
        pygame.draw.rect(sup, fundo, (cx - raio * 2, cy + raio // 3, raio * 4, raio * 2))
        pygame.draw.line(sup, cor, (cx - raio * 1.6, cy + raio // 3), (cx + raio * 1.6, cy + raio // 3), max(1, raio // 4))


def icone_cena(sup, nome, centro, r, cor, fundo):
    """Ícones vetoriais dos cenários: casa (sala), frigideira (cozinha) e carrinho (mercadinho)."""
    cx, cy = centro
    p = lambda dx, dy: (cx + dx * r, cy + dy * r)
    lw = max(1, round(r * 0.16))
    if nome == "casa":
        pygame.draw.polygon(sup, cor, [p(-1.0, -0.05), p(0, -0.95), p(1.0, -0.05)])
        pygame.draw.rect(sup, cor, pygame.Rect(p(-0.7, -0.2), (r * 1.4, r * 1.05)))
        pygame.draw.rect(sup, fundo, pygame.Rect(p(-0.18, 0.3), (r * 0.36, r * 0.55)))
        pygame.draw.rect(sup, cor, pygame.Rect(p(0.45, -0.85), (r * 0.22, r * 0.45)))     # chaminé
    elif nome == "cozinha":
        pygame.draw.line(sup, cor, p(0.3, -0.25), p(1.0, -0.9), max(2, round(r * 0.26)))  # cabo
        pygame.draw.circle(sup, cor, p(-0.2, 0.2), r * 0.72)
        pygame.draw.circle(sup, fundo, p(-0.2, 0.2), r * 0.5)
        pygame.draw.circle(sup, (250, 248, 240), p(-0.25, 0.25), r * 0.36)                # ovo
        pygame.draw.circle(sup, (255, 196, 70), p(-0.2, 0.2), r * 0.17)
    else:
        cesto = [p(-0.8, -0.45), p(0.9, -0.45), p(0.62, 0.3), p(-0.58, 0.3)]
        pygame.draw.line(sup, cor, p(-0.8, -0.45), p(-1.05, -0.85), lw + 1)              # alça
        pygame.draw.polygon(sup, cor, cesto)
        for t in (-0.3, 0.2):
            pygame.draw.line(sup, fundo, p(t, -0.35), p(t * 0.9, 0.2), lw)
        pygame.draw.line(sup, fundo, p(-0.6, -0.08), p(0.72, -0.08), lw)
        for dx in (-0.4, 0.45):
            pygame.draw.circle(sup, cor, p(dx, 0.68), max(2, r * 0.17))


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
        self._vistos = {}            # id(mundo) -> quantas mensagens dele já viraram aviso
        self._toasts = []            # [texto, tempo_restante]

    def avisos(self, world, dt):
        """Transforma novas mensagens do mundo em avisos que somem sozinhos.
        Conta pelo total já dito (world.n_messages): a lista guarda só as 20 últimas."""
        msgs = world.messages
        total = getattr(world, "n_messages", len(msgs))
        novos = min(len(msgs), max(0, total - self._vistos.get(id(world), 0)))
        for m in msgs[len(msgs) - novos:]:
            self._toasts.append([m, 4.0])
        self._vistos[id(world)] = total
        for t in self._toasts:
            t[1] -= dt
        self._toasts = [t for t in self._toasts if t[1] > 0][-3:]

    def desenhar(self, sup, world, rapido=False, extra=None):
        u = self.u
        m = int(14 * u)
        # relógio
        f_hora, f_peq = self.f(20, "bold"), self.f(12, "semi")
        hora = f_hora.render(world.clock_text(), True, HUD_TEXTO)
        ceu = world.sky_kind()
        sub = f_peq.render(ceu + ("  ·  rápido" if rapido else ""), True, HUD_SUAVE)
        larg = int(36 * u) + max(hora.get_width(), sub.get_width()) + int(16 * u)
        alt = hora.get_height() + sub.get_height() + int(8 * u)
        r = caixa(sup, (m, m, larg, alt), (*HUD_FUNDO, 200), raio=int(12 * u), borda=(255, 255, 255, 28), sombra=int(4 * u))
        self._areas_hud = [pygame.Rect(r)]          # o balão do Steve desvia daqui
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
            s = f.render(txt, True, HUD_TEXTO)
            rr = pygame.Rect(0, 0, s.get_width() + int(28 * u), s.get_height() + int(12 * u))
            rr.midbottom = (sup.get_width() // 2, y - int((1 - min(1, a)) * 8 * u))
            camada = pygame.Surface(rr.size, pygame.SRCALPHA)
            caixa(camada, camada.get_rect(), (*HUD_FUNDO, 215), raio=rr.h // 2, borda=(255, 255, 255, 30))
            pygame.draw.circle(camada, HUD_DESTAQUE, (int(12 * u), rr.h // 2), max(2, int(3 * u)))
            camada.blit(s, (int(20 * u), int(6 * u)))
            camada.set_alpha(int(255 * max(0, min(1, a))))
            sup.blit(camada, rr)
            y = rr.y - int(6 * u)
        return r.bottom                     # onde termina o relógio (para empilhar algo embaixo)

    def seletor_cenas(self, sup, cenas, vista, steve_em, y, dicas=None, rodape=""):
        """Ícones abaixo do relógio, um por cenário (sala, cozinha, mercadinho): clique para ver o lugar.
        vista: o cenário na tela; steve_em: onde o Steve está (ganha uma bolinha verde).
        dicas: {nome: texto} mostrado ao passar o mouse; rodape: linha fixa embaixo (ex.: onde o Steve está).
        Devolve [(Rect clicável na tela, nome)]."""
        u = self.u
        m = int(14 * u)
        lado, folga = int(34 * u), int(5 * u)
        caixa_r = pygame.Rect(m, y + int(8 * u), folga + len(cenas) * (lado + folga), lado + folga * 2)
        caixa(sup, caixa_r, (*HUD_FUNDO, 200), raio=int(12 * u), borda=(255, 255, 255, 28), sombra=int(4 * u))
        self._areas_hud = getattr(self, "_areas_hud", []) + [caixa_r]
        mouse = pygame.mouse.get_pos()
        alvos, sobre = [], None
        for i, (nome, _titulo) in enumerate(cenas):
            r = pygame.Rect(caixa_r.x + folga + i * (lado + folga), caixa_r.y + folga, lado, lado)
            em_cima = r.collidepoint(mouse)
            sobre = nome if em_cima else sobre
            if nome == vista:
                fundo = HUD_DESTAQUE
                cor = HUD_FUNDO
            else:
                fundo = (58, 63, 84) if em_cima else (34, 37, 52)
                cor = HUD_TEXTO if em_cima else HUD_SUAVE
            pygame.draw.rect(sup, fundo, r, border_radius=int(9 * u))
            icone_cena(sup, nome, (r.centerx, r.centery + int(1 * u)), int(10 * u), cor, fundo)
            if nome == steve_em:                       # o Steve está aqui
                c = (r.right - int(5 * u), r.y + int(5 * u))
                pygame.draw.circle(sup, HUD_FUNDO, c, int(5 * u))
                pygame.draw.circle(sup, (110, 220, 160), c, int(3.5 * u))
            alvos.append((r, nome))
        txt = (dicas or {}).get(sobre) if sobre else rodape
        if txt:
            t = self.f(11, "semi").render(txt, True, HUD_TEXTO)
            fundo = pygame.Rect(caixa_r.x, caixa_r.bottom + int(6 * u), t.get_width() + int(20 * u),
                                t.get_height() + int(8 * u))
            caixa(sup, fundo, (*HUD_FUNDO, 215), raio=fundo.h // 2)
            sup.blit(t, (fundo.x + int(10 * u), fundo.y + int(4 * u)))
            self._areas_hud.append(fundo)
        return alvos

    def _desviar_hud(self, r, limite, cx, y_abaixo, folga_ponta):
        """Tira o balão de cima do relógio e dos ícones: primeiro tenta o lado direito deles
        (se a ponta ainda alcança o Steve); senão, põe o balão embaixo do Steve.
        Devolve (rect, embaixo)."""
        u = self.u
        for area in getattr(self, "_areas_hud", []):
            if not r.colliderect(area.inflate(int(6 * u), int(6 * u))):
                continue
            ao_lado = r.copy()
            ao_lado.left = area.right + int(8 * u)
            if ao_lado.right <= limite.right and ao_lado.left <= cx - folga_ponta and \
                    not any(ao_lado.colliderect(a) for a in self._areas_hud):
                r = ao_lado
                continue
            embaixo = r.copy()
            embaixo.top = y_abaixo
            embaixo.clamp_ip(limite)
            return embaixo, True
        return r, False

    def sacola(self, sup, itens, total="", pago=False):
        """Cartão "Sacolinha" no canto de cima, à direita: o que o Steve já pegou no mercado.
        itens: [(nome, preço em texto, ícone pygame ou None)]."""
        u = self.u
        m = int(14 * u)
        f_t, f, f_peq = self.f(13, "bold"), self.f(12, "semi"), self.f(11, "semi")
        lado, passo = int(20 * u), int(25 * u)
        mostrar = itens[-7:]
        larg = int(200 * u)
        alt = int(40 * u) + max(1, len(mostrar)) * passo + (int(30 * u) if itens else 0)
        r = caixa(sup, (sup.get_width() - m - larg, m, larg, alt), (*HUD_FUNDO, 205), raio=int(12 * u),
                  borda=(255, 255, 255, 28), sombra=int(4 * u))
        pad = int(12 * u)
        texto(sup, f_t, "Sacolinha", HUD_TEXTO, (r.x + pad, r.y + int(10 * u)))
        n = len(itens)
        texto(sup, f_peq, f"{n} {'item' if n == 1 else 'itens'}" if n else "", HUD_SUAVE,
              (r.right - pad, r.y + int(12 * u)), "topright")
        y = r.y + int(36 * u)
        if not itens:
            texto(sup, f, "vazia, por enquanto", HUD_SUAVE, (r.x + pad, y + int(4 * u)))
        for nome, preco, ic in mostrar:
            if ic is not None:
                sup.blit(pygame.transform.scale(ic, (lado, lado)), (r.x + pad, y + (passo - lado) // 2))
            nx = r.x + pad + lado + int(8 * u)
            pr = f_peq.render(preco, True, HUD_SUAVE)
            nome_s = f.render(nome, True, HUD_TEXTO)
            limite = r.right - pad - pr.get_width() - int(8 * u) - nx
            if nome_s.get_width() > limite:
                nome_s = nome_s.subsurface((0, 0, max(1, limite), nome_s.get_height()))
            sup.blit(nome_s, (nx, y + (passo - nome_s.get_height()) // 2))
            sup.blit(pr, (r.right - pad - pr.get_width(), y + (passo - pr.get_height()) // 2))
            y += passo
        if itens:
            pygame.draw.line(sup, (64, 68, 86), (r.x + pad, y + int(4 * u)), (r.right - pad, y + int(4 * u)))
            texto(sup, f, "Pago" if pago else "Total", HUD_DESTAQUE if pago else HUD_SUAVE,
                  (r.x + pad, y + int(9 * u)))
            texto(sup, f_t, total, HUD_DESTAQUE if pago else HUD_TEXTO, (r.right - pad, y + int(8 * u)), "topright")

    def transicao(self, sup, opacidade, titulo=""):
        """Tela escurecendo/clareando ao trocar de cenário, com o nome do lugar no meio."""
        if opacidade <= 0:
            return
        veu = pygame.Surface(sup.get_size(), pygame.SRCALPHA)
        veu.fill((10, 12, 20, int(255 * min(1.0, opacidade))))
        sup.blit(veu, (0, 0))
        if titulo and opacidade > 0.6:
            s = self.f(22, "bold").render(titulo, True, HUD_TEXTO)
            s.set_alpha(int(255 * min(1.0, (opacidade - 0.6) / 0.4)))
            sup.blit(s, s.get_rect(center=(sup.get_width() // 2, sup.get_height() // 2)))

    def _dica(self, sup, itens):
        """itens: lista de (tecla, texto). Barra inferior com teclas."""
        u = self.u
        f, fk = self.f(13, "semi"), self.f(12, "bold")
        x = int(16 * u)
        partes = []
        for k, t in itens:
            partes.append((k, f.render(t, True, HUD_TEXTO)))
        larg = sum(fk.size(k)[0] + int(12 * u) + s.get_width() + int(26 * u) for k, s in partes) + int(16 * u)
        alt = int(40 * u)
        r = caixa(sup, (x, sup.get_height() - alt - int(14 * u), larg, alt), (*HUD_FUNDO, 215), raio=int(12 * u),
                  borda=(255, 255, 255, 28), sombra=int(4 * u))
        cx = r.x + int(12 * u)
        for k, s in partes:
            kh = fk.get_height() + int(6 * u)
            kr = tecla(sup, fk, k, (cx, r.centery - kh // 2), u, HUD_TECLA, HUD_TEXTO)
            sup.blit(s, (kr.right + int(8 * u), r.centery - s.get_height() // 2))
            cx = kr.right + int(8 * u) + s.get_width() + int(18 * u)

    def balao(self, sup, steve, zoom, txt, destaque=False):
        """Balão de pensamento sobre a cabeça do Steve.
        destaque=True: balão grande de fala (ele puxou assunto com a pessoa)."""
        if not txt or steve.mode == "sleeping":
            return
        if destaque:
            return self._balao_fala(sup, steve, zoom, txt)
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
        r, embaixo = self._desviar_hud(r, sup.get_rect(), cx, int((steve.y + 6) * zoom) + int(10 * u), int(8 * u))
        caixa(sup, r, (252, 250, 245), raio=h // 2, sombra=int(4 * u))
        if embaixo:
            pygame.draw.polygon(sup, (252, 250, 245), [(cx - 6 * u, r.top + 1), (cx + 6 * u, r.top + 1), (cx, r.top - 8 * u)])
        else:
            pygame.draw.polygon(sup, (252, 250, 245), [(cx - 6 * u, r.bottom - 1), (cx + 6 * u, r.bottom - 1), (cx, r.bottom + 8 * u)])
        sup.blit(s, s.get_rect(center=r.center))

    def _balao_fala(self, sup, steve, zoom, txt):
        """Balão de fala com o texto inteiro (até 4 linhas) e a dica para responder."""
        u = self.u
        f, f_dica = self.f(14, "semi"), self.f(11, "semi")
        azul = (70, 130, 220)
        larg_max = int(260 * u)
        linhas = quebrar(txt, f, larg_max)
        if len(linhas) > 4:
            linhas = linhas[:4]
            linhas[-1] = linhas[-1].rstrip(" ,.;") + "…"
        dica = f_dica.render("Enter para responder", True, (120, 126, 150))
        pad = int(12 * u)
        w = max(max(f.size(ln)[0] for ln in linhas), dica.get_width()) + pad * 2
        h = f.get_linesize() * len(linhas) + int(4 * u) + dica.get_height() + pad * 2 - int(4 * u)
        cx = int(steve.x * zoom)
        base = int((steve.y - 34) * zoom)
        salto = abs(math.sin(pygame.time.get_ticks() / 260)) * 3 * u           # pulinho para chamar atenção
        r = pygame.Rect(cx - w // 2, base - h - int(salto), w, h)
        limite = sup.get_rect().inflate(-int(8 * u), -int(8 * u))
        r.clamp_ip(limite)
        r, embaixo = self._desviar_hud(r, limite, cx, int((steve.y + 6) * zoom) + int(12 * u), int(14 * u))
        ponta = max(r.x + int(14 * u), min(r.right - int(14 * u), cx))
        caixa(sup, r, (252, 250, 245), raio=int(14 * u), borda=azul, larg_borda=max(2, int(2 * u)), sombra=int(5 * u))
        borda_y, sentido = (r.top, -1) if embaixo else (r.bottom, 1)      # a ponta aponta para o Steve
        pygame.draw.polygon(sup, (252, 250, 245), [(ponta - 7 * u, borda_y - 2 * sentido), (ponta + 7 * u, borda_y - 2 * sentido),
                                                   (ponta, borda_y + 10 * u * sentido)])
        pygame.draw.lines(sup, azul, False, [(ponta - 7 * u, borda_y - sentido), (ponta, borda_y + 10 * u * sentido),
                                             (ponta + 7 * u, borda_y - sentido)], max(2, int(2 * u)))
        yy = r.y + pad - int(2 * u)
        for ln in linhas:
            sup.blit(f.render(ln, True, (36, 38, 52)), (r.x + pad, yy))
            yy += f.get_linesize()
        sup.blit(dica, (r.x + pad, yy + int(4 * u)))
