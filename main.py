"""Night Shift Operator: a retro-futuristic mission patch.

Stdlib-only rasteriser (2x supersampling, hand-drawn 5x7 bitmap type)
encoded as a 1024x1024 PNG with zlib/struct. No image libraries.
"""
import math
import os
import struct
import zlib
from pathlib import Path

SS = 2
W = H = 1024
CW, CH = W * SS, H * SS
canvas = bytearray(CW * CH * 3)


def rect(x0, y0, x1, y1, colour):
    x0, y0, x1, y1 = (int(v * SS) for v in (x0, y0, x1, y1))
    row = bytes(colour) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CH, y1)):
        i = (y * CW + max(0, x0)) * 3
        canvas[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, colour):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < CH:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        x0, x1 = max(0, int(cx - half)), min(CW, int(cx + half))
        i = (y * CW + x0) * 3
        canvas[i:i + (x1 - x0) * 3] = bytes(colour) * (x1 - x0)


def circle(cx, cy, r, colour):
    ellipse(cx, cy, r, r, colour)


def polygon(points, colour):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(CH, int(max(ys)) + 1)):
        nodes = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            x0, x1 = max(0, int(a)), min(CW, int(b))
            i = (y * CW + x0) * 3
            canvas[i:i + (x1 - x0) * 3] = bytes(colour) * (x1 - x0)


def line(x1, y1, x2, y2, width, colour):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for s in range(steps + 1):
        t = s / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, colour)


def rrect(x0, y0, x1, y1, r, colour):
    rect(x0 + r, y0, x1 - r, y1, colour)
    rect(x0, y0 + r, x1, y1 - r, colour)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, colour)


# Hand-drawn 5x7 bitmap capitals (only the glyphs the patch needs)
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    " ": ("00000",) * 7,
    "*": ("00100", "10101", "01110", "11111", "01110", "10101", "00100"),
}


def text_centred(cx, cy, s, scale, colour):
    width = len(s) * 6 * scale - scale
    x = cx - width / 2
    for ch in s:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(x + col_i * scale, cy + row_i * scale,
                         x + (col_i + 1) * scale, cy + (row_i + 1) * scale,
                         colour)
        x += 6 * scale


# Screen-print palette: ink navy, cream, signal orange, brass
INK = (16, 24, 48)
NAVY = (24, 38, 78)
CREAM = (246, 236, 208)
ORANGE = (240, 110, 52)
GOLD = (238, 182, 76)
TEAL = (62, 170, 164)
RED = (214, 70, 62)


def star(cx, cy, r, colour):
    polygon([(cx, cy - r), (cx + r * 0.24, cy - r * 0.24),
             (cx + r, cy), (cx + r * 0.24, cy + r * 0.24),
             (cx, cy + r), (cx - r * 0.24, cy + r * 0.24),
             (cx - r, cy), (cx - r * 0.24, cy - r * 0.24)], colour)


def scene():
    rect(0, 0, W, H, (10, 14, 32))                     # backdrop cloth
    for x in range(0, W, 64):                          # faint weave
        rect(x, 0, x + 2, H, (14, 20, 42))
    # patch body: cream merrowed edge, navy field
    circle(512, 512, 472, CREAM)
    circle(512, 512, 448, ORANGE)
    circle(512, 512, 428, NAVY)
    # stitched dashes around the rim
    for s in range(72):
        a = 2 * math.pi * s / 72
        if s % 2 == 0:
            circle(512 + 460 * math.cos(a), 512 + 460 * math.sin(a), 7, NAVY)
    # starfield inside the field
    stars = ((250, 300, 16), (770, 280, 13), (180, 480, 11), (850, 470, 15),
             (300, 210, 10), (700, 190, 10), (880, 640, 11), (150, 650, 12),
             (640, 300, 8), (380, 300, 8))
    for x, y, r in stars:
        star(x, y, r, CREAM)
    # retro striped sun / moon rising behind the operator
    circle(512, 520, 252, GOLD)
    circle(512, 520, 252, GOLD)
    for i, y in enumerate(range(520, 772, 42)):
        rect(260, y, 764, y + 12 + i * 3, NAVY)         # screen-print stripes
    circle(512, 520, 252, GOLD) if False else None
    # crescent moon, top right of the field
    circle(758, 356, 58, CREAM)
    circle(786, 340, 50, NAVY)
    star(716, 300, 18, GOLD)

    # --- the operator: helmeted robot head, bold silhouette ---
    # shoulders / suit
    polygon([(330, 800), (694, 800), (640, 640), (384, 640)], TEAL)
    polygon([(452, 800), (572, 800), (548, 668), (476, 668)], CREAM)
    circle(512, 706, 28, ORANGE)                        # chest insignia
    star(512, 706, 19, CREAM)
    # helmet dome
    circle(512, 470, 196, CREAM)
    circle(512, 470, 196, CREAM)
    ellipse(512, 486, 158, 150, INK)                    # visor
    ellipse(458, 420, 70, 40, (52, 74, 120))            # visor sheen
    # glowing eyes: calm, awake, on shift
    ellipse(452, 486, 30, 40, GOLD)
    ellipse(572, 486, 30, 40, GOLD)
    circle(462, 472, 10, CREAM)
    circle(582, 472, 10, CREAM)
    # small determined smile + headset mic
    for s in range(31):
        a = math.pi * (0.15 + 0.7 * s / 30)
        circle(512 + 46 * math.cos(a), 536 + 30 * math.sin(a), 7, CREAM)
    line(640, 560, 586, 606, 12, ORANGE)
    circle(580, 610, 14, ORANGE)
    # ear cups + antenna with signal rings
    rrect(296, 430, 348, 540, 24, ORANGE)
    rrect(676, 430, 728, 540, 24, ORANGE)
    line(512, 284, 512, 240, 12, CREAM)
    circle(512, 228, 16, RED)
    for r in (34, 54):
        for s in range(25):
            a = math.pi * (-0.85 + 0.7 * s / 24)
            circle(512 + r * math.cos(a), 228 + r * math.sin(a), 6, GOLD)
            a2 = math.pi - a
            circle(512 + r * math.cos(a2), 228 + r * math.sin(a2), 6, GOLD)
    # orbit swoosh sweeping low across the suit, clear of the face
    for s in range(121):
        t = s / 120
        x = 140 + 744 * t
        y = 742 - 130 * math.sin(math.pi * t) + 40 * t
        circle(x, y, 9, ORANGE)
    circle(884, 776, 20, GOLD)                          # satellite bead
    star(884, 776, 12, INK)

    # --- lettering banners ---
    rrect(232, 108, 792, 196, 40, ORANGE)
    rrect(232, 108, 792, 196, 40, ORANGE)
    text_centred(512, 126, "NIGHT SHIFT", 7, INK)
    rrect(262, 826, 762, 914, 40, CREAM)
    text_centred(512, 844, "OPERATOR", 7, NAVY)
    star(408, 730, 18, GOLD)                            # shoulder stars
    star(616, 730, 18, GOLD)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            i00 = ((2 * y) * CW + 2 * x) * 3
            i01, i10 = i00 + 3, i00 + CW * 3
            i11 = i10 + 3
            for k in range(3):
                raw.append((canvas[i00 + k] + canvas[i01 + k] +
                            canvas[i10 + k] + canvas[i11 + k]) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    path.write_bytes(png)
    return len(png)


def main() -> None:
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    scene()
    size = write_png(out_dir / "entry.png")
    assert size <= 1_048_576, size


if __name__ == "__main__":
    main()
