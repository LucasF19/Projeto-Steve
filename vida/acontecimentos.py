"""O mundo muda sozinho: o tempo lá fora, o dia da semana e pequenos acasos.

- Clima: cada dia tem a sua previsão (sol, nublado, chuva), sorteada a partir da data,
  então o dia de hoje é o mesmo cada vez que o app abre. A chuva aparece nas janelas e
  deixa a casa mais escura.
- Acontecimentos: de vez em quando um passarinho pousa na janela, chega uma carta por
  baixo da porta ou, à noite, a luz acaba por alguns minutos. O Steve vai ver o que foi
  e guarda na memória, então pode comentar depois.
- Dia da semana e datas: entram no que ele percebe ("hoje é sábado, dia de faxina").
"""
import random
from datetime import date, datetime, timedelta

# ------------------------------------------------------------------ clima

def previsao(dia):
    """[(hora_início, hora_fim, clima)] do dia; fora dos trechos faz sol."""
    r = random.Random(dia.toordinal() * 7919)
    sorteio = r.random()
    if sorteio < 0.3:                                   # dia com chuva
        ini = r.uniform(6, 20)
        dur = r.uniform(2, 6)
        return [(ini - 1.5, ini, "nublado"), (ini, ini + dur, "chuva"), (ini + dur, ini + dur + 1, "nublado")]
    if sorteio < 0.55:                                  # dia nublado
        ini = r.uniform(6, 16)
        return [(ini, ini + r.uniform(3, 8), "nublado")]
    return []


def clima_agora(hora, dia=None):
    dia = dia or date.today()
    for ini, fim, tipo in previsao(dia) + [(a - 24, b - 24, t) for a, b, t in previsao(dia - timedelta(days=1))]:
        if ini <= hora < fim:
            return tipo
    return "sol"


DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]
JEITO_DO_DIA = {5: "Sábado é o seu dia de dar uma arrumada na casa.",
                6: "Domingo é dia de ir com calma."}


def e_sabado():
    return date.today().weekday() == 5


def descrever_dia(clima):
    hoje = date.today()
    partes = [f"Hoje é {DIAS[hoje.weekday()]}, {hoje.day} de {MESES[hoje.month - 1]}."]
    if hoje.weekday() in JEITO_DO_DIA:
        partes.append(JEITO_DO_DIA[hoje.weekday()])
    natal = date(hoje.year, 12, 25)
    falta = (natal - hoje).days
    if falta == 0:
        partes.append("Hoje é Natal!")
    elif 0 < falta <= 20:
        partes.append(f"Faltam {falta} dias para o Natal.")
    partes.append({"chuva": "Lá fora está chovendo: um bom dia para ficar em casa.",
                   "nublado": "O céu está nublado.", "sol": ""}[clima])
    return " ".join(p for p in partes if p)


# ------------------------------------------------------------------ acontecimentos

CARTAS = [
    ("um bilhete da Dona Cida",
     "A Dona Cida deixou um bilhete: \"Chegou pão de queijo fresquinho no mercadinho!\""),
    ("um panfleto da feira", "Um panfleto avisa que no domingo tem feira na praça, com frutas e pastel."),
    ("a conta de luz", "Chegou a conta de luz. Nada de mais, só uma conta para guardar na gaveta."),
    ("um convite da biblioteca", "A biblioteca do bairro convida para um clube de leitura no sábado à tarde."),
    ("uma carta do primo Joca", "O primo Joca escreveu contando que está aprendendo a tocar violão e já sabe três músicas."),
    ("um catálogo de sementes", "Chegou um catálogo de sementes, com girassol anão, manjericão e até tomatinho."),
    ("um cartão-postal sem remetente",
     "Um cartão-postal sem remetente, com a foto de uma montanha nevada. Quem será que mandou?"),
    ("um folheto do observatório", "O observatório da cidade vai abrir numa noite desta semana para ver Saturno."),
]

INTERVALO = 5.0                 # de quanto em quanto tempo (s) sorteia
UM_A_CADA = 40 * 60             # em média, um acontecimento a cada 40 minutos de app aberto
DESCANSO = 15 * 60              # e nunca dois seguidos em menos de 15 minutos
PASSARINHO_FICA = (60, 100)
QUEDA_DURA = (150, 240)
ENVELOPE = (122, 199)           # onde a carta para, logo depois da porta
JANELAS = {"window_left": (78, 24), "window_right": (186, 24)}   # onde o passarinho pousa


class Acontecimentos:
    def __init__(self, mundos, corpo, historia, registrar=None):
        """registrar(texto): guarda o acontecimento na memória do Steve (o cérebro de demonstração não tem)."""
        self.mundos, self.casa, self.corpo = mundos, mundos["casa"], corpo
        self.historia = historia                     # guarda junto as datas (dados/casa.json)
        self.registrar = registrar or (lambda texto: None)
        self.t = 0.0
        self._proximo = INTERVALO
        self._ultimo = -DESCANSO * 0.5              # o primeiro pode vir uns 7 minutos depois de abrir
        self.passarinho = None                      # (janela, até quando)
        self.carta = None                           # índice em CARTAS enquanto ela está no chão
        self._fim_queda = None
        self.clima = None
        self.casa.desenhos_extra.update({"window_left": self._desenhar_passarinho,
                                         "window_right": self._desenhar_passarinho,
                                         "door_south": self._desenhar_carta})
        self._atualizar_clima(primeira=True)

    # ------------------------------------------------------------------ guardado em dados/casa.json
    @property
    def _dados(self):
        return self.historia.dados.setdefault("acontecimentos", {})

    def _salvar(self):
        self.historia._salvar()

    # ------------------------------------------------------------------ a cada quadro
    def update(self, dt):
        self.t += dt
        if self.passarinho and self.t >= self.passarinho[1]:
            self.passarinho = None                   # voou embora
        if self._fim_queda is not None and self.t >= self._fim_queda:
            self._fim_queda = None
            for m in self.mundos.values():
                m.sem_energia = False
            self.casa.say("A luz voltou!")
        self._proximo -= dt
        if self._proximo > 0:
            return
        self._proximo = INTERVALO
        self._atualizar_clima()
        if self.t - self._ultimo >= DESCANSO and random.random() < INTERVALO / UM_A_CADA:
            self._sortear()

    def _atualizar_clima(self, primeira=False):
        novo = clima_agora(self.casa.hour)
        if novo == self.clima:
            return
        antes, self.clima = self.clima, novo
        for m in self.mundos.values():
            m.clima = novo
        if primeira:
            return
        if novo == "chuva":
            self.casa.say("Começou a chover lá fora.")
            self.registrar("Começou a chover lá fora. Dá para ouvir os pingos na janela.")
        elif antes == "chuva":
            self.casa.say("A chuva parou.")
            self.registrar("A chuva parou.")

    def _sortear(self):
        hora = self.casa.hour
        noite = self.casa.sky_kind() == "noite"
        hoje = date.today().isoformat()
        opcoes = []
        janelas = [j for j in JANELAS if self.casa.window_open(j)]
        if not noite and self.clima != "chuva" and janelas:
            opcoes += [("passarinho", 3)]
        if 9 <= hora < 18 and self.carta is None and self._dados.get("ultima_carta") != hoje:
            opcoes += [("carta", 2)]
        ultima_queda = self._dados.get("ultima_queda")
        faz_tempo = not ultima_queda or date.today() - date.fromisoformat(ultima_queda) >= timedelta(days=3)
        if noite and 19 <= hora < 23.5 and faz_tempo:
            opcoes += [("queda", 3 if self.clima == "chuva" else 1)]
        if not opcoes:
            return
        tipo = random.choices([o[0] for o in opcoes], [o[1] for o in opcoes])[0]
        self._ultimo = self.t
        getattr(self, "_" + tipo)()

    # ------------------------------------------------------------------ cada acontecimento
    def _passarinho(self):
        janela = random.choice([j for j in JANELAS if self.casa.window_open(j)])
        self.passarinho = (janela, self.t + random.uniform(*PASSARINHO_FICA))
        self.casa.say("Um passarinho pousou na janela!")
        self.registrar("Um passarinho amarelo pousou na janela da sala e ficou um tempinho ali, bicando o peitoril.")
        self.corpo.chamar_atencao("Olhando o passarinho na janela", lambda c: [
            ("ir_obj", janela), ("agir", janela, "look_outside"), ("descricao", "Olhando o passarinho"),
            ("pausa", 5.0)])

    def _carta(self):
        lidas = self._dados.setdefault("cartas_lidas", [])
        novas = [i for i in range(len(CARTAS)) if i not in lidas] or list(range(len(CARTAS)))
        self.carta = random.choice(novas)
        self._dados["ultima_carta"] = date.today().isoformat()
        self._salvar()
        self.casa.say("Chegou uma carta por baixo da porta.")
        self.corpo.chamar_atencao("Pegando a carta", lambda c: [
            ("ir", (ENVELOPE[0] + 4, ENVELOPE[1] - 8)), ("gesto", "down"),
            ("sinal", self._ler_carta, "Lendo uma carta"), ("pausa", 5.0)], validade=600)

    def _ler_carta(self):
        if self.carta is None:
            return
        i, self.carta = self.carta, None
        nome, texto = CARTAS[i]
        lidas = self._dados.setdefault("cartas_lidas", [])
        self._dados["cartas_lidas"] = ([] if len(lidas) >= len(CARTAS) else lidas) + [i]
        self._salvar()
        self.casa.say(f"Era {nome}.")
        self.registrar(f"Chegou {nome} por baixo da porta. {texto}")

    def _queda(self):
        for m in self.mundos.values():
            m.sem_energia = True
        pc = self.casa.objects.get("desk_computer")
        if pc and pc.state == "on":
            pc.state = "off"                         # o computador desliga junto
        self._fim_queda = self.t + random.uniform(*QUEDA_DURA)
        self._dados["ultima_queda"] = date.today().isoformat()
        self._salvar()
        self.casa.say("A luz acabou!")
        self.registrar("A luz acabou de repente à noite e a casa ficou no escuro por alguns minutos.")
        self.corpo.chamar_atencao("Esperando a luz voltar", lambda c: [
            ("ir_obj", "window_left"), ("agir", "window_left", "look_outside"),
            ("descricao", "Esperando a luz voltar"), ("pausa", 6.0)])

    # ------------------------------------------------------------------ para o Steve perceber
    def descrever(self):
        partes = [descrever_dia(self.clima or "sol")]
        if self._fim_queda is not None:
            partes.append("A luz da casa acabou e tudo está no escuro.")
        if self.carta is not None:
            partes.append("Tem uma carta no chão, logo depois da porta.")
        if self.passarinho:
            partes.append("Tem um passarinho pousado na janela.")
        return " ".join(partes)

    # ------------------------------------------------------------------ desenho
    def _desenhar_passarinho(self, canvas, obj, A, steve):
        if not self.passarinho or self.passarinho[0] != obj.id or not self.casa.window_open(obj.id):
            return
        x, y = JANELAS[obj.id]
        quadro = 1 if int(self.t * 1.3) % 3 == 0 else 0          # bica de vez em quando
        canvas.blit(A.frame("objects/passarinho.png", quadro, (8, 7)), (x, y))

    def _desenhar_carta(self, canvas, obj, A, steve):
        if self.carta is not None:
            canvas.blit(A.img("objects/envelope.png"), ENVELOPE)
