"""Lógica do mundo do Steve, independente de Pygame (testável em modo headless).

Carrega data/*.json e expõe:
  - World: objetos com máquina de estados, animações, colisão, luzes e relógio.
  - Steve: controlador (movimento com colisão, interação, sentar).
O main.py (Pygame) apenas desenha o que esta camada decide.
"""
import json, os, math

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')


EPS = 1e-6     # encostar não é colidir (evita travar por resto de conta: y = 191.99999...)


def overlap(a, b):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    return ax < bx + bw - EPS and bx < ax + aw - EPS and ay < by + bh - EPS and by < ay + ah - EPS


def rect_center(r):
    return (r[0] + r[2] / 2, r[1] + r[3] / 2)


def _lerp(a, b, t):
    return a + (b - a) * t


class ObjectState:
    def __init__(self, data):
        self.data = data
        self.id = data['id']
        self.state = data['default_state']
        self.anim = None          # id da animação de transição em curso
        self.anim_t = 0.0
        self.pending_state = None
        self.loop_t = 0.0         # relógio da animação em loop do estado

    @property
    def pos(self):
        return self.data['position']['x'], self.data['position']['y']

    def world_rect(self, rel):
        if not rel:
            return None
        return (self.pos[0] + rel['x'], self.pos[1] + rel['y'], rel['w'], rel['h'])


class World:
    def __init__(self, data_dir=DATA_DIR):
        def ld(n):
            # outros cenários (ex.: data/mercado) podem usar o steve.json da casa
            p = os.path.join(data_dir, n)
            if not os.path.exists(p):
                p = os.path.join(DATA_DIR, n)
            return json.load(open(p, encoding='utf-8'))
        self.data_dir = data_dir
        self.scene = ld('scene.json')
        self.anims = ld('animations.json')['animations']
        if self.scene.get('herda_animacoes'):        # animações da casa + as do cenário
            base = json.load(open(os.path.join(DATA_DIR, 'animations.json'), encoding='utf-8'))['animations']
            ex = os.path.join(DATA_DIR, 'objects_extra.json')
            if os.path.exists(ex):
                base.update(json.load(open(ex, encoding='utf-8')).get('anims', {}))
            self.anims = {**base, **self.anims}
        self.lights = ld('lights.json')
        self.steve_cfg = ld('steve.json')
        od = ld('objects.json')
        self.shadows = od['shadows']
        self.beam_blockers, self.window_covers = {}, {}
        self._merge_extras(data_dir, od)
        self.objects = {o['id']: ObjectState(o) for o in od['objects']}
        self.effects = []         # efeitos visuais curtos (corações, gotas...) {anim, x, y, t}
        self.desenhos_extra = {}  # {id do objeto: f(canvas, obj, assets, steve)} desenhado logo depois do objeto
        self.clima = 'sol'        # 'sol', 'nublado' ou 'chuva' (quem decide é vida/acontecimentos.py)
        self.sem_energia = False  # queda de energia: as luzes elétricas não acendem
        self.hour = self.scene.get('start_hour', 12.0)
        self.handlers = {}
        self.messages = []        # log de eventos/handlers (a UI pode exibir): só as 20 últimas
        self.n_messages = 0       # quantas mensagens já foram ditas (para a UI saber quais são novas)
        self.events = []          # eventos para a aplicação (ex.: leave_room)
        self.clouds_x = 0.0
        self.t = 0.0              # tempo total (s), usado pelas animações de cenário
        self.register_default_handlers()

    EXTRAS = ('objects_extra.json', 'objects_cozinha.json', 'objects_historia.json')

    def _merge_extras(self, data_dir, od):
        """objects_extra.json (tools/build_extras.py), objects_cozinha.json (tools/build_cozinha.py) e
        objects_historia.json (tools/build_historia.py):
        móveis/luzes/sombras adicionados depois da cena base, sem precisar refazê-la. Mesclados nessa ordem."""
        for nome in self.EXTRAS:
            p = os.path.join(data_dir, nome)
            if os.path.exists(p):
                self._merge_extra(json.load(open(p, encoding='utf-8')), od)

    def _merge_extra(self, ex, od):
        by_id = {o['id']: o for o in od['objects']}
        for oid, patch in ex.get('patch_objects', {}).items():
            o = by_id.get(oid)
            if not o:
                continue
            for k, v in patch.items():
                if k == 'add_actions':
                    it = o.setdefault('interaction', {'hitbox': None, 'facing': 'up', 'stand_point': None, 'actions': []})
                    names = {a['name'] for a in it['actions']}
                    it['actions'] += [a for a in v if a['name'] not in names]
                elif k == 'interaction_update':        # muda só alguns campos (ex.: onde ele fica de pé)
                    o.setdefault('interaction', {'hitbox': None, 'facing': 'up', 'stand_point': None,
                                                 'actions': []}).update(v)
                else:
                    o[k] = v
        od['objects'] += [o for o in ex.get('objects', []) if o['id'] not in by_id]
        self.anims.update(ex.get('anims', {}))
        self.lights['lights'] += ex.get('lights', [])
        self.shadows += ex.get('shadows', [])
        for sh in self.shadows:
            sh.update(ex.get('patch_shadows', {}).get(sh['id'], {}))
        self.beam_blockers.update(ex.get('beam_blockers', {}))
        self.window_covers.update(ex.get('window_covers', {}))
        if ex.get('spawn'):
            self.scene['spawn'] = ex['spawn']
        troca = ex.get('static_collision_replace', {})      # ex.: abrir o vão de uma porta numa parede
        if troca:
            novas = [r for r in self.scene['static_collision'] if r['id'] not in troca]
            self.scene['static_collision'] = novas + [r for rs in troca.values() for r in rs]

    # ------------------------------------------------------------------ handlers
    def register_default_handlers(self):
        h = self.handlers
        h['use_computer'] = lambda w, o, a: w.say('Steve trabalha no computador.')
        h['read_books'] = lambda w, o, a: w.say('Steve lê um livro da estante.')
        h['browse_books'] = lambda w, o, a: w.say('Steve consulta alguns documentos.')
        h['look_outside'] = lambda w, o, a: w.say('Steve observa a paisagem (%s).' % w.sky_kind())
        h['check_time'] = lambda w, o, a: w.say('São %s.' % w.clock_text())
        h['leave_room'] = lambda w, o, a: w.events.append({'event': 'leave_room', 'target': a.get('target_room', 'living_room')})

    def say(self, text):
        self.n_messages += 1
        self.messages.append(text)
        self.messages = self.messages[-20:]

    # ------------------------------------------------------------------ tempo
    def clock_text(self):
        hh = int(self.hour) % 24; mm = int((self.hour - int(self.hour)) * 60)
        return '%02d:%02d' % (hh, mm)

    def _keyframes(self, key):
        return self.lights[key]

    def ambient_color(self):
        kf = self._keyframes('ambient_keyframes'); h = self.hour % 24
        for (h0, c0), (h1, c1) in zip(kf, kf[1:]):
            if h0 <= h <= h1:
                t = 0 if h1 == h0 else (h - h0) / (h1 - h0)
                return self._com_clima(tuple(int(_lerp(c0[i], c1[i], t)) for i in range(3)))
        return self._com_clima(tuple(kf[0][1]))

    ESCURECE_CLIMA = {'sol': 1.0, 'nublado': 0.9, 'chuva': 0.78}

    def _com_clima(self, cor):
        k = self.ESCURECE_CLIMA.get(self.clima, 1.0)
        return tuple(int(c * k) for c in cor)

    def sky_blend(self):
        """(céu_A, céu_B, t): desenhe A com (1-t) e B com t (crossfade)."""
        kf = self._keyframes('sky_keyframes'); h = self.hour % 24
        for (h0, a), (h1, b) in zip(kf, kf[1:]):
            if h0 <= h <= h1:
                t = 0 if h1 == h0 else (h - h0) / (h1 - h0)
                return a, b, t
        return kf[0][1], kf[0][1], 0.0

    def sky_kind(self):
        a, b, t = self.sky_blend()
        return {'day': 'dia', 'dusk': 'entardecer', 'night': 'noite'}[a if t < .5 else b]

    def beam_intensity(self, kind):
        return self.lights['beam_intensity_by_sky'][kind]

    # ------------------------------------------------------------------ animação / estado
    def frame_for(self, obj):
        """(arquivo_da_sheet, índice_do_frame, frame_size) do objeto neste instante."""
        d = obj.data
        spr = d['sprite']
        if obj.anim:
            a = self.anims[obj.anim]
            idx = a['frames'][min(int(obj.anim_t * a['fps']), len(a['frames']) - 1)]
            return a['sheet'], idx, a['frame_size']
        st = d['states'][obj.state]
        if 'animation' in st:
            a = self.anims[st['animation']]
            n = len(a['frames'])
            idx = a['frames'][int(obj.loop_t * a['fps']) % n]
            return a['sheet'], idx, a['frame_size']
        return spr['file'], st.get('frame', 0), spr['frame_size']

    def update(self, dt, hour_speed=0.0):
        self.t += dt
        self.hour = (self.hour + hour_speed * dt) % 24
        self.clouds_x = (self.clouds_x + self.scene['clouds']['speed_px_per_s'] * dt) % self.scene['clouds']['size'][0]
        for e in self.effects:
            e['t'] += dt
        self.effects = [e for e in self.effects
                        if e['t'] * self.anims[e['anim']]['fps'] < len(self.anims[e['anim']]['frames'])]
        for o in self.objects.values():
            o.loop_t += dt
            if o.anim:
                a = self.anims[o.anim]
                o.anim_t += dt
                if o.anim_t * a['fps'] >= len(a['frames']):
                    o.anim = None; o.anim_t = 0.0
                    if o.pending_state:
                        o.state, o.pending_state = o.pending_state, None
                        o.loop_t = 0.0

    def is_busy(self, obj):
        return obj.anim is not None

    # ------------------------------------------------------------------ ações
    def actions_of(self, obj):
        return (obj.data.get('interaction') or {}).get('actions', [])

    def available_actions(self, obj, include_hidden=False):
        out = []
        for a in self.actions_of(obj):
            if a.get('hidden') and not include_hidden:
                continue
            if 'from' in a and obj.state not in (a['from'] if isinstance(a['from'], list) else [a['from']]):
                continue
            if 'requires' in a and obj.state != a['requires']:
                continue
            wh = a.get('when')           # condição sobre OUTRO objeto (ex.: cortina aberta)
            if wh and self.objects[wh['object']].state != wh['state']:
                continue
            out.append(a)
        return out

    def do_action(self, obj_id, action_name):
        """Executa uma ação. Retorna a definição da ação (para Steve animar) ou None."""
        obj = self.objects[obj_id]
        if self.is_busy(obj):
            return None
        act = next((a for a in self.available_actions(obj, True) if a['name'] == action_name), None)
        if not act:
            return None
        if act.get('animation'):
            obj.anim, obj.anim_t, obj.pending_state = act['animation'], 0.0, act.get('to')
        elif act.get('to'):
            obj.state = act['to']; obj.loop_t = 0.0
        for eff in act.get('affects', []):
            self.do_action(eff['object'], eff['action'])
        h = self.handlers.get(act.get('handler'))
        if h:
            h(self, obj, act)
        if act.get('message'):
            self.say(act['message'])
        if act.get('fx'):
            fx = act['fx']
            self.effects.append({'anim': fx['anim'], 'x': obj.pos[0] + fx['x'], 'y': obj.pos[1] + fx['y'], 't': 0.0})
        return act

    # ------------------------------------------------------------------ colisão
    def solid_rects(self):
        rects = [(r['x'], r['y'], r['w'], r['h']) for r in self.scene['static_collision']]
        for o in self.objects.values():
            c = o.data.get('collision')
            if not c:
                continue
            if 'by_state' in c:
                c = c['by_state'].get(o.state)
                if not c:
                    continue
            rects.append(o.world_rect(c))
        return rects

    def blocked(self, rect, ignore=()):
        return any(overlap(rect, r) for r in self.solid_rects() if r not in ignore)

    # ------------------------------------------------------------------ luzes
    def active_lights(self):
        """Lista de (luz, intensidade 0..1) ativas agora (por estado do objeto)."""
        out = []
        if self.sem_energia:                  # sem luz elétrica: fica só o que vem de fora
            return out
        for l in self.lights['lights']:
            eb = l.get('enabled_by')
            if eb is None or self.objects[eb['object']].state in eb['states']:
                out.append((l, l['intensity']))
        return out

    def active_beams(self):
        """[(beam, sprite_path, intensidade)] já com crossfade do céu."""
        a, b, t = self.sky_blend()
        out = []
        for bm in self.lights['beams']:
            blk = self.beam_blockers.get(bm['id'])
            k = blk.get('factor', 0.0) if blk and self.objects[blk['object']].state in blk['states'] else 1.0
            k *= {'nublado': 0.45, 'chuva': 0.15}.get(self.clima, 1.0)     # o sol some atrás das nuvens
            for kind, w in ((a, 1 - t), (b, t)):
                if w > 0.01 and k > 0:
                    out.append((bm, bm['sprites'][kind], w * self.beam_intensity(kind) * k))
        return out

    def window_open(self, window_id):
        """False se a janela está coberta (ex.: cortina fechada)."""
        c = self.window_covers.get(window_id)
        return not (c and self.objects[c['object']].state in c['states'])

    # ------------------------------------------------------------------ busca de interações
    def nearest_interactable(self, steve):
        feet = steve.feet_rect()
        best, bd = None, 1e9
        for o in self.objects.values():
            it = o.data.get('interaction') or {}
            hb = o.world_rect(it.get('hitbox'))
            if not hb or not overlap(feet, hb):
                continue
            if not self.available_actions(o):
                continue
            cx, cy = rect_center(hb)
            d = math.hypot(cx - steve.x, cy - steve.y)
            if d < bd:
                best, bd = o, d
        return best


class Steve:
    def __init__(self, world):
        self.w = world
        cfg = world.steve_cfg
        sp = world.scene['spawn']
        self.x, self.y = float(sp['x']), float(sp['y'])
        self.facing = sp.get('facing', 'down')
        self.speed = cfg['speed_px_per_s']
        self.fw, self.fh = cfg['feet_collision']['w'], cfg['feet_collision']['h']
        self.mode = 'free'        # free | interacting | sitting | sleeping
        self.anim, self.t = 'idle_down', 0.0
        self.seat = None
        self.sit_obj = None
        self._after = None        # (tempo_restante, callback)
        self.seat_anim = None     # força a animação sentado (ex.: desenhar no papel)
        self.sacola = None        # None = sem sacola; lista = compras que ele carrega (ids do mercado)
        self.prato = None         # None = mãos livres; senão o quadro de spritesheets/comida.png que ele carrega

    def feet_rect(self, x=None, y=None):
        x = self.x if x is None else x; y = self.y if y is None else y
        return (x - self.fw / 2, y - self.fh, self.fw, self.fh)

    def _set(self, name):
        if name != self.anim:
            self.anim, self.t = name, 0.0

    def stand_up(self):
        if self.mode == 'sitting' and self.seat:
            ex = self.seat['exit']; self.x, self.y = float(ex['x']), float(ex['y'])
            if self.seat.get('on_leave') and self.sit_obj:      # ex.: terminar o quadro
                self.w.do_action(self.sit_obj.id, self.seat['on_leave'])
        elif self.mode == 'sleeping':
            self.facing = 'down'
        self.mode, self.seat, self.sit_obj, self.seat_anim = 'free', None, None, None
        self._set('idle_' + self.facing)

    # ---- controle por código (usado pela IA, sem teclado) --------------------
    def sit_at(self, obj_id, anim=None):
        """Senta no assento definido nas ações do objeto, sem exigir estado.
        anim força a animação (None = automática pelo estado do objeto)."""
        obj = self.w.objects[obj_id]
        seat = next((a['seat'] for a in self.w.actions_of(obj) if a.get('seat')), None)
        if not seat:
            return False
        self.mode, self.seat, self.sit_obj, self.seat_anim = 'sitting', seat, obj, anim
        self.x, self.y, self.facing = float(seat['x']), float(seat['y']), seat['facing']
        self._set(anim or (seat['use_anim'] if obj.state == 'on' else seat['anim']))
        return True

    def lie_down(self):
        """Deita onde está (sprite steve_sleep + zzz)."""
        self.mode = 'sleeping'; self.t = 0.0

    def interact_with(self, obj_id, action_name):
        """Como interact(), mas sobre um objeto escolhido (não o mais próximo)."""
        if self.mode != 'free':
            return None
        obj = self.w.objects[obj_id]
        face = (obj.data.get('interaction') or {}).get('facing')
        if face: self.facing = face
        res = self.w.do_action(obj_id, action_name)
        if res is None:
            return None
        if res.get('seat'):
            self.sit_at(obj_id)
            return res
        self._play_steve_anim(res.get('steve_anim'))
        return res

    def gesticular(self, nome, duracao):
        """Um gesto parado no lugar (bocejar, espreguiçar, dançar), de frente para quem olha."""
        if self.mode != 'free' or nome not in self.w.steve_cfg['animations']:
            return
        self.facing = 'down'
        self.mode = 'interacting'; self._set(nome)
        self._after = (duracao, lambda: setattr(self, 'mode', 'free'))

    def _play_steve_anim(self, sa):
        if not sa:
            return
        name = 'interact_' + self.facing if sa == 'interact' else 'idle_' + self.facing
        self.mode = 'interacting'; self._set(name)
        dur = 0.5 if sa == 'interact' else 0.8
        self._after = (dur, lambda: setattr(self, 'mode', 'free'))

    def update(self, dt, move=(0, 0)):
        self.t += dt
        if self._after:
            left, cb = self._after
            left -= dt
            self._after = (left, cb) if left > 0 else None
            if left <= 0:
                cb()
        if self.mode == 'sitting':
            if move != (0, 0):
                self.stand_up()
            else:
                use = self.seat['use_anim'] if self.sit_obj.state == 'on' else self.seat['anim']
                self._set(self.seat_anim or use)
                return
        if self.mode in ('interacting', 'sleeping'):
            return
        dx, dy = move
        if dx or dy:
            n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
            if abs(dx) > abs(dy): self.facing = 'right' if dx > 0 else 'left'
            else: self.facing = 'down' if dy > 0 else 'up'
            nx = self.x + dx * self.speed * dt
            if not self.w.blocked(self.feet_rect(x=nx)): self.x = nx
            ny = self.y + dy * self.speed * dt
            if not self.w.blocked(self.feet_rect(y=ny)): self.y = ny
            self._set('walk_' + self.facing)
        else:
            self._set('idle_' + self.facing)
        self._check_triggers()

    def _check_triggers(self):
        for o in self.w.objects.values():
            tr = o.data.get('trigger')
            if tr and o.state == tr['state'] and overlap(self.feet_rect(), o.world_rect(tr['rect'])):
                self.w.events.append({'event': tr['event'], 'target': tr.get('target_room')})
                self.w.say('Steve atravessa a porta (sala ainda não incluída nesta fatia).')
                self.y = o.pos[1] - 12     # volta para dentro do escritório
                self.facing = 'up'

    def interact(self, action_name=None):
        """Interage com o objeto mais próximo. Sem action_name usa a 1ª ação disponível."""
        if self.mode != 'free':
            return None
        obj = self.w.nearest_interactable(self)
        if not obj:
            return None
        acts = self.w.available_actions(obj)
        act = next((a for a in acts if a['name'] == action_name), acts[0]) if action_name else acts[0]
        face = (obj.data['interaction'] or {}).get('facing')
        if face: self.facing = face
        res = self.w.do_action(obj.id, act['name'])
        if res is None:
            return None
        if res.get('seat'):
            self.sit_at(obj.id)
            self._set(res['seat']['use_anim'] if obj.state == 'on' else res['seat']['anim'])
            return res
        self._play_steve_anim(res.get('steve_anim'))
        return res

    def frame(self):
        """(nome_da_anim, índice_do_frame) atual."""
        a = self.w.steve_cfg['animations'][self.anim]
        idx = int(self.t * a['fps'])
        idx = idx % a['frames'] if a['loop'] else min(idx, a['frames'] - 1)
        return self.anim, idx

    def sort_y(self):
        return self.y
