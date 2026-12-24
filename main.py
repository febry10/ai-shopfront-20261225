#!/usr/bin/env python3
"""make.fun entry: Draw Your AI's Shopfront -- Luxyva's Prompt Bakery.

Pure-stdlib Python 3.13 program. Draws a 600x800 portrait PNG of a single
bakery shopfront at dusk: a deep-purple building with gold trim, a big sign
reading LUXYVA'S PROMPT BAKERY, the number 27 above the door, a red-and-
cream striped awning, a window full of fresh loaves, a golden croissant
hanging sign, and a chimney curling steam -- and writes it to
/output/entry.png.

Deterministic: no randomness, no time, no environment input. Two runs
produce byte-identical output.
"""

import math
import os
import struct
import zlib

os.umask(0o022)

W = 600
H = 800

# ---------------------------------------------------------------- palette
SKY_TOP = (40, 22, 72)
SKY_MID = (104, 48, 116)
SKY_HOR = (244, 164, 96)
STAR = (255, 244, 214)
MOON = (255, 238, 190)
PAVE = (126, 110, 118)
PAVE_DARK = (104, 90, 100)
PAVE_LIGHT = (150, 134, 142)
KERB = (178, 162, 170)
FACADE = (76, 44, 128)
FACADE_DARK = (58, 32, 100)
FACADE_DEEP = (52, 30, 92)
ROOF = (44, 26, 84)
GOLD = (232, 178, 92)
GOLD_DARK = (196, 140, 58)
GOLD_LIGHT = (255, 214, 140)
CREAM = (255, 243, 214)
INK = (52, 30, 92)
AWN_RED = (198, 52, 48)
AWN_CREAM = (255, 240, 210)
GLASS = (255, 208, 128)
GLASS_DARK = (232, 170, 84)
WOOD = (146, 86, 50)
WOOD_DARK = (116, 64, 36)
BRASS = (214, 164, 74)
LOAF = (196, 128, 60)
LOAF_DARK = (160, 98, 44)
CRUST = (232, 178, 92)
PINK = (238, 130, 160)
MINT = (120, 190, 160)
LEAF = (74, 140, 84)
TERRA = (178, 84, 56)
CHALK = (52, 54, 66)
CHALK_TXT = (240, 238, 220)
ROBOT = (180, 190, 210)
ROBOT_DARK = (120, 130, 150)
CHIMNEY = (150, 70, 60)
STEAM = (235, 228, 240)
WHITE = (255, 255, 255)

buf = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def span(x0, x1, y, c):
    """Fill a horizontal run on row y (clipped)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(c) * n


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1 + 1)):
        span(x0, x1, y, c)


def circle(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        span(cx - dx, cx + dx, cy + dy, c)


def ellipse(cx, cy, rx, ry, c):
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * math.sqrt(max(0.0, t)))
        span(cx - dx, cx + dx, cy + dy, c)


def poly(points, c):
    """Scanline polygon fill."""
    points = [(int(round(x)), int(round(y))) for x, y in points]
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H - 1, max(ys)) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / float(y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(int(round(xs[i])), int(round(xs[i + 1])), y, c)


def line(x0, y0, x1, y1, c, w=1):
    dx = x1 - x0
    dy = y1 - y0
    steps = max(abs(dx), abs(dy), 1)
    r = w // 2
    for i in range(steps + 1):
        x = x0 + dx * i // steps
        y = y0 + dy * i // steps
        circle(x, y, r, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    circle(x0 + r, y0 + r, r, c)
    circle(x1 - r, y0 + r, r, c)
    circle(x0 + r, y1 - r, r, c)
    circle(x1 - r, y1 - r, r, c)


def vgrad2(y0, y1, top, mid, bot):
    """Two-stop vertical gradient: top->mid->bot."""
    half = (y0 + y1) // 2
    for y in range(y0, y1 + 1):
        if y < half:
            t = (y - y0) / float(max(1, half - y0))
            a, b = top, mid
        else:
            t = (y - half) / float(max(1, y1 - half))
            a, b = mid, bot
        c = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
        span(0, W - 1, y, c)


# ---------------------------------------------------------------- 5x7 font
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, c):
    """Draw text with top-left corner at (x, y)."""
    cx = x
    for ch in s.upper():
        g = FONT.get(ch, FONT[' '])
        for row in range(7):
            for col in range(5):
                if g[row][col] == '1':
                    rect(cx + col * scale, y + row * scale,
                         cx + col * scale + scale - 1,
                         y + row * scale + scale - 1, c)
        cx += 6 * scale


def draw_text_centred(cx, y, s, scale, c):
    draw_text(cx - text_width(s, scale) // 2, y, s, scale, c)


# ---------------------------------------------------------------- drawing
def croissant(cx, cy, size, body, shade, ridges=True):
    """Golden croissant: a fat crescent built from two arcs, with ridges."""
    outer, inner = [], []
    a0, a1 = math.radians(200), math.radians(340)
    n = 28
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        outer.append((cx + size * math.cos(a), cy + size * 0.70 * math.sin(a)))
    for i in range(n + 1):
        a = a1 - (a1 - a0) * i / n
        inner.append((cx + size * 0.62 * math.cos(a),
                      cy + size * 0.45 * math.sin(a) - size * 0.12))
    poly(outer + inner, body)
    # radial ridges across the crescent band (staying inside the body)
    if ridges:
        for adeg in (235, 270, 305):
            a = math.radians(adeg)
            ox = cx + size * 0.92 * math.cos(a)
            oy = cy + size * 0.64 * math.sin(a)
            ix = cx + size * 0.62 * math.cos(a)
            iy = cy + size * 0.45 * math.sin(a) - size * 0.12
            line(int(ox), int(oy), int(ix), int(iy), shade, 3)
    # curled tips at the arc ends (200 deg and 340 deg)
    circle(int(cx - size * 0.94), int(cy - size * 0.24), size // 6, body)
    circle(int(cx + size * 0.94), int(cy - size * 0.24), size // 6, body)


def loaf(cx, cy, rx, ry):
    ellipse(cx, cy, rx, ry, LOAF)
    ellipse(cx, cy - ry // 3, rx * 3 // 4, ry // 2, LOAF_DARK)
    line(cx - rx // 2, cy - ry // 2, cx + rx // 2, cy - ry // 2,
         (232, 178, 110), 2)
    line(cx - rx // 3, cy, cx + rx // 3, cy, (232, 178, 110), 2)


def draw():
    # ---- dusk sky
    vgrad2(0, 640, SKY_TOP, SKY_MID, SKY_HOR)
    # stars
    for (sx, sy, sr) in ((40, 40, 2), (90, 90, 2), (150, 35, 2),
                         (210, 70, 1), (270, 30, 2), (340, 60, 1),
                         (420, 35, 2), (470, 80, 1), (540, 30, 2),
                         (565, 110, 2), (60, 150, 1), (180, 120, 1),
                         (380, 110, 2), (500, 150, 1)):
        circle(sx, sy, sr, STAR)
    # crescent moon, upper right
    circle(520, 62, 26, MOON)
    circle(532, 54, 22, SKY_TOP)
    # distant rooftops framing the street
    poly([(0, 640), (0, 560), (34, 560), (52, 520), (70, 560), (86, 560),
          (86, 640)], (58, 34, 88))
    poly([(600, 640), (600, 575), (566, 575), (548, 535), (530, 575),
          (514, 575), (514, 640)], (58, 34, 88))
    # warm glow behind the building
    ellipse(300, 620, 260, 90, (244, 170, 100))

    # ---- pavement (cobblestones)
    rect(0, 640, W - 1, H - 1, PAVE)
    rect(0, 640, W - 1, 652, KERB)
    line(0, 652, W - 1, 652, PAVE_DARK, 2)
    for row, y0 in enumerate((668, 700, 732, 764)):
        off = 24 if row % 2 else 0
        for x0 in range(-30 + off, W, 62):
            rrect(x0, y0, x0 + 52, y0 + 24, 8,
                  PAVE_LIGHT if row % 2 else PAVE_DARK)
    # doorstep + doormat
    rect(336, 640, 454, 656, (200, 186, 176))
    rrect(348, 662, 442, 686, 6, (150, 52, 48))
    line(348, 674, 442, 674, CREAM, 3)

    # ---- building body
    rect(95, 130, 505, 640, FACADE)
    rect(95, 130, 115, 640, FACADE_DARK)      # left pilaster
    rect(485, 130, 505, 640, FACADE_DARK)     # right pilaster
    rect(95, 620, 505, 640, FACADE_DARK)      # plinth
    # cornice
    rect(88, 130, 512, 146, GOLD)
    rect(88, 146, 512, 152, GOLD_DARK)
    # pitched roof
    poly([(88, 130), (300, 58), (512, 130)], ROOF)
    circle(300, 56, 8, GOLD)                 # finial
    line(300, 48, 300, 30, GOLD, 4)
    circle(300, 28, 5, GOLD_LIGHT)
    # chimney with curling steam
    rect(428, 34, 470, 108, CHIMNEY)
    rect(422, 28, 476, 38, (120, 52, 46))
    circle(438, 16, 8, STEAM)
    circle(452, 2, 6, STEAM)
    circle(424, 4, 5, STEAM)

    # ---- main sign board
    rrect(120, 158, 480, 248, 10, GOLD)
    rrect(128, 166, 472, 240, 6, FACADE_DEEP)
    draw_text_centred(300, 170, "LUXYVA'S", 5, GOLD_LIGHT)
    draw_text_centred(300, 212, "PROMPT BAKERY", 3, CREAM)
    # wall lanterns flanking the sign
    for lx in (104, 496):
        line(lx, 178, lx, 190, GOLD_DARK, 3)
        circle(lx, 200, 9, GOLD)
        circle(lx, 200, 6, (255, 220, 130))
        circle(lx, 200, 3, (255, 240, 180))

    # ---- hanging golden croissant sign (left of the facade)
    line(95, 300, 46, 300, GOLD_DARK, 5)     # bracket arm
    line(46, 300, 46, 316, GOLD_DARK, 4)
    circle(46, 318, 4, GOLD)
    line(46, 318, 46, 330, INK, 2)
    croissant(72, 356, 34, CRUST, GOLD_DARK)
    # tiny plaque under the croissant
    rrect(34, 392, 110, 410, 5, GOLD)
    draw_text_centred(72, 396, "BAKERY", 2, INK)

    # ---- striped awning over the window
    for i in range(7):
        x0 = 118 + i * 27
        c = AWN_RED if i % 2 == 0 else AWN_CREAM
        poly([(x0, 352), (x0 + 27, 352), (x0 + 27, 398), (x0, 398)], c)
    for i in range(7):
        x0 = 118 + i * 27
        c = AWN_RED if i % 2 == 0 else AWN_CREAM
        circle(x0 + 13, 398, 13, c)
    line(118, 352, 307, 352, GOLD_DARK, 3)
    line(118, 352, 118, 400, GOLD_DARK, 3)
    line(307, 352, 307, 400, GOLD_DARK, 3)

    # ---- shop window (left) with pastries and a robot baker
    rrect(118, 424, 308, 606, 6, GOLD)
    rrect(126, 432, 300, 598, 4, GLASS)
    # shelf
    rect(126, 540, 300, 550, WOOD_DARK)
    rect(126, 540, 300, 544, WOOD)
    # loaves and croissants on the shelf
    loaf(160, 524, 26, 15)
    loaf(216, 526, 24, 14)
    croissant(272, 528, 20, CRUST, GOLD_DARK)
    # cake under a glass dome on the lower shelf
    rect(126, 596, 300, 598, WOOD_DARK)
    rrect(150, 566, 196, 594, 4, PINK)
    rrect(150, 566, 196, 576, 4, CREAM)
    circle(173, 560, 4, GOLD_LIGHT)
    line(173, 560, 173, 552, GOLD_LIGHT, 2)
    # little robot baker peeking from behind the counter, right side
    circle(272, 580, 16, ROBOT)
    circle(272, 580, 12, ROBOT_DARK)
    circle(267, 578, 3, (90, 220, 255))
    circle(277, 578, 3, (90, 220, 255))
    line(266, 588, 278, 588, INK, 2)
    line(272, 566, 272, 556, ROBOT_DARK, 3)
    circle(272, 554, 3, GOLD_LIGHT)
    # chef hat on the robot
    ellipse(272, 556, 14, 7, WHITE)
    circle(262, 552, 6, WHITE)
    circle(282, 552, 6, WHITE)
    # window mullions
    line(213, 432, 213, 598, GOLD, 5)
    line(126, 500, 300, 500, GOLD, 4)

    # ---- door (right) with number plaque
    rrect(356, 384, 444, 426, 6, GOLD)
    rrect(362, 390, 438, 420, 4, FACADE_DEEP)
    draw_text_centred(400, 392, "27", 4, GOLD_LIGHT)
    rrect(336, 430, 464, 640, 6, GOLD)
    rrect(344, 438, 456, 640, 4, WOOD)
    # door glass panel with warm light
    rrect(360, 452, 440, 520, 6, GLASS)
    rrect(366, 458, 434, 514, 4, GLASS_DARK)
    circle(400, 486, 22, (255, 226, 150))
    # door panels + handle
    rect(360, 536, 440, 544, WOOD_DARK)
    rect(360, 580, 440, 588, WOOD_DARK)
    circle(446, 548, 7, BRASS)
    circle(446, 548, 3, GOLD_LIGHT)
    # tiny "OPEN" sign hanging in the door glass
    rrect(378, 496, 422, 514, 3, CREAM)
    draw_text_centred(400, 501, "OPEN", 1, INK)

    # ---- potted plant by the door
    poly([(472, 596), (498, 596), (492, 640), (478, 640)], TERRA)
    circle(478, 590, 12, LEAF)
    circle(492, 584, 12, LEAF)
    circle(485, 574, 12, MINT)

    # ---- chalkboard A-frame on the pavement, right
    poly([(522, 700), (566, 700), (574, 762), (514, 762)], CHALK)
    rrect(528, 706, 560, 756, 4, (70, 72, 88))
    draw_text_centred(544, 714, "FRESH", 2, CHALK_TXT)
    draw_text_centred(544, 732, "PROMPTS", 2, CHALK_TXT)
    croissant(544, 748, 10, CRUST, GOLD_DARK, ridges=False)

    # ---- gold shopfront base line
    line(95, 640, 505, 640, GOLD, 4)


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (out, len(data), W, H))


if __name__ == "__main__":
    main()
