#!/usr/bin/env python3
"""Móveis e objetos interativos extras + animações novas do pato.

Gera sprites (mesma paleta/estilo da cena) e data/objects_extra.json, que o
World mescla com objects.json ao carregar. Não refaz a cena base, então pode
rodar sozinho (e não precisa de numpy):

    python casa/tools/build_extras.py
"""
import json
from common import *
import build_assets

DATA = os.path.join(ROOT, 'data')


def rect(x, y, w, h):
    return {'x': x, 'y': y, 'w': w, 'h': h}


# ----------------------------------------------------------------------------
# SPRITES
# ----------------------------------------------------------------------------

def build_armchair():
    im = new(30, 28); d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 0, 26, 16], radius=5, fill=P['r1'])            # encosto
    d.line([6, 1, 23, 1], fill=P['r2'])
    for x in (9, 15, 21):
        d.point((x, 6), fill=P['r0']); d.point((x - 3, 11), fill=P['r0'])
    d.rounded_rectangle([5, 13, 24, 22], radius=2, fill=P['r2'])          # assento
    d.line([6, 14, 23, 14], fill=P['white'])
    d.rectangle([5, 20, 24, 23], fill=P['r1']); d.line([5, 23, 24, 23], fill=P['r0'])
    for x0 in (0, 23):                                                     # braços
        d.rounded_rectangle([x0, 8, x0 + 6, 24], radius=3, fill=P['r1'])
        d.line([x0 + 1, 9, x0 + 5, 9], fill=P['r2'])
        d.line([x0 + (5 if x0 == 0 else 1), 12, x0 + (5 if x0 == 0 else 1), 23], fill=P['r0'])
    for x in (2, 25):                                                      # pés
        d.rectangle([x, 25, x + 2, 27], fill=P['w1'])
    save(edge(im, P['ink']), 'furniture/armchair.png')


def note(d, x, y, col):
    d.rectangle([x, y + 3, x + 1, y + 4], fill=col)
    d.line([x + 1, y, x + 1, y + 3], fill=col)
    d.point((x + 2, y), fill=col)


def build_record_player():
    frames = []
    for k in range(5):            # 0 = parado; 1..4 = tocando
        im = new(20, 36); d = ImageDraw.Draw(im)
        # mesinha
        d.rectangle([0, 16, 19, 19], fill=P['w3']); d.line([0, 16, 19, 16], fill=P['w4']); d.line([0, 19, 19, 19], fill=P['w1'])
        d.rectangle([2, 20, 3, 35], fill=P['w2']); d.rectangle([16, 20, 17, 35], fill=P['w2'])
        d.rectangle([2, 27, 17, 28], fill=P['w2']); d.line([2, 27, 17, 27], fill=P['w3'])
        for i, c in enumerate((P['ink'], P['b0'], P['r0'], P['ink'])):   # discos guardados
            d.rectangle([4 + i * 3, 21, 5 + i * 3, 26], fill=c)
        # toca-discos
        d.rectangle([1, 10, 18, 15], fill=P['w1']); d.line([1, 10, 18, 10], fill=P['w2'])
        d.ellipse([3, 10, 13, 15], fill=P['ink'])
        d.ellipse([7, 12, 9, 13], fill=P['r1'] if k else P['r0'])
        d.line([16, 11, 12, 13] if k else [16, 11, 16, 14], fill=P['grey'])
        d.point((16, 11), fill=P['white'])
        if k:
            hx, hy = ((4, 12), (8, 11), (12, 12), (8, 14))[k - 1]
            d.point((hx, hy), fill=P['slate'])                              # brilho girando
            d.point((14, 14), fill=P['l0'] if k % 2 else P['l1'])           # led
            for j, (bx, col) in enumerate(((3, P['l1']), (11, P['b2']))):
                y = 6 - ((k + j * 2) % 4) * 2
                note(d, bx + (k + j) % 2, y, col)
        frames.append(im)
    save(hstack(frames), 'spritesheets/record_player.png')


def painting(d, stage):
    """Paisagem na tela (área 4..17 x 4..17), desenhada por etapas."""
    if stage >= 1:
        d.rectangle([4, 4, 17, 10], fill=P['sky0']); d.line([4, 9, 17, 9], fill=P['sky1'])
    if stage >= 2:
        d.polygon([(4, 14), (9, 9), (13, 13), (17, 10), (17, 17), (4, 17)], fill=P['g1'])
        d.line([4, 14, 9, 9], fill=P['g2'])
    if stage >= 3:
        d.ellipse([12, 5, 15, 8], fill=P['l0']); d.point((13, 6), fill=P['l1'])
        d.rectangle([7, 13, 7, 16], fill=P['w1']); d.ellipse([5, 10, 9, 13], fill=P['g0'])
    if stage >= 4:
        d.rectangle([4, 16, 17, 17], fill=P['g0']); d.point((16, 16), fill=P['r1']); d.point((15, 16), fill=P['r1'])


def build_easel():
    frames = []
    for stage in range(5):        # 0 = em branco; 1..3 = pintando; 4 = pronto
        im = new(22, 34); d = ImageDraw.Draw(im)
        d.line([11, 2, 11, 31], fill=P['w1'])                               # perna de trás
        d.line([10, 0, 2, 33], fill=P['w2']); d.line([11, 0, 3, 33], fill=P['w3'])
        d.line([11, 0, 19, 33], fill=P['w2']); d.line([12, 0, 20, 33], fill=P['w3'])
        d.rectangle([2, 2, 19, 19], fill=P['w2'])                           # moldura
        d.rectangle([3, 3, 18, 18], fill=P['paper'])
        painting(d, stage)
        d.rectangle([1, 20, 20, 21], fill=P['w3']); d.line([1, 21, 20, 21], fill=P['w1'])
        for i, c in enumerate((P['r1'], P['b1'], P['l0'])):                # tintas na bandeja
            d.point((5 + i * 3, 19), fill=c)
        frames.append(edge(im, P['w0']))
    save(hstack(frames), 'spritesheets/easel.png')


def build_aquarium():
    frames = []
    fish_paths = [((6, 9), (20, 12)), ((10, 9), (16, 12)), ((14, 10), (12, 11)), ((18, 9), (8, 12))]
    for k in range(6):            # 0..3 nadando; 4..5 comendo
        im = new(30, 30); d = ImageDraw.Draw(im)
        d.rectangle([0, 20, 29, 29], fill=P['w2']); d.line([0, 20, 29, 20], fill=P['w3'])   # móvel
        d.rectangle([3, 23, 13, 27], outline=P['w1']); d.rectangle([16, 23, 26, 27], outline=P['w1'])
        d.point((12, 25), fill=P['l0']); d.point((17, 25), fill=P['l0'])
        d.rectangle([1, 2, 28, 19], fill=P['slate'])                        # aquário
        d.rectangle([2, 4, 27, 18], fill=P['b0'])
        d.rectangle([2, 4, 27, 6], fill=(42, 90, 140, 255)); d.line([2, 4, 27, 4], fill=P['b2'])
        d.rectangle([2, 16, 27, 18], fill=P['w3'])
        for x in range(3, 27, 3): d.point((x, 16 + x % 2), fill=P['w4'])
        for x, h in ((4, 7), (6, 5), (24, 8)):                              # plantinhas
            for y in range(16 - h, 16):
                d.point((x + (y % 2), y), fill=P['g2'] if y % 3 else P['g1'])
        d.rectangle([21, 13, 23, 15], fill=P['mist'])                       # pedrinha
        (ax, ay), (bx, by) = fish_paths[k % 4]
        d.rectangle([ax, ay, ax + 2, ay + 1], fill=P['l0']); d.point((ax - 1, ay), fill=P['r1'])      # peixe 1
        d.rectangle([bx, by, bx + 2, by + 1], fill=P['r2']); d.point((bx + 3, by + 1), fill=P['r1'])  # peixe 2
        for i in range(3):                                                  # bolhas
            d.point((19 + (i % 2), 14 - ((k + i * 3) % 9)), fill=P['b2'])
        if k >= 4:                                                          # ração caindo
            for x, y in ((9, 5), (13, 7 + k - 4), (16, 6), (11, 9 + k - 4)):
                d.point((x, y), fill=P['l1'])
        d.rectangle([0, 1, 29, 2], fill=P['night']); d.line([0, 1, 29, 1], fill=P['dusk'])
        d.line([3, 7, 3, 12], fill=(255, 255, 255, 90)); d.line([4, 7, 4, 9], fill=(255, 255, 255, 60))
        frames.append(edge(im, P['ink']))
    save(hstack(frames), 'spritesheets/aquarium.png')


def build_curtains():
    frames = []
    for closed in (False, True):
        im = new(56, 34); d = ImageDraw.Draw(im)
        panels = [(3, 26), (29, 52)] if closed else [(1, 7), (48, 54)]
        for x0, x1 in panels:
            d.rectangle([x0, 2, x1, 28], fill=P['r1'])
            for x in range(x0 + 1, x1, 3):
                d.line([x, 3, x, 28], fill=P['r0'])
                d.line([x + 1, 3, x + 1, 27], fill=P['r2'] if (x - x0) % 6 == 1 else P['r1'])
            d.line([x0, 28, x1, 28], fill=P['r0'])
            if not closed:                                   # amarração
                d.line([x0, 18, x1, 18], fill=P['l0'])
        d.rectangle([0, 0, 55, 1], fill=P['w0']); d.line([0, 0, 55, 0], fill=P['w2'])           # varão
        d.rectangle([0, 0, 1, 2], fill=P['l0']); d.rectangle([54, 0, 55, 2], fill=P['l0'])
        frames.append(im)
    save(hstack(frames), 'spritesheets/curtains.png')


def build_fx():
    heart = ['.XX.XX.', 'XXXXXXX', 'XXXXXXX', '.XXXXX.', '..XXX..', '...X...']
    frames = []
    for k in range(4):
        im = new(16, 16); px = im.load()
        col = (P['r2'], P['r1'], P['r1'], P['r0'])[k]
        oy = 8 - k * 2
        for y, row in enumerate(heart):
            for x, ch in enumerate(row):
                if ch == 'X':
                    px[4 + x, oy + y] = col if k < 3 else col[:3] + (150,)
        if k < 2: px[5, oy + 1] = P['white']
        frames.append(im)
    save(hstack(frames), 'animations/fx_heart.png')
    frames = []
    for k in range(4):
        im = new(16, 16); d = ImageDraw.Draw(im)
        for i, (x, y0) in enumerate(((5, 1), (9, 3), (12, 0), (7, 5))):
            y = y0 + k * 3
            if y < 14:
                d.line([x, y, x, y + 1], fill=P['b1']); d.point((x, y), fill=P['b2'])
        frames.append(im)
    save(hstack(frames), 'animations/fx_drops.png')


def build_bed():
    """Cama vista de cima (3/4). Quadros: 0 vazia; 1-2 o pato dormindo (respirando)."""
    cab = build_assets.pato_cell(0, 1).crop((8, 1, 24, 15))        # cabeça de frente
    d = ImageDraw.Draw(cab)
    for x0 in (3, 9):                                               # olhos fechados nos óculos
        d.rectangle([x0, 6, x0 + 3, 8], fill=(88, 170, 70, 255))
        d.line([x0, 7, x0 + 3, 7], fill=P['ink'])
    frames = []
    for k in range(3):
        im = new(32, 56); d = ImageDraw.Draw(im)
        d.rectangle([1, 8, 30, 52], fill=P['w1'])                                   # estrado
        d.rectangle([2, 9, 29, 51], fill=P['paper'])                                # lençol
        d.rounded_rectangle([5, 11, 26, 20], radius=3, fill=P['white'])             # travesseiro
        d.line([6, 19, 25, 19], fill=P['mist']); d.point((7, 12), fill=P['mist']); d.point((24, 12), fill=P['mist'])
        topo = 22 if k == 0 else 19
        if k:
            im.alpha_composite(cab, (8, 5))
        resp = 1 if k == 2 else 0
        d.rounded_rectangle([2, topo - resp, 29, 51], radius=2, fill=P['b0'])       # cobertor
        if k:                                                                       # volume do corpo
            d.ellipse([7, topo + 1 - resp, 24, topo + 20], fill=(38, 72, 118, 255))
            d.arc([7, topo + 1 - resp, 24, topo + 20], 200, 340, fill=P['b1'])
        d.rectangle([2, topo - resp, 29, topo + 2 - resp], fill=P['paper'])         # dobra do lençol
        d.line([2, topo + 3 - resp, 29, topo + 3 - resp], fill=P['mist'])
        for yy in range(topo + 8, 50, 6):                                           # costura do edredom
            for xx in range(5, 28, 6):
                d.point((xx + (yy // 6) % 2 * 3, yy), fill=P['b1'])
        d.rectangle([0, 0, 31, 9], fill=P['w2']); d.line([0, 0, 31, 0], fill=P['w4'])  # cabeceira
        d.line([0, 1, 31, 1], fill=P['w3'])
        for xx in (5, 11, 17, 23):
            d.line([xx, 3, xx, 7], fill=P['w1'])
        d.rectangle([0, 0, 2, 10], fill=P['w1']); d.rectangle([29, 0, 31, 10], fill=P['w1'])
        d.rectangle([0, 51, 31, 55], fill=P['w2']); d.line([0, 51, 31, 51], fill=P['w3'])   # pé da cama
        d.rectangle([0, 51, 2, 55], fill=P['w1']); d.rectangle([29, 51, 31, 55], fill=P['w1'])
        frames.append(edge(im, P['w0']))
    save(hstack(frames), 'spritesheets/bed.png')


def soft_shadow(oid, x, y, w, h, ext):
    """Mesmo estilo de build_scene.build_shadows (luz do norte, sombra para o sul)."""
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
        states=None, default='default', actions=None, layer='sorted'):
    o = {'id': id_, 'name': name, 'type': 'interactive', 'render_layer': layer, 'editor_layer': 'Interativos',
         'sprite': {'file': sprite, 'frame_size': list(fs), 'frames': frames},
         'position': {'x': pos[0], 'y': pos[1]}, 'sort_y': sort_y,
         'collision': rect(coll[0] - pos[0], coll[1] - pos[1], coll[2], coll[3]) if coll else None,
         'states': states or {'default': {'frame': 0}}, 'default_state': default,
         'interaction': {'hitbox': rect(hit[0] - pos[0], hit[1] - pos[1], hit[2], hit[3]) if hit else None,
                         'facing': facing, 'stand_point': {'x': stand[0], 'y': stand[1]} if stand else None,
                         'actions': actions or []}}
    return o


def an(sheet, fs, frames, fps, loop):
    return {'sheet': sheet, 'frame_size': list(fs), 'frames': frames, 'fps': fps, 'loop': loop}


def build_data():
    anims = {
        'record_spin': an('spritesheets/record_player.png', (20, 36), [1, 2, 3, 4], 4, True),
        'easel_painting': an('spritesheets/easel.png', (22, 34), [1, 2, 3], 0.4, True),
        'aquarium_swim': an('spritesheets/aquarium.png', (30, 30), [0, 1, 2, 3], 2, True),
        'aquarium_feed': an('spritesheets/aquarium.png', (30, 30), [4, 5, 4, 5], 3, False),
        'fx_heart': an('animations/fx_heart.png', (16, 16), [0, 1, 2, 3], 5, False),
        'fx_drops': an('animations/fx_drops.png', (16, 16), [0, 1, 2, 3, 0, 1, 2, 3], 8, False),
        'bed_sleep': an('spritesheets/bed.png', (32, 56), [1, 1, 2, 2], 1.2, True),
    }
    objects = [
        obj('armchair', 'Poltrona', 'furniture/armchair.png', (30, 28), 1, (196, 100), 110,
            coll=(197, 108, 28, 18), hit=(190, 120, 42, 30), stand=(211, 140),
            actions=[{'name': 'sit', 'label': 'Sentar na poltrona', 'message': 'Steve se acomoda na poltrona.',
                      'seat': {'x': 211, 'y': 124, 'facing': 'down', 'anim': 'sit_down', 'use_anim': 'sit_down',
                               'exit': {'x': 211, 'y': 140}}}]),
        obj('record_player', 'Toca-discos', 'spritesheets/record_player.png', (20, 36), 5, (146, 37), 73,
            coll=(147, 67, 18, 6), hit=(138, 64, 36, 30), stand=(156, 84),
            states={'off': {'frame': 0}, 'on': {'animation': 'record_spin'}}, default='off',
            actions=[{'name': 'play', 'label': 'Tocar um disco', 'from': 'off', 'to': 'on', 'steve_anim': 'interact',
                      'message': 'Steve coloca um disco para tocar.'},
                     {'name': 'stop', 'label': 'Parar a música', 'from': 'on', 'to': 'off', 'steve_anim': 'interact',
                      'message': 'A música para.'}]),
        obj('easel', 'Cavalete de pintura', 'spritesheets/easel.png', (22, 34), 5, (26, 92), 126,
            coll=(29, 120, 16, 6), hit=(16, 124, 44, 28), stand=(37, 140),
            states={'blank': {'frame': 0}, 'painting': {'animation': 'easel_painting'}, 'painted': {'frame': 4}},
            default='blank',
            actions=[{'name': 'paint', 'label': 'Pintar um quadro', 'from': ['blank', 'painted'], 'to': 'painting',
                      'message': 'Steve pega o pincel.',
                      'seat': {'x': 37, 'y': 140, 'facing': 'up', 'anim': 'paint_up', 'use_anim': 'paint_up',
                               'exit': {'x': 37, 'y': 142}, 'on_leave': 'finish'}},
                     {'name': 'finish', 'hidden': True, 'from': 'painting', 'to': 'painted',
                      'message': 'Steve termina um quadro.', 'fx': {'anim': 'fx_heart', 'x': 3, 'y': -12}},
                     {'name': 'clean', 'label': 'Começar uma tela nova', 'from': 'painted', 'to': 'blank',
                      'steve_anim': 'interact'}]),
        obj('aquarium', 'Aquário', 'spritesheets/aquarium.png', (30, 30), 6, (166, 160), 190,
            coll=(167, 182, 28, 8), hit=(158, 186, 46, 24), stand=(181, 200),
            states={'default': {'animation': 'aquarium_swim'}},
            actions=[{'name': 'feed', 'label': 'Alimentar os peixes', 'animation': 'aquarium_feed', 'to': 'default',
                      'steve_anim': 'interact', 'message': 'Steve dá comida aos peixes.',
                      'fx': {'anim': 'fx_heart', 'x': 7, 'y': -10}}]),
        obj('bed', 'Cama', 'spritesheets/bed.png', (32, 56), 3, (205, 144), 200,
            coll=(205, 150, 32, 50), hit=(186, 158, 24, 32), stand=(199, 176), facing='right',
            states={'empty': {'frame': 0}, 'sleeping': {'animation': 'bed_sleep'}}, default='empty',
            actions=[{'name': 'sleep', 'label': 'Dormir', 'from': 'empty', 'to': 'sleeping',
                      'message': 'Steve se enfia debaixo das cobertas.',
                      'seat': {'x': 221, 'y': 201, 'facing': 'down', 'anim': 'idle_down', 'use_anim': 'idle_down',
                               'hidden': True, 'fx': {'anim': 'fx_zzz', 'x': 20, 'y': -6},
                               'exit': {'x': 199, 'y': 176}, 'on_leave': 'wake'}},
                     {'name': 'wake', 'hidden': True, 'from': 'sleeping', 'to': 'empty',
                      'message': 'Steve acorda e se espreguiça.', 'fx': {'anim': 'fx_interact', 'x': 8, 'y': 2}}]),
    ]
    for side, x in (('left', 46), ('right', 158)):
        objects.append(obj(f'curtain_{side}', f'Cortina {"esquerda" if side == "left" else "direita"}',
                           'spritesheets/curtains.png', (56, 34), 2, (x, 6), 5, layer='wall_mounted',
                           states={'open': {'frame': 0}, 'closed': {'frame': 1}}, default='open',
                           actions=[{'name': 'close', 'hidden': True, 'from': 'open', 'to': 'closed'},
                                    {'name': 'open', 'hidden': True, 'from': 'closed', 'to': 'open'}]))

    patch = {
        'plant_corner': {'type': 'interactive', 'interaction': {
            'hitbox': rect(0, 18, 34, 30), 'facing': 'left', 'stand_point': {'x': 42, 'y': 88},
            'actions': [{'name': 'water', 'label': 'Regar a planta', 'steve_anim': 'interact',
                         'message': 'Steve rega a planta.', 'fx': {'anim': 'fx_drops', 'x': 0, 'y': -2}}]}},
        'storage_box': {'position': {'x': 56, 'y': 186}, 'sort_y': 200},   # abre espaço para a cama
        'desk_cup': {'type': 'interactive', 'interaction': {
            'hitbox': rect(-6, 29, 22, 22), 'facing': 'up', 'stand_point': {'x': 92, 'y': 92},
            'actions': [{'name': 'drink', 'label': 'Tomar um café', 'steve_anim': 'interact',
                         'message': 'Steve toma um gole de café.', 'fx': {'anim': 'fx_heart', 'x': -5, 'y': -14}}]}},
    }
    for side in ('left', 'right'):
        c = f'curtain_{side}'
        patch[f'window_{side}'] = {'add_actions': [
            {'name': 'close_curtains', 'label': 'Fechar a cortina', 'when': {'object': c, 'state': 'open'},
             'steve_anim': 'interact', 'affects': [{'object': c, 'action': 'close'}]},
            {'name': 'open_curtains', 'label': 'Abrir a cortina', 'when': {'object': c, 'state': 'closed'},
             'steve_anim': 'interact', 'affects': [{'object': c, 'action': 'open'}]}]}

    shadows = [soft_shadow('bed', 205, 152, 32, 48, 5), soft_shadow('armchair', 197, 110, 28, 16, 5), soft_shadow('record_player', 147, 66, 18, 6, 4),
               soft_shadow('easel', 29, 121, 16, 5, 3), soft_shadow('aquarium', 167, 182, 28, 8, 4)]
    lights = [{'id': 'aquarium_glow', 'position': {'x': 181, 'y': 172}, 'radius': 40, 'color': [80, 190, 255],
               'intensity': 0.55, 'mask': 'soft'},
              {'id': 'record_glow', 'position': {'x': 156, 'y': 52}, 'radius': 18, 'color': [255, 180, 90],
               'intensity': 0.5, 'mask': 'soft', 'enabled_by': {'object': 'record_player', 'states': ['on']}}]
    extra = {
        'schema': 'steve_world/objects_extra@1',
        'note': 'Gerado por tools/build_extras.py. Mesclado por World ao carregar objects.json.',
        'objects': objects, 'patch_objects': patch,
        'patch_shadows': {'shadow_storage_box': {'position': {'x': 55, 'y': 190}}}, 'anims': anims, 'lights': lights, 'shadows': shadows,
        'beam_blockers': {f'beam_{s}': {'object': f'curtain_{s}', 'states': ['closed'], 'factor': 0.12}
                          for s in ('left', 'right')},
        'window_covers': {f'window_{s}': {'object': f'curtain_{s}', 'states': ['closed']} for s in ('left', 'right')},
    }
    with open(os.path.join(DATA, 'objects_extra.json'), 'w', encoding='utf-8') as f:
        json.dump(extra, f, indent=1, ensure_ascii=False)


def build_steve_data():
    import build_scene
    build_assets.build_steve()
    with open(os.path.join(DATA, 'steve.json'), 'w', encoding='utf-8') as f:
        json.dump(build_scene.STEVE, f, indent=1, ensure_ascii=False)


def main():
    build_armchair(); build_bed(); build_record_player(); build_easel(); build_aquarium(); build_curtains(); build_fx()
    build_data()
    build_steve_data()
    print('extras ok')


if __name__ == '__main__':
    main()
