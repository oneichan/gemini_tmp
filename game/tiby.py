"""The Tiby base body (CC0, by PINKCANNON), baked by tools/bake_tiby.py.

Every islander shares the same shapes; only a tiny "slot" image differs per
person. Each triangle's UV points at one pixel of that image (skin, hair,
top, ...), so recoloring a person is just a different image.
"""

import json

import pyxel
from pyxel.cube import Primitive

DATA = None
SHAPES = {}


def data():
    global DATA
    if DATA is None:
        with open("assets/tiby.json") as f:
            DATA = json.load(f)
    return DATA


def slots():
    return data()["slots"]


def _build(tri, slot, pos):
    # vertices are shared within a slot, so normals come out smooth
    n = len(data()["slots"])
    p, uv, idx, ids = [], [], [], {}
    for (a, b, c), s in zip(tri, slot):
        for v in (a, b, c):
            if (v, s) not in ids:
                ids[(v, s)] = len(ids)
                p += pos[3 * v:3 * v + 3]
                uv += [(s + 0.5) / n, 0.5]
            idx.append(ids[(v, s)])
    prim = Primitive(Primitive.MODE_TRIANGLES, p, idx, uvs=uv)
    prim.compute_normals()
    return prim


def body(frame):
    """Body shape for a pose: "stand" or "walk0".."walk7"."""
    key = ("body", frame)
    if key not in SHAPES:
        b = data()["body"]
        SHAPES[key] = _build(b["tri"], b["slot"], b["frames"][frame])
    return SHAPES[key]


BANGS_Y = 1.5  # Tiby's fringe is cut off below this height so both eyes show


def preload():
    """Build every pose up front, so the first steps never wait for one."""
    for k in data()["body"]["frames"]:
        body(k)
    head()


def head():
    if "head" not in SHAPES:
        h = data()["head"]
        hair = data()["slots"].index("hair")
        pos = h["pos"]
        tri, slot = [], []
        for t, s in zip(h["tri"], h["slot"]):
            if s == hair:
                ys = [pos[3 * v + 1] for v in t]
                zs = [pos[3 * v + 2] for v in t]
                if sum(zs) / 3 > 0.5 and sum(ys) / 3 < BANGS_Y:
                    continue
            tri.append(t)
            slot.append(s)
        SHAPES["head"] = _build(tri, slot, pos)
    return SHAPES["head"]


def neck():
    return data()["head"]["pivot"]


def frame_count(gait):
    """How many poses the "walk" or "run" cycle has."""
    return sum(1 for k in data()["body"]["frames"] if k.startswith(gait))


def slot_image(colors):
    """colors: {slot name: palette index} -> Image to draw with."""
    names = slots()
    img = pyxel.Image(len(names), 1)
    for i, name in enumerate(names):
        img.pset(i, 0, colors[name])
    return img


def face_z(x, y):
    """Front depth of the face skin at (x, y) relative to the neck pivot."""
    f = data()["face"]
    gx = (x - f["x0"]) / f["step"]
    gy = (y - f["y0"]) / f["step"]
    i, j = int(gy), int(gx)
    zs = f["z"]
    i = max(0, min(len(zs) - 2, i))
    j = max(0, min(len(zs[0]) - 2, j))
    ty, tx = gy - i, gx - j
    corners = [zs[i][j], zs[i][j + 1], zs[i + 1][j], zs[i + 1][j + 1]]
    if any(c is None for c in corners):
        known = [c for c in corners if c is not None]
        return max(known) if known else 0.0
    top = corners[0] + (corners[1] - corners[0]) * tx
    bot = corners[2] + (corners[3] - corners[2]) * tx
    return top + (bot - top) * ty
