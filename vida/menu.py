"""Menu de pausa (ESC): a janela não tem barra de título, então é por aqui que se sai.

Opções: continuar, alternar o tema do painel, minimizar a janela e fechar o aplicativo.
Teclado: setas para escolher, Enter para confirmar, ESC para voltar. Também funciona com o mouse.
O Steve continua vivendo enquanto o menu está aberto.
"""
import pygame

from casa.engine import ui


class Menu:
    def __init__(self, fontes):
        self.f = fontes
        self.u = fontes.u
        self.aberto = False
        self.indice = 0
        self._botoes = []           # [(rect, ação)] do último quadro desenhado
        self._mouse = (-1, -1)

    def opcoes(self):
        """(rótulo, dica, ação). O rótulo do tema mostra para qual tema vai trocar."""
        outro = "escuro" if ui.TEMA == "claro" else "claro"
        return [
            ("Continuar", "voltar para a casa", "continuar"),
            (f"Painel {outro}", "trocar as cores do painel (F2)", "tema"),
            ("Minimizar", "esconder a janela na barra de tarefas", "minimizar"),
            ("Fechar o Steve", "sair do aplicativo", "fechar"),
        ]

    def abrir(self):
        self.aberto, self.indice = True, 0

    def fechar(self):
        self.aberto = False

    def tratar(self, ev):
        """Recebe um evento do pygame enquanto o menu está aberto. Devolve a ação escolhida ou None."""
        n = len(self.opcoes())
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                return "continuar"
            if ev.key in (pygame.K_UP, pygame.K_w):
                self.indice = (self.indice - 1) % n
            elif ev.key in (pygame.K_DOWN, pygame.K_s, pygame.K_TAB):
                self.indice = (self.indice + 1) % n
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.opcoes()[self.indice][2]
        elif ev.type == pygame.MOUSEMOTION:
            for i, (r, _) in enumerate(self._botoes):
                if r.collidepoint(ev.pos):
                    self.indice = i
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for r, acao in self._botoes:
                if r.collidepoint(ev.pos):
                    return acao
        return None

    def desenhar(self, tela):
        u, f = self.u, self.f
        W, H = tela.get_size()
        # escurece tudo atrás
        veu = pygame.Surface((W, H), pygame.SRCALPHA)
        veu.fill((8, 10, 16, 150))
        tela.blit(veu, (0, 0))

        opcoes = self.opcoes()
        larg = int(340 * u)
        alt_botao, gap = int(54 * u), int(8 * u)
        topo = int(74 * u)
        alt = topo + len(opcoes) * (alt_botao + gap) + int(40 * u)
        cartao = pygame.Rect(0, 0, larg, alt)
        cartao.center = (W // 2, H // 2)
        ui.caixa(tela, cartao, ui.CARTAO, raio=int(18 * u), borda=ui.BORDA, sombra=int(8 * u))

        ui.texto(tela, f(22, "bold"), "Pausa", ui.TEXTO, (cartao.x + int(24 * u), cartao.y + int(20 * u)))
        ui.texto(tela, f(12), "O Steve continua vivendo enquanto você escolhe.", ui.SUAVE,
                 (cartao.x + int(24 * u), cartao.y + int(50 * u)))

        self._botoes = []
        y = cartao.y + topo
        for i, (rotulo, dica, acao) in enumerate(opcoes):
            r = pygame.Rect(cartao.x + int(16 * u), y, larg - int(32 * u), alt_botao)
            sel = i == self.indice
            perigo = acao == "fechar"
            cor = ui.ERRO if perigo else ui.DESTAQUE
            ui.caixa(tela, r, ui.tingir(cor, 0.14) if sel else ui.CARTAO_2, raio=int(12 * u),
                     borda=cor if sel else ui.BORDA)
            ui.texto(tela, f(15, "semi"), rotulo, cor if (sel and perigo) else ui.TEXTO,
                     (r.x + int(16 * u), r.y + int(8 * u)))
            ui.texto(tela, f(12), dica, ui.SUAVE, (r.x + int(16 * u), r.y + int(30 * u)))
            if sel:
                ui.texto(tela, f(15, "bold"), "›", cor, (r.right - int(18 * u), r.centery), "center")
            self._botoes.append((r, acao))
            y += alt_botao + gap

        dica = "↑ ↓ escolher  ·  Enter confirmar  ·  Esc voltar"
        ui.texto(tela, f(11), dica, ui.APAGADO, (cartao.centerx, cartao.bottom - int(20 * u)), "center")

        em_cima = any(r.collidepoint(pygame.mouse.get_pos()) for r, _ in self._botoes)
        try:
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if em_cima else pygame.SYSTEM_CURSOR_ARROW)
        except pygame.error:
            pass
