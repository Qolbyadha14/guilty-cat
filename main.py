#!/usr/bin/env python3
"""Guilty Cat v2: the waiter cat bills you for the coffee it knocked over.
Deterministic, stdlib only. Writes entry.png (1024x1024) to MAKEFUN_OUTPUT_DIR
or /output if present, else current directory."""
import math, os, struct, zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)

def C(hexs):
    return bytes.fromhex(hexs)

CREAM = C("f7ead2"); WALL = C("f2d8a7"); FLOOR = C("c98d5a")
INK = C("2b2118"); ORANGE = C("f59b42"); ORANGE_D = C("d97a26")
CREAM_CAT = C("fff3df"); PINK = C("f6a8b8"); WHITE = C("ffffff")
RED = C("d64541"); RED_D = C("a93226"); COFFEE = C("5a3421")
COFFEE_L = C("7a4a2b"); TEAL = C("2a9d8f"); NAVY = C("264653")
GREY = C("8d99ae"); YELLOW = C("ffd166")

def fill_all(col):
    buf[:] = col * (W * H)

def rect(x0, y0, x1, y1, col):
    x0, y0, x1, y1 = [int(v * S) for v in (x0, y0, x1, y1)]
    x0 = max(0, x0); x1 = min(W, x1)
    row = col * (x1 - x0)
    for y in range(max(0, y0), min(H, y1)):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row

def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S)):
        if yy < 0 or yy >= H:
            continue
        t = (yy / S - cy) / ry
        if abs(t) >= 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        x0 = max(0, int((cx - half) * S)); x1 = min(W, int((cx + half) * S))
        i = (yy * W + x0) * 3
        buf[i:i + (x1 - x0) * 3] = col * (x1 - x0)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S)):
        if yy < 0 or yy >= H:
            continue
        y = yy / S; xs = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            x0 = max(0, int(a * S)); x1 = min(W, int(b * S))
            i = (yy * W + x0) * 3
            buf[i:i + (x1 - x0) * 3] = col * (x1 - x0)

def line(x1, y1, x2, y2, w, col):
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(n + 1):
        t = i / n
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)

def arc(cx, cy, r, a0, a1, w, col):
    n = 60
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, col)

FONT = {
 'T':["11111","00100","00100","00100","00100","00100","00100"],
 'H':["10001","10001","10001","11111","10001","10001","10001"],
 'A':["01110","10001","10001","11111","10001","10001","10001"],
 "'":["00100","00100","01000","00000","00000","00000","00000"],
 'L':["10000","10000","10000","10000","10000","10000","11111"],
 'B':["11110","10001","10001","11110","10001","10001","11110"],
 'E':["11111","10000","10000","11110","10000","10000","11111"],
 '$':["00100","01111","10100","01110","00101","11110","00100"],  # dollar
 '4':["00010","00110","01010","10010","11111","00010","00010"],
 '.':["00000","00000","00000","00000","00000","01100","01100"],
 '5':["11111","10000","11110","00001","00001","10001","01110"],
 '0':["01110","10001","10011","10101","11001","10001","01110"],
 ' ':["00000"]*7,
}
def text(s, cx, y, scale, col):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        g = FONT[ch]
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == '1':
                    rect(x + c * scale, y + r * scale,
                         x + (c + 1) * scale, y + (r + 1) * scale, col)
        x += 6 * scale
    return w

def scene():
    fill_all(WALL)
    rect(0, 700, 1024, 1024, FLOOR)                 # floor
    rect(0, 692, 1024, 706, INK)
    ellipse(430, 855, 400, 105, C("e9c46a"))        # rug
    ellipse(430, 855, 400, 105, C("e9c46a"))
    # coffee puddle + splashes (left, big and readable)
    ellipse(300, 830, 235, 62, COFFEE)
    ellipse(255, 815, 150, 40, COFFEE_L)
    for (x, y, r) in [(105,780,16),(150,885,13),(470,885,15),(520,800,11),(90,840,10)]:
        circle(x, y, r, COFFEE)
    # tipped red mug on its side, mouth toward puddle
    poly([(150,700),(330,665),(360,790),(180,825)], RED)
    poly([(150,700),(330,665),(338,705),(158,740)], RED_D)
    ellipse(345, 728, 26, 62, C("7a1f1a"))          # mug mouth
    ellipse(345, 728, 15, 44, COFFEE)
    arc(215, 692, 48, 180, 360, 26, RED_D)          # handle, attached to mug top
    line(390, 745, 470, 800, 20, COFFEE)            # pour trail
    # coffee pawprints from puddle to cat
    for (x, y) in [(520,860),(585,825),(640,865)]:
        ellipse(x, y, 20, 15, COFFEE)
        for dx in (-18, 0, 18):
            circle(x + dx, y - 20, 7, COFFEE)
    # ---- cat body (right of mug, huge) ----
    ellipse(720, 760, 185, 190, ORANGE)             # body
    poly([(585,905),(855,905),(800,640),(640,640)], WHITE)   # apron
    poly([(640,640),(800,640),(785,700),(655,700)], TEAL)   # apron bib
    rect(600, 800, 840, 818, TEAL)                  # apron strap line
    ellipse(720, 845, 62, 34, C("e8e8e8"))          # apron pocket
    # tail tip peeking out left, dipped in coffee
    ellipse(520, 905, 62, 26, ORANGE)
    circle(468, 905, 24, COFFEE)
    # feet
    ellipse(625, 935, 72, 30, ORANGE_D)
    ellipse(825, 935, 72, 30, ORANGE_D)
    # left arm down, paw dripping coffee (the guilty paw)
    line(590, 680, 505, 790, 58, ORANGE)
    circle(500, 800, 40, ORANGE)
    circle(500, 828, 17, COFFEE)
    circle(500, 862, 9, COFFEE)                     # drip
    # right arm raised holding the bill
    line(845, 665, 935, 520, 58, ORANGE)
    circle(940, 510, 42, ORANGE)
    # long receipt curling from raised paw
    poly([(905,500),(985,485),(975,760),(895,745)], WHITE)
    poly([(895,745),(975,760),(955,800),(915,778)], C("e8e8e8"))
    for i, yy in enumerate(range(535, 700, 34)):
        rect(918, yy, 918 + (38 if i % 2 else 52), yy + 10, GREY)
    text("$4.50", 938, 710, 2.6, RED_D)
    # ---- head: huge, glance-readable ----
    poly([(560,300),(600,120),(700,235)], ORANGE)   # left ear
    poly([(880,300),(845,120),(745,235)], ORANGE)   # right ear
    poly([(585,275),(605,175),(665,240)], PINK)
    poly([(855,275),(838,175),(778,240)], PINK)
    ellipse(720, 400, 215, 195, ORANGE)
    ellipse(720, 485, 130, 92, CREAM_CAT)           # muzzle
    for x in (640, 720, 800):                       # forehead stripes
        line(x, 225, x, 275, 18, ORANGE_D)
    # bowtie under chin
    poly([(720,600),(645,565),(645,635)], NAVY)
    poly([(720,600),(795,565),(795,635)], NAVY)
    circle(720, 600, 20, RED)
    # eyes: pupils darting left toward the spill
    ellipse(640, 395, 52, 62, WHITE)
    ellipse(805, 395, 52, 62, WHITE)
    circle(618, 410, 24, INK)
    circle(783, 410, 24, INK)
    circle(610, 400, 8, WHITE)
    circle(775, 400, 8, WHITE)
    line(585, 348, 675, 318, 16, INK)               # worried brows, inner ends up
    line(860, 348, 770, 318, 16, INK)
    poly([(700,470),(740,470),(720,495)], PINK)     # nose
    pts = [(672,522),(696,508),(720,522),(744,508),(768,522)]
    for a, b in zip(pts, pts[1:]):                  # wavy guilty mouth
        line(a[0], a[1], b[0], b[1], 11, INK)
    for sgn in (-1, 1):                             # whiskers
        for dy in (-18, 8, 34):
            line(720 + sgn * 95, 480 + dy, 720 + sgn * 215, 465 + dy * 2, 7, INK)
    circle(575, 470, 30, PINK)                      # blush
    circle(868, 470, 30, PINK)
    # sweat drop flying off
    poly([(520,300),(548,365),(492,365)], C("7fd4e8"))
    circle(520, 368, 28, C("7fd4e8"))
    # caption banner
    rect(0, 0, 1024, 108, NAVY)
    text("THAT'LL BE $4.50", 512, 26, 8, YELLOW)

def write_png(path):
    out_w = out_h = 1024
    raw = bytearray()
    for y in range(out_h):
        raw.append(0)
        for x in range(out_w):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", out_w, out_h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or ("/output" if os.path.isdir("/output") else ".")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"))
    assert size <= 1024 * 1024, size
    print("entry.png", size, "bytes")

if __name__ == "__main__":
    main()
