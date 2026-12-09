#!/usr/bin/env python3
"""A cozinha do Steve: um cômodo separado da sala, ligado a ela por uma passagem na parede da direita.

Gera os sprites (mesma paleta/estilo da casa), o cenário em data/cozinha/*.json (como o
mercadinho em data/mercado) e data/objects_cozinha.json, que abre o vão da porta na sala.
Não precisa de numpy:

    python casa/tools/build_cozinha.py

- bancada: pia, tábua de cortar e fogão, embaixo da janela. Estados: livre,
  cozinhando (panela no fogo, chama e vapor) e a animação de lavar a louça.
- geladeira (abre para guardar as compras e pegar ingredientes) e despensa, que
  mostra potes conforme o que tem em dados/despensa.json.
- mesa de jantar com toalha xadrez, com duas cadeiras (a do Steve e a de uma visita)
  e o prato, que muda conforme o que ele preparou.
"""
import json
from common import *

DATA = os.path.join(ROOT, 'data')
DATA_COZINHA = os.path.join(DATA, 'cozinha')

# tipos de prato (o cérebro classifica a receita em um deles) -> quadros na folha de comida
PRATOS = ['prato', 'doce', 'sopa', 'lanche']


def rect(x, y, w, h):
    return {'x': x, 'y': y, 'w': w, 'h': h}


def vapor(d, x, y, k, n=3):
    """Fiozinhos de vapor subindo (k = quadro da animação)."""
    for i in range(n):
        yy = y - ((k + i * 2) % 6)
        xx = x + i * 3 + (1 if (k + i) % 2 else 0)
        d.point((xx, yy), fill=(255, 255, 255, 170 - ((k + i * 2) % 6) * 22))
        d.point((xx + (1 if i % 2 else -1), yy - 1), fill=(255, 255, 255, 90))


# ----------------------------------------------------------------------------
# SPRITES
# ----------------------------------------------------------------------------

def bancada_base():
    """Bancada 50x40: 10 px de folga em cima (vapor), tampo de pedra e armários de madeira."""
    im = new(50, 40); d = ImageDraw.Draw(im)
    # armários (frente)
    d.rectangle([0, 18, 49, 39], fill=P['w2'])
    d.line([0, 18, 49, 18], fill=P['w1'])
    for x0, x1 in ((2, 13), (15, 27)):                                  # portas
        d.rectangle([x0, 21, x1, 36], fill=P['w3']); d.rectangle([x0, 21, x1, 36], outline=P['w1'])
        d.line([x0 + 1, 22, x1 - 1, 22], fill=P['w4'])
    d.point((12, 28), fill=P['l1']); d.point((16, 28), fill=P['l1'])    # puxadores
    d.rectangle([0, 37, 49, 39], fill=P['w1'])                          # rodapé
    # forno embaixo do fogão
    d.rectangle([29, 20, 48, 36], fill=P['slate'])
    d.rectangle([31, 25, 46, 34], fill=P['night']); d.line([32, 26, 45, 26], fill=P['dusk'])
    d.line([32, 22, 45, 22], fill=P['grey'])                            # puxador do forno
    for x in (33, 37, 41, 45):                                          # botões
        d.point((x, 20), fill=P['grey'])
    # tampo (visto de cima)
    d.rectangle([0, 10, 49, 17], fill=P['grey']); d.line([0, 10, 49, 10], fill=P['white'])
    d.line([0, 17, 49, 17], fill=P['mist'])
    # pia
    d.rectangle([3, 12, 15, 16], fill=P['mist']); d.rectangle([4, 13, 14, 16], fill=P['dusk'])
    d.line([4, 13, 14, 13], fill=P['slate'])
    d.line([9, 7, 9, 11], fill=P['grey']); d.line([9, 7, 11, 7], fill=P['grey'])     # torneira
    d.point((11, 8), fill=P['mist']); d.point((8, 11), fill=P['white'])
    # tábua com um tomate e uma cenoura
    d.rectangle([18, 12, 26, 16], fill=P['w4']); d.line([18, 16, 26, 16], fill=P['w3'])
    d.rectangle([19, 13, 20, 14], fill=C('e8503a')); d.point((20, 13), fill=P['g2'])
    d.line([22, 15, 25, 13], fill=C('ff8a2a')); d.point((25, 12), fill=P['g2'])
    # fogão
    d.rectangle([29, 10, 48, 17], fill=P['ink']); d.line([29, 10, 48, 10], fill=P['night'])
    for cx in (34, 43):
        d.ellipse([cx - 3, 11, cx + 3, 16], outline=P['slate'])
        d.point((cx, 13), fill=P['night'])
    # potinhos de tempero no fundo do tampo
    for i, c in enumerate((P['r1'], P['g1'], P['l0'])):
        d.rectangle([17 + i * 3, 8, 18 + i * 3, 10], fill=c); d.point((17 + i * 3, 8), fill=P['white'])
    return edge(im, P['w0'])


def build_bancada():
    frames = [bancada_base()]
    for k in range(3):                                                  # 1..3 cozinhando
        im = bancada_base(); d = ImageDraw.Draw(im)
        for cx in (34, 43):                                             # chama acesa
            for i, x in enumerate(range(cx - 3, cx + 4, 2)):
                d.point((x, 16 - (i + k) % 2), fill=(P['l0'], C('ff6a2a'), P['l1'])[(i + k) % 3])
        d.ellipse([29, 11, 38, 16], fill=P['slate']); d.ellipse([30, 11, 37, 15], fill=P['night'])   # frigideira
        d.ellipse([31, 12, 36, 14], fill=C('f2c35a')); d.point((32 + k, 13), fill=C('e8503a'))
        d.line([25, 14, 29, 13], fill=P['ink'])                         # cabo
        d.rectangle([39, 9, 47, 15], fill=P['r1']); d.line([39, 9, 47, 9], fill=P['r2'])            # panela
        d.rectangle([38, 8 - (1 if k == 1 else 0), 48, 9 - (1 if k == 1 else 0)], fill=P['r0'])    # tampa pulando
        d.point((43, 7 - (1 if k == 1 else 0)), fill=P['grey'])
        vapor(d, 31, 9, k); vapor(d, 40, 6, k + 1, 2)
        frames.append(im)
    for k in range(2):                                                  # 4..5 lavando a louça
        im = bancada_base(); d = ImageDraw.Draw(im)
        d.line([11, 9, 11, 13], fill=P['b2'])
        d.point((11, 14 + k), fill=P['white'])
        for x, y in ((5, 14), (7, 15), (13, 14), (6 + k, 13), (12 - k, 15)):
            d.point((x, y), fill=P['white'])
        d.rectangle([5 + k, 14, 9 + k, 15], fill=P['white']); d.point((7 + k, 14), fill=P['b1'])  # prato na pia
        frames.append(im)
    save(hstack(frames), 'spritesheets/bancada.png')


def build_mesa():
    """Mesa 40x26 vista de cima (3/4), com toalha xadrez e um vasinho de flor."""
    im = new(40, 26); d = ImageDraw.Draw(im)
    for x in (2, 35):                                                   # pernas da frente
        d.rectangle([x, 13, x + 2, 25], fill=P['w2']); d.line([x, 13, x, 25], fill=P['w3'])
    for x in (6, 32):                                                   # pernas de trás (sombra)
        d.rectangle([x, 13, x + 1, 21], fill=P['w1'])
    d.rectangle([0, 0, 39, 11], fill=P['w3']); d.line([0, 0, 39, 0], fill=P['w4'])
    d.rectangle([0, 12, 39, 14], fill=P['w2']); d.line([0, 14, 39, 14], fill=P['w1'])
    for y in range(0, 16):                                              # toalha xadrez (cai na frente)
        for x in range(7, 33):
            if y >= 12 and y > 12 + (x % 3 == 0):
                continue
            xadrez = ((x - 7) // 2 + y // 2) % 2
            d.point((x, y), fill=P['r1'] if xadrez else P['white'])
    d.line([7, 15, 32, 15], fill=P['r0'])
    # vasinho com flor no canto da mesa
    d.rectangle([33, 4, 36, 8], fill=P['b1']); d.line([33, 4, 36, 4], fill=P['b2'])
    d.line([35, 1, 35, 3], fill=P['g1']); d.point((34, 0), fill=P['r2']); d.point((35, 0), fill=P['l1'])
    d.point((36, 0), fill=P['r2']); d.point((35, -1 + 1), fill=P['l1'])
    save(edge(im, P['w0']), 'furniture/mesa.png')


def build_cadeira():
    """Cadeira de madeira 16x24 vista de frente (o Steve senta de costas para ela)."""
    im = new(16, 24); d = ImageDraw.Draw(im)
    for x in (2, 12):                                                   # pés e colunas do encosto
        d.rectangle([x, 0, x + 1, 23], fill=P['w2']); d.line([x, 0, x, 23], fill=P['w3'])
    d.rectangle([2, 0, 13, 2], fill=P['w3']); d.line([2, 0, 13, 0], fill=P['w4'])
    for y in (5, 8):
        d.rectangle([4, y, 11, y + 1], fill=P['w2']); d.line([4, y, 11, y], fill=P['w3'])
    d.rectangle([1, 13, 14, 17], fill=P['w3']); d.line([1, 13, 14, 13], fill=P['w4'])            # assento
    d.rectangle([3, 13, 12, 15], fill=P['r2']); d.line([3, 13, 12, 13], fill=P['white'])          # almofada
    d.line([1, 17, 14, 17], fill=P['w1'])
    save(edge(im, P['w0']), 'furniture/cadeira.png')


def prato_base(d, tigela=False):
    if tigela:
        d.ellipse([2, 8, 11, 15], fill=P['white']); d.ellipse([3, 8, 10, 12], fill=P['grey'])
        d.line([4, 14, 9, 14], fill=P['mist'])
    else:
        d.ellipse([0, 9, 13, 15], fill=P['white']); d.ellipse([2, 10, 11, 14], fill=P['grey'])
        d.line([2, 15, 11, 15], fill=P['mist'])


def build_comida():
    """Folha 14x16: 0 nada; 1-2 prato; 3-4 doce; 5-6 sopa; 7-8 lanche; 9 prato vazio (com farelos)."""
    frames = [new(14, 16)]
    for tipo in PRATOS:
        for k in range(2):
            im = new(14, 16); d = ImageDraw.Draw(im)
            if tipo == 'prato':                                         # arroz, feijão e salada
                prato_base(d)
                d.ellipse([2, 10, 6, 13], fill=P['white']); d.point((3, 11), fill=P['grey'])
                d.ellipse([6, 10, 10, 13], fill=C('7a3b2e')); d.point((8, 11), fill=C('a85a3c'))
                d.point((10, 12), fill=P['g2']); d.point((11, 11), fill=C('e8503a')); d.point((9, 13), fill=P['g1'])
                vapor(d, 4, 8, k * 2, 2)
            elif tipo == 'doce':                                        # fatia de bolo
                prato_base(d)
                d.polygon([(4, 13), (10, 13), (10, 9), (4, 11)], fill=C('f2c35a'))
                d.line([4, 11, 10, 9], fill=C('c8913a')); d.line([4, 13, 10, 13], fill=C('c8913a'))
                d.point((7, 10), fill=P['r1'])
            elif tipo == 'sopa':                                        # tigela de sopa
                prato_base(d, tigela=True)
                d.ellipse([4, 9, 9, 11], fill=C('ff9a2e')); d.point((5, 10), fill=P['g2']); d.point((8, 10), fill=C('ff8a2a'))
                d.line([10, 7, 12, 10], fill=P['grey'])                 # colher
                vapor(d, 4, 7, k * 2, 3)
            else:                                                       # pão com queijo
                prato_base(d)
                d.ellipse([3, 9, 10, 13], fill=C('e0a458')); d.line([4, 9, 9, 9], fill=C('f2c88a'))
                d.rectangle([5, 10, 8, 11], fill=C('fff2c0'))
            frames.append(im)
    im = new(14, 16); d = ImageDraw.Draw(im)                            # comido
    prato_base(d)
    for x, y in ((4, 12), (7, 11), (9, 13), (6, 13)):
        d.point((x, y), fill=C('c8995a'))
    d.line([9, 10, 12, 12], fill=P['mist'])                             # garfo
    frames.append(im)
    save(hstack(frames), 'spritesheets/comida.png')


# ---- o cômodo ---------------------------------------------------------------
K = {k: C(v) for k, v in {
    'tile0': 'd9bf98', 'tile1': 'f3e6cc', 'tile2': 'fbf4e4',            # lajotas do piso
    'az0': '5c7fb0', 'az1': '9fbbe0', 'az2': 'dde9f7', 'az3': 'f4f8fd',   # azulejos
    'parede0': 'd8c48e', 'parede1': 'efdcab', 'parede2': 'f8ecc8',        # pintura amarelinha
    'inox0': '6d7690', 'inox1': '9aa3bb', 'inox2': 'd3d8e4', 'inox3': 'eef1f7',
}.items()}

JANELA = (102, 10, 44, 22)       # o buraco da janela (o céu aparece por trás dele), em cima da pia
PASSAGEM_Y = (74, 106)           # vão da porta lateral, nas paredes que ligam a sala e a cozinha


def build_floor():
    im = new(SCENE_W, SCENE_H); d = ImageDraw.Draw(im)
    for ty in range(0, SCENE_H, 16):
        for tx in range(0, SCENE_W, 16):
            c = K['tile1'] if (tx // 16 + ty // 16) % 2 == 0 else K['tile0']
            d.rectangle([tx, ty, tx + 15, ty + 15], fill=c)
            d.line([tx, ty + 15, tx + 15, ty + 15], fill=lerp(c, P['w1'], .18))       # rejunte
            d.line([tx + 15, ty, tx + 15, ty + 15], fill=lerp(c, P['w1'], .18))
            d.point((tx + 3, ty + 3), fill=lerp(c, P['white'], .5))
    ImageDraw.Draw(im).rectangle([0, 0, SCENE_W - 1, 40], fill=(0, 0, 0, 0))   # a parede de cima é do walls
    save(im, 'background/cozinha_floor.png')


def build_walls():
    """Parte da parede da casa e pinta a cozinha: amarelinha em cima, azulejos embaixo, janela sobre a pia."""
    im = load('background/walls.png'); d = ImageDraw.Draw(im)
    x0, x1 = 16, 239
    d.rectangle([x0, 4, x1, 22], fill=K['parede1'])
    for x in range(x0 + 3, x1, 6):
        d.point((x, 8 + (x // 6) % 3 * 5), fill=K['parede2'])
    d.line([x0, 4, x1, 4], fill=K['parede0'])
    d.rectangle([x0, 23, x1, 44], fill=K['az3'])                        # azulejos 6x6
    for y in range(23, 45, 6):
        d.line([x0, y, x1, y], fill=K['az2'])
    for x in range(x0, x1, 6):
        d.line([x, 23, x, 44], fill=K['az2'])
    for y in range(26, 44, 12):                                         # florzinha azul em alguns
        for x in range(x0 + 3 + (y // 12 % 2) * 6, x1 - 2, 12):
            d.point((x, y), fill=K['az1']); d.point((x - 1, y), fill=K['az2']); d.point((x + 1, y), fill=K['az2'])
    d.line([x0, 22, x1, 22], fill=K['az0'])                             # faixa azul
    d.rectangle([x0, 45, x1, 47], fill=P['w2']); d.line([x0, 47, x1, 47], fill=P['w1'])   # rodapé
    # janela sobre a pia
    wx, wy, ww, wh = JANELA
    d.rectangle([wx - 3, wy - 3, wx + ww + 2, wy + wh + 3], fill=P['w2'])
    d.rectangle([wx - 3, wy - 3, wx + ww + 2, wy + wh + 3], outline=P['w0'])
    d.line([wx - 4, wy + wh + 4, wx + ww + 3, wy + wh + 4], fill=P['w3'])          # peitoril
    d.rectangle([wx, wy, wx + ww - 1, wy + wh - 1], fill=(0, 0, 0, 0))
    d.line([wx + ww // 2, wy, wx + ww // 2, wy + wh - 1], fill=P['w2'])
    d.line([wx + ww // 2 + 1, wy, wx + ww // 2 + 1, wy + wh - 1], fill=P['w1'])
    for i in range(0, ww, 4):                                           # cortininha de café (bandô)
        d.rectangle([wx + i, wy, wx + i + 3, wy + 4], fill=P['r1'] if i % 8 else P['white'])
    d.line([wx, wy + 5, wx + ww - 1, wy + 5], fill=P['r0'])
    # a cozinha não tem porta para a rua: fecha o vão da parede de baixo
    faixa = im.crop((80, 208, 112, 224))
    im.paste(faixa, (112, 208))
    save(im, 'background/cozinha_walls.png')


def passagem(piso):
    """Vão da porta numa parede lateral (16x32), visto de cima: batentes de madeira e o piso do outro cômodo."""
    im = new(16, PASSAGEM_Y[1] - PASSAGEM_Y[0]); d = ImageDraw.Draw(im)
    h = im.height
    for y in range(3, h - 3):
        if piso == 'madeira':
            c = (P['w3'], P['w2'])[(y // 5) % 2]
            d.line([0, y, 15, y], fill=c)
            if y % 5 == 0:
                d.line([0, y, 15, y], fill=P['w1'])
        else:
            c = (K['tile1'], K['tile0'])[(y // 8) % 2]
            d.line([0, y, 15, y], fill=c)
            if y % 8 == 7:
                d.line([0, y, 15, y], fill=lerp(c, P['w1'], .2))
    sombra = new(16, h); ds = ImageDraw.Draw(sombra)                    # escurece para dentro do outro cômodo
    for x in range(16):
        lado = x if piso == 'lajota' else 15 - x
        ds.line([x, 3, x, h - 4], fill=(16, 20, 31, int(110 * lado / 15)))
    im.alpha_composite(sombra); d = ImageDraw.Draw(im)
    for y0 in (0, h - 3):                                               # batentes
        d.rectangle([0, y0, 15, y0 + 2], fill=P['w2']); d.line([0, y0, 15, y0], fill=P['w3'])
        d.line([0, y0 + 2, 15, y0 + 2], fill=P['w0'])
    return im


def build_passagens():
    save(passagem('lajota'), 'furniture/passagem_cozinha.png')   # na sala, vendo a cozinha
    save(passagem('madeira'), 'furniture/passagem_sala.png')     # na cozinha, vendo a sala


def build_geladeira():
    """Geladeira 26x48: 0 fechada, 1 aberta (luz de dentro e as compras nas prateleiras)."""
    frames = []
    for aberta in (False, True):
        im = new(26, 48); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 25, 47], fill=K['inox2'])
        d.line([1, 1, 1, 46], fill=K['inox3']); d.line([24, 1, 24, 46], fill=K['inox1'])
        d.line([0, 17, 25, 17], fill=K['inox1'])                       # congelador / geladeira
        d.rectangle([0, 45, 25, 47], fill=K['inox0'])
        if not aberta:
            d.line([21, 6, 21, 13], fill=K['inox0']); d.line([21, 21, 21, 32], fill=K['inox0'])   # puxadores
            d.rectangle([5, 22, 11, 28], fill=P['l1']); d.point((8, 24), fill=P['r1'])          # bilhetinho
            d.rectangle([13, 5, 16, 8], fill=P['r1']); d.point((14, 6), fill=P['white'])         # ímãs
            d.rectangle([5, 4, 9, 8], fill=P['b1'])
        else:
            d.rectangle([2, 19, 21, 44], fill=C('eaf6ff'))
            for y in (26, 34):
                d.line([2, y, 21, y], fill=K['inox1'])
            for x, y, c in ((3, 22, P['white']), (7, 23, C('f2c35a')), (12, 21, P['g2']), (16, 22, C('e8503a')),
                            (4, 30, C('fff2c0')), (9, 30, P['b1']), (15, 29, P['white']), (5, 39, P['g1']),
                            (10, 40, C('ff8a2a')), (16, 39, P['r2'])):
                d.rectangle([x, y, x + 2, y + 3], fill=c)
            d.rectangle([22, 18, 25, 44], fill=K['inox1'])             # porta aberta (de lado)
            d.line([23, 19, 23, 43], fill=K['inox2'])
        frames.append(edge(im, K['inox0']))
    save(hstack(frames), 'furniture/geladeira.png')


def build_despensa():
    """Armário de mantimentos 34x44 com portas de vidro: 0 vazio, 1 com pouca coisa, 2 cheio."""
    frames = []
    potes = [(4, 8, C('f2c35a')), (10, 8, P['white']), (18, 7, C('7a3b2e')), (24, 8, C('e0a458')),
             (4, 20, P['r1']), (11, 19, C('fff2c0')), (18, 20, P['g2']), (24, 19, C('ff8a2a'))]
    for nivel in range(3):
        im = new(34, 44); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 33, 43], fill=P['w2']); d.line([0, 0, 33, 0], fill=P['w4'])
        d.rectangle([2, 3, 31, 27], fill=P['w1'])                       # nicho com prateleiras
        d.line([2, 15, 31, 15], fill=P['w3']); d.line([2, 27, 31, 27], fill=P['w3'])
        for i, (x, y, c) in enumerate(potes[:(0, 3, 8)[nivel]]):
            d.rectangle([x, y, x + 4, y + 6], fill=C('d6eef5')); d.rectangle([x + 1, y + 2, x + 3, y + 6], fill=c)
            d.line([x, y, x + 4, y], fill=P['r1'] if i % 2 else P['w3'])  # tampinha
        for xx in (2, 17):                                              # portas de vidro
            d.rectangle([xx, 3, xx + 14, 27], outline=P['w3'])
            d.line([xx + 2, 5, xx + 5, 8], fill=(255, 255, 255, 120))
        d.rectangle([2, 30, 31, 41], fill=P['w3']); d.line([17, 30, 17, 41], fill=P['w1'])   # gavetões
        d.point((14, 35), fill=P['l1']); d.point((20, 35), fill=P['l1'])
        frames.append(edge(im, P['w0']))
    save(hstack(frames), 'furniture/despensa.png')


def build_panelas():
    """Varão com panelas e utensílios pendurados na parede (34x22)."""
    im = new(34, 22); d = ImageDraw.Draw(im)
    d.line([0, 2, 33, 2], fill=K['inox0']); d.point((0, 2), fill=P['ink']); d.point((33, 2), fill=P['ink'])
    for x, r, c in ((5, 4, P['r1']), (24, 5, P['w0'])):                 # panela e frigideira
        d.line([x, 2, x, 6], fill=K['inox1'])
        d.ellipse([x - r, 7, x + r, 7 + r * 2], fill=c)
        d.ellipse([x - r + 1, 8, x + r - 1, 8 + r], fill=lerp(c, P['white'], .25))
    d.line([13, 2, 13, 16], fill=P['w3']); d.ellipse([11, 15, 15, 19], fill=P['w3'])          # colher de pau
    d.line([17, 2, 17, 14], fill=K['inox1']); d.rectangle([16, 14, 18, 18], fill=K['inox2'])  # espátula
    d.line([31, 2, 31, 12], fill=K['inox1']); d.ellipse([29, 11, 33, 15], outline=K['inox1'])  # concha
    save(im, 'furniture/panelas.png')


def build_tapete():
    im = new(84, 60); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 83, 59], radius=8, fill=C('e3b25a'))
    for y in range(8, 54, 6):
        d.line([7, y, 76, y], fill=C('eac170'))
    d.rounded_rectangle([3, 3, 80, 56], radius=6, outline=C('c8913a'))
    d.rounded_rectangle([0, 0, 83, 59], radius=8, outline=C('b07a2e'))
    save(im, 'furniture/tapete_cozinha.png')


def build_lixeira():
    im = new(14, 16); d = ImageDraw.Draw(im)
    d.rectangle([2, 3, 11, 15], fill=K['inox1']); d.line([3, 4, 3, 14], fill=K['inox2'])
    d.rectangle([1, 1, 12, 3], fill=K['inox2']); d.rectangle([5, 0, 8, 1], fill=K['inox0'])
    d.rectangle([2, 15, 11, 15], fill=K['inox0'])
    save(edge(im, K['inox0']), 'furniture/lixeira.png')


def soft_shadow(oid, x, y, w, h, ext):
    """Mesmo estilo de build_extras.soft_shadow (luz do norte, sombra para o sul)."""
    im = new(w + 2, h + ext); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w + 1, h - 1], fill=(16, 20, 31, 80))
    for i in range(ext):
        d.line([0, h + i, w + 1, h + i], fill=(16, 20, 31, int(55 * (1 - i / ext))))
    p = f'lighting/shadows/shadow_{oid}.png'
    save(im, p)
    return {'id': f'shadow_{oid}', 'of': oid, 'sprite': p, 'frame_size': [w + 2, h + ext],
            'position': {'x': x - 1, 'y': y}, 'alpha_scales_with_daylight': True}


# ----------------------------------------------------------------------------
# DADOS
# ----------------------------------------------------------------------------

def obj(id_, name, sprite, fs, frames, pos, sort_y, coll=None, hit=None, stand=None, facing='up',
        states=None, default='default', actions=None, layer='sorted', tipo='interactive'):
    o = {'id': id_, 'name': name, 'type': tipo, 'render_layer': layer,
         'editor_layer': 'Interativos' if tipo == 'interactive' else 'Moveis',
         'sprite': {'file': sprite, 'frame_size': list(fs), 'frames': frames},
         'position': {'x': pos[0], 'y': pos[1]}, 'sort_y': sort_y,
         'collision': rect(coll[0] - pos[0], coll[1] - pos[1], coll[2], coll[3]) if coll else None,
         'states': states or {'default': {'frame': 0}}, 'default_state': default}
    if hit or actions:
        o['interaction'] = {'hitbox': rect(hit[0] - pos[0], hit[1] - pos[1], hit[2], hit[3]) if hit else None,
                            'facing': facing, 'stand_point': {'x': stand[0], 'y': stand[1]} if stand else None,
                            'actions': actions or []}
    return o


def an(sheet, fs, frames, fps, loop):
    return {'sheet': sheet, 'frame_size': list(fs), 'frames': frames, 'fps': fps, 'loop': loop}


def paredes(passagem_em=None):
    """Colisão das paredes; passagem_em: 'oeste' ou 'leste' abre o vão da porta lateral nessa parede."""
    y0, y1 = PASSAGEM_Y
    out = [{'id': 'wall_north', 'x': 0, 'y': 0, 'w': 256, 'h': 48}]
    for nome, pid, x in (('oeste', 'wall_west', 0), ('leste', 'wall_east', 240)):
        if nome == passagem_em:
            out += [{'id': pid + '_a', 'x': x, 'y': 0, 'w': 16, 'h': y0},
                    {'id': pid + '_b', 'x': x, 'y': y1, 'w': 16, 'h': 224 - y1}]
        else:
            out.append({'id': pid, 'x': x, 'y': 0, 'w': 16, 'h': 224})
    out.append({'id': 'wall_south', 'x': 0, 'y': 208, 'w': 256, 'h': 16})
    return out


BANCADA = (99, 32)           # embaixo da janela
MESA = (108, 132)            # no meio da cozinha, sobre o tapete
CADEIRAS = ((112, 110), (132, 110))
ASSENTO = (120, 137)         # o Steve sentado na cadeira da esquerda, de frente para a gente
PERTO_DA_MESA = (100, 128)
GELADEIRA = (156, 18)
DESPENSA = (58, 22)
INTERRUPTOR = (38, 30)


def build_cozinha_data():
    os.makedirs(DATA_COZINHA, exist_ok=True)
    scene = {
        'name': 'Cozinha do Steve',
        'tile': 16, 'size': {'w': SCENE_W, 'h': SCENE_H}, 'scale_hint': 3,
        'spawn': {'x': 24, 'y': 92, 'facing': 'right'},
        'herda_animacoes': True,          # fx_heart, fx_drops, planta, paisagem da janela...
        'static_collision': paredes('oeste'),
        'background': [{'id': 'floor', 'sprite': 'background/cozinha_floor.png', 'z': 'floor'},
                       {'id': 'walls', 'sprite': 'background/cozinha_walls.png', 'z': 'walls'}],
        'render_order': ['sky', 'floor', 'walls', 'shadows', 'floor_decor', 'wall_mounted', 'sorted',
                         'overhead', 'lighting', 'hud'],
        'windows': [{'id': 'janela_cozinha', 'hole': list(JANELA)}],
        'sky': {k: {'sky': f'background/sky_{k}.png', 'clouds': f'animations/window_clouds_{k}.png',
                    'scenery_anim': f'window_scenery_{k}'} for k in ('day', 'dusk', 'night')},
        'clouds': {'speed_px_per_s': 1.5, 'size': [88, 10], 'y': 3},
    }

    anims = {
        'bancada_cozinhando': an('spritesheets/bancada.png', (50, 40), [1, 2, 3], 6, True),
        'bancada_lavar': an('spritesheets/bancada.png', (50, 40), [4, 5, 4, 5, 4, 5], 5, False),
    }
    estados_prato = {'nada': {'frame': 0}, 'comido': {'frame': 9}}
    for i, tipo in enumerate(PRATOS):
        anims[f'comida_{tipo}'] = an('spritesheets/comida.png', (14, 16), [1 + i * 2, 2 + i * 2], 3, True)
        estados_prato[tipo] = {'animation': f'comida_{tipo}'}

    bx, by = BANCADA
    gx, gy = GELADEIRA
    dx, dy = DESPENSA
    ix, iy = INTERRUPTOR
    objects = [
        obj('bancada', 'Bancada da cozinha', 'spritesheets/bancada.png', (50, 40), 6, BANCADA, 72,
            coll=(bx, by + 16, 50, 24), hit=(bx - 8, by + 34, 66, 28), stand=(bx + 25, 84),
            states={'livre': {'frame': 0}, 'cozinhando': {'animation': 'bancada_cozinhando'}}, default='livre',
            actions=[
                {'name': 'cozinhar', 'label': 'Cozinhar', 'from': 'livre', 'to': 'cozinhando',
                 'steve_anim': 'interact', 'message': 'Steve acende o fogão.'},
                {'name': 'servir', 'label': 'Servir', 'from': 'cozinhando', 'to': 'livre',
                 'steve_anim': 'interact', 'message': 'Prontinho! Steve serve o prato.',
                 'fx': {'anim': 'fx_heart', 'x': 9, 'y': -4}},
                {'name': 'lavar', 'label': 'Lavar a louça', 'from': 'livre', 'animation': 'bancada_lavar',
                 'to': 'livre', 'steve_anim': 'interact', 'message': 'Steve lava a louça.',
                 'fx': {'anim': 'fx_drops', 'x': 2, 'y': 2}},
                {'name': 'lanche', 'label': 'Preparar um lanche', 'from': 'livre', 'steve_anim': 'interact',
                 'message': 'Steve prepara um lanchinho.'},
                {'name': 'look_outside', 'label': 'Olhar pela janela', 'steve_anim': 'look'},
            ]),
        obj('geladeira', 'Geladeira', 'furniture/geladeira.png', (26, 48), 2, GELADEIRA, gy + 48,
            coll=(gx, gy + 34, 26, 14), hit=(gx - 6, gy + 40, 38, 30), stand=(gx + 13, 78),
            states={'fechada': {'frame': 0}, 'aberta': {'frame': 1}}, default='fechada',
            actions=[{'name': 'abrir', 'label': 'Abrir a geladeira', 'from': 'fechada', 'to': 'aberta',
                      'steve_anim': 'interact'},
                     {'name': 'fechar', 'label': 'Fechar a geladeira', 'from': 'aberta', 'to': 'fechada',
                      'steve_anim': 'interact'}]),
        obj('despensa', 'Despensa', 'furniture/despensa.png', (34, 44), 3, DESPENSA, dy + 44,
            coll=(dx, dy + 30, 34, 14), hit=(dx - 4, dy + 38, 42, 30), stand=(dx + 17, 78),
            states={'vazia': {'frame': 0}, 'pouca': {'frame': 1}, 'cheia': {'frame': 2}}, default='vazia',
            actions=[{'name': 'olhar', 'label': 'Conferir a despensa', 'steve_anim': 'look'},
                     {'name': 'guardar', 'label': 'Guardar as compras', 'steve_anim': 'interact', 'hidden': True}]),
        obj('panelas', 'Panelas penduradas', 'furniture/panelas.png', (34, 22), 1, (20, 5), 0,
            layer='wall_mounted', tipo='decor'),
        obj('interruptor_cozinha', 'Interruptor da cozinha', 'spritesheets/light_switch.png', (8, 10), 2,
            INTERRUPTOR, 0, hit=(ix - 10, iy + 22, 28, 30), stand=(ix + 4, 72), layer='wall_mounted',
            states={'off': {'frame': 0}, 'on': {'frame': 1}}, default='off',
            actions=[{'name': 'turn_on', 'label': 'Acender a luz', 'from': 'off', 'to': 'on', 'steve_anim': 'interact',
                      'affects': [{'object': 'luz_cozinha', 'action': 'turn_on'}]},
                     {'name': 'turn_off', 'label': 'Apagar a luz', 'from': 'on', 'to': 'off', 'steve_anim': 'interact',
                      'affects': [{'object': 'luz_cozinha', 'action': 'turn_off'}]}]),
        obj('luz_cozinha', 'Luminária da cozinha', 'spritesheets/ceiling_light.png', (16, 26), 2, (196, 0), 0,
            layer='wall_mounted', tipo='device', states={'off': {'frame': 0}, 'on': {'frame': 1}}, default='off',
            actions=[{'name': 'turn_on', 'from': 'off', 'to': 'on', 'hidden': True},
                     {'name': 'turn_off', 'from': 'on', 'to': 'off', 'hidden': True}]),
        obj('lixeira', 'Lixeira', 'furniture/lixeira.png', (14, 16), 1, (190, 50), 66,
            coll=(191, 60, 12, 6), tipo='decor'),
        obj('planta_cozinha', 'Planta', 'animations/plant_sway.png', (16, 24), 4, (220, 44), 68,
            coll=(223, 61, 10, 7), states={'default': {'animation': 'plant_sway'}}, tipo='decor'),
        obj('planta_canto', 'Planta', 'animations/plant_sway.png', (16, 24), 4, (220, 180), 204,
            coll=(223, 197, 10, 7), states={'default': {'animation': 'plant_sway'}}, tipo='decor'),
        obj('tapete_cozinha', 'Tapete', 'furniture/tapete_cozinha.png', (84, 60), 1, (86, 112), 0,
            layer='floor_decor', tipo='decor'),
        obj('passagem_sala', 'Passagem para a sala', 'furniture/passagem_sala.png', (16, 32), 1,
            (0, PASSAGEM_Y[0]), 0, layer='wall_mounted', tipo='decor'),
        obj('mesa', 'Mesa de jantar', 'furniture/mesa.png', (40, 26), 1, MESA, MESA[1] + 25,
            coll=(MESA[0] + 1, MESA[1] + 6, 38, 19), tipo='furniture'),
        obj('mesa_prato', 'Prato', 'spritesheets/comida.png', (14, 16), 10, (ASSENTO[0] - 7, MESA[1] - 6),
            MESA[1] + 27, states=estados_prato, default='nada', tipo='decor',
            actions=[{'name': f'servir_{t}', 'hidden': True, 'to': t} for t in PRATOS] + [
                {'name': 'comer', 'hidden': True, 'from': PRATOS, 'to': 'comido',
                 'message': 'Hmm, que delícia!', 'fx': {'anim': 'fx_heart', 'x': -1, 'y': -12}},
                {'name': 'recolher', 'hidden': True, 'to': 'nada'}]),
    ]
    for i, (cx, cy) in enumerate(CADEIRAS):
        do_steve = i == 0
        o = obj('cadeira_steve' if do_steve else 'cadeira_visita',
                'Cadeira do Steve' if do_steve else 'Cadeira da visita', 'furniture/cadeira.png', (16, 24), 1,
                (cx, cy), cy + 15, coll=(cx + 2, cy + 14, 12, 8),
                hit=(PERTO_DA_MESA[0] - 10, cy + 8, 30, 28) if do_steve else None,
                stand=PERTO_DA_MESA if do_steve else None, facing='right', tipo='interactive' if do_steve else 'furniture',
                actions=[{'name': 'sentar', 'label': 'Sentar à mesa', 'message': 'Steve se senta à mesa.',
                          'seat': {'x': ASSENTO[0], 'y': ASSENTO[1], 'facing': 'down', 'anim': 'sit_down',
                                   'use_anim': 'sit_down',
                                   'exit': {'x': PERTO_DA_MESA[0], 'y': PERTO_DA_MESA[1]}}}] if do_steve else None)
        objects.append(o)

    shadows = [soft_shadow('bancada', bx + 1, by + 30, 48, 10, 5),
               soft_shadow('mesa', MESA[0] + 1, MESA[1] + 14, 38, 11, 4),
               soft_shadow('geladeira', gx + 1, gy + 42, 24, 6, 4),
               soft_shadow('despensa', dx + 1, dy + 38, 32, 6, 4)]

    casa = json.load(open(os.path.join(DATA, 'lights.json'), encoding='utf-8'))
    teto = next(l for l in casa['lights'] if l['id'] == 'ceiling_light_light')
    lights = {
        'description': 'Cozinha: mesmo ciclo de luz da casa; a luminária acende pelo interruptor perto da passagem.',
        'masks': casa['masks'], 'ambient_keyframes': casa['ambient_keyframes'],
        'sky_keyframes': casa['sky_keyframes'], 'beam_intensity_by_sky': casa['beam_intensity_by_sky'],
        'lights': [
            {**teto, 'id': 'luz_cozinha_luz', 'position': {'x': 150, 'y': 108},
             'enabled_by': {'object': 'luz_cozinha', 'states': ['on']}},
            {'id': 'fogao_glow', 'position': {'x': bx + 38, 'y': by + 14}, 'radius': 22, 'color': [255, 140, 60],
             'intensity': 0.6, 'mask': 'soft', 'enabled_by': {'object': 'bancada', 'states': ['cozinhando']}},
            {'id': 'geladeira_luz', 'position': {'x': gx + 13, 'y': gy + 32}, 'radius': 26,
             'color': [190, 225, 255], 'intensity': 0.55, 'mask': 'soft',
             'enabled_by': {'object': 'geladeira', 'states': ['aberta']}},
        ],
        'beams': [{'id': 'beam_cozinha', 'window': 'janela_cozinha', 'position': {'x': JANELA[0], 'y': 48},
                   'sprites': {'day': 'lighting/window_beam_day.png', 'dusk': 'lighting/window_beam_dusk.png',
                               'night': 'lighting/window_beam_moon.png'}}],
    }

    w = lambda n, v: json.dump(v, open(os.path.join(DATA_COZINHA, n), 'w', encoding='utf-8'),
                               ensure_ascii=False, indent=1)
    w('scene.json', scene)
    w('objects.json', {'objects': objects, 'shadows': shadows})
    w('animations.json', {'animations': anims})
    w('lights.json', lights)


def build_casa_patch():
    """O que muda na sala: o vão da porta na parede da direita, que leva à cozinha."""
    extra = {
        'schema': 'steve_world/objects_extra@1',
        'note': 'Gerado por tools/build_cozinha.py: a passagem da sala para a cozinha (data/cozinha).',
        'objects': [obj('passagem_cozinha', 'Passagem para a cozinha', 'furniture/passagem_cozinha.png', (16, 32), 1,
                        (240, PASSAGEM_Y[0]), 0, layer='wall_mounted', tipo='decor')],
        'static_collision_replace': {'wall_east': [r for r in paredes('leste') if r['id'].startswith('wall_east')]},
    }
    with open(os.path.join(DATA, 'objects_cozinha.json'), 'w', encoding='utf-8') as f:
        json.dump(extra, f, indent=1, ensure_ascii=False)


def main():
    build_bancada(); build_mesa(); build_cadeira(); build_comida()
    build_floor(); build_walls(); build_passagens()
    build_geladeira(); build_despensa(); build_panelas(); build_tapete(); build_lixeira()
    build_cozinha_data()
    build_casa_patch()
    print('cozinha: sprites em assets/, cenário em data/cozinha e a passagem da sala em data/objects_cozinha.json')


if __name__ == '__main__':
    main()
