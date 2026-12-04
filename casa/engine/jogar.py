"""Casa do Steve - modo manual (você controla o Steve pelo teclado).

Executar (na raiz do projeto):  python -m casa.engine.jogar

Controles
  Setas / WASD  andar            E  ação principal do objeto próximo (ou levantar, se sentado)
  1 / 2 / 3     escolher a ação  T  liga/desliga passagem automática do tempo
  [  ]          -/+ 1 hora       F1 mostra colisões/hitboxes   ESC sair
"""
import pygame

from .world import World, Steve
from .render import Assets, draw_scene, present
from . import ui


def main():
    ui.habilitar_dpi()
    pygame.init()
    world = World(); steve = Steve(world)
    W, H = world.scene['size']['w'], world.scene['size']['h']
    screen, zoom, u, _ = ui.configurar_janela(W, H, 0, 'Casa do Steve - escritório')
    canvas = pygame.Surface((W, H)).convert()
    hud = ui.HUD(ui.Fontes(u))
    A = Assets(); clock = pygame.time.Clock()
    auto_time, debug = False, False

    while True:
        dt = clock.tick(60) / 1000.0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                pygame.quit(); return
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_t: auto_time = not auto_time
                elif ev.key == pygame.K_F1: debug = not debug
                elif ev.key == pygame.K_LEFTBRACKET: world.hour = (world.hour - 1) % 24
                elif ev.key == pygame.K_RIGHTBRACKET: world.hour = (world.hour + 1) % 24
                elif ev.key in (pygame.K_e, pygame.K_1, pygame.K_2, pygame.K_3):
                    if steve.mode == 'sitting':
                        steve.stand_up()
                    else:
                        idx = {pygame.K_e: 0, pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2}[ev.key]
                        obj = world.nearest_interactable(steve)
                        if obj:
                            acts = world.available_actions(obj)
                            if idx < len(acts):
                                steve.interact(acts[idx]['name'])
        k = pygame.key.get_pressed()
        mv = (int(k[pygame.K_RIGHT] or k[pygame.K_d]) - int(k[pygame.K_LEFT] or k[pygame.K_a]),
              int(k[pygame.K_DOWN] or k[pygame.K_s]) - int(k[pygame.K_UP] or k[pygame.K_w]))
        world.update(dt, hour_speed=0.2 if auto_time else 0.0)
        steve.update(dt, mv)
        world.events.clear()

        bloom = draw_scene(canvas, world, steve, A, debug)
        present(canvas, bloom, screen)
        # HUD (desenhado na resolução da janela, nítido)
        obj = world.nearest_interactable(steve) if steve.mode == 'free' else None
        dicas = None
        if steve.mode == 'sitting':
            dicas = [('E', 'levantar')]
        elif obj:
            acts = world.available_actions(obj)[:3]
            dicas = [(str(i + 1), a['label']) for i, a in enumerate(acts)]
        hud.avisos(world, dt)
        hud.desenhar(screen, world, rapido=auto_time, extra=dicas)
        pygame.display.flip()


if __name__ == '__main__':
    main()
