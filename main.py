#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

A one-frame visual gag drawn by a deterministic, stdlib-only
program: an orange cat in a crooked detective cap investigates
its own crime scene -- a freshly knocked-over coffee mug, a
trail of coffee pawprints leading straight to its dripping paw,
and numbered evidence markers 1, 2, 3. Its eyes slide sideways.
The investigation is ongoing.

No network, no random, no clock, no model call, no Pillow: a
small scanline rasteriser renders at 2x, box-downscales, and a
zlib PNG writer emits 1024x1024 to /output/entry.png (argv[1]
or $MAKEFUN_OUTPUT_DIR redirects it for local testing only).
"""
import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS

# Palette (warm kitchen, high contrast for a glance read).
WALL = (250, 231, 196)
WALL_D = (243, 214, 168)
TABLE = (150, 96, 58)
TABLE_D = (122, 74, 42)
INK = (43, 32, 28)
CAT = (244, 141, 52)
CAT_D = (214, 106, 32)
CREAM = (255, 243, 222)
PINK = (244, 150, 150)
COFFEE = (74, 42, 24)
COFFEE_L = (112, 68, 38)
MUG = (38, 120, 160)
MUG_D = (26, 92, 128)
YELLOW = (250, 199, 44)
CAP = (122, 90, 58)
CAP_D = (94, 66, 40)
WHITE = (255, 255, 255)
SWEAT = (120, 200, 240)


class Canvas:
    """RGB framebuffer; shapes are given in 1024-space coords."""

    def __init__(self, colour):
        self.px = bytearray(bytes(colour) * (W * H))

    def _span(self, y, x0, x1, colour):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        row = y * W * 3
        self.px[row + x0 * 3:row + (x1 + 1) * 3] = \
            bytes(colour) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, colour):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, x * SS, (x + w) * SS - 1, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        y0 = int((cy - ry) * SS)
        y1 = int((cy + ry) * SS)
        for yy in range(y0, y1 + 1):
            t = (yy / SS - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(yy, (cx - dx) * SS, (cx + dx) * SS, colour)

    def ring(self, cx, cy, rx, ry, thick, colour):
        self.ellipse(cx, cy, rx, ry, colour)
        self.ellipse(cx, cy, rx - thick, ry - thick, WALL)

    def poly(self, pts, colour):
        ys = [p[1] for p in pts]
        y0 = int(min(ys) * SS)
        y1 = int(max(ys) * SS)
        n = len(pts)
        for yy in range(y0, y1 + 1):
            y = yy / SS
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, xs[i] * SS, xs[i + 1] * SS, colour)

    def line(self, x1, y1, x2, y2, thick, colour):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                         thick / 2, thick / 2, colour)

    def arc(self, cx, cy, rx, ry, a0, a1, thick, colour):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a),
                         thick / 2, thick / 2, colour)


# 5x7 bitmap font, only the glyphs this picture needs.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def text(cv, s, cx, cy, scale, colour):
    """Draw centred text; scale = pixels per font cell (1024-space)."""
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    y = cy - 3.5 * scale
    for ch in s:
        glyph = FONT[ch]
        for r, row in enumerate(glyph):
            for c, cell in enumerate(row):
                if cell == "#":
                    cv.rect(x + c * scale, y + r * scale,
                            scale, scale, colour)
        x += 6 * scale


def pawprint(cv, cx, cy, s, colour):
    """A coffee pawprint: one pad plus four toes."""
    cv.ellipse(cx, cy + 8 * s, 17 * s, 13 * s, colour)
    for dx, dy in ((-20, -8), (-7, -15), (7, -15), (20, -8)):
        cv.ellipse(cx + dx * s, cy + dy * s, 6.5 * s, 8.5 * s, colour)


def marker(cv, cx, cy, digit):
    """Yellow evidence tent card with a black digit."""
    cv.poly([(cx - 40, cy + 34), (cx, cy - 40), (cx + 40, cy + 34)],
            INK)
    cv.poly([(cx - 33, cy + 30), (cx, cy - 32), (cx + 33, cy + 30)],
            YELLOW)
    text(cv, digit, cx, cy + 10, 6, INK)


def scene():
    cv = Canvas(WALL)
    # Wall panels and a crooked picture frame (the knock shook it).
    for x in (128, 384, 640, 896):
        cv.rect(x, 0, 5, 690, WALL_D)
    cv.poly([(92, 96), (300, 78), (312, 252), (104, 270)], CAP_D)
    cv.poly([(110, 112), (284, 96), (294, 236), (120, 252)], CREAM)
    cv.ellipse(202, 176, 62, 30, MUG)          # framed fish
    cv.poly([(258, 176), (292, 148), (292, 204)], MUG_D)
    cv.ellipse(168, 166, 7, 7, WHITE)
    # Table.
    cv.rect(0, 690, 1024, 248, TABLE)
    cv.rect(0, 690, 1024, 14, TABLE_D)
    for y in (770, 850):
        cv.rect(0, y, 1024, 5, TABLE_D)

    # --- The crime: tipped mug, spill, pawprint trail. ---
    cv.ellipse(512, 878, 492, 62, (238, 220, 190))  # cream rug
    cv.ellipse(408, 842, 200, 46, COFFEE)      # puddle
    cv.ellipse(396, 836, 155, 33, COFFEE_L)
    cv.ellipse(640, 868, 70, 20, COFFEE)
    for dx, dy, r in ((215, 905, 13), (300, 918, 9), (585, 905, 11),
                      (700, 838, 8), (150, 862, 10)):
        cv.ellipse(dx, dy, r, r * 0.55, COFFEE)
    # Mug on its side, mouth to the right, handle up-left.
    cv.arc(168, 748, 52, 66, math.pi * 0.55, math.pi * 1.5, 17, MUG_D)
    cv.poly([(168, 688), (338, 700), (338, 812), (168, 824)], MUG)
    cv.poly([(168, 724), (338, 734), (338, 770), (168, 762)], YELLOW)
    cv.ellipse(338, 756, 30, 58, MUG_D)        # rim
    cv.ellipse(342, 756, 20, 46, COFFEE)       # coffee still inside
    cv.poly([(344, 782), (452, 836), (352, 820)], COFFEE)  # pouring out
    for dx, dy in ((392, 742), (428, 720), (368, 712)):
        cv.ellipse(dx, dy, 8, 12, COFFEE)      # splash droplets
    # (Pawprint trail is drawn in the foreground, after the cat.)

    # --- The suspect, investigating itself. ---
    # Tail curling round the front, striped, tip twitching up.
    cv.arc(700, 852, 185, 62, math.pi * 0.95, math.pi * 1.85, 44, CAT)
    cv.arc(700, 852, 185, 62, math.pi * 1.62, math.pi * 1.85, 44, CAT_D)
    # Body sitting prim and upright.
    cv.ellipse(782, 742, 158, 178, CAT)
    cv.ellipse(782, 786, 96, 128, CREAM)       # chest / belly
    cv.ellipse(660, 862, 78, 52, CAT)          # haunches
    cv.ellipse(905, 862, 78, 52, CAT)
    # Raised left paw, still dripping coffee over the evidence.
    cv.line(700, 760, 622, 682, 52, CAT)
    cv.ellipse(614, 668, 42, 38, CREAM)
    for dx in (-24, -8, 8, 24):
        cv.ellipse(614 + dx, 640, 10, 13, COFFEE)   # coffee toes
    for dy, r in ((724, 9), (758, 7), (786, 5)):
        cv.ellipse(614, dy, r * 0.7, r, COFFEE)     # drips
    # Right paw holding a magnifying glass up to the scene.
    cv.line(862, 756, 896, 706, 48, CAT)
    cv.line(896, 706, 922, 656, 20, CAP_D)     # handle
    cv.ellipse(928, 592, 70, 70, (196, 230, 242))
    cv.arc(928, 592, 70, 70, 0, math.tau, 15, INK)
    cv.arc(906, 566, 36, 36, math.pi * 0.9, math.pi * 1.45, 11, WHITE)
    cv.ellipse(896, 706, 36, 32, CREAM)        # paw over handle

    # Head: huge, so the guilty face reads at a glance.
    cv.poly([(618, 352), (596, 196), (736, 262)], CAT)   # left ear
    cv.poly([(640, 330), (626, 240), (706, 282)], PINK)
    cv.poly([(902, 352), (936, 210), (800, 258)], CAT)   # right ear
    cv.poly([(884, 330), (906, 246), (832, 282)], PINK)
    cv.ellipse(762, 452, 192, 172, CAT)
    for dx in (-62, 0, 62):                    # forehead stripes
        cv.line(762 + dx, 300, 762 + dx, 344, 17, CAT_D)
    cv.ellipse(762, 540, 104, 72, CREAM)       # muzzle
    # Eyes wide, pupils darting left toward the spill.
    for cx in (688, 838):
        cv.ellipse(cx, 452, 52, 62, WHITE)
        cv.ellipse(cx - 26, 466, 17, 24, INK)
        cv.ellipse(cx - 31, 456, 6, 8, WHITE)
    # Brows raised in the middle: pure caught-in-the-act.
    cv.line(646, 386, 724, 366, 13, INK)
    cv.line(802, 366, 880, 386, 13, INK)
    # Nose and a small wavy mouth that is not confessing.
    cv.poly([(740, 516), (784, 516), (762, 540)], PINK)
    pts = []
    for i in range(25):
        x = 706 + i * 4.7
        pts.append((x, 566 + 9 * math.sin(i * 1.15)))
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], 9, INK)
    # Drooping whiskers.
    for dy, droop in ((-14, 26), (8, 40), (30, 52)):
        cv.line(664, 532 + dy, 540, 532 + dy + droop, 6, INK)
        cv.line(860, 532 + dy, 984, 532 + dy + droop, 6, INK)
    # One sweat drop doing all the confessing.
    cv.poly([(566, 330), (540, 392), (592, 392)], SWEAT)
    cv.ellipse(566, 392, 26, 24, SWEAT)
    cv.ellipse(556, 386, 7, 10, WHITE)

    # Crooked detective cap, worn with total confidence.
    cv.ellipse(756, 282, 150, 62, CAP)
    cv.ellipse(756, 252, 108, 56, CAP)
    cv.ellipse(612, 296, 58, 20, CAP_D)        # back brim
    cv.ellipse(900, 296, 58, 20, CAP_D)        # front brim
    cv.ellipse(756, 200, 17, 13, CAP_D)        # button
    for dx in (-72, -36, 0, 36, 72):           # check pattern
        cv.line(756 + dx, 208, 756 + dx, 300, 6, CAP_D)
    cv.line(656, 252, 856, 252, 6, CAP_D)

    # Pawprints walk from the puddle straight to the suspect,
    # foreground on the cream rug so the trail reads at a glance.
    pawprint(cv, 386, 902, 1.1, COFFEE)
    pawprint(cv, 478, 886, 1.1, COFFEE)
    pawprint(cv, 566, 904, 1.1, COFFEE)

    # Evidence markers: 1 mug, 2 pawprint, 3 the dripping paw.
    marker(cv, 196, 884, "1")
    marker(cv, 492, 838, "2")
    marker(cv, 706, 896, "3")

    # Caption band: the twist, in the final line.
    cv.rect(0, 938, 1024, 86, INK)
    text(cv, "THE INVESTIGATION IS ONGOING.", 512, 982, 5.6, YELLOW)
    return cv


def write_png(cv, path):
    """Box-downscale 2x -> 1024 and write an RGB PNG (zlib)."""
    raw = bytearray()
    px = cv.px
    for y in range(SIZE):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for c in range(3):
                raw.append((px[i0 + c] + px[i0 + 3 + c] +
                            px[i1 + c] + px[i1 + 3 + c]) // 4)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE,
                                      8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main(argv):
    out_dir = (argv[1] if len(argv) > 1
               else os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(scene(), path)
    # Gate self-check: whole PNG, <=1 MiB, 1024x1024 by construction.
    assert 0 < size <= 1048576, size
    print(f"wrote {path}: {size} bytes, {SIZE}x{SIZE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

