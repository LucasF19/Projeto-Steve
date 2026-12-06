"""A mente do Steve rodando em segundo plano.

As chamadas ao Ollama podem levar de segundos a minutos. Para a casa
continuar animada nesse meio tempo, o ciclo de decisões roda nesta thread
e conversa com o loop do Pygame por uma fila de eventos:

    decidindo -> decidiu -> (corpo chega ao lugar) -> executando -> resultado
"""
import queue
import threading
import time
import traceback


class Mente(threading.Thread):
    def __init__(self, cerebro, percepcao=None, intervalo=20.0, espera_chegada=40.0):
        """cerebro: objeto com preparar(), decidir(contexto_mundo) e executar_decisao(decisao)
        percepcao: função que descreve o mundo agora (texto para o prompt)
        intervalo: segundos entre o fim de uma atividade e a próxima decisão"""
        super().__init__(daemon=True, name="mente-do-steve")
        self.cerebro = cerebro
        self.percepcao = percepcao or (lambda: "")
        self.intervalo = intervalo
        self.espera_chegada = espera_chegada
        self.eventos = queue.Queue()
        self.chegou = threading.Event()
        self.agora = threading.Event()     # pula a espera e decide já
        self.encerrar = threading.Event()
        # o corpo ainda está ocupado com o resultado (ex.: fazendo as compras e voltando do mercado):
        # a próxima decisão espera por ele. O app chama corpo_livre.set() quando ele termina.
        self.corpo_livre = threading.Event()
        self.corpo_livre.set()
        self.espera_corpo = 300.0

    def _avisar(self, fase, **dados):
        self.eventos.put({"fase": fase, **dados})

    def _esperar(self, segundos):
        """Espera, mas acorda antes se pedirem para decidir agora ou encerrar.
        Devolve True se foi interrompida (ESPAÇO ou fim do programa)."""
        fim = time.monotonic() + segundos
        while time.monotonic() < fim and not self.encerrar.is_set():
            if self.agora.wait(0.2):
                self.agora.clear()
                return True
        return self.encerrar.is_set()

    def run(self):
        try:
            self.cerebro.preparar()
        except Exception as erro:
            self._avisar("erro", mensagem=f"Não consegui abrir a memória: {erro}")
            return

        self._puxar_assunto(abertura=True)       # o Lucas acabou de abrir a casa

        ciclo = 1
        while not self.encerrar.is_set():
            self._esperar_corpo()
            self._avisar("decidindo", ciclo=ciclo)
            try:
                decisao = self.cerebro.decidir(self.percepcao())
            except Exception as erro:
                self._avisar("erro", mensagem=self._explicar(erro))
                self._esperar(20)
                continue

            self.chegou.clear()
            self._avisar("decidiu", decisao=decisao, ciclo=ciclo)
            self.chegou.wait(self.espera_chegada)

            self._avisar("executando", decisao=decisao)
            try:
                saida = self.cerebro.executar_decisao(decisao)
            except Exception as erro:
                traceback.print_exc()
                saida = {"tipo": decisao["tipo"], "texto": f"Algo deu errado: {self._explicar(erro)}",
                         "fontes": [], "imagem": None}
            if decisao["tipo"] == "ir_ao_mercado":
                self.corpo_livre.clear()            # antes do aviso: o app pode terminar rápido
            self._avisar("resultado", decisao=decisao, saida=saida, ciclo=ciclo)
            self._puxar_assunto(saida=saida)        # às vezes ele quer contar o que fez

            ciclo += 1
            # depois de dormir ele fica na cama: à noite até amanhecer (ESPAÇO acorda antes)
            if decisao["tipo"] == "dormir":
                interrompido = self._esperar(self.intervalo * 3)
                continuar = getattr(self.cerebro, "continuar_dormindo", lambda: False)
                while not interrompido and continuar():
                    interrompido = self._esperar(5)
            else:
                self._esperar(self.intervalo)

    def _esperar_corpo(self):
        fim = time.monotonic() + self.espera_corpo
        while not self.corpo_livre.wait(0.3):
            if self.encerrar.is_set() or time.monotonic() > fim:
                break
        self.corpo_livre.set()

    def _puxar_assunto(self, **kw):
        """O Steve puxa conversa por conta própria, se tiver vontade (ver cerebro.iniciativa)."""
        iniciativa = getattr(self.cerebro, "iniciativa", None)
        if not iniciativa or self.encerrar.is_set():
            return
        try:
            fala = iniciativa(**kw)
        except Exception:
            traceback.print_exc()          # puxar assunto é opcional: não pode parar a vida dele
            return
        if fala:
            self._avisar("fala", texto=fala, erro=False, iniciativa=True)

    def falar(self, mensagem, contexto="", conversa_recente=""):
        """O Lucas mandou uma mensagem: o Steve responde numa thread própria,
        sem interromper o que está fazendo. A resposta chega como evento 'fala'."""
        conversar = getattr(self.cerebro, "conversar", None)
        if not conversar:
            self._avisar("fala", texto="(Este cérebro não sabe conversar.)", erro=True)
            return

        def responder():
            try:
                texto = conversar(mensagem, contexto, conversa_recente)
                self._avisar("fala", texto=texto or "...", erro=False)
            except Exception as erro:
                traceback.print_exc()
                self._avisar("fala", texto=f"Não consegui responder: {self._explicar(erro)}", erro=True)

        threading.Thread(target=responder, daemon=True, name="steve-conversando").start()

    @staticmethod
    def _explicar(erro):
        nome = type(erro).__name__
        if "ConnectionError" in nome or "Connection refused" in str(erro):
            return "Não consegui falar com o Ollama. Ele está rodando? (ollama serve)"
        if "Timeout" in nome:
            return "O Ollama ficou muito tempo sem responder. Ele está travado ou sem memória?"
        return f"{nome}: {erro}"
