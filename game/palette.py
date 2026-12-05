"""128-color palette: 64 material ramps, 22 detail colors and 42 half-shades."""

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

# --- 22 detail colors for richer scenery (and clothes later)
DETAIL = [
    ("WHITE", 0xFFFFFF),
    ("GLASSL", 0xE2F4F8), ("GLASS", 0x95CDE0), ("GLASSD", 0x5C8FB0),
    ("BARKL", 0xA97C52), ("BARK", 0x7C5538), ("BARKD", 0x553726),
    ("BRICKL", 0xDE8E6C), ("BRICK", 0xB9624B), ("BRICKD", 0x844038),
    ("LEAFB", 0xCDE882), ("LEAFY", 0x93C84E), ("OLIVE", 0x5F8F3C),
    ("MOSS", 0x8BA67C), ("LAV", 0xB8A2E6), ("BLOSSOM", 0xFAD2DE),
    ("LAMP", 0xFFF0A6), ("SLATE", 0x7D8CA8), ("SLATED", 0x58627F),
    ("CLAY", 0xD9A77A), ("CLAYD", 0xAE7B55), ("MINT", 0xC8F0D8),
]
for _k, (_name, _rgb) in enumerate(DETAIL):
    globals()[_name] = 64 + _k
    PALETTE.append(_rgb)
SHADE.update({
    WHITE: CREAM, GLASSL: GLASS, GLASS: GLASSD, GLASSD: NIGHT,
    BARKL: BARK, BARK: BARKD, BARKD: TRKD, BRICKL: BRICK, BRICK: BRICKD, BRICKD: TRKD,
    LEAFB: LEAFY, LEAFY: GR, OLIVE: LEAF, MOSS: OLIVE, LAV: PURPL, BLOSSOM: PINKL,
    LAMP: YELL, SLATE: SLATED, SLATED: NIGHT, CLAY: CLAYD, CLAYD: TRK, MINT: TEALL,
})

# --- half-shades: a tone between a color and its shadow, so lit-to-shadow
# turns on round shapes happen in more, smaller steps
_NO_MID = {DSEA, SANDDD, SKIN2D, PURPD, SOFTK, REDD, ORGD, YELD, PINKD, TEALD, BLUED,
           BLONDD, DIRTD}
MID = {}
for _c in range(64):
    _d = SHADE[_c]
    if _d in (_c, K) or _c in _NO_MID:
        continue
    _a, _b = PALETTE[_c], PALETTE[_d]
    _rgb = 0
    for _sh in (16, 8, 0):
        _rgb |= (((_a >> _sh) & 255) + ((_b >> _sh) & 255)) // 2 << _sh
    MID[_c] = len(PALETTE)
    PALETTE.append(_rgb)
NCOL = len(PALETTE)
for _c in MID.values():
    SHADE[_c] = _c
