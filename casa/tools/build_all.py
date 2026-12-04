#!/usr/bin/env python3
"""Regenera tudo: sprites -> metadados/camadas/.pxo -> previews/colisão."""
import build_assets, build_scene, build_extras, render_preview
build_assets.build_all()
build_scene.main()
build_extras.main()
render_preview.main()
build_scene.write_collision_debug()
print('build completo')
