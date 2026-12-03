#!/usr/bin/env python3
"""news-image-20261203 entry: "The World in One Day - Thursday 3 December 2026".

A deterministic broadsheet front page rendered with the Python standard
library only (zlib + struct for the PNG encoder, os for the output dir).
No network, no installs, no clock, no randomness: two runs write
byte-identical files. All story data is hardcoded below.

Layout (1024x1024):
  masthead, lead story + big scene, 5-column story grid (46 stories),
  12-scene band, world map strip (10 places), UTC timeline strip.
Counts: 47 stories, 10 regions, 15 fields, 13 scenes, 10 map places.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)   # warm newsprint cream
PANEL = (252, 250, 244)   # lighter panel
INK = (18, 18, 18)
GRAY = (105, 102, 94)
LIGHT_GRAY = (150, 146, 136)
RULE = (196, 188, 170)
RED = (176, 30, 36)
BLUE = (31, 78, 121)
DARK_BLUE = (24, 52, 84)
SKY = (178, 205, 228)
SEA = (38, 98, 150)
SEA_DARK = (22, 70, 112)
LAND = (216, 206, 176)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# ---------------------------------------------------------------- buffer
buf = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def rect(x, y, w, h, c):
    x0 = max(x, 0)
    y0 = max(y, 0)
    x1 = min(x + w, W)
    y1 = min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    n = (x1 - x0) * 3
    for yy in range(y0, y1):
        i = (yy * W + x0) * 3
        buf[i:i + n] = row


def hline(x, y, w, c):
    rect(x, y, w, 1, c)


def vline(x, y, h, c):
    rect(x, y, 1, h, c)


def line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        px(x, y, c)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


def circle(cx, cy, r, c, fill=True):
    if r <= 0:
        return
    if fill:
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            hline(cx - dx, cy + dy, 2 * dx + 1, c)
    else:
        steps = max(8, int(6.28 * r))
        for i in range(steps):
            a = 6.28318 * i / steps
            px(cx + int(r * _cos(a)), cy + int(r * _sin(a)), c)


def _cos(a):
    # small-angle-free cosine via Taylor-free lookup is overkill; use math-free
    # approximation through the built-in complex exp is not stdlib-safe here,
    # so fall back to a tiny precomputed table.
    return _TRIG[int(a * 57.29578) % 360][0]


def _sin(a):
    return _TRIG[int(a * 57.29578) % 360][1]


_TRIG = []
for _deg in range(360):
    _r = _deg * 3.141592653589793 / 180.0
    # Taylor series, enough for circle outlines
    _s = _r
    _t = _r
    for _n in range(1, 7):
        _t *= -_r * _r / ((2 * _n) * (2 * _n + 1))
        _s += _t
    _c = 1.0
    _t = 1.0
    for _n in range(1, 7):
        _t *= -_r * _r / ((2 * _n - 1) * (2 * _n))
        _c += _t
    _TRIG.append((_c, _s))


def ellipse(cx, cy, rx, ry, c):
    if rx <= 0 or ry <= 0:
        return
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * (t ** 0.5)) if t > 0 else 0
        hline(cx - dx, cy + dy, 2 * dx + 1, c)


def poly(points, c):
    """Scanline fill of a simple polygon (list of (x, y))."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0, y1 = max(min(ys), 0), min(max(ys), H - 1)
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, yy0 = points[i]
            x1, yy1 = points[(i + 1) % n]
            if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                if yy1 != yy0:
                    xs.append(x0 + (y - yy0) * (x1 - x0) / (yy1 - yy0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa, xb = int(xs[i]), int(xs[i + 1])
            if xb >= xa:
                hline(xa, y, xb - xa + 1, c)


def tri(x0, y0, x1, y1, x2, y2, c):
    poly([(x0, y0), (x1, y1), (x2, y2)], c)


# ---------------------------------------------------------------- PNG writer
def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(buf[y * W * 3:(y + 1) * W * 3])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", comp)
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------- text
# 5x7 bitmap font, one entry per printable ASCII char, 7 rows of 5 bits.
# Defined in the FONT dict appended below (kept separate for readability).
FONT = {}


def draw_char(x, y, ch, scale, c, bold=False):
    g = FONT.get(ch)
    if g is None:
        g = FONT["?"]
    for r in range(7):
        row = g[r]
        for col in range(5):
            if row[col] == "1":
                if scale == 1:
                    px(x + col, y + r, c)
                    if bold:
                        px(x + col + 1, y + r, c)
                else:
                    rect(x + col * scale, y + r * scale, scale, scale, c)
                    if bold:
                        rect(x + col * scale + scale, y + r * scale, 1, scale, c)


def text_w(s, scale):
    return len(s) * 6 * scale - scale if s else 0


def text(x, y, s, scale, c, bold=False, align="l"):
    """Draw text; returns width drawn. align 'c' centres on x."""
    if align == "c":
        x = x - text_w(s, scale) // 2
    elif align == "r":
        x = x - text_w(s, scale)
    cx = x
    for ch in s:
        draw_char(cx, y, ch, scale, c, bold)
        cx += 6 * scale
    return text_w(s, scale)


def wrap_text(s, max_w, scale):
    lines = []
    cur = ""
    for wd in s.split(" "):
        t = wd if not cur else cur + " " + wd
        if text_w(t, scale) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def frame(x, y, w, h, c=INK, lw=1):
    rect(x, y, w, lw, c)
    rect(x, y + h - lw, w, lw, c)
    rect(x, y, lw, h, c)
    rect(x + w - lw, y, lw, h, c)

# --- 5x7 font ---------------------------------------------------------------
FONT.update({
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "10110", "10011"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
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
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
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
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "\\": ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "^": ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "`": ("00100", "00100", "00010", "00000", "00000", "00000", "00000"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01000", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "{": ("00010", "00100", "00100", "01100", "00100", "00100", "00010"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "}": ("01000", "00100", "00100", "00110", "00100", "00100", "01000"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
})

# ---------------------------------------------------------------- scenes
# Every scene draws inside (x, y, w, h) with simple shapes: sky bands,
# ground, buildings, vehicles, figures, weather. No flat colour boxes:
# each scene layers sky, structures, people and weather.

def sky_bands(x, y, w, h, cols):
    n = len(cols)
    for i, c in enumerate(cols):
        rect(x, y + i * h // n, w, h // n + 1, c)


def figure(fx, fy, s, skin, cloth):
    """A small standing person, s = height in px."""
    hr = max(2, s // 6)
    circle(fx, fy - s + hr, hr, skin)
    rect(fx - s // 8, fy - s + 2 * hr, s // 4, s - 2 * hr, cloth)
    rect(fx - s // 8, fy - 1, s // 10, s // 4, cloth)
    rect(fx + s // 20, fy - 1, s // 10, s // 4, cloth)


def smoke_column(x, y, h, wdt, c1, c2):
    """Rising smoke: stacked circles shrinking and drifting upward."""
    n = 6
    for i in range(n):
        r = max(1, wdt * (n - i) // n)
        cy = y - i * h // n
        circle(x + i * 2, cy, r, c1 if i % 2 == 0 else c2)


def scene_kharkiv(x, y, w, h):
    # Dusk sky, damaged bus station, bus, smoke, figures, debris.
    sky_bands(x, y, w, h, [(58, 52, 66), (120, 78, 58), (196, 122, 66)])
    gy = y + h * 3 // 4
    rect(x, gy, w, y + h - gy, (46, 40, 34))
    # station building, broken roofline
    bx, by, bw, bh = x + w // 20, y + h * 2 // 5, w * 11 // 20, h * 7 // 16
    rect(bx, by, bw, bh, (122, 110, 96))
    poly([(bx, by), (bx + bw // 4, by - h // 10), (bx + bw // 2, by + h // 16),
          (bx + 3 * bw // 4, by - h // 12), (bx + bw, by + h // 20),
          (bx + bw, by + bh), (bx, by + bh)], (96, 86, 74))
    for r in range(2):
        for c in range(4):
            wx = bx + bw // 10 + c * bw // 5
            wy = by + bh // 4 + r * bh // 3
            rect(wx, wy, bw // 8, bh // 6, (30, 28, 26) if (r + c) % 3 else (210, 180, 110))
    # bus, seated on the ground
    ux, uy, uw, uh = x + w * 13 // 20, gy - h // 6 - 1, w * 7 // 20, h // 6
    rect(ux, uy, uw, uh, (38, 92, 104))
    rect(ux + uw // 12, uy + uh // 6, uw // 5, uh // 3, (200, 220, 225))
    rect(ux + uw // 2, uy + uh // 6, uw // 5, uh // 3, (200, 220, 225))
    circle(ux + uw // 5, uy + uh, max(2, h // 22), BLACK)
    circle(ux + 4 * uw // 5, uy + uh, max(2, h // 22), BLACK)
    # flames and smoke at the station
    tri(bx + bw // 3, by + bh // 2, bx + bw // 3 + w // 20, by + bh // 2,
        bx + bw // 3 + w // 40, by + bh // 4, (232, 120, 30))
    tri(bx + bw // 2, by + bh // 2, bx + bw // 2 + w // 24, by + bh // 2,
        bx + bw // 2 + w // 48, by + bh // 3, (245, 190, 60))
    smoke_column(bx + bw // 2, by - h // 12, h // 3, max(2, w // 60),
                 (110, 105, 100), (140, 135, 128))
    # figures and debris
    figure(x + w // 4, gy + (y + h - gy) // 2, max(8, h // 5), (198, 160, 120), (70, 70, 78))
    figure(x + w // 3, gy + (y + h - gy) // 2 + 2, max(8, h // 5), (190, 150, 112), (110, 40, 36))
    for i, (dx, dy) in enumerate([(0, 0), (3, 1), (-2, 2), (5, -1)]):
        rect(x + w // 2 + dx * max(2, w // 60), gy + h // 12 + dy * 2,
             max(2, w // 50), max(1, h // 40), (60, 55, 48))


def scene_hormuz(x, y, w, h):
    # Strait of Hormuz: LNG carrier with spherical tanks, smoke, waves.
    sky_bands(x, y, w, h // 2, [(168, 198, 224), (214, 226, 232)])
    circle(x + w * 5 // 6, y + h // 8, max(3, h // 14), (245, 214, 130))
    sy = y + h // 2
    rect(x, sy, w, y + h - sy, SEA)
    for i in range(4):
        wy = sy + (i + 1) * (y + h - sy) // 5
        for k in range(6):
            hline(x + (k * w // 6) + (i * 7 % 11), wy, w // 14, (150, 195, 225))
    # carrier hull
    hx, hy, hw, hh = x + w // 14, sy - h // 8, w * 6 // 7, h // 7
    poly([(hx, hy), (hx + hw, hy), (hx + hw - w // 22, hy + hh),
          (hx + w // 30, hy + hh)], (128, 42, 38))
    rect(hx + hw // 20, hy - h // 22, hw // 10, h // 22, (240, 240, 235))
    for i in range(4):
        cx = hx + hw // 5 + i * hw // 5
        circle(cx, hy - h // 20, max(3, h // 16), (228, 228, 222))
        circle(cx - 1, hy - h // 20 - 1, max(2, h // 22), (250, 250, 245))
    # strike smoke and flame midship
    tri(hx + hw // 2, hy - h // 6, hx + hw // 2 + w // 18, hy - h // 6,
        hx + hw // 2 + w // 36, hy - h // 3, (240, 140, 40))
    smoke_column(hx + hw // 2, hy - h // 4, h // 3, max(2, w // 60),
                 (90, 88, 84), (120, 118, 112))


def scene_mauritania(x, y, w, h):
    # Capsized migrant boat, rescue boat, life ring, waves, dusk sky.
    sky_bands(x, y, w, h // 2, [(150, 140, 130), (214, 178, 140)])
    sy = y + h // 2
    rect(x, sy, w, y + h - sy, SEA_DARK)
    for i in range(3):
        wy = sy + (i + 1) * (y + h - sy) // 4
        for k in range(5):
            hline(x + (k * w // 5) + (i * 9 % 13), wy, w // 12, (140, 185, 215))
    # upturned hull: a dome with a flat rim and a tilted mast
    hx, hy = x + w // 4, sy + h // 10
    ellipse(hx, hy, w // 5, h // 10, (110, 78, 48))
    rect(hx - w // 5, hy - h // 10, 2 * w // 5, h // 10, SEA_DARK)
    rect(hx - w // 5, hy - 1, 2 * w // 5, 2, (140, 105, 70))
    line(hx + w // 6, hy, hx + w // 4, hy - h // 8, (90, 64, 40))
    # rescue boat with figures
    rx, ry, rw, rh = x + w * 11 // 20, sy + h // 12, w * 3 // 8, h // 9
    poly([(rx, ry), (rx + rw, ry), (rx + rw - w // 30, ry + rh),
          (rx + w // 30, ry + rh)], (220, 90, 30))
    rect(rx + rw // 4, ry - h // 12, rw // 3, h // 12, WHITE)
    figure(rx + rw // 3, ry - h // 14, max(7, h // 6), (198, 160, 120), (30, 60, 110))
    figure(rx + 2 * rw // 3, ry - h // 14, max(7, h // 6), (180, 140, 105), (200, 200, 200))
    # life ring floating
    circle(x + w * 3 // 4, sy + h // 3, max(3, h // 14), (235, 110, 30))
    circle(x + w * 3 // 4, sy + h // 3, max(2, h // 22), SEA_DARK)
    # birds
    line(x + w // 8, y + h // 8, x + w // 8 + 4, y + h // 8 + 3, INK)
    line(x + w // 8 + 4, y + h // 8 + 3, x + w // 8 + 8, y + h // 8, INK)


def scene_california(x, y, w, h):
    # Storm over a flooded freeway: clouds, rain, submerged cars, palm.
    sky_bands(x, y, w, h // 3, [(52, 56, 66), (74, 76, 88)])
    for cx, cy, cr in [(w // 5, h // 8, w // 7), (w // 2, h // 6, w // 6),
                       (4 * w // 5, h // 9, w // 8)]:
        ellipse(x + cx, y + cy, cr, cr // 2, (88, 90, 100))
    # rain streaks
    for i in range(14):
        rx = x + (i * 37 % w)
        ry = y + (i * 23 % (h // 2))
        line(rx, ry, rx - 3, ry + max(4, h // 10), (170, 190, 210))
    # flooded freeway
    fy = y + h // 2
    rect(x, fy, w, y + h - fy, (70, 72, 76))
    for i in range(5):
        rect(x + i * w // 5 + w // 20, fy + h // 8, w // 12, 2, (220, 190, 60))
    wy = fy + h // 6
    rect(x, wy, w, y + h - wy, (46, 116, 168))
    for i in range(5):
        hline(x + (i * w // 5) + 4, wy + 3 + (i % 2) * 3, w // 9, (150, 200, 230))
    # half-submerged cars
    for cx in (w // 5, 3 * w // 5):
        rect(x + cx, wy - h // 14, w // 6, h // 14, (150, 40, 36))
        rect(x + cx + w // 30, wy - h // 9, w // 12, h // 18, (200, 220, 228))
    # palm tree
    tx = x + w * 9 // 10
    line(tx, fy, tx + 2, fy - h // 4, (90, 66, 40))
    for a, b in [(-1, -1), (1, -1), (-1, 0), (1, 0), (0, -1)]:
        line(tx + 2, fy - h // 4, tx + 2 + a * w // 14, fy - h // 4 + b * h // 14, (40, 110, 60))


def scene_chess(x, y, w, h):
    # Geneva chess hall: big board on the table, two seated players, clock.
    sky_bands(x, y, w, h, [(206, 186, 152), (186, 164, 128)])
    # table
    ty = y + h * 3 // 5
    rect(x + w // 8, ty, w * 3 // 4, h // 6, (110, 74, 44))
    # board, the dominant element
    bs = min(w // 2, h * 4 // 5)
    bx, by = x + (w - bs) // 2, y + h // 10
    sq = bs // 8
    for r in range(8):
        for c in range(8):
            rect(bx + c * sq, by + r * sq, sq, sq,
                 (238, 222, 190) if (r + c) % 2 == 0 else (74, 58, 42))
    # pieces: pawn rows and kings
    for c in range(8):
        circle(bx + c * sq + sq // 2, by + 6 * sq + sq // 2, max(1, sq // 3), (245, 245, 240))
        circle(bx + c * sq + sq // 2, by + 1 * sq + sq // 2, max(1, sq // 3), (20, 20, 20))
    circle(bx + 4 * sq + sq // 2, by + 7 * sq + sq // 2, max(2, sq // 2), (250, 250, 245))
    circle(bx + 4 * sq + sq // 2, by + 0 * sq + sq // 2, max(2, sq // 2), (15, 15, 15))
    # players: head and shoulders flanking the board
    for px_, skin, cloth in [(x + w // 11, (198, 160, 120), (40, 40, 48)),
                             (x + 10 * w // 11, (210, 175, 140), (96, 30, 28))]:
        hr = max(3, h // 10)
        cy = ty - h // 8
        circle(px_, cy - hr, hr, skin)
        poly([(px_ - w // 11, ty), (px_ - w // 20, cy),
              (px_ + w // 20, cy), (px_ + w // 11, ty)], cloth)
    # clock on the table
    rect(x + 3 * w // 4, ty - h // 10, w // 8, h // 10, (30, 30, 30))
    rect(x + 3 * w // 4 + 2, ty - h // 10 + 2, w // 8 - 4, h // 10 - 4, (235, 225, 200))


def scene_spacex(x, y, w, h):
    # Booster climbing past the pad: stars, rocket, flame, smoke.
    sky_bands(x, y, w, h, [(18, 32, 58), (40, 66, 104), (90, 120, 160)])
    for sx, sy in [(w // 8, h // 8), (w // 4, h // 5), (3 * w // 4, h // 10),
                   (7 * w // 8, h // 4), (w // 2, h // 12)]:
        px(x + sx, y + sy, WHITE)
        px(x + sx + 1, y + sy, WHITE)
    gy = y + h * 5 // 6
    rect(x, gy, w, y + h - gy, (52, 48, 44))
    # pad
    rect(x + w * 2 // 5, gy - h // 16, w // 5, h // 16, (70, 66, 60))
    # rocket, taller and wider so it reads at thumbnail size
    rx, rw = x + w // 2 - w // 20, w // 10
    ry = y + h // 6
    rh = h * 3 // 5
    rect(rx, ry, rw, rh, (238, 238, 234))
    tri(rx, ry, rx + rw, ry, rx + rw // 2, ry - h // 10, (30, 30, 30))
    rect(rx, ry + rh // 3, rw, h // 40, (200, 30, 30))
    tri(rx, ry + rh, rx - w // 40, ry + rh + h // 16, rx + w // 60, ry + rh, (180, 180, 176))
    tri(rx + rw, ry + rh, rx + rw + w // 40, ry + rh + h // 16, rx + rw - w // 60, ry + rh, (180, 180, 176))
    # flame and small smoke puffs at the base
    tri(rx + rw // 4, ry + rh, rx + 3 * rw // 4, ry + rh,
        rx + rw // 2, ry + rh + h // 6, (245, 160, 40))
    tri(rx + rw // 3, ry + rh, rx + 2 * rw // 3, ry + rh,
        rx + rw // 2, ry + rh + h // 9, (250, 220, 90))
    for cx, cy, cr in [(w // 3, gy - h // 16, w // 16), (2 * w // 3, gy - h // 18, w // 15),
                       (w // 2, gy - h // 24, w // 14)]:
        circle(x + cx, cy, cr, (225, 222, 214))


def scene_nigeria(x, y, w, h):
    # Village aftermath at dusk: huts, one smoking, figures walking away.
    # Respectful: no people harmed on screen, no gore.
    sky_bands(x, y, w, h // 2, [(120, 96, 74), (198, 150, 104)])
    gy = y + h // 2
    rect(x, gy, w, y + h - gy, (158, 128, 92))
    # huts
    for i, hx in enumerate([w // 10, w // 3, 3 * w // 5]):
        hw, hh = w // 5, h // 5
        hy = gy + h // 12
        rect(x + hx, hy, hw, hh, (120, 92, 60))
        tri(x + hx - w // 40, hy, x + hx + hw + w // 40, hy,
            x + hx + hw // 2, hy - hh // 2, (96, 70, 44))
        rect(x + hx + hw // 2 - 1, hy + hh // 2, w // 30, hh // 2, (60, 44, 30))
        if i == 1:
            smoke_column(x + hx + hw // 2, hy - hh // 2 - h // 10, h // 4,
                         max(3, w // 40), (110, 105, 100), (140, 135, 128))
    # tree
    tx = x + w * 5 // 6
    line(tx, gy + h // 6, tx, gy - h // 6, (80, 58, 34))
    ellipse(tx, gy - h // 5, w // 10, h // 10, (60, 100, 55))
    # figures walking away
    figure(x + w // 5, gy + h // 3, max(7, h // 5), (150, 110, 80), (90, 70, 60))
    figure(x + w // 4, gy + h // 3 + 2, max(7, h // 5), (140, 100, 72), (70, 80, 90))
    figure(x + w * 7 // 10, gy + h // 3, max(7, h // 5), (160, 120, 88), (110, 90, 70))

def scene_riyadh(x, y, w, h):
    # Night over Riyadh: tower, city lights, intercepted drone burst.
    sky_bands(x, y, w, h, [(16, 22, 44), (30, 38, 66)])
    for sx, sy in [(w // 8, h // 8), (w // 3, h // 6), (2 * w // 3, h // 12),
                   (5 * w // 6, h // 5), (w // 2, h // 9)]:
        px(x + sx, y + sy, WHITE)
    gy = y + h * 3 // 4
    # skyline
    for i, (bx, bw, bh) in enumerate([(0, 14, 22), (16, 10, 30), (28, 12, 18),
                                      (72, 12, 26), (86, 12, 20)]):
        rect(x + bx * w // 100, gy - bh * h // 100, bw * w // 100, bh * h // 100,
             (38, 42, 58))
        for wy in range(2):
            for wx in range(2):
                px(x + bx * w // 100 + 2 + wx * 4, gy - bh * h // 100 + 3 + wy * 5,
                   (240, 210, 110))
    # tower with spire
    tx, tw = x + w // 2 - w // 24, w // 12
    rect(tx, y + h // 6, tw, gy - y - h // 6, (52, 58, 78))
    tri(tx - w // 60, y + h // 6, tx + tw + w // 60, y + h // 6,
        tx + tw // 2, y + h // 14, (70, 78, 100))
    vline(tx + tw // 2, y + h // 20, h // 14, (200, 200, 200))
    circle(tx + tw // 2, y + h // 20, 2, (255, 80, 60))
    # drone and intercept burst
    dx, dy = x + w * 3 // 4, y + h // 4
    rect(dx - w // 40, dy, w // 20, max(2, h // 40), (20, 20, 20))
    hline(dx - w // 24, dy - 2, w // 12, (160, 160, 160))
    for ang in range(8):
        ex = dx + int((w // 12) * _TRIG[ang * 45][0])
        ey = dy + int((w // 12) * _TRIG[ang * 45][1])
        line(dx, dy, ex, ey, (250, 210, 80))
    circle(dx, dy, max(2, h // 22), (255, 240, 160))
    # searchlight beam
    poly([(x + w // 6, gy), (x + w // 6 + w // 30, gy),
          (dx, dy), (dx - w // 20, dy)], (240, 230, 180))


def scene_buffett(x, y, w, h):
    # Dignified tribute portrait: bigger head, narrower suit, rising line.
    sky_bands(x, y, w, h, [(238, 232, 214), (226, 216, 192)])
    # rising chart line behind, in green
    pts = [(x + w // 10 + i * w // 12, y + h * 3 // 4 - i * h // 18) for i in range(7)]
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], (60, 140, 90))
        line(pts[i][0], pts[i][1] + 1, pts[i + 1][0], pts[i + 1][1] + 1, (60, 140, 90))
    # shoulders / suit, narrower
    poly([(x + w * 3 // 8, y + h), (x + w * 3 // 8, y + h * 3 // 5),
          (x + w // 2, y + h // 2), (x + 5 * w // 8, y + h * 3 // 5),
          (x + 5 * w // 8, y + h)], (38, 44, 66))
    tri(x + w // 2 - w // 30, y + h * 3 // 5, x + w // 2 + w // 30, y + h * 3 // 5,
        x + w // 2, y + h * 3 // 4, (240, 240, 235))
    tri(x + w // 2 - w // 60, y + h * 3 // 5, x + w // 2 + w // 60, y + h * 3 // 5,
        x + w // 2, y + h - 2, (150, 30, 30))
    # head, grey hair, glasses — the face is the subject
    cx, cy, r = x + w // 2, y + h // 3, max(4, h // 4)
    circle(cx, cy, r, (226, 188, 150))
    ellipse(cx, cy - r + 1, r, r // 2, (225, 225, 220))
    circle(cx - r // 2, cy, max(2, r // 3), (240, 240, 235))
    circle(cx + r // 2, cy, max(2, r // 3), (240, 240, 235))
    circle(cx - r // 2, cy, max(1, r // 4), (30, 30, 30))
    circle(cx + r // 2, cy, max(1, r // 4), (30, 30, 30))
    hline(cx - r // 2, cy, r, (30, 30, 30))
    line(cx - r // 3, cy + r // 2, cx + r // 3, cy + r // 2, (120, 70, 50))


def scene_beijing(x, y, w, h):
    # Beijing: columned hall, red flags, two leaders shaking hands.
    sky_bands(x, y, w, h // 2, [(170, 200, 226), (214, 226, 234)])
    gy = y + h * 3 // 4
    rect(x, gy, w, y + h - gy, (150, 140, 118))
    # hall
    hx, hw = x + w // 6, w * 2 // 3
    rect(hx, y + h // 3, hw, gy - y - h // 3, (150, 42, 36))
    tri(hx - w // 20, y + h // 3, hx + hw + w // 20, y + h // 3,
        hx + hw // 2, y + h // 6, (210, 170, 60))
    for i in range(5):
        rect(hx + hw // 10 + i * hw // 6, y + h // 3 + h // 16, w // 30, gy - y - h // 3 - h // 16,
             (240, 235, 220))
    # flags
    for fx in (x + w // 8, x + 7 * w // 8):
        vline(fx, y + h // 5, h // 2, (60, 60, 60))
        tri(fx, y + h // 5, fx + w // 10, y + h // 5 + h // 24, fx, y + h // 5 + h // 12,
            (200, 30, 30))
    # two figures shaking hands
    figure(x + w // 2 - w // 16, gy, max(8, h // 4), (210, 175, 140), (40, 40, 48))
    figure(x + w // 2 + w // 16, gy, max(8, h // 4), (198, 160, 120), (60, 60, 66))
    line(x + w // 2 - w // 40, gy - h // 5, x + w // 2 + w // 40, gy - h // 5, (198, 160, 120))
    # trees
    ellipse(x + w // 12, gy - h // 12, w // 14, h // 10, (50, 110, 60))
    ellipse(x + 11 * w // 12, gy - h // 12, w // 14, h // 10, (50, 110, 60))


def scene_gaza(x, y, w, h):
    # Rain over rows of shelters: tents, tarps, puddles.
    sky_bands(x, y, w, h // 2, [(110, 116, 122), (150, 152, 150)])
    for i in range(12):
        rx = x + (i * 41 % w)
        ry = y + (i * 17 % (h // 2))
        line(rx, ry, rx - 3, ry + max(4, h // 10), (190, 200, 210))
    gy = y + h // 2
    rect(x, gy, w, y + h - gy, (128, 112, 88))
    # tents in two rows, with door seams
    for row in range(2):
        ty = gy + h // 14 + row * h // 4
        for i in range(4):
            tx = x + w // 12 + i * w // 5
            tw = w // 6
            tri(tx, ty + h // 8, tx + tw, ty + h // 8, tx + tw // 2, ty, (222, 218, 206))
            rect(tx + tw // 8, ty + h // 8, tw * 3 // 4, h // 14, (200, 198, 188))
            rect(tx + tw // 2 - 1, ty + h // 8, 2, h // 14, (90, 88, 80))
            if (i + row) % 3 == 0:
                rect(tx, ty + h // 8, tw, h // 22, (40, 90, 150))
    # puddles
    ellipse(x + w // 4, gy + h // 3, w // 8, h // 24, (120, 160, 195))
    ellipse(x + 3 * w // 4, gy + h // 3 + h // 16, w // 9, h // 24, (120, 160, 195))
    figure(x + w // 2, gy + h // 3, max(7, h // 6), (190, 150, 112), (90, 90, 96))


def scene_arctic(x, y, w, h):
    # Greenland / Arctic: aurora, icebergs, radar station, flag.
    sky_bands(x, y, w, h // 2, [(24, 44, 70), (48, 80, 110)])
    # aurora: smooth zigzag bands, not dots
    for i, yy in enumerate([h // 7, h // 6, h // 5]):
        col = (110, 220, 150) if i == 1 else (80, 180, 130)
        for k in range(10):
            x0 = x + k * w // 10
            x1 = x + (k + 1) * w // 10
            y0 = y + yy + (k % 2) * 2
            y1 = y + yy + ((k + 1) % 2) * 2
            line(x0, y0, x1, y1, col)
    sy = y + h // 2
    rect(x, sy, w, y + h - sy, (16, 52, 88))
    # ice sheet and bergs, bigger with blue shading
    rect(x, sy, w, h // 10, (235, 240, 245))
    for bx, bw in [(w // 8, w // 4), (w // 2, w // 4), (3 * w // 4, w // 5)]:
        poly([(x + bx, sy + h // 6), (x + bx + bw // 2, sy),
              (x + bx + bw, sy + h // 6), (x + bx + bw, sy + h // 5),
              (x + bx, sy + h // 5)], (240, 244, 248))
        poly([(x + bx, sy + h // 6), (x + bx + bw // 2, sy),
              (x + bx + bw // 2, sy + h // 5), (x + bx, sy + h // 5)], (200, 215, 228))
    # radar station on the ice
    sx = x + w * 3 // 4
    rect(sx, sy - h // 10, w // 10, h // 10, (90, 90, 88))
    line(sx + w // 20, sy - h // 10, sx + w // 20, sy - h // 5, (60, 60, 60))
    circle(sx + w // 20, sy - h // 5, max(3, h // 16), (220, 220, 215))
    # flag
    fx = x + w // 6
    vline(fx, sy - h // 5, h // 5, (50, 50, 50))
    rect(fx, sy - h // 5, w // 12, h // 14, (200, 40, 40))
    rect(fx, sy - h // 5 + h // 28, w // 12, h // 28, WHITE)


def scene_hedgehog(x, y, w, h):
    # New Zealand night: moon, grass, hedgehog on a 4 km trail.
    sky_bands(x, y, w, h // 2, [(28, 44, 60), (52, 74, 92)])
    circle(x + w * 5 // 6, y + h // 8, max(3, h // 12), (240, 234, 200))
    for sx, sy in [(w // 8, h // 7), (w // 3, h // 5), (w // 2, h // 9),
                   (3 * w // 5, h // 6)]:
        px(x + sx, y + sy, WHITE)
    gy = y + h // 2
    rect(x, gy, w, y + h - gy, (38, 84, 46))
    for i in range(10):
        gx = x + (i * 53 % w)
        line(gx, gy + h // 4, gx + 1, gy + h // 4 - max(3, h // 16), (70, 130, 70))
    # dotted trail
    for i in range(9):
        tx = x + w // 10 + i * w // 14
        ty = gy + h // 3 - (i * i) % 4
        circle(tx, ty, 1, (230, 225, 200))
    # hedgehog
    hx, hy = x + w // 2, gy + h // 4
    ellipse(hx, hy, w // 7, h // 9, (96, 70, 44))
    for i in range(7):
        sx = hx - w // 8 + i * w // 28
        line(sx, hy - h // 12, sx - 1, hy - h // 7, (60, 44, 26))
    tri(hx + w // 7, hy - h // 24, hx + w // 7 + w // 18, hy, hx + w // 7, hy + h // 24,
        (210, 180, 140))
    px(hx + w // 7 + w // 24, hy - h // 36, BLACK)
    rect(hx - w // 12, hy + h // 10, w // 40, h // 16, (60, 44, 26))
    rect(hx + w // 24, hy + h // 10, w // 40, h // 16, (60, 44, 26))


# ---------------------------------------------------------------- world map
# Simplified continent outlines in (lon, lat); equirectangular projection.
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-60, 60),
     (-75, 45), (-80, 32), (-90, 20), (-97, 16), (-105, 20), (-117, 33),
     (-125, 49), (-145, 60), (-168, 66)],
    # South America
    [(-80, 10), (-60, 8), (-50, 0), (-35, -8), (-40, -20), (-50, -30),
     (-60, -40), (-70, -50), (-75, -35), (-80, -20), (-80, 10)],
    # Africa
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31), (43, 12),
     (51, 11), (40, -5), (35, -20), (20, -35), (12, -18), (9, 0), (-8, 5),
     (-17, 15)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (8, 57), (18, 56), (21, 60),
     (30, 70), (40, 68), (45, 60), (40, 55), (30, 46), (28, 41), (23, 40),
     (19, 42), (12, 44), (3, 43), (-2, 37), (-10, 36)],
    # Asia (incl. Middle East, South Asia, SE Asia, East Asia, Siberia)
    [(40, 68), (60, 70), (80, 73), (110, 76), (140, 72), (160, 69),
     (178, 66), (170, 60), (162, 56), (158, 52), (142, 50), (140, 40),
     (135, 34), (130, 33), (122, 38), (120, 30), (110, 20), (108, 12),
     (105, 9), (100, 8), (97, 16), (92, 21), (89, 22), (86, 20), (80, 13),
     (77, 8), (72, 20), (66, 25), (61, 25), (57, 26), (52, 28), (48, 30),
     (44, 29), (40, 36), (36, 36), (30, 36), (26, 40), (23, 36), (30, 42),
     (40, 48), (45, 55), (40, 68)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (124, -33), (129, -32), (137, -35),
     (140, -38), (145, -38), (150, -37), (153, -32), (153, -27), (146, -19),
     (142, -11), (137, -12), (135, -15), (132, -12), (130, -13), (126, -14),
     (122, -17), (118, -20), (113, -22)],
    # New Zealand
    [(167, -45), (170, -42), (174, -38), (176, -38), (178, -37), (175, -40),
     (172, -43), (168, -46), (167, -45)],
    # Greenland
    [(-55, 60), (-45, 60), (-40, 64), (-32, 68), (-25, 70), (-20, 74),
     (-30, 76), (-45, 78), (-58, 76), (-60, 72), (-55, 60)],
]

# (number, name, lon, lat)
MAP_PLACES = [
    (1, "Kyiv", 30.52, 50.45),
    (2, "Kharkiv", 36.23, 49.99),
    (3, "Hormuz", 56.30, 26.50),
    (4, "Riyadh", 46.68, 24.71),
    (5, "Mauritania", -15.98, 18.09),
    (6, "Gaza", 34.47, 31.50),
    (7, "Beijing", 116.40, 39.90),
    (8, "Geneva", 6.14, 46.20),
    (9, "Los Angeles", -118.24, 34.05),
    (10, "New Delhi", 77.21, 28.61),
]

MAP_LAT_TOP, MAP_LAT_BOT = 82.0, -55.0


def map_xy(mx, my, mw, mh, lon, lat):
    x = mx + (lon + 180.0) / 360.0 * mw
    y = my + (MAP_LAT_TOP - lat) / (MAP_LAT_TOP - MAP_LAT_BOT) * mh
    return int(x), int(y)


def draw_map(mx, my, mw, mh):
    rect(mx, my, mw, mh, (198, 220, 236))
    for cont in CONTINENTS:
        pts = [map_xy(mx, my, mw, mh, lon, lat) for lon, lat in cont]
        poly(pts, LAND)
    # region labels (the 10 regions of the edition)
    labels = [
        ("NORTH AMERICA", -100, 58), ("EUROPE", 15, 60), ("AFRICA", 18, 2),
        ("MIDDLE EAST", 48, 10), ("SOUTH ASIA", 78, 8), ("EAST ASIA", 130, 55),
        ("SOUTHEAST ASIA", 105, -2), ("OCEANIA", 140, -28), ("ARCTIC", -20, 78),
    ]
    for name, lon, lat in labels:
        lx, ly = map_xy(mx, my, mw, mh, lon, lat)
        text(lx, ly, name, 1, (96, 92, 84))
    # numbered markers
    for num, name, lon, lat in MAP_PLACES:
        cx, cy = map_xy(mx, my, mw, mh, lon, lat)
        circle(cx, cy, 6, RED)
        circle(cx, cy, 6, WHITE, fill=False)
        text(cx, cy - 3, str(num), 1, WHITE, bold=True, align="c")

# ---------------------------------------------------------------- story data
# (number, field index, headline, one-line fact). Every story was first
# reported Thursday 3 December 2026, except the Buffett death itself,
# which is dated 1 December inside story 13's fact line.
FIELDS = [
    "WAR & CONFLICT", "DIPLOMACY", "US POLITICS", "MARKETS & FINANCE",
    "ENERGY", "TECHNOLOGY & AI", "SPACE", "LAW & JUSTICE", "MIGRATION",
    "CLIMATE & WEATHER", "HEALTH & SCIENCE", "SPORT",
    "CULTURE & OBITUARIES", "CRIME", "WORLD POLITICS",
]

STORIES = [
    (1, 0, "Strikes kill 17 across Ukraine",
     "Russian strikes kill at least 17 across Ukraine: six die at a Kharkiv bus station, eight in Kyiv; German embassy damaged."),
    (2, 0, "Coalition stops Houthi drones",
     "Coalition stops drones near Riyadh; debris hits a tower."),
    (3, 0, "Rain floods Gaza shelters",
     "Heavy rain hits about 20,000 temporary shelters across Gaza."),
    (4, 0, "Blast kills three children",
     "Explosion in Pakistan kills three children."),
    (5, 1, "NATO split on downing missiles",
     "NATO ministers meet in Brussels; Rubio warns war may spread."),
    (6, 1, "UAE quits Sudan peace talks",
     "Emirates leaves US-led talks; Washington urges a ceasefire."),
    (7, 1, "Kim meets Xi in Beijing",
     "Kim in China on his first state visit; meets Xi Jinping."),
    (8, 1, "Eisenkot closes in on Netanyahu",
     "Ex-general seals coalition deals with Bennett and allies."),
    (9, 2, "Defence budget: $1.5 trillion",
     "Trump urges Congress to pass it to match China."),
    (10, 2, "Epstein files bill passes",
     "Bill heads to Trump's desk after Senate approval."),
    (11, 2, "Trump may replace Hegseth",
     "Trump weighs replacing Defence Secretary Hegseth."),
    (12, 2, "China tested a space weapon",
     "Pentagon confirms the test, raising orbital security fears."),
    (13, 3, "Tributes pour in for Buffett",
     "FT reviews six key deals. Buffett died 1 Dec, aged 96."),
    (14, 3, "Brent crude hits $95.43",
     "Fresh attacks on Hormuz shipping raise supply fears."),
    (15, 3, "Rupee falls to 92.97",
     "Indian rupee drops 55 paise against the US dollar."),
    (16, 3, "$480m Accenture-Jio AI venture",
     "Joint enterprise AI venture announced in India."),
    (17, 4, "LNG carrier hit in Hormuz",
     "Projectile hits LNG carrier in Hormuz; US ends Iran deal push."),
    (18, 4, "Saudi-Qatar defence pact sealed",
     "Riyadh and Doha sign a defence pact."),
    (19, 5, "US subpoenas Nvidia",
     "US probes China chip smuggling; lawyer 'contradicted Huang'."),
    (20, 5, "OpenAI reverses Cursor cutoff",
     "Cutoff reversed after a new deal with SpaceX."),
    (21, 5, "Meta eyes Google AI chips",
     "Meta may rent Google AI chips; Gemini gains real-time audio."),
    (22, 5, "iPhone Duo parts run short",
     "Apple faces shortages of screens and repair parts."),
    (23, 6, "SpaceX eyes 4 Dec booster flight",
     "15th flight of the booster; Q3 revenue up 161% to $14.58bn."),
    (24, 7, "Supreme Court weighs AR-15 bans",
     "Justices consider state bans on AR-15-style rifles."),
    (25, 7, "Ex-Syrian general arrested",
     "Lebanon arrests him for chemical attacks; France holds Hassan."),
    (26, 7, "Hasan execution path cleared",
     "Appeals court clears way for Nidal Hasan's execution."),
    (27, 7, "Swiss jail ex-Belarus officer",
     "Swiss court jails ex-officer for enforced disappearance."),
    (28, 7, "Sarkozy office searched",
     "Police search Sarkozy's office in the 2022 World Cup probe."),
    (29, 8, "Boat capsizes off Mauritania",
     "Boat with 300 aboard capsizes; at least 224 dead, more feared."),
    (30, 8, "Indian asylum claims surge",
     "38,122 claims in 2025 across OECD states."),
    (31, 8, "Afghans face US deportation",
     "Deportations loom despite safety fears."),
    (32, 9, "California storm kills one",
     "Storm floods freeways; emergency declared in LA and Ventura."),
    (33, 10, "Ancient mountain range found",
     "Hidden traces of a range bigger than any on Earth today."),
    (34, 10, "Body in glacier for 70 years",
     "Swiss appeal over body trapped in a glacier for 70 years."),
    (35, 11, "Gukesh draws Game 7 in Geneva",
     "World Chess Championship: Gukesh trails Sindarov 2.5-4.5."),
    (36, 11, "Sarfaraz hits 13-ball fifty",
     "Rapid fifty in the Syed Mushtaq Ali Trophy."),
    (37, 12, "Adrienne Kennedy dies at 95",
     "Influential US playwright dies aged 95."),
    (38, 12, "Day of Persons with Disabilities",
     "Today is the International Day of Persons with Disabilities."),
    (39, 13, "Germany detains abuse suspect",
     "Iraqi man accused of running an online child-abuse network."),
    (40, 13, "Man lynched in Assam",
     "Lynching over suspected goat theft in Assam, India."),
    (41, 13, "Taipei bribery probe widens",
     "Prosecutors search and summon four over alleged bribery."),
    (42, 14, "Lok Sabha passes delimitation",
     "Passed with two-thirds majority; Rajya Sabha votes Thursday."),
    (43, 14, "Parliament bans smart glasses",
     "Parliament bans the devices over privacy concerns."),
    (44, 14, "Bangladesh PM urges resistance",
     "Tarique Rahman urges resistance to the banned Awami League."),
    (45, 14, "Dutch PM rebukes US chip plan",
     "Calls tighter ASML export curbs to China 'extremely unwise'."),
    (46, 14, "UK summons China's ambassador",
     "Summons over alleged stun-baton threat to protesters."),
    (47, 14, "S Korea extends cheating ban",
     "Ban now 10 years after an AI cheating scandal."),
]

DATE_LABEL = "3 DECEMBER 2026"

# ---------------------------------------------------------------- layout
GRID_TOP, GRID_BOT = 210, 696
COL_X = [13, 214, 415, 616, 817]
COL_W = 193

SCENES_BAND = [
    (scene_hormuz, "HORMUZ: LNG CARRIER HIT"),
    (scene_mauritania, "MAURITANIA: BOAT RESCUE"),
    (scene_california, "CALIFORNIA: STORM FLOODS"),
    (scene_chess, "GENEVA: CHESS GAME 7"),
    (scene_spacex, "SPACEX: BOOSTER FLIGHT"),
    (scene_nigeria, "NIGERIA: VILLAGE AFTERMATH"),
    (scene_riyadh, "RIYADH: DRONE INTERCEPTED"),
    (scene_buffett, "BUFFETT: 1930-2026"),
    (scene_beijing, "BEIJING: KIM MEETS XI"),
    (scene_gaza, "GAZA: RAIN ON SHELTERS"),
    (scene_arctic, "ARCTIC: GREENLAND DEFENCE"),
    (scene_hedgehog, "NEW ZEALAND: HEDGEHOG, 4 KM"),
]

TIMELINE_EVENTS = [
    "KYIV STRIKES", "NATO MEETS", "EPSTEIN BILL", "HORMUZ",
    "MAURITANIA", "KIM MEETS XI", "CHESS GAME 7", "CALIFORNIA STORM",
]


def story_height(st):
    flines = wrap_text(st[3], COL_W, 1)
    return 9 * (2 + len(flines)) + 4


def draw_story(x, y, st):
    num, _fi, head, fact = st
    text(x, y, head, 1, INK, bold=True)
    flines = wrap_text(fact, COL_W, 1)
    yy = y + 9
    for ln in flines:
        text(x, yy, ln, 1, INK)
        yy += 9
    text(x, yy, "No. %d - %s" % (num, DATE_LABEL), 1, GRAY)


def draw_grid():
    items = []
    for fi, fname in enumerate(FIELDS):
        items.append(("h", fi, fname, 20))
        for st in STORIES:
            if st[1] == fi and st[0] != 1:  # story 1 is the lead, top of page
                items.append(("s", fi, st, story_height(st)))
    col, cy, col_field = 0, GRID_TOP, None
    started = set()
    i = 0
    while i < len(items):
        kind, fi, data, h = items[i]
        if kind == "h" and i + 1 < len(items):
            nh = items[i + 1][3]
            if cy + h + nh > GRID_BOT and cy > GRID_TOP:
                col += 1
                cy, col_field = GRID_TOP, None
                if col >= 5:
                    return False
                continue
        if kind == "s" and fi != col_field and fi in started:
            if cy + 12 + h > GRID_BOT and cy > GRID_TOP:
                col += 1
                cy, col_field = GRID_TOP, None
                if col >= 5:
                    return False
                continue
            text(COL_X[col], cy, FIELDS[fi] + " (CONT.)", 1, GRAY)
            cy += 12
            col_field = fi
        if cy + h > GRID_BOT and cy > GRID_TOP:
            col += 1
            cy, col_field = GRID_TOP, None
            if col >= 5:
                return False
            continue
        x = COL_X[col]
        if kind == "h":
            text(x, cy + 3, data, 2, RED, bold=True)
            rect(x, cy + 17, COL_W, 2, RED)
            cy += 20
            col_field = fi
            started.add(fi)
        else:
            draw_story(x, cy, data)
            cy += h
        i += 1
    for cx in COL_X[1:]:
        vline(cx - 6, GRID_TOP, GRID_BOT - GRID_TOP, RULE)
    return True


def draw_masthead():
    text(12, 6, "THE WORLD IN ONE DAY", 5, INK, bold=True)
    text(1012, 10, "ONE IMAGE - ONE DAY", 2, GRAY, align="r")
    text(12, 44, "Thursday 3 December 2026", 2, INK, bold=True)
    text(1012, 44, "47 stories - 10 regions - 15 fields - 13 scenes", 2, RED,
         bold=True, align="r")
    text(12, 62, "REGIONS: North America - Europe - Middle East - Africa - "
         "South Asia - East Asia - Southeast Asia - Oceania - Arctic - Global",
         1, GRAY)
    rect(12, 74, 1000, 3, INK)
    hline(12, 79, 1000, INK)


def draw_lead():
    rect(12, 88, 1000, 112, PANEL)
    frame(12, 88, 1000, 112)
    text(24, 94, "WAR & CONFLICT - LEAD STORY No. 1", 1, RED, bold=True)
    text(24, 106, "Strikes kill 17 across Ukraine", 3, INK, bold=True)
    flines = wrap_text(STORIES[0][3], 576, 1)
    yy = 132
    for ln in flines:
        text(24, yy, ln, 1, INK)
        yy += 9
    text(24, 156, "No. 1 - 3 DECEMBER 2026 - KYIV AND KHARKIV, UKRAINE",
         1, INK, bold=True)
    text(24, 170, "More war news: stories 2-4 in the fields below.", 1, GRAY)
    sx, sy, sw, sh = 624, 92, 376, 104
    scene_kharkiv(sx, sy, sw, sh)
    frame(sx, sy, sw, sh)
    rect(sx, sy + sh - 14, sw, 14, (18, 18, 18))
    text(sx + sw // 2, sy + sh - 11, "KHARKIV BUS STATION - AFTER THE STRIKE",
         1, WHITE, align="c")


def draw_scenes_band():
    text(12, 706, "13 SCENES FROM THE DAY", 1, INK, bold=True)
    text(1012, 706, "No. 1 KHARKIV, ABOVE - Nos. 2-13 BELOW", 1, GRAY, align="r")
    for row in range(2):
        for k in range(6):
            idx = row * 6 + k
            fn, cap = SCENES_BAND[idx]
            sx = 12 + k * 168
            sy = 718 + row * 60
            fn(sx, sy, 160, 46)
            frame(sx, sy, 160, 46)
            text(sx + 80, sy + 49, cap, 1, INK, align="c")


def draw_map_strip():
    hline(12, 840, 1000, INK)
    draw_map(12, 844, 1000, 86)
    frame(12, 844, 1000, 86)
    text(12, 934, "WORLD MAP - 10 PLACES:", 1, INK, bold=True)
    text(12 + text_w("WORLD MAP - 10 PLACES: ", 1), 934,
         "1 Kyiv - 2 Kharkiv - 3 Hormuz - 4 Riyadh - 5 Mauritania - 6 Gaza - "
         "7 Beijing - 8 Geneva - 9 Los Angeles - 10 New Delhi", 1, GRAY)


def draw_timeline():
    hline(12, 948, 1000, INK)
    text(12, 952, "DATE CHECK: Thursday 3 December 2026 - 47 stories, "
         "10 regions, 15 fields, 13 scenes", 1, INK, bold=True)
    text(1012, 952, "EARLIER: 1 DEC - Warren Buffett dies, aged 96",
         1, GRAY, align="r")
    text(12, 964, "UTC TIMELINE - THURSDAY 3 DECEMBER 2026", 1, GRAY, bold=True)
    text(1012, 964, "(SCHEMATIC - EVENTS IN NEWS ORDER)", 1, GRAY, align="r")
    for i, ev in enumerate(TIMELINE_EVENTS):
        cx = 60 + i * 128
        text(cx, 976, ev, 1, INK, align="c")
    rect(12, 988, 1000, 2, INK)
    for h in range(0, 25, 3):
        tx = 12 + h * 1000 // 24
        vline(tx, 988, 6, INK)
        text(tx, 996, "%02d" % h, 1, GRAY, align="c")
    for i in range(8):
        cx = 60 + i * 128
        circle(cx, 989, 4, RED)
        circle(cx, 989, 4, WHITE, fill=False)
    text(12, 1008, "Schematic: events spaced in news order across the day. "
         "All stories dated 3 Dec 2026 unless noted.", 1, GRAY)


def main():
    rect(0, 0, W, H, PAPER)
    draw_masthead()
    draw_lead()
    ok = draw_grid()
    draw_scenes_band()
    draw_map_strip()
    draw_timeline()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes())
    print("wrote", path, "grid_ok=", ok)


if __name__ == "__main__":
    main()
