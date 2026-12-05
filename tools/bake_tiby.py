"""Bake the Tiby character (CC0, by PINKCANNON) into poses for the game.

Tiby is smoothly skinned, so moving whole parts would tear the shoulders and
hips. Instead the poses are computed here with proper skinning and stored
as plain vertex positions: a standing pose with the arms down, plus a walk
cycle. The game swaps between them and only adds a body bob.

The model has no painted texture, only a UV layout, so each triangle gets a
color *slot* (skin, hair, top, sleeve, ...) from its UV island, material
and bone. Each islander then fills the slots with their own colors.

Output: game/assets/tiby.json
  body: {"tri": [...], "slot": [...], "frames": {name: [x, y, z, ...]}}
  head: {"tri": [...], "slot": [...], "pos": [...], "pivot": [x, y, z]}
  face: front depth of the face on a grid, for placing the pixel-art face

Usage: python3 tools/bake_tiby.py tiby.glb
(the GLB converted from the original FBX, e.g. with
 `assimp export tiby-3d-rigged-model.fbx tiby.glb -fglb2`)
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from import_glb import accessor, node_globals, read_glb  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCALE = 0.01  # the FBX is in centimetres
SLOTS = ["skin", "hair", "top", "sleeve", "forearm", "bottom", "shin", "shoes"]
HEAD_BONES = {"Neck", "Head", "Head_end"}
HANG = 68  # degrees the arms are lowered from the model's T-like pose
RUN_FRAMES = 16
WALK_FRAMES = 24  # one pose per game frame or so, for a smooth walk


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    if axis == "x":
        m[1:3, 1:3] = [[c, -s], [s, c]]
    elif axis == "y":
        m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    else:  # z
        m[0:2, 0:2] = [[c, -s], [s, c]]
    return m


def about(pivot, r):
    t, ti = np.eye(4), np.eye(4)
    t[:3, 3] = pivot
    ti[:3, 3] = -pivot
    return t @ r @ ti


ELBOW = 12  # elbows are always a little bent, more on the forward swing
# gait: (thigh swing, extra knee bend at mid-swing, arm swing, extra elbow bend,
# how far the arms are lowered), degrees; running arms swing a little out to the sides
WALK = (32, 60, 32, 22, HANG)
RUN = (44, 85, 48, 45, HANG - 12)


def pose_for(phase, gait=WALK):
    """World rotations per bone (None = standing).

    Angles about x: positive turns a hanging limb backward. In the rest pose
    the arms point sideways, so elbows bend about y there (before the arms
    are lowered) to fold the forearms forward.
    """
    s = 0.0 if phase is None else math.sin(phase)
    c = 0.0 if phase is None else math.cos(phase)
    THIGH, KNEE, ARM, BEND, hang = gait
    p = {
        # opposite arm to leg: the left arm swings forward as the left leg goes back
        "Upper Arm.L": rot("x", -ARM * s) @ rot("z", -hang),
        "Upper Arm.R": rot("x", ARM * s) @ rot("z", hang),
        "Lower Arm.L": rot("y", -(ELBOW + BEND * max(0.0, s))),
        "Lower Arm.R": rot("y", ELBOW + BEND * max(0.0, -s)),
    }
    if phase is None:
        return p
    for side, sign in (("L", 1), ("R", -1)):
        thigh = THIGH * s * sign
        # the knee folds while the leg swings forward (its angle shrinking)
        # and is nearly straight while the leg carries the body
        swing = max(0.0, -c * sign)
        knee = 6 + KNEE * swing ** 1.5
        p["Upper Leg." + side] = rot("x", thigh)
        p["Lower Leg." + side] = rot("x", knee)
        # keep the sole closer to level
        p["Foot." + side] = rot("x", -0.55 * (thigh + knee))
    return p


def main():
    doc, binary = read_glb(sys.argv[1])
    gm, parents = node_globals(doc)
    names = [n.get("name", "") for n in doc["nodes"]]
    mats = [m.get("name", "") for m in doc.get("materials", [])]

    meshes = []
    for node in doc["nodes"]:
        if "mesh" in node and "skin" in node:
            skin = doc["skins"][node["skin"]]
            ibm = accessor(doc, binary, skin["inverseBindMatrices"])
            rest = [gm[j] @ np.array(ibm[k]).reshape(4, 4).T for k, j in enumerate(skin["joints"])]
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                meshes.append((skin["joints"], rest, prim))

    def skinning(pose):
        """Per joint node: delta (world) * rest skinning matrix."""
        delta = {}

        def d(i):
            if i in delta:
                return delta[i]
            base = d(parents[i]) if i in parents else np.eye(4)
            r = pose.get(names[i])
            delta[i] = base @ about(gm[i][:3, 3], r) if r is not None else base
            return delta[i]
        return d

    # gather vertices once, with their weights
    verts, tris, slots, head_tri = [], [], [], []
    for joints, rest, prim in meshes:
        a = prim["attributes"]
        P = accessor(doc, binary, a["POSITION"])
        UV = accessor(doc, binary, a["TEXCOORD_0"])
        J = accessor(doc, binary, a["JOINTS_0"])
        W = accessor(doc, binary, a["WEIGHTS_0"])
        I = accessor(doc, binary, prim["indices"])
        mat = mats[prim["material"]]
        base = len(verts)
        for v in range(len(P)):
            verts.append((np.array([*P[v], 1.0]), [(joints[J[v][k]], rest[J[v][k]], W[v][k])
                                                    for k in range(4) if W[v][k] > 0]))
        for t in range(0, len(I), 3):
            tri = [base + i for i in I[t:t + 3]]
            u = sum(UV[i][0] for i in I[t:t + 3]) / 3
            w = sum(UV[i][1] for i in I[t:t + 3]) / 3
            owners = [max(verts[i][1], key=lambda x: x[2])[0] for i in tri]
            bone = names[max(set(owners), key=owners.count)]
            if mat == "Hair":
                slot = "hair"
            elif u < 0.56 and w > 0.33 or bone in HEAD_BONES:
                slot = "skin"  # head island
            elif u >= 0.56 and w > 0.33:
                slot = "top"  # body island
            elif bone.startswith("Upper Arm"):
                slot = "sleeve"
            elif bone.startswith("Lower Arm"):
                slot = "forearm"
            elif bone.startswith("Hand"):
                slot = "skin"
            elif bone.startswith("Upper Leg"):
                slot = "bottom"
            elif bone.startswith("Lower Leg"):
                slot = "shin"
            elif bone.startswith("Foot"):
                slot = "shoes"
            else:
                slot = "top"
            tris.append(tri)
            slots.append(SLOTS.index(slot))
            head_tri.append(bone in HEAD_BONES)

    def posed(pose):
        d = skinning(pose)
        out = []
        for p, infl in verts:
            q = sum(w * (d(j) @ r @ p) for j, r, w in infl)
            out.append(q[:3] * SCALE)
        return out

    stand = posed(pose_for(None))
    frames = {"stand": stand}
    for k in range(WALK_FRAMES):
        frames[f"walk{k}"] = posed(pose_for(2 * math.pi * k / WALK_FRAMES))
    for k in range(RUN_FRAMES):
        frames[f"run{k}"] = posed(pose_for(2 * math.pi * k / RUN_FRAMES, RUN))

    # split: the head (rigid on the neck) is one shape; the body has frames
    used_head = sorted({i for t, h in zip(tris, head_tri) if h for i in t})
    used_body = sorted({i for t, h in zip(tris, head_tri) if not h for i in t})
    hmap = {v: k for k, v in enumerate(used_head)}
    bmap = {v: k for k, v in enumerate(used_body)}
    neck = gm[names.index("Neck")][:3, 3] * SCALE

    def flat(ps, ids, sub=None):
        out = []
        for i in ids:
            p = ps[i] - (sub if sub is not None else 0)
            out += [round(float(x), 3) for x in p]
        return out

    body = {"tri": [[bmap[i] for i in t] for t, h in zip(tris, head_tri) if not h],
            "slot": [s for s, h in zip(slots, head_tri) if not h],
            "frames": {k: flat(v, used_body) for k, v in frames.items()}}
    head = {"tri": [[hmap[i] for i in t] for t, h in zip(tris, head_tri) if h],
            "slot": [s for s, h in zip(slots, head_tri) if h],
            "pos": flat(stand, used_head, neck),
            "pivot": [round(float(x), 4) for x in neck]}

    # front depth of the face skin, on a grid relative to the neck pivot
    face_tris = [[stand[i] - neck for i in t] for t, h, s in zip(tris, head_tri, slots)
                 if h and SLOTS[s] == "skin"]
    xs = [round(-1.0 + 0.1 * i, 2) for i in range(21)]
    ys = [round(-0.2 + 0.1 * i, 2) for i in range(30)]
    grid = []
    for y in ys:
        row = []
        for x in xs:
            best = None
            for a, b, c in face_tris:
                z = ray_z(x, y, a, b, c)
                if z is not None and (best is None or z > best):
                    best = z
            row.append(None if best is None else round(best, 3))
        grid.append(row)
    face = {"x0": xs[0], "y0": ys[0], "step": 0.1, "z": grid}

    out = {"license": "Tiby 3D rigged model by PINKCANNON, CC0 1.0 "
                      "(https://opengameart.org/content/tiby-3d-rigged-model)",
           "slots": SLOTS, "body": body, "head": head, "face": face}
    path = ROOT / "game" / "assets" / "tiby.json"
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(f"{path}: {len(body['tri'])} body + {len(head['tri'])} head triangles, "
          f"{len(frames)} poses, {path.stat().st_size / 1e3:.0f} KB")


def ray_z(x, y, a, b, c):
    """z where the line (x, y, *) crosses triangle abc, or None."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = a, b, c
    det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(det) < 1e-12:
        return None
    l1 = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / det
    l2 = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / det
    l3 = 1 - l1 - l2
    if min(l1, l2, l3) < -1e-6:
        return None
    return l1 * az + l2 * bz + l3 * cz


if __name__ == "__main__":
    main()
