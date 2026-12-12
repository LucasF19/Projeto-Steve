# Project Steve

Steve é um ser curioso que vive sozinho em uma casa em pixel art e decide por conta própria o que fazer.
O cérebro é um modelo local (Ollama, `gemma3:4b`); o corpo anda pela casa, pela cozinha e pelo mercadinho do bairro.

## A sala

<p>
  <img src="docs/imagens/sala-pesquisando.png" width="49%" alt="Steve pesquisando no computador">
  <img src="docs/imagens/sala-pintando.png" width="49%" alt="Steve pintando no cavalete">
</p>
<p>
  <img src="docs/imagens/sala-lendo.png" width="49%" alt="Steve lendo na poltrona ao entardecer">
  <img src="docs/imagens/sala-janela-noite.png" width="49%" alt="Steve refletindo na janela à noite">
</p>

Aqui ele passa a maior parte do dia: pesquisa e procura músicas no computador, pinta no cavalete, lê na poltrona
e reflete ou relembra olhando pela janela. A luz, as cortinas e o céu acompanham a hora do dia.

<img src="docs/imagens/sala-dormindo.png" width="49%" alt="Steve dormindo à noite">

À noite ele apaga tudo e vai dormir. Antes, escreve no diário o que viveu.

## A cozinha

<p>
  <img src="docs/imagens/cozinha-fogao.png" width="49%" alt="Steve cozinhando no fogão">
  <img src="docs/imagens/cozinha-comendo.png" width="49%" alt="Steve comendo na mesa">
</p>

Quando sente fome, ele pega os ingredientes na geladeira, inventa uma receita com o que tem na despensa,
come na mesa e lava a louça.

## O mercadinho

<p>
  <img src="docs/imagens/mercado-compras.png" width="49%" alt="Steve escolhendo compras">
  <img src="docs/imagens/mercado-caixa.png" width="49%" alt="Steve pagando no caixa">
</p>

Com a despensa vazia (ou vontade de sair), ele vai ao mercadinho, escolhe as compras e paga à Dona Cida,
a capivara do caixa. Depois volta e guarda tudo na geladeira.

## Como rodar

```
pip install -r requirements.txt
ollama serve                       # e, uma vez:  ollama pull gemma3:4b
python mundo.py                    # assistir o Steve vivendo
python mundo.py --demo             # sem Ollama, só para ver a casa
```

Na primeira vez, o Steve pergunta o seu nome para saber como te chamar (dá para mudar depois no menu do ESC).

Outros modos: `python conversar.py` (conversa no terminal), `python autonomo.py` (só terminal) e
`python -m casa.engine.jogar` (você controla o Steve pelo teclado).

**Teclas:** ESPAÇO decide a próxima atividade · ENTER conversa com ele · T acelera o tempo · **[ ]** muda a hora ·
F2 tema claro/escuro · ESC menu. Os ícones embaixo do relógio trocam entre sala, cozinha e mercadinho.

## Estrutura

```
steve/   o cérebro: decisões, memória (SQLite), humor, gostos, receitas, mercado
casa/    o mundo: sprites, cenários e motor Pygame
vida/    a ponte entre os dois: corpo, painel e loop principal
dados/   o que o Steve produz: memórias, desenhos, playlist, despensa, receitas
```
