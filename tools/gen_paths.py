#!/usr/bin/env python3
"""Flight paths and wave schedules for KESTREL.

Run from anywhere:  python3 tools/gen_paths.py [--no-preview]

Writes src/gen/paths.inc (DESIGN.md, "Paths") and tools/previews/paths.png,
which traces every program the way the engine flies it (8.8 fixed point,
the same velocity table), so a path that strays off the field shows up here.
"""
import math
import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FW, FH = 224, 200
SPEED = 2.0
FORM_X0, FORM_DX = 32, 16
FORM_Y = [34, 50, 66, 82, 98]

P_END, P_TURN, P_DIR, P_AIM, P_FIRE, P_WRAP, P_SNARE, P_POS = range(8)


# velocity per heading (dir >> 2), 8.8 fixed, speed 2 px a frame
def vel(i):
    a = 2 * math.pi * i / 64
    return int(round(SPEED * 256 * math.sin(a))), int(round(-SPEED * 256 * math.cos(a)))


VEL = [vel(i) for i in range(64)]


def pos(x, y):
    return [P_POS, x + 16, y + 32]


def turn(n, t):
    return [P_TURN, n, t & 255]


def d(v):
    return [P_DIR, v]


def aim(n):
    return [P_AIM, n]


FIRE, WRAP, SNARE, END = [P_FIRE], [P_WRAP], [P_SNARE], [P_END]

# ---------------------------------------------------------------------------
# Programs. Entry programs start with P_POS (left-hand version; the engine
# mirrors x for the right-hand one) and end by flying home to the slot.
# Dives start from the slot. Sortie programs end off the field.
# ---------------------------------------------------------------------------
PATHS = {
    # in from the top, swing out and loop back up toward the formation
    "E_TOP": pos(84, -16) + d(128) + turn(50, 0) + turn(64, 3) + END,
    # in from the top nearer the middle, a wide S, then home
    "E_TOP2": pos(56, -16) + d(120) + turn(44, 0) + turn(80, -3) + END,
    # in from the lower left, climb and curl over
    "E_SIDE": pos(-16, 168) + d(40) + turn(24, 0) + turn(54, -3) + turn(36, -2) + END,
    # dives
    "D_SHARD": d(0) + turn(32, -4) + turn(8, 0) + FIRE + aim(20) + FIRE + aim(34) + turn(24, 0) + WRAP,
    "D_LOOP": d(0) + turn(32, -4) + FIRE + aim(28) + FIRE + turn(64, 4) + aim(26) + WRAP,
    "D_SPINDLE": d(0) + turn(32, -4) + FIRE + aim(26) + FIRE + turn(20, 4) + turn(40, -4) + turn(20, 4) + WRAP,
    "D_WARDEN": d(0) + turn(32, -4) + FIRE + aim(20) + FIRE + aim(16) + turn(20, 0) + turn(40, 2) + WRAP,
    "D_SNARE": d(0) + turn(32, -4) + SNARE,
    # bonus sorties
    "B_DROP": pos(60, -16) + d(128) + turn(46, 0) + turn(64, -4) + turn(30, 0) + turn(32, 4) + turn(90, 0) + END,
    "B_SIDE": pos(-16, 120) + d(56) + turn(40, 0) + turn(64, -4) + turn(40, 0) + turn(20, 3) + turn(60, 0) + END,
    "B_SWIRL": pos(-16, 40) + d(100) + turn(40, 0) + turn(128, 4) + turn(90, 0) + END,
    "B_ARC": pos(20, 216) + d(16) + turn(40, 0) + turn(70, 3) + turn(80, 0) + END,
}
ORDER = list(PATHS)

# ---------------------------------------------------------------------------
# Waves. A normal stage: (frame, slot, path, mirror); slot = row * 10 + col.
# ---------------------------------------------------------------------------


def slot(r, c):
    return r * 10 + c


def stream(t0, slots, path, mirror, gap=8):
    return [(t0 + i * gap, s, path, mirror) for i, s in enumerate(slots)]


NORMAL = []
NORMAL += stream(0, [slot(1, 4), slot(1, 5), slot(2, 4), slot(2, 5)], "E_TOP", 0)
NORMAL += stream(0, [slot(3, 4), slot(3, 5), slot(4, 4), slot(4, 5)], "E_TOP", 1)
NORMAL += stream(150, [slot(0, 3), slot(1, 3), slot(0, 4), slot(2, 3), slot(0, 5), slot(1, 6), slot(0, 6), slot(2, 6)],
                 "E_SIDE", 0)
NORMAL += stream(300, [slot(1, 7), slot(1, 8), slot(2, 7), slot(2, 8), slot(1, 2), slot(1, 1), slot(2, 2), slot(2, 1)],
                 "E_SIDE", 1)
NORMAL += stream(450, [slot(3, 6), slot(3, 7), slot(4, 6), slot(4, 7), slot(3, 8), slot(3, 9), slot(4, 8), slot(4, 9)],
                 "E_TOP2", 1)
NORMAL += stream(600, [slot(3, 3), slot(3, 2), slot(4, 3), slot(4, 2), slot(3, 1), slot(3, 0), slot(4, 1), slot(4, 0)],
                 "E_TOP2", 0)
assert sorted(s for _, s, _, _ in NORMAL) == sorted(
    [slot(0, c) for c in range(3, 7)] + [slot(r, c) for r in (1, 2) for c in range(1, 9)]
    + [slot(r, c) for r in (3, 4) for c in range(10)])

# Sorties: (frame, record, path, mirror, kind); kind 0 shard, 1 spindle, 2 warden
SHARD, SPINDLE, WARDEN = 0, 1, 2


def sortie(layout):
    out, rec = [], [0]

    def s(t0, n, path, mirror, kinds, gap=8):
        for i in range(n):
            out.append((t0 + i * gap, rec[0], path, mirror, kinds[i % len(kinds)]))
            rec[0] += 1
    if layout == 0:
        s(0, 4, "B_DROP", 0, [SHARD])
        s(0, 4, "B_DROP", 1, [SHARD])
        s(170, 8, "B_SIDE", 0, [SPINDLE])
        s(340, 8, "B_SIDE", 1, [SPINDLE])
        s(510, 4, "B_SWIRL", 0, [WARDEN, SHARD])
        s(510, 4, "B_SWIRL", 1, [SHARD, WARDEN])
        s(700, 4, "B_ARC", 0, [SHARD])
        s(700, 4, "B_ARC", 1, [SHARD])
    else:
        s(0, 8, "B_SWIRL", 0, [SPINDLE])
        s(170, 4, "B_ARC", 0, [SHARD])
        s(170, 4, "B_ARC", 1, [SHARD])
        s(340, 4, "B_SIDE", 0, [WARDEN, SPINDLE])
        s(340, 4, "B_SIDE", 1, [SPINDLE, WARDEN])
        s(510, 8, "B_DROP", 1, [SHARD])
        s(700, 4, "B_SWIRL", 0, [SPINDLE])
        s(700, 4, "B_SWIRL", 1, [SPINDLE])
    assert rec[0] == 40
    return sorted(out)


SORTIES = [sortie(0), sortie(1)]


def gone(pts, kind):
    px, py = pts[-1]
    if kind == "D":
        return py > 204
    if kind == "B":
        return len(pts) > 30 and (px < -16 or px > FW or py < -20 or py > 204)
    return False


# ---------------------------------------------------------------------------
# Simulation (as the engine flies it)
# ---------------------------------------------------------------------------
def sim(prog, mirror, start=None, player_x=104, limit=900, kind="E"):
    """Returns the list of (x, y) field pixels, and how it ended. Dives
    wrap as soon as they pass below the field; sortie craft vanish once they
    leave it after 30 frames (the engine does the same)."""
    x = y = 0
    if start:
        x, y = (start[0] + 16) << 8, (start[1] + 32) << 8
    dr = 0
    pc = 0
    pts = []
    while pc < len(prog) and len(pts) < limit:
        op = prog[pc]
        if op == P_POS:
            px = prog[pc + 1] - 16
            if mirror:
                px = 208 - px
            x, y = (px + 16) << 8, prog[pc + 2] << 8
            pc += 3
        elif op == P_DIR:
            dr = prog[pc + 1]
            pc += 2
        elif op == P_TURN:
            n, t = prog[pc + 1], prog[pc + 2]
            t = t - 256 if t > 127 else t
            for _ in range(n):
                dr = (dr + t) & 255
                vx, vy = VEL[dr >> 2]
                x += -vx if mirror else vx
                y += vy
                pts.append(((x >> 8) - 16, (y >> 8) - 32))
                if gone(pts, kind):
                    return pts, P_END
            pc += 3
        elif op == P_AIM:
            dr = 128
            for _ in range(prog[pc + 1]):
                y += VEL[32][1]
                px = (x >> 8) - 16
                if px < player_x:
                    x += 256
                elif px > player_x:
                    x -= 256
                pts.append(((x >> 8) - 16, (y >> 8) - 32))
                if gone(pts, kind):
                    return pts, P_END
            pc += 2
        elif op == P_FIRE:
            pc += 1
        elif op in (P_WRAP, P_END, P_SNARE):
            return pts, op
    return pts, P_END


def check():
    problems = []
    for name, prog in PATHS.items():
        for mirror in (0, 1):
            start = None
            if name.startswith("D_"):
                start = (FORM_X0 + 2 * FORM_DX if not mirror else FORM_X0 + 7 * FORM_DX, FORM_Y[3])
            pts, how = sim(prog, mirror, start, kind=name[0])
            for (px, py) in pts:
                if not (-24 <= px <= 236 and -40 <= py <= 223):
                    problems.append("%s mirror %d leaves the stored range at %d,%d" % (name, mirror, px, py))
                    break
            if name.startswith("E_"):
                ex, ey = pts[-1]
                if not (-8 <= ex <= 216 and -16 <= ey <= 190):
                    problems.append("%s mirror %d ends off the field at %d,%d" % (name, mirror, ex, ey))
            if name.startswith("B_"):
                ex, ey = pts[-1]
                if -16 <= ex <= FW and -20 <= ey <= 204:
                    problems.append("%s mirror %d ends on the field at %d,%d" % (name, mirror, ex, ey))
    return problems


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
def write_inc():
    L = ["; Generated by tools/gen_paths.py. Do not edit.", ""]
    L.append("; ops")
    for i, n in enumerate(("P_END", "P_TURN", "P_DIR", "P_AIM", "P_FIRE", "P_WRAP", "P_SNARE", "P_POS")):
        L.append("%s = %d" % (n, i))
    L.append("")
    L.append("; program numbers")
    for i, n in enumerate(ORDER):
        L.append("PATH_%s = %d" % (n[2:] if n[1] == "_" else n, i) if False else "PATH_%s = %d" % (n, i))
    L.append("NUM_PATHS = %d" % len(ORDER))
    L.append("")
    L.append("path_lo: .lobytes " + ", ".join("path_" + n.lower() for n in ORDER))
    L.append("path_hi: .hibytes " + ", ".join("path_" + n.lower() for n in ORDER))
    for n in ORDER:
        L.append("path_%s: .byte %s" % (n.lower(), ", ".join(str(b) for b in PATHS[n])))
    L.append("")
    L.append("; velocity per heading (dir >> 2): 8.8 fixed, speed %.1f px a frame" % SPEED)
    for nm, k in (("vel_x", 0), ("vel_y", 1)):
        vals = [v[k] & 0xFFFF for v in VEL]
        L.append("%s_lo: .byte %s" % (nm, ", ".join("$%02X" % (v & 255) for v in vals)))
        L.append("%s_hi: .byte %s" % (nm, ", ".join("$%02X" % (v >> 8) for v in vals)))
    L.append("")
    L.append("; normal stage: 40 arrivals sorted by frame: time (word), slot, path, mirror")
    L.append("NUM_ARRIVALS = %d" % len(NORMAL))
    ns = sorted(NORMAL)
    L.append("arr_time_lo: .byte " + ", ".join(str(t & 255) for t, _, _, _ in ns))
    L.append("arr_time_hi: .byte " + ", ".join(str(t >> 8) for t, _, _, _ in ns))
    L.append("arr_slot: .byte " + ", ".join(str(s) for _, s, _, _ in ns))
    L.append("arr_path: .byte " + ", ".join("PATH_" + p for _, _, p, _ in ns))
    L.append("arr_mirror: .byte " + ", ".join(str(m) for _, _, _, m in ns))
    L.append("")
    L.append("; bonus sorties (2 layouts): time (word), record, path, mirror, kind")
    for k, so in enumerate(SORTIES):
        L.append("so%d_time_lo: .byte %s" % (k, ", ".join(str(t & 255) for t, _, _, _, _ in so)))
        L.append("so%d_time_hi: .byte %s" % (k, ", ".join(str(t >> 8) for t, _, _, _, _ in so)))
        L.append("so%d_rec: .byte %s" % (k, ", ".join(str(r) for _, r, _, _, _ in so)))
        L.append("so%d_path: .byte %s" % (k, ", ".join("PATH_" + p for _, _, p, _, _ in so)))
        L.append("so%d_mirror: .byte %s" % (k, ", ".join(str(m) for _, _, _, m, _ in so)))
        L.append("so%d_kind: .byte %s" % (k, ", ".join(str(kk) for _, _, _, _, kk in so)))
    L.append("")
    L.append("; formation slots in stored coordinates (x + 16, y + 32), by spread 0-8 (breathing)")
    fx, fy = [], []
    for sp in range(9):
        for c in range(10):
            fx.append(FORM_X0 + c * FORM_DX + int(round((c - 4.5) * sp * 0.5)) + 16)
        for r in range(5):
            fy.append(FORM_Y[r] + (r * sp) // 4 + 32)
    L.append("FORM_SPREADS = 9")
    L.append("form_x: .byte " + ", ".join(str(v) for v in fx))
    L.append("form_y: .byte " + ", ".join(str(v) for v in fy))
    full = os.path.join(ROOT, "src/gen/paths.inc")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        f.write("\n".join(L) + "\n")


def write_png(path, w, h, px):
    raw = b"".join(b"\x00" + bytes(c for p in row for c in p) for row in px)

    def chunk(t, dd):
        return struct.pack(">I", len(dd)) + t + dd + struct.pack(">I", zlib.crc32(t + dd) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def preview():
    names = ORDER
    cols = 4
    pw, ph = FW + 64, FH + 64
    W, H = cols * pw, ((len(names) + cols - 1) // cols) * ph
    img = [[(10, 10, 20)] * W for _ in range(H)]
    COL = [(90, 220, 255), (255, 160, 60)]
    for i, name in enumerate(names):
        ox, oy = (i % cols) * pw + 32, (i // cols) * ph + 32
        for y in range(FH):
            for x in range(FW):
                img[oy + y][ox + x] = (24, 26, 44)
        for r, yy in enumerate(FORM_Y):
            for c in range(10):
                for k in range(4):
                    px, py = ox + FORM_X0 + c * FORM_DX + 6 + k % 2, oy + yy + 6 + k // 2
                    img[py][px] = (70, 70, 110)
        for mirror in (0, 1):
            start = None
            if name.startswith("D_"):
                start = (FORM_X0 + 2 * FORM_DX if not mirror else FORM_X0 + 7 * FORM_DX, FORM_Y[3])
            pts, _ = sim(PATHS[name], mirror, start, kind=name[0])
            for j, (x, y) in enumerate(pts):
                X, Y = ox + x + 8, oy + y + 8
                if 0 <= X < W and 0 <= Y < H:
                    img[Y][X] = (255, 255, 255) if j % 20 == 0 else COL[mirror]
    s = 2
    rows = []
    for row in img:
        r = [p for p in row for _ in range(s)]
        rows += [r] * s
    write_png(os.path.join(ROOT, "tools/previews/paths.png"), W * s, H * s, rows)


def main():
    probs = check()
    for p in probs:
        print("problem:", p)
    write_inc()
    if "--no-preview" not in sys.argv:
        os.makedirs(os.path.join(ROOT, "tools/previews"), exist_ok=True)
        preview()
    for n in ORDER:
        pts, how = sim(PATHS[n], 0, (FORM_X0 + 32, FORM_Y[3]) if n.startswith("D_") else None, kind=n[0])
        print("%-10s %3d frames, ends at %4d,%4d" % (n, len(pts), pts[-1][0], pts[-1][1]))
    if probs:
        sys.exit(1)


if __name__ == "__main__":
    main()
