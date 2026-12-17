#!/usr/bin/env python3
"""Gera todos os sprites do escritório do Steve (pixel art procedural, 16px/tile)."""
from common import *

# ----------------------------------------------------------------------------
# BACKGROUND
# ----------------------------------------------------------------------------

def floor_tile(seed):
    r = random.Random(seed)
    im = new(16, 16); d = ImageDraw.Draw(im)
    for row in range(2):
        y0 = row * 8
        base = r.choice([P['w2'], P['w2'], P['w3']])
        hi = P['w3'] if base == P['w2'] else P['w4']
        lo = P['w1'] if base == P['w2'] else P['w2']
        d.rectangle([0, y0, 15, y0 + 6], fill=base)
        d.line([0, y0, 15, y0], fill=hi)
        d.line([0, y0 + 7, 15, y0 + 7], fill=P['w1'])
        jx = r.randint(3, 12)
        d.line([jx, y0, jx, y0 + 6], fill=P['w1'])
        for _ in range(6):
            gx = r.randint(0, 12); gy = y0 + r.randint(2, 5)
            d.line([gx, gy, gx + r.randint(1, 3), gy], fill=lo)
    return im


def build_floor():
    tiles = [floor_tile(i) for i in range(4)]
    for i, t in enumerate(tiles):
        save(t, f'background/floor_wood_{i}.png')
    r = random.Random(7)
    im = new(SCENE_W, SCENE_H)
    for ty in range(SCENE_H // 16):
        for tx in range(SCENE_W // 16):
            im.paste(tiles[r.randrange(4)], (tx * 16, ty * 16))
    ImageDraw.Draw(im).rectangle([0, 0, SCENE_W - 1, 47], fill=(0, 0, 0, 0))  # sob a parede norte fica o céu
    save(im, 'background/floor.png')


def side_wall():
    im = new(16, SCENE_H); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 11, SCENE_H - 1], fill=P['night'])
    for y in range(0, SCENE_H, 8):
        d.line([0, y, 11, y], fill=P['brick'])
        off = 6 if (y // 8) % 2 else 0
        d.line([off, y, off, y + 7], fill=P['brick'])
    d.line([12, 0, 12, SCENE_H - 1], fill=P['dusk'])
    d.line([13, 0, 13, SCENE_H - 1], fill=P['slate'])
    d.line([14, 0, 14, SCENE_H - 1], fill=P['wp_s'])
    d.line([15, 0, 15, SCENE_H - 1], fill=P['night'])
    d.line([0, 0, 0, SCENE_H - 1], fill=P['ink'])
    return im


def build_walls():
    im = new(SCENE_W, SCENE_H); d = ImageDraw.Draw(im)
    # parede norte (face visível)
    d.rectangle([0, 0, 255, 47], fill=P['wp'])
    for x in range(256):
        if (x // 4) % 2 == 0:
            d.line([x, 4, x, 31], fill=P['wp_stripe'])
    for gx in range(8, 256, 16):
        for gy in (14, 24):
            for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                d.point((gx + dx, gy + dy), fill=P['wp_dot'])
    d.rectangle([0, 0, 255, 1], fill=P['ink'])
    d.rectangle([0, 2, 255, 3], fill=P['night'])
    d.rectangle([0, 4, 255, 5], fill=P['wp_s'])
    d.line([0, 6, 255, 6], fill=P['wp_s2'])
    d.line([0, 32, 255, 32], fill=P['w4'])
    d.rectangle([0, 33, 255, 34], fill=P['w3'])
    d.line([0, 35, 255, 35], fill=P['w1'])
    d.rectangle([0, 36, 255, 43], fill=P['slate'])
    for px in range(0, 256, 16):
        d.rectangle([px + 2, 37, px + 13, 42], outline=P['night'])
        d.line([px + 3, 38, px + 12, 38], fill=P['dusk'])
    d.line([0, 44, 255, 44], fill=P['w3'])
    d.rectangle([0, 45, 255, 46], fill=P['w2'])
    d.line([0, 47, 255, 47], fill=P['w0'])
    # paredes laterais
    sw = side_wall()
    im.alpha_composite(sw, (0, 0))
    im.alpha_composite(ImageOps.mirror(sw), (240, 0))
    # parede sul (topo da parede)
    d.rectangle([0, 208, 255, 223], fill=P['night'])
    d.line([0, 208, 255, 208], fill=P['dusk'])
    d.line([0, 209, 255, 209], fill=P['slate'])
    for x in range(0, 256, 16):
        d.line([x, 210, x, 222], fill=P['brick'])
    d.line([0, 216, 255, 216], fill=P['brick'])
    d.line([0, 223, 255, 223], fill=P['ink'])
    # abertura da porta e janelas (transparentes)
    d.rectangle([112, 208, 143, 223], fill=(0, 0, 0, 0))
    for (x, y, w, h) in WIN_HOLES:
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=(0, 0, 0, 0))
    save(im, 'background/walls.png')


# --- céu / paisagem vista pelas janelas (44x22) ---
SKY = {
    'day':   dict(top='sky0', bot='sky1', hill=('2f6f48', '3f8f5a'), tree=('2f7a52', '6fb86a'), trunk='5c3d2e', cloud='f4fbff'),
    'dusk':  dict(top='skyd1', bot='skyd0', hill=('2a2f4a', '3a3a5a'), tree=('1f3a38', '2f5a48'), trunk='3b2a24', cloud='f7c1a0'),
    'night': dict(top='skyn0', bot='skyn1', hill=('0a1020', '121a30'), tree=('0f2a22', '183a2c'), trunk='1a1410', cloud='4a5272'),
}


def make_sky(kind):
    s = SKY[kind]
    im = new(44, 22); d = ImageDraw.Draw(im)
    top, bot = P[s['top']], P[s['bot']]
    for y in range(22):
        t = round(y / 21 * 4) / 4
        d.line([0, y, 43, y], fill=lerp(top, bot, t))
    r = random.Random(3)
    if kind == 'night':
        for _ in range(14):
            d.point((r.randrange(44), r.randrange(12)), fill=P['mist'] if r.random() < .6 else P['white'])
        d.ellipse([6, 3, 11, 8], fill=C('f2eed8')); d.ellipse([8, 3, 12, 7], fill=P['skyn0'])
    elif kind == 'day':
        d.ellipse([33, 3, 38, 8], fill=P['l1']); d.ellipse([34, 4, 37, 7], fill=P['white'])
    else:
        d.ellipse([30, 11, 37, 18], fill=P['l0'])
    back, front = C(s['hill'][0]), C(s['hill'][1])
    for x in range(44):
        hb = 15 - int(2.5 * math.sin(x / 7.0) + 1.5 * math.sin(x / 3.1))
        d.line([x, hb, x, 21], fill=back)
        hf = 18 - int(1.8 * math.sin(x / 5.0 + 1.0))
        d.line([x, hf, x, 21], fill=front)
    return im


def make_scenery_sheet(kind):
    """Árvore balançando (4 frames, 44x22, fundo transparente)."""
    s = SKY[kind]
    frames = []
    for dx in (0, 1, 0, -1):
        im = new(44, 22); d = ImageDraw.Draw(im)
        d.rectangle([34, 14, 35, 21], fill=C(s['trunk']))
        cx = 35 + dx
        d.ellipse([cx - 6, 5, cx + 5, 15], fill=C(s['tree'][0]))
        d.ellipse([cx - 5, 5, cx + 2, 11], fill=C(s['tree'][1]))
        frames.append(im)
    return hstack(frames)


def make_clouds(kind):
    s = SKY[kind]
    im = new(88, 10); d = ImageDraw.Draw(im)
    col = C(s['cloud'])
    for cx, cy in ((16, 4), (60, 5)):
        d.ellipse([cx - 8, cy - 2, cx + 8, cy + 3], fill=col)
        d.ellipse([cx - 4, cy - 4, cx + 3, cy + 1], fill=col)
        d.ellipse([cx + 2, cy - 3, cx + 9, cy + 2], fill=col)
    return im


def build_sky():
    for k in SKY:
        save(make_sky(k), f'background/sky_{k}.png')
        save(make_scenery_sheet(k), f'animations/window_scenery_{k}.png')
        save(make_clouds(k), f'animations/window_clouds_{k}.png')


# ----------------------------------------------------------------------------
# MÓVEIS
# ----------------------------------------------------------------------------

def build_desk():
    im = new(48, 28); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 47, 15], fill=P['w3'])
    d.line([0, 0, 47, 0], fill=P['w4'])
    for y, segs in ((4, [(2, 14), (20, 38)]), (8, [(6, 24), (30, 44)]), (12, [(3, 18), (24, 40)])):
        for a, b in segs:
            d.line([a, y, b, y], fill=P['w2'])
    d.rectangle([0, 16, 47, 17], fill=P['w4'])
    d.line([0, 18, 47, 18], fill=P['w1'])
    d.rectangle([0, 19, 47, 27], fill=P['w2'])
    d.rectangle([18, 19, 41, 27], fill=P['w0'])           # vão para as pernas
    d.rectangle([0, 19, 17, 27], fill=P['w2'])             # gaveteiro
    d.rectangle([2, 21, 15, 25], outline=P['w1']); d.rectangle([3, 22, 14, 24], fill=P['w3'])
    d.line([7, 23, 10, 23], fill=P['w4'])
    d.rectangle([42, 19, 47, 27], fill=P['w2']); d.line([42, 19, 42, 27], fill=P['w1'])
    d.line([0, 27, 47, 27], fill=P['w1'])
    save(edge(im, P['w0']), 'furniture/desk.png')


def build_chair():
    seat = new(16, 12); d = ImageDraw.Draw(seat)
    d.rounded_rectangle([1, 0, 14, 7], radius=3, fill=P['b0'])
    d.line([3, 1, 12, 1], fill=P['slate'])
    d.rectangle([7, 8, 8, 9], fill=P['night'])
    d.line([2, 10, 13, 10], fill=P['ink']); d.point((2, 11), fill=P['ink']); d.point((13, 11), fill=P['ink']); d.point((7, 11), fill=P['ink'])
    back = new(16, 10); d = ImageDraw.Draw(back)
    d.rounded_rectangle([1, 0, 14, 8], radius=3, fill=P['b0'])
    d.line([3, 1, 12, 1], fill=P['b1'])
    d.rectangle([4, 3, 11, 6], fill=P['slate'])
    d.line([4, 3, 11, 3], fill=P['dusk'])
    d.line([2, 9, 13, 9], fill=P['ink'])
    save(edge(seat, P['ink']), 'furniture/chair_seat.png')
    save(edge(back, P['ink']), 'furniture/chair_back.png')


def build_cabinet():
    im = new(32, 32); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 31, 11], fill=P['w3'])
    d.line([0, 0, 31, 0], fill=P['w4'])
    for x in (4, 12, 20): d.line([x, 5, x + 6, 5], fill=P['w2'])
    d.rectangle([0, 12, 31, 13], fill=P['w4'])
    d.rectangle([0, 14, 31, 29], fill=P['w2'])
    for x0 in (2, 17):
        d.rectangle([x0, 16, x0 + 12, 27], outline=P['w1']); d.rectangle([x0 + 1, 17, x0 + 11, 26], fill=P['w3'])
        d.line([x0 + 1, 17, x0 + 11, 17], fill=P['w4'])
    d.point((13, 21), fill=P['l0']); d.point((18, 21), fill=P['l0'])
    d.rectangle([1, 30, 4, 31], fill=P['w0']); d.rectangle([27, 30, 30, 31], fill=P['w0'])
    save(edge(im, P['w0']), 'furniture/cabinet.png')


def build_rug():
    im = new(64, 48); d = ImageDraw.Draw(im)
    d.rectangle([2, 0, 61, 47], fill=P['r0'])
    for y in range(1, 47, 2):
        d.point((0, y), fill=P['mist']); d.point((1, y), fill=P['grey'])
        d.point((62, y), fill=P['mist']); d.point((63, y), fill=P['grey'])
    d.rectangle([4, 2, 59, 45], outline=P['r1'])
    d.rectangle([7, 5, 56, 42], outline=P['r2'])
    d.rectangle([8, 6, 55, 41], fill=P['night'])
    d.polygon([(32, 9), (52, 24), (32, 39), (12, 24)], fill=P['r0'], outline=P['r2'])
    d.polygon([(32, 15), (44, 24), (32, 33), (20, 24)], fill=P['r1'], outline=P['w4'])
    d.rectangle([30, 22, 33, 25], fill=P['w4'])
    for (x, y) in ((12, 9), (51, 9), (12, 38), (51, 38)):
        d.rectangle([x, y, x + 1, y + 1], fill=P['w4'])
    save(im, 'furniture/rug_center.png')


def build_decor():
    # quadro de parede 16x16
    im = new(16, 16); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 15, 15], fill=P['w1']); d.rectangle([1, 1, 14, 14], fill=P['w3'])
    d.rectangle([2, 2, 13, 13], fill=P['b1'])
    for y in range(2, 8): d.line([2, y, 13, y], fill=lerp(P['b1'], P['b2'], (y - 2) / 6))
    d.polygon([(2, 13), (2, 9), (6, 7), (10, 10), (13, 8), (13, 13)], fill=P['g1'])
    d.polygon([(2, 13), (2, 11), (5, 10), (8, 12), (8, 13)], fill=P['g0'])
    d.ellipse([9, 3, 11, 5], fill=P['l1'])
    save(im, 'furniture/wall_picture.png')
    # vaso com flor 8x12
    im = new(8, 12); d = ImageDraw.Draw(im)
    d.line([4, 2, 4, 6], fill=P['g1']); d.line([2, 4, 3, 6], fill=P['g2']); d.line([6, 3, 5, 6], fill=P['g2'])
    d.rectangle([3, 0, 5, 2], fill=P['r1']); d.point((4, 1), fill=P['l1'])
    d.point((1, 3), fill=P['r2']); d.point((7, 2), fill=P['r2'])
    d.rounded_rectangle([1, 6, 6, 11], radius=2, fill=P['b0'])
    d.line([2, 7, 2, 10], fill=P['b1'])
    save(edge(im, P['ink']) if False else im, 'furniture/vase.png')
    # pilha de livros 10x8
    im = new(10, 8); d = ImageDraw.Draw(im)
    d.rectangle([0, 5, 9, 7], fill=P['r0']); d.line([0, 5, 9, 5], fill=P['r1']); d.line([1, 6, 8, 6], fill=P['paper'])
    d.rectangle([1, 2, 8, 4], fill=P['b0']); d.line([1, 2, 8, 2], fill=P['b1']); d.line([2, 3, 7, 3], fill=P['paper'])
    d.rectangle([2, 0, 7, 1], fill=P['g1']); d.line([2, 0, 7, 0], fill=P['g2'])
    save(edge(im, P['ink']), 'furniture/book_stack.png')
    # caneca 6x6
    im = new(6, 6); d = ImageDraw.Draw(im)
    d.rectangle([0, 1, 4, 5], fill=P['white']); d.rectangle([5, 2, 5, 4], fill=P['grey'])
    d.line([0, 1, 4, 1], fill=P['w1']); d.line([0, 5, 4, 5], fill=P['grey'])
    save(im, 'furniture/cup.png')
    # caixa de papelão 16x14
    im = new(16, 14); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 15, 13], fill=P['cardboard']); d.rectangle([0, 0, 15, 4], fill=P['w4'])
    d.rectangle([6, 0, 9, 13], fill=P['paper']); d.line([0, 5, 15, 5], fill=P['w2'])
    d.line([0, 13, 15, 13], fill=P['w2'])
    save(edge(im, P['w1']), 'furniture/storage_box.png')


# ----------------------------------------------------------------------------
# OBJETOS INTERATIVOS
# ----------------------------------------------------------------------------

def computer_frame(kind, k=0):
    im = new(32, 24); d = ImageDraw.Draw(im)
    # teclado + mouse
    d.rectangle([5, 19, 22, 22], fill=P['slate']); d.line([5, 19, 22, 19], fill=P['dusk'])
    for kx in range(6, 22, 2):
        for ky in (20, 21):
            d.point((kx, ky), fill=P['mist'] if (kx + ky) % 4 == 0 else P['dusk'])
    d.rectangle([25, 19, 27, 22], fill=P['mist']); d.point((26, 19), fill=P['slate'])
    # suporte
    d.rectangle([14, 15, 17, 16], fill=P['slate']); d.rectangle([11, 17, 20, 17], fill=P['dusk'])
    d.line([11, 18, 20, 18], fill=P['night'])
    # monitor
    d.rectangle([6, 0, 25, 14], fill=P['slate']); d.line([6, 0, 25, 0], fill=P['dusk'])
    d.rectangle([7, 1, 24, 12], fill=P['ink'])
    sc = [8, 2, 23, 11]
    led = P['l0']
    if kind == 'off':
        d.rectangle(sc, fill=P['ink'])
        for p in ((9, 9), (10, 8), (11, 7), (12, 6)): d.point(p, fill=P['night'])
    elif kind == 'boot1':
        d.rectangle(sc, fill=P['ink']); led = P['g2']
    elif kind == 'boot2':
        d.rectangle(sc, fill=P['ink']); d.rectangle([14, 5, 17, 8], fill=P['b1']); d.point((14, 5), fill=P['b2']); led = P['g2']
    elif kind == 'desktop':
        d.rectangle(sc, fill=P['b0'])
        for (x, y) in ((9, 3), (9, 6)): d.rectangle([x, y, x + 1, y + 1], fill=P['mist'])
        d.rectangle([8, 10, 23, 11], fill=P['night']); d.rectangle([9, 10, 10, 11], fill=P['b1']); d.line([21, 10, 22, 10], fill=P['mist'])
        led = P['g2']
    elif kind == 'idle':
        d.rectangle(sc, fill=P['b0'])
        d.rectangle([10, 3, 22, 9], fill=P['night']); d.line([10, 3, 22, 3], fill=P['b1'])
        lines = [(3, 'b2'), (6, 'l1'), (4, 'g2'), (7, 'mist'), (5, 'b1'), (8, 'l0'), (4, 'g2'), (6, 'mist')]
        for i in range(5):
            ln, col = lines[(i + k) % len(lines)]
            ind = (i + k) % 3
            d.line([11 + ind, 4 + i, 11 + ind + ln - 1, 4 + i], fill=P[col])
        if k % 2 == 0: d.point((21, 8), fill=P['white'])
        d.rectangle([8, 10, 23, 11], fill=P['night']); d.rectangle([9, 10, 10, 11], fill=P['b1']); d.line([21, 10, 22, 10], fill=P['mist'])
        led = P['g2']
    d.point((23, 13), fill=led)
    return im


def build_computer():
    kinds = [('off', 0), ('boot1', 0), ('boot2', 0), ('desktop', 0)] + [('idle', k) for k in range(4)]
    save(hstack([computer_frame(a, b) for a, b in kinds]), 'spritesheets/computer.png')


def build_floor_lamp():
    frames = []
    for on in (False, True):
        im = new(16, 32); d = ImageDraw.Draw(im)
        d.ellipse([3, 28, 12, 31], fill=P['slate']); d.ellipse([4, 28, 11, 30], fill=P['dusk'])
        d.rectangle([7, 13, 8, 29], fill=P['slate']); d.line([7, 13, 7, 29], fill=P['dusk'])
        poly = [(4, 2), (11, 2), (14, 13), (1, 13)]
        if on:
            d.polygon(poly, fill=P['l1']); d.line([4, 2, 11, 2], fill=P['white'])
            d.line([1, 13, 14, 13], fill=P['l0']); d.line([2, 12, 3, 4], fill=P['l0']); d.line([13, 12, 12, 4], fill=P['l0'])
            d.rectangle([6, 5, 9, 9], fill=P['white'])
        else:
            d.polygon(poly, fill=P['r1']); d.line([4, 2, 11, 2], fill=P['r2'])
            d.line([1, 13, 14, 13], fill=P['r0']); d.line([2, 12, 4, 3], fill=P['r0']); d.line([13, 12, 11, 3], fill=P['r2'])
        frames.append(im)
    save(hstack(frames), 'spritesheets/floor_lamp.png')


def build_pendant():
    frames = []
    for on in (False, True):
        im = new(16, 26); d = ImageDraw.Draw(im)
        d.line([7, 0, 7, 13], fill=P['ink']); d.line([8, 0, 8, 13], fill=P['night'])
        poly = [(6, 14), (9, 14), (14, 22), (1, 22)]
        if on:
            d.polygon(poly, fill=P['l0']); d.line([1, 22, 14, 22], fill=P['l1'])
            d.rectangle([5, 23, 10, 24], fill=P['l1']); d.rectangle([6, 24, 9, 25], fill=P['white'])
        else:
            d.polygon(poly, fill=P['slate']); d.line([1, 22, 14, 22], fill=P['night'])
            d.line([7, 15, 7, 21], fill=P['dusk'])
            d.rectangle([6, 23, 9, 24], fill=P['mist'])
        frames.append(im)
    save(hstack(frames), 'spritesheets/ceiling_light.png')


def build_switch():
    frames = []
    for on in (False, True):
        im = new(8, 10); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 7, 9], fill=P['mist']); d.rectangle([0, 0, 7, 0], fill=P['white'])
        d.rectangle([3, 2, 4, 7], fill=P['slate'])
        d.rectangle([3, 2 if on else 5, 4, 4 if on else 7], fill=P['ink'] if not on else P['l0'])
        frames.append(edge(im, P['dusk']))
    save(hstack(frames), 'spritesheets/light_switch.png')


def build_door():
    frames = []
    for w in (30, 20, 11, 4):
        im = new(32, 16); d = ImageDraw.Draw(im)
        # soleira / chão visível no vão
        d.rectangle([2, 0, 29, 15], fill=P['w1'])
        for y in (3, 7, 11): d.line([2, y, 29, y], fill=P['w0'])
        d.rectangle([8, 3, 23, 12], fill=P['r0']); d.rectangle([9, 4, 22, 11], outline=P['r1'])
        # folha da porta
        d.rectangle([2, 0, 1 + w, 15], fill=P['w2'])
        if w > 8:
            d.rectangle([4, 2, max(4, w - 1), 13], outline=P['w1'])
            if w > 12: d.rectangle([5, 3, w - 2, 12], fill=P['w3'])
            d.line([2, 0, 1 + w, 0], fill=P['w4'])
        d.line([1 + w, 0, 1 + w, 15], fill=P['w1'])
        if w >= 30: d.rectangle([26, 7, 27, 9], fill=P['l0'])
        elif w > 8: d.rectangle([max(2, w - 4), 7, max(3, w - 3), 9], fill=P['l0'])
        # batentes
        d.rectangle([0, 0, 1, 15], fill=P['slate']); d.rectangle([30, 0, 31, 15], fill=P['slate'])
        d.line([0, 0, 0, 15], fill=P['dusk'])
        frames.append(im)
    save(hstack(frames), 'spritesheets/door.png')


def build_bookshelf():
    im = new(32, 40); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 31, 39], fill=P['w1']); d.rectangle([2, 2, 29, 37], fill=P['w0'])
    r = random.Random(11)
    cols = [P['r0'], P['r1'], P['b0'], P['b1'], P['g1'], P['l0'], P['mist'], P['w4'], P['g0'], P['skin_s']]
    for top in (2, 14, 26):
        bottom = top + 10
        x = 3
        while x < 27:
            w = r.randint(2, 4); h = r.randint(6, 9)
            if r.random() < .12: x += 2; continue
            c = r.choice(cols)
            d.rectangle([x, bottom - h, x + w - 1, bottom], fill=c)
            d.line([x, bottom - h, x, bottom], fill=lerp(c, P['white'], .25))
            if r.random() < .5: d.line([x, bottom - h + 2, x + w - 1, bottom - h + 2], fill=P['l1'])
            x += w
        d.rectangle([2, bottom + 1, 29, bottom + 2], fill=P['w3']); d.line([2, bottom + 1, 29, bottom + 1], fill=P['w4'])
    d.rectangle([0, 0, 31, 1], fill=P['w3']); d.line([0, 0, 31, 0], fill=P['w4'])
    save(edge(im, P['w0']), 'objects/bookshelf.png')


def build_clock():
    im = new(13, 13); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 12, 12], fill=P['w2']); d.ellipse([1, 1, 11, 11], fill=P['paper'])
    for p in ((6, 2), (6, 10), (2, 6), (10, 6)): d.point(p, fill=P['ink'])
    d.point((6, 6), fill=P['ink'])
    save(im, 'objects/wall_clock_face.png')   # ponteiros são desenhados pelo código


def build_window_frame():
    im = new(56, 34); d = ImageDraw.Draw(im)
    d.rectangle([2, 0, 53, 29], fill=P['w2']); d.line([2, 0, 53, 0], fill=P['w3'])
    d.rectangle([5, 3, 50, 26], outline=P['w0'])
    d.rectangle([6, 4, 49, 25], fill=(0, 0, 0, 0))
    d.rectangle([27, 4, 28, 25], fill=P['w2']); d.line([27, 4, 27, 25], fill=P['w3'])
    d.rectangle([6, 14, 49, 15], fill=P['w2']); d.line([6, 14, 49, 14], fill=P['w3'])
    for (x, y, n) in ((9, 12, 5), (31, 12, 6), (9, 24, 3), (31, 24, 5)):
        for i in range(n): d.point((x + i, y - i), fill=(255, 255, 255, 70))
    d.rectangle([0, 30, 55, 33], fill=P['w3']); d.line([0, 30, 55, 30], fill=P['w4']); d.line([0, 33, 55, 33], fill=P['w1'])
    save(im, 'objects/window_frame.png')


# ----------------------------------------------------------------------------
# ANIMAÇÕES AMBIENTAIS / EFEITOS
# ----------------------------------------------------------------------------

def build_plant():
    frames = []
    base = new(16, 24); d = ImageDraw.Draw(base)
    leaves = [((8, 16), (2, 6), P['g1']), ((8, 16), (13, 5), P['g1']), ((8, 16), (8, 1), P['g2']),
              ((8, 16), (4, 10), P['g2']), ((8, 16), (12, 11), P['g0']), ((8, 16), (6, 4), P['g0'])]
    for (bx, by), (tx, ty), col in leaves:
        mx, my = (bx + tx) // 2, (by + ty) // 2
        d.polygon([(bx, by), (mx - 2, my), (tx, ty), (mx + 2, my)], fill=col)
        d.line([bx, by, tx, ty], fill=P['g0'] if col != P['g0'] else P['g1'])
    for dx in (0, 1, 0, -1):
        leafy = new(16, 24)
        src = base.load(); dst = leafy.load()
        for y in range(16):
            shift = round(dx * 1.5 * (16 - y) / 16)
            for x in range(16):
                nx = x + shift
                if 0 <= nx < 16: dst[nx, y] = src[x, y]
        d2 = ImageDraw.Draw(leafy)
        d2.polygon([(3, 16), (12, 16), (11, 23), (4, 23)], fill=P['w3'])
        d2.rectangle([2, 15, 13, 17], fill=P['w4']); d2.line([2, 17, 13, 17], fill=P['w2'])
        d2.line([4, 20, 11, 20], fill=P['w2']); d2.line([11, 17, 11, 23], fill=P['w2'])
        frames.append(leafy)
    save(hstack(frames), 'animations/plant_sway.png')


def build_steam():
    frames = []
    for k in range(3):
        im = new(6, 8); d = ImageDraw.Draw(im)
        for i, y in enumerate(range(7, 0, -1)):
            x = 2 + int(round(math.sin((y + k * 2) / 1.6)))
            a = int(150 * y / 7)
            if i % 2 == 0: d.point((x, y), fill=(255, 255, 255, a))
        frames.append(im)
    save(hstack(frames), 'animations/cup_steam.png')


def zglyph(d, x, y, s, col):
    d.line([x, y, x + s, y], fill=col); d.line([x + s, y, x, y + s], fill=col); d.line([x, y + s, x + s, y + s], fill=col)


def build_fx():
    frames = []
    for k in range(4):
        im = new(16, 16); d = ImageDraw.Draw(im)
        if k >= 0: zglyph(d, 2, 11, 2, P['mist'] if k < 3 else P['dusk'])
        if k >= 1: zglyph(d, 6, 6, 3, P['mist'] if k < 3 else P['dusk'])
        if k >= 2: zglyph(d, 10, 1, 4, P['white'] if k == 2 else P['mist'])
        frames.append(im)
    save(hstack(frames), 'animations/fx_zzz.png')
    frames = []
    for k, col in enumerate((P['white'], P['l1'], P['l0'], P['dusk'])):
        im = new(16, 16); d = ImageDraw.Draw(im)
        r = 1 + k
        d.point((8, 8), fill=col)
        for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)): d.point((8 + dx, 8 + dy), fill=col)
        if k >= 1:
            for dx, dy in ((r, r), (-r, r), (r, -r), (-r, -r)): d.point((8 + dx // 2 * 1, 8 + dy // 2 * 1), fill=col)
        frames.append(im)
    save(hstack(frames), 'animations/fx_interact.png')


# ----------------------------------------------------------------------------
# ILUMINAÇÃO (formato ADITIVO: RGB sobre preto, A=255 -> BLEND_RGB_ADD / MULT)
# ----------------------------------------------------------------------------

def radial(size, banded):
    yy, xx = np.mgrid[0:size, 0:size]
    c = (size - 1) / 2
    dist = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (size / 2)
    v = np.clip(1 - dist, 0, 1) ** 1.6
    if banded:
        lv = 6
        b = BAYER4[yy % 4, xx % 4]
        v = np.clip(np.floor(v * lv + b * 0.999), 0, lv) / lv
    g = (v * 255).astype(np.uint8)
    arr = np.stack([g, g, g, np.full_like(g, 255)], axis=-1)
    return Image.fromarray(arr, 'RGBA')


def beam(color, strength):
    w, h = 60, 40
    arr = np.zeros((h, w, 4), dtype=np.uint8); arr[..., 3] = 255
    for y in range(h):
        shift = int(y * 0.35)
        fall = 1 - 0.6 * (y / h)
        for x in range(w):
            lx = x - shift
            if not (0 <= lx < 44): continue
            if lx in (21, 22) or 17 <= y <= 19: continue   # montantes da janela
            v = strength * fall
            if x - shift < 2 or x - shift > 41: v *= .6
            arr[y, x, :3] = [int(color[i] * v) for i in range(3)]
    return Image.fromarray(arr, 'RGBA')


def build_lighting():
    save(radial(128, False), 'lighting/light_radial_soft.png')
    save(radial(128, True), 'lighting/light_radial_banded.png')
    save(beam((255, 226, 160), .38), 'lighting/window_beam_day.png')
    save(beam((255, 150, 90), .36), 'lighting/window_beam_dusk.png')
    save(beam((120, 150, 255), .30), 'lighting/window_beam_moon.png')
    sh = new(12, 5); d = ImageDraw.Draw(sh)
    d.ellipse([0, 0, 11, 4], fill=(16, 20, 31, 90))
    save(sh, 'lighting/shadows/shadow_steve.png')


# ----------------------------------------------------------------------------
# STEVE (placeholder jogável: 16x24, âncora = centro-base (8, 23))
# ----------------------------------------------------------------------------

def _arm(d, x0, ytop, length, hand_len=2, w=2):
    d.rectangle([x0, ytop, x0 + w - 1, ytop + length - hand_len - 1], fill=P['shirt'])
    d.rectangle([x0, ytop + length - hand_len, x0 + w - 1, ytop + length - 1], fill=P['skin'])


def _legs(d, xs, oy, lifts, w=3):
    for x0, lift in zip(xs, lifts):
        top, bot = 17 + oy, 22 - lift
        d.rectangle([x0, top, x0 + w - 1, bot - 1], fill=P['pants'])
        d.rectangle([x0, bot, x0 + w - 1, bot], fill=P['shoe'])


def steve_front(oy=0, lL=0, lR=0, aL=0, aR=0, reach=0, back=False):
    im = new(16, 24); d = ImageDraw.Draw(im)
    _legs(d, (5, 8), oy, (lL, lR))
    d.rectangle([4, 10 + oy, 11, 16 + oy], fill=P['shirt']); d.line([4, 16 + oy, 11, 16 + oy], fill=P['shirt_s'])
    if back:
        _arm(d, 2, 10 + oy + aL - reach // 2, 5 + reach // 2); _arm(d, 12, 10 + oy + aR - reach, 5 + reach)
    else:
        _arm(d, 2, 10 + oy + aL, 5); _arm(d, 12, 10 + oy + aR, 5 + reach)
    d.rectangle([4, 3 + oy, 11, 9 + oy], fill=P['skin'])
    if back:
        d.rectangle([4, 2 + oy, 11, 9 + oy], fill=P['hair']); d.line([5, 3 + oy, 9, 3 + oy], fill=P['hair_h'])
    else:
        d.rectangle([4, 2 + oy, 11, 5 + oy], fill=P['hair']); d.line([5, 3 + oy, 9, 3 + oy], fill=P['hair_h'])
        d.point((4, 6 + oy), fill=P['hair']); d.point((11, 6 + oy), fill=P['hair'])
        d.point((6, 7 + oy), fill=P['ink']); d.point((9, 7 + oy), fill=P['ink'])
        d.line([7, 9 + oy, 8, 9 + oy], fill=P['skin_s'])
    return outline_inplace(im, P['ink'])


def steve_left(oy=0, lL=0, lR=0, swing=0, reach=0):
    im = new(16, 24); d = ImageDraw.Draw(im)
    s = 0 if (lL == 0 and lR == 0) else -1
    for x0, lift in ((6 + s, lL), (8 - s, lR)):
        top, bot = 17 + oy, 22 - lift
        d.rectangle([x0, top, x0 + 1, bot - 1], fill=P['pants']); d.rectangle([x0 - 1 if lift == 0 else x0, bot, x0 + 1, bot], fill=P['shoe'])
    d.rectangle([5, 10 + oy, 10, 16 + oy], fill=P['shirt']); d.line([5, 16 + oy, 10, 16 + oy], fill=P['shirt_s'])
    d.rectangle([5, 3 + oy, 11, 9 + oy], fill=P['skin'])
    d.rectangle([5, 2 + oy, 11, 5 + oy], fill=P['hair']); d.rectangle([8, 2 + oy, 11, 9 + oy], fill=P['hair'])
    d.line([6, 3 + oy, 9, 3 + oy], fill=P['hair_h'])
    d.point((6, 7 + oy), fill=P['ink']); d.point((5, 8 + oy), fill=P['skin_s'])
    if reach:
        d.rectangle([3 - reach, 11 + oy, 8, 12 + oy], fill=P['shirt']); d.rectangle([3 - reach, 11 + oy, 4 - reach, 12 + oy], fill=P['skin'])
    else:
        d.rectangle([7 + swing, 10 + oy, 8 + swing, 13 + oy], fill=P['shirt']); d.rectangle([7 + swing, 14 + oy, 8 + swing, 15 + oy], fill=P['skin'])
    return outline_inplace(im, P['ink'])


def steve_sit(oy=0, ta=0, tb=0):
    """De costas, sentado: tronco longo (a cadeira cobre a parte de baixo)."""
    im = new(16, 24); d = ImageDraw.Draw(im)
    d.rectangle([4, 10, 11, 19], fill=P['shirt']); d.rectangle([4, 17, 11, 19], fill=P['shirt_s'])
    d.rectangle([2, 11 + ta, 3, 17 + ta], fill=P['shirt']); d.rectangle([12, 11 + tb, 13, 17 + tb], fill=P['shirt'])
    d.rectangle([4, 3 + oy, 11, 9 + oy], fill=P['skin'])
    d.rectangle([4, 2 + oy, 11, 9 + oy], fill=P['hair']); d.line([5, 3 + oy, 9, 3 + oy], fill=P['hair_h'])
    return outline_inplace(im, P['ink'])


def steve_sleep(k):
    im = new(32, 16); d = ImageDraw.Draw(im)
    br = 1 if k == 1 else 0
    d.rectangle([11, 5 - br, 22, 12], fill=P['shirt']); d.line([11, 12, 22, 12], fill=P['shirt_s'])
    d.rectangle([23, 6, 29, 11], fill=P['pants']); d.rectangle([30, 6, 31, 11], fill=P['shoe'])
    d.rectangle([3, 4, 10, 11], fill=P['skin']); d.rectangle([3, 3, 10, 6], fill=P['hair']); d.rectangle([3, 3, 4, 9], fill=P['hair'])
    d.line([6, 8, 7, 8], fill=P['ink']); d.line([9, 8, 10, 8], fill=P['ink'])
    return outline_inplace(im, P['ink'])


STEVE_ROWS = [
    # nome, nº frames, fps, loop
    ('walk_down', 6, 10, True), ('walk_up', 6, 10, True), ('walk_left', 6, 10, True), ('walk_right', 6, 10, True),
    ('idle_down', 2, 2, True), ('idle_up', 2, 2, True), ('idle_left', 2, 2, True), ('idle_right', 2, 2, True),
    ('interact_down', 3, 6, False), ('interact_up', 3, 6, False), ('interact_left', 3, 6, False), ('interact_right', 3, 6, False),
    ('sit_up', 2, 2, True), ('use_computer', 4, 6, True),
    ('sit_down', 2, 1.5, True), ('read_down', 2, 1, True), ('paint_up', 4, 5, True),
    # gestos (vida/corpo.py): bocejar antes de dormir, espreguiçar ao acordar, dançar com o disco
    ('yawn', 6, 4, False), ('stretch', 6, 4, False), ('dance', 4, 4, True),
]

# Pato desenhado à mão: células 32x32, 6 colunas; pares de linhas (andar, parado)
# na ordem: baixo, cima, direita, esquerda. Pés na linha 28; sombra já desenhada.
PATO_SRC = 'characters/steve/pato_todas_direcoes.png'
PATO_CELL = 32
PATO_DIR_ROW = {'down': 0, 'up': 2, 'right': 4, 'left': 6}


def pato_cell(col, row):
    c = PATO_CELL
    return load(PATO_SRC).crop((col * c, row * c, (col + 1) * c, (row + 1) * c))


def pato_bob(im, dy=1):
    """Desloca só o corpo (pixels opacos) dy px para baixo, mantendo a sombra no lugar."""
    a = im.getchannel('A')
    body_mask = a.point(lambda v: 255 if v == 255 else 0)
    shadow = im.copy(); shadow.putalpha(a.point(lambda v: 0 if v == 255 else v))
    body = new(*im.size); body.paste(im, (0, 0), body_mask)
    moved = new(*im.size); moved.paste(body, (0, dy))
    shadow.alpha_composite(moved)
    return shadow


def pato_book(im, k):
    """Livro aberto segurado na frente do peito (k alterna a página)."""
    im = im.copy(); d = ImageDraw.Draw(im)
    d.rectangle([9, 17, 22, 23], fill=P['r0'])
    d.rectangle([10, 17, 15, 22], fill=P['paper']); d.rectangle([16, 17, 21, 22], fill=P['paper'])
    d.line([15, 17, 16, 23], fill=P['w1'])
    for y in (19, 21):
        d.line([11, y, 14, y], fill=P['mist']); d.line([17, y, 20 - k, y], fill=P['mist'])
    if k: d.line([16, 17, 18, 18], fill=P['white'])
    return im


def pato_brush(im, k):
    """Pincel na mão direita (de costas), subindo e descendo."""
    im = im.copy(); d = ImageDraw.Draw(im)
    oy = (0, -2, -1, -3)[k]
    d.line([23, 12 + oy, 26, 8 + oy], fill=P['w2'])
    d.rectangle([26, 7 + oy, 27, 8 + oy], fill=(P['r1'], P['b1'], P['l0'], P['g2'])[k])
    return im


def pato_bico(im, abertura):
    """Bico aberto (bocejo): 1 = entreaberto, 2 = bem aberto. O bico de baixo desce."""
    im = im.copy(); d = ImageDraw.Draw(im)
    boca, bico, bico_s = C('7a3b4d'), C('f7ab3c'), C('dd8429')
    if abertura == 1:
        d.line([15, 12, 17, 12], fill=boca)
        d.line([15, 13, 17, 13], fill=bico_s)
    else:
        d.line([14, 12, 18, 12], fill=boca); d.line([15, 13, 17, 13], fill=boca)
        d.line([14, 14, 18, 14], fill=bico); d.line([15, 15, 17, 15], fill=bico_s)
    return im


def pato_asas(im, altura):
    """Asinhas levantadas dos lados (espreguiçar): altura 1 = na metade, 2 = lá em cima."""
    im = im.copy(); d = ImageDraw.Draw(im)
    branco, sombra, contorno = C('fffef6'), C('e4e1d6'), C('2d2a3e')
    for lado in (-1, 1):
        ombro = (16 + lado * 7, 16)
        ponta = (16 + lado * (10 if altura == 1 else 9), 12 if altura == 1 else 6)
        meio = ((ombro[0] + ponta[0]) // 2 + lado, (ombro[1] + ponta[1]) // 2)
        d.line([ombro, meio, ponta], fill=contorno, width=3)
        d.line([ombro, meio, ponta], fill=branco, width=1)
        d.point(ponta, fill=sombra)
    return im


def steve_frames(name):
    if name == 'yawn':
        f = pato_cell(0, PATO_DIR_ROW['down'] + 1)
        return [f, pato_bico(f, 1), pato_bico(pato_bob(f, -1), 2), pato_bico(pato_bob(f, -1), 2), pato_bico(f, 1), f]
    if name == 'stretch':
        f = pato_cell(0, PATO_DIR_ROW['down'] + 1)
        alto = pato_bob(f, -1)
        return [f, pato_asas(f, 1), pato_asas(alto, 2), pato_bico(pato_asas(alto, 2), 1), pato_asas(f, 1), f]
    if name == 'dance':
        e, d_ = pato_cell(0, PATO_DIR_ROW['left'] + 1), pato_cell(0, PATO_DIR_ROW['right'] + 1)
        return [e, pato_bob(e, -2), d_, pato_bob(d_, -2)]
    if name == 'sit_down':
        f = pato_bob(pato_cell(0, PATO_DIR_ROW['down'] + 1), 3); return [f, pato_bob(f)]
    if name == 'read_down':
        f = pato_bob(pato_cell(0, PATO_DIR_ROW['down'] + 1), 3); return [pato_book(f, 0), pato_book(pato_bob(f), 1)]
    if name == 'paint_up':
        f = pato_cell(0, PATO_DIR_ROW['up'] + 1); return [pato_brush(f, k) for k in range(4)]
    if name == 'sit_up':
        f = pato_cell(0, PATO_DIR_ROW['up'] + 1); return [f, pato_bob(f)]
    if name == 'use_computer':
        f = pato_cell(0, PATO_DIR_ROW['up'] + 1); return [f, pato_bob(f), f, pato_bob(f)]
    kind, d_ = name.split('_')
    r = PATO_DIR_ROW[d_]
    idle = pato_cell(0, r + 1)
    if kind == 'walk': return [pato_cell(i, r) for i in range(6)]
    if kind == 'idle': return [idle, pato_bob(idle)]
    return [idle, pato_cell(1, r), idle]  # interact


def steve_sleep(k):
    """Pato deitado (corpo abaixado sobre a sombra), respirando."""
    f = pato_bob(pato_cell(0, PATO_DIR_ROW['right'] + 1), 3)
    return pato_bob(f, 1) if k == 1 else f


def build_steve():
    c = PATO_CELL; cols = 6
    sheet = new(c * cols, c * len(STEVE_ROWS))
    for row, (name, n, fps, loop) in enumerate(STEVE_ROWS):
        for i, f in enumerate(steve_frames(name)[:n]):
            sheet.paste(f, (i * c, row * c))
    save(sheet, 'characters/steve/steve_sheet.png')
    save(hstack([steve_sleep(k) for k in (0, 1, 0)]), 'characters/steve/steve_sleep.png')


def build_all():
    build_floor(); build_walls(); build_sky()
    build_desk(); build_chair(); build_cabinet(); build_rug(); build_decor()
    build_computer(); build_floor_lamp(); build_pendant(); build_switch(); build_door()
    build_bookshelf(); build_clock(); build_window_frame()
    build_plant(); build_steam(); build_fx(); build_lighting(); build_steve()


if __name__ == '__main__':
    build_all()
    print('sprites ok')
