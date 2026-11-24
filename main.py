import requests

from brain import pensar
from memory import criar_tabela

criar_tabela()

print("=" * 40)
print("       PROJECT STEVE")
print("=" * 40)

print("\nSteve está acordado!")
print("Digite 'sair' para encerrar.\n")

while True:

    mensagem = input("Você: ")

    if mensagem.lower() == "sair":
        print("\nSteve: Até a próxima!")
        break

    try:
        resposta = pensar(mensagem)

        print(f"\nSteve: {resposta}\n")

    except requests.exceptions.ConnectionError:
        print("Não consegui conectar ao Ollama.")

    except Exception as erro:
        print(f"Ocorreu um erro: {erro}")
