"""Assistir o Steve vivendo na casa, decidindo sozinho o que fazer.

Teclas
  ESPAÇO  decidir a próxima atividade agora      T   acelerar / normalizar o tempo
  [  ]    -/+ 1 hora                              F1  mostrar colisões e caminhos
  1 a 9   trocar de aba no painel                 Clique  abrir abas, links e desenhos
  ENTER   conversar com o Steve (aba Conversa)    Roda do mouse  rolar o painel
  F2      alternar o painel entre claro e escuro  (a escolha fica salva)
  ESC     sair da conversa / abrir o menu (continuar, tema, seu nome, minimizar, fechar o aplicativo)

Para ver outro lugar, clique nos ícones embaixo do relógio (sala, cozinha e mercadinho): a bolinha verde
marca onde o Steve está, e clicar nesse ícone volta a acompanhá-lo.

A janela não tem barra de título nem botões: para sair, use o menu do ESC (ou Alt+F4).
"""
import os
import queue
from datetime import datetime

import pygame

from casa.engine.world import World, Steve, DATA_DIR
from casa.engine.render import Assets, draw_scene, present
from casa.engine import ui
from steve import mercado, pessoa
from steve.pessoa import ler_preferencias, salvar_preferencia
from .boas_vindas import perguntar_nome
from . import acervo
from .corpo import Corpo
from .historia import Historia
from .acontecimentos import Acontecimentos
from .mente import Mente
from .menu import Menu
from .painel import ABAS, Painel, LARGURA as LARGURA_PAINEL, aplicar_tema


HORA_REAL = 1 / 3600      # o relógio da casa anda junto com o seu
HORA_RAPIDA = 0.2         # um dia inteiro em 2 minutos

MERCADO_DIR = os.path.join(DATA_DIR, "mercado")
COZINHA_DIR = os.path.join(DATA_DIR, "cozinha")
# transição entre cenários (s): escurece, fica no escuro, clareia. Entre a sala e a cozinha é mais rápida.
ESCURECER, NO_ESCURO = 0.45, 0.35
ESCURECER_PERTO, NO_ESCURO_PERTO = 0.25, 0.1
CENAS = [("casa", "Sala"), ("cozinha", "Cozinha"), ("mercado", "Mercadinho")]     # na ordem dos ícones
TITULOS_CENA = {"mercado": "Mercadinho do bairro", "casa": "De volta para casa", "cozinha": "Cozinha"}
NOMES_CENA = {"mercado": "o mercadinho", "casa": "a sala", "cozinha": "a cozinha"}


def nivel_despensa():
    """Estado do armário da cozinha conforme o que tem em dados/despensa.json."""
    n = mercado.quantidade_na_despensa()
    return "vazia" if n <= 0 else "pouca" if n <= 4 else "cheia"


def percepcao(mundos, onde=lambda: "casa", historia=None, acasos=None):
    """Descreve o mundo para o cérebro levar em conta ao decidir (e ao conversar)."""
    world = mundos["casa"]
    cozinha = mundos.get("cozinha")

    def descrever():
        if onde() == "mercado":
            return (
                "O QUE ESTÁ ACONTECENDO AGORA:\n"
                f"    São {world.clock_text()} e lá fora é {world.sky_kind()}.\n"
                + (f"    {acasos.descrever()}\n" if acasos else "") +
                "    Você saiu de casa e está no mercadinho do bairro, com uma sacolinha de compras. "
                f"A {mercado.CAIXA}, uma capivara simpática de avental verde, trabalha no caixa."
            )
        fogao = (" O fogão está aceso." if cozinha and cozinha.objects["bancada"].state == "cozinhando" else "")
        if onde() == "cozinha":
            return (
                "O QUE ESTÁ ACONTECENDO AGORA:\n"
                f"    São {world.clock_text()} e lá fora é {world.sky_kind()}.\n"
                + (f"    {acasos.descrever()}\n" if acasos else "") +
                "    Você está na cozinha da sua casa: piso de lajotas, azulejos com florzinhas azuis, uma bancada "
                "com pia e fogão embaixo da janela, a geladeira, o armário da despensa, panelas penduradas na parede "
                "e a mesa de jantar com toalha xadrez e duas cadeiras. Uma passagem leva de volta para a sala.\n"
                f"    Na despensa: {mercado.descrever_despensa()}.{fogao}\n"
                "    Leve em conta a hora do dia, como qualquer ser que vive em uma casa."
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
            + (f"    {acasos.descrever()}\n" if acasos else "") +
            "    Você está na sua casa: uma mesa com computador e uma caneca de café, "
            "uma estante de livros, uma cama, uma poltrona, um cavalete de pintura, um toca-discos, "
            "um aquário com peixinhos, uma planta, duas janelas com cortinas, um tapete e luminárias. "
            "Uma passagem na parede da direita leva à cozinha (fogão, geladeira, despensa e a mesa de jantar).\n"
            f"    Na despensa: {mercado.descrever_despensa()}.\n"
            f"    A luz do teto está {luz}, o computador está {pc}, o toca-discos está {musica}, "
            f"as cortinas estão {cortinas} e a tela do cavalete está {tela}.{fogao}\n"
            + (f"    {historia.descrever()}\n" if historia and historia.descrever() else "") +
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
    mundos = {"casa": world, "cozinha": World(COZINHA_DIR), "mercado": World(MERCADO_DIR)}
    for m in mundos.values():
        m.hour = world.hour
    mundos["cozinha"].objects["despensa"].state = nivel_despensa()
    corpo = Corpo(world, steve, mundos)
    historia = Historia(world)              # planta, livros lidos e telas pintadas
    corpo.historia = historia
    acasos = Acontecimentos(mundos, corpo, historia, getattr(cerebro, "registrar_acontecimento", None))
    transicao = {}                     # {"t", "destino", "trocou", "escurecer", "escuro"} enquanto troca de cenário
    espiar = {"cena": None}            # cenário que você está olhando sem o Steve (None = acompanha ele)

    def trocar_cena(nome):
        perto = {nome, corpo.cena} == {"casa", "cozinha"}      # de um cômodo para o outro
        titulo = ("Sala" if perto and nome == "casa" else TITULOS_CENA.get(nome, ""))
        transicao.update(t=0.0, destino=nome, trocou=False, titulo=titulo,
                         escurecer=ESCURECER_PERTO if perto else ESCURECER,
                         escuro=NO_ESCURO_PERTO if perto else NO_ESCURO)
        espiar["cena"] = None          # o Steve está saindo: a câmera volta a acompanhá-lo
    corpo.trocar_cena = trocar_cena

    def ver_cena(nome):
        """Clique num ícone: mostra aquele lugar (o ícone de onde o Steve está volta a acompanhá-lo)."""
        if not transicao:
            espiar["cena"] = None if nome == corpo.cena else nome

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
    mente = Mente(cerebro, percepcao(mundos, onde, historia, acasos), intervalo=intervalo)
    # na primeira vez, a mente só acorda depois de saber o nome (o primeiro "oi" já sai certo)
    pedir_nome = primeira_vez = not pessoa.ja_respondeu()
    if not primeira_vez:
        mente.start()
    debug = False
    perceber = percepcao(mundos, onde, historia, acasos)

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

        # segurar uma tecla repete (Backspace apaga tudo), mas só na conversa: fora dela as teclas são atalhos
        repetir = painel.aba == "conversa" and not menu.aberto
        if pygame.key.get_repeat() != ((400, 35) if repetir else (0, 0)):
            pygame.key.set_repeat(*((400, 35) if repetir else (0, 0)))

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
                elif acao == "nome":
                    menu.fechar()
                    pedir_nome = True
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
                if painel.tecla_conversa(ev) == "enviar":     # setas, Ctrl+A/C/X/V, Ctrl+Backspace...
                    enviar_mensagem()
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
            elif ev.type == pygame.MOUSEMOTION and ev.buttons[0]:
                painel.arrastar(ev.pos)                     # selecionando texto na caixa
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                painel.soltar_mouse()
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 3:
                painel.clicar_direito(ev.pos)               # botão direito numa mensagem: copia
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
            elif ev["fase"] == "resultado" and ev["decisao"]["tipo"] == "cozinhar":
                # a receita saiu: ele serve, come na mesa e lava a louça
                corpo.servir_refeicao(ev["saida"].get("receita"), ao_terminar=mente.corpo_livre.set)

        proxima_leitura -= dt
        if proxima_leitura <= 0:
            proxima_leitura = 1.0
            try:
                mundos["cozinha"].objects["despensa"].state = nivel_despensa()   # os potes no armário
                historia.atualizar()
                if ler_necessidades:
                    painel.necessidades = ler_necessidades()
                    if ler_interior:
                        painel.interior = ler_interior()
            except Exception:
                pass

        if transicao:                   # escurece, troca o cenário no escuro e clareia
            transicao["t"] += dt
            if not transicao["trocou"] and transicao["t"] >= transicao["escurecer"]:
                corpo.mudar_mundo(mundos[transicao["destino"]], transicao["destino"])
                transicao["trocou"] = True
            if transicao["t"] >= 2 * transicao["escurecer"] + transicao["escuro"]:
                transicao.clear()

        for m in mundos.values():       # o relógio anda igual em todos os lugares
            m.update(dt, hour_speed=HORA_RAPIDA if tempo_rapido else HORA_REAL)
        acasos.update(dt)               # clima, passarinho, carta, queda de luz
        atual = corpo.w
        # o humor aparece no corpo: para baixo ele anda devagar, animado anda mais solto
        humor = painel.humor()
        corpo.humor = humor
        steve.speed = velocidade_normal * (0.75 if humor <= -20 else 1.2 if humor >= 25 else 1.0)
        steve.update(dt, corpo.update(dt))
        atual.events.clear()

        vista = espiar["cena"] if espiar["cena"] and espiar["cena"] != corpo.cena else None
        visto = mundos[vista] if vista else atual
        bloom = draw_scene(canvas, visto, None if vista else steve, A, debug)
        if debug and corpo.caminho and not vista:
            pontos = [(steve.x, steve.y)] + list(corpo.caminho)
            pygame.draw.lines(canvas, (255, 230, 80), False, pontos, 1)
        present(canvas, bloom, area_casa)
        hud.avisos(atual, dt)               # os avisos são sobre o Steve, mesmo espiando o outro lugar
        topo_relogio = hud.desenhar(area_casa, visto, rapido=tempo_rapido)
        horario = ("aberto até as %dh" % mercado.FECHA if mercado.aberto(world.hour)
                   else "fechado (abre às %dh)" % mercado.ABRE)
        dicas = {}
        for nome, titulo in CENAS:
            if nome == corpo.cena:
                dicas[nome] = f"{titulo}  ·  o Steve está aqui" + ("  (voltar para ele)" if vista else "")
            else:
                dicas[nome] = f"Ver {NOMES_CENA[nome]}"
        dicas["mercado"] += f"  ·  {horario}"
        rodape = f"Espiando {NOMES_CENA[vista]}  ·  o Steve está em {NOMES_CENA[corpo.cena]}" if vista else ""
        icones = hud.seletor_cenas(area_casa, CENAS, vista or corpo.cena, corpo.cena, topo_relogio, dicas, rodape)
        painel.alvos_extra = [] if transicao else [(r, lambda n=nome: ver_cena(n)) for r, nome in icones]
        if not vista:                       # depois do relógio e dos ícones, para desviar deles
            hud.balao(area_casa, steve, zoom, *painel.balao_atual())
        if steve.sacola is not None and not vista:
            itens = [mercado.POR_ID[i] for i in steve.sacola if i in mercado.POR_ID]
            hud.sacola(area_casa, [(p["nome"].split(" (")[0], mercado.preco(p["preco"]), icone_produto(p["id"]))
                                   for p in itens], mercado.preco(mercado.total(itens)), corpo.compras_pagas)
        if transicao:
            t, esc, escuro = transicao["t"], transicao["escurecer"], transicao["escuro"]
            opac = t / esc if t < esc else 1.0 if t < esc + escuro else 1.0 - (t - esc - escuro) / esc
            hud.transicao(area_casa, opac, transicao["titulo"])
        painel.desenhar(tela, largura_casa, corpo.descricao)
        if menu.aberto:
            menu.desenhar(tela)
        if pedir_nome:                      # por cima da cena já desenhada
            nome = perguntar_nome(tela, fontes, pessoa.nome(), primeira=primeira_vez)
            if nome is False:
                sair()
                return
            if nome is not None:
                pessoa.definir_nome(nome)
                acervo.invalidar()          # o nome aparece na aba Memórias
            if primeira_vez:
                mente.start()
            pedir_nome = primeira_vez = False
            painel._cursor_mao = None
            relogio.tick()                  # o tempo parado na pergunta não conta
        pygame.display.flip()
