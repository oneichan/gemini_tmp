"""Build a self-contained web version of the game into web/.

Everything the page needs (Pyxel's web runtime, the Pyxel wasm wheel and the
Pyodide core) is copied next to index.html, so the page loads nothing from
other hosts. Runtime files are downloaded once into .cache/.

Usage: python3 tools/build_web.py
"""

import base64
import shutil
import subprocess
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = ROOT / "game"
OUT = ROOT / "web"
CACHE = ROOT / ".cache"

PYXEL_TAG = "v3.0.6"
PYXEL_WHEEL = "pyxel-3.0.6-cp311-abi3-pyemscripten_2026_0_wasm32.whl"
PYODIDE_VERSION = "314.0.8"
PYXEL_RAW = f"https://raw.githubusercontent.com/kitao/pyxel/{PYXEL_TAG}/wasm/"
PYODIDE_TAR = (
    f"https://github.com/pyodide/pyodide/releases/download/{PYODIDE_VERSION}/"
    f"pyodide-core-{PYODIDE_VERSION}.tar.bz2"
)
PYXEL_FILES = [
    "pyxel.js", "pyxel.css", "import_hook.py", PYXEL_WHEEL,
    "images/pyxel_logo_76x32.png", "images/touch_to_start_114x14.png",
    "images/click_to_start_114x14.png", "images/gamepad_cross_98x98.png",
    "images/gamepad_button_98x98.png", "images/gamepad_menu_92x26.png",
    "images/pyxel_icon_64x64.ico",
]
PYODIDE_FILES = [
    "pyodide.js", "pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm",
    "python_stdlib.zip", "pyodide-lock.json",
]


def fetch(url, dest):
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print("download", url)
    with urllib.request.urlopen(url) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)


def main():
    for name in PYXEL_FILES:
        fetch(PYXEL_RAW + name, CACHE / "pyxel" / name)
    tar = CACHE / f"pyodide-core-{PYODIDE_VERSION}.tar.bz2"
    fetch(PYODIDE_TAR, tar)
    pyo = CACHE / "pyodide"
    if not (pyo / "pyodide.asm.wasm").exists():
        with tarfile.open(tar) as t:
            t.extractall(CACHE, filter="data")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for name in PYXEL_FILES:
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(CACHE / "pyxel" / name, OUT / name)
    pdir = OUT / "pyodide" / f"v{PYODIDE_VERSION}"
    pdir.mkdir(parents=True)
    for name in PYODIDE_FILES:
        shutil.copy(pyo / name, pdir / name)

    # Point Pyxel's loader at the bundled Pyodide instead of its CDN.
    js = (OUT / "pyxel.js").read_text()
    js = js.replace(
        "`https://kitao.dev/pyxel/pyodide/v${PYODIDE_VERSION}/pyodide.js`",
        "`pyodide/v${PYODIDE_VERSION}/pyodide.js`",
    ).replace(
        "`https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`",
        "new URL(`pyodide/v${PYODIDE_VERSION}/`, document.baseURI).href",
    )
    assert "kitao.dev" not in js and "jsdelivr" not in js
    (OUT / "pyxel.js").write_text(js)

    app = CACHE / "island.pyxapp"
    subprocess.run(["pyxel", "package", str(GAME), str(GAME / "main.py")], cwd=CACHE, check=True)
    shutil.move(CACHE / "game.pyxapp", app)
    b64 = base64.b64encode(app.read_bytes()).decode()
    (OUT / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no">
<title>ぽかぽか島ぐらし</title>
<style>html,body{{margin:0;height:100%;background:#202224;overflow:hidden;touch-action:none}}</style>
</head>
<body>
<script src="pyxel.js"></script>
<script>
launchPyxel({{ command: "play", name: "island.pyxapp", gamepad: "enabled", base64: "{b64}" }});
</script>
</body>
</html>
""")
    total = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"built {OUT} ({total / 1e6:.1f} MB, app {app.stat().st_size / 1e3:.0f} KB)")


if __name__ == "__main__":
    main()
