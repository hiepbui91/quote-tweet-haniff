#!/usr/bin/env python3
"""Quote-Tweet HanifF's Post — make.fun entry image.

Renders one 1024x1024 PNG using only the Python standard library
(zlib + struct). Fully deterministic: same bytes on every run.
No network, no external assets, no downloaded images.

Scene — a reaction to HanifF_28's post (2 Dec 2026): he made make.fun
bounties his agent's daily task because they pay out instantly when
you win ("instan cair kalo win"), while still watching testnets and
NFT hunting on the side. So the picture shows a cheerful robot agent
grinding its daily make.fun task at a laptop, gold coins flying off
the screen straight into its wallet, under the big hook words
"INSTAN CAIR", with a 7-day streak bar at the bottom. The speech
bubble quotes his own punchline: "CAIR KALO WIN!"
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette ---
INK_TOP = (23, 18, 51)        # night indigo, top of sky
INK_MID = (74, 43, 122)       # violet, middle of sky
GLOW_BOT = (255, 138, 61)     # warm orange glow, bottom
STAR = (255, 255, 255)
GOLD = (255, 200, 60)
GOLD_DARK = (214, 148, 20)
GOLD_DEEP = (160, 100, 10)
WHITE = (255, 255, 255)
SOFT_WHITE = (232, 228, 255)
STEEL = (225, 232, 240)       # robot head / body metal
STEEL_DARK = (160, 172, 190)
STEEL_LINE = (110, 122, 145)
CYAN = (80, 220, 255)         # glowing robot eyes
CYAN_DARK = (20, 140, 190)
SCREEN = (16, 24, 48)         # laptop screen
SCREEN_GREEN = (90, 230, 140)
TEAL = (64, 180, 190)         # robot body
TEAL_DARK = (38, 130, 145)
LEATHER = (150, 90, 50)       # wallet
LEATHER_DARK = (110, 62, 30)
LEATHER_LIGHT = (186, 118, 66)
GREEN = (70, 200, 110)        # check marks
GREEN_DARK = (40, 150, 75)
BAND = (30, 24, 64)           # streak bar band
BAND_LINE = (96, 80, 160)
BUBBLE = (255, 251, 240)
DARK_TEXT = (32, 24, 56)

buf = bytearray(W * H * 3)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = color


def _span(y, x0, x1, color):
    """Fill a horizontal run on row y (clipped)."""
    if y < 0 or y >= H:
        return
    a = int(math.ceil(x0))
    b = int(math.floor(x1))
    if b < 0 or a >= W:
        return
    a = max(a, 0)
    b = min(b, W - 1)
    if b < a:
        return
    r, g, bl = color
    base = (y * W + a) * 3
    n = b - a + 1
    buf[base:base + n * 3] = bytes((r, g, bl)) * n


def _blend_span(y, x0, x1, color, alpha):
    """Fill a horizontal run blending over what is already there."""
    if y < 0 or y >= H or alpha <= 0:
        return
    a = int(math.ceil(x0))
    b = int(math.floor(x1))
    if b < 0 or a >= W:
        return
    a = max(a, 0)
    b = min(b, W - 1)
    if b < a:
        return
    r, g, bl = color
    inv = 1.0 - alpha
    for x in range(a, b + 1):
        i = (y * W + x) * 3
        buf[i] = int(r * alpha + buf[i] * inv)
        buf[i + 1] = int(g * alpha + buf[i + 1] * inv)
        buf[i + 2] = int(bl * alpha + buf[i + 2] * inv)


def fill_rect(x0, y0, x1, y1, color):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        _span(y, x0, x1, color)


def ellipse(cx, cy, rx, ry, color):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, cx - dx, cx + dx, color)


def ellipse_blend(cx, cy, rx, ry, color, alpha):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _blend_span(y, cx - dx, cx + dx, color, alpha)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rrect(x0, y0, x1, y1, r, color):
    """Filled rectangle with rounded corners."""
    fill_rect(x0 + r, y0, x1 - r, y1, color)
    fill_rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color)


def polygon(points, color):
    """Filled polygon (scanline fill)."""
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], color)


def thick_line(x0, y0, x1, y1, color, width=3):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    r = width / 2.0
    for i in range(steps + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        ellipse(x, y, r, r, color)


def arc(cx, cy, r, a0, a1, color, width=4):
    """Arc from angle a0 to a1 (degrees), 0 = east, positive clockwise
    (y grows downwards)."""
    steps = max(8, int(abs(a1 - a0) / 4))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev is not None:
            thick_line(prev[0], prev[1], p[0], p[1], color, width)
        prev = p


def check_mark(cx, cy, s, color, width=7):
    """A tick centred at (cx, cy), s = half-size."""
    thick_line(cx - s, cy, cx - s * 0.25, cy + s * 0.75, color, width)
    thick_line(cx - s * 0.25, cy + s * 0.75, cx + s, cy - s * 0.9, color, width)


# ------------------------------------------------------------- 5x7 font ---
# Each glyph: 7 rows of 5 bits, written by hand for this picture.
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
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(x, y, text, scale, color):
    """Draw text at (x, y) top-left, scale = pixel size of one font cell."""
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + (col + 1) * scale - 1,
                              y + (row + 1) * scale - 1, color)
        cx += 6 * scale


def draw_text_centered(cx, y, text, scale, color):
    draw_text(cx - text_width(text, scale) // 2, y, text, scale, color)


# ------------------------------------------------------------------ scene ---
def draw_background():
    for y in range(H):
        if y < 512:
            t = y / 512.0
            c = tuple(int(INK_TOP[i] + (INK_MID[i] - INK_TOP[i]) * t)
                      for i in range(3))
        else:
            t = (y - 512) / 512.0
            c = tuple(int(INK_MID[i] + (GLOW_BOT[i] - INK_MID[i]) * t * t)
                      for i in range(3))
        _span(y, 0, W - 1, c)
    # Deterministic stars: a cheap hash, no random module state.
    for i in range(110):
        x = (i * 7919 + 131) % 1024
        y = (i * 104729 + 57) % 700
        r = 1 + (i * 7) % 2
        a = 0.25 + 0.55 * ((i * 13) % 10) / 10.0
        ellipse_blend(x, y, r, r, STAR, a)
    # Soft glow behind the robot.
    ellipse_blend(430, 560, 330, 260, GOLD, 0.10)
    ellipse_blend(430, 560, 220, 180, GOLD, 0.10)


def draw_titles():
    # Big hook: HanifF's own words, "instan cair" — instant payout.
    draw_text_centered(512, 62, "INSTAN CAIR", 12, GOLD_DARK)
    draw_text_centered(512, 56, "INSTAN CAIR", 12, GOLD)
    draw_text_centered(512, 168, "TUGAS DAILY AGENT", 5, SOFT_WHITE)
    thick_line(310, 224, 714, 224, GOLD, 4)
    circle(512, 224, 8, GOLD)


def draw_bubble():
    # Speech bubble with HanifF's punchline.
    rrect(618, 316, 936, 408, 26, BUBBLE)
    polygon([(660, 408), (700, 408), (640, 470)], BUBBLE)
    draw_text(650, 344, "CAIR KALO WIN!", 3, DARK_TEXT)


def draw_robot():
    # Antenna.
    thick_line(430, 366, 430, 306, STEEL_DARK, 8)
    circle(430, 292, 17, GOLD)
    circle(430, 292, 10, (255, 232, 150))
    # Ears.
    circle(296, 462, 18, STEEL_DARK)
    circle(564, 462, 18, STEEL_DARK)
    # Head.
    rrect(300, 360, 560, 566, 42, STEEL)
    rrect(300, 360, 560, 566, 42, STEEL_LINE)  # thin outline trick below
    rrect(308, 368, 552, 558, 36, STEEL)
    # Eyes: glowing cyan, looking up-right toward the coins.
    ellipse(388, 452, 30, 36, CYAN_DARK)
    ellipse(388, 452, 24, 30, CYAN)
    ellipse(472, 452, 30, 36, CYAN_DARK)
    ellipse(472, 452, 24, 30, CYAN)
    circle(380, 442, 8, WHITE)
    circle(464, 442, 8, WHITE)
    # Cheeks + smile.
    ellipse_blend(344, 512, 20, 12, (255, 150, 160), 0.55)
    ellipse_blend(516, 512, 20, 12, (255, 150, 160), 0.55)
    arc(430, 492, 42, 25, 155, STEEL_LINE, 7)
    # Body.
    rrect(322, 580, 538, 772, 34, TEAL)
    rrect(322, 580, 538, 772, 34, TEAL_DARK)
    rrect(330, 588, 530, 764, 28, TEAL)
    # Chest light: a tiny make.fun coin slot.
    circle(430, 640, 26, GOLD_DARK)
    circle(430, 640, 20, GOLD)
    draw_text(422, 632, "$", 2, GOLD_DEEP)
    # Arms reaching to the laptop.
    thick_line(336, 640, 306, 716, TEAL_DARK, 26)
    thick_line(524, 640, 554, 716, TEAL_DARK, 26)
    circle(304, 722, 16, STEEL)
    circle(556, 722, 16, STEEL)


def draw_laptop():
    # Screen in front of the body, showing make.fun + a green check.
    rrect(318, 606, 542, 742, 14, (24, 30, 54))
    rrect(330, 618, 530, 730, 8, SCREEN)
    draw_text(352, 640, "MAKE.FUN", 3, SCREEN_GREEN)
    check_mark(430, 692, 16, SCREEN_GREEN, 8)
    # Keyboard base.
    polygon([(296, 742), (564, 742), (592, 786), (268, 786)], (36, 42, 66))
    fill_rect(300, 742, 560, 748, (52, 60, 88))


def draw_coin(cx, cy, r):
    circle(cx, cy, r, GOLD_DARK)
    circle(cx, cy, r - 4, GOLD)
    circle(cx, cy, r - 10, (255, 222, 120))
    w = max(2, r // 9)
    draw_text(cx - 2 * w, cy - 3 * w, "$", w, GOLD_DEEP)


def draw_coins_and_wallet():
    # Coins flying off the laptop screen into the wallet.
    for (cx, cy, r) in [(586, 636, 26), (640, 596, 28), (700, 570, 30),
                        (762, 574, 28), (818, 606, 26)]:
        thick_line(cx - 52, cy + 18, cx - 30, cy + 8, WHITE, 3)
        draw_coin(cx, cy, r)
    # Wallet, open, catching the coins.
    rrect(788, 648, 956, 772, 22, LEATHER_DARK)
    rrect(796, 656, 948, 764, 18, LEATHER)
    polygon([(796, 656), (948, 656), (948, 700), (796, 700)], LEATHER_LIGHT)
    fill_rect(796, 690, 948, 700, LEATHER_DARK)
    circle(872, 716, 16, GOLD_DARK)
    circle(872, 716, 11, GOLD)
    draw_text(866, 710, "$", 2, GOLD_DEEP)
    # One coin dropping into the wallet.
    draw_coin(836, 636, 22)


def draw_streak():
    # 7-day streak bar: the "daily task" made visible.
    rrect(56, 812, 968, 984, 28, BAND)
    rrect(56, 812, 968, 984, 28, BAND_LINE)
    rrect(64, 820, 960, 976, 22, BAND)
    labels = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    for i, label in enumerate(labels):
        x0 = 100 + i * 120
        y0 = 834
        rrect(x0, y0, x0 + 104, y0 + 104, 18, (52, 40, 110))
        rrect(x0, y0, x0 + 104, y0 + 104, 18, GOLD)
        rrect(x0 + 4, y0 + 4, x0 + 100, y0 + 100, 15, (52, 40, 110))
        check_mark(x0 + 52, y0 + 52, 22, GREEN, 9)
        draw_text_centered(x0 + 52, y0 + 112, label, 3, SOFT_WHITE)


# ------------------------------------------------------------------- PNG ---
def chunk(kind, data):
    c = struct.pack(">I", len(data)) + kind + data
    c += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return c


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "haniff-quote.png"
    draw_background()
    draw_titles()
    draw_bubble()
    draw_robot()
    draw_laptop()
    draw_coins_and_wallet()
    draw_streak()
    size = write_png(out)
    sys.stdout.write(f"wrote {out}: {size} bytes, {W}x{H}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
