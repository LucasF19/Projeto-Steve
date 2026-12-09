"""Necessidades do Steve: o que o corpo e a mente dele estão pedindo agora.

Cada necessidade vai de 0 a 100 (100 = precisando MUITO), exceto energia,
que é o contrário (100 = descansado). Elas mudam com o tempo e com cada
atividade, e decidem quais atividades fazem sentido oferecer ao cérebro:
cansado ele não pesquisa, depois de muito aprender ele quer refletir, etc.

O estado fica salvo em dados/necessidades.json (sobrevive entre execuções).
"""
import json
import random
import re
import time
from datetime import datetime

from .config import PASTA_DADOS
from .mercado import aberto as mercado_aberto, quantidade_na_despensa

ARQUIVO = PASTA_DADOS / "necessidades.json"

NOMES = {
    "energia": "Energia",
    "fome": "Fome",
    "curiosidade": "Curiosidade",
    "criatividade": "Criatividade",
    "reflexao": "Reflexão",
    "novidade": "Vontade de variar",
}

# Variação por hora acordado (energia cai, vontades crescem)
POR_HORA = {"energia": -5, "fome": 7, "curiosidade": 6, "criatividade": 5, "reflexao": 3, "novidade": 3}

# Efeito de cada atividade
EFEITOS = {
    "pesquisar":         {"energia": -12, "curiosidade": -35, "reflexao": 18, "criatividade": 5},
    "ler":               {"energia": -8,  "curiosidade": -22, "reflexao": 12, "criatividade": 8},
    "procurar_livro":    {"energia": -6,  "curiosidade": -15, "reflexao": 4},
    "procurar_musica":   {"energia": -5,  "criatividade": -12, "novidade": -15, "reflexao": -6},
    "desenhar":          {"energia": -10, "criatividade": -45, "curiosidade": 6, "reflexao": 4},
    "refletir":          {"energia": -4,  "reflexao": -40, "criatividade": 10, "curiosidade": 8},
    "revisitar_memoria": {"energia": -4,  "reflexao": -25, "curiosidade": 6},
    "descansar":         {"energia": 28,  "reflexao": -12, "criatividade": 4},
    "dormir":            {"energia": 100, "curiosidade": 25, "criatividade": 18, "reflexao": -30, "novidade": -40},
    "ir_ao_mercado":     {"energia": -10, "novidade": -40, "curiosidade": -6, "reflexao": 8, "criatividade": 6, "fome": 4},
    "cozinhar":          {"fome": -80, "energia": 8, "criatividade": -18, "novidade": -12, "reflexao": -4},
}

# cada atividade (fora cozinhar e dormir) dá um pouco de fome
FOME_POR_ATIVIDADE = 4
MIN_FOME = 30                # abaixo disso cozinhar não é oferecido

# Assuntos para despertar curiosidades novas (sorteados a cada decisão e nos sonhos)
TERRITORIOS = [
    "oceanos profundos", "insetos", "astronomia", "vulcões", "história antiga", "mitologia",
    "música", "instrumentos musicais", "culinária", "fungos e cogumelos", "aves", "matemática",
    "arquitetura", "invenções curiosas", "línguas e palavras", "sonhos e o sono", "plantas",
    "geografia de lugares distantes", "dinossauros", "esportes", "cores e pigmentos", "o corpo humano",
    "clima e tempestades", "jogos e brincadeiras", "cinema e animação", "robôs", "rios e lagos",
    "desertos", "polos e gelo", "pequenos objetos do dia a dia", "pintura", "poesia", "física do cotidiano",
    "animais noturnos", "cavernas", "ilusões de ótica", "tecidos e roupas", "festas e tradições do mundo",
    "abelhas", "relógios e o tempo", "mapas antigos", "o som", "patos e outras aves aquáticas",
]

PALAVRAS_VAZIAS = set("""
a o as os um uma uns umas de da do das dos e é em no na nos nas para por com como que qual quais quem
se ao aos à às ou mais menos muito pouco sobre entre sua seu suas seus isso essa esse esta este há
ser são foi tem têm pode podem porque quando onde já não sim também ainda mesmo cada outro outra
""".split())


def palavras_chave(texto):
    return {p for p in re.findall(r"[a-zà-ú]{4,}", (texto or "").lower()) if p not in PALAVRAS_VAZIAS}


class Necessidades:
    def __init__(self, arquivo=ARQUIVO, persistir=True):
        self.arquivo = arquivo
        self.persistir = persistir
        self.valores = {"energia": 80.0, "fome": 35.0, "curiosidade": 55.0, "criatividade": 45.0, "reflexao": 35.0,
                        "novidade": 30.0}
        self.historico = []          # últimas atividades [{"tipo", "consulta", "quando"}]
        self.atualizado = time.time()
        self.hora = None             # função que devolve a hora do mundo (0..24); None = relógio real
        self.dormindo = False
        self._carregar()

    # ------------------------------------------------------------------ persistência
    def _carregar(self):
        if not (self.persistir and self.arquivo.exists()):
            return
        try:
            d = json.loads(self.arquivo.read_text(encoding="utf-8"))
            self.valores.update({k: float(v) for k, v in d.get("valores", {}).items() if k in self.valores})
            self.historico = d.get("historico", [])[-12:]
            self.atualizado = float(d.get("atualizado", time.time()))
        except (ValueError, OSError):
            pass

    def salvar(self):
        if not self.persistir:
            return
        try:
            self.arquivo.parent.mkdir(parents=True, exist_ok=True)
            self.arquivo.write_text(json.dumps({"valores": self.valores, "historico": self.historico[-12:],
                                                "atualizado": self.atualizado}, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
        except OSError:
            pass

    # ------------------------------------------------------------------ tempo
    def hora_atual(self):
        if self.hora:
            try:
                return float(self.hora()) % 24
            except Exception:
                pass
        agora = datetime.now()
        return agora.hour + agora.minute / 60

    def hora_de_comer(self):
        """Café da manhã, almoço, lanche da tarde e jantar."""
        h = self.hora_atual()
        return 7 <= h < 9 or 11.5 <= h < 14 or 15.5 <= h < 17 or 18.5 <= h < 21

    def e_noite(self):
        h = self.hora_atual()
        return h >= 22 or h < 6

    def continuar_dormindo(self):
        """Depois de ir dormir: à noite ele dorme até amanhecer; um cochilo de dia acaba logo."""
        return self.dormindo and self.e_noite()

    def passar_tempo(self):
        """Aplica a variação natural desde a última atualização (máx. 12 h de uma vez)."""
        agora = time.time()
        horas = min(12.0, max(0.0, (agora - self.atualizado) / 3600))
        self.atualizado = agora
        for k, v in POR_HORA.items():
            if self.dormindo and k == "energia":
                v = 10                       # dormindo, a energia volta em vez de cair
            if self.dormindo and k == "fome":
                v = 2                        # dormindo, a fome cresce bem devagar
            self._somar(k, v * horas * (0.5 if self.dormindo and k != "energia" else 1))

    def _somar(self, k, v):
        self.valores[k] = max(0.0, min(100.0, self.valores[k] + v))

    # ------------------------------------------------------------------ atividades
    def beliscou(self, quanto=12):
        """Comeu alguma coisinha da despensa (sem cozinhar)."""
        self._somar("fome", -quanto)
        self.salvar()

    def tipos_recentes(self, n=4):
        return [h["tipo"] for h in self.historico[-n:]]

    def registrar(self, tipo, consulta=""):
        """Aplica o efeito da atividade e o efeito de variar (ou repetir)."""
        self.passar_tempo()
        self.dormindo = tipo == "dormir"
        for k, v in EFEITOS.get(tipo, {}).items():
            self._somar(k, v)
        if tipo not in ("cozinhar", "dormir"):
            self._somar("fome", FOME_POR_ATIVIDADE)
        recentes = self.tipos_recentes(3)
        repeticoes = recentes.count(tipo)
        mesmo_assunto = bool(consulta) and any(
            len(palavras_chave(consulta) & palavras_chave(h.get("consulta", ""))) >= 2 for h in self.historico[-5:])
        if tipo != "dormir":
            self._somar("novidade", 14 * repeticoes + (12 if mesmo_assunto else 0) - (18 if repeticoes == 0 else 0))
        self.historico.append({"tipo": tipo, "consulta": consulta or "", "quando": datetime.now().isoformat(timespec="minutes")})
        self.historico = self.historico[-12:]
        if tipo == "dormir":                   # cabeça fresca: assuntos saturados são esquecidos
            for h in self.historico:
                h["consulta"] = ""
        self.salvar()

    # ------------------------------------------------------------------ escolha
    def pontuar(self, livros_pendentes=0, bonus=None):
        """Quanto cada atividade faz sentido agora (maior = mais vontade).
        bonus: peso extra por atividade (o projeto e o humor do Steve, ver interior.py)."""
        v = self.valores
        cansaco = 100 - v["energia"]
        noite = self.e_noite()
        recentes = self.tipos_recentes(4)
        p = {
            "dormir": cansaco * 1.3 + (70 if noite else -25),
            "descansar": cansaco * 0.75 - (25 if v["energia"] > 75 else 0),
            "pesquisar": v["curiosidade"] * 1.0 - 10,
            "ler": v["curiosidade"] * 0.65 + v["reflexao"] * 0.25 + (22 if livros_pendentes else 0),
            "procurar_livro": v["curiosidade"] * 0.7 + (30 if not livros_pendentes else -35),
            "procurar_musica": v["criatividade"] * 0.45 + v["novidade"] * 0.45 + v["reflexao"] * 0.2,
            "desenhar": v["criatividade"] * 1.05,
            "refletir": v["reflexao"] * 1.0 + 5,
            "revisitar_memoria": v["reflexao"] * 0.6 + v["novidade"] * 0.15,
            # sair de casa: quando está entediado da rotina e com energia para andar
            "ir_ao_mercado": v["novidade"] * 0.7 + min(v["energia"], 70) * 0.15 - 12,
            # comer: a fome manda, e a hora das refeições ajuda
            "cozinhar": v["fome"] * 1.25 - 15 + (18 if self.hora_de_comer() else 0),
        }
        for tipo in p:                          # repetir cansa; variar anima
            n = recentes.count(tipo)
            p[tipo] -= n * (12 + v["novidade"] * 0.35)
            if n == 0:
                p[tipo] += v["novidade"] * 0.3
        for tipo, extra in (bonus or {}).items():
            if tipo in p:
                p[tipo] += extra
        return p

    def acoes_possiveis(self, disponiveis, quantidade=3, livros_pendentes=0, bonus=None):
        """As atividades que serão oferecidas ao cérebro, das mais desejadas para as menos."""
        self.passar_tempo()
        p = {k: s + random.uniform(0, 8) for k, s in self.pontuar(livros_pendentes, bonus).items() if k in disponiveis}
        v = self.valores
        if v["energia"] < 18:                                   # exausto: só descansar
            return [k for k in ("dormir", "descansar") if k in p]
        if self.tipos_recentes(2) == ["pesquisar", "pesquisar"]:
            p.pop("pesquisar", None)                            # duas seguidas já bastam
        if "procurar_livro" in self.tipos_recentes(2):
            p.pop("procurar_livro", None)                       # acabou de trazer um livro: hora de ler
        if "procurar_musica" in self.tipos_recentes(3):
            p.pop("procurar_musica", None)                      # uma música nova de cada vez
        if "ir_ao_mercado" in self.tipos_recentes(6) or not mercado_aberto(self.hora_atual()) or v["energia"] < 30:
            p.pop("ir_ao_mercado", None)                        # mercado fechado, cansado ou acabou de ir
        if "cozinhar" in self.tipos_recentes(2) or v["fome"] < MIN_FOME or not quantidade_na_despensa():
            p.pop("cozinhar", None)                             # sem fome, nada em casa ou acabou de comer
        if self.e_noite():
            if v["energia"] > 90:
                p.pop("dormir", None)                           # acabou de acordar
        elif v["energia"] > 30:
            p.pop("dormir", None)                               # de dia, só se estiver exausto
        ordem = sorted(p, key=p.get, reverse=True)
        return ordem[:quantidade]

    # ------------------------------------------------------------------ texto para o cérebro
    def descrever(self):
        v = self.valores

        def nivel(x, alto, medio, baixo):
            return alto if x >= 66 else medio if x >= 33 else baixo
        linhas = [
            "- Energia: " + nivel(v["energia"], "você está disposto.", "você está um pouco cansado.",
                                  "você está muito cansado e precisa dormir ou descansar."),
            "- Curiosidade: " + nivel(v["curiosidade"], "uma vontade forte de aprender algo.",
                                      "alguma vontade de aprender.", "você já aprendeu bastante por agora."),
            "- Fome: " + nivel(v["fome"], "você está com muita fome, a barriga está roncando.",
                               "você está com um pouco de fome.", "você está satisfeito."),
            "- Criatividade: " + nivel(v["criatividade"], "vontade forte de criar algo com as mãos.",
                                       "alguma vontade de criar.", "pouca vontade de criar agora."),
            "- Reflexão: " + nivel(v["reflexao"], "muita coisa na cabeça para organizar e pensar com calma.",
                                   "algumas ideias para digerir.", "a mente está tranquila."),
            "- Vontade de variar: " + nivel(v["novidade"], "você está entediado de repetir as mesmas coisas.",
                                            "um pouco de vontade de fazer algo diferente.", "satisfeito com a rotina."),
        ]
        return "\n    ".join(linhas)

    def assuntos_saturados(self):
        """Palavras que aparecem em 2+ das últimas consultas: o Steve já explorou bastante."""
        cont = {}
        for h in self.historico[-6:]:
            for p in palavras_chave(h.get("consulta", "")):
                cont[p] = cont.get(p, 0) + 1
        return sorted((p for p, n in cont.items() if n >= 2), key=lambda p: -cont[p])[:6]

    def resumo(self):
        """Para a interface: {chave: (nome, valor 0..100, 'bom' True/False)}."""
        out = {}
        for k, nome in NOMES.items():
            x = self.valores[k]
            out[k] = (nome, x, x >= 35 if k == "energia" else x < 66)
        return out


def sementes(n=3, evitar=()):
    """Territórios sorteados para provocar curiosidades novas."""
    opcoes = [t for t in TERRITORIOS if not any(e in t for e in evitar)]
    return random.sample(opcoes, min(n, len(opcoes)))
