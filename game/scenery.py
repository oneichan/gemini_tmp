"""Island scenery: trees, rocks, flowers, houses and the shop.

Every model is built once into a single mesh of flat-colored faces (colors
come from a one-row palette image), so a detailed house is still one draw
call with one outline around it.
"""

import math
import random

from pyxel.cube import Mat4, Node, Primitive, Vec3

from palette import *  # noqa: F401,F403

PAL = None  # the palette image, set by the game after pyxel.init


def T(x, y, z):
    return Mat4.from_translation(Vec3(x, y, z))


# --------------------------------------------------------- mesh building
def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


class MeshBuilder:
    """Collects flat-colored triangles into one Primitive.

    Faces given an `inside` point are turned so they face away from it, so
    parts can be listed in any vertex order.
    """

    def __init__(self):
        self.pos, self.idx, self.uv = [], [], []

    def tri(self, a, b, c, col, inside=None):
        if inside is not None:
            n = cross(sub(b, a), sub(c, a))
            mid = ((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3, (a[2] + b[2] + c[2]) / 3)
            if dot(n, sub(mid, inside)) < 0:
                b, c = c, b
        n = len(self.pos) // 3
        for p in (a, b, c):
            self.pos += [p[0], p[1], p[2]]
            self.uv += [(col + 0.5) / NCOL, 0.5]
        self.idx += [n, n + 1, n + 2]

    def quad(self, a, b, c, d, col, inside=None):
        self.tri(a, b, c, col, inside)
        self.tri(a, c, d, col, inside)

    def box(self, x, y, z, sx, sy, sz, col, ry=0.0, top=None, rx=0.0):
        """Box centered at (x, y, z), turned ry degrees about y (then rx about x)."""
        cy_, sy_ = math.cos(math.radians(ry)), math.sin(math.radians(ry))
        cx_, sx_ = math.cos(math.radians(rx)), math.sin(math.radians(rx))

        def p(i, j, k):
            px, py, pz = i * sx / 2, j * sy / 2, k * sz / 2
            py, pz = py * cx_ - pz * sx_, py * sx_ + pz * cx_
            return (x + px * cy_ + pz * sy_, y + py, z - px * sy_ + pz * cy_)

        c = (x, y, z)
        for axis in range(3):
            for s in (-1, 1):
                corners = []
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    ijk = [0, 0, 0]
                    ijk[axis] = s
                    ijk[(axis + 1) % 3] = u
                    ijk[(axis + 2) % 3] = v
                    corners.append(p(*ijk))
                fc = top if (top is not None and axis == 1 and s == 1) else col
                self.quad(*corners, fc, inside=c)

    def tube(self, p0, p1, r0, r1, col, n=6, cap=True, twist=0.0):
        """Tapered n-sided prism from p0 to p1."""
        a = norm(sub(p1, p0))
        ref = (0, 0, 1) if abs(a[1]) > 0.9 else (0, 1, 0)
        u = norm(cross(a, ref))
        v = cross(a, u)
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2)

        def ring(p, r):
            out = []
            for i in range(n):
                t = 2 * math.pi * i / n + twist
                cu, sv = math.cos(t) * r, math.sin(t) * r
                out.append((p[0] + u[0] * cu + v[0] * sv, p[1] + u[1] * cu + v[1] * sv,
                            p[2] + u[2] * cu + v[2] * sv))
            return out

        lo, hi = ring(p0, r0), ring(p1, r1)
        for i in range(n):
            j = (i + 1) % n
            self.quad(lo[i], lo[j], hi[j], hi[i], col, inside=mid)
        if cap:
            for i in range(1, n - 1):
                self.tri(hi[0], hi[i], hi[i + 1], col, inside=mid)

    def blob(self, cx, cy, cz, rx, ry, rz, pick, rnd, jitter=0.12, subdiv=1):
        """A lumpy low-poly ball; pick(normal_y, rnd) gives each face's color."""
        t = (1 + 5 ** 0.5) / 2
        verts = [norm(v) for v in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
                                   (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]
        faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4),
                 (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8),
                 (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        for _ in range(subdiv):
            cache, nf = {}, []

            def midpoint(i, j):
                key = (min(i, j), max(i, j))
                if key not in cache:
                    a, b = verts[i], verts[j]
                    verts.append(norm(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)))
                    cache[key] = len(verts) - 1
                return cache[key]

            for a, b, c in faces:
                ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
                nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            faces = nf
        pts = []
        for v in verts:
            k = 1 + rnd.uniform(-jitter, jitter)
            pts.append((cx + v[0] * rx * k, cy + v[1] * ry * k, cz + v[2] * rz * k))
        center = (cx, cy, cz)
        for a, b, c in faces:
            ny = (verts[a][1] + verts[b][1] + verts[c][1]) / 3
            self.tri(pts[a], pts[b], pts[c], pick(ny, rnd), inside=center)

    def build(self):
        prim = Primitive(Primitive.MODE_TRIANGLES, self.pos, self.idx, uvs=self.uv)
        prim.compute_normals()
        return prim


MESHES = {}


def cached(key, make):
    if key not in MESHES:
        mb = MeshBuilder()
        make(mb)
        MESHES[key] = mb.build()
    return MESHES[key]


# --------------------------------------------------------------- scenery
class Static(Node):
    """Base for scenery placed on the ground at (x, z)."""

    def __init__(self, x, z, y, scale=1.0, turn=0.0):
        super().__init__()
        self.transform = T(x, y, z) * Mat4.from_euler(Vec3(0, turn, 0)) * Mat4.from_scale(Vec3(scale, scale, scale))
        self.outline = K
        self.x, self.z = x, z
        self.half_width = 0
        self.mesh = None

    def on_draw(self):
        self.prim(Mat4.IDENTITY, self.mesh, PAL)


def leaves(ny, rnd):
    """Leaf colors: sunlit tops, mid greens, darker undersides, a few speckles."""
    r = rnd.random()
    if ny > 0.45:
        return LEAFB if r < 0.3 else GRL
    if ny > -0.1:
        return LEAFY if r < 0.3 else GR
    return GRD if r < 0.4 else GR


def make_tree(mb, variant, fruit):
    rnd = random.Random(variant * 7 + 3)
    s = 1.0 + 0.12 * variant
    # trunk with a flared foot and two boughs
    mb.tube((0, 0, 0), (0, 1.2, 0), 2.0, 1.3, BARK, n=7, cap=False)
    mb.tube((0, 1.0, 0), (0.3, 8.5 * s, 0), 1.3, 0.8, BARK, n=7)
    for ang, h in ((40 + 50 * variant, 6.5), (220 + 30 * variant, 7.5)):
        a = math.radians(ang)
        mb.tube((0, h * s - 1.5, 0), (math.cos(a) * 3.6, h * s + 1.8, math.sin(a) * 3.6), 0.6, 0.3, BARKD, n=5)
    # a crown of overlapping leaf clumps
    clumps = [(0, 10.2, 0, 5.6)]
    for k in range(3):
        a = math.radians(k * 120 + 25 * variant + rnd.uniform(-15, 15))
        clumps.append((math.cos(a) * 3.4, 9.2 + rnd.uniform(-0.6, 2.4), math.sin(a) * 3.4, rnd.uniform(3.6, 4.4)))
    for x, y, z, r in clumps:
        mb.blob(x * s, y * s, z * s, r * s, r * s * 0.9, r * s, leaves, rnd, jitter=0.14)
    if fruit is not None:
        # hanging on the outside of the crown, mostly on the camera side
        for ang, el in ((110, -20), (30, 0), (160, 15), (75, 35), (-60, -10)):
            a, e = math.radians(ang), math.radians(el)
            fx, fy, fz = math.cos(a) * math.cos(e) * 6.0, 10.2 + math.sin(e) * 5.6, math.sin(a) * math.cos(e) * 6.0
            mb.blob(fx * s, fy * s, fz * s, 1.05, 1.05, 1.05,
                    lambda ny, r: SHADE[fruit] if ny < -0.5 else fruit, rnd, jitter=0.0, subdiv=0)


class Tree(Static):
    def __init__(self, x, z, y, fruit=None, seed=0):
        r = random.Random(seed)
        size = r.uniform(1.35, 1.6)
        super().__init__(x, z, y, size, turn=r.uniform(0, 360))
        self.fruit = fruit
        self.half_width = 9
        variant = seed % 3
        self.mesh = cached(("tree", variant, fruit), lambda mb: make_tree(mb, variant, fruit))


def make_pine(mb, variant):
    rnd = random.Random(variant + 50)
    mb.tube((0, 0, 0), (0, 1.0, 0), 1.5, 1.0, BARK, n=6, cap=False)
    mb.tube((0, 0.8, 0), (0, 6, 0), 1.0, 0.6, BARK, n=6)
    tiers = [(2.4, 6.0, 5.2), (5.6, 4.9, 4.6), (8.6, 3.7, 4.0), (11.2, 2.5, 3.6)]
    for k, (y, r, h) in enumerate(tiers):
        n = 9
        rim = []
        for i in range(2 * n):
            a = math.pi * i / n + k * 0.4 + variant
            rr = r * (1.0 if i % 2 == 0 else 0.72) * rnd.uniform(0.92, 1.06)
            droop = -0.7 if i % 2 == 0 else 0.0
            rim.append((math.cos(a) * rr, y + droop, math.sin(a) * rr))
        apex = (0, y + h, 0)
        under = (0, y + 0.9, 0)
        inside = (0, y + h * 0.3, 0)
        for i in range(2 * n):
            a, b = rim[i], rim[(i + 1) % (2 * n)]
            ny_col = GRD if rnd.random() < 0.7 else OLIVE
            if i % 2 == 0:
                ny_col = LEAF if rnd.random() < 0.6 else GRD
            mb.tri(a, b, apex, ny_col, inside=inside)
            mb.tri(a, b, under, LEAFD, inside=(0, y + 3, 0))


class Pine(Static):
    def __init__(self, x, z, y, seed=0):
        r = random.Random(seed + 99)
        super().__init__(x, z, y, r.uniform(1.35, 1.6), turn=r.uniform(0, 360))
        self.half_width = 8
        variant = seed % 2
        self.mesh = cached(("pine", variant), lambda mb: make_pine(mb, variant))


def make_rock(mb, variant):
    rnd = random.Random(variant + 200)

    def stone(ny, r):
        if ny > 0.55 and r.random() < 0.6:
            return MOSS
        return GRYL if ny > 0.2 else GRY if ny > -0.3 else GRYD

    mb.blob(0, 1.3, 0, 2.8, 1.9, 2.3, stone, rnd, jitter=0.2, subdiv=1)
    mb.blob(1.9, 0.8, 1.4, 1.5, 1.1, 1.4, stone, rnd, jitter=0.2, subdiv=0)
    mb.blob(-2.1, 0.5, 1.0, 0.9, 0.7, 0.9, stone, rnd, jitter=0.2, subdiv=0)


class Rock(Static):
    def __init__(self, x, z, y, seed=0):
        super().__init__(x, z, y, turn=seed * 67 % 360)
        self.mesh = cached(("rock", seed % 3), lambda mb: make_rock(mb, seed % 3))


def make_flower(mb, col):
    mb.tube((0, 0, 0), (0, 1.5, 0), 0.15, 0.12, GRD, n=3)
    mb.tri((0, 0.5, 0), (1.0, 0.9, 0.3), (0.9, 0.7, -0.3), GR, inside=(0, 0, 0))
    # a flat five-petal star, seen from above
    pts = []
    for i in range(10):
        a = math.pi * i / 5
        r = 1.0 if i % 2 == 0 else 0.45
        pts.append((math.cos(a) * r, 1.6, math.sin(a) * r))
    for i in range(10):
        mb.tri((0, 1.6, 0), pts[i], pts[(i + 1) % 10], col, inside=(0, 0, 0))
    mb.tube((0, 1.55, 0), (0, 1.8, 0), 0.35, 0.3, YEL, n=4)


class Flower(Static):
    def __init__(self, x, z, y, col):
        super().__init__(x, z, y, turn=(x * 13 + z * 7) % 360)
        self.outline = None
        self.mesh = cached(("flower", col), lambda mb: make_flower(mb, col))


# ----------------------------------------------------------- buildings
def gable_roof(mb, w, d, y0, h, col, rows=5, over=2.0):
    """Shingled gable roof, ridge along x, eaves at y0, overhanging the walls."""
    x0, x1 = -w / 2 - over, w / 2 + over
    zr = d / 2 + over
    alt = MID.get(col, SHADE[col])
    hz = zr * h / (d / 2)  # height gained over the overhang too
    for side in (-1, 1):
        for i in range(rows):
            t0, t1 = i / rows, (i + 1) / rows
            z0, z1 = side * zr * (1 - t0), side * zr * (1 - t1)
            ya, yb = y0 + h - hz + hz * t0, y0 + h - hz + hz * t1
            lift = 0.45  # each row's lower edge stands proud of the next
            inside = (0, y0, 0)
            c = col if i % 2 == 0 else alt
            a, b = (x0, ya + lift, z0), (x1, ya + lift, z0)
            e, f = (x1, yb, z1), (x0, yb, z1)
            mb.quad(a, b, e, f, c, inside=inside)
            # the shingle row's front edge
            mb.quad((x0, ya, z0), (x1, ya, z0), b, a, SHADE[col], inside=(0, ya + 5, 0))
            # gable-end slivers of this row
            for x in (x0, x1):
                mb.tri((x, ya, z0), (x, ya + lift, z0), (x, yb, z1), SHADE[col], inside=(0, ya, z0))
        # soffit under the overhang
        mb.quad((x0, y0 + h - hz, side * zr), (x1, y0 + h - hz, side * zr),
                (x1, y0, side * d / 2), (x0, y0, side * d / 2), TRK, inside=(0, y0 + 10, 0))
    # ridge cap
    mb.box(0, y0 + h + 0.35, 0, w + 2 * over + 0.4, 0.9, 1.4, SHADE[col])
    # bargeboards along the gable edges
    for x in (x0 - 0.15, x1 + 0.15):
        for side in (-1, 1):
            p0 = (x, y0 + h - hz + 0.1, side * zr)
            p1 = (x, y0 + h + 0.3, 0)
            mb.tube(p0, p1, 0.4, 0.4, WHITE, n=4, twist=math.pi / 4)


def window(mb, x, y, z, w, h, facing, shutters=None, box=True):
    """A framed window with a cross bar on a wall facing +z (0) or +x (90/-90)."""
    ry = facing

    def at(dx, dy, dz):
        a = math.radians(ry)
        return (x + dx * math.cos(a) + dz * math.sin(a), y + dy, z - dx * math.sin(a) + dz * math.cos(a))

    def bx(dx, dy, dz, sx, sy, sz, col):
        p = at(dx, dy, dz)
        mb.box(p[0], p[1], p[2], sx, sy, sz, col, ry=ry)

    bx(0, 0, 0.05, w + 0.9, h + 0.9, 0.4, WHITE)
    bx(0, 0, 0.2, w, h, 0.4, GLASS)
    bx(-w * 0.22, h * 0.18, 0.32, w * 0.25, h * 0.3, 0.2, GLASSL)
    bx(0, 0, 0.35, 0.35, h, 0.3, WHITE)
    bx(0, 0, 0.35, w, 0.35, 0.3, WHITE)
    bx(0, -h / 2 - 0.55, 0.35, w + 1.4, 0.4, 1.1, WHITE)  # sill
    if shutters is not None:
        for s in (-1, 1):
            bx(s * (w / 2 + 1.15), 0, 0.15, 1.3, h + 0.6, 0.35, shutters)
            bx(s * (w / 2 + 1.15), h * 0.2, 0.35, 0.9, 0.25, 0.2, SHADE[shutters])
            bx(s * (w / 2 + 1.15), -h * 0.2, 0.35, 0.9, 0.25, 0.2, SHADE[shutters])
    if box:
        bx(0, -h / 2 - 1.5, 0.9, w + 0.6, 1.3, 1.4, CLAYD)
        rnd = random.Random(int(x * 10 + z))
        for i in range(5):
            dx = (i - 2) * w / 5
            bx(dx, -h / 2 - 0.6, 0.9, 0.9, 0.8, 0.9, GR if i % 2 else LEAFY)
            if i % 2 == 0:
                bx(dx, -h / 2 - 0.2, 1.0, 0.7, 0.6, 0.7, rnd.choice((RED, PINK, YEL, WHITE, LAV)))


def make_house(mb, roof):
    # stone footing, walls with corner posts and a band under the eaves
    mb.box(0, 0.6, 0, 21, 1.2, 17, GRY, top=GRYL)
    for i in range(7):
        mb.box(-9 + i * 3, 0.6, 8.55, 2.6, 0.9, 0.2, GRYL if i % 2 else GRY)
    mb.box(0, 6.7, 0, 20, 11, 16, CREAM)
    for sx in (-1, 1):
        for sz in (-1, 1):
            mb.box(sx * 9.8, 6.7, sz * 7.8, 1.0, 11, 1.0, WHITE)
    mb.box(0, 11.6, 0, 20.4, 0.8, 16.4, WHITE)
    # siding lines
    for y in (3.4, 5.6, 7.8, 10.0):
        mb.box(0, y, 8.05, 18.6, 0.18, 0.12, CREAMD)
        mb.box(0, y, -8.05, 18.6, 0.18, 0.12, CREAMD)
    # gable ends
    for sx in (-1, 1):
        x = sx * 10
        mb.tri((x, 12.2, -8), (x, 12.2, 8), (x, 20.6, 0), CREAM, inside=(0, 14, 0))
        mb.tube((x, 15.4, 0), (x + sx * 0.35, 15.4, 0), 1.6, 1.6, WHITE, n=8)
        mb.tube((x + sx * 0.3, 15.4, 0), (x + sx * 0.45, 15.4, 0), 1.15, 1.15, GLASS, n=8)
    gable_roof(mb, 20, 16, 12.6, 8, roof)
    # chimney
    mb.box(6, 18.5, -2.5, 2.6, 6.5, 2.6, BRICK)
    for k in range(3):
        mb.box(6, 16.4 + k * 1.7, -2.5, 2.7, 0.2, 2.7, BRICKL)
    mb.box(6, 22.0, -2.5, 3.3, 0.7, 3.3, GRYD)
    # door: frame, panels, knob, hood, step and lamp
    mb.box(0, 5.9, 8.1, 6.2, 10.6, 0.5, WHITE)
    mb.box(0, 5.6, 8.3, 5.0, 9.8, 0.5, TRK)
    for py in (3.2, 7.6):
        mb.box(0, py, 8.6, 3.6, 3.2, 0.2, BARKL)
    mb.box(1.7, 5.4, 8.75, 0.6, 0.6, 0.5, YEL)
    mb.box(0, 0.4, 10.0, 7.4, 0.8, 2.6, GRYL)
    mb.box(4.3, 8.6, 8.4, 0.9, 1.4, 0.9, LAMP)
    mb.box(4.3, 9.5, 8.4, 1.2, 0.4, 1.2, K)
    # windows: front with shutters and flower boxes, and one on every other side
    for wx in (-6.3, 6.3):
        window(mb, wx, 7.2, 8.05, 3.8, 3.6, 0, shutters=roof)
    window(mb, 0, 7.2, -8.05, 4.2, 3.6, 180, box=False)
    for sx in (-1, 1):
        window(mb, sx * 10.05, 7.2, 0, 3.6, 3.6, 90 * sx, box=False)
    # mailbox by the path
    mb.tube((-12.5, 0, 9.5), (-12.5, 4.0, 9.5), 0.3, 0.3, BARK, n=4)
    mb.box(-12.5, 4.6, 9.5, 1.4, 1.3, 2.0, roof)
    mb.box(-11.7, 5.1, 9.2, 0.15, 1.1, 0.4, RED)


class House(Static):
    def __init__(self, x, z, y, roof, scale=1.0):
        super().__init__(x, z, y, scale)
        self.roof = roof
        self.mesh = cached(("house", roof), lambda mb: make_house(mb, roof))


def make_shop(mb):
    mb.box(0, 0.6, 0, 25, 1.2, 17, GRY, top=GRYL)
    mb.box(0, 6.7, 0, 24, 11, 16, CREAM)
    for sx in (-1, 1):
        for sz in (-1, 1):
            mb.box(sx * 11.8, 6.7, sz * 7.8, 1.0, 11, 1.0, BARK)
    # flat roof with a wooden rim
    mb.box(0, 12.6, 0, 25, 1.4, 17, TRK, top=BARKL)
    mb.box(0, 13.6, 0, 23, 0.6, 15, SANDD)
    # striped awning with a scalloped edge
    stripes = 8
    for i in range(stripes):
        col = ORG if i % 2 else WHITE
        x = -12 + (i + 0.5) * 24 / stripes
        mb.box(x, 10.6, 10.2, 24 / stripes, 0.4, 5.0, col, rx=25)
        p = (x, 8.6, 12.5)
        mb.tri((p[0] - 1.5, p[1], p[2]), (p[0] + 1.5, p[1], p[2]), (p[0], p[1] - 1.2, p[2]), col,
               inside=(x, 8, 10))
    # big display window and the door
    mb.box(-5, 6.5, 8.05, 11, 6.6, 0.4, BARK)
    mb.box(-5, 6.5, 8.25, 10, 5.8, 0.4, GLASS)
    mb.box(-7.5, 7.6, 8.4, 2.2, 2.6, 0.2, GLASSL)
    mb.box(-5, 6.5, 8.45, 0.4, 5.8, 0.3, BARK)
    mb.box(6, 5.9, 8.1, 6.0, 10.6, 0.5, BARK)
    mb.box(6, 5.6, 8.3, 4.8, 9.8, 0.5, BARKL)
    mb.box(6, 7.2, 8.5, 3.4, 4.0, 0.3, GLASS)
    mb.box(7.6, 5.0, 8.65, 0.5, 0.5, 0.5, YEL)
    mb.box(6, 0.4, 10.2, 6.6, 0.8, 2.6, GRYL)
    # sign board on the roof
    mb.box(0, 16.0, 6.0, 14, 5, 1, TRK)
    mb.box(0, 16.0, 6.6, 12.4, 3.6, 0.4, PAPER)
    for sx in (-1, 1):
        mb.box(sx * 5, 14.4, 5.0, 0.6, 2.4, 0.6, TRKD)
    # fruit stand: crates in front of the window
    rnd = random.Random(4)
    for i, c in enumerate((ORG, RED, PINK, YEL)):
        x = -9.2 + i * 2.9
        mb.box(x, 1.8, 10.0, 2.6, 2.2, 2.4, BARKL, top=BARK)
        mb.box(x, 1.8, 11.25, 2.7, 0.3, 0.1, BARK)
        for k in range(3):
            mb.blob(x + (k - 1) * 0.75, 3.1 + (k == 1) * 0.35, 10.0 + rnd.uniform(-0.4, 0.4), 0.55, 0.55, 0.55,
                    lambda ny, r, c=c: c if ny > -0.3 else SHADE[c], rnd, jitter=0.05, subdiv=0)
    # potted plants by the door
    for x in (2.2, 9.8):
        mb.tube((x, 1.2, 10.4), (x, 3.0, 10.4), 0.8, 1.05, CLAY, n=8)
        mb.blob(x, 4.0, 10.4, 1.4, 1.3, 1.4, leaves, rnd, jitter=0.18, subdiv=0)


class Shop(Static):
    def __init__(self, x, z, y, scale=1.0):
        super().__init__(x, z, y, scale)
        self.mesh = cached(("shop",), make_shop)

    def on_draw(self):
        super().on_draw()
        self.text(Vec3(-5, 17, 7.2), "SHOP", RED)
