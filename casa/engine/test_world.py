"""Teste headless da lógica (sem Pygame): python test_world.py"""
from world import World, Steve

def run(w, s, secs, move=(0, 0), dt=1/30):
    for _ in range(int(secs / dt)):
        w.update(dt); s.update(dt, move)

w = World(); s = Steve(w)
ok = lambda c, m: print(('OK   ' if c else 'FALHA'), m) or (c or exit(1))

# 1) colisão: andar para cima até bater na mesa/parede
s.x, s.y = 200.0, 150.0
run(w, s, 4, (0, -1))
ok(s.y >= 48 + 6 - 0.01, f'parede norte bloqueia (y={s.y:.1f})')
ok(s.anim == 'walk_up', 'animação walk_up')

# 2) computador: ligar, usar, levantar
s.x, s.y = 72.0, 92.0
ok(w.nearest_interactable(s).id == 'desk_computer', 'computador é o mais próximo do chair-front')
r = s.interact('turn_on'); run(w, s, 1.2)
c = w.objects['desk_computer']
ok(c.state == 'on', 'computador ligado após animação de boot')
ok(any(l['id'] == 'monitor_glow' for l, _ in w.active_lights()), 'luz do monitor ativa')
s.interact('use')
ok(s.mode == 'sitting' and s.anim in ('sit_up', 'use_computer'), 'Steve sentou')
run(w, s, .3)
ok(s.anim == 'use_computer', 'animação use_computer com PC ligado')
run(w, s, .2, (0, 1))
ok(s.mode == 'free' and s.y >= 90, 'Steve levantou ao mover')
s.interact('turn_off'); run(w, s, 1.0)
ok(c.state == 'off' and not any(l['id'] == 'monitor_glow' for l, _ in w.active_lights()), 'desligou e luz sumiu')

# 3) interruptor liga luz de teto sem afetar as outras
s.x, s.y = 104.0, 72.0
ok(w.nearest_interactable(s).id in ('light_switch', 'bookshelf'), 'perto do interruptor/estante')
w.objects['light_switch']
s.mode = 'free'; s._after = None
res = w.do_action('light_switch', 'turn_on')
switched = lambda: [l['id'] for l, _ in w.active_lights() if l.get('enabled_by')]   # ignora as sempre acesas (aquário)
ids = switched()
ok(ids == ['ceiling_light_light'], f'só a luz do teto acesa: {ids}')

# 4) luminária de chão independente
w.do_action('floor_lamp', 'turn_on')
ok(len(switched()) == 2, 'duas luzes ativas')
w.do_action('light_switch', 'turn_off')
ok(switched() == ['floor_lamp_light'], 'apagar teto não afeta o abajur')

# 5) porta: fechada bloqueia, aberta atravessa
s.x, s.y = 128.0, 198.0; s.mode = 'free'
s.y = 190.0; run(w, s, 1, (0, 1))
ok(s.y < 208, f'porta fechada bloqueia (y={s.y:.1f})')
s.x, s.y = 128.0, 196.0
s.interact('open'); run(w, s, 1.0)
ok(w.objects['door_south'].state == 'open', 'porta abriu')
s.mode = 'free'; run(w, s, 2, (0, 1))
ok(any(e['event'] == 'leave_room' for e in w.events), 'evento leave_room disparado')

# 6) relógio e céu
w.hour = 14.5
ok(w.clock_text() == '14:30', 'relógio')
w.hour = 12; ok(w.sky_blend()[0] == 'day', 'céu de dia')
w.hour = 23; ok(w.sky_blend()[0] == 'night', 'céu de noite')
w.hour = 7; a, b, t = w.sky_blend(); ok((a, b) == ('dusk', 'day'), f'transição amanhecer {a}->{b} t={t:.2f}')

# 7) objetos extras (objects_extra.json)
w = World(); s = Steve(w)
for oid in ('armchair', 'record_player', 'easel', 'aquarium', 'curtain_left', 'curtain_right'):
    ok(oid in w.objects, f'objeto extra carregado: {oid}')
w.hour = 12
n_beams = len(w.active_beams()); k0 = sum(i for _, _, i in w.active_beams())
w.do_action('window_left', 'close_curtains')
ok(w.objects['curtain_left'].state == 'closed', 'janela fecha a cortina')
ok(not w.window_open('window_left') and w.window_open('window_right'), 'cortina cobre só a janela dela')
ok(sum(i for _, _, i in w.active_beams()) < k0, 'cortina fechada reduz o feixe de luz')
ok([a['name'] for a in w.available_actions(w.objects['window_left'])] == ['look_outside', 'open_curtains'],
   'janela oferece abrir a cortina quando fechada')
s.interact_with('easel', 'paint')
ok(s.mode == 'sitting' and s.anim == 'paint_up' and w.objects['easel'].state == 'painting', 'Steve pinta no cavalete')
s.stand_up()
ok(w.objects['easel'].state == 'painted', 'ao levantar o quadro fica pronto')
ok(w.effects and w.effects[-1]['anim'] == 'fx_heart', 'efeito visual ao terminar')
run(w, s, 3); ok(not w.effects, 'efeitos expiram')
s.interact_with('armchair', 'sit'); ok(s.mode == 'sitting' and s.facing == 'down', 'senta na poltrona')
s.stand_up()
s.interact_with('record_player', 'play'); run(w, s, 1)
ok(any(l['id'] == 'record_glow' for l, _ in w.active_lights()), 'toca-discos acende a luzinha')
ok(w.do_action('easel', 'finish') is None, 'ação oculta respeita o estado')

# 8) cama
s.stand_up(); s.mode = 'free'
s.interact_with('bed', 'sleep')
ok(s.mode == 'sitting' and s.seat.get('hidden') and w.objects['bed'].state == 'sleeping', 'Steve deita na cama (escondido sob a coberta)')
s.stand_up()
ok(w.objects['bed'].state == 'empty' and (s.x, s.y) == (199.0, 176.0), 'acorda e sai pela lateral da cama')
ok(w.objects['storage_box'].pos == (56, 186), 'caixa realocada para dar espaço à cama')

# 9) a cozinha é um cenário separado (data/cozinha), ligado à sala por uma passagem na parede da direita
import os
from world import DATA_DIR
ok('bancada' not in w.objects and 'mesa' not in w.objects, 'a sala não tem mais fogão nem mesa de jantar')
ok(not w.blocked(s.feet_rect(x=250, y=90)), 'vão da passagem aberto na parede direita da sala')
ok(w.blocked(s.feet_rect(x=250, y=150)), 'o resto da parede direita continua fechado')
ok(not w.blocked(Steve(World()).feet_rect()), 'Steve nasce num lugar livre da sala')
k = World(os.path.join(DATA_DIR, 'cozinha')); s = Steve(k)
ok(not k.blocked(s.feet_rect(x=6, y=90)) and k.blocked(s.feet_rect(x=6, y=150)), 'vão da passagem na parede esquerda da cozinha')
ok(k.blocked(s.feet_rect(x=128, y=214)), 'a cozinha não tem porta para a rua')
for oid in ('bancada', 'cadeira_steve', 'geladeira', 'despensa', 'interruptor_cozinha'):
    sp = k.objects[oid].data['interaction']['stand_point']
    ok(not k.blocked(s.feet_rect(x=sp['x'], y=sp['y'])), f'dá para ficar de pé na frente de {oid}')
s.interact_with('interruptor_cozinha', 'turn_on'); run(k, s, .6)
ok(k.objects['luz_cozinha'].state == 'on' and any(l['id'] == 'luz_cozinha_luz' for l, _ in k.active_lights()),
   'o interruptor acende a luz da cozinha')
s.interact_with('geladeira', 'abrir'); run(k, s, .6)
ok(any(l['id'] == 'geladeira_luz' for l, _ in k.active_lights()), 'geladeira aberta ilumina')
s.interact_with('geladeira', 'fechar'); run(k, s, .6)
s.interact_with('bancada', 'cozinhar'); run(k, s, .6)
ok(k.objects['bancada'].state == 'cozinhando', 'fogão aceso')
ok(any(l['id'] == 'fogao_glow' for l, _ in k.active_lights()), 'fogão ilumina a cozinha')
s.interact_with('bancada', 'servir'); run(k, s, .6)
ok(k.objects['bancada'].state == 'livre' and not any(l['id'] == 'fogao_glow' for l, _ in k.active_lights()),
   'servir apaga o fogo')
k.do_action('mesa_prato', 'servir_sopa'); ok(k.objects['mesa_prato'].state == 'sopa', 'sopa servida na mesa')
s.interact_with('cadeira_steve', 'sentar')
ok(s.mode == 'sitting' and s.facing == 'down', 'senta à mesa de frente para a cozinha')
ok(k.objects['mesa'].data['sort_y'] > s.y, 'a mesa fica na frente dele sentado')
k.do_action('mesa_prato', 'comer'); ok(k.objects['mesa_prato'].state == 'comido', 'comeu tudo')
s.stand_up(); k.do_action('mesa_prato', 'recolher'); ok(k.objects['mesa_prato'].state == 'nada', 'mesa tirada')
print('TODOS OS TESTES PASSARAM')
