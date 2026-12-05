"""Round chibi people built from spheres and capsules.

Each character is a dict of parts (body shape, face, hair, clothes, hat and
accessories), so new islanders are made by combining parts, not by modeling.
"""

import math
import random

import pyxel
from pyxel.cube import Mat4, Node, Primitive, Vec3

from face_glyphs import GLYPHS
import tiby

from palette import *  # noqa: F401,F403

PERSON_SCALE = 0.72
USE_TIBY = True  # the Tiby base body (CC0); False = the old ball-and-capsule build
TK = 2.0  # Tiby model units -> person units
TZ = 0.187  # shifts Tiby so the neck (and torso) sits on the person's axis
# where the pixel-art face goes on Tiby's head, in Tiby units from the neck
TFACE = dict(eye=(0.42, 1.0), brow=(0.42, 1.38), cheek=(0.72, 0.72), mouth=0.5)
_FACE_FONT = []


def face_font():
    if not _FACE_FONT:
        _FACE_FONT.append(pyxel.Font("assets/face.bdf"))
    return _FACE_FONT[0]

DEFAULT = dict(
    name="", height=1.0, girth=1.0, head=1.0, legs=1.0,
    skin=SKIN, hair=HAIR, hair_style="short", eyes="normal", brows=None,
    mouth="smile", cheeks=True,
    top=BLUE, pattern=None, sleeves="short",
    bottom=NAVY, bottom_kind="pants", bottom_pattern=None, frill=FOAM,
    shoes=SOFTK, boots=False, hat=None, acc=(),
)

CHARS = {
    # --- first villagers
    "player": dict(name="あなた", hair=HAIR, top=BLUE, bottom=NAVY, hat=("cap", RED)),
    "haruka": dict(name="ハルカ", hair=ORG, hair_style="long", top=PINK, bottom=CREAM,
                   bottom_kind="skirt"),
    "minato": dict(name="ミナト", skin=SKIN2, hair=HAIRK, top=TEAL, bottom=SANDD),
    "gen": dict(name="ゲンさん", hair=GRYL, top=GRD, bottom=TRK, hat=("straw", DIRT)),
    # --- Hawaiian elders
    "nani": dict(name="ナニばあちゃん", height=0.8, girth=1.15, hair=GRYL, hair_style="bun",
                 eyes="closed", top=PINK, pattern=YELL, bottom=PINK, bottom_kind="dress",
                 bottom_pattern=YELL, shoes=TRK, acc=(("lei", ORG, YEL), ("flower", RED))),
    "kai": dict(name="カイ長老", height=0.95, skin=SKIN2, hair=FOAM, hair_style="bald",
                eyes="small", brows=FOAM, top=BLUE, pattern=FOAM, bottom=CREAM,
                bottom_kind="shorts", shoes=TRK,
                acc=(("beard", FOAM), ("lei", GRD, GR), ("cane", TRK))),
    # --- islanders with a story
    "toru": dict(name="トオル", girth=1.28, hair=HAIRK, hair_style="messy", eyes="sleepy",
                 mouth="flat", top=GRY, sleeves="long", bottom=NAVY, shoes=GRYD,
                 acc=("glasses", "stubble")),
    "reiko": dict(name="レイコ先生", girth=1.05, hair=HAIRD, hair_style="bob", eyes="lashes",
                  top=PURP, sleeves="long", bottom=PURP, bottom_kind="dress", shoes=PURPD,
                  hat=("sunhat", CREAM, PURPD), acc=("pearls", ("earrings", YEL))),
    "shiori": dict(name="シオリ", height=0.95, girth=0.88, hair=HAIR, hair_style="lowtail",
                   eyes="closed", top=CREAML, sleeves="long", bottom=SANDDD,
                   bottom_kind="dress", shoes=TRK, acc=(("apron", CREAM),)),
    "kenta": dict(name="ケンタ", height=1.06, hair=HAIRK, hair_style="spiky", brows=HAIRK,
                  mouth="open", top=RED, bottom=NAVY, bottom_kind="shorts",
                  shoes=FOAM, hat=("band", RED), acc=(("towel", FOAM),)),
    # --- the Shimamoto family, farmers for generations
    "tome": dict(name="トメばあ", height=0.9, girth=1.45, hair=GRY, hair_style="perm",
                 eyes="closed", mouth="open", top=BLUE, sleeves="long", bottom=PURP,
                 bottom_kind="monpe", bottom_pattern=PURPL, shoes=SOFTK,
                 hat=("scarf", BLUEL)),
    "takeshi": dict(name="タケシ", height=1.12, girth=1.32, skin=SKIN2, hair=HAIRK,
                    brows=HAIRK, top=FOAM, sleeves="none", bottom=NAVY,
                    bottom_kind="overalls", shoes=YEL, boots=True, hat=("band", FOAM),
                    acc=("stubble",)),
    "midori": dict(name="ミドリ", height=0.82, girth=0.85, hair=HAIR, hair_style="bun",
                   top=PINKL, sleeves="long", bottom=SANDD, shoes=TEAL, boots=True,
                   hat=("farmhat", GRL), acc=(("armcovers", PINK),)),
    "hayato": dict(name="ハヤト", height=1.02, girth=0.82, hair=HAIRK, hair_style="bangs",
                   brows="worried", mouth="flat", cheeks=False, top=NAVY, sleeves="long",
                   bottom=NAVY, acc=(("headphones", GRY), ("buttons", YEL))),
    "hina": dict(name="ヒナ", height=0.66, girth=1.25, head=1.06, hair=HAIRK,
                 hair_style="twintails", eyes="sparkle", mouth="open", top=YEL,
                 bottom=RED, bottom_kind="shorts", shoes=PINK,
                 acc=(("ties", ORG), ("backpack", RED))),
    # --- local idol group
    "momoka": dict(name="モモカ", height=0.95, girth=0.9, hair=HAIR, hair_style="twintails",
                   eyes="sparkle", mouth="open", top=PINK, sleeves="puff", bottom=PINK,
                   bottom_kind="frill", shoes=PINKL, boots=True,
                   acc=(("ribbon", PINKD), ("mic", PINK))),
    "rin": dict(name="リン", height=1.0, girth=0.88, hair=HAIRK, hair_style="straight",
                eyes="sharp", top=BLUE, sleeves="puff", bottom=BLUE, bottom_kind="frill",
                shoes=NAVY, boots=True, acc=(("earrings", GRYL), ("mic", BLUE), ("ties", BLUEL))),
    "akane": dict(name="アカネ", height=0.97, girth=0.9, hair=ORG, hair_style="hightail",
                  eyes="sparkle", mouth="open", brows=ORGD, top=RED, sleeves="puff",
                  bottom=RED, bottom_kind="frill", frill=YEL, shoes=RED, boots=True,
                  acc=(("star", YEL), ("mic", YEL))),
}


# ------------------------------------------------------------- primitives
def build_sphere(rings, segs):
    pos, idx = [], []
    for i in range(rings + 1):
        a = math.pi * i / rings
        for j in range(segs):
            b = 2 * math.pi * j / segs
            x, y, z = math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b)
            pos += [x, y, z]
    for i in range(rings):
        for j in range(segs):
            a, b = i * segs + j, i * segs + (j + 1) % segs
            c, d = a + segs, b + segs
            idx += [a, b, d, a, d, c]
    prim = Primitive(Primitive.MODE_TRIANGLES, pos, idx)
    prim.compute_normals()
    return prim


# Head: a sphere reshaped into a chibi skull. The face is a fairly flat
# plane, the lower head narrows toward the jaw, and the back is fuller.
FACE_FLAT = 0.55  # unit-sphere depth where the flat face plane begins
FACE_SQUASH = 0.45  # how much of the sphere's bulge is left in front of it


def jaw(v):
    """Narrowing of the lower head at height v (-1 chin .. 1 crown)."""
    t = (-v) ** 1.6 if v < 0 else 0.0
    return 1 - 0.16 * t, 1 - 0.10 * t


def head_shape(u, v, w):
    jx, jz = jaw(v)
    u *= jx
    if w > 0:
        w *= jz
    if w > FACE_FLAT:
        w = FACE_FLAT + (w - FACE_FLAT) * FACE_SQUASH
    elif w < 0:
        w *= 1.06
    return u, v, w


def head_front(u, v):
    """Depth of the face surface at (u, v), unit head coordinates."""
    jx, jz = jaw(v)
    u /= jx
    w = math.sqrt(max(0.0, 1 - u * u - v * v)) * jz
    if w > FACE_FLAT:
        w = FACE_FLAT + (w - FACE_FLAT) * FACE_SQUASH
    return w


# Torso: a lathe with a rounded-box cross-section, so the chest has a front
# and sides and the shoulders a line, instead of one egg.
TORSO_PROFILE = [  # (height -1 hip .. 1 neck, radius)
    (-1.0, 0.0), (-0.97, 0.55), (-0.86, 0.86), (-0.6, 0.97), (-0.15, 0.95),
    (0.3, 0.97), (0.58, 0.95), (0.78, 0.84), (0.92, 0.62), (0.985, 0.32), (1.0, 0.0),
]
TORSO_BOX = 2.8  # superellipse power: 2 is round, higher is boxier


def torso_radius(v):
    for (v0, r0), (v1, r1) in zip(TORSO_PROFILE, TORSO_PROFILE[1:]):
        if v <= v1:
            t = (v - v0) / (v1 - v0)
            return r0 + (r1 - r0) * t
    return 0.0


def torso_dir(ang):
    """Unit rounded-box cross-section point (x, z) at angle ang from +x."""
    c, s = math.cos(ang), math.sin(ang)
    e = 2 / TORSO_BOX
    return math.copysign(abs(c) ** e, c), math.copysign(abs(s) ** e, s)


def build_lathe(rows, segs, point):
    pos, idx = [], []
    for i in range(rows + 1):
        for j in range(segs):
            pos += point(i / rows, 2 * math.pi * j / segs)
    for i in range(rows):
        for j in range(segs):
            a, b = i * segs + j, i * segs + (j + 1) % segs
            c, d = a + segs, b + segs
            idx += [a, b, d, a, d, c]
    prim = Primitive(Primitive.MODE_TRIANGLES, pos, idx)
    prim.compute_normals()
    return prim


def head_point(t, b):
    a = math.pi * t
    u, v, w = math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b)
    return list(head_shape(u, v, w))


def torso_point(t, b):
    v = 1 - 2 * t
    r = torso_radius(v)
    x, z = torso_dir(b)
    return [x * r, v, z * r]


PRIMS = {}


def prims():
    if not PRIMS:
        PRIMS["ball"] = build_sphere(6, 9)
        PRIMS["bead"] = build_sphere(3, 6)
        PRIMS["capsule"] = Primitive.capsule(1.0, 0.5)
        PRIMS["head"] = build_lathe(9, 16, head_point)
        PRIMS["torso"] = build_lathe(12, 16, torso_point)
    return PRIMS


def T(x, y, z):
    return Mat4.from_translation(Vec3(x, y, z))


def S(x, y, z):
    return Mat4.from_scale(Vec3(x, y, z))


def R(x, y, z):
    return Mat4.from_euler(Vec3(x, y, z))


# ------------------------------------------------------------- person
class Person(Node):
    view = None  # (camera eye, forward, focal length in px), set by the game each frame

    def __init__(self, kind, x, z, y=0.0, heading=0.0):
        super().__init__()
        prims()
        self.kind = kind
        self.c = dict(DEFAULT, **CHARS[kind])
        self.x, self.y, self.z = x, y, z
        self.heading = heading
        self.walk = 0.0
        self.idle = random.uniform(0, 6)
        self.moving = False
        self.running = False
        self.stop_t = 99
        self.shadow_col = GRD
        self.tier = "M"
        self.cur_tier = "M"
        self.glasses = any(a == "glasses" or (isinstance(a, tuple) and a[0] == "glasses") for a in self.c["acc"])
        self.outline = K
        if USE_TIBY:
            tiby.preload()
            self.slot_img = tiby.slot_image(self.slot_colors())
        self.place()

    def slot_colors(self):
        """Colors for each part of the Tiby body, from this person's clothes."""
        c = self.c
        kind, sleeves = c["bottom_kind"], c["sleeves"]
        covers = next((a[1] for a in c["acc"] if isinstance(a, tuple) and a[0] == "armcovers"), None)
        legs = kind in ("pants", "monpe", "overalls")
        return {
            "skin": c["skin"],
            "hair": c["hair"],
            "top": c["top"],
            "sleeve": c["skin"] if sleeves == "none" else c["top"],
            "forearm": covers or (c["top"] if sleeves == "long" else c["skin"]),
            "bottom": c["bottom"] if legs or kind == "shorts" else c["skin"],
            "shin": c["shoes"] if c["boots"] else (c["bottom"] if legs else c["skin"]),
            "shoes": c["shoes"],
        }

    def phase(self):
        """The stride's phase, eased: lingering on each footfall (legs apart)
        and snapping through as a leg passes under the body."""
        return self.walk + 0.27 * math.sin(2 * self.walk)

    def place(self):
        s = PERSON_SCALE * self.c["height"]
        m = T(self.x, self.y, self.z) * R(0, self.heading, 0)
        self.untilt = Mat4.IDENTITY
        if self.moving and USE_TIBY:
            # lean into the walk and rock over onto the foot carrying the body
            lean = 11 if self.running else 6
            tilt = R(lean, 0, -4.0 * math.cos(self.phase()))
            m = m * tilt
            self.untilt = tilt.inverse()  # keeps the ground shadow flat
        self.transform = m * S(s, s, s)

    def on_update(self):
        self.idle += 0.08

    # drawing helpers ----------------------------------------------------
    def ball(self, m, col, small=False):
        self.prim(m, PRIMS["bead" if small else "ball"], col)

    def ell(self, x, y, z, sx, sy, sz, col, base=None, small=False):
        m = T(x, y, z) * S(sx, sy, sz)
        self.ball(m if base is None else base * m, col, small)

    def caps(self, m, col):
        self.prim(m, PRIMS["capsule"], col)

    def on_draw(self):
        if USE_TIBY:
            return self.draw_tiby()
        c = self.c
        g, hd, lg = c["girth"], c["head"], c["legs"]
        moving = self.moving
        sw = math.sin(self.walk) * (34 if moving else 0)
        bob = abs(math.cos(self.walk)) * 0.5 if moving else math.sin(self.idle) * 0.15

        leg_len = 3.4 * lg
        hip = leg_len + bob
        rx, ry, rz = 2.35 * g, 2.5, 2.0 * g
        by = hip + 2.0
        sh_y = by + ry * 0.56
        sh_x = rx * 0.96
        hy = by + 2.2 + 3.1 * hd
        self.dims = (rx, ry, rz, by, hy)

        self.draw_legs(c, g, leg_len, hip, sw)
        self.draw_body(c, rx, ry, rz, by, hip)
        self.draw_arms(c, g, sh_x, sh_y, sw)
        self.draw_head(c, hd, hy)
        self.draw_acc(c, rx, ry, rz, by, hy, hd, sh_x, sh_y)
        self.draw_shadow(g)

    def draw_tiby(self):
        c = self.c
        g, hs = c["girth"], c["head"]
        gx = 1.0 + 0.8 * (g - 1)
        if self.moving:
            ph = self.phase()
            gait = "run" if self.running else "walk"
            n = tiby.frame_count(gait)
            frame = "%s%d" % (gait, round(ph / (2 * math.pi) * n) % n)
            # a springy bounce: up as each leg passes under the body
            bob = abs(math.cos(ph)) * (1.2 if self.running else 0.8)
            # squash as a foot lands, stretch as the body springs up
            k = 0.13 if self.running else 0.09
            sy = 1 + k / 3 - k * math.sin(ph) ** 2
            self.stop_t = 0
        else:
            frame = "stand"
            bob = math.sin(self.idle) * 0.12
            # coming to a stop: a little squash that springs back
            t = self.stop_t = min(self.stop_t + 1, 99)
            sy = 1 - 0.08 * math.exp(-t / 4) * math.cos(t * 0.75) if t < 20 else 1.0
        sxz = 1 / math.sqrt(sy)  # keep the volume
        # hips twist a little with each stride
        twist = R(0, 6 * math.sin(self.phase()), 0) if self.moving else Mat4.IDENTITY
        self.prim(T(0, bob, 0) * twist * S(TK * gx * sxz, TK * sy, TK * gx * sxz) * T(0, 0, TZ),
                  tiby.body(frame), self.slot_img)
        nx, ny, nz = tiby.neck()
        neck_y = bob + ny * TK * sy
        hk = TK * hs
        self.neck_gy, self.hk = neck_y, hk
        self.shaded(False)  # faces evenly lit, like a painted doll
        self.prim(T(0, neck_y, 0) * S(hk, hk, hk), tiby.head(), self.slot_img)
        self.shaded(True)

        # body measurements in the old build's terms, for clothes and extras
        rx, ry, rz = 0.72 * TK * gx, 1.0 * TK, 0.55 * TK * gx
        hip = 1.9 * TK + bob
        by = hip + ry
        sh_x, sh_y = 0.7 * TK * gx, 3.6 * TK + bob
        hd = 1.3 * hk / 3.6  # Tiby's hair matched to the old hair shell
        hy = neck_y + 2.7 * hk - 3.75 * hd
        self.dims = (rx, ry, rz, by, hy)
        self.draw_clothes(c, rx, ry, rz, by, hip)
        self.draw_hair_extras(c, hd, hy)
        self.draw_tiby_face(c)
        self.draw_hat(c, hd, hy)
        self.draw_acc(c, rx, ry, rz, by, hy, hd, sh_x, sh_y)
        self.draw_shadow(g)

    def draw_clothes(self, c, rx, ry, rz, by, hip):
        kind = c["bottom_kind"]
        if c["pattern"] is not None:
            self.spots(0, by, 0, rx, ry, rz, c["pattern"], rows=(-0.45, 0.25))
        if kind == "overalls":
            front = rz  # the chest surface
            self.box(T(0, by - 0.5, front - 0.25), Vec3(rx * 1.1, ry * 1.0, 0.5), c["bottom"])
            for side in (-1, 1):
                self.box(T(side * rx * 0.45, by + 0.9, 0), Vec3(0.4, 1.4, rz * 2.05), c["bottom"])
        elif kind == "skirt":
            self.ell(0, hip, 0, rx * 1.35, 1.3, rz * 1.6, c["bottom"])
        elif kind == "frill":
            self.ell(0, hip - 0.5, 0, rx * 1.6, 0.6, rz * 2.0, c["frill"])
            self.ell(0, hip, 0, rx * 1.45, 1.1, rz * 1.8, c["bottom"])
        elif kind == "dress":
            self.ell(0, hip - 0.6, 0, rx * 1.4, 2.3, rz * 1.75, c["bottom"])
            if c["bottom_pattern"] is not None:
                self.spots(0, hip - 0.6, 0, rx * 1.4, 2.3, rz * 1.75, c["bottom_pattern"], rows=(-0.35, 0.3))

    def draw_hair_extras(self, c, hd, hy):
        hair, style = c["hair"], c["hair_style"]
        if style in ("long", "straight"):
            self.ell(0, hy - 2.0 * hd, -1.6 * hd, 3.3 * hd, 3.3 * hd, 2.0 * hd, hair)
        elif style == "perm":
            for a in range(0, 360, 45):
                r = math.radians(a)
                self.ell(math.cos(r) * 2.8 * hd, hy + 2.0 * hd + math.sin(r * 2) * 0.3,
                         math.sin(r) * 2.6 * hd - 0.3, 1.5 * hd, 1.4 * hd, 1.5 * hd, hair)
        elif style == "bun":
            self.ell(0, hy + 3.4 * hd, -1.6 * hd, 1.4 * hd, 1.3 * hd, 1.4 * hd, hair)
        elif style == "lowtail":
            self.ell(0, hy - 1.8 * hd, -3.6 * hd, 1.1, 2.2, 1.1, hair)
        elif style == "hightail":
            self.ell(0, hy + 2.6 * hd, -3.2 * hd, 1.3, 1.1, 1.3, hair)
            self.ell(0, hy + 0.2 * hd, -4.2 * hd, 1.2, 2.8, 1.2, hair)
        elif style == "twintails":
            for side in (-1, 1):
                self.ell(side * 3.9 * hd, hy - 0.9 * hd, -0.9 * hd, 1.2, 2.6, 1.2, hair)
        elif style == "messy":
            for dx, dz, sz in ((-1.8, 0.8, 1.2), (1.2, 1.2, 1.1), (0.2, -1.6, 1.3), (2.4, -0.6, 1.0), (-2.6, -1.0, 1.0)):
                self.ell(dx * hd, hy + 3.2 * hd, dz * hd, sz * hd, 1.0 * hd, sz * hd, hair)
        elif style == "spiky":
            for dx, dz in ((-1.6, 0.9), (0.2, 1.4), (1.8, 0.6), (-0.8, -1.4), (1.2, -1.2)):
                self.ell(dx * hd, hy + 3.5 * hd, dz * hd, 0.9 * hd, 1.4 * hd, 0.9 * hd, hair)

    def draw_tiby_face(self, c):
        """The pixel-art face, placed on Tiby's face surface."""
        hk, ny = self.hk, self.neck_gy
        hd = 1.15 * hk / 3.4  # head half-width = 3.4 hd, as in the old build
        hy = ny + 1.25 * hk
        lay = {
            "eye": (TFACE["eye"][0] * hk, ny + TFACE["eye"][1] * hk),
            "brow": (TFACE["brow"][0] * hk, ny + TFACE["brow"][1] * hk),
            "cheek": (TFACE["cheek"][0] * hk, ny + TFACE["cheek"][1] * hk),
            "mouth": (0, ny + TFACE["mouth"] * hk),
        }
        self.draw_face(c, hd, hy, lay)

    # legs ---------------------------------------------------------------
    def draw_legs(self, c, g, leg_len, hip, sw):
        kind = c["bottom_kind"]
        bare = kind in ("skirt", "shorts", "frill", "dress")
        leg_col = c["skin"] if bare else c["bottom"]
        thick = 1.45 * (0.9 + 0.25 * (g - 1))
        if kind == "monpe":
            thick *= 1.35
        spread = 1.0 + 0.35 * (g - 1)
        for side, sgn in ((-1, 1), (1, -1)):
            leg = T(side * spread, hip, 0) * R(sw * sgn, 0, 0)
            self.caps(leg * T(0, -leg_len * 0.36, 0) * S(thick, leg_len * 0.34, thick), leg_col)
            if kind == "shorts":
                self.ell(0, -0.5, 0, thick * 0.62, 1.0, thick * 0.62, c["bottom"], leg)
            if c["boots"]:
                self.caps(leg * T(0, -leg_len * 0.68, 0.1) * S(thick * 1.05, 0.75, thick * 1.05), c["shoes"])
            self.ell(0, -leg_len * 0.78, 0.35, 0.95 * spread, 0.55, 1.25, c["shoes"], leg)

    # body -----------------------------------------------------------------
    def draw_body(self, c, rx, ry, rz, by, hip):
        kind = c["bottom_kind"]
        self.prim(T(0, by, 0) * S(rx, ry, rz), PRIMS["torso"], c["top"])
        if c["pattern"] is not None:
            self.spots(0, by, 0, rx, ry, rz, c["pattern"], rows=(-0.45, 0.25), torso=True)
        if kind == "pants" or kind == "monpe" or kind == "shorts":
            self.ell(0, hip + 0.6, 0, rx * 0.98, 1.2, rz * 0.98, c["bottom"])
        elif kind == "overalls":
            self.ell(0, hip + 0.6, 0, rx * 0.98, 1.25, rz * 0.98, c["bottom"])
            self.prim(T(0, by - 0.45, 0) * S(rx * 0.7, ry * 0.75, rz * 1.04), PRIMS["torso"], c["bottom"])
            for side in (-1, 1):
                self.ell(side * rx * 0.5, by + 1.4, rz * 0.2, 0.45, 1.2, rz * 0.85, c["bottom"], small=True)
        elif kind == "skirt":
            self.ell(0, hip + 0.5, 0, rx * 1.18, 1.5, rz * 1.18, c["bottom"])
        elif kind == "frill":
            self.ell(0, hip - 0.15, 0, rx * 1.45, 0.75, rz * 1.45, c["frill"])
            self.ell(0, hip + 0.45, 0, rx * 1.32, 1.35, rz * 1.32, c["bottom"])
            self.ell(0, by + 0.2, rz * 0.62, 0.9, 0.7, 0.5, c["frill"], small=True)
        elif kind == "dress":
            self.ell(0, hip - 0.4, 0, rx * 1.25, 2.6, rz * 1.25, c["bottom"])
            if c["bottom_pattern"] is not None:
                self.spots(0, hip - 0.4, 0, rx * 1.25, 2.6, rz * 1.25, c["bottom_pattern"], rows=(-0.35, 0.3))
        if c["bottom_pattern"] is not None and kind == "monpe":
            self.spots(0, hip + 0.6, 0, rx, 1.2, rz, c["bottom_pattern"], rows=(0.0,))

    def spots(self, x, y, z, rx, ry, rz, col, rows, torso=False):
        """Little print motifs (flowers, dots) spread over an ellipsoid (or
        the torso) surface."""
        self.outline = None
        self.shaded(False)
        for k, v in enumerate(rows):
            for a in range(-150, 180, 50):
                ang = math.radians(a + k * 25)
                if torso:
                    dx, dz = torso_dir(math.pi / 2 - ang)
                    r = torso_radius(v)
                    px, pz = dx * rx * r, dz * rz * r
                else:
                    cv = math.sqrt(max(0.0, 1 - v * v))
                    px, pz = math.sin(ang) * rx * cv, math.cos(ang) * rz * cv
                self.ell(x + px * 1.02, y + v * ry, z + pz * 1.02, 0.48, 0.48, 0.48, col, small=True)
        self.shaded(True)
        self.outline = K

    # arms -----------------------------------------------------------------
    def draw_arms(self, c, g, sh_x, sh_y, sw):
        thick = 1.1 * (0.9 + 0.3 * (g - 1))
        sleeves = c["sleeves"]
        lower = next((a[1] for a in c["acc"] if isinstance(a, tuple) and a[0] == "armcovers"), None)
        mic = any(isinstance(a, tuple) and a[0] == "mic" for a in c["acc"])
        for side, sgn in ((-1, -1), (1, 1)):
            if mic and side == 1:
                arm = T(side * sh_x, sh_y, 0) * R(-95, 0, -10)
            else:
                arm = T(side * sh_x, sh_y, 0) * R(sw * sgn, 0, side * -9)
            arm_col = c["top"] if sleeves == "long" else c["skin"]
            if lower is not None:
                arm_col = lower
            # round shoulder joint that the arm hangs from, sunk into the torso
            shoulder = c["skin"] if sleeves == "none" else c["top"]
            self.ell(0, 0, 0, thick * 1.02, thick * 1.02, thick * 1.02, shoulder, arm)
            self.caps(arm * T(0, -1.15, 0) * S(thick, 1.0, thick), arm_col)
            if sleeves in ("short", "puff"):
                r = 1.05 if sleeves == "puff" else 0.85
                self.ell(0, -0.35, 0, thick * r, 0.95 * r, thick * r, c["top"], arm)
            elif sleeves == "long" and lower is not None:
                self.ell(0, -0.5, 0, thick * 0.62, 0.9, thick * 0.62, c["top"], arm)
            self.ell(0, -2.35, 0, 0.75 * thick, 0.75 * thick, 0.75 * thick, c["skin"], arm)
            if mic and side == 1:
                self.caps(arm * T(0, -2.6, 0.9) * R(90, 0, 0) * S(0.45, 0.8, 0.45), SOFTK)
                self.ell(0, -2.6, 2.2, 0.7, 0.7, 0.7, GRYL, arm, small=True)

    # head -----------------------------------------------------------------
    def face_z(self, hd, x, dy):
        if USE_TIBY:
            hk = self.hk
            y = dy + self.face_hy - self.neck_gy
            return hk * tiby.face_z(x / hk, y / hk) - 0.12
        return 3.3 * hd * head_front(x / (3.4 * hd), dy / (3.2 * hd)) - 0.12

    def draw_head(self, c, hd, hy):
        hair, style = c["hair"], c["hair_style"]
        self.shaded(False)  # faces evenly lit, like a painted doll
        self.prim(T(0, hy, 0) * S(3.4 * hd, 3.2 * hd, 3.3 * hd), PRIMS["head"], c["skin"])
        self.shaded(True)
        # hair: a shell of the same skull shape, set a little up and back so
        # the flat face shows in front of it, plus a fringe over the brow
        def shell(dy, dz, sx, sy, sz):
            self.prim(T(0, hy + dy * hd, dz * hd) * S(sx * hd, sy * hd, sz * hd), PRIMS["head"], hair)

        if style == "long" or style == "straight":
            self.ell(0, hy - 2.0 * hd, -1.6 * hd, 3.3 * hd, 3.3 * hd, 2.0 * hd, hair)
        if style == "bob" or style == "straight":
            shell(-0.4, -0.55, 3.75, 3.0, 3.2)
        if style == "bald":
            shell(-0.4, -0.75, 3.55, 1.6, 3.45)
        else:
            shell(0.4, -0.6, 3.6, 3.35, 3.55)
            if style == "perm":
                for a in range(0, 360, 45):
                    r = math.radians(a)
                    self.ell(math.cos(r) * 2.6 * hd, hy + 1.9 * hd + math.sin(r * 2) * 0.3,
                             math.sin(r) * 2.2 * hd - 0.3, 1.5 * hd, 1.4 * hd, 1.5 * hd, hair)
            else:
                self.fringe(c, hd, hy, hair)
        if style == "bun":
            self.ell(0, hy + 3.4 * hd, -1.3 * hd, 1.4 * hd, 1.3 * hd, 1.4 * hd, hair)
        elif style == "lowtail":
            self.ell(0, hy - 1.8 * hd, -3.5 * hd, 1.1, 2.2, 1.1, hair)
        elif style == "hightail":
            self.ell(0, hy + 2.6 * hd, -3.0 * hd, 1.3, 1.1, 1.3, hair)
            self.ell(0, hy + 0.2 * hd, -4.0 * hd, 1.2, 2.8, 1.2, hair)
        elif style == "twintails":
            for side in (-1, 1):
                self.ell(side * 3.7 * hd, hy - 0.9 * hd, -0.9 * hd, 1.2, 2.6, 1.2, hair)
        elif style == "messy":
            for dx, dz, sz in ((-1.8, 0.8, 1.2), (1.2, 1.2, 1.1), (0.2, -1.6, 1.3), (2.4, -0.6, 1.0), (-2.6, -1.0, 1.0)):
                self.ell(dx * hd, hy + 3.0 * hd, dz * hd, sz * hd, 1.0 * hd, sz * hd, hair)
        elif style == "spiky":
            for dx, dz in ((-1.6, 0.9), (0.2, 1.4), (1.8, 0.6), (-0.8, -1.4), (1.2, -1.2)):
                self.ell(dx * hd, hy + 3.3 * hd, dz * hd, 0.9 * hd, 1.4 * hd, 0.9 * hd, hair)
        self.draw_face(c, hd, hy)
        if style == "bangs":
            self.ell(0.6 * hd, hy + 1.1 * hd, 1.9 * hd, 3.0 * hd, 1.6 * hd, 1.6 * hd, hair)
        self.draw_hat(c, hd, hy)

    def fringe(self, c, hd, hy, hair):
        """Bangs lying on the brow and locks down the sides, framing the face."""
        fy = 1.6 * hd
        fz = 3.3 * hd * head_front(0, fy / (3.2 * hd))
        self.ell(0, hy + fy, fz - 0.6 * hd, 3.35 * hd, 1.15 * hd, 1.0 * hd, hair)
        if c["hair_style"] not in ("spiky", "messy"):
            for side in (-1, 1):
                self.ell(side * 2.9 * hd, hy + 0.5 * hd, 0.8 * hd, 0.7 * hd, 1.6 * hd, 1.3 * hd, hair)

    def face_tier(self, hd, hy):
        """S, M or L: which pixel-art face fits the head's size on screen."""
        view = Person.view
        if view is None:
            self.r_px = 16.0
            return "M"
        eye, fwd, focal = view
        s = PERSON_SCALE * self.c["height"]
        depth = ((self.x - eye.x) * fwd.x + (self.y + hy * s - eye.y) * fwd.y
                 + (self.z - eye.z) * fwd.z)
        r = focal * 3.3 * hd * s / max(depth, 1.0)
        self.r_px = r
        # hysteresis so a face never flips size back and forth
        bounds = {"S": (0, 10.5), "M": (9.5, 15.5), "L": (14.5, 999)}
        lo, hi = bounds[self.tier]
        if r < lo:
            self.tier = "M" if self.tier == "L" else "S"
        elif r >= hi:
            self.tier = "M" if self.tier == "S" else "L"
        return self.tier

    def glyph(self, part, x, y, col, col2=None):
        """Stamp a face part on the head surface at local (x, y)."""
        hd, hy = self.face_hd, self.face_hy
        z = self.face_z(hd, x, y - hy) + 0.12  # on the surface itself
        tier = self.cur_tier
        a, b, w = GLYPHS[(part, tier)]
        cam = self.cam_local
        if cam is not None:
            # Seen from the camera, how far is this spot from the middle of
            # the head, in screen pixels? As the head turns, parts drift
            # toward the outline: switch to the narrow drawing, and drop the
            # part before any of its pixels would reach the edge.
            if x * cam.x + z * cam.z <= 0:
                return
            d = math.hypot(cam.x, cam.z)
            side = abs(x * cam.z - z * cam.x) / d / (3.4 * hd) * self.r_px
            if USE_TIBY:
                # Tiby's head is deeper than it is wide: seen at an angle its
                # outline widens, so the far eye stays on the face longer
                round_ = math.sqrt(max(0.0, 1 - ((y - hy) / (1.45 * self.hk)) ** 2))
                edge = 0.9 * self.r_px * round_ * (abs(cam.z) + 1.2 * abs(cam.x)) / d - (4 if part.startswith("mouth") else 2)
                turned = abs(cam.x) / d > 0.45
            else:
                edge = min(0.55 * self.r_px,
                           0.9 * self.r_px * math.sqrt(max(0.0, 1 - ((y - hy) / (3.2 * hd)) ** 2)) - 3)
                turned = side > 0.38 * self.r_px
            if side + w / 2 > edge or turned:
                a, b, w = GLYPHS[(part, tier + "n")]
                if side + w / 2 > edge:
                    return
        pos = Vec3(x, y, z)
        self.text(pos, a, col, font=face_font())
        if b is not None:
            self.text(pos, b, FOAM if col2 is None else col2, font=face_font())

    def draw_face(self, c, hd, hy, lay=None):
        """Eyes, brows, cheeks and mouth are pixel-art glyphs at fixed pixel
        sizes, so faces stay crisp however the camera moves."""
        self.cur_tier = self.face_tier(hd, hy)
        self.face_hd, self.face_hy = hd, hy
        # direction toward the camera in this person's own frame, taken along
        # the view axis (not toward the lens) so a face turned to the camera
        # shows both eyes wherever it stands on screen
        self.cam_local = None
        if Person.view is not None:
            fwd = Person.view[1]
            far = Vec3(self.x - fwd.x * 1000, self.y - fwd.y * 1000, self.z - fwd.z * 1000)
            self.cam_local = far.to_local(self.transform)
        # pull the stamps a little toward the camera so the curved head
        # around each one never hides some of its pixels
        self.depth_offset(-2.5)
        eyes = c["eyes"]
        if lay is None:
            lay = {"eye": (1.15 * hd, hy - 0.25 * hd), "brow": (1.1 * hd, hy + 0.6 * hd),
                   "cheek": (2.05 * hd, hy - 1.1 * hd), "mouth": (0, hy - 1.6 * hd)}
        ex, ey = lay["eye"]
        for side in (-1, 1):
            x = side * ex
            lr = "_l" if side < 0 else "_r"
            if c["cheeks"]:
                self.glyph("cheek", side * lay["cheek"][0], lay["cheek"][1], PINKL)
            part = {"sharp": "eye_sharp" + lr, "lashes": "eye_lashes" + lr}.get(eyes, "eye_" + eyes)
            self.glyph(part, x, ey, K)
            if c["brows"] is not None:
                col = c["brows"] if c["brows"] != "worried" else c["hair"]
                part = "brow_worried" + lr if c["brows"] == "worried" else "brow"
                self.glyph(part, side * lay["brow"][0], lay["brow"][1], col)
            if self.glasses:
                self.glyph("glasses", x, ey, K)
        if c["mouth"] is not None:
            self.glyph("mouth_" + c["mouth"], 0, lay["mouth"][1], K, REDD)
        self.depth_offset(0)

    def draw_hat(self, c, hd, hy):
        hat = c["hat"]
        if hat is None:
            return
        kind, col = hat[0], hat[1]
        if kind == "cap":
            self.ell(0, hy + 2.2 * hd, -0.35 * hd, 3.7 * hd, 1.9 * hd, 3.7 * hd, col)
            self.ell(0, hy + 1.25 * hd, 2.7 * hd, 2.6 * hd, 0.32, 1.8 * hd, col)
        elif kind in ("straw", "sunhat", "farmhat"):
            brim = {"straw": 5.4, "sunhat": 6.4, "farmhat": 5.6}[kind] * hd
            self.ell(0, hy + 2.5 * hd, -0.3 * hd, 3.4 * hd, 1.9 * hd, 3.4 * hd, col)
            self.ell(0, hy + 1.75 * hd, -0.2 * hd, brim, 0.3, brim, col)
            band = hat[2] if len(hat) > 2 else (REDD if kind == "straw" else None)
            if band is not None:
                self.ell(0, hy + 2.05 * hd, -0.3 * hd, 3.45 * hd, 0.45, 3.45 * hd, band)
            if kind == "farmhat":
                self.ell(0, hy - 1.0 * hd, -2.2 * hd, 3.6 * hd, 2.6 * hd, 1.6 * hd, col)
        elif kind == "band":
            self.ell(0, hy + 1.3 * hd, -0.3 * hd, 3.75 * hd, 0.7 * hd, 3.7 * hd, col)
            self.ell(0, hy + 1.4 * hd, -3.7 * hd, 0.8, 0.7, 0.7, col, small=True)
        elif kind == "scarf":
            # head-shaped, like the hair, so the flat face shows in front
            self.prim(T(0, hy + 1.0 * hd, -0.85 * hd) * S(3.8 * hd, 3.0 * hd, 3.75 * hd), PRIMS["head"], col)
            self.ell(0, hy - 0.4 * hd, -3.9 * hd, 1.0, 0.8, 0.8, col, small=True)
            self.spots(0, hy + 1.0 * hd, -0.85 * hd, 3.8 * hd, 3.0 * hd, 3.75 * hd, FOAM, rows=(0.45,))

    # accessories -------------------------------------------------------
    def draw_acc(self, c, rx, ry, rz, by, hy, hd, sh_x, sh_y):
        for a in c["acc"]:
            kind = a[0] if isinstance(a, tuple) else a
            col = a[1] if isinstance(a, tuple) and len(a) > 1 else None
            if kind in ("lei", "pearls", "towel"):
                n = 12 if kind != "towel" else 16
                for i in range(n):
                    ang = 2 * math.pi * i / n
                    front = math.cos(ang)
                    y = by + ry * 0.72 - 0.7 * max(0.0, front)
                    if kind == "lei":
                        cc = col if i % 2 else a[2]
                        r, small = 0.85, True
                    elif kind == "pearls":
                        cc, r, small = FOAM, 0.42, True
                    else:
                        cc, r, small = col, 0.6, True
                    self.outline = None if kind == "pearls" else K
                    self.ell(math.sin(ang) * rx * 0.8, y, front * rz * 0.88, r, r, r, cc, small=small)
                self.outline = K
                if kind == "towel":
                    for side in (-1, 1):
                        self.ell(side * 1.1, by + 0.6, rz * 0.95, 0.6, 1.2, 0.35, col)
            elif kind == "flower":
                for i in range(5):
                    ang = 2 * math.pi * i / 5
                    self.ell(2.9 * hd + math.cos(ang) * 0.7, hy + 1.6 * hd + math.sin(ang) * 0.7, 1.4 * hd,
                             0.6, 0.6, 0.4, col, small=True)
                self.ell(2.9 * hd, hy + 1.6 * hd, 1.6 * hd, 0.35, 0.35, 0.35, YEL, small=True)
            elif kind == "beard":
                self.ell(0, hy - 2.5 * hd, 1.8 * hd, 2.0 * hd, 2.0 * hd, 1.5 * hd, col)
                self.ell(0, hy - 1.25 * hd, 2.9 * hd, 1.4 * hd, 0.5 * hd, 0.6, col, small=True)
            elif kind == "stubble":
                self.outline = None
                self.shaded(False)
                self.ell(0, hy - 2.25 * hd, 1.25 * hd, 2.5 * hd, 1.1 * hd, 2.15 * hd, SHADE[c["skin"]])
                self.shaded(True)
                self.outline = K
            elif kind == "glasses":
                pass  # drawn with the face glyphs
            elif kind == "earrings":
                for side in (-1, 1):
                    self.ell(side * 3.3 * hd, hy - 1.4 * hd, 0.2, 0.45, 0.45, 0.45, col, small=True)
            elif kind == "apron":
                self.ell(0, by - 0.9, rz * 0.62, rx * 0.72, ry * 1.1, rz * 0.45, col)
            elif kind == "backpack":
                self.box(T(0, by + 0.2, -rz - 1.0), Vec3(rx * 1.5, ry * 1.6, 2.2), col)
                self.box(T(0, by + 0.9, -rz - 2.15), Vec3(rx * 1.55, ry * 1.0, 0.3), REDD)
            elif kind == "headphones":
                for side in (-1, 1):
                    self.ell(side * 3.5 * hd, hy, 0, 0.8, 1.3, 1.3, col)
                for i in range(7):
                    ang = math.pi * i / 6
                    self.ell(math.cos(ang) * 3.6 * hd, hy + math.sin(ang) * 3.7 * hd, 0, 0.45, 0.45, 0.45,
                             col, small=True)
            elif kind == "buttons":
                self.outline = None
                for i in range(3):
                    self.ell(0, by + 1.0 - i * 1.0, rz * 0.98, 0.3, 0.3, 0.3, col, small=True)
                self.outline = K
            elif kind == "ties":
                for side in (-1, 1):
                    style = c["hair_style"]
                    if style == "twintails":
                        self.ell(side * 3.6 * hd, hy + 0.9 * hd, -0.8 * hd, 0.8, 0.6, 0.8, col, small=True)
                    else:
                        self.ell(side * 3.3 * hd, hy + 1.2 * hd, 0.4, 0.5, 0.5, 0.5, col, small=True)
            elif kind == "ribbon":
                for side in (-1, 1):
                    self.ball(T(side * 1.3, hy + 3.4 * hd, -0.4) * R(0, 0, side * 20) * S(1.4, 0.95, 0.6), col)
                self.ell(0, hy + 3.4 * hd, -0.3, 0.55, 0.55, 0.55, col, small=True)
            elif kind == "star":
                for i in range(5):
                    ang = 2 * math.pi * i / 5 + math.pi / 2
                    self.ell(2.6 * hd + math.cos(ang) * 0.6, hy + 2.2 * hd + math.sin(ang) * 0.6, 2.0 * hd,
                             0.45, 0.45, 0.3, col, small=True)
            elif kind == "cane":
                self.caps(T(sh_x + 1.2, 3.0, 1.4) * S(0.55, 3.2, 0.55), col)
                self.ell(sh_x + 1.2, 6.4, 1.4, 0.8, 0.6, 0.8, col, small=True)

    def draw_shadow(self, g):
        self.outline = None
        self.shaded(False)
        self.depth_offset(-0.05)
        # solid shadow in the darker tone of the ground below (no flickery dither)
        self.elli(self.untilt * T(0, 0.08, 0) * R(-90, 0, 0), 7 * (0.8 + 0.2 * g), 6, self.shadow_col)
        self.depth_offset(0)
        self.shaded(True)
        self.outline = K
