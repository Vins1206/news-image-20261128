#!/usr/bin/env python3
"""One day of world news in one picture: Saturday 28 November 2026.

A fresh, data-driven poster builder for the make.fun news-image
contest, written for the recovery round. It runs on the Python
standard library alone, never touches the network, never reads a
clock and never rolls any dice, so two runs paint byte-identical
PNGs. The page is a broadsheet front: a masthead and a dated
banner, one big textured scene for the lead story, a trio of
illustrated lead cards, a dot-matrix world map with numbered pins,
and a two-column list of the rest of the day. Sixteen stories from
eleven regions, every one of them reported on 28 November 2026:

  Lead   Kunar, Afghanistan: a blast at a depot beside a school
         in Asadabad kills 10 people, most of them pupils, and
         hurts about 110.
  Trio   Ukraine: Russia claims 1,246 drones shot down overnight;
         Kyiv offers a Black Sea ceasefire.
         Taiwan: voters go to the polls in 22 cities and counties;
         the KMT holds Taipei and 62% back nuclear power again.
         Riyadh: Saudi defences shoot down a Houthi cruise
         missile over the capital, the third attack in 72 hours.
  Map    Victoria, Kenya, Gaza, Germany, Peru, Uganda, Spain,
         Myanmar, plus markets, oil, space and tech in brief.

Run it with ``python3 main.py``. It writes a 1024 by 1024 PNG to
``$MAKEFUN_OUTPUT_DIR/entry.png`` (or ``/output/entry.png``).
"""

import math
import os
import struct
import zlib
from binascii import crc32

W = 1024
H = 1024

# Newsprint palette.
PAPER = (247, 243, 232)
INK = (22, 22, 24)
CRIMSON = (178, 32, 38)
NAVY = (28, 44, 76)
TEAL = (16, 108, 108)
AMBER = (202, 156, 48)
WHITE = (255, 255, 255)
EMBER = (234, 120, 34)
FLAME = (246, 198, 66)
SOOT = (52, 50, 56)
STEEL = (142, 152, 166)
SLATE = (38, 40, 52)
CREAM = (233, 223, 197)
LEAF = (48, 94, 70)
DUSK0 = (15, 19, 42)
DUSK1 = (88, 60, 82)
DUSK2 = (216, 126, 64)
FAR = (54, 50, 76)
NEAR = (36, 34, 54)
GREY = (62, 60, 54)


class Page:
    """An RGB picture with a handful of painting tools."""

    def __init__(self, width, height, base):
        self.w = width
        self.h = height
        self.px = bytearray(base * (width * height))

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def put(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._off(x, y)
            self.px[i], self.px[i + 1], self.px[i + 2] = rgb

    def at(self, x, y):
        i = self._off(x, y)
        return self.px[i], self.px[i + 1], self.px[i + 2]

    def blend(self, x, y, rgb, a):
        if 0 <= x < self.w and 0 <= y < self.h and a > 0.01:
            old = self.at(x, y)
            a = max(0.0, min(1.0, a))
            self.put(x, y, tuple(int(old[c] + (rgb[c] - old[c]) * a)
                                 for c in range(3)))

    def fill(self, x, y, w, h, rgb):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = self._off(x0, yy)
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = rgb

    def outline(self, x, y, w, h, rgb, t=2):
        self.fill(x, y, w, t, rgb)
        self.fill(x, y + h - t, w, t, rgb)
        self.fill(x, y, t, h, rgb)
        self.fill(x + w - t, y, t, h, rgb)

    def grade(self, x, y, w, h, stops):
        """A vertical gradient through (position 0..1, colour) stops."""
        for row in range(h):
            t = row / max(1, h - 1)
            for j in range(len(stops) - 1):
                p0, c0 = stops[j]
                p1, c1 = stops[j + 1]
                if p0 <= t <= p1:
                    f = 0.0 if p1 == p0 else (t - p0) / (p1 - p0)
                    col = tuple(int(c0[c] + (c1[c] - c0[c]) * f)
                                for c in range(3))
                    break
            else:
                col = stops[-1][1]
            self.fill(x, y + row, w, 1, col)

    def stroke(self, x0, y0, x1, y1, rgb, thick=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        half = thick // 2
        while True:
            self.fill(x0 - half, y0 - half, thick, thick, rgb)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def round(self, cx, cy, r, rgb):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.put(xx, yy, rgb)

    def glow(self, cx, cy, r, rgb, peak=0.55):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if d2 < r * r:
                    self.blend(xx, yy, rgb,
                               peak * (1 - math.sqrt(d2) / r))

    def poly(self, points, rgb):
        """Fill a polygon with a scanline sweep."""
        ys = [p[1] for p in points]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                (ax, ay), (bx, by) = points[i], points[(i + 1) % n]
                if (ay <= yy < by) or (by <= yy < ay):
                    xs.append(ax + (bx - ax) * (yy - ay) / (by - ay))
            if len(xs) >= 2:
                xs.sort()
                self.fill(int(xs[0]), yy, int(xs[-1]) - int(xs[0]) + 1,
                          1, rgb)


# ------------------------------------------------------------------ noise
def _cell(ix, iy):
    n = (ix * 0x9E3779B1 + iy * 0x85EBCA77) & 0xFFFFFFFF
    n ^= n >> 16
    n = (n * 0x27D4EB2F) & 0xFFFFFFFF
    n ^= n >> 15
    return (n & 0xFF) / 255.0


def _cos(t):
    return (1 - math.cos(t * math.pi)) / 2


def vnoise(x, y, cell):
    gx, gy = x // cell, y // cell
    fx = (x - gx * cell) / cell
    fy = (y - gy * cell) / cell
    ux, uy = _cos(fx), _cos(fy)
    a = _cell(gx, gy)
    b = _cell(gx + 1, gy)
    c = _cell(gx, gy + 1)
    d = _cell(gx + 1, gy + 1)
    return (a + (b - a) * ux) + ((c + (d - c) * ux)
                                 - (a + (b - a) * ux)) * uy


def fbm(x, y, cell, octaves):
    total, amp, norm, step = 0.0, 0.5, 0.0, cell
    for _ in range(octaves):
        total += amp * vnoise(x, y, step)
        norm += amp
        amp *= 0.5
        step = max(2, step // 2)
    return total / norm


def _nudge(page, x, y, w, h, amt, cell, octaves):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if octaves:
                d = int((fbm(xx, yy, cell, octaves) - 0.5) * 2 * amt)
            else:
                d = int(_cell(xx, yy) * (2 * amt + 1)) - amt
            if d:
                old = page.at(xx, yy)
                page.put(xx, yy, tuple(
                    0 if v + d < 0 else (255 if v + d > 255 else v + d)
                    for v in old))


def grain(page, x, y, w, h, amt):
    _nudge(page, x, y, w, h, amt, 0, 0)


def cloudy(page, x, y, w, h, cell, octaves, amt):
    _nudge(page, x, y, w, h, amt, cell, octaves)


def smoke(page, bx, by, height, r0, drift, dark, light, seed, clip):
    x0, y0, x1, y1 = clip
    top = by - height
    for yy in range(max(y0, top - int(r0 * 3)), min(y1, by + 6)):
        t = max(0.0, (by - yy) / height)
        spine = bx + drift * t * t
        r = r0 * (1 + 1.6 * t)
        for xx in range(max(x0, int(spine - r - 3)),
                        min(x1, int(spine + r + 4))):
            d = abs(xx - spine)
            if d < r + 3:
                n = fbm(xx + seed, yy + seed, 26, 3)
                edge = 1.0 if d < r - 7 else max(0.0, (r + 3 - d) / 10)
                a = edge * (0.45 + 0.55 * n) * 0.85
                if a > 0.04:
                    col = tuple(int(dark[c] + (light[c] - dark[c]) * n)
                                for c in range(3))
                    page.blend(xx, yy, col, a)


# ------------------------------------------------------------ lettering
# Glyphs as compact strings: strokes separated by "|", each stroke
# "x0y0-x1y1" on a 5 by 7 grid. Parsed once at import time.
GLYPH_SRC = {
    "A": "06-20|20-46|13-33",
    "B": "00-06|00-30|03-33|06-36|30-41|41-42|42-33|33-44|44-45|45-36",
    "C": "10-40|01-05|16-46",
    "D": "00-06|00-30|30-41|41-45|36-45|06-36",
    "E": "00-06|00-40|03-33|06-46",
    "F": "00-06|00-40|03-33",
    "G": "10-40|01-05|16-46|43-46|23-43",
    "H": "00-06|40-46|03-43",
    "I": "10-30|20-26|16-36",
    "J": "10-40|40-45|16-46|15-16",
    "K": "00-06|03-40|13-46",
    "L": "00-06|06-46",
    "M": "00-06|00-23|23-40|40-46",
    "N": "00-06|00-46|40-46",
    "O": "10-30|01-05|41-45|16-36",
    "P": "00-06|00-40|40-43|03-43",
    "Q": "10-30|01-05|41-45|16-36|34-46",
    "R": "00-06|00-40|40-43|03-43|23-46",
    "S": "10-40|00-03|03-43|43-46|06-36",
    "T": "00-40|20-26",
    "U": "00-05|40-45|06-46|05-16|36-45",
    "V": "00-26|26-40",
    "W": "00-06|06-23|23-46|40-46",
    "X": "00-46|40-06",
    "Y": "00-23|40-23|23-26",
    "Z": "00-40|40-06|06-46",
    "0": "10-30|01-05|41-45|16-36",
    "1": "11-20|20-26|16-36",
    "2": "10-30|41-43|43-06|06-46",
    "3": "00-40|40-43|03-33|43-46|06-46",
    "4": "00-03|03-43|40-46",
    "5": "00-40|00-03|03-43|43-46|06-46",
    "6": "10-30|01-05|03-43|43-46|16-36",
    "7": "00-40|40-16",
    "8": "10-30|01-05|41-45|16-36|03-43",
    "9": "10-30|01-03|41-45|03-43|16-36",
    " ": "",
    ".": "25-26",
    ",": "24-25|25-16",
    ":": "21-22|24-25",
    "-": "03-43",
    "'": "20-22",
    "!": "20-24|25-26",
    "?": "10-30|40-42|32-23|23-24|25-26",
    "(": "20-12|12-14|14-26",
    ")": "20-32|32-34|34-26",
    "/": "40-06",
    "%": "00-02|44-46|40-06",
    "+": "21-25|03-43",
    "=": "02-42|04-44",
    "*": "20-26|02-44|42-04",
    "&": "10-30|41-43|03-43|04-06|16-36",
    "$": "20-26|10-40|01-03|03-43|43-46|16-36",
}


def _parse_glyph(src):
    segs = []
    for part in src.split("|"):
        if not part:
            continue
        a, b = part.split("-")
        segs.append((int(a[0]), int(a[1]), int(b[0]), int(b[1])))
    return tuple(segs)


GLYPHS = {ch: _parse_glyph(src) for ch, src in GLYPH_SRC.items()}


def text_w(text, scale):
    return len(text) * 6 * scale - scale


def write(page, x, y, text, scale, rgb):
    cx = x
    for ch in text.upper():
        for (x0, y0, x1, y1) in GLYPHS.get(ch, ()):
            page.stroke(cx + x0 * scale, y + y0 * scale,
                        cx + x1 * scale, y + y1 * scale, rgb, scale)
        cx += 6 * scale
    return cx


def write_mid(page, x, y, w, text, scale, rgb):
    write(page, x + max(0, (w - text_w(text, scale)) // 2), y, text,
          scale, rgb)


# ------------------------------------------------------------ scene pieces
def mountains(page, x, base, w, peaks, rgb, seed):
    """A ridge silhouette filled as one polygon."""
    pts = [(x, base)]
    for dx, ht in peaks:
        wob = int((fbm(x + dx + seed, base - ht, 34, 3) - 0.5) * 10)
        pts.append((x + dx, base - ht + wob))
    pts.append((x + w, base))
    page.poly(pts, rgb)


def explosion(page, cx, cy):
    for dx, dy in ((-72, -36), (72, -36), (-86, 4), (86, 4), (-46, -66),
                   (46, -66), (0, -82), (-60, 38), (60, 38)):
        page.stroke(cx, cy, cx + dx, cy + dy, EMBER, 6)
    page.round(cx, cy, 56, CRIMSON)
    page.round(cx, cy, 42, EMBER)
    page.round(cx, cy, 27, FLAME)
    page.round(cx, cy, 13, WHITE)


def sparks(page, cx, cy, count, max_r):
    for i in range(count):
        ang = _cell(i, 7) * 6.28318
        rr = math.sqrt(_cell(i, 13)) * max_r
        sx = int(cx + rr * math.cos(ang))
        sy = int(cy + rr * math.sin(ang) * 0.72)
        pick = int(_cell(i, 29) * 3) % 3
        page.fill(sx, sy, 2, 2, (WHITE, FLAME, EMBER)[pick])


def drone(page, cx, cy, body, rotor, arm_x, arm_y):
    for rx, ry in ((cx - arm_x, cy - arm_y), (cx + arm_x, cy - arm_y),
                   (cx - arm_x, cy + arm_y), (cx + arm_x, cy + arm_y)):
        page.stroke(cx, cy, rx, ry, SLATE, 9)
        page.round(rx, ry, rotor, STEEL)
        page.round(rx, ry, rotor * 2 // 3, SLATE)
        page.round(rx, ry, rotor // 4, STEEL)
    bh = body // 5
    page.fill(cx - body // 2, cy - bh // 2, body, bh // 2, (58, 62, 76))
    page.fill(cx - body // 2, cy, body, bh // 2, SLATE)
    page.outline(cx - body // 2, cy - bh // 2, body, bh, STEEL, 2)
    page.round(cx - body // 3, cy, 5, CRIMSON)
    page.round(cx + body // 3, cy, 5, (52, 168, 92))


def jet(page, cx, cy, s, rgb):
    page.stroke(cx - 34 * s, cy, cx - 8 * s, cy - 4 * s, rgb, 3)
    page.stroke(cx - 8 * s, cy - 4 * s, cx + 30 * s, cy, rgb, 3)
    page.stroke(cx + 30 * s, cy, cx - 8 * s, cy + 4 * s, rgb, 3)
    page.stroke(cx - 8 * s, cy + 4 * s, cx - 34 * s, cy, rgb, 3)
    page.stroke(cx - 6 * s, cy - 12 * s, cx + 2 * s, cy, rgb, 3)
    page.stroke(cx - 6 * s, cy + 12 * s, cx + 2 * s, cy, rgb, 3)
    page.round(cx + 28 * s, cy, 3, EMBER)


def arc_dash(page, x0, y0, x1, y1, lift):
    mx, my = (x0 + x1) // 2, (y0 + y1) // 2 - lift
    for i in range(44):
        if i % 2:
            continue
        t = i / 43
        bx = int((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1)
        by = int((1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1)
        page.fill(bx, by, 3, 3, (255, 224, 160))


def lit_windows(page, bx, base, bw, bh, tone):
    page.fill(bx, base - bh, bw, bh, tone)
    for wy in range(base - bh + 8, base - 9, 13):
        for wx in range(bx + 6, bx + bw - 8, 11):
            hsh = int(_cell(wx, wy) * 100)
            if hsh % 5 < 2:
                v = 150 + hsh % 80
                page.fill(wx, wy, 5, 7, (v, v * 3 // 4, 58))
            elif hsh % 13 == 0:
                page.fill(wx, wy, 5, 7, (116, 146, 186))


def hero_kunar(page, x, y, w, h):
    """Dusk in a Kunar valley: school, depot blast, smoke, rescue van."""
    ground = y + h - 56
    page.grade(x, y, w, ground - y,
               [(0.0, DUSK0), (0.55, DUSK1), (1.0, DUSK2)])
    cloudy(page, x, y, w, ground - y, 72, 4, 13)
    for i in range(80):
        sx = x + (i * 173 + i * i * 7) % w
        sy = y + (i * 97 + i * 31) % 80
        page.fill(sx, sy, 2, 2, (168, 178, 198))
    page.glow(x + 108, ground - 124, 58, (240, 170, 90), 0.55)
    page.round(x + 108, ground - 124, 22, (244, 196, 110))
    mountains(page, x, ground, w,
              [(90, 92), (210, 138), (330, 104), (470, 150), (600, 118),
               (730, 142), (860, 100), (950, 126)], FAR, 11)
    mountains(page, x, ground, w,
              [(60, 52), (180, 78), (320, 58), (480, 84), (640, 62),
               (790, 80), (920, 56)], NEAR, 23)
    cloudy(page, x, ground - 140, w, 140, 40, 3, 8)
    page.grade(x, ground, w, h - (ground - y),
               [(0.0, (96, 74, 56)), (1.0, (52, 40, 34))])
    cloudy(page, x, ground, w, h - (ground - y), 22, 3, 10)
    for i in range(140):
        sx = x + (i * 211 + i * i * 13) % w
        sy = ground + 6 + (i * 67) % (h - (ground - y) - 10)
        page.fill(sx, sy, 3, 2, (120, 98, 74))
    # The school: cream walls, green roof, lit windows, a flag.
    sx0, sy0 = x + 120, ground - 96
    page.fill(sx0, sy0, 300, 96, CREAM)
    page.fill(sx0 - 8, sy0 - 12, 316, 14, LEAF)
    page.fill(sx0, sy0 + 52, 300, 4, (180, 168, 140))
    for wx in range(sx0 + 18, sx0 + 280, 44):
        page.fill(wx, sy0 + 18, 24, 26, (52, 58, 74))
        page.fill(wx + 2, sy0 + 20, 20, 22, (250, 214, 130))
    page.fill(sx0 + 132, sy0 + 58, 36, 38, (52, 58, 74))
    page.stroke(sx0 + 290, sy0 - 12, sx0 + 290, sy0 - 58, INK, 3)
    page.fill(sx0 + 290, sy0 - 58, 26, 16, CRIMSON)
    page.fill(x + 452, ground - 62, 120, 62, (206, 192, 164))
    page.fill(x + 444, ground - 72, 136, 10, LEAF)
    # The blast at the depot beside the school.
    bx, by = x + 700, ground - 30
    page.glow(bx, by, 150, EMBER, 0.45)
    explosion(page, bx, by)
    sparks(page, bx, by, 300, 140)
    smoke(page, bx - 6, by - 48, 150, 28, 52, (34, 32, 40),
          (96, 92, 100), 41, (x, y, x + w, ground + 10))
    page.glow(bx, by - 44, 56, EMBER, 0.4)
    for i in range(70):
        dx = int(_cell(i, 51) * 220) - 40
        dy = int(_cell(i, 53) * 18)
        page.blend(bx + dx, ground - 4 - dy, (150, 128, 100),
                   0.25 + int(_cell(i, 59) * 40) / 100.0)
    # Rescue van parked by the school, with small roof lights.
    vx, vy = x + 96, ground - 34
    page.fill(vx, vy, 92, 34, WHITE)
    page.fill(vx + 66, vy - 14, 26, 14, WHITE)
    page.fill(vx + 8, vy + 6, 22, 12, (52, 58, 74))
    page.fill(vx + 38, vy + 6, 20, 12, CRIMSON)
    page.round(vx + 20, vy + 34, 8, INK)
    page.round(vx + 70, vy + 34, 8, INK)
    page.round(vx + 40, vy - 4, 4, CRIMSON)
    page.round(vx + 54, vy - 4, 4, (80, 140, 255))
    grain(page, x, y, w, h, 5)
    tag = "LEAD - KUNAR SCHOOL BLAST"
    page.fill(x + 16, y + 16, text_w(tag, 3) + 20, 34, CRIMSON)
    write(page, x + 26, y + 23, tag, 3, WHITE)


def band_drones(page, x, y, w, h):
    page.grade(x, y, w, h, [(0.0, (10, 14, 30)), (1.0, (40, 50, 76))])
    cloudy(page, x, y, w, h, 30, 3, 10)
    for i in range(40):
        sx = x + (i * 173 + i * i * 7) % w
        sy = y + (i * 97) % 26
        page.fill(sx, sy, 2, 2, (168, 178, 198))
    page.round(x + w - 40, y + 16, 12, (208, 188, 158))
    for bx, bw, bh, tone in ((48, 40, 26, (22, 24, 34)),
                             (100, 30, 34, (27, 30, 41)),
                             (230, 44, 22, (22, 24, 34)),
                             (276, 32, 30, (27, 30, 41))):
        lit_windows(page, x + bx, y + h, bw, bh, tone)
    page.glow(x + 210, y + 18, 22, EMBER, 0.5)
    page.round(x + 210, y + 18, 8, FLAME)
    page.glow(x + 286, y + 12, 16, EMBER, 0.5)
    page.round(x + 286, y + 12, 6, FLAME)
    arc_dash(page, x + 170, y + h - 4, x + 210, y + 18, 14)
    arc_dash(page, x + 300, y + h - 4, x + 286, y + 12, 10)
    drone(page, x + 250, y + 36, 38, 6, 24, 11)
    drone(page, x + 150, y + 26, 26, 5, 16, 8)
    grain(page, x, y, w, h, 4)


def band_ballot(page, x, y, w, h):
    page.grade(x, y, w, h, [(0.0, (24, 52, 96)), (1.0, (120, 158, 200))])
    cloudy(page, x, y, w, h, 30, 3, 10)
    jet(page, x + 180, y + 12, 1, (40, 44, 56))
    jet(page, x + 260, y + 22, 1, (52, 56, 68))
    jet(page, x + 305, y + 10, 1, (40, 44, 56))
    page.fill(x, y + 38, w, h - 38, LEAF)
    cloudy(page, x, y + 38, w, h - 38, 18, 2, 7)
    page.fill(x + 130, y + 14, 84, 34, CRIMSON)
    page.outline(x + 130, y + 14, 84, 34, INK, 2)
    page.fill(x + 158, y + 14, 28, 5, INK)
    page.fill(x + 164, y + 4, 18, 10, WHITE)
    page.stroke(x + 173, y + 4, x + 173, y + 14, INK, 2)
    page.fill(x + 60, y + 40, 22, 8, WHITE)
    page.fill(x + 250, y + 42, 22, 8, WHITE)
    grain(page, x, y, w, h, 4)


def band_missile(page, x, y, w, h):
    page.grade(x, y, w, h, [(0.0, (12, 16, 34)), (1.0, (64, 44, 72))])
    cloudy(page, x, y, w, h, 30, 3, 10)
    for i in range(36):
        sx = x + (i * 173 + i * i * 7) % w
        sy = y + (i * 97) % 24
        page.fill(sx, sy, 2, 2, (168, 178, 198))
    # City skyline along the bottom.
    for bx, bw, bh, tone in ((30, 44, 24, (22, 24, 34)),
                             (90, 34, 32, (27, 30, 41)),
                             (210, 48, 22, (22, 24, 34)),
                             (268, 36, 28, (27, 30, 41))):
        lit_windows(page, x + bx, y + h, bw, bh, tone)
    # Interceptor burst high up, missile trail climbing to it.
    page.glow(x + 240, y + 14, 24, FLAME, 0.55)
    page.round(x + 240, y + 14, 9, FLAME)
    page.round(x + 240, y + 14, 4, WHITE)
    for i in range(10):
        t = i / 9
        tx = int(x + 120 + (240 - 120) * t)
        ty = int(y + h - 6 + (14 - (h - 6)) * t)
        page.fill(tx, ty, 3, 3, (255, 224, 160) if i % 2 == 0
                  else (255, 160, 90))
    # The incoming missile, small and dark, low on the right.
    jet(page, x + 150, y + 40, 1, (20, 20, 26))
    grain(page, x, y, w, h, 4)


# ------------------------------------------------------------- world map
# A stylised dot-matrix world map: 42 columns by 20 rows, "#" is land.
# Roughly equirectangular: the Americas on the left, Eurasia and
# Africa in the middle, Australia at lower right.
MAP_GRID = [
    ".....###.................###########......",
    "...########....###......###############...",
    "..##########...##.....###################.",
    "...#########.........##################...",
    "....########........#################.....",
    ".....######.........################......",
    "......####..........###############.......",
    ".......###..........##############........",
    "........##...........##########...........",
    ".........###.........########.............",
    "..........###.........######...............",
    "..........###........#####....######......",
    "...........###........####.....######.....",
    "............#........###......######......",
    ".............#.......##........###........",
    "....................#.....................",
    "..........................................",
    "..........................................",
    "..........................................",
    "..........................................",
]

# Numbered pins: (grid column, grid row) for each brief item, in the
# same order as BRIEF below.
PINS = [(33, 12), (23, 9), (24, 5), (21, 3), (10, 10), (23, 8),
        (20, 4), (32, 6), (7, 3), (27, 7), (34, 4), (6, 5)]


def world_map(page, x, y, cell_w=10, cell_h=10):
    for row, line in enumerate(MAP_GRID):
        for col, ch in enumerate(line):
            if ch == "#":
                page.fill(x + col * cell_w + 2, y + row * cell_h + 2,
                          5, 5, TEAL)
            elif int(_cell(col, row) * 100) % 5 == 0:
                # faint ocean speckle so the sea reads as sea
                page.fill(x + col * cell_w + 4, y + row * cell_h + 4,
                          2, 2, (196, 200, 210))
    for i, (col, row) in enumerate(PINS, 1):
        cx = x + col * cell_w + cell_w // 2
        cy = y + row * cell_h + cell_h // 2
        page.round(cx, cy, 8, CRIMSON)
        label = str(i)
        write(page, cx - text_w(label, 1) // 2, cy - 3, label, 1, WHITE)


# ------------------------------------------------------------ the stories
LEADS = [
    ("UKRAINE", "drones", "1,246 DRONES", "CLAIMED DOWN",
     "KYIV OFFERS SEA TRUCE"),
    ("TAIWAN", "ballot", "TAIWAN VOTES", "KMT HOLDS TAIPEI",
     "62% BACK NUCLEAR"),
    ("RIYADH", "missile", "MISSILE DOWN", "OVER RIYADH",
     "3RD ATTACK IN 72H"),
]

SCENES = {"drones": band_drones, "ballot": band_ballot,
          "missile": band_missile}

BRIEF_A = ["LABOR OUT, VICTORIA", "KENYA CULT GUILTY",
           "GAZA: 2 MSF KILLED", "GERMANY: BUDGET PASS",
           "PERU CHOPPER: 8 DEAD", "UGANDA EBOLA TRIAL"]
BRIEF_B = ["SPAIN VOTES SUNDAY", "MYANMAR WEDDING HIT",
           "S+P 500 UP 1.6%", "BRENT NEAR 91",
           "TIANGONG HANDOVER", "OPENAI SUES APPLE"]


def card(page, x, y, w, h, tag, scene, line1, line2, foot):
    page.fill(x, y, w, h, WHITE)
    scene(page, x + 2, y + 2, w - 4, 48)
    chip = text_w(tag, 3) + 16
    page.fill(x + 10, y + 8, chip, 28, INK)
    write(page, x + 18, y + 13, tag, 3, WHITE)
    page.outline(x, y, w, h, INK, 2)
    write(page, x + 14, y + 58, line1, 3, INK)
    write(page, x + 14, y + 84, line2, 3, INK)
    write(page, x + 14, y + 116, foot, 2, GREY)


def build(page):
    page.fill(0, 0, W, H, PAPER)
    page.fill(0, 0, W, 84, NAVY)
    write_mid(page, 0, 22, W, "THE WORLD TODAY", 5, WHITE)
    page.fill(0, 84, W, 6, AMBER)
    page.fill(0, 90, W, 60, CRIMSON)
    write_mid(page, 0, 104, W, "SATURDAY 28 NOVEMBER 2026", 5, WHITE)
    # Lead scene: the Kunar school blast at dusk.
    hero_kunar(page, 24, 166, 976, 244)
    page.outline(24, 166, 976, 244, INK, 3)
    write(page, 24, 422, "BLAST BY A SCHOOL", 6, INK)
    write(page, 24, 468, "10 KILLED, 110 HURT", 5, CRIMSON)
    write(page, 24, 512, "KUNAR, AFGHANISTAN - MOSTLY PUPILS", 3, GREY)
    page.fill(24, 544, 976, 4, INK)
    # The lead trio.
    for i, (tag, art, l1, l2, foot) in enumerate(LEADS):
        card(page, 24 + i * 329, 560, 317, 150, tag, SCENES[art],
             l1, l2, foot)
    # World map with numbered pins, and the rest of the day.
    world_map(page, 24, 728)
    grain(page, 24, 728, 420, 200, 3)
    write(page, 24, 906, "PINS MARK WHERE THE DAY HAPPENED", 2, GREY)
    write(page, 460, 734, "ALSO TODAY", 3, INK)
    page.fill(460, 762, 540, 3, INK)
    for col_no, items in enumerate((BRIEF_A, BRIEF_B)):
        base_x = 460 + col_no * 270
        for j, item in enumerate(items):
            n = col_no * 6 + j + 1
            yy = 776 + j * 24
            page.round(base_x + 7, yy + 7, 7, CRIMSON)
            write(page, base_x + 7 - text_w(str(n), 1) // 2, yy + 4,
                  str(n), 1, WHITE)
            write(page, base_x + 20, yy, item, 2, INK)
    # Footer: a date check and the count.
    page.fill(0, 940, W, 84, INK)
    write_mid(page, 0, 958, W,
              "DATE CHECK: SATURDAY 28 NOVEMBER 2026", 3, WHITE)
    write_mid(page, 0, 990, W, "16 STORIES - 11 REGIONS - ONE DAY",
              3, AMBER)


# ------------------------------------------------------------------- PNG
def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _encode_row(row, prev, kind):
    out = bytearray(len(row))
    if kind == 0:
        return bytes(row)
    if kind == 1:
        for i, b in enumerate(row):
            out[i] = (b - (row[i - 3] if i >= 3 else 0)) & 0xFF
    elif kind == 2:
        for i, b in enumerate(row):
            out[i] = (b - prev[i]) & 0xFF
    else:
        for i, b in enumerate(row):
            left = row[i - 3] if i >= 3 else 0
            up = prev[i]
            up_left = prev[i - 3] if i >= 3 else 0
            out[i] = (b - _paeth(left, up, up_left)) & 0xFF
    return bytes(out)


def _pick_row(row, prev):
    best_kind, best_data, best_score = 0, bytes(row), None
    for kind in (0, 1, 2, 4):
        data = _encode_row(row, prev, kind)
        score = sum(v if v < 128 else 256 - v for v in data[::5])
        if best_score is None or score < best_score:
            best_kind, best_data, best_score = kind, data, score
    return best_kind, best_data


def png_bytes(page):
    raw = bytearray()
    prev = bytes(page.w * 3)
    for yy in range(page.h):
        row = bytes(page.px[yy * page.w * 3:(yy + 1) * page.w * 3])
        kind, data = _pick_row(row, prev)
        raw.append(kind)
        raw.extend(data)
        prev = row
    ihdr = struct.pack(">IIBBBBB", page.w, page.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


def _chunk(tag, payload):
    out = struct.pack(">I", len(payload)) + tag + payload
    out += struct.pack(">I", crc32(tag + payload) & 0xFFFFFFFF)
    return out


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    page = Page(W, H, PAPER)
    build(page)
    data = png_bytes(page)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({W}x{H}, {len(data)} bytes)")


if __name__ == "__main__":
    main()
