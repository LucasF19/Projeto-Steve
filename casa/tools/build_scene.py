#!/usr/bin/env python3
"""Monta metadados (JSON), sombras, camadas PNG, .pxo e paleta a partir dos sprites."""
import json, zipfile, io
from common import *
from build_assets import STEVE_ROWS

DATA = os.path.join(ROOT, 'data')
os.makedirs(DATA, exist_ok=True)

LAYER_ORDER = ['floor_decor', 'wall_mounted', 'sorted', 'overhead']


def rel(wr, pos):
    return {'x': wr[0] - pos[0], 'y': wr[1] - pos[1], 'w': wr[2], 'h': wr[3]}


def size_of(path):
    return Image.open(os.path.join(A, path)).size


OBJECTS = []
ANIMS = {}


def anim(id_, sheet, frame_size, frames, fps, loop):
    ANIMS[id_] = {'sheet': sheet, 'frame_size': list(frame_size), 'frames': frames, 'fps': fps, 'loop': loop}


def add(id_, name, type_, sprite, pos, layer='sorted', sort_y=0, coll=None, editor_layer='Moveis',
        frame_size=None, hit=None, actions=None, states=None, default='default', facing='up',
        stand=None, lights=None, shadow=None, extra=None):
    w, h = size_of(sprite)
    fs = frame_size or (w, h)
    o = {
        'id': id_, 'name': name, 'type': type_, 'render_layer': layer, 'editor_layer': editor_layer,
        'sprite': {'file': sprite, 'frame_size': list(fs), 'frames': w // fs[0]},
        'position': {'x': pos[0], 'y': pos[1]}, 'sort_y': sort_y,
        'collision': (rel(coll, pos) if isinstance(coll, tuple) else coll),
        'states': states or {'default': {'frame': 0}}, 'default_state': default,
    }
    if hit is not None or actions:
        o['interaction'] = {'hitbox': rel(hit, pos) if hit else None, 'facing': facing,
                            'stand_point': ({'x': stand[0], 'y': stand[1]} if stand else None), 'actions': actions or []}
    if lights: o['linked_lights'] = lights
    if shadow: o['shadow'] = shadow
    if extra: o.update(extra)
    OBJECTS.append(o)
    return o


# ---------------------------------------------------------------- animações
anim('computer_start', 'spritesheets/computer.png', (32, 24), [0, 1, 2, 3], 4, False)
anim('computer_shutdown', 'spritesheets/computer.png', (32, 24), [3, 2, 1, 0], 6, False)
anim('monitor_idle', 'spritesheets/computer.png', (32, 24), [4, 5, 6, 7], 3, True)
anim('door_open', 'spritesheets/door.png', (32, 16), [0, 1, 2, 3], 8, False)
anim('door_close', 'spritesheets/door.png', (32, 16), [3, 2, 1, 0], 8, False)
anim('plant_sway', 'animations/plant_sway.png', (16, 24), [0, 1, 2, 3], 3, True)
anim('cup_steam', 'animations/cup_steam.png', (6, 8), [0, 1, 2], 3, True)
anim('fx_zzz', 'animations/fx_zzz.png', (16, 16), [0, 1, 2, 3], 2, True)
anim('fx_interact', 'animations/fx_interact.png', (16, 16), [0, 1, 2, 3], 10, False)
for k in ('day', 'dusk', 'night'):
    anim(f'window_scenery_{k}', f'animations/window_scenery_{k}.png', (44, 22), [0, 1, 2, 3], 2, True)

# ---------------------------------------------------------------- móveis
add('rug_center', 'Tapete', 'furniture', 'furniture/rug_center.png', (96, 120), layer='floor_decor', editor_layer='Moveis')
add('desk', 'Mesa de trabalho', 'furniture', 'furniture/desk.png', (48, 44), sort_y=72, coll=(48, 48, 48, 24), shadow=True)
add('chair_seat', 'Cadeira (assento)', 'furniture', 'furniture/chair_seat.png', (64, 66), layer='floor_decor', sort_y=1)
add('chair_back', 'Cadeira (encosto)', 'furniture', 'furniture/chair_back.png', (64, 74), sort_y=84, coll=(66, 76, 12, 6),
    extra={'overlay_when_seated': True})
add('cabinet', 'Armário baixo', 'furniture', 'furniture/cabinet.png', (18, 160), sort_y=192, coll=(18, 172, 32, 20), shadow=True)

# ---------------------------------------------------------------- decorativos
add('wall_picture', 'Quadro de paisagem', 'decor', 'furniture/wall_picture.png', (24, 10), layer='wall_mounted', editor_layer='Decorativos')
add('cabinet_vase', 'Vaso com flor', 'decor', 'furniture/vase.png', (24, 155), sort_y=193, editor_layer='Decorativos')
add('cabinet_books', 'Pilha de livros (armário)', 'decor', 'furniture/book_stack.png', (36, 160), sort_y=194, editor_layer='Decorativos')
add('desk_books', 'Pilha de livros (mesa)', 'decor', 'furniture/book_stack.png', (50, 50), sort_y=73, editor_layer='Decorativos')
add('desk_cup', 'Caneca', 'decor', 'furniture/cup.png', (86, 51), sort_y=73, editor_layer='Decorativos')
add('storage_box', 'Caixa de papelão', 'decor', 'furniture/storage_box.png', (206, 176), sort_y=190, coll=(206, 180, 16, 10),
    editor_layer='Decorativos', shadow=True)

# ---------------------------------------------------------------- animados
add('plant_corner', 'Planta do canto', 'decor', 'animations/plant_sway.png', (20, 52), frame_size=(16, 24), sort_y=76,
    coll=(23, 69, 10, 7), editor_layer='Animados', states={'default': {'animation': 'plant_sway'}}, shadow=True)
add('desk_cup_steam', 'Vapor da caneca', 'decor', 'animations/cup_steam.png', (86, 43), frame_size=(6, 8), sort_y=74,
    editor_layer='Animados', states={'default': {'animation': 'cup_steam'}})

# ---------------------------------------------------------------- interativos
add('desk_computer', 'Computador', 'interactive', 'spritesheets/computer.png', (56, 32), frame_size=(32, 24), sort_y=73,
    editor_layer='Interativos', hit=(56, 76, 32, 28), stand=(72, 92), facing='up',
    states={'off': {'frame': 0}, 'on': {'animation': 'monitor_idle'}}, default='off', lights=['monitor_glow'],
    actions=[
        {'name': 'turn_on', 'label': 'Ligar computador', 'from': 'off', 'to': 'on', 'animation': 'computer_start', 'steve_anim': 'interact'},
        {'name': 'turn_off', 'label': 'Desligar computador', 'from': 'on', 'to': 'off', 'animation': 'computer_shutdown', 'steve_anim': 'interact'},
        {'name': 'use', 'label': 'Usar computador', 'requires': 'on', 'handler': 'use_computer',
         'seat': {'x': 72, 'y': 80, 'facing': 'up', 'anim': 'sit_up', 'use_anim': 'use_computer', 'exit': {'x': 72, 'y': 92}}},
    ])

add('floor_lamp', 'Luminária de chão', 'interactive', 'spritesheets/floor_lamp.png', (220, 42), frame_size=(16, 32), sort_y=74,
    coll=(222, 66, 12, 8), editor_layer='Interativos', hit=(212, 62, 36, 28), stand=(228, 84), facing='up', shadow=True,
    states={'off': {'frame': 0}, 'on': {'frame': 1}}, default='off', lights=['floor_lamp_light'],
    actions=[
        {'name': 'turn_on', 'label': 'Acender luminária', 'from': 'off', 'to': 'on', 'steve_anim': 'interact'},
        {'name': 'turn_off', 'label': 'Apagar luminária', 'from': 'on', 'to': 'off', 'steve_anim': 'interact'},
    ])

add('ceiling_light', 'Luminária de teto', 'device', 'spritesheets/ceiling_light.png', (120, 0), layer='wall_mounted', frame_size=(16, 26),
    editor_layer='Interativos', states={'off': {'frame': 0}, 'on': {'frame': 1}}, default='off', lights=['ceiling_light_light'],
    actions=[
        {'name': 'turn_on', 'label': 'Acender teto', 'from': 'off', 'to': 'on'},
        {'name': 'turn_off', 'label': 'Apagar teto', 'from': 'on', 'to': 'off'},
    ], extra={'interaction': {'hitbox': None, 'remote_only': True, 'stand_point': None, 'facing': 'up', 'actions': [
        {'name': 'turn_on', 'label': 'Acender teto', 'from': 'off', 'to': 'on'},
        {'name': 'turn_off', 'label': 'Apagar teto', 'from': 'on', 'to': 'off'}]}})

add('light_switch', 'Interruptor do teto', 'interactive', 'spritesheets/light_switch.png', (102, 26), layer='wall_mounted', frame_size=(8, 10),
    editor_layer='Interativos', hit=(92, 48, 28, 30), stand=(104, 72), facing='up',
    states={'off': {'frame': 0}, 'on': {'frame': 1}}, default='off',
    actions=[
        {'name': 'turn_on', 'label': 'Ligar interruptor', 'from': 'off', 'to': 'on', 'steve_anim': 'interact',
         'affects': [{'object': 'ceiling_light', 'action': 'turn_on'}]},
        {'name': 'turn_off', 'label': 'Desligar interruptor', 'from': 'on', 'to': 'off', 'steve_anim': 'interact',
         'affects': [{'object': 'ceiling_light', 'action': 'turn_off'}]},
    ])

add('wall_clock', 'Relógio de parede', 'interactive', 'objects/wall_clock_face.png', (218, 12), layer='wall_mounted',
    editor_layer='Interativos', hit=(204, 48, 36, 30), stand=(212, 72), facing='up',
    actions=[{'name': 'check_time', 'label': 'Ver as horas', 'handler': 'check_time', 'steve_anim': 'idle'}],
    extra={'clock': {'center': {'x': 6, 'y': 6}, 'hour_len': 3, 'minute_len': 4, 'hour_color': '10141f', 'minute_color': '2e3347'}})

add('bookshelf', 'Estante de livros', 'interactive', 'objects/bookshelf.png', (112, 24), sort_y=64, coll=(112, 48, 32, 16),
    editor_layer='Interativos', hit=(104, 60, 48, 30), stand=(128, 78), facing='up', shadow=True,
    actions=[
        {'name': 'browse', 'label': 'Consultar documentos', 'handler': 'browse_books', 'steve_anim': 'interact'},
        {'name': 'read', 'label': 'Ler um livro', 'handler': 'read_books', 'steve_anim': 'interact'},
    ])

add('window_left', 'Janela esquerda', 'interactive', 'objects/window_frame.png', (46, 6), layer='wall_mounted', editor_layer='Janelas',
    hit=(30, 48, 76, 34), stand=(36, 72), facing='up',
    actions=[{'name': 'look_outside', 'label': 'Olhar a paisagem', 'handler': 'look_outside', 'steve_anim': 'idle'}])
add('window_right', 'Janela direita', 'interactive', 'objects/window_frame.png', (158, 6), layer='wall_mounted', editor_layer='Janelas',
    hit=(152, 48, 68, 34), stand=(180, 72), facing='up',
    actions=[{'name': 'look_outside', 'label': 'Olhar a paisagem', 'handler': 'look_outside', 'steve_anim': 'idle'}])

add('door_south', 'Porta para a sala', 'interactive', 'spritesheets/door.png', (112, 208), layer='wall_mounted', frame_size=(32, 16),
    editor_layer='Portas', hit=(104, 184, 48, 28), stand=(128, 196), facing='down',
    states={'closed': {'frame': 0}, 'open': {'frame': 3}}, default='closed',
    coll={'by_state': {'closed': {'x': 0, 'y': 0, 'w': 32, 'h': 16}, 'open': None}},
    actions=[
        {'name': 'open', 'label': 'Abrir porta', 'from': 'closed', 'to': 'open', 'animation': 'door_open', 'steve_anim': 'interact'},
        {'name': 'close', 'label': 'Fechar porta', 'from': 'open', 'to': 'closed', 'animation': 'door_close', 'steve_anim': 'interact'},
        {'name': 'pass_through', 'label': 'Atravessar', 'requires': 'open', 'handler': 'leave_room', 'target_room': 'living_room'},
    ],
    extra={'trigger': {'state': 'open', 'rect': {'x': 0, 'y': 8, 'w': 32, 'h': 8}, 'event': 'leave_room', 'target_room': 'living_room'}})


# ---------------------------------------------------------------- sombras (luz vinda do norte -> sombra cai para o sul)
def build_shadows():
    shadows = []
    tall = {'desk': 6, 'cabinet': 6, 'plant_corner': 5, 'floor_lamp': 7, 'bookshelf': 7, 'storage_box': 3}
    for o in OBJECTS:
        if not o.get('shadow') or not isinstance(o.get('collision'), dict) or 'x' not in o['collision']:
            continue
        c = o['collision']; px, py = o['position']['x'], o['position']['y']
        wx, wy, w, h = px + c['x'], py + c['y'], c['w'], c['h']
        ext = tall.get(o['id'], 4)
        im = new(w + 2, h + ext); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, w + 1, h - 1], fill=(16, 20, 31, 80))
        for i in range(ext):
            d.line([0, h + i, w + 1, h + i], fill=(16, 20, 31, int(55 * (1 - i / ext))))
        rel_path = f'lighting/shadows/shadow_{o["id"]}.png'
        save(im, rel_path)
        shadows.append({'id': f'shadow_{o["id"]}', 'of': o['id'], 'sprite': rel_path,
                        'frame_size': [w + 2, h + ext], 'position': {'x': wx - 1, 'y': wy}, 'alpha_scales_with_daylight': True})
    # oclusão ambiente junto às paredes
    ao = new(SCENE_W, SCENE_H); px = ao.load()
    for i, a in enumerate((70, 45, 25, 12, 5)):
        for x in range(16, 240):
            px[x, 48 + i] = (16, 20, 31, a); px[x, 207 - i] = (16, 20, 31, a // 2)
        for y in range(48, 208):
            px[16 + i, y] = (16, 20, 31, a); px[239 - i, y] = (16, 20, 31, a)
    save(ao, 'lighting/shadows/ambient_occlusion.png')
    shadows.insert(0, {'id': 'ambient_occlusion', 'of': None, 'sprite': 'lighting/shadows/ambient_occlusion.png',
                       'frame_size': [SCENE_W, SCENE_H], 'position': {'x': 0, 'y': 0}, 'alpha_scales_with_daylight': False})
    return shadows


# ---------------------------------------------------------------- iluminação
LIGHTS = {
    'description': 'Formato aditivo: máscaras RGB sobre preto. Render: superfície de luz = ambiente; somar (BLEND_RGB_ADD) cada luz ativa tingida; multiplicar (BLEND_RGB_MULT) no quadro.',
    'masks': {'soft': 'lighting/light_radial_soft.png', 'banded': 'lighting/light_radial_banded.png', 'mask_size': 128},
    'ambient_keyframes': [[0, [40, 52, 100]], [5, [40, 52, 100]], [6.5, [220, 160, 150]], [8, [255, 255, 255]],
                          [17, [255, 255, 255]], [18.5, [255, 190, 150]], [20.5, [40, 52, 100]], [24, [40, 52, 100]]],
    'sky_keyframes': [[0, 'night'], [5, 'night'], [6.5, 'dusk'], [8, 'day'], [17, 'day'], [18.5, 'dusk'], [20.5, 'night'], [24, 'night']],
    'lights': [
        {'id': 'ceiling_light_light', 'position': {'x': 128, 'y': 112}, 'radius': 125, 'color': [255, 214, 150], 'intensity': 0.95,
         'mask': 'banded', 'enabled_by': {'object': 'ceiling_light', 'states': ['on']}},
        {'id': 'floor_lamp_light', 'position': {'x': 228, 'y': 56}, 'radius': 72, 'color': [255, 190, 110], 'intensity': 0.9,
         'mask': 'banded', 'enabled_by': {'object': 'floor_lamp', 'states': ['on']}},
        {'id': 'monitor_glow', 'position': {'x': 72, 'y': 60}, 'radius': 40, 'color': [110, 190, 255], 'intensity': 0.65,
         'mask': 'soft', 'enabled_by': {'object': 'desk_computer', 'states': ['on']}},
    ],
    'beams': [
        {'id': 'beam_left', 'window': 'window_left', 'position': {'x': 52, 'y': 48},
         'sprites': {'day': 'lighting/window_beam_day.png', 'dusk': 'lighting/window_beam_dusk.png', 'night': 'lighting/window_beam_moon.png'}},
        {'id': 'beam_right', 'window': 'window_right', 'position': {'x': 164, 'y': 48},
         'sprites': {'day': 'lighting/window_beam_day.png', 'dusk': 'lighting/window_beam_dusk.png', 'night': 'lighting/window_beam_moon.png'}},
    ],
    'beam_intensity_by_sky': {'day': 1.0, 'dusk': 0.7, 'night': 0.45},
}

SCENE = {
    'name': 'Escritório do Steve (fatia vertical)', 'tile': TILE, 'size': {'w': SCENE_W, 'h': SCENE_H},
    'scale_hint': 3, 'spawn': {'x': 128, 'y': 150, 'facing': 'down'}, 'start_hour': 12.0,
    'rooms': [{'id': 'office', 'rect': [16, 48, 224, 160]}, {'id': 'living_room', 'status': 'não incluída nesta fatia'}],
    'static_collision': [
        {'id': 'wall_north', 'x': 0, 'y': 0, 'w': 256, 'h': 48}, {'id': 'wall_west', 'x': 0, 'y': 0, 'w': 16, 'h': 224},
        {'id': 'wall_east', 'x': 240, 'y': 0, 'w': 16, 'h': 224},
        {'id': 'wall_south_left', 'x': 0, 'y': 208, 'w': 112, 'h': 16}, {'id': 'wall_south_right', 'x': 144, 'y': 208, 'w': 112, 'h': 16},
    ],
    'background': [{'id': 'floor', 'sprite': 'background/floor.png', 'z': 'floor'}, {'id': 'walls', 'sprite': 'background/walls.png', 'z': 'walls'}],
    'render_order': ['sky', 'floor', 'walls', 'shadows', 'floor_decor', 'wall_mounted', 'sorted', 'overhead', 'lighting', 'hud'],
    'windows': [
        {'id': 'window_left', 'hole': [52, 10, 44, 22]}, {'id': 'window_right', 'hole': [164, 10, 44, 22]}],
    'sky': {k: {'sky': f'background/sky_{k}.png', 'clouds': f'animations/window_clouds_{k}.png', 'scenery_anim': f'window_scenery_{k}'} for k in ('day', 'dusk', 'night')},
    'clouds': {'speed_px_per_s': 1.5, 'size': [88, 10], 'y': 3},
}

STEVE = {
    'id': 'steve', 'sheet': 'characters/steve/steve_sheet.png', 'cell': [32, 32], 'anchor': [16, 28],
    'speed_px_per_s': 56, 'feet_collision': {'w': 12, 'h': 6}, 'shadow': None,  # o pato já traz a sombra
    'animations': {name: {'row': i, 'frames': n, 'fps': fps, 'loop': loop} for i, (name, n, fps, loop) in enumerate(STEVE_ROWS)},
    'sleep': {'sheet': 'characters/steve/steve_sleep.png', 'cell': [32, 32], 'frames': 3, 'fps': 1.5, 'loop': True, 'fx': 'fx_zzz'},
    'notes': 'Personagem: pato (gerado de characters/steve/pato_todas_direcoes.png). Células 32x32, âncora nos pés.',
}

TOTAL_STEVE_NOTE = 'idle_*, interact_*, sit_up e use_computer completam o conjunto pedido; sleep exige a cama (fora da fatia).'


# ---------------------------------------------------------------- composição / camadas
def frame_image(o, state=None):
    state = state or o['default_state']
    st = o['states'][state]
    fs = o['sprite']['frame_size']
    sheet = load(o['sprite']['file'])
    if 'frame' in st:
        idx = st['frame']
    else:
        idx = ANIMS[st['animation']]['frames'][0]
    return sheet.crop((idx * fs[0], 0, (idx + 1) * fs[0], fs[1]))


def paste_objs(canvas, objs):
    for o in sorted(objs, key=lambda o: (LAYER_ORDER.index(o['render_layer']), o['sort_y'])):
        canvas.alpha_composite(frame_image(o), (o['position']['x'], o['position']['y']))


def additive_to_alpha(im, mult=1.0):
    arr = np.array(im.convert('RGB')).astype(float) * mult
    a = np.clip(arr.max(axis=2), 0, 255)
    out = np.zeros((im.size[1], im.size[0], 4), dtype=np.uint8)
    nz = a > 0
    for c in range(3):
        out[..., c][nz] = np.clip(arr[..., c][nz] / a[nz] * 255, 0, 255)
    out[..., 3] = a.astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


def build_layers(shadows):
    full = lambda: new(SCENE_W, SCENE_H)
    by = lambda el: [o for o in OBJECTS if o['editor_layer'] == el]
    layers = []
    # céu (dia) atrás das janelas
    sky = full()
    for (x, y, w, h) in WIN_HOLES:
        sky.alpha_composite(load('background/sky_day.png'), (x, y))
        sky.alpha_composite(load('animations/window_scenery_day.png').crop((0, 0, 44, 22)), (x, y))
    layers.append(('00_Ceu', sky, True))
    layers.append(('01_Piso', load('background/floor.png'), True))
    layers.append(('02_Paredes', load('background/walls.png'), True))
    sh = full()
    for s in shadows:
        sh.alpha_composite(load(s['sprite']), (s['position']['x'], s['position']['y']))
    layers.append(('08_Sombras', sh, True))
    for name, el in (('03_Portas', 'Portas'), ('04_Janelas', 'Janelas'), ('05_Moveis', 'Moveis'),
                     ('06_Decorativos', 'Decorativos'), ('07_Interativos', 'Interativos'), ('10_Animados', 'Animados')):
        im = full(); paste_objs(im, by(el)); layers.append((name, im, True))
    # iluminação: feixes do dia (visível) e brilhos das luminárias (oculto)
    lb = full()
    for b in LIGHTS['beams']:
        lb.alpha_composite(additive_to_alpha(load(b['sprites']['day'])), (b['position']['x'], b['position']['y']))
    layers.append(('09a_Iluminacao_Janelas', lb, True))
    lg = full()
    for l in LIGHTS['lights']:
        r = l['radius']
        m = load(LIGHTS['masks'][l['mask']]).convert('RGB').resize((2 * r, 2 * r), Image.BILINEAR)
        arr = np.array(m).astype(float) / 255.0 * np.array(l['color']) * l['intensity'] * 0.55
        g = additive_to_alpha(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB'))
        lg.alpha_composite(g, (l['position']['x'] - r, l['position']['y'] - r))
    layers.append(('09b_Iluminacao_Luminarias', lg, False))
    return layers


def write_pxo(path, layers):
    W, H = SCENE_W, SCENE_H
    n = len(layers)
    flat = new(W, H)
    for _, im, vis in layers:
        if vis: flat.alpha_composite(im)
    meta = {
        'pixelorama_version': 'v1.1', 'pxo_version': 4, 'size_x': W, 'size_y': H, 'color_mode': 4,
        'tile_mode_x_basis_x': W, 'tile_mode_x_basis_y': 0, 'tile_mode_y_basis_x': 0, 'tile_mode_y_basis_y': H,
        'save_path': '', 'export_file_name': 'steve_house', 'fps': 6.0, 'user_data': '',
        'symmetry_points': [W, H], 'tags': [], 'guides': [], 'brushes': [], 'reference_images': [], 'vanishing_points': [],
        'layers': [{'name': nm, 'visible': vis, 'locked': False, 'blend_mode': 0, 'opacity': 1.0, 'clipping_mask': False,
                    'index': i, 'parent': -1, 'type': 0, 'new_cels_linked': False, 'linked_cels': [], 'user_data': '',
                    'ui_color': '#00000000'} for i, (nm, _, vis) in enumerate(layers)],
        'frames': [{'duration': 1.0, 'user_data': '', 'cels': [{'opacity': 1.0, 'z_index': 0, 'user_data': '', 'ui_color': '#00000000'}] * n}],
    }
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json', json.dumps(meta, indent=1))
        for i, (_, im, _) in enumerate(layers):
            z.writestr(f'image_data/frames/1/layer_{i + 1}', im.tobytes())
        z.writestr('image_data/final_images/1', flat.tobytes())


def write_palette():
    lines = ['GIMP Palette', 'Name: Steve House', 'Columns: 8', '#']
    for k, v in PAL.items():
        c = C(v)
        lines.append(f'{c[0]:3d} {c[1]:3d} {c[2]:3d}\t{k} #{v}')
    open(os.path.join(ROOT, 'assets', 'steve_house.gpl'), 'w').write('\n'.join(lines) + '\n')
    json.dump({k: '#' + v for k, v in PAL.items()}, open(os.path.join(DATA, 'palette.json'), 'w'), indent=1)


def write_collision_debug():
    from PIL import ImageDraw
    base = Image.open(os.path.join(ROOT, 'previews', '_flat.png')).convert('RGBA') if os.path.exists(os.path.join(ROOT, 'previews', '_flat.png')) else new(SCENE_W, SCENE_H)
    d = ImageDraw.Draw(base, 'RGBA')
    for r in SCENE['static_collision']:
        d.rectangle([r['x'], r['y'], r['x'] + r['w'] - 1, r['y'] + r['h'] - 1], outline=(255, 60, 60, 255), fill=(255, 60, 60, 50))
    for o in OBJECTS:
        px, py = o['position']['x'], o['position']['y']
        c = o.get('collision')
        if isinstance(c, dict) and 'x' in c:
            d.rectangle([px + c['x'], py + c['y'], px + c['x'] + c['w'] - 1, py + c['y'] + c['h'] - 1], outline=(255, 160, 30, 255), fill=(255, 160, 30, 70))
        h = (o.get('interaction') or {}).get('hitbox')
        if h:
            d.rectangle([px + h['x'], py + h['y'], px + h['x'] + h['w'] - 1, py + h['y'] + h['h'] - 1], outline=(60, 220, 255, 255))
        sp = (o.get('interaction') or {}).get('stand_point')
        if sp: d.rectangle([sp['x'] - 1, sp['y'] - 1, sp['x'] + 1, sp['y'] + 1], fill=(80, 255, 80, 255))
    save(base.resize((SCENE_W * 3, SCENE_H * 3), Image.NEAREST), 'collision/collision_debug.png')


def main():
    shadows = build_shadows()
    json.dump({'schema': 'steve_world/objects@1', 'coordinate_space': 'pixels do cenário, origem no canto superior esquerdo; collision e hitbox são RELATIVOS à position do objeto',
               'objects': OBJECTS, 'shadows': shadows}, open(os.path.join(DATA, 'objects.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump({'schema': 'steve_world/animations@1', 'animations': ANIMS}, open(os.path.join(DATA, 'animations.json'), 'w'), indent=1)
    json.dump(LIGHTS, open(os.path.join(DATA, 'lights.json'), 'w'), indent=1)
    json.dump(SCENE, open(os.path.join(DATA, 'scene.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump(STEVE, open(os.path.join(DATA, 'steve.json'), 'w'), indent=1, ensure_ascii=False)
    layers = build_layers(shadows)
    for nm, im, _ in layers:
        save(im, f'layers/{nm}.png')
    write_pxo(os.path.join(ROOT, 'steve_house.pxo'), layers)
    write_palette()
    print('cena ok:', len(OBJECTS), 'objetos,', len(ANIMS), 'animações,', len(layers), 'camadas')


if __name__ == '__main__':
    main()
