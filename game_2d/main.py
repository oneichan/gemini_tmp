"""ぽかぽか島ぐらし - Pyxel 3D (bltm3d) island life game."""

import math
import random

import pyxel

W, H = 192, 160
FOV = 60
PITCH = 55
CAM_H = 70
CAM_D = 76
FOCAL = (H / 2) / math.tan(math.radians(FOV) / 2)
TILE = 8
MAP_N = 48
BAG_MAX = 20

# ---------------------------------------------------------------- palette
PALETTE = [
    0x2D2A3E, 0x2F6FA8, 0x4A9FD0, 0x86D2E0, 0xE8F6F4, 0xF0DBA0, 0xD6B878,
    0x3F8F4A, 0x69B85A, 0x9FD46E, 0x8A5A3C, 0x5E3B2A, 0x2F7A45, 0xF6CAA4,
    0xDCA07E, 0xE0503E, 0xF29B38, 0xF5D04A, 0xF29AB6, 0x4F78C9, 0x8A63C4,
    0x6B4430, 0x3B3040, 0x9AA0A8, 0x6C7280, 0xC8504A, 0xF4EAD2, 0xCFA46A,
    0xFFF6E0, 0x2D5A3C, 0xFFB38A, 0xFF00FF,
]
(K, DSEA, SEA, SHAL, FOAM, SAND, SANDD, GRD, GR, GRL, TRK, TRKD, LEAF, SKIN,
 SKIND, RED, ORG, YEL, PINK, BLUE, PURP, HAIR, HAIRK, GRY, GRYD, ROOF, CREAM,
 DIRT, PAPER, HUD, PEACH, CLR) = range(32)

# --------------------------------------------------------------- tiles
T_DEEP, T_SEA, T_SHORE, T_SAND, T_GRASS, T_GRASS2, T_GRASS3, T_PATH, \
    T_BRIDGE, T_PLAZA = range(10)
WALKABLE = {T_SAND, T_GRASS, T_GRASS2, T_GRASS3, T_PATH, T_BRIDGE, T_PLAZA}
GRASSY = {T_GRASS, T_GRASS2, T_GRASS3}

ITEMS = {
    "orange": ("オレンジ", ORG, 100),
    "apple": ("リンゴ", RED, 100),
    "peach": ("モモ", PEACH, 120),
    "weed": ("ざっそう", GRD, 10),
    "shell": ("かいがら", PINK, 60),
}
ITEM_ORDER = ["orange", "apple", "peach", "shell", "weed"]


# ------------------------------------------------------------ sprite canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [[CLR] * w for _ in range(h)]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = c

    def rect(self, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.set(i, j, c)

    def circ(self, cx, cy, r, c):
        for j in range(int(cy - r) - 1, int(cy + r) + 2):
            for i in range(int(cx - r) - 1, int(cx + r) + 2):
                if (i - cx) ** 2 + (j - cy) ** 2 <= r * r:
                    self.set(i, j, c)

    def outline(self, c=K):
        src = [row[:] for row in self.px]
        for y in range(self.h):
            for x in range(self.w):
                if src[y][x] != CLR:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.w and 0 <= ny < self.h and src[ny][nx] not in (CLR, c):
                        self.px[y][x] = c
                        break

    def put(self, img, u, v):
        for y in range(self.h):
            for x in range(self.w):
                img.pset(u + x, v + y, self.px[y][x])


# --------------------------------------------------------- characters
CHARS = {
    # name: (hair, style, shirt, bottom, bottom_kind, hat)
    "player": (HAIR, "short", BLUE, HAIRK, "pants", RED),
    "haruka": (ORG, "long", PINK, CREAM, "skirt", None),
    "minato": (HAIRK, "short", SEA, SANDD, "pants", None),
    "gen": (GRY, "short", GRD, TRKD, "pants", DIRT),
    "tsumugi": (HAIRK, "bun", PURP, CREAM, "skirt", None),
}
CHAR_ROW = {name: i for i, name in enumerate(CHARS)}
CW, CH = 16, 24


def draw_char(cv, spec, d, f):
    hair, style, shirt, bottom, kind, hat = spec
    step = [0, 1, -1][f]
    if d == 2:  # side view, facing right
        cv.rect(5, 3, 7, 8, SKIN)
        cv.rect(4, 1, 8, 3, hair)
        cv.rect(4, 4, 3, 5, hair)
        if style == "long":
            cv.rect(4, 4, 3, 9, hair)
        if style == "bun":
            cv.circ(4, 3, 2, hair)
        cv.set(10, 6, K)
        cv.set(10, 8, PINK)
        cv.rect(5, 11, 6, 5, shirt)
        if kind == "skirt":
            cv.rect(4, 16, 8, 3, bottom)
            cv.rect(6 + step, 19, 2, 2, SKIN)
            cv.rect(8 - step, 19, 2, 2, SKIN)
        else:
            cv.rect(6 + step, 16, 2, 5, bottom)
            cv.rect(8 - step, 16, 2, 5, bottom)
        cv.rect(6 + step, 21, 3, 1, K)
        cv.rect(8 - step, 21, 3, 1, K)
        cv.rect(7 - step, 11, 2, 4, shirt)
        cv.rect(7 - step, 15, 2, 1, SKIN)
        if hat is not None:
            cv.rect(4, 0, 8, 3, hat)
            cv.rect(10, 3, 4, 1, hat)
    else:
        back = d == 1
        cv.rect(4, 3, 8, 8, SKIN)
        cv.set(4, 3, CLR)
        cv.set(11, 3, CLR)
        cv.rect(3, 1, 10, 4, hair)
        cv.rect(3, 5, 1, 4, hair)
        cv.rect(12, 5, 1, 4, hair)
        if style == "long":
            cv.rect(3, 5, 2, 9, hair)
            cv.rect(11, 5, 2, 9, hair)
        if style == "bun":
            cv.circ(7.5, 0.5, 2, hair)
        if back:
            cv.rect(4, 3, 8, 8, hair)
            if style == "long":
                cv.rect(3, 3, 10, 11, hair)
        else:
            cv.set(6, 7, K)
            cv.set(9, 7, K)
            cv.set(5, 8, PINK)
            cv.set(10, 8, PINK)
        cv.rect(4, 11, 8, 5, shirt)
        cv.rect(3, 11, 1, 3 + max(0, step), shirt)
        cv.rect(12, 11, 1, 3 + max(0, -step), shirt)
        cv.set(3, 14 + max(0, step), SKIN)
        cv.set(12, 14 + max(0, -step), SKIN)
        if kind == "skirt":
            cv.rect(4, 16, 8, 3, bottom)
            cv.rect(5, 19, 2, 2 - (step == 1), SKIN)
            cv.rect(9, 19, 2, 2 - (step == -1), SKIN)
        else:
            cv.rect(5, 16, 3, 5 - (step == 1), bottom)
            cv.rect(8, 16, 3, 5 - (step == -1), bottom)
        cv.rect(5, 21 - (step == 1), 2, 1, K)
        cv.rect(9, 21 - (step == -1), 2, 1, K)
        if hat is not None:
            cv.rect(3, 0, 10, 3, hat)
            if not back:
                cv.rect(3, 3, 10, 1, hat)
    cv.outline()


# ------------------------------------------------------------ props
SPR = {
    "tree": (0, 128, 32, 40),
    "pine": (32, 128, 24, 40),
    "bush": (56, 144, 16, 16),
    "rock": (72, 148, 16, 12),
    "weed": (88, 152, 8, 8),
    "shell": (96, 152, 8, 8),
    "flower_r": (104, 152, 8, 8),
    "flower_y": (112, 152, 8, 8),
    "orange": (120, 152, 8, 8),
    "apple": (128, 152, 8, 8),
    "peach": (136, 152, 8, 8),
    "coin": (144, 152, 8, 8),
    "house_r": (0, 176, 48, 48),
    "house_b": (48, 176, 48, 48),
    "house_g": (96, 176, 48, 48),
    "house_p": (144, 176, 48, 48),
    "shop": (192, 176, 56, 48),
}


def build_props(img):
    cv = Canvas(32, 40)
    cv.rect(13, 22, 6, 17, TRK)
    cv.rect(16, 22, 3, 17, TRKD)
    cv.circ(16, 14, 12.5, LEAF)
    cv.circ(15, 12, 11, GR)
    cv.circ(12, 9, 5, GRL)
    cv.circ(7, 18, 4, GR)
    cv.circ(25, 17, 4.5, LEAF)
    cv.outline()
    cv.put(img, *SPR["tree"][:2])

    cv = Canvas(24, 40)
    cv.rect(10, 31, 4, 8, TRK)
    for i, (y, hw) in enumerate(((4, 3), (10, 6), (17, 8), (24, 10))):
        for j in range(8):
            w = int(hw * (j + 2) / 9)
            cv.rect(12 - w, y + j, w * 2, 1, LEAF if j > 5 else GRD)
        cv.rect(12 - 1, y, 2, 2, GR)
    cv.outline()
    cv.put(img, *SPR["pine"][:2])

    cv = Canvas(16, 16)
    cv.circ(8, 10, 6, LEAF)
    cv.circ(7, 9, 5, GR)
    cv.circ(5, 7, 2, GRL)
    cv.set(10, 8, PINK)
    cv.set(6, 11, PINK)
    cv.outline()
    cv.put(img, *SPR["bush"][:2])

    cv = Canvas(16, 12)
    cv.circ(8, 8, 6, GRYD)
    cv.circ(7, 7, 5, GRY)
    cv.rect(4, 4, 3, 2, CREAM)
    cv.rect(0, 11, 16, 1, CLR)
    cv.outline()
    cv.put(img, *SPR["rock"][:2])

    cv = Canvas(8, 8)
    for x, h in ((1, 4), (3, 6), (5, 5), (6, 3)):
        cv.rect(x, 8 - h, 1, h, GRD)
    cv.set(2, 4, GR)
    cv.set(4, 3, GR)
    cv.put(img, *SPR["weed"][:2])

    cv = Canvas(8, 8)
    cv.circ(4, 5, 3, PINK)
    for x in (2, 4, 6):
        cv.rect(x, 3, 1, 4, CREAM)
    cv.rect(3, 7, 2, 1, PINK)
    cv.outline()
    cv.put(img, *SPR["shell"][:2])

    for key, col in (("flower_r", RED), ("flower_y", YEL)):
        cv = Canvas(8, 8)
        cv.rect(3, 4, 1, 4, GRD)
        cv.set(4, 6, GR)
        cv.circ(3.5, 2.5, 2, col)
        cv.set(3, 2, CREAM)
        cv.put(img, *SPR[key][:2])

    for key, col in (("orange", ORG), ("apple", RED), ("peach", PEACH), ("coin", YEL)):
        cv = Canvas(8, 8)
        cv.circ(3.5, 4.5, 3, col)
        cv.set(2, 3, CREAM)
        if key != "coin":
            cv.rect(4, 0, 1, 2, TRKD)
            cv.set(5, 1, GR)
        else:
            cv.rect(3, 3, 1, 3, ORG)
        cv.outline()
        cv.put(img, *SPR[key][:2])

    for key, roof in (("house_r", ROOF), ("house_b", BLUE), ("house_g", GRD), ("house_p", PURP)):
        cv = Canvas(48, 48)
        cv.rect(6, 24, 36, 23, CREAM)
        cv.rect(6, 44, 36, 3, SANDD)
        cv.rect(33, 4, 5, 10, GRYD)
        for j in range(20):
            w = 10 + j
            cv.rect(24 - w, 6 + j, w * 2, 1, roof if j % 4 else K)
        cv.rect(2, 24, 44, 2, K)
        cv.rect(20, 31, 9, 16, TRK)
        cv.set(27, 39, YEL)
        cv.rect(9, 29, 8, 7, SHAL)
        cv.rect(12, 29, 1, 7, CREAM)
        cv.rect(9, 32, 8, 1, CREAM)
        cv.rect(32, 29, 8, 7, SHAL)
        cv.rect(35, 29, 1, 7, CREAM)
        cv.rect(32, 32, 8, 1, CREAM)
        cv.rect(10, 37, 6, 2, RED if roof != ROOF else YEL)
        cv.outline()
        cv.put(img, *SPR[key][:2])

    cv = Canvas(56, 48)
    cv.rect(4, 22, 48, 25, CREAM)
    for i in range(8):
        cv.rect(2 + i * 7, 14, 7, 9, ORG if i % 2 else CREAM)
    cv.rect(2, 22, 52, 2, SANDD)
    cv.rect(10, 2, 36, 11, TRK)
    cv.rect(12, 4, 32, 7, PAPER)
    cv.rect(8, 34, 40, 4, TRK)
    cv.rect(8, 38, 40, 9, TRKD)
    for x, k in ((13, "orange"), (22, "apple"), (31, "shell"), (40, "peach")):
        cv.circ(x, 31, 2.5, ITEMS[k][1])
    cv.outline()
    cv.put(img, *SPR["shop"][:2])
    img.text(SPR["shop"][0] + 18, SPR["shop"][1] + 5, "SHOP", RED)


def build_tiles(img, phase=0):
    rnd = random.Random(3)

    def tile(t, base, specks):
        u = (t % 32) * 8
        img.rect(u, 0, 8, 8, base)
        for c, n in specks:
            for _ in range(n):
                img.pset(u + rnd.randrange(8), rnd.randrange(8), c)

    tile(T_SAND, SAND, [(SANDD, 6), (CREAM, 3)])
    tile(T_GRASS, GR, [(GRL, 4), (GRD, 3)])
    tile(T_GRASS2, GR, [(GRD, 6), (GRL, 2)])
    tile(T_GRASS3, GR, [(GRL, 3), (YEL, 1), (CREAM, 1)])
    tile(T_PATH, DIRT, [(SANDD, 6), (TRK, 2)])
    img.rect(T_BRIDGE * 8, 0, 8, 8, TRK)
    for y in (2, 5):
        img.line(T_BRIDGE * 8, y, T_BRIDGE * 8 + 7, y, TRKD)
    img.rect(T_PLAZA * 8, 0, 8, 8, CREAM)
    img.rectb(T_PLAZA * 8, 0, 8, 8, SANDD)
    draw_water(img, phase)


def draw_water(img, phase):
    for t, base, hi in ((T_DEEP, SEA, SHAL), (T_SEA, SEA, SHAL), (T_SHORE, SHAL, FOAM)):
        u = t * 8
        img.rect(u, 0, 8, 8, base)
        for y in (1, 5):
            x = (phase + y * 2 + t * 3) % 8
            img.pset(u + x, y, hi)
            img.pset(u + (x + 1) % 8, y, hi)
    img.rect(T_DEEP * 8, 0, 8, 8, DSEA)
    x = phase % 8
    img.pset(x, 3, SEA)
    img.pset((x + 1) % 8, 3, SEA)


# ------------------------------------------------------------ world
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


RIVER = [(20, 6), (22, 13), (27, 18), (32, 22), (38, 25), (46, 28)]
PLAZA = (23, 27)
HOUSES = [  # (sprite, tile x, tile y, owner)
    ("house_r", 24, 35, "player"),
    ("house_p", 14, 31, "haruka"),
    ("house_b", 31, 32, "minato"),
    ("house_g", 26, 10, "gen"),
]
SHOP = (17, 23)


def gen_map():
    rnd = random.Random(7)
    grid = [[T_DEEP] * MAP_N for _ in range(MAP_N)]
    c = MAP_N / 2
    for y in range(MAP_N):
        for x in range(MAP_N):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            r = math.hypot(dx, dy)
            th = math.atan2(dy, dx)
            R = 17.5 + 2.2 * math.sin(3 * th + 1) + 1.3 * math.sin(5 * th + 2)
            if r > R + 3:
                t = T_DEEP
            elif r > R + 1.2:
                t = T_SEA
            elif r > R:
                t = T_SHORE
            elif r > R - 2.6:
                t = T_SAND
            else:
                t = rnd.choice((T_GRASS, T_GRASS, T_GRASS2, T_GRASS3))
            grid[y][x] = t
    for y in range(MAP_N):
        for x in range(MAP_N):
            if grid[y][x] in GRASSY or grid[y][x] == T_SAND:
                d = min(seg_dist(x + .5, y + .5, *RIVER[i], *RIVER[i + 1]) for i in range(len(RIVER) - 1))
                if d < 1.3:
                    grid[y][x] = T_SEA

    def path(a, b):
        (ax, ay), (bx, by) = a, b
        n = max(abs(bx - ax), abs(by - ay)) * 2 + 1
        for i in range(n + 1):
            x = round(ax + (bx - ax) * i / n)
            y = round(ay + (by - ay) * i / n)
            for ox in (0, 1):
                if grid[y][x + ox] == T_SEA:
                    grid[y][x + ox] = T_BRIDGE
                elif grid[y][x + ox] in GRASSY:
                    grid[y][x + ox] = T_PATH

    for _, hx, hy, _ in HOUSES:
        path(PLAZA, (hx - 1, hy + 1))
    path(PLAZA, (SHOP[0] - 1, SHOP[1] + 1))
    path(PLAZA, (PLAZA[0], 39))
    for y in range(-2, 3):
        for x in range(-3, 4):
            if x * x / 9 + y * y / 4 <= 1.2:
                grid[PLAZA[1] + y][PLAZA[0] + x] = T_PLAZA
    return grid


# ------------------------------------------------------------ dialog text
TALK = {
    "haruka": ("ハルカ", [
        "あ、こんにちは！\nきょうも いい てんきだね。",
        "はなの においって\nなんだか おちつくよね。",
        "うみべで かいがらを\nさがすのが すきなの。",
    ]),
    "minato": ("ミナト", [
        "よう！ しまの くらしには\nなれたか？",
        "きを ゆらすと\nくだものが おちてくるぜ。",
        "ざっそうも ちりつもで\nおかねに なるんだ。",
    ]),
    "gen": ("ゲンさん", [
        "ふぉっふぉっ。\nわかいもんは げんきじゃのう。",
        "かわの むこうは\nしずかで いいところじゃ。",
        "くだものは しばらくすると\nまた みのるぞい。",
    ]),
}
SHOP_GREET = "いらっしゃいませ！\nなにか うっていきますか？"


class Actor:
    def __init__(self, name, x, y):
        self.name = name
        self.x, self.y = x, y
        self.home = (x, y)
        self.dir = 0
        self.anim = 0
        self.moving = False
        self.target = None
        self.wait = random.randint(30, 120)


class Game:
    def __init__(self):
        pyxel.init(W, H, title="ぽかぽか島ぐらし", fps=30)
        pyxel.colors[:] = PALETTE
        self.font = pyxel.Font("assets/umplus_j10r.bdf")
        img1 = pyxel.images[1]
        img1.cls(CLR)
        for name, spec in CHARS.items():
            for d in range(3):
                for f in range(3):
                    cv = Canvas(CW, CH)
                    draw_char(cv, spec, d, f)
                    cv.put(img1, (d * 3 + f) * CW, CHAR_ROW[name] * CH)
        build_props(img1)
        build_tiles(pyxel.images[0])
        self.grid = gen_map()
        tm = pyxel.tilemaps[0]
        tm.imgsrc = 0
        for y in range(MAP_N):
            for x in range(MAP_N):
                tm.pset(x, y, (self.grid[y][x], 0))
        self.setup_sound()
        self.reset()
        pyxel.run(self.update, self.draw)

    # ------------------------------------------------------- setup
    def setup_sound(self):
        s = pyxel.sounds
        s[0].set("c3e3g3c4", "p", "5", "n", 4)
        s[1].set("c1c1c1c1c1", "n", "54321", "n", 3)
        s[2].set("a3", "t", "3", "n", 2)
        s[3].set("e3g3c4e4g4", "s", "4", "n", 5)
        s[4].set("c2", "t", "3", "f", 4)
        s[10].set(
            "e3re3d3 c3rg2r a2c3d3e3 d3rrr e3re3g3 a3rg3e3 d3rc3d3 c3rrr",
            "p", "3", "nnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnfnnnnnnnnf", 24)
        s[11].set(
            "c2g2e2g2 a1e2c2e2 f1c2a1c2 g1d2b1d2 c2g2e2g2 a1e2c2e2 f1c2g1d2 c2g1c2r",
            "t", "4", "n", 24)
        pyxel.musics[0].set([10], [11])

    def reset(self):
        rnd = random.Random(11)
        self.state = "title"
        self.t = 0
        self.coins = 0
        self.bag = {k: 0 for k in ITEMS}
        hx, hy = HOUSES[0][1], HOUSES[0][2]
        self.player = Actor("player", hx * 8 - 4, hy * 8 + 14)
        self.player.dir = 0
        self.npcs = [Actor(o, hx * 8 + 2, hy * 8 + 16) for _, hx, hy, o in HOUSES[1:]]
        self.keeper = Actor("tsumugi", SHOP[0] * 8, SHOP[1] * 8 + 12)
        self.keeper.home = None
        self.objs = []
        for spr, hx, hy, owner in HOUSES:
            self.objs.append({"k": "house", "spr": spr, "x": hx * 8, "y": hy * 8, "owner": owner})
        self.objs.append({"k": "shop", "spr": "shop", "x": SHOP[0] * 8, "y": SHOP[1] * 8})
        fruits = ["orange"] * 4 + ["apple"] * 3 + ["peach"] * 2
        tries = 0
        while tries < 3000 and sum(o["k"] in ("tree", "pine") for o in self.objs) < 34:
            tries += 1
            tx, ty = rnd.randrange(MAP_N), rnd.randrange(MAP_N)
            if self.grid[ty][tx] not in GRASSY or not self.clear_spot(tx * 8 + 4, ty * 8 + 6, 14):
                continue
            if fruits:
                f = fruits.pop()
                self.objs.append({"k": "tree", "x": tx * 8 + 4, "y": ty * 8 + 6, "fruit": f, "n": 3, "regrow": 0, "shake": 0})
            else:
                k = rnd.choice(("tree", "pine", "pine"))
                self.objs.append({"k": k, "x": tx * 8 + 4, "y": ty * 8 + 6, "fruit": None, "n": 0, "regrow": 0, "shake": 0})
        for k, n in (("bush", 10), ("rock", 5), ("flower_r", 14), ("flower_y", 14)):
            for _ in range(n):
                self.spawn(k, rnd)
        for _ in range(14):
            self.spawn("weed", rnd)
        for _ in range(7):
            self.spawn("shell", rnd)
        self.cam_x = self.player.x
        self.cam_y = self.player.y + CAM_D
        self.dialog = None
        self.toast = None
        self.toast_t = 0
        self.focus = None

    def clear_spot(self, x, y, r):
        for o in self.objs:
            rr = r + (26 if o["k"] in ("house", "shop") else 0)
            if abs(o["x"] - x) < rr and abs(o["y"] - y) < rr * 0.8 + (14 if o["k"] in ("house", "shop") else 0):
                return False
        tx, ty = int(x // 8), int(y // 8)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if self.tile_at((tx + dx) * 8, (ty + dy) * 8) in (T_PATH, T_PLAZA, T_BRIDGE, T_SEA):
                    return False
        return True

    def spawn(self, k, rnd=random):
        want = T_SAND if k == "shell" else None
        for _ in range(300):
            tx, ty = rnd.randrange(MAP_N), rnd.randrange(MAP_N)
            t = self.grid[ty][tx]
            if (want is not None and t != want) or (want is None and t not in GRASSY):
                continue
            x, y = tx * 8 + rnd.randrange(1, 7), ty * 8 + rnd.randrange(1, 7)
            if not self.clear_spot(x, y, 7):
                continue
            if math.hypot(x - self.player.x, y - self.player.y) < 20:
                continue
            self.objs.append({"k": k, "x": x, "y": y})
            return

    # ------------------------------------------------------- input
    @staticmethod
    def held(*keys):
        return any(pyxel.btn(k) for k in keys)

    @staticmethod
    def pressed(*keys):
        return any(pyxel.btnp(k) for k in keys)

    def btn_a(self):
        return self.pressed(pyxel.KEY_Z, pyxel.KEY_SPACE, pyxel.KEY_RETURN, pyxel.GAMEPAD1_BUTTON_A,
                            pyxel.GAMEPAD1_BUTTON_X, pyxel.GAMEPAD1_BUTTON_Y)

    def btn_b(self):
        return self.pressed(pyxel.KEY_X, pyxel.KEY_BACKSPACE, pyxel.GAMEPAD1_BUTTON_B)

    def dpad(self):
        dx = dy = 0
        if self.held(pyxel.KEY_LEFT, pyxel.KEY_A, pyxel.GAMEPAD1_BUTTON_DPAD_LEFT):
            dx -= 1
        if self.held(pyxel.KEY_RIGHT, pyxel.KEY_D, pyxel.GAMEPAD1_BUTTON_DPAD_RIGHT):
            dx += 1
        if self.held(pyxel.KEY_UP, pyxel.KEY_W, pyxel.GAMEPAD1_BUTTON_DPAD_UP):
            dy -= 1
        if self.held(pyxel.KEY_DOWN, pyxel.KEY_S, pyxel.GAMEPAD1_BUTTON_DPAD_DOWN):
            dy += 1
        return dx, dy

    # ------------------------------------------------------- world queries
    def tile_at(self, x, y):
        tx, ty = int(x // 8), int(y // 8)
        if 0 <= tx < MAP_N and 0 <= ty < MAP_N:
            return self.grid[ty][tx]
        return T_DEEP

    def blocked(self, x, y, me=None):
        if self.tile_at(x, y) not in WALKABLE:
            return True
        for o in self.objs:
            k = o["k"]
            if k in ("house", "shop"):
                hw = 21 if k == "house" else 25
                if o["x"] - hw < x < o["x"] + hw and o["y"] - 18 < y < o["y"] + 2:
                    return True
            elif k in ("tree", "pine", "rock", "bush"):
                if (o["x"] - x) ** 2 + ((o["y"] - y) * 1.4) ** 2 < 25:
                    return True
        for a in self.npcs + [self.keeper, self.player]:
            if a is not me and (a.x - x) ** 2 + (a.y - y) ** 2 < 30:
                return True
        return False

    def move_actor(self, a, dx, dy, speed):
        n = math.hypot(dx, dy)
        a.moving = n > 0
        if not n:
            return False
        dx, dy = dx / n * speed, dy / n * speed
        if abs(dx) > abs(dy) + 0.01:
            a.dir = 2 if dx > 0 else 3
        else:
            a.dir = 0 if dy > 0 else 1
        moved = False
        if not self.blocked(a.x + dx, a.y, a):
            a.x += dx
            moved = True
        if not self.blocked(a.x, a.y + dy, a):
            a.y += dy
            moved = True
        a.anim += speed
        return moved

    # ------------------------------------------------------- update
    def update(self):
        self.t += 1
        if self.t % 12 == 0:
            draw_water(pyxel.images[0], self.t // 12)
        if self.state == "title":
            self.cam_x = MAP_N * 4 + math.sin(self.t / 200) * 60
            self.cam_y = MAP_N * 4 + 60 + math.cos(self.t / 200) * 30
            if self.btn_a():
                self.state = "play"
                pyxel.playm(0, loop=True)
                self.say_toast("十字キーで いどう / Aで しらべる")
            return
        self.update_world()
        if self.dialog:
            self.update_dialog()
            return
        p = self.player
        dx, dy = self.dpad()
        run = self.held(pyxel.KEY_SHIFT, pyxel.KEY_X, pyxel.GAMEPAD1_BUTTON_B)
        self.move_actor(p, dx, dy, 1.5 if run else 0.9)
        if p.moving and int(p.anim) % 10 == 0 and self.t % 2 == 0:
            pyxel.play(3, 4)
        fx, fy = [(0, 1), (0, -1), (1, 0), (-1, 0)][p.dir]
        ax, ay = p.x + fx * 7, p.y + fy * 7
        best, bd = None, 15
        for o in self.objs:
            if o["k"] in ("tree", "weed", "shell", "item", "house", "shop"):
                oy = o["y"] + (3 if o["k"] in ("house", "shop") else 0)
                ox = o["x"] - 4 if o["k"] == "house" else o["x"]
                d = math.hypot(o["x"] - ax if o["k"] != "house" else ox - ax, oy - ay)
                if o["k"] == "tree" and o["fruit"] is None:
                    continue
                if o["k"] in ("item", "weed", "shell"):
                    d -= 14  # things on the ground win over the tree above them
                if d < bd:
                    best, bd = o, d
        for a in self.npcs + [self.keeper]:
            d = math.hypot(a.x - ax, a.y - ay)
            if d < bd + 2:
                best, bd = a, d
        self.focus = best
        if self.btn_a() and best is not None:
            self.interact(best)

    def update_world(self):
        for o in self.objs:
            if o["k"] == "tree":
                if o["shake"]:
                    o["shake"] -= 1
                if o["fruit"] and o["n"] < 3:
                    o["regrow"] += 1
                    if o["regrow"] > 900:
                        o["n"], o["regrow"] = 3, 0
        if self.t % 450 == 0:
            if sum(o["k"] == "weed" for o in self.objs) < 14:
                self.spawn("weed")
            if sum(o["k"] == "shell" for o in self.objs) < 7:
                self.spawn("shell")
        for a in self.npcs:
            if self.dialog and self.dialog.get("who") is a:
                a.moving = False
                continue
            if a.target is None:
                a.moving = False
                a.wait -= 1
                if a.wait <= 0:
                    hx, hy = a.home
                    a.target = (hx + random.uniform(-48, 48), hy + random.uniform(0, 48))
                    a.wait = 60
            else:
                tx, ty = a.target
                dx, dy = tx - a.x, ty - a.y
                if math.hypot(dx, dy) < 2 or a.wait <= 0:
                    a.target, a.wait = None, random.randint(60, 200)
                else:
                    if not self.move_actor(a, dx, dy, 0.45):
                        a.wait -= 4
                    a.wait -= 0.2
        if self.toast_t:
            self.toast_t -= 1

    def say_toast(self, msg):
        self.toast, self.toast_t = msg, 90

    def bag_count(self):
        return sum(self.bag.values())

    def take(self, kind, o=None):
        if self.bag_count() >= BAG_MAX:
            self.say_toast("ポケットが いっぱい！")
            return False
        self.bag[kind] += 1
        if o is not None:
            self.objs.remove(o)
        pyxel.play(1, 0)
        self.say_toast(ITEMS[kind][0] + " を てにいれた！")
        return True

    def interact(self, o):
        if isinstance(o, Actor):
            fx, fy = self.player.x - o.x, self.player.y - o.y
            o.dir = (2 if fx > 0 else 3) if abs(fx) > abs(fy) else (0 if fy > 0 else 1)
            if o is self.keeper:
                self.open_dialog("ツムギ", o, SHOP_GREET, menu=["ぜんぶ うる", "やめておく"])
            else:
                name, lines = TALK[o.name]
                text = random.choice(lines)
                if self.bag_count() >= BAG_MAX and random.random() < 0.5:
                    text = "ポケット ぱんぱんだね！\nおみせで うってきたら？"
                self.open_dialog(name, o, text)
            return
        k = o["k"]
        if k == "tree":
            o["shake"] = 16
            pyxel.play(2, 1)
            if o["n"] > 0:
                for i in range(o["n"]):
                    self.objs.append({"k": "item", "item": o["fruit"],
                                      "x": o["x"] + (i - 1) * 9 + random.uniform(-1, 1),
                                      "y": o["y"] + 4 + (i % 2) * 3,
                                      "drop": 14 + i * 3})
                o["n"] = 0
                self.say_toast(ITEMS[o["fruit"]][0] + " が おちてきた！")
            else:
                self.say_toast("なにも おちてこない…")
        elif k == "weed":
            self.take("weed", o)
        elif k == "shell":
            self.take("shell", o)
        elif k == "item":
            self.take(o["item"], o)
        elif k == "house":
            if o["owner"] == "player":
                self.open_dialog(None, None, "じぶんの いえだ。\nなかは まだ からっぽ。")
            else:
                self.open_dialog(None, None, TALK[o["owner"]][0] + " の いえだ。\nるすの ようだ…")
        elif k == "shop":
            self.open_dialog(None, None, "おみせだ。\nみせばんの ツムギさんに はなしかけよう。")

    # ------------------------------------------------------- dialog
    def open_dialog(self, name, who, text, menu=None):
        self.dialog = {"name": name, "who": who, "text": text, "shown": 0, "menu": menu, "sel": 0}

    def update_dialog(self):
        d = self.dialog
        if d["shown"] < len(d["text"]):
            d["shown"] += 1
            if d["shown"] % 3 == 0 and d["name"]:
                pyxel.play(2, 2)
            if self.btn_a():
                d["shown"] = len(d["text"])
            return
        if d["menu"]:
            _, dy = self.dpad()
            if self.pressed(pyxel.KEY_UP, pyxel.KEY_DOWN, pyxel.GAMEPAD1_BUTTON_DPAD_UP, pyxel.GAMEPAD1_BUTTON_DPAD_DOWN):
                d["sel"] = (d["sel"] + (1 if dy > 0 else -1)) % len(d["menu"])
            if self.btn_b():
                d["sel"] = len(d["menu"]) - 1
                self.dialog = None
            elif self.btn_a():
                choice = d["sel"]
                if choice == 0:
                    total = sum(ITEMS[k][2] * n for k, n in self.bag.items())
                    if total:
                        self.coins += total
                        self.bag = {k: 0 for k in ITEMS}
                        pyxel.play(1, 3)
                        self.open_dialog("ツムギ", d["who"], f"ぜんぶで {total}コイン に\nなりました！ まいどー♪")
                    else:
                        self.open_dialog("ツムギ", d["who"], "あら、うるものが\nないみたいですね。")
                else:
                    self.open_dialog("ツムギ", d["who"], "また きてくださいね！")
        elif self.btn_a() or self.btn_b():
            self.dialog = None

    # ------------------------------------------------------- render helpers
    def project(self, x, y, z=0.0):
        dx, dy, dz = x - self.cam_x, y - self.cam_y, z - CAM_H
        a = math.radians(PITCH)
        sa, ca = math.sin(a), math.cos(a)
        depth = -dy * sa - dz * ca
        if depth < 4:
            return None
        up = -dy * ca + dz * sa
        return W / 2 + FOCAL * dx / depth - 0.5, H / 2 - FOCAL * up / depth, depth

    def sprite_at(self, sx, sy, s, u, v, w, h, flip=False, xoff=0.0):
        cx = sx + xoff * s
        cy = sy - h * s / 2
        pyxel.blt(cx - w / 2, cy - h / 2, 1, u, v, -w if flip else w, h, CLR, scale=s)

    def shadow(self, sx, sy, s, w):
        pyxel.dither(0.5)
        pyxel.elli(sx - w * s / 2, sy - 2 * s, w * s, 4 * s, K)
        pyxel.dither(1.0)

    def draw_actor(self, a, sx, sy, s):
        self.shadow(sx, sy, s, 10)
        d = a.dir
        f = 0 if not a.moving else (1 + int(a.anim / 5) % 2)
        col = {0: 0, 1: 1, 2: 2, 3: 2}[d]
        u = (col * 3 + f) * CW
        v = CHAR_ROW[a.name] * CH
        self.sprite_at(sx, sy + 1 * s, s, u, v, CW, CH, flip=(d == 3))

    def draw_obj(self, o, sx, sy, s):
        k = o["k"]
        if k in ("tree", "pine"):
            u, v, w, h = SPR[k]
            self.shadow(sx, sy, s, 18)
            jit = math.sin(o["shake"] * 1.7) * 1.5 if o["shake"] else 0
            self.sprite_at(sx, sy, s, u, v, w, h, xoff=jit)
            if k == "tree" and o["fruit"] and o["n"]:
                col = ITEMS[o["fruit"]][1]
                for fx, fy in [(9, 13), (21, 9), (17, 20)][:o["n"]]:
                    px, py = sx + (fx - 16 + jit) * s, sy - (40 - fy) * s
                    r = max(1.0, 1.8 * s)
                    pyxel.circ(px, py, r, col)
                    pyxel.circb(px, py, r, K)
        elif k == "item":
            u, v, w, h = SPR[o["item"]]
            lift = 0
            if o.get("drop"):
                o["drop"] -= 1
                lift = o["drop"] * 1.5
            self.shadow(sx, sy, s, 6)
            self.sprite_at(sx, sy - lift * s, s, u, v, w, h)
        elif k in SPR or k in ("house", "shop"):
            spr = o.get("spr", k)
            u, v, w, h = SPR[spr]
            if k in ("house", "shop"):
                self.shadow(sx, sy, s, w - 6)
            elif k in ("rock", "bush"):
                self.shadow(sx, sy, s, w - 2)
            self.sprite_at(sx, sy, s, u, v, w, h)

    # ------------------------------------------------------- draw
    def draw(self):
        if self.state == "play":
            tx, ty = self.player.x, self.player.y + CAM_D
            self.cam_x += (tx - self.cam_x) * 0.15
            self.cam_y += (ty - self.cam_y) * 0.15
        pyxel.cls(DSEA)
        pyxel.bltm3d(0, 0, W, H, 0, (self.cam_x, self.cam_y, CAM_H), (PITCH, 0, 0), fov=FOV)
        # soft haze near the far edge
        pyxel.dither(0.35)
        pyxel.rect(0, 0, W, 10, FOAM)
        pyxel.dither(0.18)
        pyxel.rect(0, 10, W, 8, FOAM)
        pyxel.dither(1.0)

        items = []
        for o in self.objs:
            p = self.project(o["x"], o["y"])
            if p and -60 < p[0] < W + 60 and p[1] > -10 and p[2] < 320:
                items.append((p[2], 0, o, p))
        actors = self.npcs + [self.keeper]
        if self.state == "play":
            actors = actors + [self.player]
        for a in actors:
            p = self.project(a.x, a.y)
            if p and -30 < p[0] < W + 30 and p[1] > -10:
                items.append((p[2], 1, a, p))
        items.sort(key=lambda e: -e[0])
        for _, kind, o, (sx, sy, depth) in items:
            s = FOCAL / depth
            if kind:
                self.draw_actor(o, sx, sy, s)
            else:
                self.draw_obj(o, sx, sy, s)

        if self.state == "title":
            self.draw_title()
            return
        if self.focus is not None and not self.dialog:
            f = self.focus
            fx, fy = (f.x, f.y - 22) if isinstance(f, Actor) else (f["x"], f["y"])
            if not isinstance(f, Actor):
                fy -= {"tree": 44, "house": 50, "shop": 50}.get(f["k"], 10)
            p = self.project(fx, fy, 0)
            if p:
                bob = math.sin(self.t / 5) * 1.5
                x, y = p[0], p[1] - 4 + bob
                pyxel.tri(x - 3, y - 3, x + 3, y - 3, x, y + 1, YEL)
                pyxel.trib(x - 3, y - 3, x + 3, y - 3, x, y + 1, K)
        self.draw_hud()
        if self.dialog:
            self.draw_dialog()

    def text(self, x, y, s, col, border=None):
        if border is not None:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
                pyxel.text(x + dx, y + dy, s, border, self.font)
        pyxel.text(x, y, s, col, self.font)

    def panel(self, x, y, w, h, col=PAPER):
        pyxel.rect(x + 1, y, w - 2, h, col)
        pyxel.rect(x, y + 1, w, h - 2, col)
        pyxel.line(x + 1, y, x + w - 2, y, K)
        pyxel.line(x + 1, y + h - 1, x + w - 2, y + h - 1, K)
        pyxel.line(x, y + 1, x, y + h - 2, K)
        pyxel.line(x + w - 1, y + 1, x + w - 1, y + h - 2, K)

    def draw_hud(self):
        self.panel(3, 3, 52, 14)
        pyxel.blt(6, 6, 1, *SPR["coin"], CLR)
        self.text(16, 5, f"{self.coins}", K)
        n = self.bag_count()
        bw = 8 + 9 * sum(1 for k in ITEM_ORDER if self.bag[k]) + 34
        x = W - 3 - bw
        self.panel(x, 3, bw, 14)
        x += 4
        for k in ITEM_ORDER:
            if self.bag[k]:
                pyxel.blt(x, 6, 1, *SPR[k], CLR)
                x += 9
        self.text(x + 2, 5, f"{n}/{BAG_MAX}", RED if n >= BAG_MAX else K)
        if self.toast_t and not self.dialog:
            w = self.font.text_width(self.toast) + 12
            y = 22 if self.toast_t > 10 else 22 - (10 - self.toast_t)
            self.panel((W - w) // 2, y, w, 15, CREAM)
            self.text((W - w) // 2 + 6, y + 3, self.toast, K)

    def draw_dialog(self):
        d = self.dialog
        bx, by, bw, bh = 6, H - 48, W - 12, 42
        self.panel(bx, by, bw, bh)
        tx = bx + 8
        if d["who"] is not None:
            a = d["who"]
            pyxel.rect(bx + 5, by + 6, 22, 30, CREAM)
            pyxel.blt(bx + 8, by + 9, 1, 0, CHAR_ROW[a.name] * CH, CW, CH, CLR)
            tx = bx + 32
        if d["name"]:
            w = self.font.text_width(d["name"]) + 10
            self.panel(bx + 6, by - 9, w, 13, ORG)
            self.text(bx + 11, by - 7, d["name"], PAPER)
        self.text(tx, by + 8, d["text"][:d["shown"]], K)
        if d["shown"] >= len(d["text"]):
            if d["menu"]:
                mw = 70
                mx, my = W - mw - 8, by - 6 - 14 * len(d["menu"])
                self.panel(mx, my, mw, 14 * len(d["menu"]) + 4)
                for i, m in enumerate(d["menu"]):
                    self.text(mx + 12, my + 4 + i * 14, m, K)
                    if i == d["sel"]:
                        y = my + 8 + i * 14
                        pyxel.tri(mx + 4, y - 3, mx + 4, y + 3, mx + 8, y, ORG)
            elif self.t // 8 % 2:
                pyxel.tri(bx + bw - 12, by + bh - 9, bx + bw - 6, by + bh - 9, bx + bw - 9, by + bh - 5, ORG)

    def draw_title(self):
        title = "ぽかぽか島ぐらし"
        tw = self.font.text_width(title) * 2
        img = pyxel.images[2]
        img.cls(CLR)
        img.text(1, 1, title, K, self.font)
        img.text(2, 1, title, K, self.font)
        img.text(1, 0, title, RED, self.font)
        x0 = (W - tw) // 2
        self.panel(x0 - 12, 30, tw + 24, 34, PAPER)
        pyxel.blt(x0 + tw / 4, 40, 2, 0, 0, tw // 2 + 2, 12, CLR, scale=2)
        sub = "Pyxel 3D の しまぐらし"
        self.text((W - self.font.text_width(sub)) // 2, 70, sub, PAPER, K)
        if self.t // 15 % 2:
            msg = "Aボタン / Zキー で はじめる"
            self.text((W - self.font.text_width(msg)) // 2, H - 30, msg, YEL, K)


if __name__ == "__main__":
    Game()
