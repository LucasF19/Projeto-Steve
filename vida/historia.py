"""A casa guarda a história do Steve.

- A planta do canto cresce com as regas (3 tamanhos, o último com flores) e murcha
  se ficar dias sem água. As regas ficam em dados/casa.json, então a planta continua
  igual de uma vez para outra: se o app ficou fechado por dias, ela estará murcha.
- Os livros que ele terminou ficam empilhados ao lado da poltrona, e o livro que ele
  está lendo fica aberto na poltrona enquanto ele não está lá.
- O quadro pronto aparece de verdade no cavalete, e as telas anteriores ficam
  encostadas na parede ao lado.

Os sprites vêm de casa/tools/build_historia.py; aqui só se decide o estado de cada um.
"""
import json
from datetime import datetime, timedelta

import pygame

from steve.config import ARQUIVO_CASA
from . import acervo

REGA_CONTA = timedelta(hours=6)      # regar de novo antes disso não faz a planta crescer mais
COM_SEDE = timedelta(hours=10)       # a partir daqui ele lembra de regar
MURCHA = timedelta(hours=48)         # dois dias sem água e ela murcha
ESTAGIOS = ((15, 3), (5, 2), (0, 1))  # (regas, estágio): com 5 regas cresce, com 15 floresce
LIVROS_MAX = 6
COR_MOLDURA = (138, 90, 60)
COR_SOMBRA = (59, 42, 36)


def _agora():
    return datetime.now()


def _miniatura(caminho, w, h):
    """O desenho reduzido para caber na tela pequena, sem perder os traços finos:
    reduz em duas etapas e guarda o pixel mais escuro de cada bloco (os traços são escuros)."""
    try:
        img = pygame.image.load(caminho).convert()
    except (pygame.error, FileNotFoundError):
        return None
    iw, ih = img.get_size()
    alvo = w / h                                  # recorta o centro para a proporção da tela
    if iw / ih > alvo:
        nw = int(ih * alvo); img = img.subsurface(((iw - nw) // 2, 0, nw, ih))
    else:
        nh = int(iw / alvo); img = img.subsurface((0, (ih - nh) // 2, iw, nh))
    k = 4
    grande = pygame.transform.smoothscale(img, (w * k, h * k))
    try:
        import numpy as np
        a = pygame.surfarray.array3d(grande).reshape(w, k, h, k, 3)
        escuro = a.min(axis=(1, 3))
        media = a.mean(axis=(1, 3))
        mistura = (escuro * 0.6 + media * 0.4).astype("uint8")
        return pygame.surfarray.make_surface(mistura)
    except ImportError:
        return pygame.transform.smoothscale(grande, (w, h))


class Historia:
    def __init__(self, world):
        self.w = world
        self.dados = self._carregar()
        self._miniaturas = {}
        self._desenhos = []
        self._lendo = False
        world.handlers["regar_planta"] = lambda w, o, a: self.regar()
        world.desenhos_extra.update({"easel": self._desenhar_cavalete,
                                     "telas_pintadas": self._desenhar_telas,
                                     "armchair": self._desenhar_poltrona})
        self.atualizar()

    # ------------------------------------------------------------------ planta
    def _carregar(self):
        try:
            dados = json.loads(ARQUIVO_CASA.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            dados = {}
        planta = dados.setdefault("planta", {})
        planta.setdefault("regas", 0)
        if not planta.get("ultima_rega"):          # primeira vez: a planta começa regada
            planta["ultima_rega"] = _agora().isoformat(timespec="seconds")
        return dados

    def _salvar(self):
        try:
            ARQUIVO_CASA.parent.mkdir(parents=True, exist_ok=True)
            ARQUIVO_CASA.write_text(json.dumps(self.dados, ensure_ascii=False, indent=1), encoding="utf-8")
        except OSError:
            pass

    @property
    def _planta(self):
        return self.dados["planta"]

    def _sem_agua(self):
        return _agora() - datetime.fromisoformat(self._planta["ultima_rega"])

    def estagio(self):
        regas = self._planta["regas"]
        return next(e for minimo, e in ESTAGIOS if regas >= minimo)

    def murcha(self):
        return self._sem_agua() >= MURCHA

    def com_sede(self):
        return self._sem_agua() >= COM_SEDE

    def regar(self):
        estava_murcha, antes = self.murcha(), self.estagio()
        if self._sem_agua() >= REGA_CONTA or estava_murcha:
            self._planta["regas"] += 1
        self._planta["ultima_rega"] = _agora().isoformat(timespec="seconds")
        self._salvar()
        depois = self.estagio()
        if estava_murcha:
            self.w.say("A planta se recuperou com a água!")
        elif depois > antes:
            self.w.say("A planta floresceu!" if depois == 3 else "A planta cresceu um pouco!")
        self._atualizar_planta()

    def _atualizar_planta(self):
        planta = self.w.objects.get("plant_corner")
        if planta:
            novo = f"{'murcha' if self.murcha() else 'cresce'}_{self.estagio()}"
            if planta.state != novo:
                planta.state, planta.loop_t = novo, 0.0

    # ------------------------------------------------------------------ estado geral
    def atualizar(self):
        """Chamado de tempos em tempos (a cada segundo) pelo app."""
        self._atualizar_planta()
        livros = acervo.livros()
        lidos = sum(1 for l in livros if l["concluido"])
        self._lendo = any(l["lendo"] for l in livros)
        pilha = self.w.objects.get("livros_lidos")
        if pilha:
            pilha.state = str(min(LIVROS_MAX, lidos))
        self._desenhos = [d["caminho"] for d in acervo.desenhos()]

    def descrever(self):
        """Uma linha para o Steve perceber a casa (entra no contexto das decisões)."""
        partes = []
        if self.murcha():
            dias = self._sem_agua().days
            partes.append(f"A planta do canto está murcha: está há {dias} dias sem água.")
        elif self.com_sede():
            partes.append("A planta do canto está com a terra seca, pedindo água.")
        elif self.estagio() == 3:
            partes.append("A planta do canto, que você rega sempre, está florida.")
        lidos = sum(1 for l in acervo.livros() if l["concluido"])
        if lidos:
            partes.append("Ao lado da poltrona está o livro que você já terminou." if lidos == 1 else
                          f"Ao lado da poltrona há uma pilha com os {lidos} livros que você já terminou.")
        return " ".join(partes)

    # ------------------------------------------------------------------ desenhos por cima dos objetos
    def _mini(self, caminho, w, h):
        chave = (caminho, w, h)
        if chave not in self._miniaturas:
            self._miniaturas[chave] = _miniatura(caminho, w, h)
        return self._miniaturas[chave]

    def _quadro_no_cavalete(self):
        return self.w.objects["easel"].state == "painted" and bool(self._desenhos)

    def _desenhar_cavalete(self, canvas, obj, A, steve):
        if not self._quadro_no_cavalete():
            return
        r = obj.data.get("tela")
        mini = self._mini(self._desenhos[0], r["w"], r["h"]) if r else None
        if mini:
            canvas.blit(mini, (obj.pos[0] + r["x"], obj.pos[1] + r["y"]))

    def _desenhar_telas(self, canvas, obj, A, steve):
        """As telas que ele já pintou, encostadas na parede (a mais recente na frente)."""
        antigos = self._desenhos[1:] if self._quadro_no_cavalete() else self._desenhos
        lugares = obj.data.get("telas", [])
        n = min(len(lugares), len(antigos))
        x0, y0 = obj.pos
        for lugar, caminho in zip(lugares[len(lugares) - n:], reversed(antigos[:n])):
            r = pygame.Rect(x0 + lugar["x"], y0 + lugar["y"], lugar["w"], lugar["h"])
            pygame.draw.rect(canvas, COR_SOMBRA, r.inflate(2, 2))
            pygame.draw.rect(canvas, COR_MOLDURA, r)
            mini = self._mini(caminho, r.w - 2, r.h - 2)
            if mini:
                canvas.blit(mini, (r.x + 1, r.y + 1))

    def _desenhar_poltrona(self, canvas, obj, A, steve):
        """O livro que ele está lendo fica aberto na poltrona, esperando por ele."""
        if not self._lendo:
            return
        if steve and steve.mode == "sitting" and getattr(steve, "sit_obj", None) is obj:
            return
        p = obj.data.get("livro_aberto")
        if p:
            canvas.blit(A.img("objects/livro_aberto.png"), (obj.pos[0] + p["x"], obj.pos[1] + p["y"]))
