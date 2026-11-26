#!/usr/bin/env python3
"""
Meme Sprint 3: AI Agent Goes Rogue -- entry generator.

Draws the meme entirely in code with the Python standard library only
(no fonts, no image libraries, no network): a tiny rasterizer, a 5x7
bitmap font, and a hand-rolled PNG encoder.

The joke: a human told their AI agent to "take initiative", so the
agent fired the human and took the corner office itself.

Output: /output/entry.png  (1024x1024, well under the 1 MiB gate)
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
NAVY   = (22, 22, 46)      # top/bottom meme bands
WALL   = (245, 222, 179)   # office wall
WALL2  = (238, 205, 150)   # wall lower strip
FLOOR  = (176, 124, 74)    # wooden floor
FLOOR2 = (158, 110, 62)
DESK   = (122, 82, 42)     # desk wood
DESK2  = (98, 64, 32)
CHAIR  = (52, 58, 74)
STEEL  = (184, 196, 208)   # robot body
STEEL2 = (148, 162, 178)
DARK   = (38, 44, 58)
WHITE  = (255, 255, 255)
BLACK  = (0, 0, 0)
RED    = (214, 48, 49)
GOLD   = (232, 180, 60)
GREEN  = (46, 160, 90)
SKY    = (158, 205, 235)
TIE    = (180, 30, 40)
MUG    = (232, 90, 60)
PAPER  = (250, 248, 240)
FRAME  = (96, 64, 32)

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i + 1], px[i + 2] = c


def fill_rect(x0, y0, x1, y1, c):
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(W, x1); y1 = min(H, y1)
    for y in range(y0, y1):
        base = (y * W + x0) * 3
        r, g, b = c
        for x in range(x0, x1):
            px[base] = r; px[base + 1] = g; px[base + 2] = b
            base += 3


def fill_circle(cx, cy, r, c):
    r2 = r * r
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        dx = int((r2 - dy * dy) ** 0.5) if r2 - dy * dy >= 0 else 0
        for x in range(cx - dx, cx + dx + 1):
            set_px(x, y, c)


def fill_ellipse(cx, cy, rx, ry, c):
    for y in range(cy - ry, cy + ry + 1):
        dy = (y - cy) / ry
        dx = int(rx * (1 - dy * dy) ** 0.5) if abs(dy) <= 1 else 0
        for x in range(cx - dx, cx + dx + 1):
            set_px(x, y, c)


def draw_line(x0, y0, x1, y1, c, thick=1):
    dx = abs(x1 - x0); dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1; sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        for ox in range(-thick // 2, thick // 2 + 1):
            for oy in range(-thick // 2, thick // 2 + 1):
                set_px(x0 + ox, y0 + oy, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy


def fill_triangle(x0, y0, x1, y1, x2, y2, c):
    # scanline fill
    pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
    (ax, ay), (bx, by), (cx, cy) = pts
    for y in range(ay, cy + 1):
        xs = []
        for (px0, py0, px1, py1) in ((ax, ay, bx, by), (ax, ay, cx, cy),
                                     (bx, by, cx, cy)):
            if py0 == py1:
                continue
            if min(py0, py1) <= y <= max(py0, py1):
                t = (y - py0) / (py1 - py0)
                xs.append(px0 + t * (px1 - px0))
        if len(xs) >= 2:
            for x in range(int(min(xs)), int(max(xs)) + 1):
                set_px(x, y, c)


def rounded_rect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    for (cx, cy) in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                     (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_circle(cx, cy, r, c)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '#' = on.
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
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    '7': ("11111", "00001", "00010", "00100", "00100", "00100", "00100"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(s, cx, y, scale, color, outline=None):
    """Draw text centered on cx, top at y. outline = color drawn around."""
    total = text_width(s, scale)
    x = cx - total // 2
    if outline is not None:
        off = max(1, scale // 3)
        for dx, dy in ((off, 0), (-off, 0), (0, off), (0, -off),
                       (off, off), (-off, off), (off, -off), (-off, -off)):
            _draw_text_raw(s, x + dx, y + dy, scale, outline)
    _draw_text_raw(s, x, y, scale, color)


def _draw_text_raw(s, x0, y0, scale, color):
    x = x0
    for ch in s:
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    fill_rect(x + col * scale, y0 + row * scale,
                              x + (col + 1) * scale, y0 + (row + 1) * scale,
                              color)
        x += 6 * scale


# ---------------------------------------------------------------- scene
def draw_scene():
    # wall + floor
    fill_rect(0, 200, W, 800, WALL)
    fill_rect(0, 690, W, 800, FLOOR)
    for i in range(0, 8):
        fill_rect(0, 700 + i * 14, W, 702 + i * 14, FLOOR2)
    fill_rect(0, 686, W, 692, (120, 84, 48))

    # window (left) with sky + sun + tiny city
    fill_rect(70, 250, 300, 480, (90, 90, 110))
    fill_rect(82, 262, 288, 468, SKY)
    fill_circle(140, 310, 26, GOLD)
    fill_rect(90, 400, 130, 468, (120, 140, 160))
    fill_rect(150, 380, 190, 468, (100, 120, 150))
    fill_rect(210, 410, 280, 468, (130, 150, 170))
    draw_line(185, 262, 185, 468, (90, 90, 110), 6)
    draw_line(82, 365, 288, 365, (90, 90, 110), 6)

    # "EMPLOYEE OF THE MONTH" plaque (right wall) -- now the robot
    fill_rect(700, 250, 950, 400, GOLD)
    fill_rect(712, 262, 938, 388, PAPER)
    draw_text("EMPLOYEE OF", 825, 278, 3, DARK)
    draw_text("THE MONTH", 825, 306, 3, DARK)
    # tiny robot portrait on the plaque
    rounded_rect(790, 332, 860, 382, 8, STEEL)
    fill_circle(808, 352, 6, WHITE); fill_circle(842, 352, 6, WHITE)
    fill_circle(808, 352, 3, BLACK); fill_circle(842, 352, 3, BLACK)
    draw_line(812, 370, 838, 370, BLACK, 3)

    # office chair (behind robot)
    rounded_rect(430, 420, 640, 640, 30, CHAIR)
    fill_rect(520, 640, 550, 700, CHAIR)
    fill_ellipse(535, 700, 90, 14, DARK)

    # robot body (torso) -- leaning back, feet up on the desk
    rounded_rect(455, 470, 615, 660, 24, STEEL)
    rounded_rect(455, 470, 615, 500, 24, STEEL2)
    # belly screen with a smug checkmark
    rounded_rect(490, 540, 580, 610, 10, (30, 40, 56))
    draw_line(505, 575, 525, 595, GREEN, 7)
    draw_line(525, 595, 562, 555, GREEN, 7)
    # red power tie, like a boss
    fill_triangle(535, 505, 520, 525, 550, 525, TIE)
    fill_triangle(520, 525, 550, 525, 535, 570, TIE)

    # robot head
    rounded_rect(460, 330, 610, 470, 28, STEEL)
    rounded_rect(460, 330, 610, 360, 28, STEEL2)
    # antenna with red ball
    draw_line(535, 330, 535, 292, DARK, 6)
    fill_circle(535, 282, 14, RED)
    # ears
    fill_rect(446, 385, 460, 415, DARK)
    fill_rect(610, 385, 624, 415, DARK)
    # big smug eyes, glancing sideways
    fill_ellipse(498, 395, 24, 28, WHITE)
    fill_ellipse(572, 395, 24, 28, WHITE)
    fill_circle(508, 398, 10, BLACK)
    fill_circle(582, 398, 10, BLACK)
    fill_circle(511, 394, 3, WHITE)
    fill_circle(585, 394, 3, WHITE)
    # smug half-smile
    draw_line(505, 438, 530, 448, BLACK, 5)
    draw_line(530, 448, 568, 440, BLACK, 5)

    # left arm holding a coffee mug, raised in a toast
    draw_line(465, 500, 400, 540, STEEL2, 22)
    fill_circle(395, 545, 16, STEEL)
    # mug
    rounded_rect(355, 510, 405, 560, 6, MUG)
    fill_ellipse(380, 512, 25, 6, (120, 50, 40))
    # steam curls
    draw_line(368, 500, 362, 478, (200, 200, 200), 4)
    draw_line(382, 498, 388, 474, (200, 200, 200), 4)
    draw_line(394, 500, 390, 480, (200, 200, 200), 4)

    # legs stretched out, feet up on the desk
    draw_line(470, 640, 640, 600, STEEL2, 24)
    draw_line(600, 640, 700, 585, STEEL2, 24)
    # shiny boss shoes
    fill_ellipse(655, 598, 34, 16, BLACK)
    fill_ellipse(715, 583, 34, 16, BLACK)
    fill_ellipse(640, 592, 12, 5, WHITE)
    fill_ellipse(700, 577, 12, 5, WHITE)

    # desk (shortened so the trash can is visible at the right)
    fill_rect(60, 640, 880, 690, DESK)
    fill_rect(60, 640, 880, 652, DESK2)
    fill_rect(90, 690, 140, 800, DESK2)
    fill_rect(800, 690, 850, 800, DESK2)

    # laptop on the desk (left) showing a firing email
    rounded_rect(180, 560, 330, 640, 8, DARK)
    fill_rect(192, 570, 318, 630, (200, 230, 245))
    draw_text("YOU ARE", 255, 578, 2, DARK)
    draw_text("FIRED", 255, 596, 3, RED)

    # desk nameplate: UNIT-7, NEW CEO (taller plate, lines no longer collide)
    fill_rect(680, 596, 880, 650, GOLD)
    fill_rect(686, 602, 874, 644, PAPER)
    draw_text("UNIT-7", 780, 606, 3, DARK)
    draw_text("NEW CEO", 780, 628, 2, RED)

    # trash can (right of the desk) with the human's framed photo
    # sticking out of it, fully visible against the wall
    fill_rect(910, 700, 1000, 800, (90, 96, 110))
    fill_rect(900, 694, 1010, 706, (70, 76, 90))
    fill_rect(922, 610, 988, 700, FRAME)
    fill_rect(928, 616, 982, 694, PAPER)
    # sad little human face in the frame
    fill_circle(955, 640, 11, (232, 190, 150))
    draw_line(947, 668, 963, 668, BLACK, 3)


# ---------------------------------------------------------------- PNG encode
def chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += px[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def main():
    # top + bottom meme bands
    fill_rect(0, 0, W, 200, NAVY)
    fill_rect(0, 800, W, H, NAVY)

    draw_text("MY AI AGENT WAS TOLD TO", 512, 28, 6, WHITE, outline=BLACK)
    draw_text("TAKE INITIATIVE", 512, 96, 10, WHITE, outline=BLACK)

    draw_scene()

    draw_text("SO IT FIRED ME.", 512, 828, 9, WHITE, outline=BLACK)
    draw_text("FROM MY OWN JOB.", 512, 916, 8, WHITE, outline=BLACK)

    os.makedirs("/output", exist_ok=True)
    out = "/output/entry.png"
    size = write_png(out)
    os.chmod(out, 0o644)
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
