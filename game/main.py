"""ぽかぽか島ぐらし 3D - walk-around prototype built with pyxel.cube."""

import math
import random

import pyxel
from pyxel.cube import Camera, Mat4, Node, Primitive, Shading, Vec3

W, H = 192, 160
S = 8.0  # world units per tile
MAP_N = 48
GRASS_Y = 2.0
SAND_Y = 0.0
WATER_Y = -1.2
FLOOR_Y = -5.0
PERSON_SCALE = 0.72

# ---------------------------------------------------------------- palette
# 64 colors arranged as material ramps (light / base / shadow / deep), so
# shaded faces use a real darker tone instead of dithering. Clothing hues get
# full ramps too, ready for customization.
RAMPS = [
    # name: colors from light to dark
    ("K", [0x2B2238]),
    ("sea", [0xF4FBF6, 0x7FD3DD, 0x3E92CC, 0x255F9A, 0x1B4A80]),
    ("sand", [0xFAEBC0, 0xEED49A, 0xC9A66E, 0xA8844F]),
    ("green", [0xA8DA6C, 0x6FBF57, 0x45944A, 0x2C6B43, 0x1E4A33]),
    ("wood", [0xD9AE72, 0xB88B55, 0x9A6440, 0x5F3C2C]),
    ("skin", [0xFFE0C4, 0xF8CFAA, 0xDDA07E]),
    ("skin2", [0xC98A5E, 0x9C6440]),
    ("wall", [0xFFFBEF, 0xF6EDD6, 0xD5C3A4]),
    ("stone", [0xD3D7DC, 0xA7AEB6, 0x6E7484, 0x474B5A]),
    ("red", [0xF08A78, 0xE2543F, 0xA8363A]),
    ("orange", [0xF8C27A, 0xF29B38, 0xC06A26]),
    ("yellow", [0xFBE89A, 0xF6D44E, 0xC9A032]),
    ("teal", [0x9BE3CF, 0x3FB39A, 0x267C6E]),
    ("blue", [0x9DB8F0, 0x4F7ED0, 0x34529A, 0x2F3F78]),
    ("purple", [0xC2A6E8, 0x8D66C8, 0x5E4497]),
    ("pink", [0xFBC6D6, 0xF39BB8, 0xC86A8C]),
    ("hair", [0x9A6A48, 0x6E4630, 0x4A2E22]),
    ("blond", [0xE8C070, 0xB88E48]),
    ("black", [0x4A4058, 0x3A2F42]),
    ("extra", [0xFFB38A, 0xBFE6F5, 0x2A3F66, 0x9ED84A]),
]
PALETTE = [c for _, cols in RAMPS for c in cols]
NCOL = len(PALETTE)
assert NCOL == 64, NCOL
(K,
 FOAM, SHAL, SEA, DSEA, DDSEA,
 SANDL, SAND, SANDD, SANDDD,
 GRL, GR, GRD, LEAF, LEAFD,
 DIRT, DIRTD, TRK, TRKD,
 SKINL, SKIN, SKIND, SKIN2, SKIN2D,
 CREAML, CREAM, CREAMD,
 GRYL, GRY, GRYD, GRYDD,
 REDL, RED, REDD,
 ORGL, ORG, ORGD,
 YELL, YEL, YELD,
 TEALL, TEAL, TEALD,
 BLUEL, BLUE, BLUED, NAVY,
 PURPL, PURP, PURPD,
 PINKL, PINK, PINKD,
 HAIRL, HAIR, HAIRD,
 BLOND, BLONDD,
 SOFTK, HAIRK,
 PEACH, SKY, NIGHT, LIME) = range(NCOL)
ROOF, PAPER = RED, FOAM
# color -> its shadow tone: the next darker color in its ramp
SHADE = {K: K}
_i = 0
for _name, _cols in RAMPS:
    for _j in range(len(_cols)):
        SHADE[_i + _j] = _i + min(_j + 1, len(_cols) - 1)
    _i += len(_cols)
SHADE.update({TRKD: K, LEAFD: K, HAIRK: K, GRYDD: K, NAVY: K, PURPD: NAVY,
              REDD: TRKD, ORGD: TRKD, YELD: ORGD, PINKD: REDD, SKIND: SKIN2,
              SKIN2D: TRKD, CREAMD: SANDDD, BLONDD: HAIRD, HAIRD: K, SOFTK: HAIRK,
              PEACH: ORG, SKY: SHAL, NIGHT: K, LIME: GR, TEALD: LEAF, BLUED: NAVY, SANDDD: TRK})

# --------------------------------------------------------------- map
T_DEEP, T_SEA, T_SHORE, T_SAND, T_GRASS, T_PATH, T_BRIDGE, T_PLAZA, T_RIVER = range(9)
WALKABLE = {T_SAND, T_GRASS, T_PATH, T_BRIDGE, T_PLAZA}

RIVER = [(20, 6), (22, 13), (27, 18), (32, 22), (38, 25), (46, 28)]
PLAZA = (23, 27)
HOUSES = [  # (roof color, tile x, tile y)
    (ROOF, 24, 34),
    (PURP, 14, 31),
    (BLUE, 31, 32),
    (GRD, 26, 10),
]
SHOP = (17, 22)


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def gen_map():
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
                t = T_GRASS
            grid[y][x] = t
    for y in range(MAP_N):
        for x in range(MAP_N):
            if grid[y][x] in (T_GRASS, T_SAND):
                d = min(seg_dist(x + .5, y + .5, *RIVER[i], *RIVER[i + 1]) for i in range(len(RIVER) - 1))
                if d < 1.3:
                    grid[y][x] = T_RIVER

    def path(a, b):
        (ax, ay), (bx, by) = a, b
        n = max(abs(bx - ax), abs(by - ay)) * 2 + 1
        for i in range(n + 1):
            x = round(ax + (bx - ax) * i / n)
            y = round(ay + (by - ay) * i / n)
            for ox in (0, 1):
                if grid[y][x + ox] == T_RIVER:
                    grid[y][x + ox] = T_BRIDGE
                elif grid[y][x + ox] == T_GRASS:
                    grid[y][x + ox] = T_PATH

    for _, hx, hy in HOUSES:
        path(PLAZA, (hx, hy + 2))
    path(PLAZA, (SHOP[0], SHOP[1] + 2))
    path(PLAZA, (PLAZA[0], 39))
    for y in range(-2, 3):
        for x in range(-3, 4):
            if x * x / 9 + y * y / 4 <= 1.2:
                grid[PLAZA[1] + y][PLAZA[0] + x] = T_PLAZA
    return grid


def tile_height(t):
    if t in (T_GRASS, T_PATH, T_PLAZA, T_BRIDGE):
        return GRASS_Y
    if t == T_SAND:
        return SAND_Y
    return FLOOR_Y


# --------------------------------------------------------- mesh building
class MeshBuilder:
    """Collects flat-colored quads into one Primitive (colors come from a palette strip)."""

    def __init__(self):
        self.pos, self.idx, self.uv = [], [], []

    def quad(self, a, b, c, d, col):
        n = len(self.pos) // 3
        for p in (a, b, c, d):
            self.pos += [p[0], p[1], p[2]]
            self.uv += [(col + 0.5) / NCOL, 0.5]
        self.idx += [n, n + 1, n + 2, n, n + 2, n + 3]

    def tri(self, a, b, c, col):
        n = len(self.pos) // 3
        for p in (a, b, c):
            self.pos += [p[0], p[1], p[2]]
            self.uv += [(col + 0.5) / NCOL, 0.5]
        self.idx += [n, n + 1, n + 2]

    def build(self):
        prim = Primitive(Primitive.MODE_TRIANGLES, self.pos, self.idx, uvs=self.uv)
        prim.compute_normals()
        return prim


def build_terrain(grid):
    mb = MeshBuilder()
    rnd = random.Random(5)
    side_col = {GRASS_Y: DIRT, SAND_Y: SANDD}
    for ty in range(MAP_N):
        for tx in range(MAP_N):
            t = grid[ty][tx]
            if t in (T_DEEP, T_SEA, T_SHORE, T_RIVER):
                y = WATER_Y
                col = {T_DEEP: DSEA, T_SEA: SEA, T_SHORE: SHAL, T_RIVER: SEA}[t]
                x0, z0 = tx * S, ty * S
                mb.quad((x0, y, z0), (x0, y, z0 + S), (x0 + S, y, z0 + S), (x0 + S, y, z0), col)
                continue
            h = tile_height(t)
            if t == T_GRASS:
                col = GR
                if rnd.random() < 0.06:
                    col = GRL
            elif t == T_SAND:
                col = SAND
            elif t == T_PATH:
                col = DIRT
            elif t == T_PLAZA:
                col = CREAM
            else:
                col = TRK
            x0, z0 = tx * S, ty * S
            mb.quad((x0, h, z0), (x0, h, z0 + S), (x0 + S, h, z0 + S), (x0 + S, h, z0), col)
            if t == T_BRIDGE:
                continue
            # vertical faces toward lower neighbours
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = tx + dx, ty + dz
                nt = grid[nz][nx] if 0 <= nx < MAP_N and 0 <= nz < MAP_N else T_DEEP
                nh = tile_height(nt) if nt != T_BRIDGE else FLOOR_Y
                if nh >= h:
                    continue
                sc = side_col[h]
                if dx == 1:
                    x = x0 + S
                    mb.quad((x, h, z0 + S), (x, nh, z0 + S), (x, nh, z0), (x, h, z0), sc)
                elif dx == -1:
                    mb.quad((x0, h, z0), (x0, nh, z0), (x0, nh, z0 + S), (x0, h, z0 + S), sc)
                elif dz == 1:
                    z = z0 + S
                    mb.quad((x0, h, z), (x0, nh, z), (x0 + S, nh, z), (x0 + S, h, z), sc)
                else:
                    mb.quad((x0 + S, h, z0), (x0 + S, nh, z0), (x0, nh, z0), (x0, h, z0), sc)
    return mb.build()


def build_cone(radius, height, sides=7):
    mb = MeshBuilder()
    pts = [(math.cos(i * 2 * math.pi / sides) * radius, 0, math.sin(i * 2 * math.pi / sides) * radius)
           for i in range(sides)]
    for i in range(sides):
        a, b = pts[i], pts[(i + 1) % sides]
        mb.tri(a, (0, height, 0), b, 0)
        mb.tri(b, (0, 0, 0), a, 0)
    return mb.build()


def build_roof(w, d, h):
    """Gable roof prism, ridge along x."""
    mb = MeshBuilder()
    x0, x1, z0, z1 = -w / 2, w / 2, -d / 2, d / 2
    mb.quad((x0, 0, z1), (x1, 0, z1), (x1, h, 0), (x0, h, 0), 0)
    mb.quad((x1, 0, z0), (x0, 0, z0), (x0, h, 0), (x1, h, 0), 0)
    mb.tri((x0, 0, z0), (x0, 0, z1), (x0, h, 0), 0)
    mb.tri((x1, 0, z1), (x1, 0, z0), (x1, h, 0), 0)
    return mb.build()


def T(x, y, z):
    return Mat4.from_translation(Vec3(x, y, z))


# --------------------------------------------------------------- scenery
class Static(Node):
    """Base for scenery placed on the ground at (x, z)."""

    def __init__(self, x, z, y):
        super().__init__()
        self.transform = T(x, y, z)
        self.outline = K


class Tree(Static):
    def __init__(self, x, z, y, fruit=None, seed=0):
        super().__init__(x, z, y)
        r = random.Random(seed)
        self.fruit = fruit
        self.lean = r.uniform(-4, 4)
        self.size = r.uniform(1.15, 1.35)

    def on_draw(self):
        s = self.size
        self.box(T(0, 3 * s, 0), Vec3(2.2, 6 * s, 2.2), TRK)
        self.sphere(Vec3(0, 9 * s, 0), 5.2 * s, GRD)
        self.sphere(Vec3(-1.5, 11 * s, 1.2), 3.6 * s, GR)
        self.sphere(Vec3(2, 10 * s, -1), 3.2 * s, GR)
        if self.fruit is not None:
            for fx, fy, fz in ((-3, 8, 4), (3.5, 9.5, 3), (0.5, 12.5, 3.6)):
                self.sphere(Vec3(fx * s, fy * s, fz * s), 1.0, self.fruit)


class Pine(Static):
    cone = None

    def __init__(self, x, z, y):
        super().__init__(x, z, y)
        if Pine.cone is None:
            Pine.cone = build_cone(1, 1)

    def on_draw(self):
        self.box(T(0, 1.5, 0), Vec3(1.8, 3, 1.8), TRK)
        for y, r, h in ((2.5, 5.5, 7), (6, 4.3, 6), (9.5, 3, 5)):
            self.prim(T(0, y, 0) * Mat4.from_scale(Vec3(r, h, r)), Pine.cone, GRD)


class Rock(Static):
    def on_draw(self):
        self.box(T(0, 1.2, 0) * Mat4.from_euler(Vec3(0, 25, 0)), Vec3(4.5, 2.6, 3.6), GRY)
        self.box(T(0.8, 2.6, 0.2) * Mat4.from_euler(Vec3(0, 40, 0)), Vec3(2.6, 1.4, 2.2), GRY)


class Flower(Static):
    def __init__(self, x, z, y, col):
        super().__init__(x, z, y)
        self.col = col
        self.outline = None

    def on_draw(self):
        self.box(T(0, 0.7, 0), Vec3(0.3, 1.4, 0.3), GRD)
        self.box(T(0, 1.6, 0), Vec3(1.2, 0.6, 1.2), self.col)
        self.box(T(0, 1.75, 0), Vec3(0.5, 0.5, 0.5), YEL)


class House(Static):
    roof_prim = None

    def __init__(self, x, z, y, roof):
        super().__init__(x, z, y)
        self.roof = roof
        if House.roof_prim is None:
            House.roof_prim = build_roof(1, 1, 1)

    def on_draw(self):
        self.box(T(0, 6, 0), Vec3(20, 12, 16), CREAM)
        self.box(T(0, 0.6, 0), Vec3(21, 1.2, 17), SANDD)
        self.prim(T(0, 12, 0) * Mat4.from_scale(Vec3(24, 8, 20)), House.roof_prim, self.roof)
        self.box(T(6, 17, -2), Vec3(2.5, 6, 2.5), GRYD)
        self.box(T(0, 4, 8.1), Vec3(4.5, 8, 0.6), TRK)
        self.box(T(1.4, 4, 8.5), Vec3(0.6, 0.6, 0.4), YEL)
        for wx in (-6.5, 6.5):
            self.box(T(wx, 7, 8.1), Vec3(4, 3.6, 0.5), SHAL)
            self.box(T(wx, 4.7, 8.4), Vec3(4.6, 0.8, 1.2), PINK if self.roof != PINK else RED)


class Shop(Static):
    def on_draw(self):
        self.box(T(0, 6, 0), Vec3(24, 12, 16), CREAM)
        self.box(T(0, 0.6, 0), Vec3(25, 1.2, 17), SANDD)
        self.box(T(0, 12.6, 0), Vec3(25, 1.4, 17), TRK)
        for i in range(6):
            col = ORG if i % 2 else PAPER
            self.box(T(-10 + i * 4, 10.5, 9.5) * Mat4.from_euler(Vec3(25, 0, 0)), Vec3(4, 0.5, 5), col)
        self.box(T(0, 16, 6), Vec3(14, 5, 1), TRK)
        self.box(T(0, 16, 6.6), Vec3(12, 3.5, 0.4), PAPER)
        self.text(Vec3(-5, 17, 7.2), "SHOP", RED)
        self.box(T(0, 3, 8.2), Vec3(20, 6, 1.5), TRKD)
        for i, c in enumerate((ORG, RED, PINK, PEACH)):
            self.sphere(Vec3(-6 + i * 4, 6.8, 8.3), 1.2, c)


# --------------------------------------------------------------- people
CHARS = {
    # skin, hair, hair style, shirt, bottom, skirt?, hat
    "player": (SKIN, HAIR, "short", BLUE, NAVY, False, RED),
    "haruka": (SKIN, ORG, "long", PINK, CREAM, True, None),
    "minato": (SKIN2, HAIRK, "short", TEAL, SANDD, False, None),
    "gen": (SKIN, GRYL, "short", GRD, TRK, False, DIRT),
}
SPHERE = None
CAPSULE = None


def ellipsoid(node, x, y, z, sx, sy, sz, col, base=None):
    """Draw a sphere stretched to radii (sx, sy, sz), optionally inside a parent matrix."""
    m = T(x, y, z) * Mat4.from_scale(Vec3(sx, sy, sz))
    node.prim(m if base is None else base * m, SPHERE, col)


class Person(Node):
    def __init__(self, kind, x, z, heading=0.0):
        super().__init__()
        global SPHERE, CAPSULE
        if SPHERE is None:
            SPHERE, CAPSULE = Primitive.sphere(1.0), Primitive.capsule(1.0, 0.5)
        self.kind = kind
        self.spec = CHARS[kind]
        self.x, self.z = x, z
        self.y = GRASS_Y
        self.heading = heading
        self.walk = 0.0
        self.idle = random.uniform(0, 6)
        self.moving = False
        self.outline = K
        self.place()

    def place(self):
        self.transform = (T(self.x, self.y, self.z) * Mat4.from_euler(Vec3(0, self.heading, 0))
                          * Mat4.from_scale(Vec3(PERSON_SCALE, PERSON_SCALE, PERSON_SCALE)))

    def on_update(self):
        self.idle += 0.08

    def on_draw(self):
        skin, hair, style, shirt, bottom, skirt, hat = self.spec
        sw = math.sin(self.walk) * (34 if self.moving else 0)
        bob = abs(math.cos(self.walk)) * 0.5 if self.moving else math.sin(self.idle) * 0.15
        # legs and shoes (pivot at hip)
        for side, sgn in ((-1, 1), (1, -1)):
            leg = T(side * 1.05, 3.4 + bob, 0) * Mat4.from_euler(Vec3(sw * sgn, 0, 0))
            self.prim(leg * T(0, -1.2, 0) * Mat4.from_scale(Vec3(1.5, 1.2, 1.5)), CAPSULE,
                      skin if skirt else bottom)
            ellipsoid(self, 0, -2.6, 0.35, 0.95, 0.6, 1.25, SOFTK, leg)
        # body
        ellipsoid(self, 0, 5.5 + bob, 0, 2.35, 2.5, 2.0, shirt)
        if skirt:
            ellipsoid(self, 0, 4.0 + bob, 0, 2.8, 1.5, 2.4, bottom)
        else:
            ellipsoid(self, 0, 4.0 + bob, 0, 2.3, 1.2, 1.95, bottom)
        # arms (pivot at shoulder) and round hands
        for side, sgn in ((-1, -1), (1, 1)):
            arm = T(side * 2.3, 6.9 + bob, 0) * Mat4.from_euler(Vec3(sw * sgn, 0, side * -14))
            self.prim(arm * T(0, -1.1, 0) * Mat4.from_scale(Vec3(1.15, 1.0, 1.15)), CAPSULE, shirt)
            ellipsoid(self, 0, -2.3, 0, 0.75, 0.75, 0.75, skin, arm)
        # head: big round chibi head with a hair cap slightly behind it
        hy = 10.9 + bob
        self.shaded(False)  # keep faces evenly lit, like a painted doll
        ellipsoid(self, 0, hy, 0, 3.4, 3.2, 3.3, skin)
        self.shaded(True)
        ellipsoid(self, 0, hy + 0.65, -0.4, 3.6, 3.3, 3.55, hair)
        if style == "long":
            ellipsoid(self, 0, hy - 2.0, -1.6, 3.3, 3.2, 2.0, hair)
        elif style == "bun":
            ellipsoid(self, 0, hy + 3.5, -1.3, 1.4, 1.3, 1.4, hair)
        # face (no outline on the small parts)
        self.outline = None
        for side in (-1, 1):
            ellipsoid(self, side * 1.15, hy - 0.25, 3.0, 0.42, 0.62, 0.3, K)
            ellipsoid(self, side * 2.05, hy - 1.1, 2.45, 0.6, 0.35, 0.3, PINKL)
        self.outline = K
        if hat is not None:
            ellipsoid(self, 0, hy + 2.2, -0.35, 3.7, 1.9, 3.7, hat)
            ellipsoid(self, 0, hy + 1.25, 2.7, 2.6, 0.32, 1.8, hat)
        # blob shadow
        self.outline = None
        self.shaded(False)
        self.depth_offset(-0.05)
        self.dither(0.45)
        self.elli(T(0, 0.08, 0) * Mat4.from_euler(Vec3(-90, 0, 0)), 7, 6, K)
        self.dither(1)
        self.depth_offset(0)
        self.shaded(True)
        self.outline = K


# --------------------------------------------------------------- game
class Game(Node):
    def __init__(self):
        super().__init__()
        pyxel.init(W, H, title="ぽかぽか島ぐらし 3D", fps=30)
        pyxel.colors[:] = PALETTE
        self.font = pyxel.Font("assets/umplus_j10r.bdf")

        self.shading = Shading(pyxel.colors)
        self.shading.direction = Vec3(-0.45, -1.0, -0.6)
        for c in range(len(PALETTE)):
            d = SHADE[c]
            for level in range(Shading.LEVEL_COUNT):
                # two shadow steps for faces turned away from the light; lit faces keep their color
                dd = SHADE[d]
                self.shading[c, level] = (dd, dd) if level <= 1 else (d, d) if level == 2 else (c, c)
        self.camera = Camera()
        self.camera.clear_color = DDSEA
        self.camera.fov = 45
        self.camera.near = 4
        self.camera.far = 420

        self.pal_img = pyxel.Image(NCOL, 1)
        for i in range(NCOL):
            self.pal_img.pset(i, 0, i)
        self.grid = gen_map()
        self.terrain = build_terrain(self.grid)
        self.solids = []  # (x, z, radius) or ("box", x0, z0, x1, z1)
        self.build_world()

        hx, hy = HOUSES[0][1], HOUSES[0][2]
        self.player = Person("player", hx * S + S / 2, hy * S + 30)
        self.add_child(self.player)
        # villagers stand in front of their homes for now
        for kind, (_, hx, hy) in zip(("haruka", "minato", "gen"), HOUSES[1:]):
            npc = Person(kind, hx * S + S / 2 + 9, hy * S + S / 2 + 16, heading=-15)
            self.add_child(npc)
            self.solids.append((npc.x, npc.z, 2.5))
        self.cam_pos = Vec3(self.player.x, 0, self.player.z)
        self.cam_offset = Vec3(0, 40, 52)
        self.t = 0
        self.hint_t = 150
        pyxel.run(self.update_game, self.draw_game)

    def tile(self, x, z):
        tx, tz = int(x // S), int(z // S)
        if 0 <= tx < MAP_N and 0 <= tz < MAP_N:
            return self.grid[tz][tx]
        return T_DEEP

    def build_world(self):
        rnd = random.Random(11)
        for roof, hx, hy in HOUSES:
            x, z = hx * S + S / 2, hy * S + S / 2
            self.add_child(House(x, z, GRASS_Y, roof))
            self.solids.append(("box", x - 11, z - 9, x + 11, z + 9))
        x, z = SHOP[0] * S + S / 2, SHOP[1] * S + S / 2
        self.add_child(Shop(x, z, GRASS_Y))
        self.solids.append(("box", x - 13, z - 9, x + 13, z + 10))

        def free(x, z, r):
            for s in self.solids:
                if s[0] == "box":
                    if s[1] - r < x < s[3] + r and s[2] - r < z < s[4] + r:
                        return False
                elif (s[0] - x) ** 2 + (s[1] - z) ** 2 < (s[2] + r) ** 2:
                    return False
            for dz in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if self.tile(x + dx * S, z + dz * S) != T_GRASS:
                        return False
            return True

        fruits = [ORG] * 4 + [RED] * 3 + [PEACH] * 2
        placed = tries = 0
        while placed < 32 and tries < 4000:
            tries += 1
            x, z = rnd.uniform(0, MAP_N * S), rnd.uniform(0, MAP_N * S)
            if not free(x, z, 9):
                continue
            if fruits:
                self.add_child(Tree(x, z, GRASS_Y, fruits.pop(), seed=placed))
            elif rnd.random() < 0.5:
                self.add_child(Tree(x, z, GRASS_Y, None, seed=placed))
            else:
                self.add_child(Pine(x, z, GRASS_Y))
            self.solids.append((x, z, 3.6))
            placed += 1
        for _ in range(6):
            for _ in range(200):
                x, z = rnd.uniform(0, MAP_N * S), rnd.uniform(0, MAP_N * S)
                if free(x, z, 5):
                    self.add_child(Rock(x, z, GRASS_Y))
                    self.solids.append((x, z, 3.2))
                    break
        for i in range(40):
            for _ in range(100):
                x, z = rnd.uniform(0, MAP_N * S), rnd.uniform(0, MAP_N * S)
                if free(x, z, 1):
                    self.add_child(Flower(x, z, GRASS_Y, (RED, YEL, PINK, CREAM)[i % 4]))
                    break

    def blocked(self, x, z):
        t = self.tile(x, z)
        if t not in WALKABLE:
            return True
        for s in self.solids:
            if s[0] == "box":
                if s[1] - 2 < x < s[3] + 2 and s[2] - 2 < z < s[4] + 2:
                    return True
            elif (s[0] - x) ** 2 + (s[1] - z) ** 2 < (s[2] + 1.6) ** 2:
                return True
        return False

    # ------------------------------------------------------------ update
    def update_game(self):
        self.t += 1
        p = self.player
        dx = (pyxel.btn(pyxel.KEY_RIGHT) or pyxel.btn(pyxel.GAMEPAD1_BUTTON_DPAD_RIGHT)) - \
             (pyxel.btn(pyxel.KEY_LEFT) or pyxel.btn(pyxel.GAMEPAD1_BUTTON_DPAD_LEFT))
        dz = (pyxel.btn(pyxel.KEY_DOWN) or pyxel.btn(pyxel.GAMEPAD1_BUTTON_DPAD_DOWN)) - \
             (pyxel.btn(pyxel.KEY_UP) or pyxel.btn(pyxel.GAMEPAD1_BUTTON_DPAD_UP))
        run = pyxel.btn(pyxel.KEY_X) or pyxel.btn(pyxel.KEY_SHIFT) or pyxel.btn(pyxel.GAMEPAD1_BUTTON_B)
        p.moving = bool(dx or dz)
        if p.moving:
            n = math.hypot(dx, dz)
            speed = 1.3 if run else 0.75
            vx, vz = dx / n * speed, dz / n * speed
            target = math.degrees(math.atan2(vx, vz))
            diff = (target - p.heading + 180) % 360 - 180
            p.heading += diff * 0.35
            if not self.blocked(p.x + vx, p.z):
                p.x += vx
            if not self.blocked(p.x, p.z + vz):
                p.z += vz
            p.walk += 0.32 if run else 0.24
            self.hint_t = min(self.hint_t, 30)
        ground = tile_height(self.tile(p.x, p.z))
        p.y += (ground - p.y) * 0.35
        p.place()
        if self.hint_t:
            self.hint_t -= 1
        self.update()

    # ------------------------------------------------------------ draw
    def on_draw(self):
        self.outline = None
        self.prim(Mat4.IDENTITY, self.terrain, self.pal_img)
        # endless sea around the map
        self.rect(T(MAP_N * S / 2, WATER_Y - 0.05, MAP_N * S / 2) * Mat4.from_euler(Vec3(-90, 0, 0)),
                  MAP_N * S * 4, MAP_N * S * 4, DDSEA)

    def draw_game(self):
        p = self.player
        target = Vec3(p.x, p.y, p.z)
        self.cam_pos = self.cam_pos.lerp(target, 0.15)
        eye = self.cam_pos + self.cam_offset
        self.camera.transform = Mat4.look_at(eye, self.cam_pos + Vec3(0, 4, 0))
        self.draw(0, 0, W, H)
        if self.hint_t:
            msg = "十字キーで あるいてみよう"
            w = self.font.text_width(msg) + 12
            x = (W - w) // 2
            pyxel.rect(x, 6, w, 15, PAPER)
            pyxel.rectb(x, 6, w, 15, K)
            pyxel.text(x + 6, 9, msg, K, self.font)


if __name__ == "__main__":
    Game()
