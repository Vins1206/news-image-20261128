#!/usr/bin/env python3
"""news-image-20261128: Saturday 28 November 2026.

Pure Python 3.13 standard library only. No network, no randomness, no clock:
the same bytes are written on every run. Draws a 1024x1024 poster with a
pure-stdlib PNG encoder (zlib + struct + binascii, per-row filter choice), a
5x7 bitmap font, and a procedural texture renderer: integer-hash value
noise and fBm give the dusk sky haze, fractal smoke plumes, mountain
ridges, textured ground, tracer fire and film grain, so the scenes carry
the density of a picture rather than flat shapes. Writes the PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Design: one big textured lead scene (the Kunar school blast at dusk, with
mountains, the school, a blast with sparks and a fractal smoke plume, and
a rescue van), two mid stories with their own textured scene bands
(Ukraine drone war at night, Taiwan voting under Chinese jets), and a
ticker row for three more stories. No text below scale 3.
Stories (as reported on 28 November 2026, verified against live sources):
  1. Kunar, Afghanistan: blast at a depot beside a school in Asadabad
     kills 7 students, about 99 hurt.
  2. Ukraine: Russia says it shot down 1,246 Ukrainian drones overnight,
     a record claim; Kyiv offers a Black Sea ceasefire.
  3. Riyadh: Saudi defences intercept a Houthi cruise missile over Riyadh.
  4. Taiwan: local elections in 22 cities and counties, plus a nuclear
     referendum, as China sends 33 warplanes and 8 warships nearby.
  5. Victoria, Australia: Labor loses after 12 years; Jess Wilson to
     become the first popularly elected female premier.
  6. Kenya: doomsday cult leader Paul Mackenzie guilty over 123 deaths.
"""

import binascii
import math
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (247, 243, 232)
INK = (20, 20, 20)
RED = (176, 30, 36)
NAVY = (27, 42, 74)
TEAL = (14, 107, 107)
GOLD = (200, 155, 46)
LIGHT = (255, 255, 255)
DRONE_TOP = (58, 62, 76)
DRONE_BODY = (36, 38, 50)
ROTOR = (105, 115, 130)
DISH = (140, 150, 165)
ORANGE = (232, 119, 34)
BLAST_YELLOW = (245, 197, 66)
CAPTION = (60, 58, 52)
DUSK_TOP = (16, 20, 44)
DUSK_MID = (74, 52, 74)
DUSK_LOW = (198, 110, 58)
MOUNT_FAR = (52, 48, 74)
MOUNT_NEAR = (34, 32, 52)
SCHOOL = (232, 222, 196)
SCHOOL_ROOF = (46, 92, 68)

# ---------------------------------------------------------------- 5x7 font
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
}

# ---------------------------------------------------------------- canvas
px = bytearray(PAPER * (W * H))


def clamp(v):
    return 0 if v < 0 else (255 if v > 255 else v)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = color


def get_px(x, y):
    i = (y * W + x) * 3
    return px[i], px[i + 1], px[i + 2]


def blend_px(x, y, color, num, den):
    if 0 <= x < W and 0 <= y < H and num > 0:
        o = get_px(x, y)
        set_px(x, y, tuple((color[c] * num + o[c] * (den - num)) // den
                           for c in range(3)))


def blend_f(x, y, color, a):
    if a > 0.01:
        blend_px(x, y, color, int(a * 255), 255)


def lerp(c1, c2, t_num, t_den):
    return tuple((c1[c] * (t_den - t_num) + c2[c] * t_num) // t_den
                 for c in range(3))


def lerp_f(c1, c2, t):
    return tuple(clamp(int(c1[c] + (c2[c] - c1[c]) * t)) for c in range(3))


def fill_rect(x, y, w, h, color):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            px[i], px[i + 1], px[i + 2] = color


def vgrad(x, y, w, h, c_top, c_bot):
    for row in range(h):
        fill_rect(x, y + row, w, 1, lerp(c_top, c_bot, row, max(1, h - 1)))


def rect_border(x, y, w, h, color, t=2):
    fill_rect(x, y, w, t, color)
    fill_rect(x, y + h - t, w, t, color)
    fill_rect(x, y, t, h, color)
    fill_rect(x + w - t, y, t, h, color)


def line(x0, y0, x1, y1, color, t=1):
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    while True:
        for a in range(t):
            for b in range(t):
                set_px(x0 + a, y0 + b, color)
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def line_blend(x0, y0, x1, y1, color, t, num, den):
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    while True:
        for a in range(t):
            for b in range(t):
                blend_px(x0 + a, y0 + b, color, num, den)
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def filled_circle(cx, cy, r, color):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                set_px(xx, yy, color)


def soft_circle(cx, cy, r, color):
    for yy in range(cy - r - 1, cy + r + 2):
        for xx in range(cx - r - 1, cx + r + 2):
            d2 = (xx - cx) ** 2 + (yy - cy) ** 2
            if d2 <= (r - 1) ** 2:
                set_px(xx, yy, color)
            elif d2 <= (r + 1) ** 2:
                blend_px(xx, yy, color, 1, 2)


def glow(cx, cy, r, color, num, den):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            d2 = (xx - cx) ** 2 + (yy - cy) ** 2
            if d2 < r * r:
                d = int(d2 ** 0.5)
                a = num * (r - d) // r
                if a > 0:
                    blend_px(xx, yy, color, a, den)


# ---------------------------------------------------------------- noise
def hash2(x, y):
    n = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) & 0xFFFFFFFF
    n = (n * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 16)) & 0xFFFFFFFF
    return n & 255


def vnoise(x, y, cell):
    gx, gy = x // cell, y // cell
    fx = (x - gx * cell) / cell
    fy = (y - gy * cell) / cell
    ux = fx * fx * (3 - 2 * fx)
    uy = fy * fy * (3 - 2 * fy)
    a = hash2(gx, gy)
    b = hash2(gx + 1, gy)
    c = hash2(gx, gy + 1)
    d = hash2(gx + 1, gy + 1)
    top = a + (b - a) * ux
    bot = c + (d - c) * ux
    return (top + (bot - top) * uy) / 255.0


def fbm(x, y, cell, octaves):
    total, amp, norm, c = 0.0, 0.5, 0.0, cell
    for _ in range(octaves):
        total += amp * vnoise(x, y, c)
        norm += amp
        amp *= 0.5
        c = max(2, c // 2)
    return total / norm


def grain(x, y, w, h, amt):
    span = 2 * amt + 1
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            d = hash2(xx, yy) % span - amt
            if d:
                o = get_px(xx, yy)
                set_px(xx, yy, (clamp(o[0] + d), clamp(o[1] + d),
                                clamp(o[2] + d)))


def shade_noise(x, y, w, h, cell, octaves, amt):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            d = int((fbm(xx, yy, cell, octaves) - 0.5) * 2 * amt)
            if d:
                o = get_px(xx, yy)
                set_px(xx, yy, (clamp(o[0] + d), clamp(o[1] + d),
                                clamp(o[2] + d)))


def plume(bx, by, height, r0, drift, c_dark, c_light, seed, clip, grow=1.7):
    """Fractal smoke column rising from (bx, by), bending +x as it climbs.
    clip = (x0, y0, x1, y1): nothing is drawn outside that rectangle."""
    cx0, cy0, cx1, cy1 = clip
    top = by - height
    for yy in range(max(cy0, top - int(r0 * 3)), min(cy1, by + 6)):
        t = (by - yy) / height
        if t < 0:
            t = 0.0
        spine = bx + drift * t * t
        r = r0 * (1 + grow * t)
        x_lo = max(cx0, int(spine - r - 3))
        x_hi = min(cx1, int(spine + r + 4))
        for xx in range(x_lo, x_hi):
            d = abs(xx - spine)
            if d < r + 3:
                n = fbm(xx + seed, yy + seed, 26, 3)
                edge = 1.0 if d < r - 7 else max(0.0, (r + 3 - d) / 10)
                a = edge * (0.45 + 0.55 * n) * 0.85
                if a > 0.04:
                    blend_f(xx, yy, lerp_f(c_dark, c_light, n), a)


# ---------------------------------------------------------------- text
def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, color):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale,
                              scale, scale, color)
        cx += 6 * scale
    return cx


def draw_centered(x, y, w, s, scale, color):
    tw = text_width(s, scale)
    draw_text(x + max(0, (w - tw) // 2), y, s, scale, color)


# ---------------------------------------------------------------- hero art
def building(bx, base, bw, bh, tone):
    fill_rect(bx, base - bh, bw, bh, tone)
    for wy in range(base - bh + 8, base - 9, 13):
        for wx in range(bx + 6, bx + bw - 8, 11):
            hsh = hash2(wx, wy)
            if hsh % 5 < 2:
                v = 150 + hsh % 80
                fill_rect(wx, wy, 5, 7, (v, v * 3 // 4, 58))
            elif hsh % 13 == 0:
                fill_rect(wx, wy, 5, 7, (116, 146, 186))


def draw_blast(cx, cy):
    for dx, dy in ((-70, -34), (70, -34), (-84, 4), (84, 4), (-44, -64),
                   (44, -64), (0, -80), (-58, 36), (58, 36)):
        line(cx, cy, cx + dx, cy + dy, ORANGE, 6)
    filled_circle(cx, cy, 56, RED)
    filled_circle(cx, cy, 42, ORANGE)
    filled_circle(cx, cy, 27, BLAST_YELLOW)
    filled_circle(cx, cy, 13, LIGHT)


def sparks(cx, cy, count, max_r):
    for i in range(count):
        ang = hash2(i, 7) * 6.28318 / 255.0
        rr = (hash2(i, 13) / 255.0) ** 0.5 * max_r
        sx = int(cx + rr * math.cos(ang))
        sy = int(cy + rr * math.sin(ang) * 0.72)
        pick = hash2(i, 29) % 3
        col = (LIGHT, BLAST_YELLOW, ORANGE)[pick]
        fill_rect(sx, sy, 2, 2, col)


def tracer(x0, y0, x1, y1, lift):
    mx, my = (x0 + x1) // 2, (y0 + y1) // 2 - lift
    for i in range(44):
        if i % 2:
            continue
        t = i / 43
        bx = int((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1)
        by = int((1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1)
        fill_rect(bx, by, 3, 3, (255, 224, 160))


def ridge(x, y_top, y_base, w, peaks, color, seed):
    """A jagged mountain ridge: peaks is a list of (dx, height)."""
    pts = [(x, y_base)]
    for dx, ht in peaks:
        pts.append((x + dx, y_base - ht))
    pts.append((x + w, y_base))
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        steps = max(1, abs(x1 - x0))
        for s in range(steps + 1):
            xx = x0 + (x1 - x0) * s // steps
            yy = y0 + (y1 - y0) * s // steps
            yy += int((fbm(xx + seed, yy, 34, 3) - 0.5) * 14)
            for yfill in range(yy, y_base):
                set_px(xx, yfill, color)
    # no snow caps: the earlier white blobs read as artefacts at 300px


def draw_drone(cx, cy, body_w, rotor_r, arm_dx, arm_dy):
    for rx, ry in ((cx - arm_dx, cy - arm_dy), (cx + arm_dx, cy - arm_dy),
                   (cx - arm_dx, cy + arm_dy), (cx + arm_dx, cy + arm_dy)):
        line(cx, cy, rx, ry, DRONE_BODY, 10)
        soft_circle(rx, ry, rotor_r, ROTOR)
        filled_circle(rx, ry, rotor_r * 2 // 3, DRONE_BODY)
        filled_circle(rx, ry, rotor_r // 4, DISH)
    bh = body_w // 5
    fill_rect(cx - body_w // 2, cy - bh // 2, body_w, bh // 2, DRONE_TOP)
    fill_rect(cx - body_w // 2, cy, body_w, bh // 2, DRONE_BODY)
    rect_border(cx - body_w // 2, cy - bh // 2, body_w, bh, DISH, 2)
    filled_circle(cx - body_w // 3, cy, 6, RED)
    filled_circle(cx + body_w // 3, cy, 6, (52, 168, 92))


def draw_jet(cx, cy, scale, color):
    # simple fighter silhouette, nose to the right
    pts = [(cx - 34 * scale, cy), (cx - 8 * scale, cy - 4 * scale),
           (cx + 30 * scale, cy), (cx - 8 * scale, cy + 4 * scale)]
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], color, 3)
    line(cx - 6 * scale, cy - 12 * scale, cx + 2 * scale, cy, color, 3)
    line(cx - 6 * scale, cy + 12 * scale, cx + 2 * scale, cy, color, 3)
    filled_circle(cx + 28 * scale, cy, 3, ORANGE)


def draw_hero(x, y, w, h):
    ground = y + h - 64
    # dusk sky: indigo at top, burnt orange at the horizon
    for row in range(ground - y):
        t = row / max(1, ground - y - 1)
        if t < 0.55:
            col = lerp(DUSK_TOP, DUSK_MID, int(t / 0.55 * 100), 100)
        else:
            col = lerp(DUSK_MID, DUSK_LOW, int((t - 0.55) / 0.45 * 100), 100)
        fill_rect(x, y + row, w, 1, col)
    shade_noise(x, y, w, ground - y, 72, 4, 13)
    # early stars in the upper sky
    for i in range(90):
        sx = x + (i * 173 + i * i * 7) % w
        sy = y + (i * 97 + i * 31) % 90
        fill_rect(sx, sy, 2, 2, (168, 178, 198))
    # low sun sinking behind the far ridge, clear of the ridge line
    glow(x + 108, ground - 132, 58, (240, 170, 90), 70, 255)
    filled_circle(x + 108, ground - 132, 22, (244, 196, 110))
    # far and near mountain ridges
    ridge(x, y, ground, w,
          [(90, 92), (210, 138), (330, 104), (470, 150), (600, 118),
           (730, 142), (860, 100), (950, 126)], MOUNT_FAR, 11)
    ridge(x, y, ground, w,
          [(60, 52), (180, 78), (320, 58), (480, 84), (640, 62),
           (790, 80), (920, 56)], MOUNT_NEAR, 23)
    shade_noise(x, ground - 150, w, 150, 40, 3, 8)
    # ground: dusty valley floor, textured
    vgrad(x, ground, w, h - (ground - y), (96, 74, 56), (52, 40, 34))
    shade_noise(x, ground, w, h - (ground - y), 22, 3, 10)
    for i in range(160):
        sx = x + (i * 211 + i * i * 13) % w
        sy = ground + 6 + (i * 67) % (h - (ground - y) - 10)
        fill_rect(sx, sy, 3, 2, (120, 98, 74))
    # the school: cream walls, green roof, lit windows, flagpole
    sx0, sy0 = x + 120, ground - 96
    fill_rect(sx0, sy0, 300, 96, SCHOOL)
    fill_rect(sx0 - 8, sy0 - 12, 316, 14, SCHOOL_ROOF)
    fill_rect(sx0, sy0 + 52, 300, 4, (180, 168, 140))
    for wx in range(sx0 + 18, sx0 + 280, 44):
        fill_rect(wx, sy0 + 18, 24, 26, (52, 58, 74))
        fill_rect(wx + 2, sy0 + 20, 20, 22, (250, 214, 130))
    fill_rect(sx0 + 132, sy0 + 58, 36, 38, (52, 58, 74))
    line(sx0 + 290, sy0 - 12, sx0 + 290, sy0 - 58, INK, 3)
    fill_rect(sx0 + 290, sy0 - 58, 26, 16, RED)
    # a second, smaller block behind the school
    fill_rect(x + 452, ground - 62, 120, 62, (206, 192, 164))
    fill_rect(x + 444, ground - 72, 136, 10, SCHOOL_ROOF)
    # blast at the depot beside the school: glow, core, sparks, smoke
    bx, by = x + 700, ground - 30
    glow(bx, by, 150, ORANGE, 95, 255)
    draw_blast(bx, by)
    sparks(bx, by, 300, 140)
    plume(bx - 6, by - 48, 150, 28, 52, (34, 32, 40), (96, 92, 100), 41,
          (x, y, x + w, ground + 10), grow=1.2)
    glow(bx, by - 44, 56, ORANGE, 80, 255)
    # dust kicked up along the ground from the blast
    for i in range(70):
        dx = (hash2(i, 51) % 220) - 40
        dy = hash2(i, 53) % 18
        blend_f(bx + dx, ground - 4 - dy, (150, 128, 100),
                0.25 + (hash2(i, 59) % 40) / 100.0)
    # rescue van with flashing lights, parked by the school
    vx, vy = x + 96, ground - 34
    fill_rect(vx, vy, 92, 34, LIGHT)
    fill_rect(vx + 66, vy - 14, 26, 14, LIGHT)
    fill_rect(vx + 8, vy + 6, 22, 12, (52, 58, 74))
    fill_rect(vx + 38, vy + 6, 20, 12, RED)
    filled_circle(vx + 20, vy + 34, 8, INK)
    filled_circle(vx + 70, vy + 34, 8, INK)
    # small solid roof lights, not a glow smear over the van
    filled_circle(vx + 40, vy - 4, 4, RED)
    filled_circle(vx + 54, vy - 4, 4, (80, 140, 255))
    # film grain over the scene only; the tag and text stay crisp
    grain(x, y, w, h, 5)
    tag = "LEAD STORY - KUNAR, AFGHANISTAN"
    fill_rect(x + 16, y + 16, text_width(tag, 3) + 20, 34, RED)
    draw_text(x + 26, y + 23, tag, 3, LIGHT)


# ---------------------------------------------------------------- band art
def ukraine_band(x, y, w, h):
    vgrad(x, y, w, h, (10, 14, 30), (40, 50, 76))
    shade_noise(x, y, w, h, 30, 3, 10)
    for i in range(46):
        sx = x + (i * 173 + i * i * 7) % w
        sy = y + (i * 97) % 30
        fill_rect(sx, sy, 2, 2, (168, 178, 198))
    soft_circle(x + w - 52, y + 18, 13, (208, 188, 158))
    for bx, bw, bh, tone in ((70, 46, 30, (22, 24, 34)),
                             (130, 34, 40, (27, 30, 41)),
                             (330, 52, 26, (22, 24, 34)),
                             (398, 38, 36, (27, 30, 41))):
        building(x + bx, y + h, bw, bh, tone)
    # anti-aircraft bursts and tracers, kept right of the label chip
    glow(x + 300, y + 20, 24, ORANGE, 90, 255)
    filled_circle(x + 300, y + 20, 9, BLAST_YELLOW)
    glow(x + 410, y + 14, 18, ORANGE, 90, 255)
    filled_circle(x + 410, y + 14, 7, BLAST_YELLOW)
    tracer(x + 240, y + h - 4, x + 300, y + 20, 16)
    tracer(x + 440, y + h - 4, x + 410, y + 14, 12)
    # drones overhead, small and clear of the label chip
    draw_drone(x + 360, y + 42, 44, 7, 28, 13)
    draw_drone(x + 210, y + 30, 30, 5, 18, 9)
    grain(x, y, w, h, 4)


def taiwan_band(x, y, w, h):
    vgrad(x, y, w, h, (24, 52, 96), (120, 158, 200))
    shade_noise(x, y, w, h, 30, 3, 10)
    # jets crossing the sky, clear of the label chip
    draw_jet(x + 260, y + 14, 1, (40, 44, 56))
    draw_jet(x + 380, y + 24, 1, (52, 56, 68))
    draw_jet(x + 440, y + 12, 1, (40, 44, 56))
    # polling station floor
    fill_rect(x, y + 44, w, 20, (46, 92, 68))
    shade_noise(x, y + 44, w, 20, 18, 2, 7)
    # one large ballot box, with a ballot paper going into its slot
    fill_rect(x + 200, y + 18, 96, 46, RED)
    rect_border(x + 200, y + 18, 96, 46, INK, 2)
    fill_rect(x + 232, y + 18, 32, 6, INK)
    fill_rect(x + 238, y + 6, 20, 12, LIGHT)
    line(x + 248, y + 6, x + 248, y + 18, INK, 2)
    # scattered ballot papers on the floor
    fill_rect(x + 120, y + 48, 26, 12, LIGHT)
    fill_rect(x + 330, y + 50, 26, 12, LIGHT)
    fill_rect(x + 400, y + 46, 22, 10, (232, 228, 216))
    grain(x, y, w, h, 4)


# ---------------------------------------------------------------- panels
def story_panel(x, y, w, h, label, band_fn, head1, head2, cap):
    fill_rect(x, y, w, h, LIGHT)
    band_fn(x + 2, y + 2, w - 4, 64)
    chip_w = text_width(label, 3) + 18
    fill_rect(x + 12, y + 12, chip_w, 32, INK)
    draw_text(x + 21, y + 18, label, 3, LIGHT)
    rect_border(x, y, w, h, INK, 2)
    draw_text(x + 16, y + 76, head1, 4, INK)
    draw_text(x + 16, y + 106, head2, 4, INK)
    draw_text(x + 16, y + 140, cap, 3, CAPTION)


def ticker(x, y, w, accent, line1, line2):
    fill_rect(x, y, w, 72, LIGHT)
    rect_border(x, y, w, 72, INK, 2)
    fill_rect(x, y, 14, 72, accent)
    draw_text(x + 28, y + 8, line1, 3, INK)
    draw_text(x + 28, y + 40, line2, 3, INK)


# ---------------------------------------------------------------- page
def build():
    fill_rect(0, 0, W, H, PAPER)
    fill_rect(0, 0, W, 86, NAVY)
    draw_centered(0, 24, W, "THE WORLD TODAY", 5, LIGHT)
    fill_rect(0, 86, W, 6, GOLD)
    fill_rect(0, 92, W, 66, RED)
    draw_centered(0, 108, W, "SATURDAY 28 NOVEMBER 2026", 5, LIGHT)
    # hero: blast beside a school in Kunar at dusk, textured
    draw_hero(24, 174, 976, 360)
    rect_border(24, 174, 976, 360, INK, 3)
    # hero headline
    draw_text(24, 550, "BLAST BESIDE SCHOOL", 6, INK)
    draw_text(24, 602, "7 STUDENTS KILLED", 5, RED)
    draw_text(24, 648, "KUNAR, AFGHANISTAN - ABOUT 99 HURT",
              3, CAPTION)
    fill_rect(24, 682, 976, 4, INK)
    # two mid stories, each with its own textured scene band
    story_panel(24, 698, 476, 170, "UKRAINE", ukraine_band,
                "1,246 DRONES", "CLAIMED DOWNED",
                "RUSSIA SAYS - SEA TRUCE")
    story_panel(524, 698, 476, 170, "TAIWAN", taiwan_band,
                "TAIWAN VOTES", "UNDER CHINA JETS",
                "33 JETS, 8 SHIPS NEARBY")
    # ticker row: three more stories
    ticker(24, 878, 312, GOLD, "MISSILE DOWN", "OVER RIYADH")
    ticker(356, 878, 312, NAVY, "LABOR LOSES", "AFTER 12 YEARS")
    ticker(688, 878, 312, TEAL, "CULT LEADER", "GUILTY OVER 123")
    # footer
    fill_rect(0, 966, W, 58, INK)
    draw_centered(0, 984, W, "SATURDAY 28 NOVEMBER 2026 - SIX STORIES, ONE DAY",
                  3, LIGHT)


# ---------------------------------------------------------------- PNG
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def filter_row(row, prev):
    """Pick the cheapest of None/Sub/Up for this row by sampled score."""
    def score(data):
        return sum(b if b < 128 else 256 - b for b in data[::7])

    best_kind, best_data, best_score = 0, row, score(row)
    sub = bytearray(len(row))
    for i, b in enumerate(row):
        sub[i] = (b - (row[i - 3] if i >= 3 else 0)) & 0xFF
    s = score(sub)
    if s < best_score:
        best_kind, best_data, best_score = 1, bytes(sub), s
    up = bytes((b - prev[i]) & 0xFF for i, b in enumerate(row))
    if score(up) < best_score:
        best_kind, best_data = 2, up
    return best_kind, best_data


def write_png(path):
    raw = bytearray()
    prev = bytes(W * 3)
    for yy in range(H):
        row = bytes(px[yy * W * 3:(yy + 1) * W * 3])
        kind, data = filter_row(row, prev)
        raw.append(kind)
        raw.extend(data)
        prev = row
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    build()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    print(f"wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
