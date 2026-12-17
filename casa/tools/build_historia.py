#!/usr/bin/env python3
"""A casa guarda a história do Steve: sprites e objetos que mudam conforme o que ele viveu.

- a planta do canto cresce com as regas (3 tamanhos) e murcha se ficar dias sem água;
- os livros que ele terminou ficam empilhados ao lado da poltrona;
- as telas que ele já pintou ficam encostadas na parede, perto do cavalete
  (o desenho de verdade é colocado nelas pelo jogo, em vida/historia.py);
- e o que acontece por acaso (vida/acontecimentos.py): um passarinho na janela, uma carta na porta.

Gera os sprites e data/objects_historia.json, que o World mescla depois de objects_extra.json:

    python casa/tools/build_historia.py
"""
import json
from common import *

DATA = os.path.join(ROOT, 'data')

PLANTA_FS = (20, 30)          # um pouco maior que a planta original (16x24), para ela poder crescer
LIVROS_MAX = 6
TELAS_MAX = 3


# ----------------------------------------------------------------------------
# PLANTA
# ----------------------------------------------------------------------------

# folhas: (ponta x, ponta y, cor) saindo da base (10, 21) do vaso; a lista cresce com o estágio
FOLHAS = {
    1: [(4, 11, 'g1'), (15, 10, 'g1'), (10, 6, 'g2'), (6, 15, 'g2'), (14, 16, 'g0'), (8, 9, 'g0')],
    2: [(2, 8, 'g1'), (17, 7, 'g1'), (10, 2, 'g2'), (5, 13, 'g2'), (15, 14, 'g0'), (7, 5, 'g0'),
        (13, 4, 'g1'), (3, 16, 'g0')],
    3: [(1, 7, 'g1'), (18, 6, 'g1'), (10, 1, 'g2'), (4, 12, 'g2'), (16, 13, 'g0'), (6, 3, 'g0'),
        (14, 2, 'g1'), (2, 16, 'g0'), (18, 16, 'g2'), (8, 10, 'g2')],
}
FLORES = [(10, 1), (6, 3), (14, 2), (18, 6)]          # no estágio 3 a planta floresce
BASE = (10, 21)


def _folhas(d, estagio, murcha):
    bx, by = BASE
    if murcha:
        _folhas_murchas(d, estagio)
        return
    for tx, ty, cor in FOLHAS[estagio]:
        mx, my = (bx + tx) // 2, (by + ty) // 2
        d.polygon([(bx, by), (mx - 2, my), (tx, ty), (mx + 2, my)], fill=P[cor])
        d.line([bx, by, tx, ty], fill=P['g0'] if cor != 'g0' else P['g1'])
    if estagio == 3:
        for fx, fy in FLORES:
            d.point((fx, fy), fill=P['r2']); d.point((fx + 1, fy), fill=P['r1'])
            d.point((fx, fy + 1), fill=P['r1']); d.point((fx + 1, fy + 1), fill=P['l1'])


def _folhas_murchas(d, estagio):
    """Folhas arqueadas que tombam por cima da borda e caem pelos lados do vaso, verde seco."""
    seca = [lerp(P['g1'], P['w3'], .55), lerp(P['g0'], P['w2'], .4), lerp(P['g2'], P['w4'], .6)]
    n = {1: 4, 2: 6, 3: 8}[estagio]
    w = PLANTA_FS[0]
    for i in range(n):
        lado = -1 if i % 2 == 0 else 1
        k = i // 2                                     # folhas de fora são mais longas
        topo = (BASE[0] + lado * (1 + k), 15 - k - estagio)
        ponta = (max(0, min(w - 1, BASE[0] + lado * (7 + k))), 22 + k + (estagio > 1))
        cor = seca[i % 3]
        d.line([(BASE[0], BASE[1] - 1), topo, ponta], fill=cor, width=2)
        d.point(ponta, fill=P['w1'])
    d.line([BASE[0], BASE[1] - 1, BASE[0], 17 - estagio], fill=seca[1], width=1)       # o caule


def _vaso(d):
    d.polygon([(5, 21), (14, 21), (13, 29), (6, 29)], fill=P['w3'])
    d.rectangle([4, 20, 15, 22], fill=P['w4']); d.line([4, 22, 15, 22], fill=P['w2'])
    d.line([6, 25, 13, 25], fill=P['w2']); d.line([13, 22, 13, 29], fill=P['w2'])


def _balanco(im, dx):
    """Folhas balançando: desloca as linhas de cima mais que as de baixo."""
    w, h = im.size
    out = new(w, h)
    src, dst = im.load(), out.load()
    for y in range(BASE[1]):
        shift = round(dx * 1.5 * (BASE[1] - y) / BASE[1])
        for x in range(w):
            nx = x + shift
            if 0 <= nx < w:
                dst[nx, y] = src[x, y]
    return out


def build_planta():
    """Quadros: [estágio 1..3 saudável x 4 balanços] + [estágio 1..3 murcha] = 15."""
    frames = []
    for estagio in (1, 2, 3):
        base = new(*PLANTA_FS); _folhas(ImageDraw.Draw(base), estagio, False)
        for dx in (0, 1, 0, -1):
            im = _balanco(base, dx); _vaso(ImageDraw.Draw(im)); frames.append(im)
    for estagio in (1, 2, 3):
        im = new(*PLANTA_FS); d = ImageDraw.Draw(im)
        _folhas(d, estagio, True); _vaso(d); frames.append(im)
    save(hstack(frames), 'animations/plant_growth.png')


# ----------------------------------------------------------------------------
# LIVROS LIDOS E LIVRO ABERTO
# ----------------------------------------------------------------------------

def build_livros():
    """Pilha de 0..LIVROS_MAX livros deitados (12x20), um pouco tortos, cores da estante."""
    cores = [P['r1'], P['b1'], P['g1'], P['l0'], P['r0'], P['b0']]
    r = random.Random(7)
    livros = [(cores[i % len(cores)], r.randint(8, 11), r.randint(-1, 1)) for i in range(LIVROS_MAX)]
    frames = []
    for n in range(LIVROS_MAX + 1):
        im = new(12, 20); d = ImageDraw.Draw(im)
        y = 18
        for cor, larg, desvio in livros[:n]:
            x = (12 - larg) // 2 + desvio
            d.rectangle([x, y - 2, x + larg - 1, y], fill=cor)
            d.line([x, y - 2, x + larg - 1, y - 2], fill=lerp(cor, P['white'], .35))
            d.line([x + larg - 1, y - 1, x + larg - 1, y], fill=P['paper'])       # as folhas, de lado
            y -= 3
        frames.append(edge(im, P['w0']) if n else im)
    save(hstack(frames), 'objects/livros_lidos.png')


def build_livro_aberto():
    im = new(9, 5); d = ImageDraw.Draw(im)
    d.polygon([(0, 1), (4, 2), (4, 4), (0, 3)], fill=P['paper'])
    d.polygon([(8, 1), (4, 2), (4, 4), (8, 3)], fill=P['paper'])
    d.line([4, 2, 4, 4], fill=P['w2'])
    d.line([1, 2, 3, 2], fill=P['mist']); d.line([5, 2, 7, 2], fill=P['mist'])
    d.line([0, 4, 8, 4], fill=P['b0'])
    save(im, 'objects/livro_aberto.png')


def build_passarinho():
    """Passarinho no peitoril da janela: parado e bicando (2 quadros 8x7)."""
    frames = []
    for bicando in (False, True):
        im = new(8, 7); d = ImageDraw.Draw(im)
        corpo, peito, asa = P['l0'], P['l1'], P['w2']
        d.ellipse([1, 2, 6, 6], fill=corpo)                      # corpo
        d.line([2, 5, 5, 5], fill=peito)
        d.line([0, 3, 1, 4], fill=asa)                          # rabinho
        d.line([3, 3, 5, 4], fill=asa)                          # asa
        cy = 2 if bicando else 0                                # a cabeça abaixa para bicar
        d.ellipse([4, cy, 7, cy + 3], fill=corpo)
        d.point((6, cy + 1), fill=P['ink'])                     # olho
        d.point((7, cy + 2), fill=P['w3'])                      # bico
        d.point((3, 6), fill=P['w1']); d.point((5, 6), fill=P['w1'])   # perninhas
        frames.append(im)
    save(hstack(frames), 'objects/passarinho.png')


def build_envelope():
    im = new(8, 6); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 7, 5], fill=P['paper'])
    d.line([0, 0, 3, 3], fill=P['mist']); d.line([7, 0, 4, 3], fill=P['mist'])
    d.rectangle([5, 1, 6, 2], fill=P['r1'])                       # selo
    save(edge(im, P['w1']), 'objects/envelope.png')


def build_vazio():
    save(new(14, 22), 'objects/vazio.png')      # as telas encostadas são desenhadas pelo jogo


# ----------------------------------------------------------------------------
# DADOS
# ----------------------------------------------------------------------------

def rect(x, y, w, h):
    return {'x': x, 'y': y, 'w': w, 'h': h}


def an(sheet, fs, frames, fps, loop):
    return {'sheet': sheet, 'frame_size': list(fs), 'frames': frames, 'fps': fps, 'loop': loop}


def build_data():
    anims = {}
    estados = {}
    for e in (1, 2, 3):
        anims[f'plant_{e}'] = an('animations/plant_growth.png', PLANTA_FS, [(e - 1) * 4 + k for k in range(4)], 3, True)
        anims[f'plant_{e}_murcha'] = an('animations/plant_growth.png', PLANTA_FS, [12 + e - 1], 1, True)
        estados[f'cresce_{e}'] = {'animation': f'plant_{e}'}
        estados[f'murcha_{e}'] = {'animation': f'plant_{e}_murcha'}

    # quadro maior, mas o vaso continua no mesmo lugar: centro em x=28 e fundo em y=75, como antes
    planta = {
        'sprite': {'file': 'animations/plant_growth.png', 'frame_size': list(PLANTA_FS), 'frames': 15},
        'position': {'x': 18, 'y': 46}, 'sort_y': 76,
        'collision': rect(5, 23, 10, 7),
        'states': estados, 'default_state': 'cresce_1',
        'interaction_update': {
            'hitbox': rect(2, 24, 34, 30),
            # a mesma rega de antes, agora com efeito: o jogo conta as regas (vida/historia.py)
            'actions': [{'name': 'water', 'label': 'Regar a planta', 'steve_anim': 'interact',
                         'message': 'Steve rega a planta.', 'handler': 'regar_planta',
                         'fx': {'anim': 'fx_drops', 'x': 2, 'y': 4}}]},
    }
    objetos = [
        {'id': 'livros_lidos', 'name': 'Livros que o Steve já leu', 'type': 'decor', 'render_layer': 'sorted',
         'editor_layer': 'História', 'sprite': {'file': 'objects/livros_lidos.png', 'frame_size': [12, 20],
                                                 'frames': LIVROS_MAX + 1},
         'position': {'x': 182, 'y': 110}, 'sort_y': 130, 'collision': rect(1, 16, 10, 4),
         'states': {str(n): {'frame': n} for n in range(LIVROS_MAX + 1)}, 'default_state': '0'},
        {'id': 'telas_pintadas', 'name': 'Telas que o Steve já pintou', 'type': 'decor', 'render_layer': 'sorted',
         'editor_layer': 'História', 'sprite': {'file': 'objects/vazio.png', 'frame_size': [14, 22], 'frames': 1},
         'position': {'x': 17, 'y': 104}, 'sort_y': 126, 'collision': rect(1, 18, 11, 4),
         'states': {'default': {'frame': 0}}, 'default_state': 'default',
         # onde fica cada tela (de trás para frente), relativo à posição; quem pinta é vida/historia.py
         'telas': [rect(5, 0, 9, 12), rect(2, 4, 10, 13), rect(0, 9, 11, 13)]},
    ]
    dados = {
        'patch_objects': {
            'plant_corner': planta,
            # onde o livro aberto fica na poltrona quando ele para de ler no meio
            'armchair': {'livro_aberto': {'x': 18, 'y': 12}},
            # onde a tela de verdade aparece no cavalete
            'easel': {'tela': rect(3, 3, 16, 16)},
        },
        'objects': objetos, 'anims': anims,
    }
    with open(os.path.join(DATA, 'objects_historia.json'), 'w', encoding='utf-8') as f:
        json.dump(dados, f, indent=1, ensure_ascii=False)


def main():
    build_planta(); build_livros(); build_livro_aberto(); build_vazio(); build_passarinho(); build_envelope()
    build_data()
    print('história ok')


if __name__ == '__main__':
    main()
