"""Utilitários compartilhados pelos scripts de geração (Pillow)."""
import os, random, math
from PIL import Image, ImageDraw, ImageOps
try:
    import numpy as np          # só os geradores de luz/céu precisam
except ImportError:
    np = None

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
A = os.path.join(ROOT, 'assets')

# Cena (em pixels). Tile = 16 px. Escritório = 16x14 tiles.
TILE = 16
SCENE_W, SCENE_H = 256, 224
# Aberturas das janelas (x, y, w, h) -> o céu aparece por trás delas
WIN_HOLES = [(52, 10, 44, 22), (164, 10, 44, 22)]

PAL = {
    # estrutura / neutros
    'ink': '10141f', 'night': '2e3347', 'slate': '4a5272', 'dusk': '7c86a8', 'mist': 'b8c0d8',
    'white': 'ffffff', 'grey': 'c9ccd6',
    # madeira
    'w0': '3b2a24', 'w1': '5c3d2e', 'w2': '8a5a3c', 'w3': 'b98355', 'w4': 'dfb27f',
    # tecido / aconchego
    'r0': '7a3b4d', 'r1': 'b85c6e', 'r2': 'e8a0a8',
    # plantas
    'g0': '1f4a3a', 'g1': '2f7a52', 'g2': '6fb86a',
    # tecnologia
    'b0': '1e3a5f', 'b1': '3fa7ff', 'b2': '9fe8ff',
    # luz quente
    'l0': 'ffb347', 'l1': 'ffe2a0',
    # extras necessários (papel de parede, pele, céu...)
    'wp': '7c86a8', 'wp_stripe': '838dae', 'wp_dot': 'a0a9c8', 'wp_s': '66709a', 'wp_s2': '6f799d',
    'brick': '262a3b',
    'skin': 'f2c6a0', 'skin_s': 'd99a74', 'hair': '2b2118', 'hair_h': '4a3a2c',
    'shirt': '2f9e9e', 'shirt_s': '1f6b73', 'pants': '2e3347', 'shoe': '10141f',
    'sky0': '8fd0ff', 'sky1': 'c9ecff', 'skyd0': 'f2a36b', 'skyd1': '7a5a8a',
    'skyn0': '0b1030', 'skyn1': '1b2352',
    'paper': 'e8dcc8', 'cardboard': 'c08a52',
}


def C(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


P = {k: C(v) for k, v in PAL.items()}


def new(w, h):
    return Image.new('RGBA', (w, h), (0, 0, 0, 0))


def save(im, rel):
    p = os.path.join(A, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p)
    return p


def load(rel):
    return Image.open(os.path.join(A, rel)).convert('RGBA')


def hstack(frames):
    w, h = frames[0].size
    s = new(w * len(frames), h)
    for i, f in enumerate(frames):
        s.paste(f, (i * w, 0))
    return s


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def edge(im, col):
    """Contorno interno: pinta pixels opacos que tocam transparência."""
    src = im.load(); w, h = im.size
    out = im.copy(); o = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if nx < 0 or ny < 0 or nx >= w or ny >= h or src[nx, ny][3] == 0:
                    o[x, y] = col
                    break
    return out


def outline_inplace(im, col):
    """Contorno externo sem mudar o tamanho (a arte precisa deixar 1px de margem)."""
    src = im.load(); w, h = im.size
    out = im.copy(); o = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] != 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] != 0:
                    o[x, y] = col
                    break
    return out


BAYER4 = None if np is None else np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
