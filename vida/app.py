"""Assistir o Steve vivendo na casa, decidindo sozinho o que fazer.

Teclas
  ESPAÇO  decidir a próxima atividade agora      T   acelerar / normalizar o tempo
  [  ]    -/+ 1 hora                              F1  mostrar colisões e caminhos
  1 a 7   trocar de aba no painel                 Clique  abrir abas, links e desenhos
  Roda do mouse  rolar o painel                   ESC sair
"""
import queue
from datetime import datetime

import pygame

from casa.engine.world import World, Steve
from casa.engine.render import Assets, draw_scene, present
from casa.engine import ui
from .corpo import Corpo
from .mente import Mente
from .painel import ABAS, Painel, LARGURA as LARGURA_PAINEL

HORA_REAL = 1 / 3600      # o relógio da casa anda junto com o seu
HORA_RAPIDA = 0.2         # um dia inteiro em 2 minutos


def percepcao(world):
    """Descreve o mundo para o cérebro levar em conta ao decidir."""
    def descrever():
        o = world.objects
        luz = "acesa" if o["light_switch"].state == "on" else "apagada"
        pc = "ligado" if o["desk_computer"].state == "on" else "desligado"
        musica = "tocando um disco" if o["record_player"].state == "on" else "parado"
        cortinas = "fechadas" if o["curtain_left"].state == "closed" else "abertas"
        tela = {"blank": "em branco", "painting": "com uma pintura começada",
                "painted": "com um quadro pronto"}[o["easel"].state]
        return (
            "O QUE ESTÁ ACONTECENDO AGORA:\n"
            f"    São {world.clock_text()} e lá fora é {world.sky_kind()}.\n"
            "    Você está no escritório da sua casa: uma mesa com computador e uma caneca de café, "
            "uma estante de livros, uma cama, uma poltrona, um cavalete de pintura, um toca-discos, "
            "um aquário com peixinhos, uma planta, duas janelas com cortinas, um tapete e luminárias.\n"
            f"    A luz do teto está {luz}, o computador está {pc}, o toca-discos está {musica}, "
            f"as cortinas estão {cortinas} e a tela do cavalete está {tela}.\n"
            "    Leve em conta a hora do dia, como qualquer ser que vive em uma casa."
        )
    return descrever


def main(demo=False, intervalo=20.0, tempo_rapido=False):
    if demo:
        from . import cerebro_demo as cerebro
    else:
        from steve import ciclo as cerebro

    ui.habilitar_dpi()
    pygame.init()
    world = World()
    steve = Steve(world)
    agora = datetime.now()
    world.hour = agora.hour + agora.minute / 60

    W, H = world.scene["size"]["w"], world.scene["size"]["h"]
    tela, zoom, u, largura_painel = ui.configurar_janela(
        W, H, LARGURA_PAINEL, "Steve" + (" (demonstração)" if demo else ""))
    largura_casa = W * zoom
    canvas = pygame.Surface((W, H)).convert()
    area_casa = tela.subsurface((0, 0, largura_casa, H * zoom))

    A = Assets()
    relogio = pygame.time.Clock()
    corpo = Corpo(world, steve)
    fontes = ui.Fontes(u)
    hud = ui.HUD(fontes)
    painel = Painel(H * zoom, fontes, largura_painel)
    if hasattr(cerebro, "definir_relogio"):
        cerebro.definir_relogio(lambda: world.hour)     # noite no mundo = mais sono
    ler_necessidades = getattr(cerebro, "necessidades", None)
    proxima_leitura = 0.0
    mente = Mente(cerebro, percepcao(world), intervalo=intervalo)
    mente.start()
    debug = False

    while True:
        dt = min(relogio.tick(60) / 1000.0, 0.1)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                mente.encerrar.set()
                pygame.quit()
                return
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_SPACE:
                    mente.agora.set()
                elif ev.key == pygame.K_t:
                    tempo_rapido = not tempo_rapido
                elif ev.key == pygame.K_F1:
                    debug = not debug
                elif ev.key == pygame.K_LEFTBRACKET:
                    world.hour = (world.hour - 1) % 24
                elif ev.key == pygame.K_RIGHTBRACKET:
                    world.hour = (world.hour + 1) % 24
                elif pygame.K_1 <= ev.key <= pygame.K_7:
                    painel.ir_para(ABAS[ev.key - pygame.K_1][0])
            elif ev.type == pygame.MOUSEWHEEL:
                painel.rolar(ev.y)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                painel.clicar(ev.pos)

        # o que a mente decidiu desde o último quadro
        while True:
            try:
                ev = mente.eventos.get_nowait()
            except queue.Empty:
                break
            painel.receber(ev)
            if ev["fase"] == "decidiu":
                corpo.iniciar_atividade(ev["decisao"]["tipo"], ao_chegar=mente.chegou.set)

        proxima_leitura -= dt
        if ler_necessidades and proxima_leitura <= 0:
            proxima_leitura = 1.0
            try:
                painel.necessidades = ler_necessidades()
            except Exception:
                pass

        world.update(dt, hour_speed=HORA_RAPIDA if tempo_rapido else HORA_REAL)
        steve.update(dt, corpo.update(dt))
        world.events.clear()

        bloom = draw_scene(canvas, world, steve, A, debug)
        if debug and corpo.caminho:
            pontos = [(steve.x, steve.y)] + list(corpo.caminho)
            pygame.draw.lines(canvas, (255, 230, 80), False, pontos, 1)
        present(canvas, bloom, area_casa)
        hud.avisos(world, dt)
        hud.balao(area_casa, steve, zoom, painel.balao)
        hud.desenhar(area_casa, world, rapido=tempo_rapido)
        painel.desenhar(tela, largura_casa, corpo.descricao)
        pygame.display.flip()
