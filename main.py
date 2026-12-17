"""World's Worst Alarm Clock: Wake the Cat — robo (GEMMA WORKS), 17 Dec 2026.

One caption-free picture, painted by this program alone (pure standard library:
a tiny supersampling rasteriser plus a hand-rolled PNG encoder, no network, no
assets). The gag reads in one glance: the sun is already high, the little red
alarm clock has shouted itself hoarse through a megaphone — one bell fallen off,
sweat flying, tongue out — and the huge orange cat has not even opened an eye.
It has simply draped a paw over its ear and gone on sleeping.
"""

import math
import os
import struct
import zlib
from pathlib import Path

SS = 2                 # supersampling factor, box-downsampled at the end
W = H = 1024
CW, CH = W * SS, H * SS
canvas = bytearray(CW * CH * 3)


def rgb(hex_color):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def put(x, y, color):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        canvas[i:i + 3] = bytes(color)


def fill_rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS)):
        base = y * CW * 3
        row = bytes(color) * (int(x1 * SS) - int(x0 * SS))
        canvas[base + int(x0 * SS) * 3: base + int(x1 * SS) * 3] = row


def fill_span(y, x0, x1, color):
    """Fill one supersampled row from x0 to x1 (canvas coordinates)."""
    y = int(y)
    if y < 0 or y >= CH:
        return
    x0, x1 = max(0, int(x0)), min(CW - 1, int(x1))
    if x1 < x0:
        return
    base = y * CW * 3
    canvas[base + x0 * 3: base + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    # Scanline form: for each row the rotated ellipse is one interval, solved
    # as a quadratic in dx. This keeps the whole painting a few seconds long,
    # comfortably inside the sandbox wall budget.
    cos_r, sin_r = math.cos(rot), math.sin(rot)
    reach = math.hypot(rx, ry)
    a_coef = (cos_r / rx) ** 2 + (sin_r / ry) ** 2
    for row in range(int((cy - reach) * SS), int((cy + reach) * SS) + 1):
        dy = row / SS - cy
        b_coef = 2 * dy * cos_r * sin_r * (1 / rx ** 2 - 1 / ry ** 2)
        c_coef = dy * dy * ((sin_r / rx) ** 2 + (cos_r / ry) ** 2) - 1
        disc = b_coef * b_coef - 4 * a_coef * c_coef
        if disc < 0:
            continue
        root = math.sqrt(disc)
        fill_span(row, (cx + (-b_coef - root) / (2 * a_coef)) * SS,
                  (cx + (-b_coef + root) / (2 * a_coef)) * SS, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def ring(cx, cy, r, width, color, a0=0.0, a1=2 * math.pi):
    steps = max(24, int(r * abs(a1 - a0)))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, color)


def capsule(x0, y0, x1, y1, width, color):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color)


def poly(points, color):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        py = y / SS
        nodes = []
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if (y0 <= py < y1) or (y1 <= py < y0):
                nodes.append(x0 + (py - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            fill_span(y, a * SS, b * SS, color)


def arc_line(cx, cy, rx, ry, a0, a1, width, color, rot=0.0):
    steps = max(16, int(max(rx, ry) * abs(a1 - a0)))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        u, v = rx * math.cos(a), ry * math.sin(a)
        px = cx + u * math.cos(rot) - v * math.sin(rot)
        py = cy + u * math.sin(rot) + v * math.cos(rot)
        if prev is not None:
            capsule(prev[0], prev[1], px, py, width, color)
        prev = (px, py)


def teardrop(cx, cy, r, color, tilt=0.0):
    circle(cx, cy + r * 0.35, r * 0.78, color)
    tip_x = cx + math.sin(tilt) * r * 1.5
    tip_y = cy - math.cos(tilt) * r * 1.5
    poly([(cx - r * 0.72, cy + r * 0.3), (cx + r * 0.72, cy + r * 0.3),
          (tip_x, tip_y)], color)


# Palette.
WALL_TOP, WALL_BOT = rgb("#ffe3b3"), rgb("#ffcf96")
FLOOR, FLOOR_LINE = rgb("#b5764a"), rgb("#9a5f39")
RUG, RUG_RING = rgb("#2e7f86"), rgb("#256a70")
SKY, SUN, HILL = rgb("#aee3f5"), rgb("#ffd23f"), rgb("#8fd18b")
WOOD = rgb("#8a5a34")
RED, RED_DARK, CREAM = rgb("#e23b3b"), rgb("#b32727"), rgb("#fff6e3")
GOLD, GOLD_DARK = rgb("#f7b731"), rgb("#d98e04")
INK = rgb("#33302e")
CAT, CAT_DARK, CAT_LIGHT = rgb("#f59a3c"), rgb("#d97706"), rgb("#ffd9a8")
PINK, WHITE = rgb("#ff9fb2"), rgb("#ffffff")
CUSHION, CUSHION_DARK = rgb("#7c5cbf"), rgb("#6547a8")
SWEAT = rgb("#57c7e8")
GREY = rgb("#9aa0a6")


def paint_room():
    for y in range(H):
        t = y / H
        color = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        fill_rect(0, y, W, y + 1, color)
    fill_rect(0, 768, W, H, FLOOR)
    for x in range(-200, W + 200, 170):
        capsule(x, 1024, x + 90, 768, 5, FLOOR_LINE)
    capsule(0, 768, W, 768, 8, FLOOR_LINE)
    ellipse(540, 888, 470, 108, RUG)
    ellipse(540, 888, 410, 86, RUG_RING)
    ellipse(540, 888, 352, 66, RUG)


def paint_window():
    # The sun is already high: this alarm is hours late and still losing.
    fill_rect(392, 64, 716, 384, WOOD)
    fill_rect(412, 84, 696, 364, SKY)
    for i in range(12):
        a = i * math.pi / 6
        capsule(612 + 58 * math.cos(a), 168 + 58 * math.sin(a),
                612 + 84 * math.cos(a), 168 + 84 * math.sin(a), 10, SUN)
    circle(612, 168, 52, SUN)
    fill_rect(392, 64, 716, 384, WOOD)
    fill_rect(412, 84, 544, 214, SKY)
    fill_rect(564, 84, 696, 214, SKY)
    fill_rect(412, 234, 544, 364, SKY)
    fill_rect(564, 234, 696, 364, SKY)
    circle(612, 168, 52, SUN)
    for i in range(12):
        a = i * math.pi / 6
        x0, y0 = 612 + 58 * math.cos(a), 168 + 58 * math.sin(a)
        x1, y1 = 612 + 84 * math.cos(a), 168 + 84 * math.sin(a)
        if 412 < x1 < 696 and 84 < y1 < 364 and not (544 < x1 < 564):
            capsule(x0, y0, x1, y1, 10, SUN)
    ellipse(470, 150, 52, 20, WHITE)
    ellipse(512, 138, 40, 24, WHITE)
    # Low hills, kept strictly inside the two bottom panes.
    for pane_x in (412, 564):
        hill = [(pane_x, 364)]
        for i in range(17):
            t = i / 16
            hill.append((pane_x + 132 * t,
                         364 - 44 * math.sin(t * math.pi) - 10 * math.sin(t * math.pi * 2)))
        hill.append((pane_x + 132, 364))
        poly(hill, HILL)
    fill_rect(392, 364, 716, 384, WOOD)
    fill_rect(380, 384, 728, 402, WOOD)


def paint_cat():
    # Cushion the cat has melted into.
    ellipse(706, 806, 308, 92, CUSHION_DARK)
    ellipse(706, 788, 308, 92, CUSHION)
    for x in (470, 590, 710, 830, 930):
        circle(x, 800, 13, CUSHION_DARK)
    # Tail curled round the front, striped, tip twitching in a dream.
    arc_line(706, 742, 292, 118, math.radians(18), math.radians(158), 52, CAT)
    for a_deg in (40, 66, 92, 118, 142):
        a = math.radians(a_deg)
        x, y = 706 + 292 * math.cos(a), 742 + 118 * math.sin(a)
        capsule(x - 8, y - 22, x + 8, y + 22, 15, CAT_DARK)
    ellipse(982, 792, 44, 30, CAT_LIGHT, rot=-0.5)
    # Body: one great orange loaf.
    ellipse(736, 692, 272, 168, CAT)
    ellipse(756, 742, 198, 104, CAT_LIGHT)
    for x, y, tilt in ((716, 548, 0.25), (800, 536, 0.1), (882, 556, -0.15),
                       (946, 604, -0.45)):
        capsule(x, y, x + 26 * tilt, y + 52, 16, CAT_DARK)   # back stripes
    # Hind paw poking out, toes up, utterly relaxed.
    ellipse(884, 812, 74, 40, CAT, rot=-0.25)
    for dx in (-38, -13, 13, 38):
        circle(884 + dx, 782, 17, CAT)
        circle(884 + dx, 780, 8, PINK)
    # Head resting on the cushion edge, facing the clock, clear of the megaphone.
    poly([(500, 548), (528, 438), (592, 522)], CAT)          # far ear
    poly([(518, 526), (534, 468), (568, 516)], PINK)
    circle(612, 618, 132, CAT)
    poly([(606, 500), (686, 420), (714, 536)], CAT)          # near ear
    poly([(632, 496), (680, 452), (696, 524)], PINK)
    ellipse(556, 672, 82, 58, CAT_LIGHT)                     # muzzle
    for x in (584, 628, 672):
        capsule(x, 498, x - 6, 540, 13, CAT_DARK)            # forehead stripes
    # Closed eye: one blissful curve. The other is under the paw.
    arc_line(552, 606, 34, 22, math.radians(15), math.radians(165), 11, INK)
    # Nose and a small, smug, sleeping smile.
    poly([(484, 646), (518, 646), (501, 668)], PINK)
    arc_line(501, 668, 30, 20, math.radians(20), math.radians(150), 8, INK)
    for dy in (-14, 0, 14):                                  # whiskers, drooping
        capsule(492, 662 + dy, 416, 678 + dy * 2, 5, WHITE)
    # The paw draped over the near ear: the whole review of the alarm clock.
    # Drawn with a darker underlay so it reads against the orange head.
    capsule(686, 726, 656, 556, 86, CAT_DARK)
    capsule(686, 726, 656, 556, 70, CAT)
    ellipse(650, 538, 54, 46, CAT_DARK, rot=0.4)
    ellipse(650, 538, 46, 38, CAT, rot=0.4)
    for dx in (-30, -10, 10, 30):
        capsule(650 + dx, 512, 650 + dx, 538, 7, CAT_DARK)
    # Sleep bubbles drifting up over the cat's back.
    for cx, cy, r in ((768, 438, 17), (812, 362, 26), (858, 272, 38)):
        ring(cx, cy, r, 7, SWEAT)
        circle(cx - r * 0.35, cy - r * 0.35, r * 0.22, WHITE)


def paint_clock():
    cx, cy = 228, 632
    # Legs: one planted, one buckling under the effort.
    capsule(cx - 62, cy + 128, cx - 92, cy + 216, 26, RED_DARK)
    capsule(cx + 58, cy + 128, cx + 44, cy + 188, 26, RED_DARK)
    capsule(cx + 44, cy + 188, cx + 104, cy + 222, 26, RED_DARK)
    ellipse(cx - 104, cy + 226, 42, 18, INK)
    ellipse(cx + 122, cy + 230, 42, 18, INK)
    # Bells on top, flopped outward in defeat; the hammer droops between them.
    capsule(cx - 84, cy - 114, cx - 128, cy - 166, 20, GREY)
    capsule(cx + 84, cy - 114, cx + 128, cy - 166, 20, GREY)
    ellipse(cx - 152, cy - 186, 64, 42, GOLD, rot=0.7)
    ellipse(cx - 168, cy - 208, 40, 22, GOLD_DARK, rot=0.7)
    ellipse(cx + 152, cy - 186, 64, 42, GOLD, rot=-0.7)
    ellipse(cx + 168, cy - 208, 40, 22, GOLD_DARK, rot=-0.7)
    capsule(cx, cy - 140, cx + 30, cy - 192, 14, GREY)       # bent hammer stem
    circle(cx + 38, cy - 198, 19, GREY)
    for dx, dy, flip in ((-206, -196, 1), (206, -196, -1)):
        arc_line(cx + dx, cy + dy, 22, 34,
                 math.radians(120 if flip > 0 else -60),
                 math.radians(240 if flip > 0 else 60),
                 8, GOLD_DARK)                               # shake lines by the bells
    # Body and face.
    circle(cx, cy, 152, RED)
    circle(cx, cy, 124, CREAM)
    for i in range(12):                                      # hour dots, no numerals
        a = i * math.pi / 6
        circle(cx + 104 * math.cos(a), cy + 104 * math.sin(a), 7, RED_DARK)
    # Hands thrown up at the top of the dial like tiny surrendering arms.
    capsule(cx, cy, cx - 58, cy - 74, 13, INK)
    capsule(cx, cy, cx + 74, cy - 52, 13, INK)
    circle(cx, cy, 13, RED_DARK)
    # Exhausted eyes, half-lidded, staring at the cat.
    for ex in (cx - 52, cx + 52):
        ellipse(ex, cy + 6, 27, 31, WHITE)
        circle(ex + 11, cy + 12, 12, INK)
        circle(ex + 15, cy + 7, 4, WHITE)
        poly([(ex - 30, cy - 30), (ex + 30, cy - 30), (ex + 30, cy - 2),
              (ex - 30, cy + 10)], CREAM)                    # heavy eyelid
        capsule(ex - 30, cy + 10, ex + 30, cy - 2, 7, INK)
    # Panting mouth, tongue out.
    ellipse(cx, cy + 74, 36, 27, rgb("#7a2e2e"))
    ellipse(cx + 6, cy + 96, 20, 26, PINK, rot=0.25)
    capsule(cx + 2, cy + 82, cx + 10, cy + 112, 5, rgb("#e56b84"))
    # Rosy, overheated cheeks.
    ellipse(cx - 92, cy + 52, 24, 15, PINK)
    ellipse(cx + 92, cy + 52, 24, 15, PINK)
    # Sweat flying off in every direction.
    for dx, dy, tilt in ((-182, -60, -0.9), (-196, 30, -1.2), (196, -110, 0.9),
                         (210, -20, 1.2), (-140, -238, -0.5), (150, -248, 0.5)):
        teardrop(cx + dx, cy + dy, 17, SWEAT, tilt=tilt)
    # One arm holds a megaphone aimed at the cat; the shout dies in dotted arcs.
    capsule(cx + 132, cy + 44, cx + 172, cy + 18, 24, RED_DARK)
    poly([(cx + 166, cy - 18), (cx + 166, cy + 54), (cx + 234, cy + 78),
          (cx + 234, cy - 42)], GOLD)
    ellipse(cx + 234, cy + 18, 16, 60, GOLD_DARK)
    ellipse(cx + 234, cy + 18, 9, 43, rgb("#8a5a00"))
    circle(cx + 174, cy + 18, 17, CREAM)                     # gripping hand
    for r, a1 in ((30, 0.7), (52, 0.55), (74, 0.42)):
        arc_line(cx + 240, cy + 18, r, r, -a1, a1, 9, GOLD_DARK)
    # The other arm dangles a snapped drumstick.
    capsule(cx - 138, cy + 40, cx - 182, cy + 112, 24, RED_DARK)
    circle(cx - 186, cy + 120, 17, CREAM)
    capsule(cx - 186, cy + 120, cx - 218, cy + 188, 11, WOOD)
    capsule(cx - 218, cy + 188, cx - 198, cy + 222, 11, WOOD)
    circle(cx - 194, cy + 230, 15, WOOD)


def paint_floor_props():
    # The fallen bell, cracked, beside a tipped coffee cup and a sprung spring:
    # everything this clock has tried, in a small heap of evidence.
    ellipse(118, 902, 62, 38, GOLD, rot=0.35)
    ellipse(96, 884, 36, 20, GOLD_DARK, rot=0.35)
    capsule(128, 868, 112, 900, 6, INK)
    capsule(112, 900, 140, 922, 6, INK)
    poly([(196, 884), (252, 884), (242, 934), (206, 934)], WHITE)
    arc_line(252, 908, 22, 20, math.radians(-80), math.radians(80), 9, WHITE)
    ellipse(272, 944, 46, 11, rgb("#6f4a2f"))                # spilled coffee
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((330 + 110 * t, 922 + 20 * math.sin(t * math.pi * 6) * (1 - t * 0.4)))
    for a, b in zip(pts, pts[1:]):
        capsule(a[0], a[1], b[0], b[1], 7, GREY)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for c in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3 + c
                    for dx in range(SS):
                        total += canvas[base + dx * 3]
                out[i + c] = total // (SS * SS)
    return bytes(out)


def write_png(path, pixels):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)
    return len(png)


def main():
    paint_room()
    paint_window()
    paint_cat()
    paint_clock()
    paint_floor_props()
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    size = write_png(out_dir / "entry.png", downsample())
    print(f"wrote entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
