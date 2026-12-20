#!/usr/bin/env python3
"""It Was You -- a dramatically guilty cat beside its knocked-over mug.

Deterministic, stdlib-only. Draws one 1024x1024 PNG: a huge guilty
tabby face, one paw still on the tipped red mug, the other paw
pointing straight at the viewer under the caption IT WAS YOU.
No costume, no extra props: face, mug, spill, accusation.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0, y0 = max(0, int(x0 * S)), max(0, int(y0 * S))
    x1, y1 = min(W, int(x1 * S)), min(H, int(y1 * S))
    row = bytes(c) * max(0, x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        t = (y - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = max(0, int(cx - dx)), min(W, int(cx + dx))
        i = (y * W + x0) * 3
        buf[i:i + (x1 - x0) * 3] = bytes(c) * (x1 - x0)


def ring(cx, cy, rx, ry, thick, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    th = thick * S
    for y in range(max(0, int(cy - ry - th)), min(H, int(cy + ry + th) + 1)):
        for x in range(max(0, int(cx - rx - th)), min(W, int(cx + rx + th) + 1)):
            d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            if abs(d - 1) * min(rx, ry) <= th / 2:
                put(x, y, c)


def poly(points, c):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            x0, x1 = max(0, int(a)), min(W, int(b))
            i = (y * W + x0) * 3
            buf[i:i + (x1 - x0) * 3] = bytes(c) * (x1 - x0)


def line(x1, y1, x2, y2, thick, c):
    x1, y1, x2, y2 = x1 * S, y1 * S, x2 * S, y2 * S
    th = thick * S / 2
    dx, dy = x2 - x1, y2 - y1
    ln2 = dx * dx + dy * dy or 1
    for y in range(max(0, int(min(y1, y2) - th)), min(H, int(max(y1, y2) + th) + 1)):
        for x in range(max(0, int(min(x1, x2) - th)), min(W, int(max(x1, x2) + th) + 1)):
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / ln2))
            if (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2 <= th * th:
                put(x, y, c)


def arc(cx, cy, rx, ry, a0, a1, thick, c):
    steps = 220
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], thick, c)
        prev = p


FONT = {
    "I": ["111", "010", "010", "010", "010", "010", "111"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    ".": ["0", "0", "0", "0", "0", "0", "1"],
    " ": ["00"] * 7,
}


def text(s, cx, y, scale, c):
    widths = [len(FONT[ch][0]) for ch in s]
    total = (sum(widths) + len(s) - 1) * scale
    x = cx - total / 2
    for ch, w in zip(s, widths):
        for r, row in enumerate(FONT[ch]):
            for col, bit in enumerate(row):
                if bit == "1":
                    rect(x + col * scale, y + r * scale,
                         x + (col + 1) * scale, y + (r + 1) * scale, c)
        x += (w + 1) * scale


# palette
CREAM = (250, 238, 214)
WALL = (247, 222, 178)
DISC = (243, 183, 84)
FLOOR = (196, 128, 74)
FLOOR_D = (172, 106, 58)
ORANGE = (238, 140, 52)
ORANGE_D = (205, 102, 34)
CREAM_FUR = (255, 240, 214)
PINK = (244, 141, 154)
PINK_D = (226, 104, 124)
DARK = (58, 36, 28)
RED = (208, 48, 44)
RED_D = (164, 32, 34)
COFFEE = (96, 52, 30)
COFFEE_L = (140, 84, 48)
WHITE = (255, 252, 246)
BLUE = (120, 190, 230)
def scene():
    # room: wall, poster disc behind the cat, floor
    rect(0, 0, 1024, 1024, WALL)
    ellipse(560, 470, 430, 430, DISC)
    rect(0, 820, 1024, 1024, FLOOR)
    for x in range(-200, 1200, 170):
        line(x, 1024, x + 130, 820, 5, FLOOR_D)
    line(0, 820, 1024, 820, 8, FLOOR_D)

    # tail curling out on the floor, tip flicking
    arc(845, 880, 150, 78, -30, 215, 52, ORANGE)
    arc(845, 880, 150, 78, 150, 215, 52, ORANGE_D)
    ellipse(712, 838, 34, 30, CREAM_FUR)

    # sitting body (right of frame, mug will own the left foreground)
    ellipse(590, 830, 300, 235, ORANGE)
    ellipse(590, 880, 185, 165, CREAM_FUR)
    # ears, flattened sideways in guilt
    poly([(300, 300), (272, 138), (470, 184)], ORANGE)
    poly([(324, 274), (306, 182), (428, 200)], PINK)
    poly([(812, 292), (868, 134), (656, 176)], ORANGE)
    poly([(786, 264), (826, 178), (700, 194)], PINK)

    # huge head
    ellipse(562, 452, 332, 292, ORANGE)
    ellipse(562, 560, 215, 158, CREAM_FUR)          # muzzle / cheeks
    for dx, ln in ((-92, 74), (-32, 92), (32, 92), (92, 74)):
        line(562 + dx, 176, 562 + dx, 176 + ln, 21, ORANGE_D)
    for sx in (-1, 1):
        for i in range(3):
            line(562 + sx * 292, 470 + i * 44, 562 + sx * 218, 452 + i * 40,
                 16, ORANGE_D)

    # worried brows, slanted up in the middle
    line(348, 356, 486, 316, 24, DARK)
    line(776, 356, 638, 316, 24, DARK)

    # wide eyes, pupils darting away from the spill (up and to the left)
    for cx in (430, 694):
        ellipse(cx, 438, 76, 88, WHITE)
        ellipse(cx - 30, 402, 37, 46, DARK)
        ellipse(cx - 42, 384, 13, 16, WHITE)

    # nose and small wavy guilty mouth
    poly([(528, 548), (596, 548), (562, 584)], PINK_D)
    # flat wavy mouth: the lie is not going well
    wave = [(496, 618), (524, 604), (552, 618), (580, 604), (608, 618),
            (632, 606)]
    for a, b in zip(wave, wave[1:]):
        line(a[0], a[1], b[0], b[1], 12, DARK)

    # whiskers, drooping
    for sx in (-1, 1):
        for i, dy in enumerate((-16, 14, 44)):
            line(562 + sx * 150, 566 + dy,
                 562 + sx * 330, 540 + dy + i * 26, 7, DARK)

    # sweat drops flying off
    for cx, cy, r in ((196, 330, 26), (936, 300, 30), (890, 452, 20)):
        poly([(cx, cy - r * 1.9), (cx - r, cy + r * 0.5),
              (cx + r, cy + r * 0.5)], BLUE)
        ellipse(cx, cy + r * 0.45, r, r * 0.85, BLUE)
    # coffee puddle spreading from the mug toward the viewer
    ellipse(292, 928, 272, 62, COFFEE)
    ellipse(292, 918, 238, 48, COFFEE_L)
    ellipse(96, 880, 62, 20, COFFEE)
    ellipse(540, 962, 74, 22, COFFEE)
    for cx, cy, r in ((120, 838, 13), (452, 866, 11), (512, 902, 9),
                      (70, 922, 10)):
        ellipse(cx, cy, r, r * 0.7, COFFEE)

    # knocked-over red mug on its side, mouth toward the puddle
    poly([(100, 762), (302, 726), (328, 878), (122, 914)], RED)
    poly([(100, 762), (168, 750), (186, 896), (122, 914)], RED_D)
    ellipse(316, 802, 40, 78, RED_D)                # open mouth rim
    ellipse(316, 802, 28, 62, COFFEE)               # coffee still inside
    arc(122, 838, 72, 60, 78, 282, 30, RED_D)       # handle on the floor
    line(176, 776, 282, 754, 16, WHITE)             # glossy stripe
    ellipse(332, 896, 15, 20, COFFEE)               # last drip from mouth

    # left paw STILL resting on top of the mug -- caught red-handed
    line(438, 792, 286, 752, 82, ORANGE)
    ellipse(258, 750, 64, 46, ORANGE)
    for dx in (-36, 0, 36):
        line(258 + dx, 724, 258 + dx, 752, 9, ORANGE_D)

    # right paw pointing straight at the viewer: foreshortened, huge
    line(760, 760, 838, 668, 104, ORANGE)
    ellipse(862, 612, 118, 124, ORANGE)
    ellipse(862, 640, 66, 58, PINK)                 # main pad
    for dx, dy in ((-72, -52), (-26, -82), (26, -82), (72, -52)):
        ellipse(862 + dx, 612 + dy, 27, 34, PINK)   # toe beans
    ellipse(862, 560, 30, 44, PINK_D)               # pointing toe, biggest
    ellipse(792, 714, 15, 26, COFFEE)               # coffee on the accuser
    ellipse(792, 756, 10, 14, COFFEE)

    # coffee pawprints trailing from mug to cat
    for cx, cy in ((470, 946), (560, 918), (640, 950)):
        ellipse(cx, cy, 24, 18, COFFEE)
        for dx in (-22, 0, 22):
            ellipse(cx + dx, cy - 24, 9, 12, COFFEE)

    # caption
    text("IT WAS YOU.", 512, 22, 12, DARK)


def png_bytes():
    # downsample 2x by averaging, then encode a plain RGB PNG
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        o = y * 1024 * 3
        for x in range(1024):
            a = r0 + 6 * x
            b = r1 + 6 * x
            out[o] = (buf[a] + buf[a + 3] + buf[b] + buf[b + 3]) >> 2
            out[o + 1] = (buf[a + 1] + buf[a + 4] + buf[b + 1] + buf[b + 4]) >> 2
            out[o + 2] = (buf[a + 2] + buf[a + 5] + buf[b + 2] + buf[b + 5]) >> 2
            o += 3
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += out[y * 1024 * 3:(y + 1) * 1024 * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    scene()
    data = png_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) <= 1024 * 1024
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if os.path.isdir("/output") else ".")
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
