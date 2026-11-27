from PIL import Image, ImageDraw
from pathlib import Path
from datetime import datetime
import math
import random
import re

PASTA_DESENHOS = Path(__file__).parent / "drawings"
PASTA_DESENHOS.mkdir(exist_ok=True)

TAMANHO = 600
ESCALA = 3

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


def tremer(pontos, intensidade=1.2):
    """Pequeno desvio aleatório, como a mão tremendo."""
    return [
        (x + random.gauss(0, intensidade), y + random.gauss(0, intensidade))
        for x, y in pontos
    ]


def bezier(inicio, c1, c2, fim, passos=60):
    pontos = []
    for i in range(passos + 1):
        t = i / passos
        u = 1 - t
        x = u**3 * inicio[0] + 3 * u**2 * t * c1[0] + 3 * u * t**2 * c2[0] + t**3 * fim[0]
        y = u**3 * inicio[1] + 3 * u**2 * t * c1[1] + 3 * u * t**2 * c2[1] + t**3 * fim[1]
        pontos.append((x, y))
    return pontos


class Tela:
    def __init__(self, fundo="#fbf8f1"):
        self.tamanho = TAMANHO * ESCALA
        self.imagem = Image.new("RGB", (self.tamanho, self.tamanho), fundo)
        self.pincel = ImageDraw.Draw(self.imagem)

    def _escalar(self, pontos):
        return [(x * ESCALA, y * ESCALA) for x, y in pontos]

    def pincelada(self, pontos, cor, espessura=3):
        """Traço com pontas finas, meio mais grosso e pontas arredondadas."""
        pts = self._escalar(pontos)
        n = len(pts)

        for i in range(n - 1):
            t = i / max(1, n - 2)
            pressao = 0.45 + 0.55 * math.sin(math.pi * t)
            largura = max(1, espessura * ESCALA * pressao)

            self.pincel.line([pts[i], pts[i + 1]], fill=cor, width=int(largura))

            r = largura / 2
            x, y = pts[i + 1]
            self.pincel.ellipse((x - r, y - r, x + r, y + r), fill=cor)

    def preencher(self, pontos, cor):
        self.pincel.polygon(self._escalar(pontos), fill=cor)

    def salvar(self):
        final = self.imagem.resize((TAMANHO, TAMANHO), Image.LANCZOS)
        horario = datetime.now().strftime("%Y%m%d_%H%M%S")
        caminho = PASTA_DESENHOS / f"desenho_{horario}.png"
        final.save(caminho)
        return caminho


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


def espessura_de(elemento, padrao=3):
    return max(1, min(12, int(elemento.get("espessura", padrao))))


def executar_desenho(plano):
    tela = Tela()
    elementos = plano.get("elementos", [])

    if not isinstance(elementos, list):
        raise ValueError("Lista de elementos inválida.")
    if len(elementos) > 80:
        raise ValueError("O desenho ultrapassou o limite de elementos.")

    for el in elementos:
        forma = el.get("forma")
        cor = validar_cor(el.get("cor"))
        esp = espessura_de(el)

        if forma == "traco":
            pts = [ponto(p) for p in el["pontos"]]
            if len(pts) < 2:
                raise ValueError("Traço inválido.")
            pts = tremer(suavizar(pts, 3))
            tela.pincelada(pts, cor, esp)

        elif forma == "curva":
            pts = bezier(
                ponto(el["inicio"]), ponto(el["controle1"]),
                ponto(el["controle2"]), ponto(el["fim"]),
            )
            tela.pincelada(tremer(pts, 0.8), cor, esp)

        else:
            print(f"Forma desconhecida ignorada: {forma}")

    return tela.salvar()