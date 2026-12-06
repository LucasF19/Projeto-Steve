#!/usr/bin/env python3
"""O mercadinho do bairro: sprites (mesma paleta e estilo da casa) e data/mercado/*.json.

    python casa/tools/build_mercado.py

Os produtos vêm de steve/mercado.py (o mesmo catálogo que o cérebro usa): cada um ganha
um ícone 10x10 e um efeito de "pegar" (o ícone subindo por cima do Steve).
"""
import json
import sys
from common import *

sys.path.insert(0, os.path.abspath(os.path.join(ROOT, '..')))
from steve.mercado import PRODUTOS, SECOES          # noqa: E402

DATA = os.path.join(ROOT, 'data', 'mercado')

# cores do mercadinho (além da paleta da casa)
M = {k: C(v) for k, v in {
    'mint0': '5f9c86', 'mint1': '8cc2aa', 'mint2': 'b5dcc8', 'mint3': 'd6efe2',
    'cream0': 'cfc2a6', 'cream1': 'e9dfc8', 'cream2': 'f6efdf',
    'tile0': 'b9d6c6', 'tile1': 'cbe3d5',
    'metal0': '6d7690', 'metal1': '9aa3bb', 'metal2': 'd3d8e4',
    'red0': '8f2a2a', 'red1': 'd6453c', 'red2': 'f08a6c',
    'glass0': '7fb7d8', 'glass1': 'b8e1f5', 'glass2': 'e8f7ff',
    'capi0': '6b4428', 'capi1': '9a6a40', 'capi2': 'c4925e', 'capi3': 'deb684',
    'apron0': '1f6b4f', 'apron1': '2f9e6e', 'apron2': '6fd19f',
    'yel0': 'c8901e', 'yel1': 'ffc93a', 'yel2': 'ffe58a',
}.items()}

FONT = {
    'M': ['10001', '11011', '10101', '10001', '10001'], 'N': ['1001', '1101', '1011', '1001', '1001'],
    'E': ['111', '100', '110', '100', '111'], 'R': ['110', '101', '110', '101', '101'],
    'C': ['011', '100', '100', '100', '011'], 'A': ['010', '101', '111', '101', '101'],
    'D': ['110', '101', '101', '101', '110'], 'I': ['111', '010', '010', '010', '111'],
    'H': ['101', '101', '111', '101', '101'], 'O': ['010', '101', '101', '101', '010'],
    'X': ['101', '101', '010', '101', '101'], 'P': ['110', '101', '110', '100', '100'],
}


def texto(d, x, y, s, col):
    for ch in s:
        g = FONT[ch]
        for j, row in enumerate(g):
            for i, b in enumerate(row):
                if b == '1':
                    d.point((x + i, y + j), fill=col)
        x += len(g[0]) + 1


def largura_texto(s):
    return sum(len(FONT[c][0]) + 1 for c in s) - 1


def hexc(h):
    return C(h)


def rect(x, y, w, h):
    return {'x': x, 'y': y, 'w': w, 'h': h}


# ----------------------------------------------------------------------------
# ÍCONES DOS PRODUTOS (10x10)
# ----------------------------------------------------------------------------

def icone(prod):
    im = new(10, 10); d = ImageDraw.Draw(im)
    c1, c2 = (hexc(c) for c in prod['cores'])
    f = prod['forma']
    if f == 'fruta':
        d.ellipse([1, 2, 8, 9], fill=c1)
        d.point((3, 4), fill=P['white']); d.point((3, 5), fill=lerp(c1, P['white'], .5))
        d.line([5, 0, 5, 2], fill=P['w1']); d.line([6, 1, 7, 1], fill=c2)
    elif f == 'banana':
        for i, (x, y) in enumerate(((1, 3), (2, 5), (3, 6), (5, 7), (7, 6), (8, 4))):
            d.rectangle([x, y, x + 1, y + 1], fill=c1)
        d.line([2, 4, 7, 5], fill=lerp(c1, P['white'], .4))
        d.point((1, 2), fill=c2); d.point((9, 3), fill=c2)
    elif f == 'cenoura':
        d.polygon([(2, 3), (7, 3), (5, 9)], fill=c1)
        d.line([3, 5, 5, 5], fill=lerp(c1, P['ink'], .3)); d.line([4, 7, 5, 7], fill=lerp(c1, P['ink'], .3))
        d.line([3, 0, 4, 2], fill=c2); d.line([6, 0, 5, 2], fill=c2); d.point((5, 1), fill=c2)
    elif f == 'batata':
        d.ellipse([1, 2, 9, 8], fill=c1)
        d.point((3, 4), fill=c2); d.point((6, 6), fill=c2); d.point((7, 3), fill=c2)
    elif f == 'folhas':
        d.ellipse([0, 2, 9, 9], fill=c2)
        d.ellipse([2, 1, 7, 7], fill=c1)
        d.line([4, 3, 5, 8], fill=lerp(c1, P['white'], .5))
    elif f == 'pacote':
        d.rectangle([2, 1, 7, 9], fill=c1)
        d.line([2, 1, 7, 1], fill=lerp(c1, P['ink'], .25))
        d.rectangle([2, 4, 7, 6], fill=c2)
        d.point((3, 2), fill=P['white'] if c1 != P['white'] else P['grey'])
    elif f == 'garrafa':
        d.rectangle([4, 0, 5, 2], fill=c2)
        d.rectangle([3, 3, 6, 9], fill=c1)
        d.rectangle([3, 5, 6, 7], fill=c2); d.point((4, 4), fill=P['white'])
    elif f == 'caixinha':
        d.polygon([(2, 2), (5, 0), (7, 2)], fill=lerp(c1, P['ink'], .15))
        d.rectangle([2, 2, 7, 9], fill=c1)
        d.rectangle([2, 5, 7, 7], fill=c2); d.line([2, 2, 2, 9], fill=lerp(c1, P['ink'], .2))
    elif f == 'ovos':
        d.rectangle([0, 4, 9, 8], fill=c2)
        for x in (1, 4, 7):
            d.ellipse([x, 2, x + 2, 5], fill=c1)
        d.line([0, 8, 9, 8], fill=lerp(c2, P['ink'], .3))
    elif f == 'queijo':
        d.polygon([(0, 8), (9, 8), (9, 3), (2, 5)], fill=c1)
        d.line([2, 5, 9, 3], fill=c2); d.point((5, 6), fill=c2); d.point((7, 7), fill=c2)
    elif f == 'bloco':
        d.rectangle([1, 3, 8, 8], fill=c1)
        d.rectangle([1, 3, 8, 4], fill=c2); d.point((2, 6), fill=P['white'])
    elif f == 'copinho':
        d.polygon([(2, 2), (7, 2), (6, 9), (3, 9)], fill=c1)
        d.rectangle([2, 1, 7, 2], fill=c2); d.point((4, 5), fill=P['white'])
    elif f == 'pao':
        d.ellipse([0, 3, 9, 8], fill=c1)
        for x in (3, 5, 7):
            d.line([x - 1, 4, x, 6], fill=c2)
        d.point((2, 4), fill=lerp(c1, P['white'], .4))
    elif f == 'bolinhas':
        for x, y in ((1, 4), (5, 4), (3, 1)):
            d.ellipse([x, y, x + 3, y + 3], fill=c1)
            d.point((x + 1, y + 1), fill=lerp(c1, P['white'], .5))
        d.point((2, 8), fill=c2); d.point((6, 8), fill=c2)
    elif f == 'bolo':
        d.ellipse([0, 4, 9, 9], fill=c2)
        d.ellipse([0, 2, 9, 7], fill=c1)
        d.ellipse([3, 4, 6, 5], fill=lerp(c1, P['white'], .4))
    elif f == 'barra':
        d.rectangle([0, 3, 9, 8], fill=c1)
        d.rectangle([5, 3, 9, 8], fill=c2)
        d.line([1, 5, 4, 5], fill=lerp(c1, P['ink'], .4)); d.line([2, 4, 2, 7], fill=lerp(c1, P['ink'], .4))
    elif f == 'pote':
        d.rectangle([2, 1, 7, 2], fill=c2)
        d.rectangle([1, 3, 8, 9], fill=c1)
        d.rectangle([2, 5, 7, 7], fill=P['paper']); d.point((2, 4), fill=P['white'])
    else:
        d.rectangle([1, 1, 8, 8], fill=c1)
    return outline_inplace(im, P['ink']) if f not in ('banana',) else outline_inplace(im, P['ink'])


def fx_pegar(ic):
    """6 quadros 12x22: o produto sobe por cima do Steve, brilha e some."""
    frames = []
    for k, (dy, alpha, brilho) in enumerate(((12, 255, 0), (8, 255, 1), (5, 255, 2), (3, 255, 0),
                                              (2, 200, 0), (1, 110, 0))):
        f = new(12, 22)
        i = ic.copy()
        if alpha < 255:
            a = i.getchannel('A').point(lambda v: v * alpha // 255); i.putalpha(a)
        f.alpha_composite(i, (1, dy))
        if brilho:
            d = ImageDraw.Draw(f)
            for x, y in ((0, dy), (11, dy + 2), (10, dy - 1)):
                if 0 <= y < 22:
                    d.point((x, y), fill=P['l1'] if brilho == 1 else P['white'])
        frames.append(f)
    return frames


# ----------------------------------------------------------------------------
# CENÁRIO
# ----------------------------------------------------------------------------
WIN = (206, 8, 28, 22)         # janelinha do canto: mostra o dia lá fora


def build_floor():
    im = new(SCENE_W, SCENE_H); d = ImageDraw.Draw(im)
    for ty in range(0, SCENE_H, 16):
        for tx in range(0, SCENE_W, 16):
            c = M['cream2'] if (tx // 16 + ty // 16) % 2 == 0 else M['tile1']
            d.rectangle([tx, ty, tx + 15, ty + 15], fill=c)
            d.line([tx, ty + 15, tx + 15, ty + 15], fill=lerp(c, P['ink'], .08))
            d.line([tx + 15, ty, tx + 15, ty + 15], fill=lerp(c, P['ink'], .08))
            d.point((tx + 3, ty + 3), fill=lerp(c, P['white'], .6))        # brilho do piso encerado
    # sombras suaves embaixo dos móveis
    sh = new(SCENE_W, SCENE_H); ds = ImageDraw.Draw(sh)
    for box in ((18, 62, 86, 68), (94, 62, 146, 68), (150, 62, 210, 68),         # parede do fundo
                (100, 131, 166, 137), (22, 131, 72, 137), (166, 183, 234, 189),  # gôndola, banca, caixa
                (84, 193, 101, 196)):
        ds.rectangle(box, fill=(16, 20, 31, 46))
    im.alpha_composite(sh)
    # a parede de cima fica por conta do walls.png (e o céu da janela aparece por baixo dele)
    ImageDraw.Draw(im).rectangle([0, 0, SCENE_W - 1, 40], fill=(0, 0, 0, 0))
    save(im, 'background/mercado_floor.png')


def build_walls():
    base = load('background/walls.png')
    im = base.copy(); d = ImageDraw.Draw(im)
    x0, x1 = 16, 239
    d.rectangle([x0, 4, x1, 6], fill=M['mint0'])
    d.rectangle([x0, 7, x1, 31], fill=M['mint2'])
    for x in range(x0, x1, 8):                         # azulejo meia-parede
        d.line([x, 7, x, 31], fill=M['mint1'] if x % 16 else lerp(M['mint2'], M['mint1'], .5))
    for y in (15, 23):
        d.line([x0, y, x1, y], fill=lerp(M['mint2'], M['mint1'], .5))
    d.line([x0, 32, x1, 32], fill=P['white'])          # faixa
    d.rectangle([x0, 33, x1, 35], fill=M['red1']); d.line([x0, 35, x1, 35], fill=M['red0'])
    d.rectangle([x0, 36, x1, 43], fill=M['mint1'])
    for x in range(x0 + 4, x1, 12):
        d.rectangle([x, 37, x + 8, 42], outline=M['mint0'])
    d.rectangle([x0, 44, x1, 47], fill=M['cream0']); d.line([x0, 47, x1, 47], fill=P['w1'])

    # letreiro "MERCADINHO"
    s = 'MERCADINHO'
    lw = largura_texto(s)
    bx = 128 - (lw + 8) // 2
    d.rectangle([bx, 2, bx + lw + 7, 13], fill=M['red1'])
    d.rectangle([bx, 2, bx + lw + 7, 13], outline=M['red0'])
    d.line([bx + 1, 3, bx + lw + 6, 3], fill=M['red2'])
    texto(d, bx + 4, 6, s, P['white'])
    for x in (bx + 2, bx + lw + 5):                    # parafusos
        d.point((x, 11), fill=M['red0'])

    # janelinha (o céu aparece por trás do buraco)
    wx, wy, ww, wh = WIN
    d.rectangle([wx - 3, wy - 3, wx + ww + 2, wy + wh + 3], fill=P['w2'])
    d.rectangle([wx - 3, wy - 3, wx + ww + 2, wy + wh + 3], outline=P['w0'])
    d.line([wx - 2, wy + wh + 3, wx + ww + 1, wy + wh + 3], fill=P['w3'])
    d.rectangle([wx, wy, wx + ww - 1, wy + wh - 1], fill=(0, 0, 0, 0))
    d.line([wx + ww // 2, wy, wx + ww // 2, wy + wh - 1], fill=P['w2'])      # caixilhos
    d.line([wx, wy + wh // 2, wx + ww - 1, wy + wh // 2], fill=P['w2'])
    d.line([wx + ww // 2 + 1, wy, wx + ww // 2 + 1, wy + wh - 1], fill=P['w1'])
    # cartaz de ofertas
    d.rectangle([20, 8, 33, 27], fill=M['yel1']); d.rectangle([20, 8, 33, 27], outline=M['yel0'])
    d.rectangle([22, 10, 31, 14], fill=M['red1'])
    for y in (17, 20, 23):
        d.line([22, y, 30 - (y % 3), y], fill=M['yel0'])
    save(im, 'background/mercado_walls.png')
    return im


def caixote(d, x, y, w, h, cor):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=P['w3'])
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=P['w1'])
    d.line([x + 1, y + h // 2, x + w - 2, y + h // 2], fill=P['w2'])
    d.line([x + 1, y + 1, x + w - 2, y + 1], fill=P['w4'])


def build_banca():
    """Banca do hortifrúti: caixotes inclinados cheios de frutas e verduras (48x34)."""
    im = new(48, 34); d = ImageDraw.Draw(im)
    # pés e base
    d.rectangle([1, 16, 46, 33], fill=P['w2']); d.rectangle([1, 16, 46, 33], outline=P['w0'])
    d.line([2, 17, 45, 17], fill=P['w3'])
    for x in (4, 20, 36):
        d.rectangle([x, 21, x + 8, 30], outline=P['w1'])
    # tampo inclinado com 6 compartimentos (2 fileiras)
    d.rectangle([0, 1, 47, 17], fill=P['w1'])
    cores = [('ffd84a', 'banana'), ('e2423f', 'maca'), ('ff9a2e', 'laranja'),
             ('e8503a', 'tomate'), ('ff8a2a', 'cenoura'), ('6fb86a', 'alface')]
    for i, (hx, nome) in enumerate(cores):
        cx, cy = 1 + (i % 3) * 16, 2 + (i // 3) * 8
        d.rectangle([cx, cy, cx + 14, cy + 6], fill=P['w0'])
        c = hexc(hx)
        if nome == 'banana':
            for k in range(3):
                d.line([cx + 1 + k * 4, cy + 2, cx + 4 + k * 4, cy + 4], fill=c)
                d.line([cx + 1 + k * 4, cy + 3, cx + 4 + k * 4, cy + 5], fill=lerp(c, P['ink'], .2))
        elif nome == 'cenoura':
            for k in range(4):
                d.line([cx + 1 + k * 3, cy + 1, cx + 3 + k * 3, cy + 5], fill=c)
                d.point((cx + 1 + k * 3, cy + 1), fill=P['g2'])
        elif nome == 'alface':
            for k in range(3):
                d.ellipse([cx + k * 5, cy, cx + k * 5 + 5, cy + 6], fill=P['g2'])
                d.point((cx + 2 + k * 5, cy + 2), fill=P['g1'])
        else:
            for k in range(5):
                for j in range(2):
                    px, py = cx + 1 + k * 3 - (j % 2), cy + 1 + j * 3
                    d.rectangle([px, py, px + 2, py + 2], fill=c)
                    d.point((px, py), fill=lerp(c, P['white'], .5))
    # plaquinhas de preço
    for x in (4, 20, 36):
        d.rectangle([x, 13, x + 7, 16], fill=P['paper']); d.line([x + 1, 14, x + 5, 14], fill=M['red1'])
    save(edge(im, P['w0']), 'mercado/banca.png')


def produtos_na_prateleira(d, x, y, w, secao, alt=7, seed=0):
    """Fileira de embalagens com as cores dos produtos da seção."""
    itens = [p for p in PRODUTOS if p['secao'] == secao]
    rng = random.Random(seed)
    cx = x
    while cx < x + w - 3:
        p = itens[rng.randrange(len(itens))]
        c1, c2 = (hexc(c) for c in p['cores'])
        larg = rng.choice((3, 4, 4, 5))
        h = alt - rng.randrange(3)
        if cx + larg > x + w:
            break
        d.rectangle([cx, y + alt - h, cx + larg - 1, y + alt - 1], fill=c1)
        d.line([cx, y + alt - h + h // 2, cx + larg - 1, y + alt - h + h // 2], fill=c2)
        d.line([cx + larg - 1, y + alt - h, cx + larg - 1, y + alt - 1], fill=lerp(c1, P['ink'], .3))
        cx += larg + (1 if rng.random() < 0.3 else 0)


def build_prateleira():
    """Prateleira da mercearia, encostada na parede (64x46)."""
    im = new(64, 46); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 63, 45], fill=M['metal1'])
    d.rectangle([2, 2, 61, 42], fill=M['metal0'])
    for i, y in enumerate((3, 14, 25)):
        produtos_na_prateleira(d, 3, y, 58, 'mercearia', alt=9, seed=i)
        d.rectangle([2, y + 9, 61, y + 10], fill=M['metal2'])
        d.line([2, y + 11, 61, y + 11], fill=M['metal0'])
        for x in range(6, 60, 14):                                   # etiquetas de preço
            d.rectangle([x, y + 9, x + 4, y + 10], fill=M['yel1'])
    d.rectangle([0, 36, 63, 45], fill=M['red1'])                      # base vermelha (rodapé)
    d.line([0, 36, 63, 36], fill=M['red2']); d.line([0, 45, 63, 45], fill=M['red0'])
    save(edge(im, P['ink']), 'mercado/prateleira.png')


def build_geladeira():
    """Geladeira de laticínios (48x46). Quadro 0: fechada; 1: porta aberta (pegando algo)."""
    frames = []
    for aberta in (0, 1):
        im = new(48, 46); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 47, 45], fill=P['white'])
        d.rectangle([0, 0, 47, 5], fill=M['glass0'])                   # faixa luminosa
        d.line([2, 2, 45, 2], fill=M['glass2'])
        d.rectangle([2, 7, 45, 38], fill=M['metal0'])
        for i, y in enumerate((8, 18, 28)):
            produtos_na_prateleira(d, 3, y, 42, 'laticinios', alt=8, seed=10 + i)
            d.line([3, y + 8, 44, y + 8], fill=M['metal2'])
        for px in (2, 24):                                             # duas portas de vidro
            if aberta and px == 24:
                d.rectangle([24, 7, 45, 38], fill=(160, 210, 240, 70))
                d.rectangle([42, 6, 47, 40], fill=M['metal2']); d.rectangle([42, 6, 47, 40], outline=M['metal1'])
                continue
            vidro = new(48, 46); dv = ImageDraw.Draw(vidro)
            dv.rectangle([px, 7, px + 21, 38], fill=(190, 228, 250, 80))
            dv.line([px + 3, 9, px + 9, 15], fill=(255, 255, 255, 150))
            dv.line([px + 3, 12, px + 6, 15], fill=(255, 255, 255, 110))
            im.alpha_composite(vidro); d = ImageDraw.Draw(im)
            d.rectangle([px, 7, px + 21, 38], outline=M['metal1'])
            d.line([px + (19 if px == 2 else 2), 18, px + (19 if px == 2 else 2), 26], fill=M['metal2'])
        d.rectangle([0, 39, 47, 45], fill=M['metal1'])
        for x in range(4, 44, 4):
            d.line([x, 41, x, 44], fill=M['metal0'])
        frames.append(edge(im, P['ink']))
    save(hstack(frames), 'mercado/geladeira.png')


def build_padaria():
    """Balcão da padaria: vitrine de vidro com pães e um cesto em cima (56x40)."""
    im = new(56, 40); d = ImageDraw.Draw(im)
    # parede de trás com prateleira de pães
    d.rectangle([2, 0, 53, 14], fill=P['w2']); d.rectangle([2, 0, 53, 14], outline=P['w0'])
    d.line([3, 7, 52, 7], fill=P['w1'])
    for i, x in enumerate(range(4, 50, 7)):
        d.ellipse([x, 2, x + 6, 6], fill=hexc('e0a458')); d.line([x + 2, 3, x + 4, 5], fill=hexc('b8742e'))
        d.ellipse([x + 1, 9, x + 5, 13], fill=hexc('f2c35a') if i % 2 else hexc('e8b84a'))
    # vitrine
    d.rectangle([0, 15, 55, 39], fill=P['w3']); d.rectangle([0, 15, 55, 39], outline=P['w0'])
    d.rectangle([3, 17, 52, 29], fill=M['cream2'])
    for i, x in enumerate(range(5, 50, 8)):                            # pães de queijo, bolo, broas
        if i == 2:
            d.ellipse([x - 1, 21, x + 9, 28], fill=hexc('c8913a')); d.ellipse([x - 1, 20, x + 9, 26], fill=hexc('f2c35a'))
        else:
            for k in range(3):
                d.ellipse([x + k * 2, 24 - (k % 2) * 2, x + k * 2 + 3, 27 - (k % 2) * 2], fill=hexc('f2c35a'))
    vidro = new(56, 40); ImageDraw.Draw(vidro).rectangle([3, 17, 52, 29], fill=(200, 235, 255, 70))
    im.alpha_composite(vidro); d = ImageDraw.Draw(im)
    d.line([5, 18, 12, 18], fill=P['white']); d.line([30, 18, 33, 18], fill=P['white'])
    d.rectangle([0, 30, 55, 39], fill=P['w2']); d.line([1, 30, 54, 30], fill=P['w4'])
    for x in (4, 22, 40):
        d.rectangle([x, 32, x + 11, 37], outline=P['w1'])
    # cesto de pão francês em cima
    d.ellipse([36, 11, 52, 18], fill=P['w1'])
    for x in (38, 42, 46):
        d.ellipse([x, 10, x + 5, 14], fill=hexc('e0a458')); d.point((x + 2, 11), fill=hexc('ffe2a0'))
    save(edge(im, P['w0']), 'mercado/padaria.png')


def build_gondola():
    """Gôndola baixa no meio da loja: doces, café e chás (64x30)."""
    im = new(64, 30); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 63, 29], fill=M['metal1'])
    d.rectangle([1, 1, 62, 10], fill=M['metal0'])                       # parte de cima (vista de cima)
    produtos_na_prateleira(d, 2, 2, 60, 'doces', alt=8, seed=21)
    d.rectangle([1, 11, 62, 12], fill=M['metal2'])
    d.rectangle([1, 13, 62, 23], fill=M['metal0'])                      # frente
    produtos_na_prateleira(d, 2, 14, 60, 'doces', alt=9, seed=22)
    d.rectangle([1, 23, 62, 24], fill=M['metal2'])
    for x in range(5, 60, 13):
        d.rectangle([x, 23, x + 4, 24], fill=M['yel1'])
    d.rectangle([0, 25, 63, 29], fill=M['red1']); d.line([0, 29, 63, 29], fill=M['red0'])
    d.line([0, 25, 63, 25], fill=M['red2'])
    save(edge(im, P['ink']), 'mercado/gondola.png')


def capivara(d, x, y, k, passando):
    """A Dona Cida, capivara do caixa, de avental verde (cabeça e ombros, ~20x24)."""
    by = y + (1 if k == 1 else 0)
    # corpo + avental
    d.rounded_rectangle([x + 1, by + 12, x + 19, by + 26], radius=4, fill=M['capi1'])
    d.rectangle([x + 4, by + 15, x + 16, by + 26], fill=M['apron1'])
    d.line([x + 4, by + 15, x + 16, by + 15], fill=M['apron2'])
    d.line([x + 6, by + 12, x + 6, by + 15], fill=M['apron0']); d.line([x + 14, by + 12, x + 14, by + 15], fill=M['apron0'])
    d.rectangle([x + 12, by + 18, x + 15, by + 20], fill=P['white'])       # crachá
    d.point((x + 13, by + 19), fill=M['red1'])
    # cabeça (focinho largo de capivara)
    d.rounded_rectangle([x + 2, by + 1, x + 18, by + 13], radius=5, fill=M['capi2'])
    d.rounded_rectangle([x + 4, by + 7, x + 16, by + 14], radius=3, fill=M['capi1'])
    d.line([x + 5, by + 2, x + 15, by + 2], fill=M['capi3'])
    d.rectangle([x + 3, by, x + 5, by + 2], fill=M['capi1']); d.rectangle([x + 15, by, x + 17, by + 2], fill=M['capi1'])
    d.point((x + 4, by + 1), fill=M['capi0']); d.point((x + 16, by + 1), fill=M['capi0'])
    if k == 2:                                                              # piscando
        d.line([x + 6, by + 5, x + 7, by + 5], fill=M['capi0']); d.line([x + 13, by + 5, x + 14, by + 5], fill=M['capi0'])
    else:
        d.rectangle([x + 6, by + 4, x + 7, by + 5], fill=P['ink']); d.rectangle([x + 13, by + 4, x + 14, by + 5], fill=P['ink'])
        d.point((x + 6, by + 4), fill=P['white']); d.point((x + 13, by + 4), fill=P['white'])
    d.rectangle([x + 8, by + 8, x + 12, by + 10], fill=M['capi0'])         # nariz
    d.point((x + 9, by + 9), fill=M['capi1']); d.point((x + 11, by + 9), fill=M['capi1'])
    d.point((x + 4, by + 9), fill=P['r2']); d.point((x + 16, by + 9), fill=P['r2'])    # bochechas
    # braço
    if passando:
        ax = (x - 6, x - 9, x - 12, x - 9)[k]
        d.rounded_rectangle([ax, by + 17, x + 3, by + 21], radius=2, fill=M['capi1'])
        d.ellipse([ax - 1, by + 16, ax + 3, by + 21], fill=M['capi2'])
    else:
        d.rounded_rectangle([x, by + 15, x + 3, by + 24], radius=2, fill=M['capi1'])


def build_caixa():
    """Caixa: balcão com esteira, registradora e a capivara atrás (64x56).
    Quadros 0..3: esperando (respira e pisca); 4..7: passando as compras (bip!)."""
    frames = []
    for modo in (0, 1):
        for k in range(4):
            im = new(64, 56); d = ImageDraw.Draw(im)
            capivara(d, 40, 4, k if not modo else k, modo)
            # tampo do balcão (visto de cima)
            d.rectangle([0, 28, 63, 37], fill=M['cream1'])
            d.line([0, 28, 63, 28], fill=P['white'])
            d.rectangle([2, 30, 30, 35], fill=P['night'])                    # esteira
            off = (k * 2) % 4 if modo else 0
            for x in range(3 + off, 30, 4):
                d.line([x, 30, x, 35], fill=P['slate'])
            d.rectangle([32, 30, 39, 35], fill=M['metal0'])                  # leitor
            d.rectangle([33, 31, 38, 34], fill=M['red1'] if (modo and k % 2) else M['red0'])
            # registradora
            d.rectangle([22, 18, 36, 29], fill=M['metal1']); d.rectangle([22, 18, 36, 29], outline=P['ink'])
            d.rectangle([24, 20, 34, 24], fill=hexc('1d3b2a'))
            dig = M['apron2'] if not modo or k % 2 == 0 else M['yel2']
            for x in range(25, 34, 2):
                d.point((x, 22), fill=dig)
            d.line([24, 26, 34, 26], fill=M['metal2']); d.line([24, 27, 34, 27], fill=M['metal0'])
            # frente do balcão
            d.rectangle([0, 38, 63, 55], fill=M['mint1'])
            d.line([0, 38, 63, 38], fill=M['mint0'])
            d.rectangle([3, 41, 60, 52], fill=M['mint2'])
            texto(d, 32 - largura_texto('CAIXA') // 2, 42, 'CAIXA', M['mint0'])
            d.rectangle([3, 49, 60, 50], fill=M['red1'])                     # faixa da marca
            d.line([0, 55, 63, 55], fill=M['mint0'])
            if modo and k % 2:                                                  # bip!
                d.point((35, 27), fill=M['red2']); d.point((37, 26), fill=M['red2'])
            frames.append(edge(im, P['ink']))
    save(hstack(frames), 'mercado/caixa.png')


def build_porta():
    """Porta automática de vidro na parede de baixo (32x16): 0 fechada .. 3 aberta."""
    frames = []
    for k in range(4):
        im = new(32, 16); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 31, 15], fill=M['metal0'])
        abertura = (0, 4, 9, 14)[k]
        d.rectangle([1, 1, 30, 14], fill=M['cream2'])                      # piso de fora
        d.rectangle([1, 9, 30, 14], fill=M['metal1'])
        for lado in (0, 1):
            x0 = 1 + (-abertura if lado == 0 else 15 + abertura)
            x1 = x0 + 14
            x0, x1 = max(1, x0), min(30, x1)
            if x1 - x0 < 1:
                continue
            d.rectangle([x0, 1, x1, 14], fill=M['glass1'])
            d.rectangle([x0, 1, x1, 14], outline=M['metal1'])
            if x1 - x0 > 5:
                d.line([x0 + 2, 3, x0 + 5, 6], fill=M['glass2'])
        d.rectangle([0, 0, 31, 15], outline=P['ink'])
        frames.append(im)
    save(hstack(frames), 'mercado/porta.png')


def build_cestas():
    """Pilha de cestinhas vermelhas com alça (18x18)."""
    im = new(18, 18); d = ImageDraw.Draw(im)
    for i, y in enumerate((9, 6, 3)):                     # três cestas encaixadas
        d.polygon([(1, y), (16, y), (14, y + 8), (3, y + 8)], fill=M['red1'])
        d.line([1, y, 16, y], fill=M['red2'])
        if i == 2:                                        # a de cima: vê-se o fundo e as frestas
            d.rectangle([3, y + 1, 14, y + 3], fill=M['red0'])
            for x in range(4, 14, 3):
                d.point((x, y + 5), fill=M['red0']); d.point((x + 1, y + 6), fill=M['red0'])
    d.line([4, 3, 4, 0], fill=P['night']); d.line([13, 3, 13, 0], fill=P['night'])     # alças
    d.line([4, 0, 13, 0], fill=P['slate'])
    save(outline_inplace(edge(im, M['red0']), (0, 0, 0, 0)), 'mercado/cestas.png')


def build_tapete():
    im = new(32, 10); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 31, 9], fill=M['apron0'])
    d.rectangle([2, 2, 29, 7], fill=M['apron1'])
    for x in range(4, 28, 3):
        d.line([x, 3, x, 6], fill=M['apron0'])
    save(im, 'mercado/tapete.png')


def build_sacola():
    """Sacolinha de papel que o Steve carrega (11x12): 0 vazia .. 3 cheia."""
    frames = []
    for k in range(4):
        im = new(11, 12); d = ImageDraw.Draw(im)
        if k >= 1:
            d.line([3, 0, 4, 4], fill=P['g2']); d.line([4, 0, 4, 4], fill=P['g1'])            # verdura
        if k >= 2:
            d.line([6, 0, 8, 4], fill=hexc('e0a458')); d.line([7, 0, 9, 4], fill=hexc('b8742e'))  # pão
        if k >= 3:
            d.rectangle([1, 2, 3, 4], fill=P['white']); d.point((2, 3), fill=P['b1'])            # leite
        d.rectangle([1, 4, 9, 11], fill=P['cardboard'])
        d.line([1, 4, 9, 4], fill=P['w4'] if k == 0 else lerp(P['cardboard'], P['ink'], .3))
        d.line([9, 5, 9, 11], fill=lerp(P['cardboard'], P['ink'], .25))
        d.rectangle([4, 7, 6, 8], fill=M['red1'])                          # selinho do mercado
        frames.append(outline_inplace(im, P['w0']))
    save(hstack(frames), 'mercado/sacola.png')


# ----------------------------------------------------------------------------
# DADOS
# ----------------------------------------------------------------------------

def obj(id_, nome, sprite, frame_size, frames, pos, sort_y, collision=None, states=None, default='default',
        layer='sorted', interaction=None, **extra):
    o = {'id': id_, 'name': nome, 'type': 'interactive' if interaction else 'decor', 'render_layer': layer,
         'sprite': {'file': sprite, 'frame_size': list(frame_size), 'frames': frames},
         'position': {'x': pos[0], 'y': pos[1]}, 'sort_y': sort_y, 'collision': collision,
         'states': states or {'default': {'frame': 0}}, 'default_state': default}
    if interaction:
        o['interaction'] = interaction
    o.update(extra)
    return o


def acoes_secao(anim_pegar=None):
    pegar = {'name': 'pegar', 'label': 'Pegar um produto', 'steve_anim': 'interact'}
    if anim_pegar:
        pegar['animation'] = anim_pegar
    return [pegar, {'name': 'olhar', 'label': 'Olhar os produtos', 'steve_anim': 'look'}]


def interacao(stand, hitbox, acoes, facing='up'):
    return {'hitbox': hitbox, 'facing': facing, 'stand_point': {'x': stand[0], 'y': stand[1]}, 'actions': acoes}


def build_data():
    os.makedirs(DATA, exist_ok=True)
    scene = {
        'name': 'Mercadinho do bairro',
        'tile': 16, 'size': {'w': SCENE_W, 'h': SCENE_H}, 'scale_hint': 3,
        'spawn': {'x': 128, 'y': 196, 'facing': 'up'},
        'herda_animacoes': True,         # usa também as animações da casa (fx_interact, planta, zzz)
        'static_collision': [
            {'id': 'wall_north', 'x': 0, 'y': 0, 'w': 256, 'h': 50},
            {'id': 'wall_west', 'x': 0, 'y': 0, 'w': 16, 'h': 224},
            {'id': 'wall_east', 'x': 240, 'y': 0, 'w': 16, 'h': 224},
            {'id': 'wall_south_left', 'x': 0, 'y': 208, 'w': 112, 'h': 16},
            {'id': 'wall_south_right', 'x': 144, 'y': 208, 'w': 112, 'h': 16},
        ],
        'background': [{'id': 'floor', 'sprite': 'background/mercado_floor.png', 'z': 'floor'},
                       {'id': 'walls', 'sprite': 'background/mercado_walls.png', 'z': 'walls'}],
        'render_order': ['sky', 'floor', 'walls', 'shadows', 'floor_decor', 'wall_mounted', 'sorted',
                         'overhead', 'lighting', 'hud'],
        'windows': [{'id': 'janela_mercado', 'hole': list(WIN), 'vista_x': 16}],
        'sky': {k: {'sky': f'background/sky_{k}.png', 'clouds': f'animations/window_clouds_{k}.png',
                    'scenery_anim': f'window_scenery_{k}'} for k in ('day', 'dusk', 'night')},
        'clouds': {'speed_px_per_s': 1.5, 'size': [88, 10], 'y': 3},
        'secoes': {s: {'nome': n, 'objeto': o} for s, (n, o) in SECOES.items()},
    }

    caixa_states = {'livre': {'animation': 'caixa_livre'}, 'passando': {'animation': 'caixa_passando'}}
    objetos = [
        obj('prateleira_mercearia', 'Prateleira da mercearia', 'mercado/prateleira.png', (64, 46), 1, (20, 18), 64,
            collision=rect(0, 34, 64, 12),
            interaction=interacao((52, 76), rect(0, 40, 64, 34), acoes_secao())),
        obj('geladeira', 'Geladeira de laticínios', 'mercado/geladeira.png', (48, 46), 2, (96, 18), 64,
            collision=rect(0, 34, 48, 12),
            interaction=interacao((120, 76), rect(0, 40, 48, 34), acoes_secao('geladeira_pegar'))),
        obj('balcao_padaria', 'Balcão da padaria', 'mercado/padaria.png', (56, 40), 1, (150, 24), 64,
            collision=rect(0, 26, 56, 14),
            interaction=interacao((178, 76), rect(0, 34, 56, 34), acoes_secao())),
        obj('gondola', 'Gôndola de doces e café', 'mercado/gondola.png', (64, 30), 1, (100, 104), 134,
            collision=rect(0, 12, 64, 18),
            interaction=interacao((132, 146), rect(0, 20, 64, 30), acoes_secao())),
        obj('banca_hortifruti', 'Banca do hortifrúti', 'mercado/banca.png', (48, 34), 1, (22, 100), 134,
            collision=rect(0, 14, 48, 20),
            interaction=interacao((46, 146), rect(0, 24, 48, 28), acoes_secao())),
        obj('caixa', 'Caixa (Dona Cida)', 'mercado/caixa.png', (64, 56), 8, (168, 130), 186,
            collision=rect(0, 26, 64, 30), states=caixa_states, default='livre',
            interaction=interacao((186, 197), rect(-4, 50, 50, 22), [
                {'name': 'passar', 'label': 'Passar as compras', 'from': 'livre', 'to': 'passando',
                 'steve_anim': 'interact'},
                {'name': 'encerrar', 'label': 'Pagar', 'from': 'passando', 'to': 'livre', 'steve_anim': 'interact',
                 'fx': {'anim': 'fx_heart', 'x': 44, 'y': -8}},
                {'name': 'cumprimentar', 'label': 'Cumprimentar a Dona Cida', 'steve_anim': 'interact'},
            ])),
        obj('porta_mercado', 'Porta automática', 'mercado/porta.png', (32, 16), 4, (112, 208), 0,
            collision={'by_state': {'closed': rect(0, 0, 32, 16), 'open': None}},
            states={'closed': {'frame': 0}, 'open': {'frame': 3}}, default='closed', layer='wall_mounted',
            interaction=interacao((128, 196), rect(-8, -24, 48, 28), [
                {'name': 'open', 'label': 'Abrir', 'from': 'closed', 'to': 'open', 'animation': 'porta_mercado_abrir'},
                {'name': 'close', 'label': 'Fechar', 'from': 'open', 'to': 'closed',
                 'animation': 'porta_mercado_fechar'},
            ], facing='down')),
        obj('cestas', 'Cestinhas', 'mercado/cestas.png', (18, 18), 1, (86, 178), 196, collision=rect(2, 12, 14, 6)),
        obj('tapete_entrada', 'Tapete da entrada', 'mercado/tapete.png', (32, 10), 1, (112, 196), 0,
            layer='floor_decor'),
        obj('planta_fundo', 'Planta', 'animations/plant_sway.png', (16, 24), 4, (218, 42), 66,
            collision=rect(3, 17, 10, 7), states={'default': {'animation': 'plant_sway'}}),
        obj('planta_entrada', 'Planta', 'animations/plant_sway.png', (16, 24), 4, (20, 180), 204,
            collision=rect(3, 17, 10, 7), states={'default': {'animation': 'plant_sway'}}),
    ]

    anims = {
        'caixa_livre': {'sheet': 'mercado/caixa.png', 'frame_size': [64, 56], 'frames': [0, 1, 0, 0, 2, 0, 1, 3],
                        'fps': 2},
        'caixa_passando': {'sheet': 'mercado/caixa.png', 'frame_size': [64, 56], 'frames': [4, 5, 6, 7], 'fps': 6},
        'geladeira_pegar': {'sheet': 'mercado/geladeira.png', 'frame_size': [48, 46], 'frames': [1, 1, 1, 1, 0],
                            'fps': 6},
        'porta_mercado_abrir': {'sheet': 'mercado/porta.png', 'frame_size': [32, 16], 'frames': [0, 1, 2, 3],
                                'fps': 10},
        'porta_mercado_fechar': {'sheet': 'mercado/porta.png', 'frame_size': [32, 16], 'frames': [3, 2, 1, 0],
                                 'fps': 10},
    }
    for i, p in enumerate(PRODUTOS):
        anims['fx_item_' + p['id']] = {'sheet': 'mercado/fx_itens.png', 'frame_size': [12, 22],
                                       'frames': list(range(i * 6, i * 6 + 6)), 'fps': 7}

    luz = [255, 248, 232]
    lights = {
        'description': 'Mercadinho: luz de dentro quase constante (as lâmpadas ficam sempre acesas).',
        'masks': {'soft': 'lighting/light_radial_soft.png', 'banded': 'lighting/light_radial_banded.png',
                  'mask_size': 128},
        'ambient_keyframes': [[0, [196, 200, 214]], [6, [196, 200, 214]], [8, [240, 238, 232]],
                              [17.5, [240, 238, 232]], [19.5, [204, 200, 210]], [24, [196, 200, 214]]],
        'sky_keyframes': [[0, 'night'], [5, 'night'], [6.5, 'dusk'], [8, 'day'], [17, 'day'], [18.5, 'dusk'],
                          [20.5, 'night'], [24, 'night']],
        'lights': [
            {'id': 'teto_1', 'position': {'x': 64, 'y': 112}, 'radius': 80, 'color': luz, 'intensity': 0.35,
             'mask': 'soft'},
            {'id': 'teto_2', 'position': {'x': 192, 'y': 112}, 'radius': 80, 'color': luz, 'intensity': 0.35,
             'mask': 'soft'},
            {'id': 'teto_3', 'position': {'x': 128, 'y': 176}, 'radius': 70, 'color': luz, 'intensity': 0.3,
             'mask': 'soft'},
            {'id': 'geladeira_luz', 'position': {'x': 120, 'y': 42}, 'radius': 34, 'color': [150, 210, 255],
             'intensity': 0.55, 'mask': 'soft'},
        ],
        'beams': [],
        'beam_intensity_by_sky': {'day': 1.0, 'dusk': 0.7, 'night': 0.45},
    }

    w = lambda n, v: json.dump(v, open(os.path.join(DATA, n), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    w('scene.json', scene)
    w('objects.json', {'objects': objetos, 'shadows': []})
    w('animations.json', {'animations': anims})
    w('lights.json', lights)


def build_itens():
    icones = [icone(p) for p in PRODUTOS]
    save(hstack(icones), 'mercado/itens.png')                # para o painel/HUD (10x10 cada, na ordem do catálogo)
    fx = []
    for ic in icones:
        fx += fx_pegar(ic)
    save(hstack(fx), 'mercado/fx_itens.png')


if __name__ == '__main__':
    build_floor()
    build_walls()
    build_banca(); build_prateleira(); build_geladeira(); build_padaria(); build_gondola()
    build_caixa(); build_porta(); build_cestas(); build_tapete(); build_sacola()
    build_itens()
    build_data()
    print('mercado: sprites em assets/mercado e dados em data/mercado')
