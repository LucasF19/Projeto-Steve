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

Teclas no `mundo.py`: **ESPAÇO** decide a próxima atividade agora · **ENTER** (ou a aba **Conversa**) abre a conversa: digite e aperte Enter para falar com o Steve, **Esc** volta · **T** acelera o tempo ·
**[ ]** muda a hora · **F1** mostra colisões e o caminho · **F2** alterna o painel entre claro e escuro (fica salvo; o padrão é o claro) · roda do mouse rola o resultado · **ESC** abre o menu de pausa.

Para ver outro lugar, use os **ícones embaixo do relógio**, por cima da cena: **Sala**, **Cozinha** e
**Mercadinho**. A bolinha verde marca onde o Steve está; clicar no ícone dele volta a acompanhá-lo, e clicar
em outro mostra aquele lugar sem ele (passe o mouse para ver o nome e, no mercadinho, o horário).

A janela não tem barra de título nem botões de minimizar/maximizar/fechar: para minimizar ou sair, abra o
menu com **ESC** (opções: Continuar, trocar o tema do painel, Minimizar, Fechar o Steve). **Alt+F4** também fecha.

## Estrutura

```
mundo.py  autonomo.py  conversar.py     pontos de entrada
steve/        o cérebro
  brain.py      prompts e chamadas ao Ollama (decidir, interpretar pesquisa/leitura, desenhar...)
  ciclo.py      um ciclo de vida: decidir() -> executar_decisao()
  actions.py    executa cada tipo de ação
  memory.py     memória em SQLite (memórias, livros, conhecimentos)
  interior.py   humor, gostos e opiniões, projeto do momento e vontade de puxar conversa
  mercado.py    catálogo do mercadinho (produtos, seções, preços) e a despensa do Steve
  cozinha.py    receitas com o que tem na despensa e o livro de receitas (dados/receitas.json)
  musicas.py    busca músicas (API pública do iTunes, sem chave) e guarda a playlist
  personality.py, search.py (Tavily), reading.py, drawing.py, config.py (caminhos)
casa/         o mundo (ex-steve_world): assets, data/*.json, tools/ e docs/
  data/mercado/ o mercadinho (gerado por tools/build_mercado.py)
  data/cozinha/ a cozinha (gerada por tools/build_cozinha.py)
  engine/       world.py (lógica), render.py (desenho Pygame), jogar.py, test_world.py
vida/         a ponte entre cérebro e casa
  mente.py      roda o cérebro numa thread (o Ollama é lento; a casa não pode travar)
  corpo.py      transforma a decisão em roteiro: caminho (A*), luz, computador, sentar, deitar
  painel.py     painel lateral e balão de pensamento
  app.py        loop principal
dados/        tudo que o Steve produz: memories.db, books/ (coloque .txt aqui), drawings/, playlist.json, despensa.json,
              receitas.json
```

## Onde cada atividade acontece

| Decisão | Na casa |
|---|---|
| pesquisar | liga o computador e senta para usar |
| procurar_musica | no computador: busca músicas, escolhe uma e a adiciona à playlist (aba **Músicas**) |
| desenhar | senta à mesa |
| ler | pega um livro na estante e senta para ler |
| refletir | olha pela janela direita |
| revisitar_memoria | olha pela janela esquerda |
| descansar | apaga a luz e deita no tapete |
| ir_ao_mercado | sai pela porta e vai ao mercadinho do bairro (veja abaixo) |
| cozinhar | vai para a cozinha, pega os ingredientes na geladeira, acende o fogão, come na mesa e lava a louça (veja abaixo) |

À noite ele acende a luz do teto antes de começar e desliga o computador quando não vai usá-lo.
A hora e o estado da casa entram no prompt de decisão (`decidir(contexto_mundo)`).

## O mercadinho

O Steve vivia falando em "ir ao mercado" e "sair lá fora", então agora ele vai. É um segundo cenário,
no mesmo estilo da casa: prateleira da mercearia, geladeira de laticínios, padaria, gôndola de doces e
café, banca de hortifrúti e o caixa, onde trabalha a **Dona Cida**, uma capivara de avental verde.

1. Na decisão, `ir_ao_mercado` aparece das 7h às 21h (hora do mundo), se ele tiver energia e não tiver ido
   nas últimas 6 atividades. A vontade cresce com o tédio (vontade de variar), com a despensa vazia e,
   principalmente, quando a última intenção dele fala em mercado, compras, sair, passear, receita...
2. Ele apaga a luz, para o disco, sai pela porta e a tela escurece até o mercadinho. Pega uma sacolinha e
   cumprimenta a Dona Cida.
3. Enquanto o cérebro escolhe o que levar (`brain.escolher_compras`: de 3 a 7 produtos do catálogo, com um
   plano, como "um bolo de fubá para o café", e uma frase para a Dona Cida), ele passeia pelos corredores.
4. Depois anda por cada seção colocando os produtos na sacolinha (cada um sobe por cima dele), passa no
   caixa (a Dona Cida passa item por item e diz o total), volta para casa, fecha a porta e guarda as compras.
   O cartão **Sacolinha**, no canto da cena, mostra os itens, os preços e o total.

As compras vão para `dados/despensa.json` e para a memória (tipo *Mercado*, no filtro **Diário**).
Com o tempo ele vai comendo e usando as coisas, e a despensa vazia dá vontade de voltar.
A próxima decisão só acontece depois que ele chega em casa.

Para mudar a arte ou os produtos, edite `steve/mercado.py` (catálogo) ou `casa/tools/build_mercado.py`
e rode `python casa/tools/build_mercado.py`.

## A cozinha

A cozinha é um cômodo separado, como o mercadinho: fica atrás da passagem na parede da direita da sala.
Tem piso de lajotas, azulejos, a bancada com pia e fogão embaixo da janela, a geladeira, o armário da
despensa (os potes aparecem conforme o que tem em `dados/despensa.json`), panelas penduradas e a mesa de
jantar com toalha xadrez e duas cadeiras: a do Steve e a de uma visita. À noite ele acende a luz ao entrar
e apaga ao sair.

1. O Steve agora sente **fome** (mais uma barra em *Como ele está*): ela cresce com as horas e um pouco a
   cada atividade. `cozinhar` aparece na decisão quando ele está com fome e tem algo na despensa, com mais
   vontade na hora das refeições. Com fome e a despensa vazia, a vontade de ir ao mercado cresce.
2. Ele apaga a luz da sala, passa pela passagem, pega os ingredientes na geladeira e acende o fogão (a panela chia, sobe vapor e a chama ilumina a cozinha).
   Enquanto o cérebro escolhe a receita (`brain.escolher_receita`: só com ingredientes da despensa, com
   modo de preparo e um comentário sobre o gosto), ele fica mexendo a panela.
3. Depois apaga o fogo, leva o prato até a mesa, senta e come. O prato muda com o tipo da receita
   (prato, doce, sopa ou lanche). No fim, leva a louça para a pia e lava.

Os ingredientes saem da despensa, a receita vai para `dados/receitas.json` e para a memória (tipo
*Receita*, no filtro **Criou**). Voltando do mercado, ele leva a sacolinha até a cozinha e guarda as compras
na geladeira. Na cozinha, sem nada para fazer, ele confere a despensa, espia a geladeira ou olha pela janela,
e logo volta para a sala. De vez em quando, sem decidir nada, ele também vai fazer um lanchinho.

Para mudar a arte, edite `casa/tools/build_cozinha.py` e rode `python casa/tools/build_cozinha.py`
(gera os sprites, o cenário em `casa/data/cozinha/` e `casa/data/objects_cozinha.json`, que abre a passagem
na parede da sala).
As receitas que ele já sabe fazer sem o cérebro ficam em `steve/cozinha.py`.

## Vida interior

Além das necessidades (energia, curiosidade...), o Steve tem uma vida interior, salva em `dados/interior.json`
(`steve/interior.py`) e mostrada no cartão **Por dentro** da aba **Agora**:

- **Humor**: muda com o que acontece (pesquisa sem resultado frustra, terminar um desenho dá orgulho, o Lucas
  conversar alegra) e com o que ele mesmo sente ao refletir, descansar e sonhar. Volta devagar ao neutro e pesa
  nas decisões: para baixo, ele busca conforto (música, descanso, desenho); animado, quer explorar.
- **Gostos e opiniões**: nascem nas reflexões e nas músicas que ele escolhe. Gostos repetidos ficam mais
  fortes, e os esquecidos vão sumindo. Entram na personalidade de todos os prompts.
- **Projeto**: às vezes, refletindo ou sonhando, ele adota uma meta de vários dias ("entender os vulcões").
  As atividades ligadas a ela ganham peso. Com 5 passos ele conclui (memória *Conquista*); se passar 18
  atividades sem avançar, desiste.
- **Diário**: antes de dormir, ele resume o que viveu desde a última noite (memória *Diário*). As últimas
  páginas do diário entram nos prompts como memória de longo prazo.
- **Iniciativa**: quando você abre a casa, ou depois de uma descoberta (e às vezes só por saudade), ele puxa
  conversa sozinho. Um aviso aparece na aba **Conversa**.

A busca na memória usa um índice de texto do SQLite (FTS5): acha plurais e variações ("abelhas" acha
"abelha"), ignora acentos e ordena por relevância, trazendo de volta lembranças antigas ligadas ao assunto.
