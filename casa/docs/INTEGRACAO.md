# Casa do Steve — fatia vertical: Escritório

Documento de integração Pixelorama → Python/Pygame.

## 1. O que está pronto e o que não está

| Item | Status |
|---|---|
| Escritório completo (16×14 tiles = 256×224 px) com piso, paredes, 2 janelas, porta, móveis, decoração | Pronto |
| 6 objetos interativos (computador, luminária de chão, interruptor→luz de teto, relógio, estante, janelas) + porta | Pronto |
| Animações: boot/idle/shutdown do PC, porta, planta, vapor, paisagem e nuvens nas janelas, zzz, efeito de interação | Pronto |
| Iluminação: luzes por objeto, feixes de sol/lua, ambiente por hora, céu com crossfade, sombras | Pronto |
| Metadados JSON (objetos, animações, luzes, cena, Steve) | Pronto |
| Lógica Python pura (`engine/world.py`) | Pronto e **testada** (`test_world.py`, 20 verificações) |
| Front-end Pygame (`engine/render.py` + `engine/jogar.py`) | Pronto e executado (pygame-ce 2.5) |
| `steve_house.pxo` | Gerado por script, **não testado no Pixelorama** (ver §6) |
| Sala, quarto, cama, sofá, TV | **Fora da fatia** (planejados na Etapa 1) |
| Steve | Sprites **provisórios** jogáveis (16×24) — ver `steve.json` |

## 2. Estrutura

```
casa/
├── steve_house.pxo            projeto Pixelorama (12 camadas)
├── data/                      scene.json objects.json animations.json lights.json steve.json palette.json
├── assets/
│   ├── background/            piso, paredes, céus (dia/entardecer/noite)
│   ├── furniture/             móveis e decorativos estáticos
│   ├── objects/               interativos de 1 frame (estante, relógio, moldura de janela)
│   ├── spritesheets/          interativos com estados/frames (computador, porta, luminárias, interruptor)
│   ├── animations/            loops ambientais e efeitos (planta, vapor, paisagem, nuvens, zzz)
│   ├── characters/steve/      steve_sheet.png (atlas) + steve_sleep.png
│   ├── lighting/              máscaras de luz, feixes, shadows/
│   ├── collision/             collision_debug.png (referência visual)
│   ├── layers/                1 PNG por camada, 256×224, transparente (backup do .pxo)
│   └── steve_house.gpl        paleta (importável no Pixelorama)
├── engine/                    world.py (lógica) · render.py (desenho Pygame) · jogar.py (modo manual) · test_world.py
├── tools/                     build_all.py e geradores (reprodutível)
└── previews/                  imagens de referência (dia, entardecer, noite)
```

Regerar tudo: `cd tools && python build_all.py` (requer Pillow e numpy).

## 3. Convenções

- Coordenadas em pixels do cenário, origem no canto superior esquerdo. Escala no Pygame: inteira (×3 = 768×672).
- `collision`, `interaction.hitbox` e `trigger.rect` são **relativos** à `position` do objeto. `stand_point` e `seat` são **absolutos**.
- Spritesheets: frames **lado a lado, em linha**, todos do mesmo tamanho (`sprite.frame_size`). Frame `i` = `subsurface(Rect(i*w, 0, w, h))`.
- Âncora do Steve: centro-base do sprite (8, 23). A caixa de colisão é 10×6 nos pés. Ordenação por profundidade: `sort_y` (objetos) e `steve.y` (Steve).
- Luz do cenário vem do norte; as sombras caem para o sul.

### Camadas de desenho (`scene.json → render_order`)
`sky → floor → walls → shadows → floor_decor → wall_mounted → sorted (y-sort) → overhead → lighting → hud`.
Exceção: `chair_back` tem `overlay_when_seated`; quando o Steve está sentado ele passa a desenhar **à frente** do Steve.

## 4. Esquema dos objetos (`objects.json`)

```json
{
  "id": "desk_computer", "name": "Computador", "type": "interactive",
  "render_layer": "sorted", "editor_layer": "Interativos",
  "sprite": {"file": "spritesheets/computer.png", "frame_size": [32, 24], "frames": 8},
  "position": {"x": 56, "y": 32}, "sort_y": 73,
  "collision": null,
  "states": {"off": {"frame": 0}, "on": {"animation": "monitor_idle"}},
  "default_state": "off",
  "interaction": {
    "hitbox": {"x": 0, "y": 44, "w": 32, "h": 28},
    "stand_point": {"x": 72, "y": 92}, "facing": "up",
    "actions": [
      {"name": "turn_on",  "from": "off", "to": "on",  "animation": "computer_start",    "steve_anim": "interact"},
      {"name": "turn_off", "from": "on",  "to": "off", "animation": "computer_shutdown", "steve_anim": "interact"},
      {"name": "use", "requires": "on", "handler": "use_computer",
       "seat": {"x": 72, "y": 80, "facing": "up", "anim": "sit_up", "use_anim": "use_computer", "exit": {"x": 72, "y": 92}}}
    ]
  },
  "linked_lights": ["monitor_glow"]
}
```

Campos de ação: `from`/`requires` (estado exigido), `to` (novo estado), `animation` (transição; o estado só muda quando ela termina), `steve_anim`, `handler` (função Python registrada), `affects` (aciona ações em outros objetos — o interruptor assim liga o `ceiling_light`), `seat`.
Colisão por estado: `"collision": {"by_state": {"closed": {...}, "open": null}}` (porta).
Gatilhos: `"trigger"` (porta aberta → evento `leave_room`).

### Controlando pelo código Python
```python
world = World(); steve = Steve(world)
world.handlers['read_books'] = minha_funcao        # (world, obj, action)
world.do_action('light_switch', 'turn_on')         # liga o teto; o abajur não é afetado
world.objects['desk_computer'].state               # 'off' | 'on'
world.active_lights()                              # luzes ativas agora
steve.interact('use')                              # age sobre o objeto mais próximo
```
Uma IA autônoma pode chamar `world.do_action(...)` diretamente (sem teclado) e ler `world.objects[...]` / `world.messages` para perceber o ambiente.

## 5. Iluminação

Imagens em `lighting/` usam **formato aditivo** (RGB sobre preto, sem alpha), próprias para `BLEND_RGB_ADD`/`MULT`:

1. `light = Surface(cena)`; preencher com `world.ambient_color()` (varia com a hora).
2. Para cada luz de `world.active_lights()`: máscara escalada para `2*radius`, tingida por `color*intensity`, somada em `light` (`BLEND_RGB_ADD`).
3. Preencher com branco os retângulos das janelas em `light` (o céu não escurece).
4. `canvas.blit(light, special_flags=BLEND_RGB_MULT)`, depois um halo aditivo fraco (18%) e os feixes das janelas (`world.active_beams()`).

Apagar uma luminária muda o estado do objeto; a luz some e as demais permanecem. `light_radial_banded` tem aspecto pixelado (6 faixas com dither); `light_radial_soft` é suave. Sombras (`lighting/shadows/`) e `ambient_occlusion.png` são PNGs com alpha, desenhados antes dos objetos.

Hora do dia: `world.hour` (0–24). `ambient_keyframes` e `sky_keyframes` em `lights.json` definem as transições; `sky_blend()` devolve `(A, B, t)` para crossfade.

## 6. Pixelorama e o `.pxo`

- **O que o Pixelorama faz:** desenhar/editar sprites, camadas, frames e exportar PNG/spritesheets.
- **O que só o Pygame faz:** movimento, colisão, estados, ordenação por Y, luz dinâmica, ciclo dia/noite, relógio.
- O `.pxo` foi **escrito por script** com base no meu conhecimento do formato (ZIP com `data.json` + bytes RGBA por camada). Esse formato muda entre versões e **não consegui abri-lo no Pixelorama**. Se não abrir:
  1. No Pixelorama: *File → Open*, selecione `assets/layers/*.png` e importe como novas camadas no mesmo projeto (os nomes das opções variam por versão); ou
  2. Importe uma spritesheet (ex.: `spritesheets/computer.png`) como spritesheet horizontal com N colunas × 1 linha para editar os frames.
- Camadas do `.pxo`/`layers/` (de baixo para cima): `00_Ceu, 01_Piso, 02_Paredes, 08_Sombras, 03_Portas, 04_Janelas, 05_Moveis, 06_Decorativos, 07_Interativos, 10_Animados, 09a_Iluminacao_Janelas, 09b_Iluminacao_Luminarias (oculta)`. A numeração segue o briefing; a ordem de empilhamento coloca as sombras sob os móveis. Grupos de camadas não foram gerados (risco de incompatibilidade); crie-os no editor.
- Edição: altere o PNG de origem em `assets/` (os `.json` referenciam esses arquivos). As camadas em `layers/` são só um espelho para edição visual da cena.
- Paleta: `assets/steve_house.gpl` (45 cores). O planejamento previa 24; as cores extras são rampas de papel de parede, pele, céu (3 horários) e roupas.

## 7. Próximos passos sugeridos

1. ~~Rodar o front-end Pygame~~ (feito). O Steve autônomo usa esta casa via `vida/` na raiz do projeto: `python mundo.py`.
2. Substituir os sprites do Steve pela arte final (mesma grade 16×24).
3. Replicar o processo para sala e quarto (cama com `sleep`, sofá `sit`, TV) usando os mesmos esquemas.
4. Carregar múltiplos cômodos com `rooms` e `leave_room`.
