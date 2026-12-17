"""O corpo do Steve: transforma uma decisão do cérebro em movimento na casa.

Cada atividade vira um *roteiro* (lista de passos): andar até um objeto,
acender a luz, ligar o computador, sentar, deitar... O Corpo executa um
passo por vez a cada quadro e avisa (callback) quando o Steve chegou ao
lugar da atividade, para a mente começar a executar a ação de verdade.

São três cenários: a sala ("casa"), a cozinha e o mercadinho. Mudar de um para o
outro é um passo ("cena", nome) que pede ao app uma transição (tela escurece, o mundo
é trocado em mudar_mundo e a tela clareia de novo). A cozinha fica atrás da passagem
na parede da direita da sala; o mercadinho, do outro lado da porta da rua.

Cozinhar: ele vai até a cozinha, pega os ingredientes na geladeira, acende o fogão e
fica cozinhando enquanto o cérebro escolhe a receita; depois servir_refeicao() leva o
prato à mesa, ele senta, come e lava a louça. As compras do mercado vão para a geladeira.
"""
import heapq
import math
import random
import time

from . import acontecimentos as _acontecimentos
from steve import mercado as _mercado      # catálogo: em que móvel fica cada produto

GRADE = 4  # px por célula do mapa de caminhada

# Onde o Steve aparece ao entrar num cenário, conforme de onde veio:
# (destino, origem) -> (x, y, direção, porta por onde entrou)
ENTRADAS = {
    ("casa", "mercado"): (128, 200, "up", "door_south"),
    ("mercado", "casa"): (128, 200, "up", "porta_mercado"),
    ("casa", "cozinha"): (248, 90, "left", None),        # pela passagem da parede da direita
    ("cozinha", "casa"): (8, 90, "right", None),         # pela passagem da parede da esquerda
}
# a passagem entre a sala e a cozinha: (antes do vão, dentro do vão)
PASSAGEM_SALA = ((228, 90), (250, 90))
PASSAGEM_COZINHA = ((28, 90), (6, 90))
# quadro de spritesheets/comida.png de cada tipo de prato (o que ele carrega nas mãos)
QUADRO_PRATO = {"prato": 1, "doce": 3, "sopa": 5, "lanche": 7, "comido": 9}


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
    "cozinhar": "cozinhar na cozinha",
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
    "cozinhar": "Cozinhando no fogão",
}


def _janela_aleatoria():
    return random.choice(("window_left", "window_right"))


# Pequenos hábitos quando não há atividade: (descrição, condição, passos).
# Condição e passos recebem o Corpo (c.w é o cenário onde ele está).
HABITOS = [
    ("Regando a planta", lambda c: c.historia is None or c.historia.com_sede(),
     lambda c: [("ir_obj", "plant_corner"), ("agir", "plant_corner", "water")]),
    ("Alimentando os peixes", lambda c: True,
     lambda c: [("ir_obj", "aquarium"), ("agir", "aquarium", "feed"), ("pausa", 2.0)]),
    ("Tomando um café", lambda c: True,
     lambda c: [("ir_obj", "desk_cup"), ("agir", "desk_cup", "drink")]),
    ("Colocando um disco", lambda c: c.w.objects["record_player"].state == "off",
     lambda c: [("ir_obj", "record_player"), ("agir", "record_player", "play")]),
    ("Desligando a música", lambda c: c.w.objects["record_player"].state == "on",
     lambda c: [("ir_obj", "record_player"), ("agir", "record_player", "stop")]),
    ("Descansando na poltrona", lambda c: True,
     lambda c: [("ir_obj", "armchair"), ("sentar", "armchair", None), ("pausa", 8.0), ("levantar",)]),
    ("Olhando pela janela", lambda c: True,
     lambda c: (lambda j: [("ir_obj", j), ("agir", j, "look_outside"), ("pausa", 2.5)])(_janela_aleatoria())),
    ("Preparando uma tela nova", lambda c: c.w.objects["easel"].state == "painted",
     lambda c: [("ir_obj", "easel"), ("agir", "easel", "clean")]),
    ("Dançando ao som do disco", lambda c: c.humor >= 25 and c.w.objects["record_player"].state == "on",
     lambda c: [("ir", (128, 150)), ("animar", "dance", 6.0)]),
    ("Bocejando", lambda c: c.w.hour >= 22 or c.w.hour < 5,
     lambda c: [("animar", "yawn", 1.6)]),
    # sábado é dia de dar uma arrumada (vida/acontecimentos.py)
    ("Tirando o pó da estante", lambda c: _acontecimentos.e_sabado(),
     lambda c: [("ir_obj", "bookshelf"), ("gesto", "up"), ("pausa", 1.5), ("gesto", "up"), ("pausa", 1.0)]),
    ("Arrumando a escrivaninha", lambda c: _acontecimentos.e_sabado(),
     lambda c: [("ir_obj", "desk_cup"), ("gesto", "up"), ("pausa", 1.5), ("gesto", "up")]),
    ("Afofando a almofada da poltrona", lambda c: _acontecimentos.e_sabado(),
     lambda c: [("ir_obj", "armchair"), ("gesto", "up"), ("pausa", 1.0)]),
    ("Fazendo um lanchinho", lambda c: "cozinha" in c.mundos and _mercado.quantidade_na_despensa() > 0,
     lambda c: [*c._trajeto("casa", "cozinha"), ("descricao", "Fazendo um lanchinho"),
                *_pegar_na_geladeira(), ("ir_obj", "bancada"), ("agir", "bancada", "lanche"), ("carregar", "lanche"),
                *_comer_na_mesa("lanche", "Beliscando um lanchinho", 5.0),
                ("descricao", "Voltando para a sala"), *c._trajeto("cozinha", "casa")]),
]

# Na cozinha, sem nada para fazer (depois de comer ou de guardar as compras)
HABITOS_COZINHA = [
    ("Conferindo a despensa", lambda c: True,
     lambda c: [("ir_obj", "despensa"), ("agir", "despensa", "olhar"), ("pausa", 2.5)]),
    ("Espiando a geladeira", lambda c: True,
     lambda c: [*_pegar_na_geladeira(2.0)]),
    ("Olhando pela janela da cozinha", lambda c: True,
     lambda c: [("ir_obj", "bancada"), ("agir", "bancada", "look_outside"), ("pausa", 2.5)]),
    ("Voltando para a sala", lambda c: True,
     lambda c: c._trajeto("cozinha", "casa")),
    ("Voltando para a sala", lambda c: True,         # duas vezes: ele não mora na cozinha
     lambda c: c._trajeto("cozinha", "casa")),
]


def _pegar_na_geladeira(tempo=0.8):
    return [("ir_obj", "geladeira"), ("agir", "geladeira", "abrir"), ("pausa", tempo),
            ("agir", "geladeira", "fechar")]


def _comer_na_mesa(tipo, descricao, tempo):
    """Do prato nas mãos até a louça lavada: serve na mesa, senta, come, levanta e leva o prato para a pia."""
    return [("ir_obj", "cadeira_steve"), ("auto", "mesa_prato", f"servir_{tipo}"), ("carregar", None),
            ("sentar", "cadeira_steve", None), ("descricao", descricao), ("pausa", tempo * 0.5),
            ("auto", "mesa_prato", "comer"), ("pausa", tempo * 0.5), ("levantar",),
            ("auto", "mesa_prato", "recolher"), ("carregar", "comido"), ("descricao", "Lavando a louça"),
            ("ir_obj", "bancada"), ("carregar", None), ("agir", "bancada", "lavar"), ("aguardar_obj", "bancada")]


PASSEIOS = {"casa": "Passeando pela sala", "cozinha": "Passeando pela cozinha",
            "mercado": "Passeando pelos corredores"}

MEXENDO = ["Mexendo a panela", "Provando o tempero", "Picando os ingredientes", "Cozinhando no fogão",
           "Esperando ferver"]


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
    ("Olhando as prateleiras", lambda c: True,
     lambda c: (lambda o: [("ir_obj", o), ("agir", o, "olhar"), ("pausa", 3.0)])(_secao_aleatoria())),
    ("Conferindo os preços", lambda c: True,
     lambda c: (lambda o: [("ir_obj", o), ("agir", o, "olhar"), ("pausa", 4.0)])(_secao_aleatoria())),
    ("Sentindo o cheirinho de pão", lambda c: True,
     lambda c: [("ir_obj", "balcao_padaria"), ("agir", "balcao_padaria", "olhar"), ("pausa", 3.5)]),
    ("Conversando com a Dona Cida", lambda c: c.w.objects["caixa"].state == "livre",
     lambda c: [("ir_obj", "caixa"), ("agir", "caixa", "cumprimentar"), ("aviso", random.choice(FALAS_CIDA)),
                ("pausa", 3.0)]),
]


class Corpo:
    def __init__(self, world, steve, mundos=None):
        self.w = world
        self.casa = world            # o mundo da casa (o atual pode ser outro, ex.: o mercado)
        self.mundos = mundos or {"casa": world}     # todos os cenários: casa, cozinha, mercado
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
        self.historia = None         # vida/historia.py: a planta pede água (o app preenche)
        self._habito = False
        self._mapa = None
        self.chamado = None          # (descrição, passos, até quando): algo chamou a atenção dele
        self.humor = 0               # o app atualiza (animado + disco tocando = dancinha)
        self._espreguicar = False

    def chamar_atencao(self, nome, passos, validade=180.0):
        """Algo aconteceu (passarinho na janela, carta na porta): assim que estiver livre, ele vai ver.
        passos(corpo) monta o roteiro; passada a validade (s), ele deixa para lá."""
        self.chamado = (nome, passos, time.monotonic() + validade)

    @property
    def cozinha(self):
        return self.mundos.get("cozinha")

    # ------------------------------------------------------------------ estado
    @property
    def ocupado(self):
        return bool(self.passos)

    @property
    def deitado(self):
        """Na cama (a cama é um "assento" escondido: ele fica debaixo das cobertas)."""
        return self.s.mode == "sleeping" or (
            self.s.mode == "sitting" and getattr(self.s.sit_obj, "id", None) == "bed")

    def parar(self):
        self.passos, self.caminho, self.espera = [], [], 0.0
        self.descricao, self._habito = "", False

    def levantar(self):
        if self.s.mode in ("sitting", "sleeping"):
            self.s.stand_up()

    # ------------------------------------------------------------------ de um cômodo para o outro
    def _trajeto(self, origem, destino):
        """Passos para ir de um cenário a outro (sala <-> cozinha pela passagem; do mercado, pela porta da rua)."""
        if origem == destino:
            return []
        if origem == "mercado":
            return self._sair_do_mercado() + self._trajeto("casa", destino)
        if origem == "casa" and destino == "cozinha" and self.cozinha:
            antes, vao = PASSAGEM_SALA
            return [("ir", antes), ("ir", vao), ("cena", "cozinha"), ("ir", PASSAGEM_COZINHA[0]),
                    ("luz_cozinha", True)]
        if origem == "cozinha":
            antes, vao = PASSAGEM_COZINHA
            passos = [("luz_cozinha", False), ("ir", antes), ("ir", vao), ("cena", "casa"),
                      ("ir", PASSAGEM_SALA[0])]
            return passos + self._trajeto("casa", destino)
        return []

    def _sair_do_mercado(self):
        return [("descricao", "Voltando para casa"),
                ("auto", "porta_mercado", "open"), ("aguardar_obj", "porta_mercado"),
                ("ir", (128, 204)), ("cena", "casa"),
                ("ir", (128, 184)), ("agir", "door_south", "close")]

    # ------------------------------------------------------------------ roteiros
    def iniciar_atividade(self, tipo, ao_chegar=None):
        """Monta e começa o roteiro de uma atividade do cérebro."""
        self.parar()
        self._espreguicar = self.deitado                    # acabou de acordar: espreguiça antes de tudo
        self.levantar()
        self._largar_prato()
        self.descricao = "Indo " + NOMES_ATIVIDADE.get(tipo, tipo)
        if tipo == "cozinhar" and self.cozinha:
            passos = []
            if self.cena != "cozinha":                # saindo da sala: apaga a luz e o computador antes
                passos += self._trajeto(self.cena, "casa") + self._preparar_ambiente(tipo)
                passos += self._trajeto("casa", "cozinha")
            passos += [("descricao", "Pegando os ingredientes"), *_pegar_na_geladeira(1.2), ("ir_obj", "bancada"),
                       ("agir", "bancada", "cozinhar"), ("sinal", ao_chegar, FAZENDO[tipo])]
            self.passos = passos
            return
        passos = self._trajeto(self.cena, "casa")
        if tipo == "ir_ao_mercado":
            self.passos = passos + self._ir_ao_mercado(ao_chegar)
            return
        passos += self._preparar_ambiente(tipo)

        if tipo in ("pesquisar", "procurar_livro", "procurar_musica"):
            passos += [("ir_obj", "desk_computer")]
            if self.casa.objects["desk_computer"].state != "on":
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

        elif tipo == "dormir":            # escreve o diário na escrivaninha, boceja e deita
            passos += [("ir_obj", "desk_computer"), ("sentar", "desk_computer", "paint_up"),
                       ("descricao", "Escrevendo no diário"), ("pausa", 5.0), ("levantar",),
                       ("descricao", "Indo deitar"), ("ir_obj", "bed"), ("animar", "yawn", 1.6),
                       ("agir", "bed", "sleep")]

        else:  # refletir e qualquer outra coisa
            if self.casa.objects["record_player"].state == "off":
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
        saindo = ("descansar", "dormir", "ir_ao_mercado", "cozinhar")    # saindo da sala: apaga a luz
        quer_luz = noite and tipo not in saindo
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

    # ------------------------------------------------------------------ cozinha
    def servir_refeicao(self, receita, ao_terminar=None):
        """O cérebro escolheu a receita: apaga o fogo, leva o prato à mesa, come e lava a louça.
        ao_terminar é chamado no fim (a mente espera por isso para decidir de novo)."""
        indo = any(p[0] == "cena" and p[1] == "cozinha" for p in self.passos)
        if not self.cozinha or (self.cena != "cozinha" and not indo):
            if ao_terminar:
                ao_terminar()
            return
        # "servir" só funciona com o fogo aceso: sem ele o passo não faz nada
        if not receita:                               # despensa vazia: só apaga o fogo
            passos = [("ir_obj", "bancada"), ("agir", "bancada", "servir"),
                      ("aviso", "A despensa está vazia..."), ("pausa", 1.0), ("sinal", ao_terminar, "")]
        else:
            tipo = receita.get("tipo") if receita.get("tipo") in QUADRO_PRATO else "prato"
            nome = receita.get("nome", "a comida")
            passos = [("descricao", f"Terminando: {nome}"), ("ir_obj", "bancada"), ("agir", "bancada", "servir"),
                      ("aviso", f"{nome} está pronto!"), ("carregar", tipo),
                      ("descricao", f"Levando {nome.lower()} para a mesa"),
                      *_comer_na_mesa(tipo, f"Comendo {nome.lower()}", 10.0), ("sinal", ao_terminar, "")]
        if indo:                                      # ainda a caminho do fogão: come depois de chegar
            self.passos += passos
        else:
            self.parar()
            self.levantar()
            self.passos = passos

    def _largar_prato(self):
        """Interrompido no meio da refeição: o prato some das mãos, a mesa é tirada e o fogo apagado."""
        self.s.prato = None
        if not self.cozinha:
            return
        obj = self.cozinha.objects
        if obj["mesa_prato"].state != "nada":
            obj["mesa_prato"].state = "nada"
        for oid, livre in (("bancada", "livre"), ("geladeira", "fechada")):
            if obj[oid].state != livre:
                obj[oid].anim, obj[oid].state = None, livre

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
        passos += self._voltar_do_mercado(ao_terminar)
        if indo:                         # ainda chegando: as compras ficam para depois da chegada
            self.passos += passos
        else:
            self.parar()                 # interrompe o passeio pelos corredores
            self.levantar()
            self.passos = passos

    def _voltar_do_mercado(self, ao_terminar=None):
        """Volta para casa e leva a sacolinha até a cozinha: guarda tudo na geladeira."""
        passos = self._sair_do_mercado()
        if self.cozinha:
            passos += [("descricao", "Levando as compras para a cozinha"), *self._trajeto("casa", "cozinha"),
                       ("descricao", "Guardando as compras"), ("ir_obj", "geladeira"),
                       ("agir", "geladeira", "abrir"), ("pausa", 0.6), ("guardar",), ("pausa", 1.0),
                       ("agir", "geladeira", "fechar")]
        else:
            passos += [("guardar",)]
        passos.append(("sinal", ao_terminar, ""))
        return passos

    def mudar_mundo(self, world, nome):
        """Chamado pelo app no meio da transição: o Steve passa a viver em outro cenário."""
        origem = self.cena
        self.w, self.cena = world, nome
        self.s.w = world
        self._mapa, self.caminho = None, []
        self._esperando_cena = False
        sp = world.scene["spawn"]
        x, y, direcao, porta = ENTRADAS.get((nome, origem), (sp["x"], sp["y"], sp.get("facing", "down"), None))
        self.s.x, self.s.y, self.s.facing, self.s.mode = float(x), float(y), direcao, "free"
        self.s._set("idle_" + direcao)
        porta = world.objects.get(porta) if porta else None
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
        if self._espreguicar and self.s.mode == "free":
            self._espreguicar = False
            self.passos.insert(0, ("animar", "stretch", 1.6))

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
        elif tipo == "animar":                # gesto parado: bocejar, espreguiçar, dançar
            self.passos.pop(0)
            self.s.gesticular(passo[1], passo[2])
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
        elif tipo == "carregar":              # o prato nas mãos (None = larga)
            self.passos.pop(0)
            self.s.prato = QUADRO_PRATO.get(passo[1]) if passo[1] else None
        elif tipo == "luz_cozinha":          # entrando à noite: acende; saindo: apaga (decidido na hora)
            self.passos.pop(0)
            luz = self.w.objects.get("interruptor_cozinha")
            if luz:
                quer = passo[1] and self.w.sky_kind() == "noite"
                if (luz.state == "on") != quer:
                    self.passos[:0] = [("ir_obj", luz.id), ("agir", luz.id, "turn_on" if quer else "turn_off")]
        elif tipo == "guardar":
            self.passos.pop(0)
            if self.s.sacola:
                self.w.say("Compras guardadas na geladeira")
                self.w.effects.append({"anim": "fx_interact", "x": self.s.x - 8, "y": self.s.y - 40, "t": 0.0})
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
        bancada = self.w.objects.get("bancada")
        if bancada and bancada.state == "cozinhando":    # fogo aceso: não sai de perto do fogão
            if self.ocioso > 2.5:
                self.ocioso = 0.0
                self.passos = [("ir_obj", "bancada"), ("gesto", "up"), ("descricao", random.choice(MEXENDO))]
            return (0, 0)
        if self.chamado and self.cena == "casa" and self.ocioso > 0.5:     # algo chamou a atenção: vai ver
            nome, passos, ate = self.chamado
            self.chamado = None
            if time.monotonic() < ate:
                self.ocioso = 0.0
                self.descricao, self._habito = nome, True
                self.passos = passos(self)
                return (0, 0)
        no_mercado = self.cena == "mercado"
        if self.ocioso > (4.0 if no_mercado else 7.0):
            self.ocioso = 0.0
            habitos = {"mercado": HABITOS_MERCADO, "cozinha": HABITOS_COZINHA}.get(self.cena, HABITOS)
            opcoes = [h for h in habitos if h[1](self)]
            urgente = [h for h in opcoes if h[0] == "Regando a planta"]     # planta com sede vem primeiro
            if urgente and random.random() < 0.8:
                opcoes = urgente
            if opcoes and random.random() < (0.7 if no_mercado else 0.55):
                nome, _, passos = random.choice(opcoes)
                self.descricao, self._habito = nome, True
                self.passos = passos(self)
                return (0, 0)
            livres = self._celulas_livres()
            if livres:
                gx, gy = random.choice(livres)
                self.caminho = self.rota((self.s.x, self.s.y), (gx * GRADE, gy * GRADE)) or []
                self.descricao = PASSEIOS[self.cena] if self.caminho else ""
        elif not self.caminho and self.descricao in PASSEIOS.values():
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
        """Onde dá para passear: fora dos vãos das portas nas paredes laterais."""
        return [c for c in self._grade() if 16 <= c[0] * GRADE <= 236]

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
