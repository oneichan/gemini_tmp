# ぽかぽか島ぐらし

A small island life game made with [Pyxel](https://github.com/kitao/pyxel) 3.0.
The ground is drawn in 3D with `pyxel.bltm3d`. Trees, houses and people are pixel-art sprites placed in that 3D view.

## Play on PC

```
pip install pyxel==3.0.6
cd game
python3 main.py
```

| Key | Action |
|---|---|
| Arrow keys / WASD | Move |
| Z / Space | Check, talk, pick up, OK |
| X (hold) / Shift | Run; X also cancels |

What you can do: shake fruit trees and pick up the fruit, pull weeds, collect shells on the beach, talk to villagers, and sell everything at the shop.

## Web build

`python3 tools/build_web.py` builds `web/`. This folder holds the page, Pyxel's web runtime and Pyodide, so the page loads nothing from other sites.

## Tests

`xvfb-run -a python3 tools/shots.py OUT_DIR [interact]` plays scripted input with no visible window and saves screenshots.
