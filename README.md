# ぽかぽか島ぐらし

A small island life game made with [Pyxel](https://github.com/kitao/pyxel) 3.0.

- `game/`: full 3D version built with `pyxel.cube`. Every part of the island is a 3D model: the ground, houses, trees and people. So far you can only walk around.
- `game_2d/`: the first version. The ground is drawn in 3D with `pyxel.bltm3d`, and objects are sprites. You can pick up items, talk to villagers and sell at the shop.

## Play on PC

```
pip install pyxel==3.0.6
cd game        # or game_2d
python3 main.py
```

| Key | Action |
|---|---|
| Arrow keys / WASD | Move |
| Z / Space | Check, talk, pick up, OK |
| X (hold) / Shift | Run; X also cancels |

In `game_2d/` you can also shake fruit trees and pick up the fruit, pull weeds, collect shells, talk to villagers and sell at the shop.

## Web build

`python3 tools/build_web.py` builds `web/` from `game/`. It is published to GitHub Pages from the `gh-pages` branch. This folder holds the page, Pyxel's web runtime and Pyodide, so the page loads nothing from other sites.

## Tests

`xvfb-run -a python3 tools/shots.py OUT_DIR [walk3d|cast|turn|interact]` plays scripted input with no visible window and saves screenshots.
`python3 tools/make_face_font.py` rebuilds the pixel-art face parts (`game/assets/face.bdf`, drawn with `Node.text` so eyes and mouths stay pixel-exact in 3D).

## Credits

- Character base body: [Tiby 3D rigged model](https://opengameart.org/content/tiby-3d-rigged-model) by PINKCANNON, CC0 1.0. `tools/bake_tiby.py` bakes its poses into `game/assets/tiby.json`; each islander recolors it and adds their own hair, clothes and pixel-art face.
