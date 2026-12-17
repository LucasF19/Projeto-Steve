"""Desenho da casa do Steve em Pygame (cenário, objetos, Steve e iluminação).

Usado tanto pelo modo manual (jogar.py) quanto pelo Steve autônomo (vida/app.py).
"""
import os, math
import pygame

HERE = os.path.dirname(os.path.abspath(__file__))

ASSETS = os.path.join(HERE, '..', 'assets')
SCALE = 3


class Assets:
    def __init__(self):
        self.alpha, self.opaque_, self.frames, self.masks = {}, {}, {}, {}

    def img(self, rel):
        if rel not in self.alpha:
            self.alpha[rel] = pygame.image.load(os.path.join(ASSETS, rel)).convert_alpha()
        return self.alpha[rel]

    def opaque(self, rel):          # imagens de luz (formato aditivo, sem alpha)
        if rel not in self.opaque_:
            self.opaque_[rel] = pygame.image.load(os.path.join(ASSETS, rel)).convert()
        return self.opaque_[rel]

    def frame(self, rel, idx, fs):
        key = (rel, idx)
        if key not in self.frames:
            self.frames[key] = self.img(rel).subsurface(pygame.Rect(idx * fs[0], 0, fs[0], fs[1]))
        return self.frames[key]

    def mask(self, world, name, radius):
        key = (name, radius)
        if key not in self.masks:
            self.masks[key] = pygame.transform.smoothscale(self.opaque(world.lights['masks'][name]), (radius * 2, radius * 2))
        return self.masks[key]


def tint_mask(mask, color, k):
    s = mask.copy()
    s.fill(tuple(int(c * k) for c in color), special_flags=pygame.BLEND_RGB_MULT)
    return s


def draw_sky(canvas, world, A):
    a, b, t = world.sky_blend()
    for win in world.scene['windows']:
        x, y, w, h = win['hole']
        vx = -win.get('vista_x', 0)          # janela estreita: qual parte da paisagem aparece
        surf = pygame.Surface((w, h)).convert()
        surf.blit(A.img(f'background/sky_{a}.png'), (vx, 0))
        if t > 0.01:
            sb = A.img(f'background/sky_{b}.png').copy(); sb.set_alpha(int(255 * t)); surf.blit(sb, (vx, 0))
        for kind, wt in ((a, 1 - t), (b, t)):
            if wt < 0.01:
                continue
            layer = pygame.Surface((w, h), pygame.SRCALPHA)
            clouds = A.img(f'animations/window_clouds_{kind}.png'); ox = int(world.clouds_x)
            for k in (0, 1):
                layer.blit(clouds, (-ox + k * clouds.get_width(), world.scene['clouds']['y']))
            an = world.anims[world.scene['sky'][kind]['scenery_anim']]
            idx = an['frames'][int(world.t * an['fps']) % len(an['frames'])]
            layer.blit(A.frame(an['sheet'], idx, an['frame_size']), (vx, 0))
            layer.set_alpha(int(255 * wt)); surf.blit(layer, (0, 0))
        clima = getattr(world, 'clima', 'sol')
        if clima != 'sol':                       # céu fechado: um véu cinza por cima
            veu = pygame.Surface((w, h)).convert(); veu.fill((92, 98, 116))
            veu.set_alpha(150 if clima == 'chuva' else 95); surf.blit(veu, (0, 0))
        if clima == 'chuva':
            draw_chuva(surf, world, x)
        canvas.blit(surf, (x, y))


def draw_chuva(surf, world, semente):
    """Pingos de chuva caindo na diagonal, vistos pela janela."""
    w, h = surf.get_size()
    cor = (175, 190, 215)
    for i in range(int(w * h / 28)):
        r = ((semente + 7) * 131 + i * 977) % 1000 / 1000.0
        x0 = (i * 53 + semente * 7) % (w + 10) - 5
        y = (r * h + world.t * (70 + r * 30)) % (h + 6) - 3
        x = (x0 - (world.t * 18 + r * 5)) % (w + 10) - 5
        pygame.draw.line(surf, cor, (int(x), int(y)), (int(x) - 1, int(y) + 3))


def draw_steve(canvas, world, steve, A):
    cfg = world.steve_cfg
    x, y = int(steve.x), int(steve.y)
    if steve.mode == 'sleeping':
        sl = cfg['sleep']; w, h = sl['cell']
        idx = int(steve.t * sl['fps']) % sl['frames']
        canvas.blit(A.img(sl['sheet']), (x - w // 2, y - h), pygame.Rect(idx * w, 0, w, h))
        fx = world.anims[sl['fx']]
        fi = fx['frames'][int(steve.t * fx['fps']) % len(fx['frames'])]
        canvas.blit(A.frame(fx['sheet'], fi, fx['frame_size']), (x + 4, y - h - 14))
        return
    seat = steve.seat if steve.mode == 'sitting' else None
    if seat and seat.get('hidden'):                 # ex.: dormindo debaixo das cobertas
        fx = seat.get('fx')
        if fx:
            an = world.anims[fx['anim']]
            fi = an['frames'][int(steve.t * an['fps']) % len(an['frames'])]
            ox, oy = steve.sit_obj.pos
            canvas.blit(A.frame(an['sheet'], fi, an['frame_size']), (ox + fx['x'], oy + fx['y']))
        return
    if cfg.get('shadow'):
        canvas.blit(A.img(cfg['shadow']), (x - 6, y - 3))
    an, idx = steve.frame(); row = cfg['animations'][an]['row']
    (cw, ch), (ax, ay) = cfg['cell'], cfg['anchor']
    sacola = getattr(steve, 'sacola', None)
    prato = getattr(steve, 'prato', None)
    if steve.facing == 'up':                                 # de costas: o que ele carrega fica atrás dele
        if sacola is not None:
            draw_sacola(canvas, steve, A, x, y)
        if prato:
            draw_prato(canvas, steve, A, x, y, prato)
    canvas.blit(A.img(cfg['sheet']), (x - ax, y - ay), pygame.Rect(idx * cw, row * ch, cw, ch))
    if steve.facing != 'up':
        if sacola is not None:
            draw_sacola(canvas, steve, A, x, y)
        if prato:
            draw_prato(canvas, steve, A, x, y, prato)


SACOLA_POS = {'down': (4, -15), 'up': (-12, -16), 'left': (-4, -14), 'right': (-7, -14)}


def draw_sacola(canvas, steve, A, x, y):
    """A sacolinha de compras: enche conforme ele pega os produtos (4 quadros 11x12)."""
    n = len(steve.sacola)
    k = 0 if n == 0 else 1 if n <= 2 else 2 if n <= 4 else 3
    dx, dy = SACOLA_POS.get(steve.facing, (4, -15))
    balanco = 1 if steve.anim.startswith('walk') and int(steve.t * 10) % 2 else 0
    canvas.blit(A.img('mercado/sacola.png'), (x + dx, y + dy + balanco), pygame.Rect(k * 11, 0, 11, 12))


PRATO_POS = {'down': (-7, -24), 'up': (-7, -27), 'left': (-14, -24), 'right': (0, -24)}


def draw_prato(canvas, steve, A, x, y, quadro):
    """O prato que ele leva da bancada para a mesa (e de volta para a pia), nas mãos."""
    dx, dy = PRATO_POS.get(steve.facing, (-7, -24))
    balanco = 1 if steve.anim.startswith('walk') and int(steve.t * 10) % 2 else 0
    canvas.blit(A.frame('spritesheets/comida.png', quadro, (14, 16)), (x + dx, y + dy + balanco))


def draw_scene(canvas, world, steve, A, debug=False):
    """Desenha o cenário. steve=None: o cenário sem ele (ex.: espiar o mercado enquanto ele está em casa)."""
    order = world.scene['render_order']
    canvas.fill((0, 0, 0))
    draw_sky(canvas, world, A)
    for bg in world.scene['background']:
        canvas.blit(A.img(bg['sprite']), (0, 0))
    amb = world.ambient_color()
    daylight = 1.0 - min(1.0, max(0.0, (100 - sum(amb) / 3) / 100)) * 0.6
    for s in world.shadows:
        im = A.img(s['sprite'])
        if s['alpha_scales_with_daylight']:
            im = im.copy(); im.set_alpha(int(255 * daylight))
        canvas.blit(im, (s['position']['x'], s['position']['y']))

    items = []
    for o in world.objects.values():
        y = o.data['sort_y']
        if o.data.get('overlay_when_seated') and steve and steve.mode == 'sitting':
            y = steve.y + 1                      # encosto passa a ficar NA FRENTE do Steve
        items.append((order.index(o.data['render_layer']), y, 'obj', o))
    if steve:
        items.append((order.index('sorted'), steve.sort_y(), 'steve', None))
    items.sort(key=lambda i: (i[0], i[1]))
    for _, _, kind, o in items:
        if kind == 'obj':
            sheet, idx, fs = world.frame_for(o)
            canvas.blit(A.frame(sheet, idx, fs), o.pos)
            extra = world.desenhos_extra.get(o.id)       # o jogo pode pintar algo por cima (ex.: o quadro do cavalete)
            if extra:
                extra(canvas, o, A, steve)
            clk = o.data.get('clock')
            if clk:
                cx, cy = o.pos[0] + clk['center']['x'], o.pos[1] + clk['center']['y']
                hh, mm = world.hour % 12, (world.hour % 1) * 60
                for ang, ln, col in ((hh / 12 * 360, clk['hour_len'], clk['hour_color']), (mm / 60 * 360, clk['minute_len'], clk['minute_color'])):
                    r = math.radians(ang - 90)
                    pygame.draw.line(canvas, pygame.Color('#' + col), (cx, cy), (cx + round(math.cos(r) * ln), cy + round(math.sin(r) * ln)))
        else:
            draw_steve(canvas, world, steve, A)

    # ---- iluminação dinâmica -------------------------------------------------
    light = pygame.Surface(canvas.get_size()).convert()
    light.fill(amb)
    bloom = pygame.Surface(canvas.get_size()).convert(); bloom.fill((0, 0, 0))
    glows = []
    night = 1.0 - min(1.0, sum(amb) / 600)          # 0 de dia .. ~0.8 de noite
    for l, inten in world.active_lights():
        r = l['radius']; m = A.mask(world, l['mask'], r)
        pos = (l['position']['x'] - r, l['position']['y'] - r)
        light.blit(tint_mask(m, l['color'], inten), pos, special_flags=pygame.BLEND_RGB_ADD)
        glows.append((tint_mask(m, l['color'], inten * 0.18), pos))
        bloom.blit(tint_mask(m, l['color'], inten * (0.12 + 0.35 * night)), pos, special_flags=pygame.BLEND_RGB_ADD)
    sky_glow = {'dia': (150, 190, 235), 'entardecer': (235, 140, 90), 'noite': (50, 70, 140)}[world.sky_kind()]
    for win, obj in zip(world.scene['windows'], ('window_left', 'window_right')):
        if world.window_open(obj):
            light.fill((255, 255, 255), pygame.Rect(win['hole']))  # o céu não escurece
            bloom.fill(tuple(int(c * 0.55) for c in sky_glow), pygame.Rect(win['hole']).inflate(-6, -6))
    canvas.blit(light, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    for g, pos in glows:
        canvas.blit(g, pos, special_flags=pygame.BLEND_RGB_ADD)
    for bm, sprite, inten in world.active_beams():
        s = A.opaque(sprite).copy()
        k = int(255 * inten * (0.5 + 0.5 * min(1.0, sum(amb) / 600)))
        s.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
        bx, by = bm['position']['x'], bm['position']['y']
        canvas.blit(s, (bx, by), special_flags=pygame.BLEND_RGB_ADD)
        draw_dust(canvas, world, bx, by, inten, bm['id'])

    for e in world.effects:                         # corações, gotas... (por cima da luz)
        a = world.anims[e['anim']]
        idx = a['frames'][min(int(e['t'] * a['fps']), len(a['frames']) - 1)]
        canvas.blit(A.frame(a['sheet'], idx, a['frame_size']), (int(e['x']), int(e['y'])))

    if debug:
        for r in world.solid_rects():
            pygame.draw.rect(canvas, (255, 80, 80), r, 1)
        for o in world.objects.values():
            hb = o.world_rect((o.data.get('interaction') or {}).get('hitbox'))
            if hb: pygame.draw.rect(canvas, (80, 220, 255), hb, 1)
        if steve:
            pygame.draw.rect(canvas, (80, 255, 80), steve.feet_rect(), 1)
    return bloom


def draw_dust(canvas, world, bx, by, inten, seed):
    """Partículas de poeira flutuando dentro do feixe de luz da janela."""
    if inten < 0.15:
        return
    h0 = sum(map(ord, seed))
    k = int(70 * min(1.0, inten))
    for i in range(14):
        r = (h0 * 31 + i * 97) % 1000 / 1000.0
        y = (r * 40 + world.t * (1.2 + r * 1.5)) % 40
        lx = (i * 37 + h0) % 40 + 2 + math.sin(world.t * 0.7 + i) * 1.5
        x = bx + lx + y * 0.35
        tw = 0.5 + 0.5 * math.sin(world.t * 2.0 + i * 1.7)
        c = int(k * tw * (1 - y / 48))
        if c > 4:
            canvas.fill((c, c, int(c * 0.8)), (int(x), int(by + y), 1, 1), special_flags=pygame.BLEND_RGB_ADD)


_vignettes = {}


def _vignette(size):
    if size not in _vignettes:
        w, h = 48, 42
        v = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            for x in range(w):
                dx, dy = (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1
                d = min(1.0, math.hypot(dx * 0.95, dy) / 1.35)
                v.set_at((x, y), (8, 10, 20, int(150 * d ** 2.6)))
        _vignettes[size] = pygame.transform.smoothscale(v, size)
    return _vignettes[size]


def present(canvas, bloom, dest):
    """Amplia a cena (pixels nítidos) e aplica brilho suave + vinheta na resolução da janela."""
    size = dest.get_size()
    pygame.transform.scale(canvas, size, dest)
    if bloom is not None:
        w, h = bloom.get_size()
        small = pygame.transform.smoothscale(bloom, (w // 4, h // 4))
        small = pygame.transform.smoothscale(small, (w // 8, h // 8))
        dest.blit(pygame.transform.smoothscale(small, size), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    dest.blit(_vignette(size), (0, 0))
