#!/usr/bin/env python3
"""Renderizador de referência (PIL) que usa a MESMA lógica de game/world.py.
Serve para validar visualmente o cenário e como especificação numérica do
pipeline de iluminação que o main.py reproduz em Pygame."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game'))
from common import *
from world import World, Steve

_cache = {}


def img(rel):
    if rel not in _cache:
        _cache[rel] = load(rel)
    return _cache[rel]


def crop_frame(sheet, idx, fs):
    return img(sheet).crop((idx * fs[0], 0, (idx + 1) * fs[0], fs[1]))


def render(world, steve, scale=3, show_steve=True):
    W, H = SCENE_W, SCENE_H
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    # 1) céu atrás das janelas (crossfade A/B + nuvens + paisagem animada)
    a, b, t = world.sky_blend()
    for win in world.scene['windows']:
        x, y, w, h = win['hole']
        sky = Image.blend(img(f'background/sky_{a}.png'), img(f'background/sky_{b}.png'), t)
        layer = new(w, h); layer.alpha_composite(sky)
        for kind, wt in ((a, 1 - t), (b, t)):
            if wt < .01: continue
            cl = img(f'animations/window_clouds_{kind}.png')
            ox = int(world.clouds_x)
            strip = new(w, h)
            for k in (-1, 0):
                strip.alpha_composite(cl, (-ox + k * 88, 3))
                strip.alpha_composite(cl, (-ox + (k + 1) * 88, 3))
            if wt < 1:
                al = strip.getchannel('A').point(lambda v: int(v * wt)); strip.putalpha(al)
            layer.alpha_composite(strip)
            sc = world.scene['sky'][kind]['scenery_anim']; an = world.anims[sc]
            fr = an['frames'][int(world.t * an['fps']) % 4]
            s_im = crop_frame(an['sheet'], fr, an['frame_size'])
            if wt < 1:
                al = s_im.getchannel('A').point(lambda v: int(v * wt)); s_im.putalpha(al)
            layer.alpha_composite(s_im)
        canvas.alpha_composite(layer, (x, y))
    # 2) fundo
    canvas.alpha_composite(img('background/floor.png'))
    canvas.alpha_composite(img('background/walls.png'))
    # 3) sombras
    daylight = 1.0 - min(1.0, max(0.0, (100 - sum(world.ambient_color()) / 3) / 100)) * 0.6
    for s in world.shadows:
        im = img(s['sprite']).copy()
        if s['alpha_scales_with_daylight']:
            im.putalpha(im.getchannel('A').point(lambda v: int(v * daylight)))
        canvas.alpha_composite(im, (s['position']['x'], s['position']['y']))
    # 4) objetos por camada + y-sort
    order = world.scene['render_order']
    items = []
    for o in world.objects.values():
        sheet, idx, fs = world.frame_for(o)
        y = o.data['sort_y']
        if o.data.get('overlay_when_seated') and steve.mode == 'sitting':
            y = steve.y + 1
        items.append((order.index(o.data['render_layer']), y, 'obj', o, (sheet, idx, fs)))
    if show_steve:
        items.append((order.index('sorted'), steve.sort_y(), 'steve', None, None))
    items.sort(key=lambda i: (i[0], i[1]))
    for _, _, kind, o, fr in items:
        if kind == 'obj':
            canvas.alpha_composite(crop_frame(*fr), (o.pos[0], o.pos[1]))
            clk = o.data.get('clock')
            if clk:
                d = ImageDraw.Draw(canvas); cx, cy = o.pos[0] + clk['center']['x'], o.pos[1] + clk['center']['y']
                hh = world.hour % 12; mm = (world.hour % 1) * 60
                for ang, ln, col in ((hh / 12 * 360, clk['hour_len'], clk['hour_color']), (mm / 60 * 360, clk['minute_len'], clk['minute_color'])):
                    r = math.radians(ang - 90)
                    d.line([cx, cy, cx + round(math.cos(r) * ln), cy + round(math.sin(r) * ln)], fill=C(col))
        else:
            cfg = world.steve_cfg
            if cfg.get('shadow'):
                sh = img(cfg['shadow']); canvas.alpha_composite(sh, (int(steve.x) - 6, int(steve.y) - 3))
            an, idx = steve.frame(); row = cfg['animations'][an]['row']
            (cw, ch), (ax, ay) = cfg['cell'], cfg['anchor']
            sp = img(cfg['sheet']).crop((idx * cw, row * ch, idx * cw + cw, row * ch + ch))
            canvas.alpha_composite(sp, (int(steve.x) - ax, int(steve.y) - ay))
    # 5) iluminação: ambiente * (1 + luzes) em formato aditivo
    arr = np.array(canvas.convert('RGB')).astype(np.float32)
    amb = np.array(world.ambient_color(), dtype=np.float32) / 255.0
    light = np.tile(amb, (H, W, 1))
    glow = np.zeros_like(light)
    for l, inten in world.active_lights():
        r = l['radius']
        m = np.array(img(world.lights['masks'][l['mask']]).convert('RGB').resize((2 * r, 2 * r), Image.BILINEAR)).astype(np.float32) / 255.0
        tint = np.array(l['color'], dtype=np.float32) / 255.0 * inten
        x0, y0 = l['position']['x'] - r, l['position']['y'] - r
        sx0, sy0 = max(0, x0), max(0, y0); sx1, sy1 = min(W, x0 + 2 * r), min(H, y0 + 2 * r)
        part = m[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] * tint
        light[sy0:sy1, sx0:sx1] += part
        glow[sy0:sy1, sx0:sx1] += part * 0.18
    for (x, y, w, h) in [win['hole'] for win in world.scene['windows']]:
        light[y:y + h, x:x + w] = 1.0           # o céu não escurece
    arr = arr * np.clip(light, 0, 1.4) + glow * 255
    # feixes de luz das janelas (aditivo)
    for bm, sprite, inten in world.active_beams():
        bsp = np.array(img(sprite).convert('RGB')).astype(np.float32) * inten
        bx, by = bm['position']['x'], bm['position']['y']
        bh, bw = bsp.shape[:2]
        arr[by:by + bh, bx:bx + bw] += bsp * (0.5 + 0.5 * min(1.0, sum(world.ambient_color()) / 600))
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
    return out.resize((W * scale, H * scale), Image.NEAREST)


def atlas():
    files = []
    for root, _, fs in os.walk(A):
        for f in sorted(fs):
            if f.endswith('.png') and not any(k in root for k in ('layers', 'collision')) \
               and f not in ('floor.png', 'walls.png') and 'lighting' not in root:
                files.append(os.path.join(root, f))
    files.sort()
    pad = 6; sc = 4; x = y = pad; rowh = 0; W = 1500
    tiles = []
    for p in files:
        im = Image.open(p).convert('RGBA')
        if im.width * sc > W - 2 * pad: im = im.resize((int((W - 2 * pad) / sc), int(im.height * (W - 2 * pad) / sc / im.width)))
        im = im.resize((im.width * sc, im.height * sc), Image.NEAREST)
        if x + im.width > W - pad: x = pad; y += rowh + pad; rowh = 0
        tiles.append((im, x, y)); x += im.width + pad; rowh = max(rowh, im.height)
    sheet = Image.new('RGBA', (W, y + rowh + pad), (46, 51, 71, 255))
    for im, tx, ty in tiles:
        bg = Image.new('RGBA', im.size, (72, 78, 104, 255)); bg.alpha_composite(im); sheet.paste(bg, (tx, ty))
    return sheet


def main():
    out_dir = os.path.join(ROOT, 'previews'); os.makedirs(out_dir, exist_ok=True)
    w = World(); s = Steve(w)
    s.x, s.y = 128.0, 150.0
    # dia, luzes apagadas
    w.hour = 12; render(w, s).save(os.path.join(out_dir, 'preview_dia.png'))
    Image.fromarray(np.array(render(w, s, 1))).save(os.path.join(out_dir, '_flat.png'))
    # entardecer, abajur aceso
    w.hour = 18.0; w.do_action('floor_lamp', 'turn_on'); render(w, s).save(os.path.join(out_dir, 'preview_entardecer.png'))
    # noite: teto + abajur + computador ligado, Steve sentado
    w.hour = 22.0; w.do_action('light_switch', 'turn_on')
    w.objects['desk_computer'].state = 'on'
    s.x, s.y = 72.0, 92.0; s.mode = 'free'; s.interact('use'); s.update(0.3)
    for o in w.objects.values(): o.loop_t = 0.2
    render(w, s).save(os.path.join(out_dir, 'preview_noite_sentado.png'))
    # noite só com abajur (aconchego)
    w.do_action('light_switch', 'turn_off'); s.stand_up(); s.x, s.y = 150.0, 130.0; s.update(0.1)
    render(w, s).save(os.path.join(out_dir, 'preview_noite_abajur.png'))
    atlas().save(os.path.join(out_dir, 'atlas_sprites.png'))
    from build_scene import write_collision_debug  # noqa
    print('previews ok')


if __name__ == '__main__':
    main()
