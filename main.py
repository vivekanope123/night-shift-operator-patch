"""Night Shift Operator: a retro-futuristic mission patch.

Stdlib-only renderer (the grader image has no PIL): shapes are drawn
at 2x into an RGB buffer, box-downsampled to 1024x1024 for clean
edges, then encoded as PNG with zlib + struct. One bold emblem --
a cream robot operator with a glowing teal eye, crescent moon and
orange orbit ring -- inside stitched patch rings, lettered
NIGHT SHIFT / OPERATOR so it reads at sleeve size.
"""

import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = 1024 * S
NAVY = (13, 20, 48)
FIELD = (18, 30, 68)
CREAM = (245, 233, 200)
ORANGE = (240, 116, 44)
TEAL = (38, 196, 182)
INK = (8, 12, 30)

buf = bytearray(bytes(FIELD) * W * W)


def px(x, y, colour):
    if 0 <= x < W and 0 <= y < W:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(colour)


def rect(x0, y0, x1, y1, colour):
    for y in range(int(y0 * S), int(y1 * S)):
        row = y * W * 3
        seg = bytes(colour) * (int(x1 * S) - int(x0 * S))
        buf[row + int(x0 * S) * 3: row + int(x1 * S) * 3] = seg


def circle(cx, cy, r, colour):
    for y in range(int((cy - r) * S), int((cy + r) * S) + 1):
        dy = y / S - cy
        span = math.sqrt(max(0.0, r * r - dy * dy))
        rect(cx - span, y / S, cx + span, y / S + 1 / S, colour)


def ring(cx, cy, r_out, r_in, colour):
    for y in range(int((cy - r_out) * S), int((cy + r_out) * S) + 1):
        dy = y / S - cy
        outer = math.sqrt(max(0.0, r_out * r_out - dy * dy))
        if abs(dy) < r_in:
            inner = math.sqrt(r_in * r_in - dy * dy)
            rect(cx - outer, y / S, cx - inner, y / S + 1 / S, colour)
            rect(cx + inner, y / S, cx + outer, y / S + 1 / S, colour)
        else:
            rect(cx - outer, y / S, cx + outer, y / S + 1 / S, colour)


def rounded(x0, y0, x1, y1, r, colour):
    rect(x0 + r, y0, x1 - r, y1, colour)
    rect(x0, y0 + r, x1, y1 - r, colour)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, colour)


def thick_line(x0, y0, x1, y1, width, colour):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * S))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, colour)


def polygon(points, colour):
    ys = [p[1] for p in points]
    for yi in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yi / S
        hits = []
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if (ay <= y < by) or (by <= y < ay):
                hits.append(ax + (y - ay) * (bx - ax) / (by - ay))
        hits.sort()
        for a, b in zip(hits[::2], hits[1::2]):
            rect(a, y, b, y + 1 / S, colour)


FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    " ": ("00000",) * 7,
}


def glyph(ch, cx, cy, cell, colour):
    rows = FONT[ch]
    for r, row in enumerate(rows):
        for c, bit in enumerate(row):
            if bit == "1":
                rect(cx + (c - 2.5) * cell, cy + (r - 3.5) * cell,
                     cx + (c - 1.5) * cell, cy + (r - 2.5) * cell, colour)


def arc_text(text, radius, centre_angle, spread, cell, colour, flip=False):
    n = len(text)
    for i, ch in enumerate(text):
        step = spread * (i / (n - 1) - 0.5)
        ang = centre_angle - step if flip else centre_angle + step
        glyph(ch, 512 + radius * math.cos(ang), 512 + radius * math.sin(ang),
              cell, colour)


def straight_text(text, cx, cy, cell, colour):
    width = len(text) * 6 * cell
    for i, ch in enumerate(text):
        glyph(ch, cx - width / 2 + (i * 6 + 2.5) * cell, cy, cell, colour)


def draw():
    rect(0, 0, 1024, 1024, NAVY)
    # Patch rings: cream edge, orange stitch band, navy field.
    circle(512, 512, 486, CREAM)
    circle(512, 512, 462, ORANGE)
    circle(512, 512, 438, FIELD)
    ring(512, 512, 424, 418, TEAL)
    # Stitch dashes on the orange band.
    for i in range(72):
        a = i * math.tau / 72
        circle(512 + 450 * math.cos(a), 512 + 450 * math.sin(a), 5, NAVY)
    # Stars, fixed hand-placed so the field stays uncluttered.
    for x, y, r in ((215, 430, 6), (825, 560, 6), (255, 660, 5),
                    (775, 680, 5), (512, 150, 5)):
        circle(x, y, r, CREAM)
        thick_line(x - r * 2.2, y, x + r * 2.2, y, 3, CREAM)
        thick_line(x, y - r * 2.2, x, y + r * 2.2, 3, CREAM)
    # Crescent moon, upper right.
    circle(806, 386, 46, ORANGE)
    circle(832, 370, 42, FIELD)
    # Lettering arcs, sized to stay clear of the moon and rings.
    arc_text("NIGHT SHIFT", 366, -math.pi / 2, 1.62, 8, CREAM)
    arc_text("OPERATOR", 372, math.pi / 2, 1.30, 8, CREAM, flip=True)
    circle(210, 512, 10, ORANGE)
    circle(814, 512, 10, ORANGE)
    # Orbit ring behind the operator, tilted.
    for i in range(361):
        a = i * math.tau / 360
        x = 512 + 300 * math.cos(a)
        y = 520 + 118 * math.sin(a) - 52 * math.cos(a)
        if math.sin(a) < 0.25:            # back half only, head covers front
            circle(x, y, 9, ORANGE)
    circle(800, 452, 20, TEAL)            # satellite on the orbit
    circle(800, 452, 9, CREAM)
    # Body: teal uniform trapezoid with chest light and collar.
    polygon([(398, 800), (626, 800), (586, 668), (438, 668)], TEAL)
    polygon([(474, 668), (550, 668), (512, 706)], NAVY)
    circle(512, 780, 18, ORANGE)
    circle(512, 780, 8, CREAM)
    straight_text("03:00", 512, 736, 4, NAVY)
    # Head: cream rounded shell, navy face, mismatched glowing eyes.
    rounded(352, 356, 672, 676, 92, CREAM)
    rounded(386, 392, 638, 640, 66, INK)
    thick_line(512, 356, 512, 292, 14, CREAM)
    circle(512, 276, 27, ORANGE)
    circle(512, 276, 12, CREAM)
    circle(338, 516, 34, ORANGE)          # ear dials
    circle(686, 516, 34, ORANGE)
    circle(338, 516, 15, NAVY)
    circle(686, 516, 15, NAVY)
    circle(462, 500, 58, TEAL)            # big awake eye
    circle(462, 500, 30, INK)
    circle(480, 482, 13, CREAM)
    circle(580, 500, 30, ORANGE)          # small standby eye
    circle(580, 500, 14, INK)
    for i in range(4):                    # mouth grille
        rect(452 + i * 34, 592, 472 + i * 34, 618, TEAL)
    # Front of the orbit sweeps across the collar.
    for i in range(361):
        a = i * math.tau / 360
        if math.sin(a) >= 0.25:
            x = 512 + 300 * math.cos(a)
            y = 520 + 118 * math.sin(a) - 52 * math.cos(a)
            if y > 712:
                circle(x, y, 9, ORANGE)


def png_bytes():
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        for x in range(1024):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            raw += bytes(v // (S * S) for v in acc)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == (1024, 1024)
    assert len(data) <= 1024 * 1024, len(data)
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "entry.png"), "wb") as fh:
        fh.write(data)
    print("entry.png", len(data), "bytes, 1024x1024")


if __name__ == "__main__":
    main()
