import time

from brain import decidir, interpretar_pesquisa
from actions import executar_acao
from memory import criar_tabela, salvar_memoria, ultimo_id


def iniciar_steve():
    criar_tabela()

    print("=" * 40)
    print("       STEVE - MODO AUTÔNOMO")
    print("=" * 40)

    print("\nSteve está acordado.")
    
    ciclo = 1;

    while True:
        try:
            print(f"\n--- CICLO {ciclo} ---")

            decisao = decidir()

            print("\nPensamento:")
            print(decisao["pensamento"])

            print("\nDecisão:")
            print(decisao["tipo"])

            resultado = executar_acao(decisao)

            if decisao["tipo"] == "pesquisar":
                print("\nResultados encontrados:")

                if resultado:
                    resposta = interpretar_pesquisa(decisao["consulta"], resultado)

                    print("\nInvestigação de Steve:")
                    print(resposta)

                    print("\nFontes consultadas:")

                    for fonte in resultado:
                        print(f"- {fonte['titulo']}")
                        print(f"  {fonte['url']}")

                    salvar_memoria("pesquisa", resposta)

                else:
                    print("Nenhum resultado encontrado.")
                    salvar_memoria("pesquisa_vazia", decisao["consulta"])
                    
            elif decisao["tipo"] == "revisitar_memoria":
                print("\nReflexão sobre uma lembrança:")
                print(resultado)


            elif decisao["tipo"] == "ler":
                print("\nLeitura:")
                print(resultado)
                
            else:
                print("\nResultado:")
                print(resultado)

                salvar_memoria("acao", resultado)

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