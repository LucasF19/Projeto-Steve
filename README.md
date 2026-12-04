# Project Steve

Steve é um ser curioso que vive sozinho em casa e decide por conta própria
o que fazer: pesquisa na internet, lê livros, desenha, reflete, relembra e descansa.
O cérebro é um modelo local (Ollama, `qwen3:8b`); o corpo vive em uma casa em pixel art.

## Como rodar

```
pip install -r requirements.txt
ollama serve                       # e, uma vez:  ollama pull qwen3:8b
python mundo.py                    # assistir o Steve vivendo na casa
```

| Comando | O que faz |
|---|---|
| `python mundo.py` | Casa + cérebro: assistir o Steve tomando decisões sozinho |
| `python mundo.py --demo` | Mesma casa com um cérebro de demonstração (sem Ollama, não mexe na memória) |
| `python mundo.py --intervalo 60 --rapido` | Pausa maior entre atividades; dia passando em 2 minutos |
| `python autonomo.py` | Modo autônomo só no terminal |
| `python conversar.py` | Conversar com o Steve no terminal |
| `python -m casa.engine.jogar` | Você controla o Steve pelo teclado (sem cérebro) |

Teclas no `mundo.py`: **ESPAÇO** decide a próxima atividade agora · **T** acelera o tempo ·
**[ ]** muda a hora · **F1** mostra colisões e o caminho · roda do mouse rola o resultado · **ESC** sai.

## Estrutura

```
mundo.py  autonomo.py  conversar.py     pontos de entrada
steve/        o cérebro
  brain.py      prompts e chamadas ao Ollama (decidir, interpretar pesquisa/leitura, desenhar...)
  ciclo.py      um ciclo de vida: decidir() -> executar_decisao()
  actions.py    executa cada tipo de ação
  memory.py     memória em SQLite (memórias, livros, conhecimentos)
  personality.py, search.py (Tavily), reading.py, drawing.py, config.py (caminhos)
casa/         o mundo (ex-steve_world): assets, data/*.json, tools/ e docs/
  engine/       world.py (lógica), render.py (desenho Pygame), jogar.py, test_world.py
vida/         a ponte entre cérebro e casa
  mente.py      roda o cérebro numa thread (o Ollama é lento; a casa não pode travar)
  corpo.py      transforma a decisão em roteiro: caminho (A*), luz, computador, sentar, deitar
  painel.py     painel lateral e balão de pensamento
  app.py        loop principal
dados/        tudo que o Steve produz: memories.db, books/ (coloque .txt aqui), drawings/
```

## Onde cada atividade acontece

| Decisão | Na casa |
|---|---|
| pesquisar | liga o computador e senta para usar |
| desenhar | senta à mesa |
| ler | pega um livro na estante e senta para ler |
| refletir | olha pela janela direita |
| revisitar_memoria | olha pela janela esquerda |
| descansar | apaga a luz e deita no tapete |

À noite ele acende a luz do teto antes de começar e desliga o computador quando não vai usá-lo.
A hora e o estado da casa entram no prompt de decisão (`decidir(contexto_mundo)`).
