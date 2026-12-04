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

        ciclo = 1
        while not self.encerrar.is_set():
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
            self._avisar("resultado", decisao=decisao, saida=saida, ciclo=ciclo)

            ciclo += 1
            # depois de dormir ele fica na cama: à noite até amanhecer (ESPAÇO acorda antes)
            if decisao["tipo"] == "dormir":
                interrompido = self._esperar(self.intervalo * 3)
                continuar = getattr(self.cerebro, "continuar_dormindo", lambda: False)
                while not interrompido and continuar():
                    interrompido = self._esperar(5)
            else:
                self._esperar(self.intervalo)

    @staticmethod
    def _explicar(erro):
        nome = type(erro).__name__
        if "ConnectionError" in nome or "Connection refused" in str(erro):
            return "Não consegui falar com o Ollama. Ele está rodando? (ollama serve)"
        return f"{nome}: {erro}"
