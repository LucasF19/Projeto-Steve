# Casa do Steve — fatia vertical (escritório)

Assistir o Steve autônomo (na raiz do projeto): `python mundo.py`
Controlar pelo teclado (na raiz do projeto):    `python -m casa.engine.jogar`
Testar a lógica:   `python engine/test_world.py`
Regerar os assets: `pip install pillow numpy && cd tools && python build_all.py`
Só os móveis extras e o pato (sem numpy): `cd tools && python build_extras.py`

Móveis extras (poltrona, cavalete, toca-discos, aquário, cortinas, regar a planta, tomar café)
ficam em `data/objects_extra.json`, que o `World` mescla com `objects.json` ao carregar.

Documentação completa: `docs/INTEGRACAO.md` · Previews: `previews/`
