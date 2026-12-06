"""O corpo do Steve: transforma uma decisão do cérebro em movimento na casa.

Cada atividade vira um *roteiro* (lista de passos): andar até um objeto,
acender a luz, ligar o computador, sentar, deitar... O Corpo executa um
passo por vez a cada quadro e avisa (callback) quando o Steve chegou ao
lugar da atividade, para a mente começar a executar a ação de verdade.

Ir ao mercado troca de cenário: o passo ("cena", nome) pede ao app uma transição
(tela escurece, o mundo é trocado em mudar_mundo e a tela clareia de novo).
"""
import heapq
import math
import random

from steve import mercado as _mercado      # catálogo: em que móvel fica cada produto

GRADE = 4  # px por célula do mapa de caminhada

# Onde o Steve aparece ao entrar em cada cenário: (x, y, direção, porta por onde entrou)
ENTRADAS = {"casa": (128, 200, "up", "door_south"), "mercado": (128, 200, "up", "porta_mercado")}
GUARDAR_COMPRAS = (60, 184)                 # ao lado do armário baixo, na casa


NOMES_ATIVIDADE = {
    "pesquisar": "pesquisar no computador",
    "desenhar": "pintar no cavalete",
    "ler": "ler na poltrona",
    "refletir": "refletir na janela, com música",
    "revisitar_memoria": "relembrar algo na janela",
    "descansar": "descansar na poltrona",
    "dormir": "dormir na cama",
    "procurar_livro": "procurar um livro no computador",
    "procurar_musica": "procurar músicas no computador",
    "ir_ao_mercado": "ao mercadinho do bairro",
}

FAZENDO = {
    "pesquisar": "Pesquisando no computador",
    "desenhar": "Pintando no cavalete",
    "ler": "Lendo na poltrona",
    "refletir": "Refletindo na janela",
    "revisitar_memoria": "Relembrando na janela",
    "descansar": "Descansando na poltrona",
    "dormir": "Dormindo na cama",
    "procurar_livro": "Procurando livros na internet",
    "procurar_musica": "Procurando músicas na internet",
    "ir_ao_mercado": "Escolhendo as compras no mercado",
}


def _janela_aleatoria():
    return random.choice(("window_left", "window_right"))


# Pequenos hábitos quando não há atividade: (descrição, condição, passos)
HABITOS = [
    ("Regando a planta", lambda w: True,
     lambda w: [("ir_obj", "plant_corner"), ("agir", "plant_corner", "water")]),
    ("Alimentando os peixes", lambda w: True,
     lambda w: [("ir_obj", "aquarium"), ("agir", "aquarium", "feed"), ("pausa", 2.0)]),
    ("Tomando um café", lambda w: True,
     lambda w: [("ir_obj", "desk_cup"), ("agir", "desk_cup", "drink")]),
    ("Colocando um disco", lambda w: w.objects["record_player"].state == "off",
     lambda w: [("ir_obj", "record_player"), ("agir", "record_player", "play")]),
    ("Desligando a música", lambda w: w.objects["record_player"].state == "on",
     lambda w: [("ir_obj", "record_player"), ("agir", "record_player", "stop")]),
    ("Descansando na poltrona", lambda w: True,
     lambda w: [("ir_obj", "armchair"), ("sentar", "armchair", None), ("pausa", 8.0), ("levantar",)]),
    ("Olhando pela janela", lambda w: True,
     lambda w: (lambda j: [("ir_obj", j), ("agir", j, "look_outside"), ("pausa", 2.5)])(_janela_aleatoria())),
    ("Preparando uma tela nova", lambda w: w.objects["easel"].state == "painted",
     lambda w: [("ir_obj", "easel"), ("agir", "easel", "clean")]),
]


FALAS_CIDA = [
    'Dona Cida: "O pão acabou de sair do forno, viu?"',
    'Dona Cida: "Bom te ver, Steve!"',
    'Dona Cida: "Hoje a banana tá docinha."',
    'Dona Cida: "Leva um bolo de fubá, tá fresquinho!"',
    'Dona Cida: "E aquele desenho, ficou pronto?"',
]


def _secao_aleatoria():
    return random.choice([obj for _, obj in _mercado.SECOES.values()])


# Enquanto escolhe as compras (o cérebro pensando), ele passeia pelo mercado
HABITOS_MERCADO = [
    ("Olhando as prateleiras", lambda w: True,
     lambda w: (lambda o: [("ir_obj", o), ("agir", o, "olhar"), ("pausa", 3.0)])(_secao_aleatoria())),
    ("Conferindo os preços", lambda w: True,
     lambda w: (lambda o: [("ir_obj", o), ("agir", o, "olhar"), ("pausa", 4.0)])(_secao_aleatoria())),
    ("Sentindo o cheirinho de pão", lambda w: True,
     lambda w: [("ir_obj", "balcao_padaria"), ("agir", "balcao_padaria", "olhar"), ("pausa", 3.5)]),
    ("Conversando com a Dona Cida", lambda w: w.objects["caixa"].state == "livre",
     lambda w: [("ir_obj", "caixa"), ("agir", "caixa", "cumprimentar"), ("aviso", random.choice(FALAS_CIDA)),
                ("pausa", 3.0)]),
]


class Corpo:
    def __init__(self, world, steve):
        self.w = world
        self.casa = world            # o mundo da casa (o atual pode ser outro, ex.: o mercado)
        self.cena = "casa"
        self.trocar_cena = None      # callback do app: trocar_cena(nome) faz a transição e chama mudar_mundo
        self._esperando_cena = False
        self.compras_pagas = False
        self.s = steve
        self.passos = []
        self.caminho = []
        self.espera = 0.0
        self.ocioso = 0.0
        self.passear = True          # anda pela sala quando não tem nada a fazer
        self.descricao = ""          # o que o corpo está fazendo agora (para o painel)
        self._habito = False
        self._mapa = None

    # ------------------------------------------------------------------ estado
    @property
    def ocupado(self):
        return bool(self.passos)

    def parar(self):
        self.passos, self.caminho, self.espera = [], [], 0.0
        self.descricao, self._habito = "", False

    def levantar(self):
        if self.s.mode in ("sitting", "sleeping"):
            self.s.stand_up()

    # ------------------------------------------------------------------ roteiros
    def iniciar_atividade(self, tipo, ao_chegar=None):
        """Monta e começa o roteiro de uma atividade do cérebro."""
        self.parar()
        self.levantar()
        self.descricao = "Indo " + NOMES_ATIVIDADE.get(tipo, tipo)
        passos = self._voltar_para_casa() if self.cena != "casa" else []
        if tipo == "ir_ao_mercado":
            self.passos = passos + self._ir_ao_mercado(ao_chegar)
            return
        passos += self._preparar_ambiente(tipo)

        if tipo in ("pesquisar", "procurar_livro", "procurar_musica"):
            passos += [("ir_obj", "desk_computer")]
            if self.w.objects["desk_computer"].state != "on":
                passos += [("agir", "desk_computer", "turn_on")]
            passos += [("sentar", "desk_computer", None)]

        elif tipo == "desenhar":
            passos += [("ir_obj", "easel"), ("agir", "easel", "paint")]

        elif tipo == "ler":
            passos += [("ir_obj", "bookshelf"), ("agir", "bookshelf", "read"),
                       ("ir_obj", "armchair"), ("sentar", "armchair", "read_down")]

        elif tipo == "revisitar_memoria":
            passos += [("ir_obj", "window_left"), ("agir", "window_left", "look_outside")]

        elif tipo == "descansar":
            passos += [("ir_obj", "armchair"), ("sentar", "armchair", "sit_down")]

        elif tipo == "dormir":
            passos += [("ir_obj", "bed"), ("agir", "bed", "sleep")]

        else:  # refletir e qualquer outra coisa
            if self.w.objects["record_player"].state == "off":
                passos += [("ir_obj", "record_player"), ("agir", "record_player", "play")]
            passos += [("ir_obj", "window_right"), ("agir", "window_right", "look_outside")]

        passos.append(("sinal", ao_chegar, FAZENDO.get(tipo, "")))
        self.passos = passos

    def _preparar_ambiente(self, tipo):
        """Pequenos hábitos antes de cada atividade: luz e computador (sempre na casa)."""
        casa = self.casa.objects
        passos = []
        pc = casa["desk_computer"]
        if tipo not in ("pesquisar", "procurar_livro", "procurar_musica") and pc.state == "on":
            passos += [("ir_obj", "desk_computer"), ("agir", "desk_computer", "turn_off")]

        noite = self.casa.sky_kind() == "noite"
        quer_luz = noite and tipo not in ("descansar", "dormir", "ir_ao_mercado")   # saindo: apaga a luz
        luz_acesa = casa["light_switch"].state == "on"
        if quer_luz != luz_acesa:
            passos += [("ir_obj", "light_switch"),
                       ("agir", "light_switch", "turn_on" if quer_luz else "turn_off")]

        # cortinas: fecha à noite, abre de dia
        for lado in ("left", "right"):
            fechada = casa[f"curtain_{lado}"].state == "closed"
            if noite != fechada:
                passos += [("ir_obj", f"window_{lado}"),
                           ("agir", f"window_{lado}", "close_curtains" if noite else "open_curtains")]

        if tipo in ("dormir", "ir_ao_mercado") and casa["record_player"].state == "on":
            passos += [("ir_obj", "record_player"), ("agir", "record_player", "stop")]
        return passos

    # ------------------------------------------------------------------ mercado
    def _ir_ao_mercado(self, ao_chegar):
        """Sai pela porta, entra no mercadinho, pega uma sacolinha e cumprimenta a Dona Cida."""
        return self._preparar_ambiente("ir_ao_mercado") + [
            ("ir_obj", "door_south"), ("agir", "door_south", "open"),
            ("descricao", "Saindo de casa"), ("cena", "mercado"),
            ("descricao", "Chegando ao mercadinho"),
            ("ir", (128, 178)), ("auto", "porta_mercado", "close"),
            ("ir", (110, 190)), ("gesto", "left"), ("sacola", []), ("aviso", "Steve pegou uma sacolinha"),
            ("ir_obj", "caixa"), ("agir", "caixa", "cumprimentar"),
            ("aviso", 'Dona Cida: "Oi, Steve! Fica à vontade."'), ("pausa", 1.2),
            ("sinal", ao_chegar, FAZENDO["ir_ao_mercado"]),
        ]

    def fazer_compras(self, compras, total=0.0, fala="", ao_terminar=None):
        """O cérebro escolheu: pega cada produto na sua seção, passa no caixa e volta para casa.
        ao_terminar é chamado quando ele já guardou as compras (a mente espera por isso)."""
        indo = any(p[0] == "cena" and p[1] == "mercado" for p in self.passos)
        if self.cena != "mercado" and not indo:            # não está no mercado: nada a fazer
            if ao_terminar:
                ao_terminar()
            return
        passos = [("descricao", "Pegando as compras")]
        for p in compras:
            passos += [("ir_obj", _mercado.SECOES[p["secao"]][1]), ("pegar", p)]
        passos += [("descricao", "Passando no caixa"), ("ir_obj", "caixa"), ("agir", "caixa", "passar")]
        passos += [("bip", p) for p in compras]
        if compras:
            passos += [("aviso", f'Dona Cida: "Deu {_mercado.preco(total)}!"'), ("pausa", 1.0)]
        passos += [("agir", "caixa", "encerrar"), ("pago",)]
        if fala:
            passos += [("aviso", f'Steve: "{fala}"'), ("pausa", 2.0)]
        passos += self._voltar_para_casa(ao_terminar, do_mercado=True)
        if indo:                         # ainda chegando: as compras ficam para depois da chegada
            self.passos += passos
        else:
            self.parar()                 # interrompe o passeio pelos corredores
            self.levantar()
            self.passos = passos

    def _voltar_para_casa(self, ao_terminar=None, do_mercado=None):
        do_mercado = self.cena == "mercado" if do_mercado is None else do_mercado
        passos = []
        if do_mercado:
            passos += [("descricao", "Voltando para casa"),
                       ("auto", "porta_mercado", "open"), ("aguardar_obj", "porta_mercado"),
                       ("ir", (128, 204)), ("cena", "casa"),
                       ("ir", (128, 184)), ("agir", "door_south", "close"),
                       ("descricao", "Guardando as compras"), ("ir", GUARDAR_COMPRAS), ("gesto", "left"),
                       ("guardar",), ("pausa", 1.0)]
        passos.append(("sinal", ao_terminar, ""))
        return passos

    def mudar_mundo(self, world, nome):
        """Chamado pelo app no meio da transição: o Steve passa a viver em outro cenário."""
        self.w, self.cena = world, nome
        self.s.w = world
        self._mapa, self.caminho = None, []
        self._esperando_cena = False
        x, y, direcao, porta = ENTRADAS[nome]
        self.s.x, self.s.y, self.s.facing, self.s.mode = float(x), float(y), direcao, "free"
        self.s._set("idle_" + direcao)
        porta = world.objects.get(porta)
        if porta and porta.state != "open":          # ele acabou de passar por ela
            porta.anim, porta.state = None, "open"

    # ------------------------------------------------------------------ quadro a quadro
    def update(self, dt):
        """Avança o roteiro. Devolve o vetor de movimento para Steve.update()."""
        if self._esperando_cena:              # a tela está escurecendo para trocar de cenário
            return (0, 0)
        if self.espera > 0:
            self.espera -= dt
            return (0, 0)

        if not self.passos:
            return self._passear(dt)
        self.ocioso = 0.0

        passo = self.passos[0]
        tipo = passo[0]

        if tipo in ("ir", "ir_obj"):
            if not self.caminho:
                destino = passo[1] if tipo == "ir" else self._ponto_do_objeto(passo[1])
                self.caminho = self.rota((self.s.x, self.s.y), destino) or []
                if not self.caminho:          # sem rota: desiste do passo
                    self.passos.pop(0)
                    return (0, 0)
            mv = self._seguir(dt)
            if not self.caminho:
                self.passos.pop(0)
            return mv

        if self.s.mode == "interacting":      # esperando a animação do Steve
            return (0, 0)

        if tipo == "agir":
            _, obj_id, acao = passo
            obj = self.w.objects[obj_id]
            if self.w.is_busy(obj):           # ex.: computador ainda ligando
                return (0, 0)
            self.s.interact_with(obj_id, acao)
            self.passos.pop(0)
            if self.w.is_busy(obj):
                self.passos.insert(0, ("aguardar_obj", obj_id))
            if acao == "look_outside":
                self.espera = 1.0
        elif tipo == "aguardar_obj":
            if not self.w.is_busy(self.w.objects[passo[1]]):
                self.passos.pop(0)
        elif tipo == "sentar":
            self.s.sit_at(passo[1], passo[2])
            self.passos.pop(0)
        elif tipo == "deitar":
            self.s.lie_down()
            self.passos.pop(0)
        elif tipo == "pausa":
            self.passos.pop(0)
            self.espera = passo[1]
        elif tipo == "levantar":
            self.passos.pop(0)
            self.levantar()
        elif tipo == "sinal":
            self.passos.pop(0)
            self.descricao = passo[2]
            if passo[1]:
                passo[1]()
        elif tipo == "cena":
            self.passos.pop(0)
            if self.trocar_cena:
                self._esperando_cena = True
                self.trocar_cena(passo[1])
        elif tipo == "auto":                  # objeto que age sozinho (porta automática)
            self.passos.pop(0)
            self.w.do_action(passo[1], passo[2])
        elif tipo == "descricao":
            self.passos.pop(0)
            self.descricao = passo[1]
        elif tipo == "aviso":
            self.passos.pop(0)
            self.w.say(passo[1])
        elif tipo == "gesto":                 # vira e mexe as mãos (pegar a sacolinha, guardar as compras)
            self.passos.pop(0)
            self.s.facing = passo[1]
            self.s._play_steve_anim("interact")
        elif tipo == "sacola":
            self.passos.pop(0)
            self.s.sacola = list(passo[1]) if passo[1] is not None else None
            self.compras_pagas = False
        elif tipo == "pegar":
            obj = self.w.objects.get(_mercado.SECOES[passo[1]["secao"]][1])
            if obj and self.w.is_busy(obj):   # ex.: a porta da geladeira ainda fechando
                return (0, 0)
            self.passos.pop(0)
            self._pegar(passo[1])
            self.espera = 0.35
        elif tipo == "bip":                   # a Dona Cida passa um produto no leitor
            self.passos.pop(0)
            p, caixa = passo[1], self.w.objects.get("caixa")
            if caixa:
                self.w.effects.append({"anim": "fx_item_" + p["id"], "x": caixa.pos[0] + 30,
                                       "y": caixa.pos[1] + 6, "t": 0.0})
            self.espera = 0.55
        elif tipo == "pago":
            self.passos.pop(0)
            self.compras_pagas = True
        elif tipo == "guardar":
            self.passos.pop(0)
            if self.s.sacola:
                self.w.say("Compras guardadas no armário")
                self.w.effects.append({"anim": "fx_interact", "x": self.s.x - 20, "y": self.s.y - 26, "t": 0.0})
            self.s.sacola, self.compras_pagas = None, False
        else:
            self.passos.pop(0)
        return (0, 0)

    def _pegar(self, produto):
        """Pega um produto da prateleira e coloca na sacolinha (com o ícone subindo)."""
        obj = _mercado.SECOES[produto["secao"]][1]
        if obj in self.w.objects:
            self.s.interact_with(obj, "pegar")
        if self.s.sacola is None:
            self.s.sacola = []
        self.s.sacola.append(produto["id"])
        anim = "fx_item_" + produto["id"]
        if anim in self.w.anims:
            self.w.effects.append({"anim": anim, "x": self.s.x - 6, "y": self.s.y - 52, "t": 0.0})
        nome = produto["nome"].split(" (")[0]
        self.w.say(f"{nome} na sacolinha")
        self.descricao = f"Pegando {nome.lower()}"

    def _passear(self, dt):
        """Sem roteiro: de vez em quando passeia ou cuida de algo da casa."""
        if self.caminho:
            return self._seguir(dt)
        if self.s.mode == "free" and self._habito:      # hábito terminou
            self.descricao, self._habito = "", False
        if not self.passear or self.s.mode != "free":
            self.ocioso = 0.0
            return (0, 0)
        self.ocioso += dt
        no_mercado = self.cena == "mercado"
        if self.ocioso > (4.0 if no_mercado else 7.0):
            self.ocioso = 0.0
            opcoes = [h for h in (HABITOS_MERCADO if no_mercado else HABITOS) if h[1](self.w)]
            if opcoes and random.random() < (0.7 if no_mercado else 0.55):
                nome, _, passos = random.choice(opcoes)
                self.descricao, self._habito = nome, True
                self.passos = passos(self.w)
                return (0, 0)
            livres = self._celulas_livres()
            if livres:
                gx, gy = random.choice(livres)
                self.caminho = self.rota((self.s.x, self.s.y), (gx * GRADE, gy * GRADE)) or []
                passeio = "Passeando pelos corredores" if no_mercado else "Passeando pela sala"
                self.descricao = passeio if self.caminho else ""
        elif not self.caminho and self.descricao in ("Passeando pela sala", "Passeando pelos corredores"):
            self.descricao = ""
        return (0, 0)

    def _seguir(self, dt):
        if self.s.mode != "free":
            return (0, 0)
        alvo = self.caminho[0]
        dx, dy = alvo[0] - self.s.x, alvo[1] - self.s.y
        dist = math.hypot(dx, dy)
        if dist <= self.s.speed * dt + 0.01:
            self.s.x, self.s.y = float(alvo[0]), float(alvo[1])
            self.caminho.pop(0)
            if not self.caminho:
                return (0, 0)
            alvo = self.caminho[0]
            dx, dy = alvo[0] - self.s.x, alvo[1] - self.s.y
        if abs(dx) < 0.01 and abs(dy) < 0.01:
            return (0, 0)
        return (dx, dy)

    def _ponto_do_objeto(self, obj_id):
        it = self.w.objects[obj_id].data.get("interaction") or {}
        sp = it.get("stand_point")
        return (sp["x"], sp["y"])

    # ------------------------------------------------------------------ caminhos (A*)
    def _livre(self, x, y):
        return not self.w.blocked(self.s.feet_rect(x=x, y=y))

    def _grade(self):
        """Mapa de células onde os pés do Steve cabem (refeito se algo mudar)."""
        chave = tuple(r for r in self.w.solid_rects())
        if self._mapa and self._mapa[0] == chave:
            return self._mapa[1]
        W, H = self.w.scene["size"]["w"], self.w.scene["size"]["h"]
        livre = {(i, j) for i in range(W // GRADE + 1) for j in range(H // GRADE + 1)
                 if self._livre(i * GRADE, j * GRADE)}
        self._mapa = (chave, livre)
        return livre

    def _celulas_livres(self):
        return list(self._grade())

    def _mais_proxima(self, livre, x, y):
        c = (round(x / GRADE), round(y / GRADE))
        if c in livre:
            return c
        return min(livre, key=lambda k: (k[0] * GRADE - x) ** 2 + (k[1] * GRADE - y) ** 2, default=None)

    def rota(self, origem, destino):
        """Lista de pontos (px) de origem até destino, desviando dos móveis."""
        livre = self._grade()
        ini = self._mais_proxima(livre, *origem)
        fim = self._mais_proxima(livre, *destino)
        if ini is None or fim is None:
            return None
        abertos = [(0.0, ini)]
        veio = {ini: None}
        custo = {ini: 0.0}
        while abertos:
            _, atual = heapq.heappop(abertos)
            if atual == fim:
                break
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if not dx and not dy:
                        continue
                    viz = (atual[0] + dx, atual[1] + dy)
                    if viz not in livre:
                        continue
                    if dx and dy and ((atual[0] + dx, atual[1]) not in livre or (atual[0], atual[1] + dy) not in livre):
                        continue
                    novo = custo[atual] + (1.414 if dx and dy else 1.0)
                    if novo < custo.get(viz, 1e9):
                        custo[viz] = novo
                        veio[viz] = atual
                        h = math.hypot(fim[0] - viz[0], fim[1] - viz[1])
                        heapq.heappush(abertos, (novo + h, viz))
        if fim not in veio:
            return None
        celulas = []
        c = fim
        while c is not None:
            celulas.append(c)
            c = veio[c]
        celulas.reverse()
        pontos = [(i * GRADE, j * GRADE) for i, j in self._simplificar(celulas)]
        if self._livre(*destino):
            pontos.append((float(destino[0]), float(destino[1])))
        return pontos[1:] if len(pontos) > 1 else pontos

    def _simplificar(self, celulas):
        """Remove pontos intermediários colineares (caminhada mais fluida)."""
        if len(celulas) < 3:
            return celulas
        out = [celulas[0]]
        for a, b, c in zip(celulas, celulas[1:], celulas[2:]):
            if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
                out.append(b)
        out.append(celulas[-1])
        return out
