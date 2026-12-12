"""O Steve desenha à mão, como quem rabisca no papel com caneta e canetinhas.

O modelo planeja o desenho com formas simples (traço, círculo, curva...),
mas nada sai geométrico: cada forma é refeita como gesto de mão.

- o contorno é de caneta grossa e redonda, com a mão tremendo devagar;
- traços fechados contornam a silhueta e podem ser pintados por dentro;
- círculos não fecham direito: começam num ponto e passam um pouco dele;
- cantos de retângulos e polígonos passam do ponto, como traços separados;
- a pintura é de canetinha, vai e volta, deixando falhas no papel;
- o desenho é enquadrado no fim: o assunto fica grande, no meio do papel.
"""
from PIL import Image, ImageChops, ImageDraw
from datetime import datetime
import math
import random
import re

from .config import PASTA_DESENHOS
PASTA_DESENHOS.mkdir(parents=True, exist_ok=True)

TAMANHO = 600
ESCALA = 3           # desenha 3x maior e reduz no fim (bordas suaves)
PAPEL = "#fbf8f1"


# ---------------------------------------------------------------- geometria
def suavizar(pontos, iteracoes=3):
    """Chaikin: transforma uma linha quebrada em uma curva suave."""
    for _ in range(iteracoes):
        novos = [pontos[0]]
        for (x0, y0), (x1, y1) in zip(pontos, pontos[1:]):
            novos.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            novos.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        novos.append(pontos[-1])
        pontos = novos
    return pontos


def bezier(inicio, c1, c2, fim, passos=60):
    pontos = []
    for i in range(passos + 1):
        t = i / passos
        u = 1 - t
        x = u**3 * inicio[0] + 3 * u**2 * t * c1[0] + 3 * u * t**2 * c2[0] + t**3 * fim[0]
        y = u**3 * inicio[1] + 3 * u**2 * t * c1[1] + 3 * u * t**2 * c2[1] + t**3 * fim[1]
        pontos.append((x, y))
    return pontos


def reamostrar(pontos, passo=3.0):
    """Pontos a cada 'passo' px ao longo do caminho."""
    saida = [pontos[0]]
    sobra = 0.0
    for (x0, y0), (x1, y1) in zip(pontos, pontos[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg == 0:
            continue
        d = passo - sobra
        while d <= seg:
            t = d / seg
            saida.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
            d += passo
        sobra = seg - (d - passo)
    if saida[-1] != pontos[-1]:
        saida.append(pontos[-1])
    return saida


class Ruido:
    """Tremor lento de mão: soma de ondas com fases aleatórias (em px)."""
    def __init__(self, amplitude):
        self.amp = amplitude
        self.ondas = [(random.uniform(60, 160), random.uniform(0, 6.3), 0.6),
                      (random.uniform(20, 50), random.uniform(0, 6.3), 0.3),
                      (random.uniform(7, 14), random.uniform(0, 6.3), 0.12)]

    def __call__(self, distancia):
        return self.amp * sum(peso * math.sin(2 * math.pi * distancia / comp + fase)
                              for comp, fase, peso in self.ondas)


def tremer(pontos, amplitude=1.4):
    """Desloca o caminho para os lados, devagar, como a mão que não é firme."""
    pts = reamostrar(pontos, 3.0)
    if len(pts) < 3:
        return pts
    ruido = Ruido(amplitude)
    saida, dist = [], 0.0
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        if i:
            dist += math.hypot(x - pts[i - 1][0], y - pts[i - 1][1])
        off = ruido(dist)
        saida.append((x - dy / n * off, y + dx / n * off))
    return saida


def linha_a_mao(a, b, passa=12.0):
    """Reta feita à mão: barriga leve e pontas que passam (ou não chegam) do ponto."""
    (x0, y0), (x1, y1) = a, b
    comp = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / comp, (y1 - y0) / comp
    e0, e1 = random.uniform(-4, passa), random.uniform(-4, passa)
    ini = (x0 - ux * e0 + random.gauss(0, 2.5), y0 - uy * e0 + random.gauss(0, 2.5))
    fim = (x1 + ux * e1 + random.gauss(0, 2.5), y1 + uy * e1 + random.gauss(0, 2.5))
    barriga = random.gauss(0, min(14, comp * 0.05))
    meio = ((ini[0] + fim[0]) / 2 - uy * barriga, (ini[1] + fim[1]) / 2 + ux * barriga)
    pts = [(ini[0] * (1 - t) ** 2 + 2 * meio[0] * t * (1 - t) + fim[0] * t * t,
            ini[1] * (1 - t) ** 2 + 2 * meio[1] * t * (1 - t) + fim[1] * t * t)
           for t in (i / 20 for i in range(21))]
    return tremer(pts, min(3.2, 0.8 + comp / 120))


def laco(cx, cy, rx, ry):
    """Círculo/elipse à mão: começa num ponto qualquer e passa um pouco dele."""
    inicio = random.uniform(0, 2 * math.pi)
    volta = 2 * math.pi + random.uniform(0.3, 0.9)
    giro = random.uniform(-0.15, 0.15)
    deriva = random.uniform(0.05, 0.12)
    n = max(40, int((rx + ry) * 0.6))
    ruido = Ruido(0.045)
    pts = []
    for i in range(n + 1):
        t = i / n
        ang = inicio + volta * t
        k = 1 + ruido(t * 250) + deriva * (t - 0.5)
        x, y = rx * k * math.cos(ang), ry * k * math.sin(ang)
        pts.append((cx + x * math.cos(giro) - y * math.sin(giro), cy + x * math.sin(giro) + y * math.cos(giro)))
    return pts


# ---------------------------------------------------------------- tela
class Tela:
    def __init__(self, fundo=PAPEL):
        self.tamanho = TAMANHO * ESCALA
        self.imagem = Image.new("RGB", (self.tamanho, self.tamanho), fundo)
        self.pincel = ImageDraw.Draw(self.imagem)

    def _escalar(self, pontos):
        return [(x * ESCALA, y * ESCALA) for x, y in pontos]

    def lapis(self, pontos, cor, espessura=4):
        """Traço de caneta: grosso, redondo e quase constante, com a pressão variando um pouco."""
        pts = self._escalar(pontos)
        base = max(2.0, 0.95 * espessura) * ESCALA
        pressao = Ruido(0.1)
        dist = 0.0
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            dist += math.hypot(x1 - x0, y1 - y0) / ESCALA
            largura = max(1, base * (1 + pressao(dist)))
            self.pincel.line([pts[i], pts[i + 1]], fill=cor, width=int(round(largura)))
            r = largura / 2
            self.pincel.ellipse((x1 - r, y1 - r, x1 + r, y1 + r), fill=cor)

    def rabiscar(self, contorno, cor):
        """Pinta a área com a canetinha indo e voltando, deixando falhas de papel."""
        xs, ys = [p[0] for p in contorno], [p[1] for p in contorno]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        raio = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 6
        ang = math.radians(random.choice((-1, 1)) * random.uniform(25, 65))
        ca, sa = math.cos(ang), math.sin(ang)
        passo = random.uniform(5.0, 7.0)

        # zigue-zague contínuo, no sistema girado, e depois de volta para a tela
        zig, k, lado = [], -raio, -1
        while k <= raio:
            zig.append((k, lado * raio))
            k += passo
            lado = -lado
        mundo = [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in zig]
        if len(mundo) < 2:
            return
        rabisco = tremer(mundo, 1.5)

        camada = Image.new("L", self.imagem.size, 0)
        ImageDraw.Draw(camada).line(self._escalar(rabisco), fill=255, width=int(4.2 * ESCALA), joint="curve")
        # a mão sai um pouquinho da linha
        mascara = Image.new("L", self.imagem.size, 0)
        ImageDraw.Draw(mascara).polygon(self._escalar(contorno), fill=255, outline=255, width=int(5 * ESCALA))
        self.imagem.paste(cor, mask=ImageChops.multiply(camada, mascara))

    def salvar(self):
        final = self.imagem.resize((TAMANHO, TAMANHO), Image.LANCZOS)
        horario = datetime.now().strftime("%Y%m%d_%H%M%S")
        caminho = PASTA_DESENHOS / f"desenho_{horario}.png"
        final.save(caminho)
        return caminho


# ---------------------------------------------------------------- validação
def validar_cor(cor, obrigatoria=True):
    if cor is None and not obrigatoria:
        return None
    if not isinstance(cor, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", cor):
        raise ValueError("Utilize cores hexadecimais.")
    return cor


def coordenada(valor):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError("Coordenada inválida.")
    return max(0, min(TAMANHO, float(valor)))


def ponto(p):
    return (coordenada(p[0]), coordenada(p[1]))


def espessura_de(elemento, padrao=4):
    try:
        return max(1, min(12, int(elemento.get("espessura", padrao))))
    except (TypeError, ValueError):
        return padrao


# ---------------------------------------------------------------- enquadramento
MARGEM = 55          # px livres em volta do desenho enquadrado
AMPLIACAO_MAX = 2.5  # um rabisco pequeno no canto cresce no máximo isso


def _pontos_do_elemento(el):
    """Pontos que delimitam o elemento (para achar a caixa do desenho inteiro)."""
    forma = el.get("forma")
    if forma in ("traco", "poligono"):
        return [ponto(p) for p in el["pontos"]]
    if forma == "curva":
        return [ponto(el[k]) for k in ("inicio", "controle1", "controle2", "fim")]
    if forma == "linha":
        return [ponto(el["inicio"]), ponto(el["fim"])]
    if forma in ("circulo", "elipse"):
        cx, cy = ponto(el["centro"])
        rx = coordenada(el.get("raio", 40) if forma == "circulo" else el.get("rx", 60))
        ry = coordenada(el.get("raio", 40) if forma == "circulo" else el.get("ry", 40))
        return [(cx - rx, cy - ry), (cx + rx, cy + ry)]
    if forma == "retangulo":
        x, y = ponto(el["posicao"])
        return [(x, y), (x + coordenada(el.get("largura", 100)), y + coordenada(el.get("altura", 60)))]
    return []


def enquadrar(elementos):
    """Amplia e centraliza o desenho para ocupar o papel (o modelo costuma desenhar pequeno e num canto).
    Devolve novos elementos; os que não dá para ler passam como estão (e são recusados depois)."""
    pts = []
    for el in elementos:
        try:
            pts += _pontos_do_elemento(el)
        except (TypeError, KeyError, IndexError, ValueError, AttributeError):
            pass
    if len(pts) < 2:
        return elementos
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    util = TAMANHO - 2 * MARGEM
    k = min(util / max(x1 - x0, 1), util / max(y1 - y0, 1), AMPLIACAO_MAX)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    def mover(p):
        return [round(TAMANHO / 2 + (p[0] - cx) * k, 1), round(TAMANHO / 2 + (p[1] - cy) * k, 1)]

    novos = []
    for el in elementos:
        try:
            e = dict(el)
            for chave in ("pontos",):
                if chave in e:
                    e[chave] = [mover(ponto(p)) for p in e[chave]]
            for chave in ("inicio", "controle1", "controle2", "fim", "centro", "posicao"):
                if chave in e:
                    e[chave] = mover(ponto(e[chave]))
            for chave in ("raio", "rx", "ry", "largura", "altura"):
                if chave in e:
                    e[chave] = coordenada(e[chave]) * k
            novos.append(e)
        except (TypeError, KeyError, IndexError, ValueError, AttributeError):
            novos.append(el)
    return novos


# ---------------------------------------------------------------- desenho
def executar_desenho(plano):
    tela = Tela()
    elementos = plano.get("elementos", [])

    if not isinstance(elementos, list):
        raise ValueError("Lista de elementos inválida.")
    if len(elementos) > 80:
        raise ValueError("O desenho ultrapassou o limite de elementos.")
    elementos = enquadrar(elementos)

    desenhados = 0
    for el in elementos:
        try:
            if _desenhar_elemento(tela, el):
                desenhados += 1
        except (ValueError, TypeError, KeyError, IndexError) as erro:
            print(f"Elemento ignorado ({erro}): {str(el)[:80]}")

    if not desenhados:
        raise ValueError("Nenhum elemento do desenho era válido.")

    return tela.salvar()


def _encorpado(pts):
    """A figura tem área de verdade? (compara a área com a de um círculo do mesmo perímetro)"""
    area = abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))) / 2
    perimetro = sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return perimetro > 0 and area > 300 and 4 * math.pi * area / perimetro ** 2 > 0.12


def _contorno_a_mao(tela, pontos, cor, esp):
    """Contorno de figura com lados retos: cada lado é um traço separado."""
    for a, b in zip(pontos, pontos[1:] + pontos[:1]):
        tela.lapis(linha_a_mao(a, b), cor, esp)


def _desenhar_elemento(tela, el):
    if not isinstance(el, dict):
        raise ValueError("Elemento não é um objeto.")
    forma = el.get("forma")
    cor = validar_cor(el.get("cor"))
    esp = espessura_de(el)
    fundo = validar_cor(el.get("preenchimento"), obrigatoria=False)

    if forma == "traco":
        pts = [ponto(p) for p in el["pontos"]]
        if len(pts) < 2:
            raise ValueError("Traço inválido.")
        fechado = (el.get("fechado") is True or bool(fundo)) and len(pts) >= 3
        if fechado:
            if fundo and _encorpado(pts):         # linha quase reta "fechada" não vira mancha
                tela.rabiscar(suavizar(pts + pts[:1], 2), fundo)
            # a mão fecha a volta e passa um pouquinho do começo
            pts = pts + pts[:1] + [(pts[0][0] + (pts[1][0] - pts[0][0]) * 0.25,
                                    pts[0][1] + (pts[1][1] - pts[0][1]) * 0.25)]
        tela.lapis(tremer(suavizar(pts, 2), 2.0), cor, esp)

    elif forma == "curva":
        pts = bezier(ponto(el["inicio"]), ponto(el["controle1"]), ponto(el["controle2"]), ponto(el["fim"]))
        tela.lapis(tremer(pts, 2.2), cor, esp)

    elif forma == "linha":
        tela.lapis(linha_a_mao(ponto(el["inicio"]), ponto(el["fim"])), cor, esp)

    elif forma in ("circulo", "elipse"):
        cx, cy = ponto(el["centro"])
        if forma == "circulo":
            rx = ry = coordenada(el.get("raio", 40))
        else:
            rx, ry = coordenada(el.get("rx", 60)), coordenada(el.get("ry", 40))
        if fundo:
            contorno = [(cx + rx * math.cos(a * math.pi / 36), cy + ry * math.sin(a * math.pi / 36)) for a in range(72)]
            tela.rabiscar(contorno, fundo)
        tela.lapis(laco(cx, cy, rx, ry), cor, esp)

    elif forma == "retangulo":
        x, y = ponto(el["posicao"])
        w, h = coordenada(el.get("largura", 100)), coordenada(el.get("altura", 60))
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        if fundo:
            tela.rabiscar(pts, fundo)
        _contorno_a_mao(tela, pts, cor, esp)

    elif forma == "poligono":
        pts = [ponto(p) for p in el["pontos"]]
        if len(pts) < 3:
            raise ValueError("Polígono com menos de 3 pontos.")
        if fundo:
            tela.rabiscar(pts, fundo)
        _contorno_a_mao(tela, pts, cor, esp)

    else:
        print(f"Forma desconhecida ignorada: {forma}")
        return False

    return True
