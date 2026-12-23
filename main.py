#!/usr/bin/env python3
"""Caught Red-Pawed: The Guilty Dog Christmas Picture Contest.

Draws one funny picture -- a dog caught red-handed beside a ruined
Christmas dinner, trying to look innocent -- and writes it to
/output/entry.png.

Pure Python 3.13 standard library only (zlib + struct + math + os).
No network, no randomness, no time: the output is fully deterministic.
The scene is rendered as flat vector-style shapes with cartoon outlines,
soft shadows and a warm Christmas palette, at 1024x1024 pixels.

Run:  python3 main.py
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"


# ---------------------------------------------------------------- PNG encoder

def _chunk(kind, data):
    out = bytearray()
    out += struct.pack(">I", len(data))
    out += kind
    out += data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return bytes(out)


def write_png(path, width, height, rgb):
    """rgb: bytes/bytearray of width*height*3, top row first, filter None."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, r, g, b):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def blend(self, x, y, r, g, b, a):
        """Alpha-blend one pixel (a: 0..255)."""
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = self._idx(x, y)
            if a >= 255:
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b
            else:
                ia = 255 - a
                self.px[i] = (r * a + self.px[i] * ia) // 255
                self.px[i + 1] = (g * a + self.px[i + 1] * ia) // 255
                self.px[i + 2] = (b * a + self.px[i + 2] * ia) // 255

    def hspan(self, y, x0, x1, col):
        """Fast solid horizontal span (col: (r,g,b))."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        n = x1 - x0 + 1
        i = self._idx(x0, y)
        self.px[i:i + n * 3] = bytes(col) * n

    def rect(self, x0, y0, x1, y1, col):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self.hspan(y, x0, x1, col)

    def vgrad(self, y0, y1, top, bot):
        """Vertical gradient between two RGB colours."""
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            t = (y - y0) / max(1, (y1 - y0))
            col = tuple(int(top[c] + (bot[c] - top[c]) * t) for c in range(3))
            self.hspan(y, 0, self.w - 1, col)

    def ellipse(self, cx, cy, rx, ry, col, alpha=255):
        if rx <= 0 or ry <= 0:
            return
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            x0 = int(math.ceil(cx - dx))
            x1 = int(math.floor(cx + dx))
            if alpha >= 255:
                self.hspan(y, x0, x1, col)
            else:
                for x in range(x0, x1 + 1):
                    self.blend(x, y, col[0], col[1], col[2], alpha)

    def circle(self, cx, cy, r, col, alpha=255):
        self.ellipse(cx, cy, r, r, col, alpha)

    def poly(self, pts, col, alpha=255):
        """Scanline fill of a polygon (list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.ceil(min(ys))))
        y1 = min(self.h - 1, int(math.floor(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, y0p = pts[i]
                x1, y1p = pts[(i + 1) % n]
                if (y0p <= y < y1p) or (y1p <= y < y0p):
                    t = (y - y0p) / (y1p - y0p)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = int(math.ceil(xs[k]))
                xb = int(math.floor(xs[k + 1]))
                if alpha >= 255:
                    self.hspan(y, xa, xb, col)
                else:
                    for x in range(xa, xb + 1):
                        self.blend(x, y, col[0], col[1], col[2], alpha)

    def thick_line(self, x0, y0, x1, y1, w, col, alpha=255):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L == 0:
            self.circle(x0, y0, w // 2, col, alpha)
            return
        nx, ny = -dy / L * w / 2.0, dx / L * w / 2.0
        self.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                   (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col, alpha)
        self.circle(x0, y0, int(w / 2), col, alpha)
        self.circle(x1, y1, int(w / 2), col, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, w, col, steps=24):
        """Elliptical arc (angles in radians) drawn as thick segments."""
        pts = []
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        for i in range(len(pts) - 1):
            self.thick_line(int(pts[i][0]), int(pts[i][1]),
                            int(pts[i + 1][0]), int(pts[i + 1][1]), w, col)

    def outline_ellipse(self, cx, cy, rx, ry, col, ow=4):
        """Cartoon outline: slightly larger dark ellipse behind a fill."""
        self.ellipse(cx, cy, rx + ow, ry + ow, col)

    def outline_poly(self, pts, col, ow=5):
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        big = []
        for (x, y) in pts:
            dx, dy = x - cx, y - cy
            L = math.hypot(dx, dy) or 1.0
            big.append((x + dx / L * ow, y + dy / L * ow))
        self.poly(big, col)


# ---------------------------------------------------------------- tiny 5x7 font
# Glyphs as 7 rows of 5 chars ('#' = ink). Only the letters the caption needs.

FONT = {
    "I": [" ### ",
          "  #  ",
          "  #  ",
          "  #  ",
          "  #  ",
          "  #  ",
          " ### "],
    "t": ["  #  ",
          "  #  ",
          " ### ",
          "  #  ",
          "  #  ",
          "  #  ",
          "  #  "],
    "w": ["     ",
          "     ",
          "#   #",
          "#   #",
          "# # #",
          "# # #",
          " # # "],
    "a": ["     ",
          "     ",
          " ### ",
          "   # ",
          " ####",
          "#   #",
          " ### "],
    "s": ["     ",
          "     ",
          " ####",
          "#    ",
          " ### ",
          "    #",
          "#### "],
    "n": ["     ",
          "     ",
          " ##  ",
          "#  # ",
          "#  # ",
          "#  # ",
          "#  # "],
    "'": ["  #  ",
          "  #  ",
          "  #  ",
          "     ",
          "     ",
          "     ",
          "     "],
    "m": ["     ",
          "     ",
          "## ##",
          "# # #",
          "# # #",
          "# # #",
          "# # #"],
    "e": ["     ",
          "     ",
          " ### ",
          "#   #",
          "#####",
          "#    ",
          " ### "],
    ".": ["     ",
          "     ",
          "     ",
          "     ",
          "     ",
          " ##  ",
          " ##  "],
    "?": [" ### ",
          "#   #",
          "    #",
          "   # ",
          "  #  ",
          "     ",
          "  #  "],
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(cv, x, y, text, scale, col):
    cx = x
    for ch in text:
        g = FONT.get(ch)
        if g is None:
            cx += 6 * scale
            continue
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "#":
                    cv.rect(cx + c * scale, y + r * scale,
                            cx + (c + 1) * scale - 1,
                            y + (r + 1) * scale - 1, col)
        cx += 6 * scale


# ---------------------------------------------------------------- palette

INK = (58, 32, 18)          # dark brown cartoon outline
WALL_TOP = (146, 44, 36)
WALL_BOT = (104, 28, 26)
FLOOR_TOP = (126, 76, 40)
FLOOR_BOT = (88, 52, 24)
CREAM = (250, 240, 214)
TABLECLOTH = (248, 244, 230)
RUNNER = (178, 34, 34)
TURKEY = (196, 122, 46)
TURKEY_DARK = (150, 84, 28)
GOLD = (212, 160, 60)
DOG = (216, 158, 88)
DOG_DARK = (178, 118, 58)
DOG_LIGHT = (240, 205, 150)
GREEN = (34, 110, 54)
GREEN_LT = (52, 148, 76)
CRANBERRY = (168, 24, 48)
GRAVY = (122, 72, 28)


def draw_room(cv):
    # Wall + floor.
    cv.vgrad(0, 719, WALL_TOP, WALL_BOT)
    cv.vgrad(720, 1023, FLOOR_TOP, FLOOR_BOT)
    # Baseboard.
    cv.rect(0, 700, 1023, 722, (70, 40, 24))
    cv.rect(0, 700, 1023, 706, (120, 78, 44))
    # Floor planks.
    for y in (790, 860, 930, 990):
        cv.rect(0, y, 1023, y + 3, (70, 40, 18))
    # Round rug under the dog.
    cv.outline_ellipse(400, 905, 360, 105, INK, 4)
    cv.ellipse(400, 905, 360, 105, (150, 32, 32))
    cv.ellipse(400, 905, 300, 84, (178, 44, 40))
    cv.ellipse(400, 905, 210, 58, (150, 32, 32))

    # Window, top-left: snowy night.
    cv.outline_poly([(36, 56), (244, 56), (244, 244), (36, 244)], INK, 5)
    cv.poly([(36, 56), (244, 56), (244, 244), (36, 244)], CREAM)
    cv.rect(52, 72, 228, 228, (24, 38, 74))
    # Moon + snow dots (fixed positions, deterministic).
    cv.circle(190, 104, 20, (240, 236, 200))
    cv.circle(182, 100, 16, (24, 38, 74))
    for (sx, sy, sr) in [(70, 100, 3), (110, 150, 2), (150, 90, 3),
                         (90, 190, 3), (200, 170, 2), (130, 205, 3),
                         (210, 120, 2), (75, 140, 2)]:
        cv.circle(sx, sy, sr, (255, 255, 255))
    cv.rect(134, 72, 144, 228, CREAM)
    cv.rect(52, 144, 228, 154, CREAM)

    # String lights across the top.
    for i in range(21):
        x = 20 + i * 49
        y = 26 + int(14 * math.sin(i * 0.55))
        cv.thick_line(x - 24, 26 + int(14 * math.sin((i - 0.5) * 0.55)),
                      x + 24, 26 + int(14 * math.sin((i + 0.5) * 0.55)),
                      2, (60, 30, 16))
        bulb = [(255, 80, 60), (255, 210, 90), (90, 200, 120),
                (90, 160, 255), (255, 150, 220)][i % 5]
        cv.circle(x, y + 8, 9, bulb, alpha=70)
        cv.circle(x, y + 8, 5, bulb)

    # Christmas tree, right side, leaning.
    tx, ty = 880, 700  # trunk base
    cv.thick_line(tx, ty - 90, tx - 14, ty, 22, (96, 58, 30))
    tiers = [(838, 210, 130, 150), (856, 330, 165, 170), (872, 470, 205, 185)]
    for (cx, cy, wdt, hgt) in tiers:
        cv.outline_poly([(cx - wdt, cy + hgt // 2), (cx, cy - hgt // 2),
                         (cx + wdt, cy + hgt // 2)], INK, 4)
        cv.poly([(cx - wdt, cy + hgt // 2), (cx, cy - hgt // 2),
                 (cx + wdt, cy + hgt // 2)], GREEN)
        cv.poly([(cx - wdt // 2, cy + hgt // 2), (cx, cy - hgt // 2),
                 (cx + wdt // 2, cy + hgt // 2)], GREEN_LT)
    # Star, tilted.
    cv.poly([(846, 118), (858, 142), (884, 142), (864, 158),
             (872, 182), (850, 168), (828, 182), (836, 158),
             (816, 142), (842, 142)], GOLD)
    # Ornaments on the tree.
    for (ox, oy, oc) in [(820, 300, (220, 60, 60)), (900, 340, (70, 140, 220)),
                         (860, 420, (230, 200, 80)), (930, 450, (220, 60, 60)),
                         (810, 500, (200, 120, 220)), (905, 540, (70, 140, 220)),
                         (860, 580, (230, 200, 80))]:
        cv.circle(ox, oy, 13, oc)
        cv.circle(ox - 4, oy - 4, 4, (255, 255, 255), alpha=160)
    # Fallen ornament on the floor.
    cv.circle(700, 745, 15, (220, 60, 60))
    cv.circle(695, 740, 5, (255, 255, 255), alpha=160)
    cv.ellipse(700, 762, 26, 5, (60, 30, 16), alpha=90)


def draw_table(cv):
    # Table with white cloth, scalloped hanging edge.
    cv.outline_poly([(70, 560), (954, 560), (954, 770), (880, 790),
                     (800, 768), (720, 790), (640, 768), (560, 790),
                     (480, 768), (400, 790), (320, 768), (240, 790),
                     (160, 768), (70, 770)], INK, 4)
    cv.poly([(70, 560), (954, 560), (954, 770), (880, 790),
             (800, 768), (720, 790), (640, 768), (560, 790),
             (480, 768), (400, 790), (320, 768), (240, 790),
             (160, 768), (70, 770)], TABLECLOTH)
    # Red runner across the tabletop.
    cv.poly([(70, 596), (954, 596), (954, 640), (70, 640)], RUNNER)
    # Table shadow on the floor.
    cv.ellipse(512, 800, 440, 26, (60, 30, 16), alpha=80)

    # --- The ruined dinner, on the tabletop ---
    # Tipped serving platter, right of the dog (fully visible).
    cv.outline_ellipse(790, 585, 140, 26, INK, 4)
    cv.ellipse(790, 585, 140, 26, (225, 225, 220))
    cv.ellipse(790, 583, 118, 20, (205, 205, 200))
    # The roast turkey, knocked on its side, legs up.
    cv.outline_ellipse(790, 558, 92, 52, INK, 4)
    cv.ellipse(790, 558, 92, 52, TURKEY)
    cv.ellipse(770, 543, 55, 30, (214, 142, 62))
    cv.ellipse(820, 573, 40, 22, TURKEY_DARK)
    # Drumsticks sticking up.
    cv.thick_line(740, 518, 722, 476, 16, TURKEY_DARK)
    cv.circle(720, 470, 12, (245, 235, 215))
    cv.circle(728, 484, 8, (245, 235, 215))
    cv.thick_line(842, 520, 862, 480, 16, TURKEY_DARK)
    cv.circle(866, 474, 12, (245, 235, 215))
    cv.circle(858, 488, 8, (245, 235, 215))
    # A drumstick torn off, lying on the cloth.
    cv.thick_line(670, 600, 700, 588, 18, TURKEY_DARK)
    cv.circle(705, 586, 11, (245, 235, 215))

    # Cranberry sauce splat across the runner, left of the dog.
    for (sx, sy, sr) in [(150, 618, 24), (185, 626, 15), (120, 630, 11),
                         (205, 614, 9), (168, 634, 8), (215, 626, 7)]:
        cv.circle(sx, sy, sr, CRANBERRY)
    cv.circle(142, 611, 7, (200, 60, 90))
    # Cranberry drips over the table edge onto the cloth.
    cv.thick_line(150, 640, 150, 700, 10, CRANBERRY)
    cv.circle(150, 706, 12, CRANBERRY)
    cv.thick_line(185, 640, 187, 676, 7, CRANBERRY)
    cv.circle(188, 682, 8, CRANBERRY)

    # Gravy puddle, glossy, right of the dog's paw.
    cv.ellipse(730, 622, 60, 13, GRAVY)
    cv.ellipse(720, 618, 30, 6, (160, 100, 44))

    # Mashed potato dollops.
    for (px, py, pr) in [(180, 598, 20), (212, 610, 13), (700, 598, 16)]:
        cv.circle(px, py, pr, (250, 246, 232))
        cv.circle(px - 5, py - 5, pr // 3, (255, 255, 255))

    # Tipped wine glass on the tablecloth front, red wine spilled.
    cv.thick_line(880, 650, 845, 662, 6, (200, 200, 195))
    cv.outline_ellipse(905, 650, 24, 14, INK, 3)
    cv.ellipse(905, 650, 24, 14, (210, 210, 205))
    cv.ellipse(855, 705, 50, 10, CRANBERRY)
    cv.ellipse(845, 701, 26, 5, (200, 60, 90))

    # Knocked-over candle, wax drips, thin smoke wisp.
    cv.thick_line(120, 580, 168, 596, 12, (250, 244, 226))
    cv.circle(172, 598, 9, (250, 244, 226))
    cv.circle(150, 600, 8, (250, 244, 226))
    cv.circle(140, 608, 6, (250, 244, 226))
    cv.arc(176, 570, 14, 26, math.radians(200), math.radians(340),
           5, (180, 180, 180), steps=12)

    # Scattered peas, clear of the dog.
    for (px, py) in [(225, 615), (245, 628), (670, 635), (700, 640),
                     (850, 640), (880, 630)]:
        cv.circle(px, py, 5, (90, 160, 70))
    cv.thick_line(855, 645, 915, 660, 4, (200, 200, 195))
    cv.thick_line(855, 651, 915, 666, 4, (200, 200, 195))

    # Upturned plate (empty, dinner gone).
    cv.outline_ellipse(700, 575, 55, 15, INK, 3)
    cv.ellipse(700, 575, 55, 15, (235, 235, 230))
    cv.ellipse(700, 573, 36, 9, (210, 210, 205))

    # Broken plate on the floor, clear of the dog's body.
    cv.outline_poly([(70, 850), (130, 840), (116, 882), (60, 882)], INK, 3)
    cv.poly([(70, 850), (130, 840), (116, 882), (60, 882)], (240, 240, 235))
    cv.outline_poly([(150, 870), (188, 862), (172, 892), (142, 892)], INK, 3)
    cv.poly([(150, 870), (188, 862), (172, 892), (142, 892)], (240, 240, 235))
    cv.outline_poly([(60, 905), (100, 903), (80, 927)], INK, 3)
    cv.poly([(60, 905), (100, 903), (80, 927)], (240, 240, 235))
    # Cranberry splat on the floor by the broken plate.
    for (sx, sy, sr) in [(300, 880, 20), (330, 892, 12), (275, 895, 9)]:
        cv.circle(sx, sy, sr, CRANBERRY)

    # Santa hat flung on the floor, flopped over with its pom on show.
    cv.outline_poly([(700, 928), (792, 928), (742, 872), (690, 852)], INK, 4)
    cv.poly([(700, 928), (792, 928), (742, 872), (690, 852)], (200, 40, 40))
    cv.outline_poly([(696, 906), (796, 906), (796, 930), (696, 930)], INK, 3)
    cv.poly([(696, 906), (796, 906), (796, 930), (696, 930)], (250, 250, 245))
    cv.circle(684, 850, 15, (250, 250, 245))
    cv.circle(684, 850, 15, INK)
    cv.circle(684, 850, 11, (250, 250, 245))


def draw_dog(cv):
    # Tail wagging behind the body, right side.
    cv.arc(585, 830, 90, 60, math.radians(-70), math.radians(30),
           22, DOG_DARK)
    cv.arc(585, 830, 90, 60, math.radians(-70), math.radians(30),
           22, DOG_DARK)
    cv.circle(648, 788, 13, DOG_DARK)
    # Motion lines by the tail.
    cv.thick_line(660, 760, 690, 740, 5, (255, 230, 170))
    cv.thick_line(672, 790, 706, 782, 5, (255, 230, 170))

    # Sitting body, big and golden.
    cv.outline_ellipse(400, 860, 215, 185, INK, 5)
    cv.ellipse(400, 860, 215, 185, DOG)
    # Belly / chest patch.
    cv.ellipse(400, 900, 130, 120, DOG_LIGHT)
    cv.ellipse(400, 940, 90, 80, (250, 225, 185))
    # Back leg haunch.
    cv.ellipse(240, 950, 95, 70, DOG_DARK)
    cv.ellipse(560, 950, 95, 70, DOG_DARK)
    # Front paws on the floor.
    cv.outline_ellipse(330, 990, 52, 30, INK, 4)
    cv.ellipse(330, 990, 52, 30, DOG_LIGHT)
    cv.outline_ellipse(470, 990, 52, 30, INK, 4)
    cv.ellipse(470, 990, 52, 30, DOG_LIGHT)

    # Red collar with gold tag.
    cv.arc(400, 640, 150, 105, math.radians(25), math.radians(155),
           26, (190, 30, 30), steps=28)
    cv.circle(400, 742, 16, GOLD)
    cv.circle(400, 742, 16, INK)
    cv.circle(400, 742, 12, GOLD)

    # Raised paw on the table edge, clutching a drumstick held up high.
    cv.thick_line(520, 780, 585, 640, 46, DOG)
    cv.outline_ellipse(592, 622, 58, 44, INK, 4)
    cv.ellipse(592, 622, 58, 44, DOG_LIGHT)
    # Drumstick in the paw, drawn over the paw so the gag reads:
    # brown meat with a bite taken out, bone sticking up-right.
    cv.outline_ellipse(618, 598, 38, 30, INK, 3)
    cv.ellipse(618, 598, 38, 30, TURKEY)
    cv.ellipse(608, 590, 18, 13, (214, 142, 62))
    cv.thick_line(640, 578, 668, 540, 12, (245, 235, 215))
    cv.circle(672, 534, 11, (245, 235, 215))
    cv.circle(662, 546, 8, (245, 235, 215))
    # Bite taken out of the drumstick.
    cv.circle(644, 612, 12, DOG_LIGHT)
    cv.circle(650, 602, 8, DOG_LIGHT)

    # Floppy ears behind the head.
    cv.outline_ellipse(258, 470, 52, 105, INK, 4)
    cv.ellipse(258, 470, 52, 105, DOG_DARK)
    cv.outline_ellipse(548, 462, 52, 105, INK, 4)
    cv.ellipse(548, 462, 52, 105, DOG_DARK)

    # Head, big in frame.
    cv.outline_ellipse(400, 470, 152, 148, INK, 5)
    cv.ellipse(400, 470, 152, 148, DOG)
    # Forehead highlight.
    cv.ellipse(360, 380, 60, 34, (232, 178, 108))
    # Cream muzzle.
    cv.outline_ellipse(400, 545, 108, 72, INK, 4)
    cv.ellipse(400, 545, 108, 72, DOG_LIGHT)
    cv.ellipse(400, 560, 78, 50, (250, 225, 185))

    # Big wide eyes, pupils slid sideways (looking at the mess).
    for (ex, ey) in ((332, 432), (468, 432)):
        cv.outline_ellipse(ex, ey, 38, 44, INK, 4)
        cv.ellipse(ex, ey, 38, 44, (255, 255, 255))
    # Shifty pupils, both glancing right toward the ruined turkey.
    cv.circle(348, 434, 15, (30, 18, 10))
    cv.circle(484, 434, 15, (30, 18, 10))
    cv.circle(353, 429, 5, (255, 255, 255))
    cv.circle(489, 429, 5, (255, 255, 255))
    # Raised, uneven eyebrows: one high (alarmed), one lower (sheepish).
    cv.arc(332, 396, 42, 26, math.radians(195), math.radians(345),
           7, INK, steps=14)
    cv.arc(468, 406, 42, 22, math.radians(195), math.radians(345),
           7, INK, steps=14)

    # Big black nose with shine.
    cv.outline_ellipse(400, 512, 40, 26, INK, 4)
    cv.ellipse(400, 512, 40, 26, (28, 16, 12))
    cv.ellipse(388, 504, 12, 7, (120, 90, 80))
    # Sheepish grin: wide shallow curve + open mouth + tongue tip.
    cv.arc(400, 540, 78, 46, math.radians(15), math.radians(165),
           7, INK, steps=20)
    cv.ellipse(400, 566, 52, 26, (120, 40, 40))
    cv.ellipse(400, 574, 34, 18, (235, 120, 130))
    cv.ellipse(400, 580, 20, 10, (245, 150, 155))
    # Gravy smear on the chin -- the evidence.
    cv.ellipse(448, 600, 22, 10, GRAVY)
    cv.ellipse(458, 604, 10, 5, (160, 100, 44))
    cv.ellipse(356, 606, 12, 6, GRAVY)
    # A cranberry dot on the cheek.
    cv.circle(312, 520, 8, CRANBERRY)
    # Blush of embarrassment.
    cv.ellipse(300, 540, 26, 14, (230, 130, 110), alpha=110)
    cv.ellipse(500, 540, 26, 14, (230, 130, 110), alpha=110)


def draw_caption(cv):
    # Speech bubble, top centre: "It wasn't me."
    bx0, by0, bx1, by1 = 300, 58, 724, 158
    cv.outline_poly([(bx0 + 24, by0), (bx1 - 24, by0), (bx1, by0 + 24),
                     (bx1, by1 - 24), (bx1 - 24, by1), (bx0 + 24, by1),
                     (bx0, by1 - 24), (bx0, by0 + 24)], INK, 5)
    cv.poly([(bx0 + 24, by0), (bx1 - 24, by0), (bx1, by0 + 24),
             (bx1, by1 - 24), (bx1 - 24, by1), (bx0 + 24, by1),
             (bx0, by1 - 24), (bx0, by0 + 24)], (255, 252, 240))
    # Bubble tail pointing down to the dog.
    cv.outline_poly([(470, 150), (520, 150), (455, 235)], INK, 4)
    cv.poly([(470, 150), (520, 150), (455, 235)], (255, 252, 240))
    text = "It wasn't me."
    scale = 5
    tw = text_width(text, scale)
    draw_text(cv, (bx0 + bx1 - tw) // 2, by0 + 28, text, scale,
              (140, 30, 30))


def draw_frame(cv):
    # Thin gold inner frame.
    cv.rect(8, 8, 1015, 18, GOLD)
    cv.rect(8, 1005, 1015, 1015, GOLD)
    cv.rect(8, 8, 18, 1015, GOLD)
    cv.rect(1005, 8, 1015, 1015, GOLD)


def main():
    cv = Canvas(W, H)
    draw_room(cv)
    draw_table(cv)
    draw_dog(cv)
    draw_caption(cv)
    draw_frame(cv)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    size = write_png(OUT, W, H, cv.px)
    print("wrote %s (%dx%d, %d bytes)" % (OUT, W, H, size))


if __name__ == "__main__":
    main()
