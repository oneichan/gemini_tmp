"""Headless test: replay scripted input and save screenshots (run under xvfb-run)."""
import os, sys, struct, zlib, runpy
import pyxel, time
TIMES = []

OUT = sys.argv[1] if len(sys.argv) > 1 else "shots"
os.makedirs(OUT, exist_ok=True)
# frame -> keys held; frame -> screenshot name
SCRIPT = [  # (start, end, keys)
    (10, 11, {pyxel.KEY_Z}),
    (40, 70, {pyxel.KEY_UP}),
    (70, 130, {pyxel.KEY_LEFT}),
    (130, 200, {pyxel.KEY_UP, pyxel.KEY_SHIFT}),
]
SHOTS = {5: "title", 60: "start", 200: "walk"}
END = 210
ACTIONS = {}
if len(sys.argv) > 2 and sys.argv[2] == "cast":
    from pyxel.cube import Vec3
    GROUPS = [["nani", "kai", "toru", "reiko"], ["shiori", "kenta", "haruka", "minato", "gen"],
              ["tome", "takeshi", "midori", "hayato", "hina"], ["momoka", "rin", "akane"]]
    def lineup(g, names, zoom):
        g.cull = False
        g.hint_t = 0
        g.player.visible = False
        cx, cz = 23 * 8 + 4, 27 * 8 + 4
        for n in g.people:
            n.visible = n.kind in names
            if n.visible:
                i = names.index(n.kind)
                n.x, n.z, n.y, n.heading = cx + (i - (len(names) - 1) / 2) * 9, cz, 2.0, 0
                n.place()
        g.player.x, g.player.z, g.player.y = cx, cz, 2.0
        g.cam_pos = Vec3(cx, 2.0, cz)
        g.cam_offset = Vec3(0, 10, zoom)
    ACTIONS = {10 + 10 * i: (lambda names: lambda g: lineup(g, names, 30 + 4 * len(names)))(grp) for i, grp in enumerate(GROUPS)}
    SHOTS = {18 + 10 * i: f"cast{i + 1}" for i in range(len(GROUPS))}
    END = 10 + 10 * len(GROUPS) + 2
if len(sys.argv) > 2 and sys.argv[2] == "turn":
    # one character turning away from the camera step by step, close up and far
    from pyxel.cube import Vec3
    def turn(g, kind, zoom, height=18):
        g.cull = False
        g.hint_t = 0
        g.player.visible = False
        cx, cz = 23 * 8 + 4, 27 * 8 + 4
        heads = [0, 30, 60, 90, 135, 180]
        shown = [g.player] if kind == "player" else [n for n in g.people if n.kind == kind][:1]
        for n in g.people:
            n.visible = False
        # reuse villagers of the same look by retyping a few people
        crowd = g.people[:len(heads)]
        for i, (n, h) in enumerate(zip(crowd, heads)):
            n.kind, n.c = kind, shown[0].c if shown else n.c
            n.glasses = any(a == "glasses" for a in n.c["acc"])
            if hasattr(n, "slot_img"):
                n.slot_img = shown[0].slot_img
            n.visible = True
            n.x, n.z, n.y, n.heading = cx + (i - 2.5) * 10, cz, 2.0, h
            n.place()
        g.player.x, g.player.z, g.player.y = cx, cz, 2.0
        g.cam_pos = Vec3(cx, 2.0, cz)
        g.cam_offset = Vec3(0, height, zoom)
    # last one: the normal game camera, looking at the player's own look
    KINDS = [("momoka", 34, 18), ("toru", 34, 18), ("hina", 60, 18), ("player", 50, 30)]
    ACTIONS = {10 + 10 * i: (lambda k, z, h: lambda g: turn(g, k, z, h))(k, z, h) for i, (k, z, h) in enumerate(KINDS)}
    SHOTS = {18 + 10 * i: f"turn{i + 1}" for i in range(len(KINDS))}
    END = 10 + 10 * len(KINDS) + 2
if len(sys.argv) > 2 and sys.argv[2] == "people":
    SCRIPT = [(5, 8, {pyxel.KEY_DOWN})]
    def go(g, kind):
        n = next(c for c in g.children if getattr(c, "kind", None) == kind)
        g.player.x, g.player.z, g.player.heading = n.x - 10, n.z + 4, 0
        g.cam_pos = Vec3(n.x - 5, n.y, n.z)
        g.cam_offset = Vec3(0, 9, 26)
    from pyxel.cube import Vec3
    def me(g):
        g.cam_offset = Vec3(0, 9, 22)
        g.player.heading = 20
    ACTIONS = {9: me, 20: lambda g: go(g, "haruka"), 40: lambda g: go(g, "minato"), 60: lambda g: go(g, "gen")}
    SHOTS = {15: "player", 35: "haruka", 55: "minato", 75: "gen"}
    END = 78
if len(sys.argv) > 2 and sys.argv[2] == "walk3d":
    SCRIPT = [(5, 25, {pyxel.KEY_DOWN}), (40, 70, {pyxel.KEY_LEFT}), (70, 150, {pyxel.KEY_UP, pyxel.KEY_SHIFT}),
              (150, 230, {pyxel.KEY_RIGHT, pyxel.KEY_UP})]
    SHOTS = {30: "front", 60: "side", 150: "run", 230: "far"}
    END = 232
if len(sys.argv) > 2 and sys.argv[2] == "interact":
    Z = {pyxel.KEY_Z}
    SCRIPT = [(10, 11, Z), (25, 26, Z), (60, 61, Z), (70, 71, Z), (80, 81, Z),
              (95, 96, Z), (145, 146, Z), (155, 156, Z), (205, 206, Z), (250, 251, Z)]
    def near_tree(g):
        t = next(o for o in g.objs if o["k"] == "tree" and o["fruit"])
        g.player.x, g.player.y, g.player.dir = t["x"], t["y"] + 9, 1
    def near(g, a):
        g.player.x, g.player.y, g.player.dir = a.x, a.y + 9, 1
        a.target = None; a.wait = 999
    ACTIONS = {20: near_tree, 90: lambda g: near(g, g.npcs[0]), 150: lambda g: near(g, g.keeper)}
    SHOTS = {33: "shake", 86: "picked", 140: "talk", 200: "shop", 240: "sold"}
    END = 260
held_now = set()
prev = set()
frame = [0]
_btn, _btnp = pyxel.btn, pyxel.btnp
pyxel.btn = lambda k: k in held_now
pyxel.btnp = lambda k, *a, **kw: k in held_now and k not in prev

def save(name):
    rgb = [((c >> 16) & 255, (c >> 8) & 255, c & 255) for c in pyxel.colors.to_list()]
    S = 3
    rows = []
    for y in range(pyxel.height):
        line = bytearray([0])
        for x in range(pyxel.width):
            line += bytes(rgb[pyxel.pget(x, y)]) * S
        rows.extend([bytes(line)] * S)
    w, h = pyxel.width * S, pyxel.height * S
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b"")
    open(os.path.join(OUT, name + ".png"), "wb").write(png)

_run = pyxel.run
def run(update, draw):
    def u():
        global prev, held_now
        prev = held_now
        f = frame[0]
        if f in ACTIONS: ACTIONS[f](update.__self__)
        held_now = set().union(*[k for s, e, k in SCRIPT if s <= f < e]) if any(s <= f < e for s, e, _ in SCRIPT) else set()
        update()
    def d():
        t0 = time.perf_counter(); draw(); TIMES.append(time.perf_counter() - t0)
        f = frame[0]
        if f in SHOTS: save(SHOTS[f])
        frame[0] += 1
        if f >= END:
            print(f'draw avg {1000*sum(TIMES)/len(TIMES):.1f} ms, max {1000*max(TIMES):.1f} ms')
            pyxel.quit()
    _run(u, d)
pyxel.run = run
os.chdir(os.path.join(os.path.dirname(__file__), "..", "game"))
sys.path.insert(0, ".")
runpy.run_path("main.py", run_name="__main__")
