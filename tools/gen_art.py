#!/usr/bin/env python3
"""Generates every graphic asset of KESTREL from code.

Run from anywhere:  python3 tools/gen_art.py [--no-preview]

Writes (DESIGN.md is the contract):
  assets/palettes/*.palette.json                  16 palette banks
  assets/palette-configs/main.palette-config.json
  assets/tilesets/sprites|ui|space.tileset.json    (3bpp)
  assets/backgrounds/title|space.background.json
  src/gen/art.inc                                 constants and tables for the engine
and, unless --no-preview, PNG previews in tools/previews/ rendered back from
the encoded CHR bytes.

The craft are drawn as small vector shapes and rasterised at each of the five
headings, so every rotation frame is the same design. All art is original.
Python 3, standard library only, deterministic.
"""
import json
import math
import os
import random
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SDK = os.environ.get("CLEMENTINA_SDK") or os.path.join(os.path.dirname(os.path.dirname(ROOT)), "clementina-sdk")


def write_json(path, obj):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        json.dump(obj, f, separators=(",", ":"))
        f.write("\n")


def rgb(hexstr):
    v = int(hexstr.lstrip("#"), 16)
    r, g, b = (v >> 16) & 255, (v >> 8) & 255, v & 255
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def rgb888(c565):
    r, g, b = (c565 >> 11) & 31, (c565 >> 5) & 63, c565 & 31
    return ((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2))


def mix(a, b, t):
    a, b = int(a.lstrip("#"), 16), int(b.lstrip("#"), 16)
    out = 0
    for sh in (16, 8, 0):
        ca, cb = (a >> sh) & 255, (b >> sh) & 255
        out |= int(round(ca + (cb - ca) * t)) << sh
    return "#%06x" % out


# ===========================================================================
# Palettes
# ===========================================================================
(PAL_UI, PAL_HI, PAL_RED, PAL_CYAN, PAL_STARS, PAL_PANEL, PAL_BADGE, PAL_LOGO,
 PAL_SHIP, PAL_SNARED, PAL_SHARD, PAL_SPINDLE, PAL_WARDEN, PAL_WARDEN2, PAL_FX, PAL_BEAM) = range(16)

SPACE = "#02030a"
FRAME = [SPACE, "#000000", "#1a2440", "#3e5280", "#8aa0d0"]

STAR_BASE = ["#2a3a78", "#4a62b0", "#7a92d8", "#aec4f4", "#e4ecff", "#ffffff"]
BEAM_COLS = ["#1ad8ff", "#3a8cff", "#7a5cff", "#c04cff", "#ff5ce0", "#5cf0ff"]


def star_bank(phase):
    # colours 1-6 twinkle, each on its own offset; 7 is the steady bright star
    out = [SPACE]
    for c in range(1, 7):
        k = (c * 3 + phase) % 8
        lvl = [0.25, 0.45, 0.7, 1.0, 0.85, 0.55, 0.35, 0.2][k]
        tint = ["#9fb4ff", "#ffffff", "#ffe2a8", "#a8fff0", "#ffffff", "#c8b4ff"][c - 1]
        out.append(mix(SPACE, tint, lvl))
    out.append("#fff8e0")
    return out


def beam_bank(phase):
    out = ["#000000"]
    for c in range(1, 7):
        out.append(BEAM_COLS[(c - 1 + phase) % 6])
    out.append("#ffffff")
    return out


FIXED = {
    PAL_UI: FRAME + ["#ffffff", "#d0daf0", "#8a9cc4"],
    PAL_HI: FRAME + ["#fff6c8", "#ffcc40", "#f2861c"],
    PAL_RED: FRAME + ["#ffd0c8", "#ff5a3c", "#c81e1e"],
    PAL_CYAN: FRAME + ["#e0ffff", "#5ae6ff", "#1a8cd8"],
    PAL_STARS: star_bank(0),
    # panel: 1 base, 2 dark groove, 3 light ridge, 4 accent, 5-7 spare
    PAL_PANEL: ["#000000", "#0c1226", "#060914", "#2a3a6a", "#5a78c0", "#9ab0e8", "#ffffff", "#ff5a3c"],
    # badges: 1 outline, 2 pole grey, 3 red, 4 yellow, 5 white, 6 blue, 7 green
    PAL_BADGE: ["#000000", "#05060c", "#8a94a8", "#e8321e", "#ffc828", "#ffffff", "#3a6cff", "#3ad06a"],
    # logo / planet: 1 outline, 2 deep blue shadow, 3 dark orange, 4 orange, 5 yellow, 6 white, 7 cyan
    PAL_LOGO: [SPACE, "#000000", "#18244c", "#a8360e", "#f0761c", "#ffc844", "#fff8e8", "#6ae8ff"],
    # craft roles: 1 outline, 2 dark, 3 mid, 4 light, 5 highlight, 6 accent A, 7 accent B
    PAL_SHIP: ["#000000", "#080a14", "#3a4a6a", "#8a9ab8", "#d8e0f0", "#ffffff", "#ff4a24", "#30e0ff"],
    PAL_SNARED: ["#000000", "#140408", "#5a0a2a", "#b0204a", "#ff6a8a", "#ffe0e8", "#ffd040", "#ff90ff"],
    PAL_SHARD: ["#000000", "#02101c", "#0e4a7a", "#2a8ad0", "#7ad0ff", "#e6faff", "#ff4a8a", "#ffd040"],
    PAL_SPINDLE: ["#000000", "#140a02", "#7a3a08", "#d07a14", "#ffc040", "#fff4c0", "#3ad07a", "#a0ffd0"],
    PAL_WARDEN: ["#000000", "#0c0414", "#3a1a6a", "#7a3ac8", "#c08aff", "#f6e8ff", "#30e0a0", "#ff5060"],
    PAL_WARDEN2: ["#000000", "#04080c", "#1a3a6a", "#3a78c8", "#8ac4ff", "#ffffff", "#ff9030", "#ff3030"],
    # fx: 1 dark red, 2 red, 3 orange, 4 yellow, 5 white, 6 cyan (missile), 7 pink (shots)
    PAL_FX: ["#000000", "#3a0806", "#c0200c", "#f06a16", "#ffd03a", "#ffffff", "#5cd6ff", "#ff3a9a"],
    PAL_BEAM: beam_bank(0),
}
PALETTE_NAMES = ["ui", "ui-hi", "ui-red", "ui-cyan", "stars", "panel", "badge", "logo",
                 "ship", "snared", "shard", "spindle", "warden", "warden2", "fx", "beam"]


# ===========================================================================
# Image helpers (images are lists of rows of colour indexes)
# ===========================================================================
def new(w=16, h=16, v=0):
    return [[v] * w for _ in range(h)]


def copy(img):
    return [row[:] for row in img]


def outline(img, col, diag=False):
    h, w = len(img), len(img[0])
    out = copy(img)
    nb = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if diag:
        nb += [(1, 1), (-1, -1), (1, -1), (-1, 1)]
    for y in range(h):
        for x in range(w):
            if img[y][x]:
                continue
            for dx, dy in nb:
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and img[yy][xx] and img[yy][xx] != col:
                    out[y][x] = col
                    break
    return out


def put(img, x, y, c):
    if 0 <= y < len(img) and 0 <= x < len(img[0]):
        img[y][x] = c


def quads(img16):
    return [[row[ox:ox + 8] for row in img16[oy:oy + 8]] for (ox, oy) in ((0, 0), (8, 0), (0, 8), (8, 8))]


def hash01(*a):
    h = 2166136261
    for v in a:
        h = ((h ^ (v & 0xffffffff)) * 16777619) & 0xffffffff
    h ^= h >> 13
    h = (h * 1274126177) & 0xffffffff
    return (h & 0xffff) / 65536.0


# ===========================================================================
# Tilesets
# ===========================================================================
class Tileset:
    def __init__(self, ident, name):
        self.ident, self.name = ident, name
        self.tiles = [new(8, 8) for _ in range(256)]
        self.banks = [0] * 256
        self.used = [False] * 256

    def put(self, t, img8, bank):
        assert not self.used[t], (self.ident, t)
        assert len(img8) == 8 and all(len(r) == 8 for r in img8)
        assert all(0 <= v < 8 for r in img8 for v in r)
        self.tiles[t] = copy(img8)
        self.banks[t] = bank
        self.used[t] = True

    def put_meta(self, base, img16, bank):
        for i, q in enumerate(quads(img16)):
            self.put(base + i, q, bank)

    def put_big(self, base, img, bank):
        tw, th = len(img[0]) // 8, len(img) // 8
        for ty in range(th):
            for tx in range(tw):
                self.put(base + ty * tw + tx, [row[tx * 8:tx * 8 + 8] for row in img[ty * 8:ty * 8 + 8]], bank)

    def chr(self):
        out = [0] * 6144
        for t in range(256):
            for y in range(8):
                for p in range(3):
                    v = 0
                    for x in range(8):
                        if (self.tiles[t][y][x] >> p) & 1:
                            v |= 1 << x
                    out[p * 2048 + t * 8 + y] = v
        return out

    def asset(self):
        return {"format": "clementina-tileset", "version": 1, "id": self.ident, "name": self.name,
                "bpp": 3, "chr": self.chr(),
                "authoring": {"tilePaletteBanks": self.banks, "compositions": []}}


def decode_chr(chr_bytes):
    tiles = []
    for t in range(256):
        tile = []
        for y in range(8):
            row = []
            for x in range(8):
                v = 0
                for p in range(3):
                    if (chr_bytes[p * 2048 + t * 8 + y] >> x) & 1:
                        v |= 1 << p
                row.append(v)
            tile.append(row)
        tiles.append(tile)
    return tiles


# ===========================================================================
# Vector craft. Shapes are (colour, polygon) in local units: origin at the
# frame's centre (8, 8), y grows down, the nose points up (-y). Later shapes
# paint over earlier ones. Rasterised with 4 x 4 supersampling (majority).
# ===========================================================================
def inside(px, py, poly):
    c = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > py) != (y1 > py):
            xi = x0 + (py - y0) * (x1 - x0) / (y1 - y0)
            if px < xi:
                c = not c
    return c


def ellipse(cx, cy, rx, ry, n=14):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def mirror_x(poly):
    return [(-x, y) for (x, y) in reversed(poly)]


def sym(shapes):
    """Each (colour, poly, both) -> the poly and, when both, its mirror."""
    out = []
    for s in shapes:
        col, poly = s[0], s[1]
        out.append((col, poly))
        if len(s) > 2 and s[2]:
            out.append((col, mirror_x(poly)))
    return out


def raster(shapes, angle_deg, size=16, ss=4, outline_col=1):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    img = new(size, size)
    c0 = size / 2.0
    for y in range(size):
        for x in range(size):
            votes = {}
            for sy in range(ss):
                for sx in range(ss):
                    wx = x + (sx + 0.5) / ss - c0
                    wy = y + (sy + 0.5) / ss - c0
                    # inverse rotation (screen -> local); clockwise heading
                    lx = wx * ca + wy * sa
                    ly = -wx * sa + wy * ca
                    col = 0
                    for c, poly in shapes:
                        if inside(lx, ly, poly):
                            col = c
                    votes[col] = votes.get(col, 0) + 1
            best = max(votes.items(), key=lambda kv: (kv[1], kv[0] != 0))
            img[y][x] = best[0] if votes.get(0, 0) < ss * ss * 0.62 or best[0] == 0 else best[0]
    # drop the outline on the last ring so the craft keeps its 1 px border
    return outline(img, outline_col)


def kestrel():
    return sym([
        (3, [(1.2, -1.5), (6.8, 3.6), (6.8, 6.0), (1.6, 4.6)], True),        # wings
        (6, [(5.4, 2.4), (6.8, 3.2), (6.8, 6.2), (5.4, 5.6)], True),         # wing tips
        (2, [(0.8, 3.0), (2.6, 3.6), (2.6, 6.6), (0.8, 6.6)], True),         # engine pods
        (4, [(0, -7.4), (1.6, -3.0), (2.0, 3.5), (1.2, 6.2), (-1.2, 6.2), (-2.0, 3.5), (-1.6, -3.0)]),
        (5, [(0, -6.4), (0.5, -3.0), (0.5, 3.0), (-0.5, 3.0), (-0.5, -3.0)]),  # spine
        (7, [(0, -4.6), (1.0, -2.4), (0, -0.6), (-1.0, -2.4)]),              # canopy
        (6, [(-1.0, 6.2), (1.0, 6.2), (0.5, 7.6), (-0.5, 7.6)]),             # engine glow
    ])


def shard(alt):
    spread = 1.4 if alt else 0.0
    return sym([
        (3, [(1.0, -1.0), (5.6 + spread, -3.5 + spread), (6.4 + spread, 2.0), (2.0, 3.0)], True),  # side shards
        (4, [(1.6, -0.6), (5.0 + spread, -2.6 + spread), (5.2 + spread, 0.6)], True),
        (4, [(0, -7.0), (2.6, -1.0), (0, 6.6), (-2.6, -1.0)]),               # crystal body
        (5, [(0, -6.0), (1.0, -1.0), (0, 1.0)]),                             # facet light
        (2, [(0, 6.6), (2.6, -1.0), (1.4, -0.4), (0, 4.0)]),                 # facet shade
        (6, ellipse(0, -0.6, 1.1, 1.3, 10)),                                 # core
    ])


def spindle(alt):
    sw = 0.9 if alt else 0.0
    return sym([
        (3, [(1.6, -2.0), (6.6, -5.6 + sw), (7.0, -3.4 + sw), (3.0, 1.6)], True),   # forward blades
        (2, [(2.0, 1.0), (6.2, 3.8 - sw), (5.6, 5.6 - sw), (1.6, 3.6)], True),      # rear vanes
        (4, [(0, -6.6), (2.4, -3.2), (2.4, 3.6), (0, 6.6), (-2.4, 3.6), (-2.4, -3.2)]),
        (5, [(0, -5.6), (1.0, -3.0), (1.0, 0.5), (-1.0, 0.5), (-1.0, -3.0)]),
        (6, ellipse(0, 1.4, 1.5, 1.5, 10)),
        (7, ellipse(0, 1.4, 0.7, 0.7, 8)),
    ])


def warden(alt):
    hx = 0.8 if alt else 0.0
    return sym([
        (3, [(2.0, -2.0), (5.2 + hx, -7.4), (6.4 + hx, -6.6), (4.6, -1.0)], True),  # horns
        (2, [(3.0, -1.6), (7.6, 0.4), (7.4, 5.6), (3.0, 4.4)], True),               # shield wings
        (3, [(3.4, -0.6), (6.8, 1.0), (6.6, 4.2), (3.4, 3.4)], True),
        (4, [(0, -6.0), (3.4, -3.0), (3.6, 4.2), (1.6, 7.4), (-1.6, 7.4), (-3.6, 4.2), (-3.4, -3.0)]),
        (5, [(0, -5.0), (1.4, -3.0), (0, -1.6), (-1.4, -3.0)]),
        (2, [(-2.6, 0.2), (2.6, 0.2), (2.6, 3.6), (-2.6, 3.6)]),                    # brow band
        (6, ellipse(0, 1.9, 1.9, 1.3, 12)),                                         # eye
        (7, ellipse(0, 1.9, 0.7, 0.7, 8)),
    ])


def craft_frames(fn):
    """5 rotation frames (0, 22.5 ... 90 degrees) and, for Swarm craft, the
    wing-beat alternate of frame 0."""
    if fn is kestrel:
        return [raster(fn(), f * 22.5) for f in range(5)]
    return [raster(fn(False), f * 22.5) for f in range(5)] + [raster(fn(True), 0)]


# ===========================================================================
# Sprites (bank 2)
# ===========================================================================
SP_SHIP, SP_SHARD, SP_SPINDLE, SP_WARDEN = 0, 24, 48, 72
SP_MISSILE, SP_BULLET, SP_POP, SP_CRASH, SP_BEAM, SP_POINTS = 96, 97, 100, 116, 164, 212
BEAM_W, BEAM_H = 6, 8


def missile():
    t = new(8, 8)
    for y in range(1, 8):
        put(t, 3, y, 5 if y < 5 else 6)
        put(t, 4, y, 6 if y > 1 else 5)
    put(t, 3, 0, 4)
    put(t, 4, 0, 4)
    return t


def bullet():
    t = new(8, 8)
    for (x, y, c) in ((3, 1, 7), (4, 1, 7), (2, 2, 7), (3, 2, 5), (4, 2, 5), (5, 2, 7), (2, 3, 7), (3, 3, 5),
                      (4, 3, 5), (5, 3, 7), (2, 4, 7), (3, 4, 7), (4, 4, 7), (5, 4, 7), (3, 5, 7), (4, 5, 7)):
        put(t, x, y, c)
    return t


def pop(frame):
    """A glass craft shattering: a flash, then shards flying out."""
    img = new()
    rnd = random.Random(500 + frame)
    cx = cy = 7.5
    if frame == 0:
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - cx, y - cy)
                if d < 3.2:
                    img[y][x] = 5
                elif d < 4.6:
                    img[y][x] = 4
        return outline(img, 3)
    R = [0, 3.5, 5.5, 7.0][frame]
    for k in range(10):
        a = 2 * math.pi * k / 10 + rnd.uniform(-0.2, 0.2)
        r = R * rnd.uniform(0.75, 1.0)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        col = [5, 4, 6, 7][(k + frame) % 4] if frame < 3 else [6, 3, 7, 2][k % 4]
        put(img, int(x), int(y), col)
        if frame < 3:
            put(img, int(x + 0.5 * math.cos(a) + 0.5), int(y + 0.5 * math.sin(a) + 0.5), col)
    if frame == 1:
        for y in range(16):
            for x in range(16):
                if math.hypot(x - cx, y - cy) < 2.2:
                    img[y][x] = 4
    return img


def crash(frame):
    """The Kestrel's fireball, 32 x 32: core, ragged lobes, then smoke and debris."""
    img = new(32, 32)
    rnd = random.Random(900 + frame)
    cx = cy = 15.5
    R = [7.0, 11.5, 14.5][frame]
    lobes = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(0.6, 1.0)) for _ in range(7)]
    for y in range(32):
        for x in range(32):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            edge = R * (0.78 + 0.22 * max(math.cos(a - la) ** 2 * s for la, s in lobes))
            edge *= 0.92 + 0.16 * hash01(x, y, frame)
            if d > edge:
                continue
            t = d / edge
            if frame == 2 and t < 0.45:
                continue                      # the hollow of the dying blast
            if t < 0.3:
                c = 5
            elif t < 0.55:
                c = 4
            elif t < 0.8:
                c = 3
            else:
                c = 2
            if frame == 2:
                c = 3 if t < 0.7 else 2 if t < 0.9 else 1
            img[y][x] = c
    for k in range(10 + 4 * frame):
        a = rnd.uniform(0, 2 * math.pi)
        r = R + rnd.uniform(0.5, 2.5)
        put(img, int(cx + r * math.cos(a)), int(cy + r * math.sin(a)), [5, 4, 6][k % 3])
    return img


def beam():
    """48 x 64: a cone of banded light, narrow at the top."""
    W, H = 48, 64
    img = new(W, H)
    for y in range(H):
        half = 5 + (24 - 5) * (y / (H - 1)) ** 0.9
        for x in range(W):
            dx = abs(x + 0.5 - W / 2)
            if dx > half:
                continue
            band = ((y // 3) % 6) + 1
            if dx > half - 1.2:
                c = 7
            elif (x + y // 3) % 7 == 0 and y % 3 == 1:
                c = 7
            elif (x + y) % 2 and y % 3 != 1:
                continue
            else:
                c = band
            img[y][x] = c
    return img


DIGITS3 = {
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "011", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
}


def points(n):
    s = str(n)
    img = new(16, 8)
    x0 = (16 - (4 * len(s) - 1)) // 2
    for i, ch in enumerate(s):
        for yy, row in enumerate(DIGITS3[ch]):
            for xx, b in enumerate(row):
                if b == "1":
                    img[1 + yy][x0 + i * 4 + xx] = 4 if yy < 3 else 3
    return outline(img, 1)


def build_sprites():
    ts = Tileset("tileset:sprites", "Sprites")
    frames = []
    for base, fn, bank, name in ((SP_SHIP, kestrel, PAL_SHIP, "kestrel"), (SP_SHARD, shard, PAL_SHARD, "shard"),
                                 (SP_SPINDLE, spindle, PAL_SPINDLE, "spindle"),
                                 (SP_WARDEN, warden, PAL_WARDEN, "warden")):
        for f, img in enumerate(craft_frames(fn)):
            ts.put_meta(base + f * 4, img, bank)
            frames.append(("%s f%d" % (name, f), base + f * 4, bank, 2, 2))
    ts.put(SP_MISSILE, missile(), PAL_FX)
    ts.put(SP_BULLET, bullet(), PAL_FX)
    for f in range(4):
        ts.put_meta(SP_POP + f * 4, pop(f), PAL_FX)
        frames.append(("pop%d" % f, SP_POP + f * 4, PAL_FX, 2, 2))
    for f in range(3):
        ts.put_big(SP_CRASH + f * 16, crash(f), PAL_FX)
        frames.append(("crash%d" % f, SP_CRASH + f * 16, PAL_FX, 4, 4))
    b = beam()
    ts.put_big(SP_BEAM, b, PAL_BEAM)
    mask = []
    for ty in range(BEAM_H):
        for tx in range(BEAM_W):
            mask.append(1 if any(b[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8)) else 0)
    frames.append(("beam", SP_BEAM, PAL_BEAM, BEAM_W, BEAM_H))
    for i, n in enumerate((300, 600, 1200, 1000)):
        img = points(n)
        ts.put(SP_POINTS + i * 2, [row[0:8] for row in img], PAL_FX)
        ts.put(SP_POINTS + i * 2 + 1, [row[8:16] for row in img], PAL_FX)
        frames.append(("pts%d" % n, SP_POINTS + i * 2, PAL_FX, 2, 1))
    return ts, frames, mask


# ===========================================================================
# UI tileset (bank 3)
# ===========================================================================
UI_BLANK, UI_ARROW_R = 0, 1
UI_LIFE = 4                   # 4..7
UI_BADGE1, UI_BADGE5 = 8, 10  # 2 tiles each (top, bottom)
UI_BADGE10, UI_BADGE20, UI_BADGE50 = 12, 16, 20   # 4 tiles each
UI_LOGO = 96


def ui_font(ts):
    video = json.load(open(os.path.join(SDK, "specs/video.json")))
    glyphs = video["chr"]["default"]["glyphs"]
    GRAD = [5, 5, 5, 6, 6, 7, 7, 7]
    for code in range(32, 96):
        rows = bytes.fromhex(glyphs[code])
        t = new(8, 8)
        if code != 32:
            for y in range(8):
                for x in range(8):
                    if (rows[y] >> x) & 1:
                        t[y][x] = GRAD[y]
        ts.put(code, t, PAL_UI)


def from_ascii(rows, cmap):
    return [[cmap.get(ch, 0) if ch != "." else 0 for ch in r] for r in rows]


BADGE_MAP = {"o": 1, "p": 2, "r": 3, "y": 4, "w": 5, "b": 6, "g": 7}


def badges(ts):
    one = from_ascii(["........",
                      ".p......",
                      ".pooo...",
                      ".prrro..",
                      ".prrrro.",
                      ".pwrro..",
                      ".prro...",
                      ".poo....",
                      ".p......",
                      ".p......",
                      ".p......",
                      ".p......",
                      ".p......",
                      "op......",
                      "ooo.....",
                      "........"], BADGE_MAP)
    five = from_ascii(["........",
                       ".p......",
                       ".pooooo.",
                       ".pbbbbbo",
                       ".pbwybbo",
                       ".pbyyybo",
                       ".pbbybbo",
                       ".pbbbbbo",
                       ".pooooo.",
                       ".p......",
                       ".p......",
                       ".p......",
                       ".p......",
                       "op......",
                       "ooo.....",
                       "........"], BADGE_MAP)
    for base, img in ((UI_BADGE1, one), (UI_BADGE5, five)):
        ts.put(base, img[:8], PAL_BADGE)
        ts.put(base + 1, img[8:], PAL_BADGE)

    def medal(kind):
        img = new()
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - 7.5, y - 8.5)
                if kind == 10:          # a star medal on a ribbon
                    if y < 5 and abs(x - 7.5) < 3.5 and (x + y) % 3:
                        img[y][x] = 3 if x < 8 else 6
                    if d < 5.6 and y >= 3:
                        a = math.atan2(y - 8.5, x - 7.5)
                        r = 5.4 * (0.62 + 0.38 * abs(math.cos(2.5 * (a + math.pi / 2))))
                        if d < r:
                            img[y][x] = 4 if d > r - 1.2 else 5 if d < 1.6 else 4 if (x + y) % 2 else 4
                elif kind == 20:        # a shield
                    w = 6.5 if y < 9 else 6.5 - (y - 9) * 0.95
                    if 2 <= y <= 15 and abs(x - 7.5) < w:
                        img[y][x] = 6 if x < 8 else 3
                        if abs(x - 7.5) < 1.2 or y in (6, 7):
                            img[y][x] = 4
                else:                   # a comet
                    if d < 3.6 and x > 6 and y < 10:
                        img[y][x] = 5 if d < 1.8 else 4
                    hx, hy = 10.0, 5.5
                    t = (hx - x) / 9.0
                    if 0 < t < 1 and abs((y - hy) - (hx - x) * 0.8) < 2.6 * (1 - t) + 0.6:
                        if img[y][x] == 0:
                            img[y][x] = 7 if t > 0.5 else 4
        return outline(img, 1)
    for base, k in ((UI_BADGE10, 10), (UI_BADGE20, 20), (UI_BADGE50, 50)):
        ts.put_meta(base, medal(k), PAL_BADGE)


def ui_tiles(ts, ship0):
    ts.put(UI_BLANK, new(8, 8), PAL_UI)
    arrow = from_ascii(["........",
                        ".w......",
                        ".ww.....",
                        ".www....",
                        ".wwww...",
                        ".www....",
                        ".ww.....",
                        ".w......"], {"w": 5})
    ts.put(UI_ARROW_R, arrow, PAL_HI)
    ts.put_meta(UI_LIFE, ship0, PAL_SHIP)
    badges(ts)


# ---- the KESTREL logo ------------------------------------------------------
LETTERS = {
    "K": ["11..11", "11.11.", "1111..", "111...", "1111..", "11.11.", "11..11"],
    "E": ["111111", "11....", "11....", "11111.", "11....", "11....", "111111"],
    "S": [".11111", "11....", "11....", ".1111.", "....11", "....11", "11111."],
    "T": ["111111", "..11..", "..11..", "..11..", "..11..", "..11..", "..11.."],
    "R": ["11111.", "11..11", "11..11", "11111.", "11.11.", "11..11", "11..11"],
    "L": ["11....", "11....", "11....", "11....", "11....", "11....", "111111"],
}


def logo_bitmap():
    word = "KESTREL"
    S = 4                          # each grid cell 4 x 3 px -> letters 24 x 21
    LW, LH = 6 * S, 7 * 3
    gap = 3
    W = len(word) * LW + (len(word) - 1) * gap + 4
    W = (W + 7) // 8 * 8
    H = 24
    shape = new(W, H)
    x0 = (W - (len(word) * LW + (len(word) - 1) * gap)) // 2
    for i, ch in enumerate(word):
        g = LETTERS[ch]
        for gy in range(7):
            for gx in range(6):
                if g[gy][gx] == "1":
                    for yy in range(3):
                        for xx in range(S):
                            put(shape, x0 + i * (LW + gap) + gx * S + xx, 1 + gy * 3 + yy, 1)
    img = new(W, H)
    for y in range(H):
        for x in range(W):
            if shape[y][x]:
                # sunset metal: white-gold top, orange middle, dark orange base
                band = (y - 1) / 21.0
                c = 6 if band < 0.12 else 5 if band < 0.4 else 4 if band < 0.72 else 3
                if (x + y) % 11 == 0 and band < 0.6:
                    c = 6
                img[y][x] = c
    # deep-blue extrusion down-right, then a black outline
    ext = copy(img)
    for y in range(H):
        for x in range(W):
            if not img[y][x]:
                for k in (1, 2):
                    if x - k >= 0 and y - k >= 0 and img[y - k][x - k]:
                        ext[y][x] = 2
                        break
    out = outline(ext, 1)
    # a cyan speed glint through the middle
    for x in range(W):
        if out[11][x] in (4, 5):
            out[11][x] = 7 if (x // 3) % 4 == 0 else out[11][x]
    return out


def build_logo(ui):
    img = logo_bitmap()
    tw, th = len(img[0]) // 8, len(img) // 8
    cells, cache, nxt = [], {}, UI_LOGO
    for ty in range(th):
        for tx in range(tw):
            t = [row[tx * 8:tx * 8 + 8] for row in img[ty * 8:ty * 8 + 8]]
            key = tuple(tuple(r) for r in t)
            if not any(any(r) for r in t):
                cells.append((tx, ty, None))
                continue
            if key not in cache:
                ui.put(nxt, t, PAL_LOGO)
                cache[key] = nxt
                nxt += 1
            cells.append((tx, ty, cache[key]))
    assert nxt <= 256
    return cells, tw, nxt - UI_LOGO


def build_ui(ship0):
    ts = Tileset("tileset:ui", "UI")
    ui_tiles(ts, ship0)
    ui_font(ts)
    return ts


# ===========================================================================
# Space tileset (bank 4)
# ===========================================================================
ST_EMPTY, ST_STARS, ST_PANEL, ST_EDGE = 0, 1, 17, 18
ST_PLANET = 32       # 6 x 6 tiles
ST_MOON = 72         # 2 x 2 tiles


def star_tile(i):
    t = new(8, 8)
    rnd = random.Random(70 + i)
    n = 1 if i < 10 else 2
    if i == 15:
        # a bright cross star
        for (x, y) in ((3, 2), (3, 4), (2, 3), (4, 3)):
            t[y][x] = 5
        t[3][3] = 7
        return t
    for k in range(n):
        x, y = rnd.randrange(8), rnd.randrange(8)
        t[y][x] = 1 + (i * 2 + k * 3) % 6
    if i in (4, 9, 13):
        x, y = rnd.randrange(1, 7), rnd.randrange(1, 7)
        t[y][x] = 7
    return t


def planet():
    """A ringed amber gas giant, 48 x 48, drawn in PAL_LOGO."""
    W = 48
    img = new(W, W)
    cx, cy, R = 23.5, 24.5, 15.0
    for y in range(W):
        for x in range(W):
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d < R:
                lit = (-dx * 0.6 - dy * 0.8) / R
                band = math.sin((dy + 0.25 * dx) * 0.55) * 0.5 + 0.5
                v = 0.55 + 0.45 * lit + 0.15 * (band - 0.5)
                c = 6 if v > 0.98 else 5 if v > 0.78 else 4 if v > 0.5 else 3 if v > 0.25 else 2
                img[y][x] = c
    # the ring: a tilted ellipse, behind the planet at the top, in front below
    for y in range(W):
        for x in range(W):
            dx, dy = x - cx, (y - cy) * 3.2 + (x - cx) * 0.9
            r = math.hypot(dx, dy)
            if 19.0 < r < 23.5:
                front = dy > 0
                if img[y][x] and not front:
                    continue
                img[y][x] = 7 if 20.5 < r < 22 else 5
    return outline(img, 1)


def moon():
    img = new()
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d < 6.2:
                lit = ((7.5 - x) + (7.5 - y)) / 9.0
                c = 6 if lit > 0.7 else 7 if lit > 0.1 else 2
                if hash01(x, y, 3) < 0.12 and c != 2:
                    c = 2
                img[y][x] = c
    return outline(img, 1)


def build_space():
    ts = Tileset("tileset:space", "Space")
    ts.put(ST_EMPTY, new(8, 8), PAL_STARS)
    for i in range(16):
        ts.put(ST_STARS + i, star_tile(i), PAL_STARS)
    ts.put(ST_PANEL, [[1] * 8 for _ in range(8)], PAL_PANEL)
    edge = [[3, 4, 2, 1, 1, 1, 1, 1] for _ in range(8)]
    for y in (3,):
        edge[y][1] = 5
    ts.put(ST_EDGE, edge, PAL_PANEL)
    ts.put_big(ST_PLANET, planet(), PAL_LOGO)
    ts.put_meta(ST_MOON, moon(), PAL_LOGO)
    return ts


# ===========================================================================
# Backgrounds
# ===========================================================================
class Screen:
    W, H = 40, 25

    def __init__(self):
        self.cells = [[dict(tile=ST_EMPTY, paletteBank=PAL_STARS, flipX=False, flipY=False, priority=False,
                            chrAlt=False) for _ in range(self.W)] for _ in range(self.H)]

    def set(self, c, r, tile, bank, alt=False, prio=False):
        if 0 <= c < self.W and 0 <= r < self.H:
            self.cells[r][c] = dict(tile=tile, paletteBank=bank, flipX=False, flipY=False, priority=prio,
                                    chrAlt=alt)

    def text(self, c, r, s, bank=PAL_UI):
        for i, ch in enumerate(s):
            if ch != " ":
                self.set(c + i, r, ord(ch), bank, alt=True)

    def center(self, r, s, bank=PAL_UI):
        c = (self.W - len(s)) // 2
        self.text(c, r, s, bank)
        return c

    def stars(self, cols, seed, density=0.3):
        rnd = random.Random(seed)
        for r in range(self.H):
            for c in cols:
                if rnd.random() < density:
                    self.set(c, r, ST_STARS + rnd.randrange(16), PAL_STARS)

    def asset(self, ident, name):
        return {"format": "clementina-background", "version": 1, "id": ident, "name": name,
                "width": self.W, "height": self.H, "tilesetId": "tileset:space",
                "altTilesetId": "tileset:ui",
                "cells": [cell for row in self.cells for cell in row]}


TITLE_ROSTER_X, TITLE_ROSTER_Y, TITLE_ROSTER_DY = 96, 84, 24


def build_title(logo, logo_w):
    s = Screen()
    s.stars(range(40), 11, 0.22)
    lay = {}
    lc = (40 - logo_w) // 2
    for r in range(1, 5):
        for c in range(lc - 1, lc + logo_w + 1):
            s.set(c, r, ST_EMPTY, PAL_STARS)
    for (tx, ty, t) in logo:
        if t is not None:
            s.set(lc + tx, 1 + ty, t, PAL_LOGO, alt=True)
    tag = "PIERCE THE PRISM SWARM"
    s.center(5, tag, PAL_CYAN)
    # planet (right) and moon (left)
    for ty in range(6):
        for tx in range(6):
            s.set(33 + tx, 13 + ty, ST_PLANET + ty * 6 + tx, PAL_LOGO)
    for i, (dx, dy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        s.set(3 + dx, 14 + dy, ST_MOON + i, PAL_LOGO)
    # roster: the engine draws each craft at x, y; text to its right
    s.center(8, "- SCORE ADVANCE -", PAL_HI)
    names = [("SHARD", "30", "60"), ("SPINDLE", "50", "100"), ("WARDEN", "100", "300+")]
    for k, (nm, a, b) in enumerate(names):
        y = TITLE_ROSTER_Y + k * TITLE_ROSTER_DY
        row = (y + 4) // 8
        for c in range(10, 31):
            s.set(c, row, ST_EMPTY, PAL_STARS)
        s.text(TITLE_ROSTER_X // 8 + 3, row, "%-8s%4s%6s" % (nm, a, b), PAL_UI)
    lay["TITLE_ROSTER_X"], lay["TITLE_ROSTER_Y"], lay["TITLE_ROSTER_DY"] = (TITLE_ROSTER_X, TITLE_ROSTER_Y,
                                                                            TITLE_ROSTER_DY)
    for c in range(12, 30):
        s.set(c, 9, ST_EMPTY, PAL_STARS)
    s.text(TITLE_ROSTER_X // 8 + 11, 9, "FORM  DIVE", PAL_CYAN)
    for r in (20, 22):
        for c in range(12, 28):
            s.set(c, r, ST_EMPTY, PAL_STARS)
    s.text(15, 20, "TOP", PAL_RED)
    lay["TITLE_TOP_COL"], lay["TITLE_TOP_ROW"] = 19, 20
    lay["TITLE_PRESS_COL"], lay["TITLE_PRESS_ROW"], lay["TITLE_PRESS_LEN"] = 15, 22, 10
    for c in range(3, 37):
        s.set(c, 24, ST_EMPTY, PAL_STARS)
    s.center(24, "AN ORIGINAL GAME FOR CLEMENTINA", PAL_UI)
    return s, lay


def build_space_bg():
    s = Screen()
    s.stars(range(28), 5, 0.28)
    for r in range(25):
        s.set(28, r, ST_EDGE, PAL_PANEL, prio=True)
        for c in range(29, 40):
            s.set(c, r, ST_PANEL, PAL_PANEL, prio=True)
    return s


# ===========================================================================
# Output: art.inc
# ===========================================================================
def le_bytes(cols):
    out = []
    for c in cols:
        v = rgb(c)
        out += [v & 255, v >> 8]
    return out


def write_inc(lay, mask):
    L = ["; Generated by tools/gen_art.py. Do not edit.", ""]

    def eq(n, v, cmt=None):
        L.append("%s = %d%s" % (n, v, ("  ; " + cmt) if cmt else ""))
    L.append("; Sprite tiles (bank 2 CHR); craft frame f at BASE + f*4 (0 up .. 4 right, 5 wing beat)")
    for n, v in (("SP_SHIP", SP_SHIP), ("SP_SHARD", SP_SHARD), ("SP_SPINDLE", SP_SPINDLE), ("SP_WARDEN", SP_WARDEN),
                 ("SP_MISSILE", SP_MISSILE), ("SP_BULLET", SP_BULLET), ("SP_POP", SP_POP), ("SP_CRASH", SP_CRASH),
                 ("SP_BEAM", SP_BEAM), ("SP_POINTS", SP_POINTS), ("BEAM_W", BEAM_W), ("BEAM_H", BEAM_H)):
        eq(n, v)
    L.append("")
    L.append("; Palette banks")
    for i, n in enumerate(("PAL_UI", "PAL_HI", "PAL_RED", "PAL_CYAN", "PAL_STARS", "PAL_PANEL", "PAL_BADGE",
                           "PAL_LOGO", "PAL_SHIP", "PAL_SNARED", "PAL_SHARD", "PAL_SPINDLE", "PAL_WARDEN",
                           "PAL_WARDEN2", "PAL_FX", "PAL_BEAM")):
        eq(n, i)
    L.append("")
    L.append("; UI tiles (bank 3 CHR); the font sits at its ASCII codes 32-95")
    for n, v in (("UI_BLANK", UI_BLANK), ("UI_ARROW_R", UI_ARROW_R), ("UI_LIFE", UI_LIFE),
                 ("UI_BADGE1", UI_BADGE1), ("UI_BADGE5", UI_BADGE5), ("UI_BADGE10", UI_BADGE10),
                 ("UI_BADGE20", UI_BADGE20), ("UI_BADGE50", UI_BADGE50)):
        eq(n, v)
    L.append("")
    L.append("; Space tiles (bank 4 CHR)")
    for n, v in (("ST_EMPTY", ST_EMPTY), ("ST_STARS", ST_STARS), ("ST_PANEL", ST_PANEL), ("ST_EDGE", ST_EDGE)):
        eq(n, v)
    L.append("")
    L.append("; Title layout (scroll 0, 0)")
    for k in ("TITLE_PRESS_COL", "TITLE_PRESS_ROW", "TITLE_PRESS_LEN", "TITLE_TOP_COL", "TITLE_TOP_ROW",
              "TITLE_ROSTER_X", "TITLE_ROSTER_Y", "TITLE_ROSTER_DY"):
        eq(k, lay[k])
    L.append("")

    def table(name, vals, per, comment):
        L.append("; " + comment)
        L.append("%s:" % name)
        for i in range(0, len(vals), per):
            L.append("  .byte " + ",".join("$%02X" % v for v in vals[i:i + per]))
    table("beam_mask", mask, BEAM_W, "snare beam tiles with pixels, %d x %d row-major" % (BEAM_W, BEAM_H))
    sc = []
    for p in range(8):
        sc += le_bytes(star_bank(p))
    table("star_cycle", sc, 16, "8 phases x bank 4 (8 colours), RGB565 little-endian")
    bc = []
    for p in range(4):
        bc += le_bytes(beam_bank(p))
    table("beam_cycle", bc, 16, "4 phases x bank 15 (8 colours), RGB565 little-endian")
    full = os.path.join(ROOT, "src/gen/art.inc")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        f.write("\n".join(L) + "\n")


# ===========================================================================
# Previews (rendered back from the encoded CHR bytes)
# ===========================================================================
def write_png(path, w, h, pixels):
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)


def pal888(bank):
    return [rgb888(rgb(c)) for c in FIXED[bank]]


class Canvas:
    def __init__(self, w, h, bg=(40, 40, 48)):
        self.w, self.h = w, h
        self.p = [[bg] * w for _ in range(h)]

    def tile(self, tiles, t, pal, x0, y0, transparent=False, fx=False, fy=False):
        for y in range(8):
            for x in range(8):
                v = tiles[t][7 - y if fy else y][7 - x if fx else x]
                if transparent and v == 0:
                    continue
                if 0 <= x0 + x < self.w and 0 <= y0 + y < self.h:
                    self.p[y0 + y][x0 + x] = pal[v]

    def save(self, path, scale=1):
        rows = []
        for row in self.p:
            r = [px for px in row for _ in range(scale)]
            rows += [r] * scale
        write_png(path, self.w * scale, self.h * scale, rows)


def draw_meta(cv, tiles, base, bank, x, y, w=2, h=2, fx=False, fy=False):
    pal = pal888(bank)
    for ty in range(h):
        for tx in range(w):
            t = base + ty * w + tx
            px = x + ((w - 1 - tx) if fx else tx) * 8
            py = y + ((h - 1 - ty) if fy else ty) * 8
            cv.tile(tiles, t, pal, px, py, transparent=True, fx=fx, fy=fy)


def draw_screen(cv, scr, main_tiles, alt_tiles):
    for r in range(25):
        for c in range(40):
            cell = scr.cells[r][c]
            tiles = alt_tiles if cell["chrAlt"] else main_tiles
            cv.tile(tiles, cell["tile"], pal888(cell["paletteBank"]), c * 8, r * 8)


# 16 headings -> (frame, flip x, flip y)
HEAD = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0), (3, 0, 1), (2, 0, 1), (1, 0, 1),
        (0, 0, 1), (1, 1, 1), (2, 1, 1), (3, 1, 1), (4, 1, 0), (3, 1, 0), (2, 1, 0), (1, 1, 0)]


def previews(ui, sprites, space, title, spacebg, frames):
    out = os.path.join(ROOT, "tools/previews")
    os.makedirs(out, exist_ok=True)
    st = decode_chr(sprites.chr())
    ut = decode_chr(ui.chr())
    sp = decode_chr(space.chr())
    for ts, tiles, name in ((sprites, st, "sprites"), (ui, ut, "ui"), (space, sp, "space")):
        cv = Canvas(16 * 9 + 1, 16 * 9 + 1, (90, 90, 100))
        for t in range(256):
            cv.tile(tiles, t, pal888(ts.banks[t]), 1 + (t % 16) * 9, 1 + (t // 16) * 9)
        cv.save(os.path.join(out, name + "_sheet.png"), 4)
    # every craft at all 16 headings
    cv = Canvas(16 * 20 + 4, 4 * 20 + 4, (2, 3, 10))
    for row, (base, bank) in enumerate(((SP_SHIP, PAL_SHIP), (SP_SHARD, PAL_SHARD), (SP_SPINDLE, PAL_SPINDLE),
                                        (SP_WARDEN, PAL_WARDEN))):
        for h, (f, fx, fy) in enumerate(HEAD):
            draw_meta(cv, st, base + f * 4, bank, 4 + h * 20, 4 + row * 20, fx=bool(fx), fy=bool(fy))
    cv.save(os.path.join(out, "headings.png"), 4)
    # other frames
    cv = Canvas(330, 80, (2, 3, 10))
    x = 4
    for (label, base, bank, w, h) in frames:
        if label.startswith(("pop", "crash", "pts", "beam")):
            draw_meta(cv, st, base, bank, x, 4, w, h)
            x += w * 8 + 4
    cv.save(os.path.join(out, "fx.png"), 3)
    # title
    cv = Canvas(320, 200)
    draw_screen(cv, title, sp, ut)
    for k, (base, bank) in enumerate(((SP_SHARD, PAL_SHARD), (SP_SPINDLE, PAL_SPINDLE), (SP_WARDEN, PAL_WARDEN))):
        draw_meta(cv, st, base, bank, TITLE_ROSTER_X, TITLE_ROSTER_Y + k * TITLE_ROSTER_DY, fy=True)
    for i, ch in enumerate("PUSH START"):
        cv.tile(ut, ord(ch), pal888(PAL_HI), (15 + i) * 8, 22 * 8, True)
    for i, ch in enumerate("030000"):
        cv.tile(ut, ord(ch), pal888(PAL_HI), (19 + i) * 8, 20 * 8, True)
    cv.save(os.path.join(out, "title.png"), 2)
    # a mock play screen
    cv = Canvas(320, 200)
    draw_screen(cv, spacebg, sp, ut)
    rows = [(SP_WARDEN, PAL_WARDEN, range(3, 7)), (SP_SPINDLE, PAL_SPINDLE, range(1, 9)),
            (SP_SPINDLE, PAL_SPINDLE, range(1, 9)), (SP_SHARD, PAL_SHARD, range(10)), (SP_SHARD, PAL_SHARD, range(10))]
    for r, (base, bank, cols) in enumerate(rows):
        for c in cols:
            fr = 5 if (c + r) % 3 == 0 else 0
            draw_meta(cv, st, base + fr * 4, bank, 32 + c * 16, 36 + r * 16, fy=True)
    draw_meta(cv, st, SP_SHIP, PAL_SNARED, 32 + 4 * 16, 20)
    draw_meta(cv, st, SP_SHIP, PAL_SHIP, 100, 176)
    draw_meta(cv, st, SP_SHIP, PAL_SHIP, 116, 176)
    draw_meta(cv, st, SP_WARDEN + 2 * 4, PAL_WARDEN2, 150, 120, fy=True)
    draw_meta(cv, st, SP_SPINDLE + 3 * 4, PAL_SPINDLE, 60, 130, fy=True, fx=True)
    draw_meta(cv, st, SP_BEAM, PAL_BEAM, 150 - 16, 136, BEAM_W, 8)
    draw_meta(cv, st, SP_MISSILE, PAL_FX, 104, 150, 1, 1)
    draw_meta(cv, st, SP_BULLET, PAL_FX, 70, 150, 1, 1)
    draw_meta(cv, st, SP_POP + 8, PAL_FX, 80, 90)
    for i, (txt, bank, row) in enumerate((("HIGH SCORE", PAL_RED, 1), ("30000", PAL_UI, 2), ("1UP", PAL_RED, 4),
                                          ("1230", PAL_UI, 5), ("STAGE 1", PAL_CYAN, 22))):
        for j, ch in enumerate(txt):
            cv.tile(ut, ord(ch), pal888(bank), (29 + j) * 8, row * 8, True)
    for k in range(2):
        draw_meta(cv, ut, UI_LIFE, PAL_SHIP, 240 + k * 16, 72)
    draw_meta(cv, ut, UI_BADGE10, PAL_BADGE, 240, 184)
    draw_meta(cv, ut, UI_BADGE5, PAL_BADGE, 256, 184, 1, 2)
    draw_meta(cv, ut, UI_BADGE1, PAL_BADGE, 264, 184, 1, 2)
    cv.save(os.path.join(out, "mock_play.png"), 2)


def main():
    bank_ids = []
    keep = set()
    for b in range(16):
        cols = FIXED[b]
        assert len(cols) == 8, b
        name = PALETTE_NAMES[b]
        pid = "palette:" + name
        bank_ids.append(pid)
        fn = "assets/palettes/%s.palette.json" % name
        keep.add(os.path.basename(fn))
        write_json(fn, {"format": "clementina-palette", "version": 1, "id": pid,
                        "name": "".join(p.capitalize() for p in name.split("-")),
                        "colors": [rgb(c) for c in cols]})
    pdir = os.path.join(ROOT, "assets/palettes")
    for f in os.listdir(pdir):
        if f.endswith(".palette.json") and f not in keep:
            os.remove(os.path.join(pdir, f))
    write_json("assets/palette-configs/main.palette-config.json", {
        "format": "clementina-palette-config", "version": 1, "id": "palette-config:main",
        "name": "Main", "banks": bank_ids})
    sprites, frames, mask = build_sprites()
    ship0 = craft_frames(kestrel)[0]
    ui = build_ui(ship0)
    logo, logo_w, nlogo = build_logo(ui)
    space = build_space()
    title, lay = build_title(logo, logo_w)
    spacebg = build_space_bg()
    for ts in (sprites, ui, space):
        write_json("assets/tilesets/%s.tileset.json" % ts.ident.split(":")[1], ts.asset())
    write_json("assets/backgrounds/title.background.json", title.asset("background:title", "Title"))
    write_json("assets/backgrounds/space.background.json", spacebg.asset("background:space", "Space"))
    write_inc(lay, mask)
    print("logo: %d tiles wide, %d unique tiles (UI %d..%d)" % (logo_w, nlogo, UI_LOGO, UI_LOGO + nlogo - 1))
    if "--no-preview" not in sys.argv:
        previews(ui, sprites, space, title, spacebg, frames)
        print("previews in tools/previews/")


if __name__ == "__main__":
    main()
