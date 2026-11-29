#!/usr/bin/env python3
"""World news in one picture: Saturday 28 November 2026.

A self-contained poster generator for the make.fun news-image contest.
It needs nothing but the Python standard library, touches no network,
reads no clock and seeds nothing at random, so every invocation paints
exactly the same PNG. The picture is a newspaper front page: a big
textured dusk scene for the lead story, two smaller scene panels, and a
row of three short items, all naming the same day.

The day's six stories, as reported on 28 November 2026:
  * Kunar, Afghanistan - a blast at a depot next to a school in
    Asadabad kills seven pupils and injures about ninety-nine.
  * Ukraine - Russia claims 1,246 Ukrainian drones were shot down
    overnight; Kyiv offers a ceasefire on the Black Sea.
  * Riyadh - Saudi defences shoot down a Houthi cruise missile
    aimed at the capital.
  * Taiwan - voters go to the polls in 22 cities and counties, with
    a nuclear-power referendum, while 33 Chinese warplanes and
    eight warships operate nearby.
  * Victoria, Australia - Labor loses power after twelve years;
    Jess Wilson is set to become the state's first popularly
    elected woman premier.
  * Kenya - doomsday preacher Paul Mackenzie is found guilty over
    the deaths of 123 of his followers.

Run it with ``python3 main.py``. It writes a 1024 by 1024 PNG to
``$MAKEFUN_OUTPUT_DIR/entry.png`` (or ``/output/entry.png``).
"""

import math
import os
import struct
import zlib
from binascii import crc32

PAGE_W = 1024
PAGE_H = 1024

# Palette: newsprint paper, ink, and the colours of a dusk sky.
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
GUNMETAL = (38, 40, 52)
CREAM = (233, 223, 197)
LEAF = (48, 94, 70)
SKY_TOP = (15, 19, 42)
SKY_MID = (88, 60, 82)
SKY_LOW = (216, 126, 64)
RIDGE_FAR = (54, 50, 76)
RIDGE_NEAR = (36, 34, 54)
CAPTION = (62, 60, 54)


class Sheet:
    """A plain RGB canvas with a small set of drawing tools."""

    def __init__(self, width, height, base):
        self.w = width
        self.h = height
        self.buf = bytearray(base * (width * height))

    def _at(self, x, y):
        return (y * self.w + x) * 3

    def dot(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._at(x, y)
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = rgb

    def peek(self, x, y):
        i = self._at(x, y)
        return self.buf[i], self.buf[i + 1], self.buf[i + 2]

    def mix(self, x, y, rgb, alpha):
        """Blend rgb over the pixel at (x, y); alpha is 0..1."""
        if 0 <= x < self.w and 0 <= y < self.h and alpha > 0.01:
            old = self.peek(x, y)
            a = max(0.0, min(1.0, alpha))
            self.dot(x, y, tuple(
                int(old[c] + (rgb[c] - old[c]) * a) for c in range(3)))

    def box(self, x, y, w, h, rgb):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = self._at(x0, yy)
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = rgb

    def frame(self, x, y, w, h, rgb, thick=2):
        self.box(x, y, w, thick, rgb)
        self.box(x, y + h - thick, w, thick, rgb)
        self.box(x, y, thick, h, rgb)
        self.box(x + w - thick, y, thick, h, rgb)

    def vshade(self, x, y, w, h, top, bottom):
        for row in range(h):
            t = row / max(1, h - 1)
            col = tuple(int(top[c] + (bottom[c] - top[c]) * t)
                        for c in range(3))
            self.box(x, y + row, w, 1, col)

    def seg(self, x0, y0, x1, y1, rgb, thick=1):
        """A line drawn with a square brush of side `thick`."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        half = thick // 2
        while True:
            self.box(x0 - half, y0 - half, thick, thick, rgb)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, x, y, r, rgb):
        for yy in range(y - r, y + r + 1):
            for xx in range(x - r, x + r + 1):
                if (xx - x) ** 2 + (yy - y) ** 2 <= r * r:
                    self.dot(xx, yy, rgb)

    def halo(self, x, y, r, rgb, strength=0.55):
        for yy in range(y - r, y + r + 1):
            for xx in range(x - r, x + r + 1):
                d2 = (xx - x) ** 2 + (yy - y) ** 2
                if d2 < r * r:
                    d = math.sqrt(d2)
                    self.mix(xx, yy, rgb, strength * (1 - d / r))

    def tri(self, a, b, c, rgb):
        """Fill a triangle by scanlines."""
        (x0, y0), (x1, y1), (x2, y2) = sorted((a, b, c),
                                               key=lambda p: p[1])

        def edge_x(xa, ya, xb, yb, y):
            if yb == ya:
                return float(xa)
            return xa + (xb - xa) * (y - ya) / (yb - ya)

        for yy in range(y0, y2 + 1):
            if yy < y1:
                xa = edge_x(x0, y0, x1, y1, yy)
                xb = edge_x(x0, y0, x2, y2, yy)
            else:
                xa = edge_x(x1, y1, x2, y2, yy)
                xb = edge_x(x0, y0, x2, y2, yy)
            lo, hi = int(min(xa, xb)), int(max(xa, xb))
            self.box(lo, yy, hi - lo + 1, 1, rgb)


# ---------------------------------------------------------------- noise
def _hash(ix, iy):
    """A deterministic 0..1 hash of an integer lattice point."""
    n = (ix * 0x27D4EB2D + iy * 0x165667B1) & 0xFFFFFFFF
    n ^= n >> 15
    n = (n * 0x85EBCA6B) & 0xFFFFFFFF
    n ^= n >> 13
    return (n & 0xFF) / 255.0


def _ease(t):
    return t * t * (3 - 2 * t)


def noise2(x, y, cell):
    gx, gy = x // cell, y // cell
    fx = (x - gx * cell) / cell
    fy = (y - gy * cell) / cell
    ux, uy = _ease(fx), _ease(fy)
    a = _hash(gx, gy)
    b = _hash(gx + 1, gy)
    c = _hash(gx, gy + 1)
    d = _hash(gx + 1, gy + 1)
    top = a + (b - a) * ux
    bot = c + (d - c) * ux
    return top + (bot - top) * uy


def fbm2(x, y, cell, octaves):
    total, amp, norm, step = 0.0, 0.5, 0.0, cell
    for _ in range(octaves):
        total += amp * noise2(x, y, step)
        norm += amp
        amp *= 0.5
        step = max(2, step // 2)
    return total / norm


def speckle(sheet, x, y, w, h, amt):
    """Film grain: nudge every pixel by a hashed amount."""
    span = 2 * amt + 1
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            d = int(_hash(xx, yy) * span) - amt
            if d:
                old = sheet.peek(xx, yy)
                sheet.dot(xx, yy, tuple(
                    0 if v + d < 0 else (255 if v + d > 255 else v + d)
                    for v in old))


def mottle(sheet, x, y, w, h, cell, octaves, amt):
    """Cloud-like shading: shift pixels by fBm around the mean."""
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            d = int((fbm2(xx, yy, cell, octaves) - 0.5) * 2 * amt)
            if d:
                old = sheet.peek(xx, yy)
                sheet.dot(xx, yy, tuple(
                    0 if v + d < 0 else (255 if v + d > 255 else v + d)
                    for v in old))


def smoke(sheet, bx, by, height, r0, drift, dark, light, seed, clip):
    """A rising smoke column, bent sideways, clipped to a rectangle."""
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
                n = fbm2(xx + seed, yy + seed, 26, 3)
                edge = 1.0 if d < r - 7 else max(0.0, (r + 3 - d) / 10)
                a = edge * (0.45 + 0.55 * n) * 0.85
                if a > 0.04:
                    col = tuple(int(dark[c] + (light[c] - dark[c]) * n)
                                for c in range(3))
                    sheet.mix(xx, yy, col, a)


# ------------------------------------------------------- stroke lettering
# Each letter is a list of strokes on a 5-by-7 grid, written as
# (x0, y0, x1, y1) segments. Strokes render with a square brush, so the
# type has a hand-drawn poster feel and stays readable when small.
GLYPHS = {
    "A": ((0, 6, 2, 0), (2, 0, 4, 6), (1, 3, 3, 3)),
    "B": ((0, 0, 0, 6), (0, 0, 3, 0), (0, 3, 3, 3), (0, 6, 3, 6),
          (3, 0, 4, 1), (4, 1, 4, 2), (4, 2, 3, 3), (3, 3, 4, 4),
          (4, 4, 4, 5), (4, 5, 3, 6)),
    "C": ((1, 0, 4, 0), (0, 1, 0, 5), (1, 6, 4, 6)),
    "D": ((0, 0, 0, 6), (0, 0, 3, 0), (3, 0, 4, 1), (4, 1, 4, 5),
          (3, 6, 4, 5), (0, 6, 3, 6)),
    "E": ((0, 0, 0, 6), (0, 0, 4, 0), (0, 3, 3, 3), (0, 6, 4, 6)),
    "F": ((0, 0, 0, 6), (0, 0, 4, 0), (0, 3, 3, 3)),
    "G": ((1, 0, 4, 0), (0, 1, 0, 5), (1, 6, 4, 6), (4, 3, 4, 6),
          (2, 3, 4, 3)),
    "H": ((0, 0, 0, 6), (4, 0, 4, 6), (0, 3, 4, 3)),
    "I": ((1, 0, 3, 0), (2, 0, 2, 6), (1, 6, 3, 6)),
    "J": ((1, 0, 4, 0), (4, 0, 4, 5), (1, 6, 4, 6), (1, 5, 1, 6)),
    "K": ((0, 0, 0, 6), (0, 3, 4, 0), (1, 3, 4, 6)),
    "L": ((0, 0, 0, 6), (0, 6, 4, 6)),
    "M": ((0, 0, 0, 6), (0, 0, 2, 3), (2, 3, 4, 0), (4, 0, 4, 6)),
    "N": ((0, 0, 0, 6), (0, 0, 4, 6), (4, 0, 4, 6)),
    "O": ((1, 0, 3, 0), (0, 1, 0, 5), (4, 1, 4, 5), (1, 6, 3, 6)),
    "P": ((0, 0, 0, 6), (0, 0, 4, 0), (4, 0, 4, 3), (0, 3, 4, 3)),
    "Q": ((1, 0, 3, 0), (0, 1, 0, 5), (4, 1, 4, 5), (1, 6, 3, 6),
          (3, 4, 4, 6)),
    "R": ((0, 0, 0, 6), (0, 0, 4, 0), (4, 0, 4, 3), (0, 3, 4, 3),
          (2, 3, 4, 6)),
    "S": ((1, 0, 4, 0), (0, 0, 0, 3), (0, 3, 4, 3), (4, 3, 4, 6),
          (0, 6, 3, 6)),
    "T": ((0, 0, 4, 0), (2, 0, 2, 6)),
    "U": ((0, 0, 0, 5), (4, 0, 4, 5), (0, 6, 4, 6), (0, 5, 1, 6),
          (3, 6, 4, 5)),
    "V": ((0, 0, 2, 6), (2, 6, 4, 0)),
    "W": ((0, 0, 0, 6), (0, 6, 2, 3), (2, 3, 4, 6), (4, 0, 4, 6)),
    "X": ((0, 0, 4, 6), (4, 0, 0, 6)),
    "Y": ((0, 0, 2, 3), (4, 0, 2, 3), (2, 3, 2, 6)),
    "Z": ((0, 0, 4, 0), (4, 0, 0, 6), (0, 6, 4, 6)),
    "0": ((1, 0, 3, 0), (0, 1, 0, 5), (4, 1, 4, 5), (1, 6, 3, 6)),
    "1": ((1, 1, 2, 0), (2, 0, 2, 6), (1, 6, 3, 6)),
    "2": ((1, 0, 3, 0), (4, 1, 4, 3), (4, 3, 0, 6), (0, 6, 4, 6)),
    "3": ((0, 0, 4, 0), (4, 0, 4, 3), (0, 3, 3, 3), (4, 3, 4, 6),
          (0, 6, 4, 6)),
    "4": ((0, 0, 0, 3), (0, 3, 4, 3), (4, 0, 4, 6)),
    "5": ((0, 0, 4, 0), (0, 0, 0, 3), (0, 3, 4, 3), (4, 3, 4, 6),
          (0, 6, 4, 6)),
    "6": ((1, 0, 3, 0), (0, 1, 0, 5), (0, 3, 4, 3), (4, 3, 4, 6),
          (1, 6, 3, 6)),
    "7": ((0, 0, 4, 0), (4, 0, 1, 6)),
    "8": ((1, 0, 3, 0), (0, 1, 0, 5), (4, 1, 4, 5), (1, 6, 3, 6),
          (0, 3, 4, 3)),
    "9": ((1, 0, 3, 0), (0, 1, 0, 3), (4, 1, 4, 5), (0, 3, 4, 3),
          (1, 6, 3, 6)),
    " ": (),
    ".": ((2, 5, 2, 6),),
    ",": ((2, 4, 2, 5), (2, 5, 1, 6)),
    ":": ((2, 1, 2, 2), (2, 4, 2, 5)),
    "-": ((0, 3, 4, 3),),
    "'": ((2, 0, 2, 2),),
    "!": ((2, 0, 2, 4), (2, 5, 2, 6)),
    "?": ((1, 0, 3, 0), (4, 0, 4, 2), (3, 2, 2, 3), (2, 3, 2, 4),
          (2, 5, 2, 6)),
    "(": ((2, 0, 1, 2), (1, 2, 1, 4), (1, 4, 2, 6)),
    ")": ((2, 0, 3, 2), (3, 2, 3, 4), (3, 4, 2, 6)),
    "/": ((4, 0, 0, 6),),
    "%": ((0, 0, 0, 2), (4, 4, 4, 6), (4, 0, 0, 6)),
    "+": ((2, 1, 2, 5), (0, 3, 4, 3)),
    "=": ((0, 2, 4, 2), (0, 4, 4, 4)),
    "*": ((2, 0, 2, 6), (0, 2, 4, 4), (4, 2, 0, 4)),
    "&": ((1, 0, 3, 0), (4, 1, 4, 3), (0, 3, 4, 3), (0, 4, 0, 6),
          (1, 6, 3, 6)),
}


def text_len(text, scale):
    return len(text) * 6 * scale - scale


def write(sheet, x, y, text, scale, rgb):
    """Draw text in the stroke font; returns the x after the last glyph."""
    cx = x
    for ch in text.upper():
        for (x0, y0, x1, y1) in GLYPHS.get(ch, ()):
            sheet.seg(cx + x0 * scale, y + y0 * scale,
                      cx + x1 * scale, y + y1 * scale, rgb, scale)
        cx += 6 * scale
    return cx


def write_mid(sheet, x, y, w, text, scale, rgb):
    tw = text_len(text, scale)
    write(sheet, x + max(0, (w - tw) // 2), y, text, scale, rgb)


# ------------------------------------------------------------ scene pieces
def ridge(sheet, x, base, w, peaks, rgb, seed):
    """A mountain silhouette: triangles hung from a jagged skyline."""
    pts = [(x, base)]
    for dx, ht in peaks:
        pts.append((x + dx, base - ht))
    pts.append((x + w, base))
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        wob = int((fbm2(ax + seed, ay, 34, 3) - 0.5) * 10)
        sheet.tri((ax, ay + wob), (bx, by), (bx, base), rgb)
        sheet.tri((ax, ay + wob), (ax, base), (bx, base), rgb)


def blast(sheet, cx, cy):
    for dx, dy in ((-72, -36), (72, -36), (-86, 4), (86, 4), (-46, -66),
                   (46, -66), (0, -82), (-60, 38), (60, 38)):
        sheet.seg(cx, cy, cx + dx, cy + dy, EMBER, 6)
    sheet.disc(cx, cy, 56, CRIMSON)
    sheet.disc(cx, cy, 42, EMBER)
    sheet.disc(cx, cy, 27, FLAME)
    sheet.disc(cx, cy, 13, WHITE)


def embers(sheet, cx, cy, count, max_r):
    for i in range(count):
        ang = _hash(i, 7) * 6.28318
        rr = math.sqrt(_hash(i, 13)) * max_r
        sx = int(cx + rr * math.cos(ang))
        sy = int(cy + rr * math.sin(ang) * 0.72)
        pick = int(_hash(i, 29) * 3) % 3
        sheet.box(sx, sy, 2, 2, (WHITE, FLAME, EMBER)[pick])


def quadcopter(sheet, cx, cy, body, rotor, arm_x, arm_y):
    for rx, ry in ((cx - arm_x, cy - arm_y), (cx + arm_x, cy - arm_y),
                   (cx - arm_x, cy + arm_y), (cx + arm_x, cy + arm_y)):
        sheet.seg(cx, cy, rx, ry, GUNMETAL, 9)
        sheet.disc(rx, ry, rotor, STEEL)
        sheet.disc(rx, ry, rotor * 2 // 3, GUNMETAL)
        sheet.disc(rx, ry, rotor // 4, STEEL)
    bh = body // 5
    sheet.box(cx - body // 2, cy - bh // 2, body, bh // 2, (58, 62, 76))
    sheet.box(cx - body // 2, cy, body, bh // 2, GUNMETAL)
    sheet.frame(cx - body // 2, cy - bh // 2, body, bh, STEEL, 2)
    sheet.disc(cx - body // 3, cy, 5, CRIMSON)
    sheet.disc(cx + body // 3, cy, 5, (52, 168, 92))


def jet(sheet, cx, cy, s, rgb):
    sheet.seg(cx - 34 * s, cy, cx - 8 * s, cy - 4 * s, rgb, 3)
    sheet.seg(cx - 8 * s, cy - 4 * s, cx + 30 * s, cy, rgb, 3)
    sheet.seg(cx + 30 * s, cy, cx - 8 * s, cy + 4 * s, rgb, 3)
    sheet.seg(cx - 8 * s, cy + 4 * s, cx - 34 * s, cy, rgb, 3)
    sheet.seg(cx - 6 * s, cy - 12 * s, cx + 2 * s, cy, rgb, 3)
    sheet.seg(cx - 6 * s, cy + 12 * s, cx + 2 * s, cy, rgb, 3)
    sheet.disc(cx + 28 * s, cy, 3, EMBER)


def tracer(sheet, x0, y0, x1, y1, lift):
    mx, my = (x0 + x1) // 2, (y0 + y1) // 2 - lift
    for i in range(44):
        if i % 2:
            continue
        t = i / 43
        bx = int((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1)
        by = int((1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1)
        sheet.box(bx, by, 3, 3, (255, 224, 160))


def windows(sheet, bx, base, bw, bh, tone):
    sheet.box(bx, base - bh, bw, bh, tone)
    for wy in range(base - bh + 8, base - 9, 13):
        for wx in range(bx + 6, bx + bw - 8, 11):
            hsh = int(_hash(wx, wy) * 100)
            if hsh % 5 < 2:
                v = 150 + hsh % 80
                sheet.box(wx, wy, 5, 7, (v, v * 3 // 4, 58))
            elif hsh % 13 == 0:
                sheet.box(wx, wy, 5, 7, (116, 146, 186))


def hero_kunar(sheet, x, y, w, h):
    """Dusk over a Kunar valley: school, blast, smoke, rescue van."""
    ground = y + h - 64
    # Three-stop dusk sky, then cloud-like shading.
    sheet.vshade(x, y, w, (ground - y) // 2, SKY_TOP, SKY_MID)
    sheet.vshade(x, y + (ground - y) // 2, w, ground - y - (ground - y) // 2,
                 SKY_MID, SKY_LOW)
    mottle(sheet, x, y, w, ground - y, 72, 4, 13)
    for i in range(90):
        sx = x + (i * 173 + i * i * 7) % w
        sy = y + (i * 97 + i * 31) % 90
        sheet.box(sx, sy, 2, 2, (168, 178, 198))
    # Low sun, clear of the ridge line.
    sheet.halo(x + 108, ground - 132, 58, (240, 170, 90), 0.55)
    sheet.disc(x + 108, ground - 132, 22, (244, 196, 110))
    # Two ridges, far then near, built from triangles.
    ridge(sheet, x, ground, w,
          [(90, 92), (210, 138), (330, 104), (470, 150), (600, 118),
           (730, 142), (860, 100), (950, 126)], RIDGE_FAR, 11)
    ridge(sheet, x, ground, w,
          [(60, 52), (180, 78), (320, 58), (480, 84), (640, 62),
           (790, 80), (920, 56)], RIDGE_NEAR, 23)
    mottle(sheet, x, ground - 150, w, 150, 40, 3, 8)
    # Dusty valley floor.
    sheet.vshade(x, ground, w, h - (ground - y), (96, 74, 56), (52, 40, 34))
    mottle(sheet, x, ground, w, h - (ground - y), 22, 3, 10)
    for i in range(160):
        sx = x + (i * 211 + i * i * 13) % w
        sy = ground + 6 + (i * 67) % (h - (ground - y) - 10)
        sheet.box(sx, sy, 3, 2, (120, 98, 74))
    # The school: cream walls, green roof, lit windows, a flag.
    sx0, sy0 = x + 120, ground - 96
    sheet.box(sx0, sy0, 300, 96, CREAM)
    sheet.box(sx0 - 8, sy0 - 12, 316, 14, LEAF)
    sheet.box(sx0, sy0 + 52, 300, 4, (180, 168, 140))
    for wx in range(sx0 + 18, sx0 + 280, 44):
        sheet.box(wx, sy0 + 18, 24, 26, (52, 58, 74))
        sheet.box(wx + 2, sy0 + 20, 20, 22, (250, 214, 130))
    sheet.box(sx0 + 132, sy0 + 58, 36, 38, (52, 58, 74))
    sheet.seg(sx0 + 290, sy0 - 12, sx0 + 290, sy0 - 58, INK, 3)
    sheet.box(sx0 + 290, sy0 - 58, 26, 16, CRIMSON)
    # A smaller block behind the school.
    sheet.box(x + 452, ground - 62, 120, 62, (206, 192, 164))
    sheet.box(x + 444, ground - 72, 136, 10, LEAF)
    # The blast at the depot beside the school.
    bx, by = x + 700, ground - 30
    sheet.halo(bx, by, 150, EMBER, 0.45)
    blast(sheet, bx, by)
    embers(sheet, bx, by, 300, 140)
    smoke(sheet, bx - 6, by - 48, 150, 28, 52, (34, 32, 40),
          (96, 92, 100), 41, (x, y, x + w, ground + 10))
    sheet.halo(bx, by - 44, 56, EMBER, 0.4)
    for i in range(70):
        dx = int(_hash(i, 51) * 220) - 40
        dy = int(_hash(i, 53) * 18)
        sheet.mix(bx + dx, ground - 4 - dy, (150, 128, 100),
                  0.25 + int(_hash(i, 59) * 40) / 100.0)
    # Rescue van parked by the school, with small roof lights.
    vx, vy = x + 96, ground - 34
    sheet.box(vx, vy, 92, 34, WHITE)
    sheet.box(vx + 66, vy - 14, 26, 14, WHITE)
    sheet.box(vx + 8, vy + 6, 22, 12, (52, 58, 74))
    sheet.box(vx + 38, vy + 6, 20, 12, CRIMSON)
    sheet.disc(vx + 20, vy + 34, 8, INK)
    sheet.disc(vx + 70, vy + 34, 8, INK)
    sheet.disc(vx + 40, vy - 4, 4, CRIMSON)
    sheet.disc(vx + 54, vy - 4, 4, (80, 140, 255))
    speckle(sheet, x, y, w, h, 5)
    tag = "LEAD - KUNAR SCHOOL BLAST"
    sheet.box(x + 16, y + 16, text_len(tag, 3) + 20, 34, CRIMSON)
    write(sheet, x + 26, y + 23, tag, 3, WHITE)


def band_ukraine(sheet, x, y, w, h):
    sheet.vshade(x, y, w, h, (10, 14, 30), (40, 50, 76))
    mottle(sheet, x, y, w, h, 30, 3, 10)
    for i in range(46):
        sx = x + (i * 173 + i * i * 7) % w
        sy = y + (i * 97) % 30
        sheet.box(sx, sy, 2, 2, (168, 178, 198))
    sheet.disc(x + w - 52, y + 18, 13, (208, 188, 158))
    for bx, bw, bh, tone in ((70, 46, 30, (22, 24, 34)),
                             (130, 34, 40, (27, 30, 41)),
                             (330, 52, 26, (22, 24, 34)),
                             (398, 38, 36, (27, 30, 41))):
        windows(sheet, x + bx, y + h, bw, bh, tone)
    # Anti-aircraft bursts and tracers, right of the label.
    sheet.halo(x + 300, y + 20, 24, EMBER, 0.5)
    sheet.disc(x + 300, y + 20, 9, FLAME)
    sheet.halo(x + 410, y + 14, 18, EMBER, 0.5)
    sheet.disc(x + 410, y + 14, 7, FLAME)
    tracer(sheet, x + 240, y + h - 4, x + 300, y + 20, 16)
    tracer(sheet, x + 440, y + h - 4, x + 410, y + 14, 12)
    quadcopter(sheet, x + 360, y + 42, 44, 7, 28, 13)
    quadcopter(sheet, x + 210, y + 30, 30, 5, 18, 9)
    speckle(sheet, x, y, w, h, 4)


def band_taiwan(sheet, x, y, w, h):
    sheet.vshade(x, y, w, h, (24, 52, 96), (120, 158, 200))
    mottle(sheet, x, y, w, h, 30, 3, 10)
    jet(sheet, x + 260, y + 14, 1, (40, 44, 56))
    jet(sheet, x + 380, y + 24, 1, (52, 56, 68))
    jet(sheet, x + 440, y + 12, 1, (40, 44, 56))
    # Polling-station floor.
    sheet.box(x, y + 44, w, 20, LEAF)
    mottle(sheet, x, y + 44, w, 20, 18, 2, 7)
    # One large ballot box, a paper sliding into its slot.
    sheet.box(x + 200, y + 18, 96, 46, CRIMSON)
    sheet.frame(x + 200, y + 18, 96, 46, INK, 2)
    sheet.box(x + 232, y + 18, 32, 6, INK)
    sheet.box(x + 238, y + 6, 20, 12, WHITE)
    sheet.seg(x + 248, y + 6, x + 248, y + 18, INK, 2)
    # Ballot papers scattered on the floor.
    sheet.box(x + 120, y + 48, 26, 12, WHITE)
    sheet.box(x + 330, y + 50, 26, 12, WHITE)
    sheet.box(x + 400, y + 46, 22, 10, (232, 228, 216))
    speckle(sheet, x, y, w, h, 4)


# ------------------------------------------------------------- page pieces
def panel(sheet, x, y, w, h, tag, scene, line1, line2, foot):
    sheet.box(x, y, w, h, WHITE)
    scene(sheet, x + 2, y + 2, w - 4, 64)
    chip = text_len(tag, 3) + 18
    sheet.box(x + 12, y + 12, chip, 32, INK)
    write(sheet, x + 21, y + 18, tag, 3, WHITE)
    sheet.frame(x, y, w, h, INK, 2)
    write(sheet, x + 16, y + 76, line1, 4, INK)
    write(sheet, x + 16, y + 106, line2, 4, INK)
    write(sheet, x + 16, y + 140, foot, 3, CAPTION)


def strip(sheet, x, y, w, accent, line1, line2):
    sheet.box(x, y, w, 72, WHITE)
    sheet.frame(x, y, w, 72, INK, 2)
    sheet.box(x, y, 14, 72, accent)
    write(sheet, x + 28, y + 8, line1, 3, INK)
    write(sheet, x + 28, y + 40, line2, 3, INK)


def compose(sheet):
    sheet.box(0, 0, PAGE_W, PAGE_H, PAPER)
    sheet.box(0, 0, PAGE_W, 84, NAVY)
    write_mid(sheet, 0, 22, PAGE_W, "THE WORLD TODAY", 5, WHITE)
    sheet.box(0, 84, PAGE_W, 6, AMBER)
    sheet.box(0, 90, PAGE_W, 66, CRIMSON)
    write_mid(sheet, 0, 106, PAGE_W, "SATURDAY 28 NOVEMBER 2026", 5, WHITE)
    # Lead scene: the Kunar school blast at dusk.
    hero_kunar(sheet, 24, 172, 976, 352)
    sheet.frame(24, 172, 976, 352, INK, 3)
    write(sheet, 24, 540, "BLAST BY A SCHOOL", 6, INK)
    write(sheet, 24, 592, "SEVEN STUDENTS DIE", 5, CRIMSON)
    write(sheet, 24, 638, "KUNAR, AFGHANISTAN - ABOUT 99 INJURED", 3, CAPTION)
    sheet.box(24, 672, 976, 4, INK)
    # Two mid stories with their own scene bands.
    panel(sheet, 24, 690, 476, 176, "UKRAINE", band_ukraine,
          "DRONE SWARM", "1,246 DOWNED", "KYIV WANTS SEA TRUCE")
    panel(sheet, 524, 690, 476, 176, "TAIWAN", band_taiwan,
          "TAIWAN VOTES", "AS JETS FLY BY", "33 JETS, 8 SHIPS NEAR")
    # Three more stories in a ticker row.
    strip(sheet, 24, 878, 312, AMBER, "HOUTHI MISSILE", "SHOT DOWN")
    strip(sheet, 356, 878, 312, NAVY, "LABOR LOSES", "12 YEARS, OVER")
    strip(sheet, 688, 878, 312, TEAL, "CULT LEADER", "VERDICT: GUILTY")
    sheet.box(0, 966, PAGE_W, 58, INK)
    write_mid(sheet, 0, 984, PAGE_W,
              "28 NOVEMBER 2026 - THE WORLD IN ONE IMAGE", 3, WHITE)


# ------------------------------------------------------------------- PNG
def _chunk(tag, payload):
    out = struct.pack(">I", len(payload)) + tag + payload
    out += struct.pack(">I", crc32(tag + payload) & 0xFFFFFFFF)
    return out


def png_bytes(sheet):
    """Encode the sheet as a PNG, using the Up filter on every row."""
    raw = bytearray()
    prev = bytes(sheet.w * 3)
    for yy in range(sheet.h):
        row = bytes(sheet.buf[yy * sheet.w * 3:(yy + 1) * sheet.w * 3])
        raw.append(2)
        raw.extend(bytes((b - p) & 0xFF for b, p in zip(row, prev)))
        prev = row
    ihdr = struct.pack(">IIBBBBB", sheet.w, sheet.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    sheet = Sheet(PAGE_W, PAGE_H, PAPER)
    compose(sheet)
    data = png_bytes(sheet)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({PAGE_W}x{PAGE_H}, {len(data)} bytes)")


if __name__ == "__main__":
    main()
