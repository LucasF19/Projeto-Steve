"""Assistir o Steve vivendo na casa, decidindo sozinho o que fazer.

Teclas
  ESPAÇO  decidir a próxima atividade agora      T   acelerar / normalizar o tempo
  [  ]    -/+ 1 hora                              F1  mostrar colisões e caminhos
  1 a 9   trocar de aba no painel                 Clique  abrir abas, links e desenhos
  ENTER   conversar com o Steve (aba Conversa)    Roda do mouse  rolar o painel
  F2      alternar o painel entre claro e escuro  (a escolha fica salva)
  ESC     sair da conversa / abrir o menu (continuar, tema, minimizar, fechar o aplicativo)

A janela não tem barra de título nem botões: para sair, use o menu do ESC (ou Alt+F4).
"""
import json
import os
import queue
from datetime import datetime

import pygame

from casa.engine.world import World, Steve, DATA_DIR
from casa.engine.render import Assets, draw_scene, present
from casa.engine import ui
from steve import mercado
from steve.config import ARQUIVO_PREFERENCIAS
from .corpo import Corpo
from .mente import Mente
from .menu import Menu
from .painel import ABAS, Painel, LARGURA as LARGURA_PAINEL, aplicar_tema


def ler_preferencias():
    try:
        return json.loads(ARQUIVO_PREFERENCIAS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def salvar_preferencia(chave, valor):
    prefs = ler_preferencias()
    prefs[chave] = valor
    try:
        ARQUIVO_PREFERENCIAS.parent.mkdir(parents=True, exist_ok=True)
        ARQUIVO_PREFERENCIAS.write_text(json.dumps(prefs, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass

HORA_REAL = 1 / 3600      # o relógio da casa anda junto com o seu
HORA_RAPIDA = 0.2         # um dia inteiro em 2 minutos

MERCADO_DIR = os.path.join(DATA_DIR, "mercado")
ESCURECER, NO_ESCURO = 0.45, 0.35     # transição entre cenários (s): escurece, fica no escuro, clareia
TITULOS_CENA = {"mercado": "Mercadinho do bairro", "casa": "De volta para casa"}


def percepcao(world, onde=lambda: "casa"):
    """Descreve o mundo para o cérebro levar em conta ao decidir (e ao conversar)."""
    def descrever():
        if onde() == "mercado":
            return (
                "O QUE ESTÁ ACONTECENDO AGORA:\n"
                f"    São {world.clock_text()} e lá fora é {world.sky_kind()}.\n"
                "    Você saiu de casa e está no mercadinho do bairro, com uma sacolinha de compras. "
                f"A {mercado.CAIXA}, uma capivara simpática de avental verde, trabalha no caixa."
            )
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

    aplicar_tema(ler_preferencias().get("tema", "claro"))     # claro: mais confortável para ler
    ui.habilitar_dpi()
    pygame.init()
    world = World()
    steve = Steve(world)
    velocidade_normal = steve.speed
    agora = datetime.now()
    world.hour = agora.hour + agora.minute / 60

    W, H = world.scene["size"]["w"], world.scene["size"]["h"]
    tela, zoom, u, largura_painel = ui.configurar_janela(
        W, H, LARGURA_PAINEL, "Steve" + (" (demonstração)" if demo else ""), sem_borda=True)
    largura_casa = W * zoom
    canvas = pygame.Surface((W, H)).convert()
    area_casa = tela.subsurface((0, 0, largura_casa, H * zoom))

    A = Assets()
    relogio = pygame.time.Clock()
    corpo = Corpo(world, steve)
    mundos = {"casa": world, "mercado": World(MERCADO_DIR)}
    mundos["mercado"].hour = world.hour
    transicao = {}                     # {"t", "destino", "trocou"} enquanto troca de cenário

    def trocar_cena(nome):
        transicao.update(t=0.0, destino=nome, trocou=False)
    corpo.trocar_cena = trocar_cena

    indice_produto = {p["id"]: i for i, p in enumerate(mercado.PRODUTOS)}

    def icone_produto(pid):
        i = indice_produto.get(pid)
        return None if i is None else A.frame("mercado/itens.png", i, (10, 10))
    fontes = ui.Fontes(u)
    hud = ui.HUD(fontes)
    painel = Painel(H * zoom, fontes, largura_painel)
    menu = Menu(fontes)
    if hasattr(cerebro, "definir_relogio"):
        cerebro.definir_relogio(lambda: world.hour)     # noite no mundo = mais sono
    ler_necessidades = getattr(cerebro, "necessidades", None)
    ler_interior = getattr(cerebro, "interior", None)          # humor, projeto, gostos
    proxima_leitura = 0.0
    onde = lambda: corpo.cena
    mente = Mente(cerebro, percepcao(world, onde), intervalo=intervalo)
    mente.start()
    debug = False
    perceber = percepcao(world, onde)

    def sair():
        mente.encerrar.set()
        pygame.quit()

    def alternar_tema():
        novo = "escuro" if ui.TEMA == "claro" else "claro"
        aplicar_tema(novo)
        salvar_preferencia("tema", novo)

    def enviar_mensagem():
        msg = painel.enviar()
        if msg:
            contexto = perceber() + (f"\n    Neste momento você está: {corpo.descricao}." if corpo.descricao else "")
            mente.falar(msg, contexto, painel.conversa_recente())

    pygame.key.start_text_input()
    pular_texto = False      # a tecla "8" que abriu a conversa não deve virar texto

    while True:
        dt = min(relogio.tick(60) / 1000.0, 0.1)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:                      # Alt+F4 continua funcionando
                sair()
                return
            if menu.aberto:                                 # com o menu aberto, só ele recebe as teclas
                acao = menu.tratar(ev)
                if acao == "fechar":
                    sair()
                    return
                if acao == "tema":
                    alternar_tema()
                elif acao == "minimizar":
                    menu.fechar()
                    pygame.display.iconify()
                elif acao == "continuar":
                    menu.fechar()
                if not menu.aberto:
                    painel._cursor_mao = None               # o painel volta a cuidar do cursor
                continue
            conversando = painel.aba == "conversa"
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                if conversando:
                    painel.ir_para("agora")
                else:
                    menu.abrir()
                continue
            if ev.type == pygame.TEXTINPUT and pular_texto:
                pular_texto = False
            elif conversando and ev.type == pygame.TEXTINPUT:
                painel.digitar(ev.text)
            elif conversando and ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    enviar_mensagem()
                elif ev.key == pygame.K_BACKSPACE:
                    painel.apagar()
                elif ev.key == pygame.K_v and ev.mod & pygame.KMOD_CTRL:
                    try:
                        painel.digitar(pygame.scrap.get_text() or "")
                    except (pygame.error, AttributeError):
                        pass
            elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                painel.ir_para("conversa")
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_SPACE:
                    mente.agora.set()
                elif ev.key == pygame.K_t:
                    tempo_rapido = not tempo_rapido
                elif ev.key == pygame.K_F1:
                    debug = not debug
                elif ev.key == pygame.K_F2:
                    alternar_tema()
                elif ev.key in (pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
                    passo = 1 if ev.key == pygame.K_RIGHTBRACKET else -1
                    for m in mundos.values():
                        m.hour = (m.hour + passo) % 24
                elif pygame.K_1 <= ev.key <= pygame.K_1 + len(ABAS) - 1:
                    painel.ir_para(ABAS[ev.key - pygame.K_1][0])
                    pular_texto = painel.aba == "conversa"
            elif ev.type == pygame.MOUSEWHEEL:
                painel.rolar(ev.y)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                painel.clicar(ev.pos)
                if painel.pedido_envio:
                    painel.pedido_envio = False
                    enviar_mensagem()

        # o que a mente decidiu desde o último quadro
        while True:
            try:
                ev = mente.eventos.get_nowait()
            except queue.Empty:
                break
            painel.receber(ev)
            if ev["fase"] == "decidiu":
                corpo.iniciar_atividade(ev["decisao"]["tipo"], ao_chegar=mente.chegou.set)
            elif ev["fase"] == "resultado" and ev["decisao"]["tipo"] == "ir_ao_mercado":
                s = ev["saida"]          # o cérebro escolheu: agora o corpo pega, paga e volta para casa
                corpo.fazer_compras(s.get("compras") or [], s.get("total", 0.0), s.get("fala_caixa", ""),
                                    ao_terminar=mente.corpo_livre.set)

        proxima_leitura -= dt
        if ler_necessidades and proxima_leitura <= 0:
            proxima_leitura = 1.0
            try:
                painel.necessidades = ler_necessidades()
                if ler_interior:
                    painel.interior = ler_interior()
            except Exception:
                pass

        if transicao:                   # escurece, troca o cenário no escuro e clareia
            transicao["t"] += dt
            if not transicao["trocou"] and transicao["t"] >= ESCURECER:
                corpo.mudar_mundo(mundos[transicao["destino"]], transicao["destino"])
                transicao["trocou"] = True
            if transicao["t"] >= 2 * ESCURECER + NO_ESCURO:
                transicao.clear()

        for m in mundos.values():       # o relógio anda igual nos dois lugares
            m.update(dt, hour_speed=HORA_RAPIDA if tempo_rapido else HORA_REAL)
        atual = corpo.w
        # o humor aparece no corpo: para baixo ele anda devagar, animado anda mais solto
        humor = painel.humor()
        steve.speed = velocidade_normal * (0.75 if humor <= -20 else 1.2 if humor >= 25 else 1.0)
        steve.update(dt, corpo.update(dt))
        atual.events.clear()

        bloom = draw_scene(canvas, atual, steve, A, debug)
        if debug and corpo.caminho:
            pontos = [(steve.x, steve.y)] + list(corpo.caminho)
            pygame.draw.lines(canvas, (255, 230, 80), False, pontos, 1)
        present(canvas, bloom, area_casa)
        hud.avisos(atual, dt)
        hud.balao(area_casa, steve, zoom, *painel.balao_atual())
        hud.desenhar(area_casa, atual, rapido=tempo_rapido)
        if steve.sacola is not None:
            itens = [mercado.POR_ID[i] for i in steve.sacola if i in mercado.POR_ID]
            hud.sacola(area_casa, [(p["nome"].split(" (")[0], mercado.preco(p["preco"]), icone_produto(p["id"]))
                                   for p in itens], mercado.preco(mercado.total(itens)), corpo.compras_pagas)
        if transicao:
            t = transicao["t"]
            opac = t / ESCURECER if t < ESCURECER else \
                1.0 if t < ESCURECER + NO_ESCURO else 1.0 - (t - ESCURECER - NO_ESCURO) / ESCURECER
            hud.transicao(area_casa, opac, TITULOS_CENA.get(transicao["destino"], ""))
        painel.desenhar(tela, largura_casa, corpo.descricao)
        if menu.aberto:
            menu.desenhar(tela)
        pygame.display.flip()
