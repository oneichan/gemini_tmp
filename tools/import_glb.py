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

Usage: python3 tools/import_glb.py MODEL.glb [TEXTURE.png] > out.json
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


def node_globals(doc):
    """Rest-pose global translation of every node (rotations are identity in
    the models this is meant for; scale is ignored)."""
    parents = {}
    for i, n in enumerate(doc["nodes"]):
        for c in n.get("children", []):
            parents[c] = i
    out = {}
    for i in range(len(doc["nodes"])):
        x = y = z = 0.0
        k = i
        while k is not None:
            t = doc["nodes"][k].get("translation", [0, 0, 0])
            x, y, z = x + t[0], y + t[1], z + t[2]
            k = parents.get(k)
        out[i] = (x, y, z)
    return out, parents


def main():
    glb = sys.argv[1]
    doc, binary = read_glb(glb)
    tex = sys.argv[2] if len(sys.argv) > 2 else None
    if tex is None and doc.get("images"):
        tex = str(Path(glb).parent / doc["images"][0]["uri"])
    tw, th, texels = read_png(tex)
    gpos, parents = node_globals(doc)
    names = [n.get("name", f"node{i}") for i, n in enumerate(doc["nodes"])]

    parts = {}
    for node in doc["nodes"]:
        if "mesh" not in node or "skin" not in node:
            continue
        joints = doc["skins"][node["skin"]]["joints"]
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            attr = prim["attributes"]
            P = accessor(doc, binary, attr["POSITION"])
            UV = accessor(doc, binary, attr["TEXCOORD_0"])
            J = accessor(doc, binary, attr["JOINTS_0"])
            W = accessor(doc, binary, attr["WEIGHTS_0"])
            I = accessor(doc, binary, prim["indices"])
            # the bone with the largest weight owns the vertex
            bone = [joints[J[v][max(range(4), key=lambda k: W[v][k])]] for v in range(len(P))]
            for t in range(0, len(I), 3):
                a, b, c = I[t], I[t + 1], I[t + 2]
                owner = bone[a]
                part = parts.setdefault(names[owner], {"pivot": gpos[owner], "parent": names[parents[owner]] if owner in parents else None,
                                                       "pos": [], "tri": [], "rgb": []})
                ids = []
                for v in (a, b, c):
                    part["pos"].append([round(x, 5) for x in P[v]])
                    ids.append(len(part["pos"]) - 1)
                part["tri"].append(ids)
                u = (UV[a][0] + UV[b][0] + UV[c][0]) / 3
                v = (UV[a][1] + UV[b][1] + UV[c][1]) / 3
                x = min(tw - 1, max(0, int(u * tw)))
                y = min(th - 1, max(0, int(v * th)))
                part["rgb"].append("%02x%02x%02x" % texels[y][x])
    json.dump(parts, sys.stdout)


if __name__ == "__main__":
    main()
