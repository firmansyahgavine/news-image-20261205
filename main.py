#!/usr/bin/env python3
"""THE WORLD TODAY -- front page for Saturday 5 December 2026.

A pure-stdlib Python 3 program that draws a newspaper front page
summing up the day's world news and writes it as a 1024x1024 PNG.

Layout: masthead, one lead story (Reko Diq hostage crisis), three
story panels (Sarov blast, Kyiv strikes, Bitcoin slide), and a red
ticker of further headlines. Everything is drawn by hand with
rectangles, lines, circles and a home-made 5x7 bitmap font. The page
is painted on a 2x supersampled canvas and averaged down, and the PNG
is encoded with stdlib zlib only. No network, no randomness, no clock:
two runs write byte-identical files.

Run:  python3 main.py
  (or MAKEFUN_OUTPUT_DIR=out python3 main.py)
Writes entry.png into $MAKEFUN_OUTPUT_DIR (default /output).
"""

import math
import os
import struct
import zlib
from binascii import crc32

# ---------------------------------------------------------------- canvas
W, H = 1024, 1024          # final size in pixels
SS = 2                     # supersample factor
CW, CH = W * SS, H * SS    # working canvas size

PAPER = (246, 241, 229)    # newsprint cream
INK = (25, 23, 19)         # near-black ink
RED = (163, 22, 33)        # headline red
DARKRED = (125, 20, 32)    # ticker band
BLUE = (29, 78, 137)       # steel blue
GOLD = (201, 162, 39)      # coin gold
GREY = (118, 110, 94)      # muted grey
SKY = (213, 227, 237)      # pale sky
SAND = (222, 200, 150)     # desert sand
GREEN = (46, 110, 64)      # deep green


class Canvas:
    """An RGB canvas kept as one flat bytearray."""

    def __init__(self, w, h, colour):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = colour
        self.px[0::3] = bytes([r]) * (w * h)
        self.px[1::3] = bytes([g]) * (w * h)
        self.px[2::3] = bytes([b]) * (w * h)

    def dot(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def rect(self, x0, y0, x1, y1, colour):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w - 1, x1)
        y1 = min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            n = (x1 - x0 + 1) * 3
            self.px[i:i + n] = bytes(colour) * (x1 - x0 + 1)

    def hline(self, x0, x1, y, colour):
        self.rect(x0, y, x1, y, colour)

    def vline(self, x, y0, y1, colour):
        self.rect(x, y0, x, y1, colour)

    def line(self, x0, y0, x1, y1, colour):
        """Bresenham line, any slope."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.dot(x0, y0, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, colour):
        """Midpoint circle outline."""
        x, y, d = 0, r, 1 - r
        while x <= y:
            for px, py in ((cx + x, cy + y), (cx - x, cy + y),
                           (cx + x, cy - y), (cx - x, cy - y),
                           (cx + y, cy + x), (cx - y, cy + x),
                           (cx + y, cy - x), (cx - y, cy - x)):
                self.dot(px, py, colour)
            x += 1
            if d < 0:
                d += 2 * x + 1
            else:
                y -= 1
                d += 2 * (x - y) + 1

    def disc(self, cx, cy, r, colour):
        """Filled circle."""
        for y in range(cy - r, cy + r + 1):
            half = int(math.sqrt(max(0, r * r - (y - cy) ** 2)))
            self.hline(cx - half, cx + half, y, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        steps = 64
        pts = []
        for i in range(steps + 1):
            a = 2.0 * math.pi * i / steps
            pts.append((cx + int(rx * math.cos(a)),
                        cy + int(ry * math.sin(a))))
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            self.line(ax, ay, bx, by, colour)

    def triangle(self, ax, ay, bx, by, cx, cy, colour):
        """Filled triangle, scanline fill."""
        pts = sorted(((ax, ay), (bx, by), (cx, cy)), key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        for y in range(y0, y2 + 1):
            xa = x0 + (x2 - x0) * (y - y0) / (y2 - y0) if y2 != y0 else x0
            if y < y1:
                xb = x0 + (x1 - x0) * (y - y0) / (y1 - y0) if y1 != y0 else x0
            else:
                xb = x1 + (x2 - x1) * (y - y1) / (y2 - y1) if y2 != y1 else x1
            lo, hi = sorted((int(round(xa)), int(round(xb))))
            self.hline(lo, hi, y, colour)


# ------------------------------------------------------------------- font
# Home-made 5x7 bitmap font. '1' is ink, '0' is blank. Only the glyphs
# the page needs: capitals, digits and common punctuation.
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
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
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
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '\u2022': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
    '\u00b7': ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
}

CHAR_W, CHAR_H, CHAR_GAP = 5, 7, 1


def text_width(text, scale):
    """Width in canvas pixels of text drawn at this scale."""
    if not text:
        return 0
    return len(text) * (CHAR_W + CHAR_GAP) * scale - CHAR_GAP * scale


def draw_text(cv, x, y, text, scale, colour):
    """Draw text left-aligned at (x, y); returns the width drawn."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[' '])
        for row in range(CHAR_H):
            bits = glyph[row]
            for col in range(CHAR_W):
                if bits[col] == '1':
                    cv.rect(cx + col * scale, y + row * scale,
                            cx + (col + 1) * scale - 1,
                            y + (row + 1) * scale - 1, colour)
        cx += (CHAR_W + CHAR_GAP) * scale
    return cx - x - CHAR_GAP * scale


def draw_centred(cv, cx, y, text, scale, colour):
    draw_text(cv, cx - text_width(text, scale) // 2, y, text, scale, colour)


def wrap_text(text, max_w, scale):
    """Greedy word wrap; returns a list of lines fitting max_w pixels."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word) if cur else word
        if text_width(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ------------------------------------------------------------------ icons
# Every picture on the page is drawn from the same few primitives, so
# the whole front page stays deterministic and self-contained.

def rule(cv, x0, x1, y, colour=INK, thick=1):
    for t in range(thick):
        cv.hline(x0, x1, y + t, colour)


def draw_lead_scene(cv, x0, y0, x1, y1):
    """Mine camp in the desert hills: headframe, tents, fence, sun.

    All coordinates here are canvas pixels; the box is 108 final px
    tall, so the ground sits 40 final px from the bottom and nothing
    rises above the box top.
    """
    gy = y1 - 80                                   # ground line
    cv.rect(x0, y0, x1, y1, SKY)
    cv.disc(x1 - 150, y0 + 50, 24, (240, 214, 130))  # low sun
    cv.circle(x1 - 150, y0 + 50, 24, GOLD)
    # far hills
    cv.triangle(x0, gy, x0 + 520, y0 + 70, x0 + 1040, gy,
                (196, 178, 138))
    cv.triangle(x0 + 840, gy, x0 + 1400, y0 + 110, x0 + 1904, gy,
                (178, 158, 118))
    # ground
    cv.rect(x0, gy, x1, y1, SAND)
    cv.rect(x0, gy, x1, gy + 4, (190, 164, 112))
    # mine headframe (tower with wheel) on the left
    bx = x0 + 200
    cv.line(bx, gy, bx + 90, gy - 120, INK)
    cv.line(bx + 2, gy, bx + 92, gy - 120, INK)
    cv.line(bx + 200, gy, bx + 110, gy - 120, INK)
    cv.line(bx + 202, gy, bx + 112, gy - 120, INK)
    cv.line(bx + 20, gy - 50, bx + 180, gy - 50, INK)
    cv.line(bx + 45, gy - 90, bx + 155, gy - 90, INK)
    cv.line(bx + 90, gy - 120, bx + 110, gy - 120, INK)
    cv.circle(bx + 100, gy - 136, 16, INK)
    cv.circle(bx + 100, gy - 136, 7, INK)
    cv.line(bx + 100, gy - 136, bx + 300, gy - 70, INK)  # cable
    # conveyor line running right, behind the tents
    cv.line(bx + 300, gy - 70, x1 - 460, gy - 30, INK)
    cv.line(bx + 300, gy - 58, x1 - 460, gy - 18, INK)
    for tx in range(bx + 340, x1 - 460, 88):
        cv.line(tx, gy - 68, tx, gy - 46, INK)
    # tents on the right
    for tx, tw, th in ((x1 - 1000, 260, 60), (x1 - 680, 210, 50),
                       (x1 - 400, 300, 66)):
        cv.triangle(tx, gy, tx + tw // 2, gy - th, tx + tw, gy,
                    (236, 228, 205))
        cv.line(tx, gy, tx + tw // 2, gy - th, INK)
        cv.line(tx + tw, gy, tx + tw // 2, gy - th, INK)
        cv.rect(tx + tw // 2 - 14, gy - 44, tx + tw // 2 + 14, gy, INK)
    # fence across the front
    fy = y1 - 16
    for fx in range(x0 + 40, x1, 128):
        cv.vline(fx, fy - 60, fy + 8, INK)
    cv.hline(x0, x1, fy - 56, INK)
    cv.hline(x0, x1, fy - 24, INK)
    cv.rect(x0, y0, x1, y0 + 3, INK)
    cv.rect(x0, y1 - 3, x1, y1, INK)
    cv.rect(x0, y0, x0 + 3, y1, INK)
    cv.rect(x1 - 3, y0, x1, y1, INK)


def draw_atom_icon(cv, x0, y0, x1, y1):
    """Atom over a warning triangle: the Sarov research centre."""
    cv.rect(x0, y0, x1, y1, (232, 236, 240))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2 - 6
    cv.ellipse(cx, cy, 104, 40, BLUE)
    cv.ellipse(cx, cy, 105, 41, BLUE)         # bold the ring
    # second orbit, tilted the other way, drawn as a sheared ellipse
    steps = 64
    pts = []
    for i in range(steps + 1):
        a = 2.0 * math.pi * i / steps
        ex = int(104 * math.cos(a))
        ey = int(40 * math.sin(a))
        pts.append((cx + (ex + ey) // 2, cy + (ey - ex // 3)))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, BLUE)
    cv.disc(cx, cy, 18, RED)
    cv.circle(cx, cy, 18, INK)
    cv.disc(cx + 88, cy - 20, 8, GOLD)
    cv.disc(cx - 70, cy + 34, 8, GOLD)
    # warning triangle, bottom right
    tx, ty = x1 - 84, y1 - 70
    cv.triangle(tx, ty + 56, tx + 36, ty, tx + 72, ty + 56, GOLD)
    cv.line(tx, ty + 56, tx + 36, ty, INK)
    cv.line(tx + 72, ty + 56, tx + 36, ty, INK)
    cv.line(tx, ty + 56, tx + 72, ty + 56, INK)
    cv.vline(tx + 36, ty + 18, ty + 38, INK)
    cv.dot(tx + 36, ty + 46, INK)
    cv.dot(tx + 37, ty + 46, INK)
    cv.rect(x0, y0, x1, y0 + 3, INK)
    cv.rect(x0, y1 - 3, x1, y1, INK)
    cv.rect(x0, y0, x0 + 3, y1, INK)
    cv.rect(x1 - 3, y0, x1, y1, INK)


def draw_city_icon(cv, x0, y0, x1, y1):
    """Kyiv skyline: one tower broken, smoke, a small German flag."""
    cv.rect(x0, y0, x1, y1, (226, 232, 238))
    base = y1 - 8
    # back towers
    cv.rect(x0 + 30, y0 + 70, x0 + 110, base, (170, 178, 188))
    cv.rect(x0 + 250, y0 + 46, x0 + 320, base, (158, 166, 178))
    # broken tower in the middle: jagged top, leaning slab
    cv.rect(x0 + 140, y0 + 90, x0 + 220, base, (120, 96, 84))
    cv.triangle(x0 + 140, y0 + 92, x0 + 180, y0 + 58, x0 + 220, y0 + 92,
                (120, 96, 84))
    cv.line(x0 + 140, y0 + 92, x0 + 180, y0 + 58, INK)
    cv.line(x0 + 220, y0 + 92, x0 + 180, y0 + 58, INK)
    cv.line(x0 + 196, y0 + 60, x0 + 236, y0 + 30, INK)
    cv.line(x0 + 236, y0 + 30, x0 + 252, y0 + 52, INK)
    # windows
    for wx in range(x0 + 44, x0 + 104, 22):
        for wy in range(y0 + 86, base - 10, 26):
            cv.rect(wx, wy, wx + 9, wy + 12, (240, 238, 224))
    for wx in range(x0 + 152, x0 + 212, 22):
        for wy in range(y0 + 116, base - 10, 26):
            cv.rect(wx, wy, wx + 9, wy + 12, (240, 238, 224))
    # smoke curls from the broken tower
    cv.disc(x0 + 186, y0 + 34, 12, (150, 148, 142))
    cv.disc(x0 + 206, y0 + 16, 15, (168, 166, 160))
    cv.disc(x0 + 228, y0 + 2, 11, (186, 184, 178))
    # small German flag on a pole at the right
    fx, fy = x1 - 78, y0 + 40
    cv.vline(fx, fy, base, INK)
    cv.rect(fx + 2, fy, fx + 52, fy + 10, INK)
    cv.rect(fx + 2, fy + 11, fx + 52, fy + 21, RED)
    cv.rect(fx + 2, fy + 22, fx + 52, fy + 32, GOLD)
    cv.rect(x0, y0, x1, y0 + 3, INK)
    cv.rect(x0, y1 - 3, x1, y1, INK)
    cv.rect(x0, y0, x0 + 3, y1, INK)
    cv.rect(x1 - 3, y0, x1, y1, INK)


def draw_coin_icon(cv, x0, y0, x1, y1):
    """A gold coin with a B, and a falling market line."""
    cv.rect(x0, y0, x1, y1, (238, 232, 214))
    cx, cy = x0 + 190, (y0 + y1) // 2
    cv.disc(cx, cy, 100, GOLD)
    cv.circle(cx, cy, 100, INK)
    cv.circle(cx, cy, 84, (146, 110, 20))
    draw_text(cv, cx - 35, cy - 49, "B", 14, (122, 88, 10))
    # falling chart, right side
    pts = [(x0 + 350, y0 + 60), (x0 + 410, y0 + 92), (x0 + 450, y0 + 80),
           (x0 + 510, y0 + 132), (x0 + 550, y0 + 120), (x0 + 590, y0 + 176)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, RED)
        cv.line(ax, ay + 1, bx, by + 1, RED)
    ex, ey = pts[-1]
    cv.line(ex, ey, ex - 16, ey - 2, RED)
    cv.line(ex, ey, ex - 2, ey - 16, RED)
    cv.line(ex, ey, ex - 16, ey - 2, RED)
    cv.line(ex, ey, ex - 2, ey - 16, RED)
    draw_text(cv, x0 + 360, y0 + 184, "$50,000", 4, RED)
    cv.rect(x0, y0, x1, y0 + 3, INK)
    cv.rect(x0, y1 - 3, x1, y1, INK)
    cv.rect(x0, y0, x0 + 3, y1, INK)
    cv.rect(x1 - 3, y0, x1, y1, INK)

# ------------------------------------------------------------------ layout
S = SS  # every layout number below is in final-page pixels; scale by S


def _r(v):
    return v * S


def draw_masthead(cv):
    draw_centred(cv, _r(W // 2), _r(34), "THE WORLD TODAY", 8 * S, INK)
    rule(cv, _r(36), _r(W - 36), _r(102), INK, 2 * S)
    rule(cv, _r(36), _r(W - 36), _r(108), RED, 1 * S)
    draw_centred(cv, _r(W // 2), _r(122), "SATURDAY - 5 DECEMBER 2026",
                 3 * S, RED)
    rule(cv, _r(36), _r(W - 36), _r(152), INK, 2 * S)


def draw_lead(cv):
    x0, x1 = 36, W - 36
    draw_text(cv, _r(x0), _r(168), "PAKISTAN - HOSTAGE CRISIS", 3 * S, RED)
    draw_text(cv, _r(x0), _r(196), "MILITANTS SEIZE HOSTAGES", 6 * S, INK)
    draw_text(cv, _r(x0), _r(244), "AT BARRICK'S REKO DIQ MINE", 6 * S, INK)
    deck = ("GUNMEN STORM THE COPPER-GOLD CAMP IN BALOCHISTAN. "
            "FOREIGN NATIONALS ARE AMONG THOSE HELD AS TROOPS "
            "MOVE IN TO FREE THEM.")
    y = 302
    for line in wrap_text(deck, x1 - x0, 3):
        draw_text(cv, _r(x0), _r(y), line, 3 * S, INK)
        y += 26
    draw_lead_scene(cv, _r(x0), _r(392), _r(x1), _r(500))


def draw_panel(cv, x0, icon_fn, kicker, headline, deck):
    x1 = x0 + 300
    icon_fn(cv, _r(x0), _r(528), _r(x1), _r(636))
    draw_text(cv, _r(x0), _r(648), kicker, 2 * S, RED)
    y = 668
    for line in wrap_text(headline, 300, 3):
        draw_text(cv, _r(x0), _r(y), line, 3 * S, INK)
        y += 22
    y = 738
    for line in wrap_text(deck, 300, 2):
        draw_text(cv, _r(x0), _r(y), line, 2 * S, (52, 48, 42))
        y += 17


TICKER_ITEMS = [
    "PAPUA UNREST TOLL RISES TO 62, POLICE SAY",
    "BOLTON GETS 6 MONTHS FOR CLASSIFIED NOTES",
    "FORT HOOD EXECUTION CLEARED - FIRST U.S. ARMY EXECUTION IN 65 YEARS",
    "CHESS: GAME 9 DRAWN; SINDAROV LEADS 5.5-3.5",
    "INDIA'S RBI LIFTS RATE 50BP TO 6%",
    "KING CHARLES UNVEILS AI PRINCIPLES WITH TECH CHIEFS",
    "GRENADE WOUNDS 3 LEBANESE SOLDIERS IN BEIRUT",
]


def draw_ticker(cv):
    cv.rect(_r(36), _r(876), _r(W - 36), _r(976), DARKRED)
    joined = ("   " + "\u2022" + "   ").join(TICKER_ITEMS)
    y = 888
    for line in wrap_text(joined, W - 72 - 24, 2):
        draw_text(cv, _r(48), _r(y), line, 2 * S, (250, 244, 232))
        y += 17


def draw_footer(cv):
    draw_centred(cv, _r(W // 2), _r(990),
                 "SOURCES: REUTERS, BBC, WSJ, AP, CNN - "
                 "ALL STORIES REPORTED 5 DECEMBER 2026",
                 2 * S, GREY)


def build_page():
    cv = Canvas(CW, CH, PAPER)
    # double outer border
    cv.rect(_r(8), _r(8), _r(W - 8), _r(10), INK)
    cv.rect(_r(8), _r(H - 10), _r(W - 8), _r(H - 8), INK)
    cv.rect(_r(8), _r(8), _r(10), _r(H - 8), INK)
    cv.rect(_r(W - 10), _r(8), _r(W - 8), _r(H - 8), INK)
    cv.rect(_r(14), _r(14), _r(W - 14), _r(15), INK)
    cv.rect(_r(14), _r(H - 15), _r(W - 14), _r(H - 14), INK)
    cv.rect(_r(14), _r(14), _r(15), _r(H - 14), INK)
    cv.rect(_r(W - 15), _r(14), _r(W - 14), _r(H - 14), INK)
    draw_masthead(cv)
    draw_lead(cv)
    rule(cv, _r(36), _r(W - 36), _r(514), INK, 2 * S)
    draw_panel(cv, 36, draw_atom_icon, "RUSSIA",
               "BLAST AT SAROV NUCLEAR CENTRE KILLS FIVE",
               "GUNPOWDER CHARGE DETONATES AT ARMS SITE. "
               "OFFICIALS SAY NO RADIATION RISK.")
    draw_panel(cv, 354, draw_city_icon, "UKRAINE",
               "KYIV MALL HIT; GERMAN EMBASSY DAMAGED",
               "SHOPPING CENTRE STRIKE KILLS FOUR. "
               "BERLIN SUMMONS RUSSIA'S ENVOY.")
    draw_panel(cv, 672, draw_coin_icon, "MARKETS",
               "BITCOIN SLIDES BELOW $50,000",
               "AI ENCRYPTION FEARS RATTLE CRYPTO. "
               "NO BREACH SHOWN, SAY EXPERTS.")
    cv.vline(_r(336), _r(528), _r(856), GREY)
    cv.vline(_r(654), _r(528), _r(856), GREY)
    rule(cv, _r(36), _r(W - 36), _r(866), INK, 2 * S)
    draw_ticker(cv)
    draw_footer(cv)
    return cv.px


# --------------------------------------------------------------------- png
_ABS = bytes(min(b, 256 - b) for b in range(256))


def downsample(src):
    """Average each 2x2 block of the supersampled canvas to one pixel."""
    out = bytearray()
    row_len = CW * 3
    for y in range(H):
        base = y * 2 * row_len
        r0 = src[base:base + row_len]
        r1 = src[base + row_len:base + 2 * row_len]
        row = bytearray(W * 3)
        for x in range(W):
            i = x * 6
            row[x * 3] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) // 4
            row[x * 3 + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4] + 2) // 4
            row[x * 3 + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5] + 2) // 4
        out += row
    return bytes(out)


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", crc32(tag + data) & 0xFFFFFFFF))


def encode_png(rgb, w, h):
    """RGB PNG, filter 0 or 2 chosen per row by smallest residual."""
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = bytearray()
    prev = bytes(w * 3)
    for y in range(h):
        row = rgb[y * w * 3:(y + 1) * w * 3]
        up = bytes((a - b) & 0xFF for a, b in zip(row, prev))
        plain = b"\x00" + row
        filtered = b"\x02" + up
        if sum(plain.translate(_ABS)) <= sum(filtered.translate(_ABS)):
            raw += plain
        else:
            raw += filtered
        prev = row
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) +
            _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            _chunk(b"IEND", b""))


def main():
    import hashlib
    rgb = downsample(build_page())
    data = encode_png(rgb, W, H)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, sha256 %s)"
          % (path, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
