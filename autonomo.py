"""Steve no modo autônomo, só no terminal (sem o mundo visual).

Executar:  python autonomo.py        (Ctrl+C para encerrar)
Para assistir o Steve na casa, use:  python mundo.py
"""
import time

from steve.ciclo import preparar, decidir, executar_decisao


def iniciar_steve():
    preparar()

    print("=" * 40)
    print("       STEVE - MODO AUTÔNOMO")
    print("=" * 40)

    print("\nSteve está acordado.")

    ciclo = 1

    while True:
        try:
            print(f"\n--- CICLO {ciclo} ---")

            print("\nSteve está decidindo o que fazer.")

            decisao = decidir()

            print("\nPensamento:")
            print(decisao["pensamento"])

            print("\nDecisão:")
            print(decisao["tipo"])

            saida = executar_decisao(decisao)

            titulos = {
                "pesquisar": "Investigação de Steve:",
                "revisitar_memoria": "Reflexão sobre uma lembrança:",
                "ler": "Leitura:",
                "dormir": "Sonho:",
                "refletir": "Reflexão:",
                "descansar": "Enquanto descansava:",
                "procurar_livro": "Livro novo na estante:",
                "procurar_musica": "Música nova na playlist:",
            }
            print("\n" + titulos.get(saida["tipo"], "Resultado:"))
            print(saida["texto"])

            if saida.get("curiosidades"):
                print("\nCuriosidades que o sonho deixou:")
                for pergunta in saida["curiosidades"]:
                    print(f"- {pergunta}")

            if saida.get("necessidades"):
                print("\nComo Steve está:", ", ".join(
                    f"{nome} {valor:.0f}%" for nome, valor, _ in saida["necessidades"].values()))

            if saida["fontes"]:
                print("\nFontes consultadas:")
                for fonte in saida["fontes"]:
                    print(f"- {fonte['titulo']}")
                    print(f"  {fonte['url']}")

            ciclo += 1
            time.sleep(10)

        except KeyboardInterrupt:
            print("\nSteve está descansando.")
            break

        except Exception as erro:
            print(f"\nErro: {erro}")
            time.sleep(10)


if __name__ == "__main__":
    iniciar_steve()
