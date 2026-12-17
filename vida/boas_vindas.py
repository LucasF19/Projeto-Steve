"""A pergunta "como você se chama?": aparece na primeira vez que o app abre (e pelo menu do ESC)."""
import pygame

from casa.engine import ui
from steve.pessoa import TAMANHO_MAX, limpar_nome


def perguntar_nome(tela, fontes, atual="", primeira=True):
    """Mostra a pergunta por cima do que já está na tela e espera a resposta.
    Devolve o nome, "" (preferiu não dizer), None (cancelou a troca) ou False (fechou o aplicativo)."""
    fundo = tela.copy()
    veu = pygame.Surface(fundo.get_size(), pygame.SRCALPHA)
    veu.fill((8, 10, 16, 150))
    fundo.blit(veu, (0, 0))

    texto, u, f = atual, fontes.u, fontes
    relogio = pygame.time.Clock()
    desistir = "" if primeira else None
    pygame.key.start_text_input()
    pygame.key.set_repeat(400, 35)          # segurar o Backspace apaga o nome todo

    while True:
        botoes = _desenhar(tela, fundo, f, u, texto, primeira)
        pygame.display.flip()
        relogio.tick(60)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return False
            confirmar = False
            if ev.type == pygame.TEXTINPUT:
                texto = (texto + ev.text)[:TAMANHO_MAX]
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_BACKSPACE:
                    texto = texto[:-1]
                elif ev.key == pygame.K_ESCAPE:
                    return desistir
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    confirmar = True
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if botoes["desistir"].collidepoint(ev.pos):
                    return desistir
                confirmar = botoes["confirmar"].collidepoint(ev.pos)
            if confirmar and limpar_nome(texto):
                return limpar_nome(texto)


def _desenhar(tela, fundo, f, u, texto, primeira):
    tela.blit(fundo, (0, 0))
    W, H = tela.get_size()
    pad = int(24 * u)
    cartao = pygame.Rect(0, 0, int(400 * u), int(232 * u))
    cartao.center = (W // 2, H // 2)
    ui.caixa(tela, cartao, ui.CARTAO, raio=int(18 * u), borda=ui.BORDA, sombra=int(8 * u))
    x, larg = cartao.x + pad, cartao.w - pad * 2

    ui.texto(tela, f(22, "bold"), "Oi! Eu sou o Steve." if primeira else "Mudar seu nome", ui.TEXTO,
             (x, cartao.y + int(20 * u)))
    ui.texto(tela, f(14), "Como você se chama?" if primeira else "Como o Steve deve te chamar?", ui.SUAVE,
             (x, cartao.y + int(54 * u)))

    # caixa de texto
    fonte = f(16)
    campo = pygame.Rect(x, cartao.y + int(88 * u), larg, int(46 * u))
    ui.caixa(tela, campo, ui.CARTAO_2, raio=int(12 * u), borda=ui.LINK)
    visivel = texto
    while visivel and fonte.size(visivel)[0] > campo.w - int(32 * u):      # mostra o fim do texto
        visivel = visivel[1:]
    s = fonte.render(visivel or "Seu nome", True, ui.TEXTO if texto else ui.APAGADO)
    tela.blit(s, (campo.x + int(14 * u), campo.centery - s.get_height() // 2))
    if pygame.time.get_ticks() // 500 % 2 == 0:                            # cursor piscando
        cx = campo.x + int(15 * u) + (s.get_width() if texto else 0)
        pygame.draw.line(tela, ui.TEXTO, (cx, campo.centery - int(10 * u)), (cx, campo.centery + int(10 * u)),
                         max(1, int(2 * u)))

    # botões
    pode = bool(limpar_nome(texto))
    mouse = pygame.mouse.get_pos()
    y, alt, gap = cartao.y + int(150 * u), int(42 * u), int(8 * u)
    meio = (larg - gap) // 2
    desistir = pygame.Rect(x, y, meio, alt)
    confirmar = pygame.Rect(x + meio + gap, y, meio, alt)
    ui.caixa(tela, desistir, ui.HOVER_2 if desistir.collidepoint(mouse) else ui.CARTAO_2, raio=int(12 * u),
             borda=ui.BORDA)
    ui.texto(tela, f(14, "semi"), "Prefiro não dizer" if primeira else "Cancelar", ui.SUAVE, desistir.center, "center")
    ui.caixa(tela, confirmar, ui.tingir(ui.LINK, (0.3 if confirmar.collidepoint(mouse) else 0.18)) if pode
             else ui.CARTAO_2, raio=int(12 * u), borda=ui.LINK if pode else ui.BORDA)
    ui.texto(tela, f(14, "semi"), "Continuar" if primeira else "Salvar", ui.LINK if pode else ui.APAGADO,
             confirmar.center, "center")
    dica = "Dá para mudar depois no menu do Esc" if primeira else "Enter salvar  ·  Esc cancelar"
    ui.texto(tela, f(11), dica, ui.APAGADO, (cartao.centerx, cartao.bottom - int(19 * u)), "center")

    em_cima = desistir.collidepoint(mouse) or (pode and confirmar.collidepoint(mouse))
    try:
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if em_cima else pygame.SYSTEM_CURSOR_ARROW)
    except pygame.error:
        pass
    return {"desistir": desistir, "confirmar": confirmar}
