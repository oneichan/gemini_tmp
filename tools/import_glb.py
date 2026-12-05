"""Convert a rigidly skinned character GLB into rigid parts for pyxel.cube.

Pyxel's own GLB import reads node animation but not skinned meshes or
external textures. Many low-poly characters (Kenney's Mini Characters, for
one) are skinned with every vertex bound to a single bone, so they come
apart cleanly into one rigid piece per bone. For each bone this writes:

- the pivot (the bone's rest position),
- the triangles bound to it, in model space,
- one sRGB color per triangle, sampled from the base color texture at the
  triangle's UV centroid.

The game recolors those per-triangle colors into its own palette and
animates the pieces itself, so the output is plain data.

Smoothly skinned models are first put in their rest pose (each vertex
blended by its weights) and each triangle then goes to the bone most of its
vertices follow; --groups merges bones into larger rigid parts (say upper
arm, forearm and hand into one arm).

Usage: python3 tools/import_glb.py MODEL.glb [--texture T.png] [--groups G.json] > out.json
"""

import json
import struct
import sys
import zlib
from pathlib import Path

COMP = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path):
    data = Path(path).read_bytes()
    assert data[:4] == b"glTF"
    pos, doc, binary = 12, None, b""
    while pos < len(data):
        length, kind = struct.unpack_from("<II", data, pos)
        chunk = data[pos + 8:pos + 8 + length]
        if kind == 0x4E4F534A:
            doc = json.loads(chunk)
        elif kind == 0x004E4942:
            binary = chunk
        pos += 8 + length
    return doc, binary


def accessor(doc, binary, i):
    acc = doc["accessors"][i]
    view = doc["bufferViews"][acc["bufferView"]]
    n, fmt = NCOMP[acc["type"]], COMP[acc["componentType"]]
    size = struct.calcsize(fmt)
    stride = view.get("byteStride", n * size)
    base = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    out = []
    for k in range(acc["count"]):
        vals = struct.unpack_from("<" + fmt * n, binary, base + k * stride)
        out.append(vals if n > 1 else vals[0])
    return out


def read_png(path):
    """Minimal PNG reader (8-bit RGB, RGBA or palette) -> (w, h, rgb rows)."""
    data = Path(path).read_bytes()
    pos, idat, plte, trns = 8, b"", None, None
    while pos < len(data):
        length, = struct.unpack_from(">I", data, pos)
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
        elif kind == b"PLTE":
            plte = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    assert depth == 8, "only 8-bit PNGs"
    bpp = {2: 3, 6: 4, 3: 1, 0: 1, 4: 2}[ctype]
    raw = zlib.decompress(idat)
    rows, prev, i = [], bytearray(w * bpp), 0
    for _ in range(h):
        f = raw[i]
        line = bytearray(raw[i + 1:i + 1 + w * bpp])
        i += 1 + w * bpp
        for x in range(len(line)):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        if ctype == 3:
            rows.append([plte[v] for v in line])
        elif ctype == 0:
            rows.append([(v, v, v) for v in line])
        else:
            rows.append([tuple(line[x * bpp:x * bpp + 3]) for x in range(w)])
    return w, h, rows


def local_matrix(node):
    import numpy as np
    if "matrix" in node:
        return np.array(node["matrix"], dtype=float).reshape(4, 4).T  # glTF is column-major
    m = np.eye(4)
    t = node.get("translation", [0, 0, 0])
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = node.get("scale", [1, 1, 1])
    r = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    m[:3, :3] = r * [sx, sy, sz]
    m[:3, 3] = t
    return m


def node_globals(doc):
    """Rest-pose global matrix of every node, and each node's parent."""
    parents = {}
    for i, n in enumerate(doc["nodes"]):
        for c in n.get("children", []):
            parents[c] = i
    cache = {}

    def glob(i):
        if i not in cache:
            m = local_matrix(doc["nodes"][i])
            cache[i] = glob(parents[i]) @ m if i in parents else m
        return cache[i]

    return {i: glob(i) for i in range(len(doc["nodes"]))}, parents


def main():
    import argparse
    import numpy as np
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("--texture", help="base color texture (else per-triangle UVs are kept)")
    ap.add_argument("--groups", help="JSON {part: [bone names]} to merge bones into rigid parts")
    ap.add_argument("--scale", type=float, default=1.0)
    args = ap.parse_args()

    doc, binary = read_glb(args.glb)
    texels = None
    if args.texture:
        tw, th, texels = read_png(args.texture)
    gm, parents = node_globals(doc)
    names = [n.get("name", f"node{i}") for i, n in enumerate(doc["nodes"])]
    group_of = {}
    if args.groups:
        for part, bones in json.loads(Path(args.groups).read_text()).items():
            for bone in bones:
                group_of[bone] = part
    mats = [m.get("name", f"mat{i}") for i, m in enumerate(doc.get("materials", []))]

    parts = {}
    for node in doc["nodes"]:
        if "mesh" not in node or "skin" not in node:
            continue
        skin = doc["skins"][node["skin"]]
        joints = skin["joints"]
        ibm = accessor(doc, binary, skin["inverseBindMatrices"])
        # rest pose: global joint matrix times inverse bind matrix
        jm = [gm[j] @ np.array(ibm[k], dtype=float).reshape(4, 4).T for k, j in enumerate(joints)]
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            attr = prim["attributes"]
            P = accessor(doc, binary, attr["POSITION"])
            UV = accessor(doc, binary, attr["TEXCOORD_0"]) if "TEXCOORD_0" in attr else None
            J = accessor(doc, binary, attr["JOINTS_0"])
            W = accessor(doc, binary, attr["WEIGHTS_0"])
            I = accessor(doc, binary, prim["indices"])
            mat = mats[prim["material"]] if "material" in prim else ""
            rest, bone = [], []
            for v in range(len(P)):
                p = np.array([*P[v], 1.0])
                q = sum(W[v][k] * (jm[J[v][k]] @ p) for k in range(4) if W[v][k] > 0)
                rest.append([round(float(x) * args.scale, 4) for x in q[:3]])
                # the bone with the largest weight owns the vertex
                bone.append(joints[J[v][max(range(4), key=lambda k: W[v][k])]])
            for t in range(0, len(I), 3):
                tri = I[t:t + 3]
                owners = [bone[v] for v in tri]
                owner = max(set(owners), key=owners.count)
                key = group_of.get(names[owner], names[owner])
                if key not in parts:
                    piv = gm[owner][:3, 3] * args.scale
                    parts[key] = {"pivot": [round(float(x), 4) for x in piv], "pos": [], "tri": [],
                                  "uv": [], "mat": [], "rgb": []}
                part = parts[key]
                ids = []
                for v in tri:
                    part["pos"].append(rest[v])
                    ids.append(len(part["pos"]) - 1)
                part["tri"].append(ids)
                part["mat"].append(mat)
                if UV is not None:
                    u = sum(UV[v][0] for v in tri) / 3
                    w = sum(UV[v][1] for v in tri) / 3
                    part["uv"].append([round(u, 4), round(w, 4)])
                    if texels is not None:
                        x = min(tw - 1, max(0, int(u * tw)))
                        y = min(th - 1, max(0, int(w * th)))
                        part["rgb"].append("%02x%02x%02x" % texels[y][x])
    json.dump(parts, sys.stdout)


if __name__ == "__main__":
    main()
