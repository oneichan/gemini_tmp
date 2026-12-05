"""Build game/assets/face.bdf: hand-drawn pixel face parts used as a font.

pyxel.cube's Node.text draws glyphs at a fixed pixel size at a projected 3D
point (with depth testing), so drawing eyes and mouths as glyphs keeps every
face pixel-exact however the camera moves. Each part comes in three sizes
(S, M, L), picked from how big the head is on screen, plus a narrower
"n" version of each (Sn, Mn, Ln) for parts seen at an angle.

In the art, X is the main color and o a second color (eye highlight, inside
of an open mouth); both layers share one box so they line up. A part named
*_l is for the eye at the character's local -x; its mirrored *_r twin is
made automatically.

Usage: python3 tools/make_face_font.py  (writes game/assets/face.bdf and game/face_glyphs.py)
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# name: {tier: art}; a name ending in "_l" gets a mirrored "_r" twin
PARTS = {
    "eye_normal": {
        "S": ["XX", "XX", "XX"],
        "M": ["XX", "oX", "XX", "XX"],
        "L": [".XX.", "XoXX", "XXXX", "XXXX", ".XX."],
    },
    "eye_sparkle": {
        "S": [".X.", "XoX", "XXX", ".X."],
        "M": [".XX.", "XoXX", "XXXX", "XXoX", ".XX."],
        "L": [".XXX.", "XooXX", "XoXXX", "XXXXX", "XXXoX", ".XXX."],
    },
    "eye_small": {
        "S": ["X", "X"],
        "M": ["XX", "XX"],
        "L": [".X.", "XXX", ".X."],
    },
    "eye_closed": {
        "S": ["XX"],
        "M": [".X.", "X.X"],
        "L": [".XX.", "X..X"],
    },
    "eye_sleepy": {
        "S": ["XX"],
        "M": ["XXX", ".X."],
        "L": ["XXXX", ".XX."],
    },
    "eye_sharp_l": {
        "S": ["X..", ".XX"],
        "M": ["XX.", ".XX", "..X"],
        "L": ["XX..", "XXXX", ".XXX"],
    },
    "eye_lashes_l": {
        "S": ["X.X", ".XX", ".XX"],
        "M": ["X.X.", ".XXX", ".oXX", "..X."],
        "L": ["X.XX.", ".XoXX", ".XXXX", ".XXXX", "..XX."],
    },
    "brow": {
        "S": ["XX"],
        "M": ["XX"],
        "L": ["XXX"],
    },
    "brow_worried_l": {
        "S": [".X", "X."],
        "M": [".X", "X."],
        "L": ["..X", "XX."],
    },
    "cheek": {
        "S": ["XX"],
        "M": ["XXX", ".X."],
        "L": [".XX.", "XXXX", ".XX."],
    },
    "mouth_smile": {
        "S": ["X.X", ".X."],
        "M": ["X..X", ".XX."],
        "L": ["X...X", ".XXX."],
    },
    "mouth_flat": {
        "S": ["X"],
        "M": ["XX"],
        "L": ["XXX"],
    },
    "mouth_open": {
        "S": ["XXX", ".X."],
        "M": ["XXXX", "XooX", ".XX."],
        "L": ["XXXXX", "XoooX", ".XXX."],
    },
    "glasses": {
        "S": [".XXX.", "X...X", "X...X", ".XXX."],
        "M": [".XXXX.", "X....X", "X....X", "X....X", ".XXXX."],
        "L": [".XXXXX.", "X.....X", "X.....X", "X.....X", "X.....X", ".XXXXX."],
    },
}

ADV = 2  # every glyph advances 2px; Node.text centers the string on it


def glyph(name, art, layer):
    h, w = len(art), len(art[0])
    assert w <= 8
    rows = []
    for line in art:
        bits = 0
        for i, ch in enumerate(line):
            if ch == layer:
                bits |= 0x80 >> i
        rows.append(f"{bits:02X}")
    cx, cy = w // 2, h // 2
    # Node.text puts the string's left edge ADV/2 left of the point and the
    # baseline one row below it: shift so pixel (cx, cy) lands on the point.
    xoff, yoff = ADV // 2 - cx, cy - h
    return name, w, h, xoff, yoff, rows


def narrow(art, keep_edges=False):
    """A part seen at an angle: about 60% as wide."""
    w = len(art[0])
    nw = max(1, round(w * 0.6))
    if nw == w:
        nw = max(1, w - 1)
    if keep_edges and nw > 1:
        cols = [round(i * (w - 1) / (nw - 1)) for i in range(nw)]
    else:
        start = (w - nw + 1) // 2
        cols = list(range(start, start + nw))
    return ["".join(line[c] for c in cols) for line in art]


def main():
    glyphs = []
    table = {}
    for name, tiers in PARTS.items():
        variants = [(name, tiers)]
        if name.endswith("_l"):
            mirrored = {t: [line[::-1] for line in art] for t, art in tiers.items()}
            variants = [(name, tiers), (name[:-2] + "_r", mirrored)]
        for vname, vt in variants:
            vt = dict(vt)
            for tier in list(vt):
                vt[tier + "n"] = narrow(vt[tier], keep_edges=vname == "glasses")
            for tier, art in vt.items():
                w = len(art[0])
                assert all(len(line) == w for line in art), (vname, tier)
                entry = []
                for layer in "Xo":
                    if any(layer in line for line in art):
                        code = 0x4E00 + len(glyphs)  # plain CJK code points, no control chars
                        glyphs.append((code, glyph(f"{vname}_{tier}_{layer}", art, layer)))
                        entry.append(chr(code))
                    else:
                        entry.append(None)
                entry.append(len(art[0]))
                table[(vname, tier)] = tuple(entry)

    out = ["STARTFONT 2.1", "FONT -island-face", "SIZE 8 75 75",
           "FONTBOUNDINGBOX 8 8 -4 -4", "STARTPROPERTIES 2", "FONT_ASCENT 4",
           "FONT_DESCENT 4", "ENDPROPERTIES", f"CHARS {len(glyphs)}"]
    for code, (name, w, h, xoff, yoff, rows) in glyphs:
        out += [f"STARTCHAR {name}", f"ENCODING {code}", "SWIDTH 500 0",
                f"DWIDTH {ADV} 0", f"BBX {w} {h} {xoff} {yoff}", "BITMAP", *rows, "ENDCHAR"]
    out.append("ENDFONT")
    (ROOT / "game" / "assets" / "face.bdf").write_text("\n".join(out) + "\n")
    lines = ['"""Generated by tools/make_face_font.py: (part, tier) -> (main glyph, second-color glyph, width in px)."""',
             "", "GLYPHS = {"]
    lines += [f"    {k!r}: {v!r}," for k, v in table.items()]
    lines.append("}")
    (ROOT / "game" / "face_glyphs.py").write_text("\n".join(lines) + "\n")
    print(f"{len(glyphs)} glyphs")


if __name__ == "__main__":
    main()
