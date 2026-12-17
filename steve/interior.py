"""A vida interior do Steve: humor, gostos e opiniões, o projeto do momento
e a vontade de puxar conversa.

- Humor: vai de -100 (muito para baixo) a +100 (radiante). Muda com o que
  acontece (uma pesquisa que não deu em nada frustra; terminar um desenho
  dá orgulho) e volta devagar para o neutro a cada atividade.
- Gostos e opiniões: surgem nas reflexões e nas escolhas dele. Repetir um
  gosto o fortalece; os fracos e antigos vão sendo esquecidos.
- Projeto: uma meta de vários dias ("entender os vulcões"). As atividades
  que avançam nele ganham peso nas decisões; com PASSOS_PROJETO passos ele
  conclui, e se ficar tempo demais sem avançar, desiste.
- Iniciativa: decide quando vale a pena puxar conversa.

O estado fica salvo em dados/interior.json (sobrevive entre execuções).
"""
import json
import random
import threading
import time
import unicodedata
from datetime import datetime

from .config import PASTA_DADOS
from . import pessoa
from .necessidades import palavras_chave

ARQUIVO = PASTA_DADOS / "interior.json"

PASSOS_PROJETO = 5          # passos para concluir um projeto
DESISTIR_APOS = 18          # atividades seguidas sem avançar no projeto
MAX_GOSTOS = 10
MAX_OPINIOES = 8

# Atividades que podem fazer um projeto avançar
ATIVIDADES_PROJETO = ("pesquisar", "ler", "procurar_livro", "procurar_musica", "desenhar", "refletir",
                      "revisitar_memoria")

# Acontecimentos que mexem com o humor: (variação, sentimento, motivo)
ACONTECIMENTOS = {
    "pesquisa_boa": (10, "satisfeito", "descobri algo novo numa pesquisa"),
    "pesquisa_vazia": (-16, "frustrado", "minha pesquisa não deu em nada"),
    "desenho": (14, "orgulhoso", "terminei um desenho"),
    "livro_terminado": (18, "realizado", "terminei de ler um livro"),
    "livro_novo": (8, "animado", "trouxe um livro novo para a estante"),
    "livro_nao_achado": (-10, "desapontado", "não encontrei o livro que eu queria"),
    "musica_nova": (9, "animado", "achei uma música nova para a playlist"),
    "musica_nao_achada": (-8, "desapontado", "não encontrei nenhuma música"),
    "conversa": (8, "acompanhado", "vieram conversar comigo"),
    "passeio": (10, "animado", "saí de casa e fui ao mercadinho"),
    "refeicao": (8, "satisfeito", "cozinhei e comi uma comida gostosa"),
    "despensa_vazia": (-4, "desapontado", "fui cozinhar e não tinha nada em casa"),
}

# Palavras que aparecem em quase todo projeto e não dizem nada sobre o assunto
GENERICAS = set("""
quero queria gostaria entender aprender fazer saber conhecer descobrir algo alguma algum coisa coisas
projeto serie série mais sobre muito pouco dias funcionam funciona como porque cada outros outras
explorar expressar conectar conexão melhor podem pode forma formas maneira jeito ideias ideia
""".split())


def _sem_acento(p):
    return "".join(c for c in unicodedata.normalize("NFD", p) if unicodedata.category(c) != "Mn")


def raizes(texto):
    """Começo (sem acento) das palavras importantes, para comparar assuntos:
    vulcão / vulcões -> "vulc", calmo / calmas -> "calm"."""
    return {_sem_acento(p)[:4] for p in palavras_chave(texto) if p not in GENERICAS}


def _parecidos(a, b):
    ra, rb = raizes(a), raizes(b)
    if not ra or not rb:
        return a.strip().lower() == b.strip().lower()
    return len(ra & rb) >= min(2, len(ra), len(rb))


class Interior:
    def __init__(self, arquivo=ARQUIVO, persistir=True):
        self.arquivo = arquivo
        self.persistir = persistir
        self._trava = threading.RLock()      # a mente, a conversa e a tela mexem aqui ao mesmo tempo
        self.humor = {"valor": 10.0, "rotulo": "tranquilo", "motivo": ""}
        self.gostos = []                     # [{"texto", "forca", "quando"}]
        self.opinioes = []                   # idem
        self.projeto = None                  # ver definir_projeto()
        self.concluidos = []                 # títulos dos últimos projetos concluídos
        self.ultimo_consolidado = 0          # id da última memória já resumida no diário
        self.ultima_fala = 0.0               # última vez que ele e a pessoa se falaram (time.time)
        self.atividades_desde_fala = 0
        self._carregar()

    # ------------------------------------------------------------------ persistência
    def _carregar(self):
        if not (self.persistir and self.arquivo.exists()):
            return
        try:
            d = json.loads(self.arquivo.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return
        self.humor.update(d.get("humor", {}))
        self.gostos = d.get("gostos", [])
        self.opinioes = d.get("opinioes", [])
        self.projeto = d.get("projeto")
        self.concluidos = d.get("concluidos", [])
        self.ultimo_consolidado = int(d.get("ultimo_consolidado", 0))
        self.ultima_fala = float(d.get("ultima_fala", 0.0))
        self.atividades_desde_fala = int(d.get("atividades_desde_fala", 0))

    def salvar(self):
        if not self.persistir:
            return
        with self._trava:
            dados = {"humor": self.humor, "gostos": self.gostos, "opinioes": self.opinioes,
                     "projeto": self.projeto, "concluidos": self.concluidos[-5:],
                     "ultimo_consolidado": self.ultimo_consolidado, "ultima_fala": self.ultima_fala,
                     "atividades_desde_fala": self.atividades_desde_fala}
            try:
                self.arquivo.parent.mkdir(parents=True, exist_ok=True)
                self.arquivo.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
            except OSError:
                pass

    # ------------------------------------------------------------------ humor
    def _mudar_humor(self, delta, rotulo, motivo=""):
        with self._trava:
            v = max(-100.0, min(100.0, float(self.humor["valor"]) + delta))
            self.humor = {"valor": v, "rotulo": rotulo, "motivo": motivo}

    def acontecer(self, evento):
        """Um acontecimento conhecido (ver ACONTECIMENTOS) mexe com o humor."""
        if evento in ACONTECIMENTOS:
            delta, rotulo, motivo = ACONTECIMENTOS[evento]
            self._mudar_humor(delta, rotulo, motivo)
            self.salvar()

    def sentir(self, rotulo, nota=0.0, motivo=""):
        """Um sentimento que o próprio Steve descreveu (nota de -5 a +5)."""
        rotulo = str(rotulo or "").strip().lower()[:30]
        if rotulo:
            self._mudar_humor(max(-5.0, min(5.0, float(nota))) * 6, rotulo, motivo)
            self.salvar()

    def acordar(self, sentimento="", nota=0.0):
        """Dormir acalma: o humor volta quase todo para o neutro."""
        with self._trava:
            self.humor["valor"] *= 0.3
            self.humor["motivo"] = "acabei de acordar"
            self.humor["rotulo"] = "descansado"
        if sentimento:
            self.sentir(sentimento, nota, "o sonho desta noite")
        self.salvar()

    # ------------------------------------------------------------------ gostos e opiniões
    def _guardar(self, lista, texto, forca, maximo):
        texto = str(texto or "").strip().rstrip(".")
        if len(texto) < 3:
            return False
        with self._trava:
            for item in lista:
                item["forca"] *= 0.97                        # o que não se repete vai se apagando
            for item in lista:
                if _parecidos(item["texto"], texto):
                    item["forca"] += forca
                    item["texto"] = texto                    # a versão mais nova fica
                    item["quando"] = datetime.now().isoformat(timespec="minutes")
                    break
            else:
                lista.append({"texto": texto, "forca": forca, "quando": datetime.now().isoformat(timespec="minutes")})
            lista.sort(key=lambda i: -i["forca"])
            del lista[maximo:]
        self.salvar()
        return True

    def adicionar_gosto(self, texto, forca=1.0):
        return self._guardar(self.gostos, texto, forca, MAX_GOSTOS)

    def adicionar_opiniao(self, texto, forca=1.0):
        return self._guardar(self.opinioes, texto, forca, MAX_OPINIOES)

    def descrever_gostos(self):
        """Gostos e opiniões para entrar na personalidade (texto do prompt)."""
        with self._trava:
            gostos = [g["texto"] for g in self.gostos[:6]]
            opinioes = [o["texto"] for o in self.opinioes[:4]]
        partes = []
        if gostos:
            partes.append("Coisas de que você descobriu que gosta: " + "; ".join(gostos) + ".")
        if opinioes:
            partes.append("Opiniões que você formou com o tempo (podem mudar se descobrir algo novo):\n"
                          + "\n".join(f"- {o}" for o in opinioes))
        return "\n".join(partes)

    # ------------------------------------------------------------------ projeto
    def definir_projeto(self, titulo, motivo="", atividades=(), palavras=()):
        """Começa um projeto de vários dias (só se não houver outro em andamento)."""
        titulo = str(titulo or "").strip().rstrip(".")
        with self._trava:
            if not titulo or self.projeto:
                return False
            atividades = [a for a in (atividades or []) if a in ATIVIDADES_PROJETO] or ["pesquisar", "refletir"]
            palavras = [str(p) for p in (palavras or []) if isinstance(p, str)]
            chaves = sorted(raizes(titulo + " " + " ".join(palavras)))
            if not chaves:
                return False
            self.projeto = {"titulo": titulo, "motivo": str(motivo or "").strip(), "atividades": atividades,
                            "raizes": chaves, "passos": 0, "sem_progresso": 0,
                            "criado": datetime.now().isoformat(timespec="minutes"), "historico": []}
        self.salvar()
        return True

    def registrar_atividade(self, tipo, texto=""):
        """Depois de cada atividade: o humor acalma e o projeto avança (ou não).
        Devolve ("concluido" | "abandonado", projeto) quando o projeto termina."""
        evento = None
        with self._trava:
            self.humor["valor"] *= 0.8
            if abs(self.humor["valor"]) < 12:
                self.humor.update(rotulo="tranquilo", motivo="")
            if tipo != "dormir":
                self.atividades_desde_fala += 1
            p = self.projeto
            if p and tipo in ATIVIDADES_PROJETO:
                if raizes(texto) & set(p["raizes"]):
                    p["passos"] += 1
                    p["sem_progresso"] = 0
                    p["historico"] = (p["historico"] + [f"{tipo}: {' '.join(str(texto).split())[:120]}"])[-6:]
                    if p["passos"] >= PASSOS_PROJETO:
                        evento = ("concluido", p)
                else:
                    p["sem_progresso"] += 1
                    if p["sem_progresso"] >= DESISTIR_APOS:
                        evento = ("abandonado", p)
            if evento:
                self.projeto = None
                if evento[0] == "concluido":
                    self.concluidos = (self.concluidos + [p["titulo"]])[-5:]
                    self._mudar_humor(22, "realizado", f"concluí meu projeto: {p['titulo']}")
                else:
                    self._mudar_humor(-8, "desanimado", f"deixei de lado o projeto: {p['titulo']}")
        self.salvar()
        return evento

    def reagir(self, tipo, saida, consulta=""):
        """Aplica ao humor e ao projeto o que aconteceu numa atividade.
        Devolve [(tipo_de_memoria, texto)] para guardar e mostrar (projeto concluído ou deixado)."""
        texto = saida.get("texto") or ""
        if tipo == "pesquisar":
            self.acontecer("pesquisa_boa" if saida.get("fontes") else "pesquisa_vazia")
        elif tipo == "desenhar" and saida.get("imagem"):
            self.acontecer("desenho")
        elif tipo == "ler" and "terminou o livro" in texto:
            self.acontecer("livro_terminado")
        elif tipo == "procurar_livro":
            self.acontecer("livro_novo" if saida.get("fontes") else "livro_nao_achado")
        elif tipo == "procurar_musica":
            self.acontecer("musica_nova" if saida.get("musica") else "musica_nao_achada")
        elif tipo == "ir_ao_mercado":
            self.acontecer("passeio")
        elif tipo == "cozinhar":
            self.acontecer("refeicao" if saida.get("receita") else "despensa_vazia")

        evento = self.registrar_atividade(tipo, f"{consulta} {texto[:800]}")
        if not evento:
            return []
        situacao, p = evento
        if situacao == "concluido":
            return [("conquista", f"Concluí meu projeto: {p['titulo']}. Foram {p['passos']} passos até aqui.")]
        return [("projeto", f"Deixei de lado o projeto '{p['titulo']}'. Faz tempo que não avanço nele; "
                            "talvez não fosse tão importante para mim agora.")]

    def bonus_atividades(self):
        """Peso extra nas decisões: o projeto puxa para as atividades dele; o humor também influencia."""
        bonus = {}
        with self._trava:
            if self.projeto:
                for a in self.projeto["atividades"]:
                    bonus[a] = bonus.get(a, 0) + 14
            v = self.humor["valor"]
        if v <= -20:          # para baixo: procura conforto
            ajuste = {"descansar": 10, "procurar_musica": 10, "desenhar": 6, "refletir": 4, "pesquisar": -6,
                      "ir_ao_mercado": 8, "cozinhar": 8}     # tomar um ar e uma comidinha também ajudam
        elif v >= 25:         # animado: quer explorar e criar
            ajuste = {"pesquisar": 6, "desenhar": 5, "procurar_livro": 4, "ir_ao_mercado": 4}
        else:
            ajuste = {}
        for a, x in ajuste.items():
            bonus[a] = bonus.get(a, 0) + x
        return bonus

    # ------------------------------------------------------------------ texto para o cérebro
    def descrever(self):
        """Humor e projeto, para os prompts de decisão, conversa e reflexão."""
        with self._trava:
            h, p = dict(self.humor), self.projeto and dict(self.projeto)
            concluidos = list(self.concluidos)
        linhas = ["- Humor: " + h["rotulo"] + (f" ({h['motivo']})" if h.get("motivo") else "") + "."]
        if p:
            linhas.append(f"- Seu projeto destes dias: \"{p['titulo']}\""
                          + (f" ({p['motivo']})" if p.get("motivo") else "")
                          + f". Você já deu {p['passos']} de {PASSOS_PROJETO} passos nele."
                          + f" Atividades que o fazem avançar: {', '.join(p['atividades'])}.")
            if p["historico"]:
                linhas.append("  O que você já fez por ele: " + " | ".join(p["historico"][-3:]))
        if concluidos:
            linhas.append("- Projetos que você já concluiu: " + "; ".join(concluidos[-3:]) + ".")
        return "\n    ".join(linhas)

    def tem_projeto(self):
        return self.projeto is not None

    # ------------------------------------------------------------------ conversa e iniciativa
    def conversou(self):
        """A pessoa falou com o Steve."""
        with self._trava:
            self.ultima_fala = time.time()
            self.atividades_desde_fala = 0
        self.acontecer("conversa")

    def falou_por_conta(self):
        with self._trava:
            self.ultima_fala = time.time()
            self.atividades_desde_fala = 0
        self.salvar()

    def quer_puxar_assunto(self, saida=None, abertura=False):
        """Devolve o motivo para puxar conversa agora, ou None."""
        with self._trava:
            silencio_h = (time.time() - self.ultima_fala) / 3600 if self.ultima_fala else 99.0
            desde = self.atividades_desde_fala
        if abertura:                               # o programa acabou de abrir
            return f"{pessoa.como_chamar()} acabou de chegar para te ver" if silencio_h >= 1 else None
        if saida and saida.get("combinado"):       # cumpriu uma promessa: quer contar, sem esperar
            return (f"você fez o que tinha combinado com {pessoa.como_chamar()} ({saida['combinado']}) "
                    "e quer contar como foi, lembrando que foi ideia da conversa de vocês")
        if not saida or saida.get("tipo") == "dormir" or desde < 3:
            return None
        tipo, texto = saida.get("tipo"), saida.get("texto") or ""
        if saida.get("projeto_evento"):
            novidade = "aconteceu algo importante com o seu projeto e você quer contar"
        elif tipo == "pesquisar" and saida.get("fontes"):
            novidade = "você acabou de descobrir algo numa pesquisa e quer compartilhar"
        elif tipo == "desenhar" and saida.get("imagem"):
            novidade = "você acabou de terminar um desenho e quer mostrar"
        elif tipo == "ler" and "terminou o livro" in texto:
            novidade = "você acabou de terminar um livro"
        elif tipo == "procurar_musica" and saida.get("musica"):
            novidade = "você achou uma música nova e quer indicar"
        elif tipo == "procurar_livro" and saida.get("fontes"):
            novidade = "você trouxe um livro novo para a estante"
        elif tipo == "ir_ao_mercado" and saida.get("compras"):
            novidade = "você acabou de voltar do mercadinho e quer contar o que comprou"
        elif tipo == "cozinhar" and saida.get("receita"):
            novidade = f"você acabou de cozinhar {saida['receita']['nome']} e quer contar como ficou"
        else:
            novidade = None
        if novidade and (saida.get("projeto_evento") or random.random() < 0.45):
            return novidade
        if silencio_h >= 2 and desde >= 6 and random.random() < 0.35:
            return "faz tempo que vocês não conversam e você sente falta de alguém para trocar ideias"
        return None

    # ------------------------------------------------------------------ diário
    def marcar_consolidado(self, ultimo_id):
        with self._trava:
            self.ultimo_consolidado = max(self.ultimo_consolidado, int(ultimo_id))
        self.salvar()

    # ------------------------------------------------------------------ interface
    def resumo(self):
        """Para o painel: {"humor": (rótulo, valor, motivo), "projeto": {...} | None, "gostos", "opinioes"}."""
        with self._trava:
            p = self.projeto
            return {
                "humor": (self.humor["rotulo"], float(self.humor["valor"]), self.humor.get("motivo", "")),
                "projeto": {"titulo": p["titulo"], "motivo": p.get("motivo", ""), "passos": p["passos"],
                            "total": PASSOS_PROJETO} if p else None,
                "gostos": [g["texto"] for g in self.gostos[:5]],
                "opinioes": [o["texto"] for o in self.opinioes[:2]],
            }


_ATUAL = None
_TRAVA_ATUAL = threading.Lock()


def atual():
    """A vida interior do Steve de verdade (carregada do disco na primeira vez)."""
    global _ATUAL
    with _TRAVA_ATUAL:
        if _ATUAL is None:
            _ATUAL = Interior()
        return _ATUAL
