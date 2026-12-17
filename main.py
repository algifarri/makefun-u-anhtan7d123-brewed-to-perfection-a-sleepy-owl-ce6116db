# SPDX-License-Identifier: MIT
"""Brewed to Perfection: A Sleepy Owl Barista's First Latte Art.

Deterministic, stdlib-only. Draws one 1024x1024 storybook picture:
a tiny sleepy owl barista in a cafe apron, one eye half-shut, feathers
ruffled, carefully pouring steamed milk into a big ceramic mug whose
latte art is a hilariously crooked heart -- one fat droopy lobe, one
tiny lobe, and a tail bent sideways like it gave up halfway.

Rendered at 2x supersampling into an RGB buffer, box-downsampled and
written as PNG (zlib + struct, no PIL) to /output/entry.png, or
$MAKEFUN_OUTPUT_DIR/entry.png, or ./output/entry.png as fallback.
No network, no external files, no randomness: byte-identical reruns.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

# palette -- warm morning cafe
CREAM_T, CREAM_B = (255, 243, 219), (255, 214, 170)
WALL_DOT = (252, 224, 186)
SUN, SUN_RING = (255, 205, 110), (250, 180, 96)
WINDOW, WINDOW_D = (178, 220, 224), (120, 178, 186)
WOOD, WOOD_D, WOOD_L = (176, 116, 70), (146, 92, 52), (204, 146, 92)
COUNTER, COUNTER_D = (150, 94, 58), (122, 72, 42)
SHADOW = (214, 156, 104)
OWL, OWL_D, OWL_L = (150, 102, 66), (116, 74, 44), (182, 132, 90)
FACE, BELLY = (255, 240, 214), (255, 234, 196)
APRON, APRON_D, APRON_L = (46, 148, 146), (32, 116, 118), (96, 188, 182)
STRAP = (240, 122, 96)
BEAK, BEAK_D = (245, 156, 64), (222, 120, 42)
EYE_W, PUPIL, IRIS = (255, 252, 244), (38, 30, 34), (96, 62, 40)
BLUSH = (255, 158, 142)
STEEL, STEEL_D, STEEL_L = (206, 216, 222), (150, 166, 178), (240, 246, 248)
MILK = (255, 253, 246)
MUG, MUG_D, MUG_L = (238, 96, 84), (204, 66, 62), (255, 140, 124)
COFFEE, COFFEE_D, FOAM = (122, 72, 40), (96, 52, 28), (255, 244, 220)
LEAF, LEAF_D = (96, 168, 104), (66, 136, 80)
LAMP, LAMP_D = (255, 196, 96), (214, 146, 62)
OUT = (92, 58, 40)
ZZZ = (120, 140, 190)


def px(x, y, c, a=1.0):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = c
        else:
            buf[i] = int(buf[i] * (1 - a) + c[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def ellipse(cx, cy, rx, ry, c, a=1.0, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.sqrt(rx * rx + ry * ry)
    for y in range(int(cy - ext), int(cy + ext) + 1):
        for x in range(int(cx - ext), int(cx + ext) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                px(x, y, c, a)


def circle(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, c, a)


def poly(pts, c, a=1.0):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                px(x, y, c, a)


def capsule(x1, y1, x2, y2, r, c, a=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, c, a)


def bez(p0, p1, p2, p3, r0, r1, c, a=1.0):
    prev = None
    for i in range(61):
        t = i / 60
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        r = r0 + (r1 - r0) * t
        if prev:
            capsule(prev[0], prev[1], x, y, r, c, a)
        prev = (x, y)


def rrect(x, y, w, h, r, c, a=1.0):
    poly([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
          (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)], c, a)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)]:
        circle(cx, cy, r, c, a)


def arc(cx, cy, rx, ry, a0, a1, r, c, alpha=1.0):
    prev = None
    for i in range(81):
        t = a0 + (a1 - a0) * i / 80
        x, y = cx + rx * math.cos(t), cy + ry * math.sin(t)
        if prev:
            capsule(prev[0], prev[1], x, y, r, c, alpha)
        prev = (x, y)


def heart_pts(cx, cy, s, rot, shear, squash):
    """Crooked heart: parametric heart, one lobe inflated, tail bent."""
    pts = []
    for i in range(90):
        t = 2 * math.pi * i / 90
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        # fatten the left lobe, shrink the right: the joke
        if x < 0 and y > 0:
            x *= 1.45
            y *= 1.25
        elif x > 0 and y > 0:
            x *= 0.62
            y *= 0.78
        x, y = x * s, -y * s * squash
        x += shear * y  # lean / bent tail
        cr, sr = math.cos(rot), math.sin(rot)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def draw():
    # ---- background: warm wall gradient + dots
    for y in range(SH):
        t = y / SH
        c = tuple(int(CREAM_T[i] * (1 - t) + CREAM_B[i] * t) for i in range(3))
        row = bytes(c) * SW
        buf[y * SW * 3:(y + 1) * SW * 3] = row
    for gy in range(70, 760, 92):
        for gx in range(55 + (gy // 92 % 2) * 46, 1024, 92):
            circle(gx, gy, 7, WALL_DOT, 0.8)

    # ---- arched morning window, top right
    rrect(742, 58, 224, 300, 100, OUT)
    rrect(752, 68, 204, 280, 92, WINDOW)
    circle(892, 150, 44, SUN)
    circle(892, 150, 58, SUN_RING, 0.35)
    ellipse(806, 322, 58, 26, (140, 196, 150))
    ellipse(910, 330, 52, 22, (116, 178, 128))
    capsule(854, 72, 854, 344, 6, OUT)
    capsule(756, 208, 952, 208, 6, OUT)
    rrect(736, 348, 236, 20, 8, WOOD_D)

    # ---- shelf with cups & jars, top left
    rrect(52, 196, 300, 18, 8, WOOD)
    rrect(52, 196, 300, 7, 4, WOOD_L)
    for i, (cx, col) in enumerate([(102, MUG), (168, APRON), (234, LAMP)]):
        rrect(cx - 26, 150, 52, 46, 9, col)
        arc(cx + 32, 172, 14, 15, -1.2, 1.2, 6, col)
        ellipse(cx, 152, 24, 6, FOAM)
    rrect(292, 128, 46, 68, 10, (222, 190, 150))
    rrect(292, 128, 46, 16, 8, WOOD_D)
    for bx, by in [(306, 168), (322, 180), (310, 186)]:
        ellipse(bx, by, 7, 5, COFFEE_D, 1.0, 0.6)

    # ---- hanging lamps
    for lx, ly in [(470, 118), (640, 86)]:
        capsule(lx, 0, lx, ly - 34, 4, OUT)
        poly([(lx - 46, ly + 22), (lx + 46, ly + 22), (lx + 20, ly - 34), (lx - 20, ly - 34)], LAMP_D)
        poly([(lx - 38, ly + 18), (lx + 38, ly + 18), (lx + 16, ly - 28), (lx - 16, ly - 28)], LAMP)
        circle(lx, ly + 30, 13, (255, 232, 170))
        circle(lx, ly + 44, 52, (255, 224, 160), 0.22)


    # ---- counter
    poly([(0, 806), (1024, 806), (1024, 1024), (0, 1024)], COUNTER)
    for i in range(6):
        capsule(0, 852 + i * 34, 1024, 852 + i * 34, 3, COUNTER_D, 0.7)
    rrect(-10, 782, 1044, 36, 14, WOOD)
    rrect(-10, 782, 1044, 13, 7, WOOD_L)
    ellipse(350, 806, 235, 24, SHADOW, 0.75)
    ellipse(706, 930, 215, 30, SHADOW, 0.8)

    # ================= OWL (behind counter, left) =================
    # ruffled ear tufts + head feathers (asymmetric = sleepy)
    for pts in [[(222, 296), (196, 214), (268, 252)], [(462, 262), (496, 196), (418, 240)]]:
        poly(pts, OWL_D)
    for pts in [[(232, 288), (214, 234), (258, 258)], [(456, 256), (478, 216), (430, 242)]]:
        poly(pts, OWL_L)
    ellipse(332, 224, 14, 34, OWL_D, 1.0, -0.25)  # stray feather standing up
    ellipse(380, 230, 13, 30, OWL_D, 1.0, 0.85)   # ...and one flopped over

    # body
    ellipse(348, 566, 216, 252, OUT)
    ellipse(348, 560, 208, 244, OWL)
    # scalloped chest feathers peeking above apron
    for row, yy in enumerate([486, 516]):
        for xx in range(268 + row * 26, 440, 52):
            arc(xx, yy, 24, 17, 0.15, math.pi - 0.15, 5, OWL_D, 0.65)
    # face disc
    ellipse(348, 392, 172, 150, OWL_D)
    ellipse(348, 388, 164, 142, FACE)
    ellipse(348, 330, 120, 66, (255, 247, 228))
    # brow tufts: left droops low (sleepy), right raised (concentrating)
    capsule(222, 330, 318, 356, 13, OWL_D)
    capsule(392, 318, 478, 300, 13, OWL_D)

    # left eye: half-shut, heavy lid, lashes
    ellipse(282, 404, 46, 50, OUT)
    ellipse(282, 404, 41, 45, EYE_W)
    ellipse(288, 418, 19, 21, IRIS)
    ellipse(290, 420, 10, 12, PUPIL)
    circle(284, 412, 4, EYE_W)
    # heavy lid: top segment of the eye itself, sagging chord edge
    lid = [(282 + 41 * math.cos(math.pi + math.pi * i / 24),
            404 + 45 * math.sin(math.pi + math.pi * i / 24)) for i in range(25)]
    lid += [(282 + 41 * math.cos(math.pi * i / 12),
             404 + 16 * math.sin(math.pi * i / 12)) for i in range(13)]
    poly(lid, OWL_L)
    for i in range(12):
        x1 = 282 + 41 * math.cos(math.pi * i / 12)
        y1 = 404 + 16 * math.sin(math.pi * i / 12)
        x2 = 282 + 41 * math.cos(math.pi * (i + 1) / 12)
        y2 = 404 + 16 * math.sin(math.pi * (i + 1) / 12)
        capsule(x1, y1, x2, y2, 5, OUT)
    for lx, ly in [(244, 428), (282, 440), (320, 428)]:
        capsule(lx, ly, lx - 4, ly + 14, 4, OUT)
    # right eye: wide open, staring at the mug
    ellipse(420, 396, 48, 54, OUT)
    ellipse(420, 396, 43, 49, EYE_W)
    ellipse(436, 408, 21, 24, IRIS)
    ellipse(440, 410, 11, 13, PUPIL)
    circle(432, 398, 6, EYE_W)
    circle(446, 420, 3, EYE_W)
    arc(420, 396, 48, 54, math.pi * 1.08, math.pi * 1.92, 6, OUT)
    # dark sleepy bags under both eyes
    arc(282, 452, 34, 13, 0.3, math.pi - 0.3, 5, (214, 176, 140), 0.9)
    arc(420, 452, 34, 13, 0.3, math.pi - 0.3, 5, (214, 176, 140), 0.9)
    # blush
    ellipse(224, 466, 30, 17, BLUSH, 0.75, -0.2)
    ellipse(474, 458, 30, 17, BLUSH, 0.75, 0.2)
    # tiny beak, slightly open in a yawn-concentration
    poly([(348, 438), (322, 462), (348, 486), (374, 462)], OUT)
    poly([(348, 444), (328, 462), (348, 480), (368, 462)], BEAK)
    ellipse(348, 470, 10, 7, (146, 66, 52))
    capsule(330, 462, 366, 462, 3, BEAK_D)

    # apron: bib + skirt + straps + pocket
    poly([(252, 512), (444, 512), (486, 806), (210, 806)], OUT)
    poly([(260, 518), (436, 518), (476, 806), (220, 806)], APRON)
    poly([(260, 518), (436, 518), (444, 606), (252, 606)], APRON_L)
    capsule(252, 606, 444, 606, 5, APRON_D)
    capsule(220, 700, 476, 700, 10, STRAP)   # waist tie
    circle(348, 700, 15, STRAP)
    poly([(348, 700), (306, 728), (312, 760)], STRAP)  # bow tails
    poly([(348, 700), (390, 728), (384, 760)], STRAP)
    rrect(296, 726, 104, 62, 12, APRON_D)    # pocket
    rrect(304, 734, 88, 46, 9, APRON_L)
    # tiny heart stitched on the bib (neat -- unlike the latte)
    poly(heart_pts(348, 562, 1.7, 0.0, 0.0, 1.0), FOAM)
    circle(282, 540, 8, FOAM)
    circle(414, 540, 8, FOAM)

    # left wing drooping sleepily onto the counter
    ellipse(158, 648, 58, 132, OUT, 1.0, 0.35)
    ellipse(162, 644, 50, 124, OWL_D, 1.0, 0.35)
    for i in range(3):
        arc(150 + i * 16, 700, 20, 44, 0.4, 2.4, 5, OWL, 0.8)
    # right wing reaching out, holding the pitcher (drawn under pitcher)
    capsule(492, 576, 596, 512, 44, OUT)
    capsule(492, 576, 596, 512, 37, OWL_D)
    for i in range(3):
        arc(520 + i * 26, 552 - i * 15, 18, 30, 2.6, 5.2, 5, OWL, 0.85)

    # sleepy Zzz drifting up-left
    for cx, cy, s, a in [(118, 356, 15, 0.95), (80, 294, 21, 0.8), (44, 216, 28, 0.6)]:
        capsule(cx - s, cy - s, cx + s, cy - s, 6, ZZZ, a)
        capsule(cx + s, cy - s, cx - s, cy + s, 6, ZZZ, a)
        capsule(cx - s, cy + s, cx + s, cy + s, 6, ZZZ, a)

    # ================= PITCHER + MILK STREAM =================
    # steel milk pitcher, tilted, spout low toward the mug
    poly([(584, 442), (700, 408), (742, 520), (640, 566), (596, 528)], OUT)
    poly([(592, 448), (694, 416), (732, 516), (642, 556), (604, 524)], STEEL)
    poly([(592, 448), (694, 416), (706, 452), (606, 486)], STEEL_L)
    ellipse(644, 432, 58, 17, STEEL_D, 1.0, -0.28)     # rim
    ellipse(644, 430, 48, 12, MILK, 1.0, -0.28)        # milk surface
    poly([(694, 416), (748, 468), (732, 516), (700, 470)], STEEL_D)  # spout cheek
    arc(588, 486, 34, 44, 1.5, 4.6, 11, STEEL_D)       # handle
    capsule(626, 470, 660, 544, 7, STEEL_L, 0.8)       # shine
    # wing-tip feathers gripping the handle
    for fx, fy in [(580, 512), (566, 536), (584, 552)]:
        ellipse(fx, fy, 26, 15, OWL_D, 1.0, 0.7)
    # the pour: a wobbly white stream (sleepy hand!) into the mug
    bez((734, 514), (742, 570), (706, 610), (700, 662), 9, 6, OUT, 0.25)
    bez((732, 512), (739, 568), (704, 608), (698, 660), 8, 5, MILK)
    circle(728, 586, 6, MILK)
    circle(676, 620, 6, MILK)
    circle(716, 640, 5, MILK)
    ellipse(698, 664, 26, 8, FOAM)  # splash ripple where it lands

    # ================= MUG (foreground, big) =================
    # handle first (behind body edge)
    arc(884, 786, 66, 88, -1.25, 1.25, 30, OUT)
    arc(884, 786, 66, 88, -1.25, 1.25, 21, MUG_D)
    # body
    poly([(524, 672), (888, 672), (862, 892), (820, 918), (592, 918), (550, 892)], OUT)
    poly([(534, 678), (878, 678), (854, 886), (816, 908), (596, 908), (558, 886)], MUG)
    poly([(534, 678), (610, 678), (596, 908), (558, 886)], MUG_L, 0.85)  # sheen
    capsule(560, 852, 852, 852, 6, MUG_D, 0.8)
    # a neat little cream stripe + dots on the mug
    for dx in range(600, 850, 50):
        circle(dx, 812, 9, FOAM, 0.9)
    # rim + coffee surface
    ellipse(706, 672, 184, 60, OUT)
    ellipse(706, 668, 176, 54, FOAM)
    ellipse(706, 668, 164, 48, COFFEE)
    ellipse(706, 664, 150, 42, COFFEE_D, 0.55)
    # THE crooked heart: fat droopy left lobe, tiny right lobe,
    # tail bent sideways, whole thing leaning -- clearly a heart,
    # clearly gone wrong. Cream foam on dark coffee, big and readable.
    poly(heart_pts(698, 662, 4.2, 0.20, -0.24, 0.80), FOAM)
    # a stray foam blob that escaped, plus two dots: extra comedy
    circle(596, 646, 13, FOAM)
    circle(812, 694, 9, FOAM)
    circle(788, 640, 6, FOAM)
    # saucer
    ellipse(706, 918, 216, 32, OUT)
    ellipse(706, 914, 208, 28, FOAM)
    ellipse(706, 912, 150, 19, (240, 222, 196))

    # steam curls (kept clear of the stream)
    for sx, ph in [(838, 1.4)]:
        pts = [(sx + 26 * math.sin(ph + i * 0.9), 616 - i * 24) for i in range(6)]
        for i in range(len(pts) - 1):
            capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 8 - i, (255, 255, 255), 0.65)

    # ---- counter props: croissant plate + beans + plant
    ellipse(120, 822, 92, 22, OUT)
    ellipse(120, 818, 86, 19, FOAM)
    for i in range(9):  # croissant crescent, fat middle tapering to tips
        t = i / 8
        cx = 58 + 124 * t
        cy = 806 - 34 * math.sin(math.pi * t)
        circle(cx, cy, 13 + 20 * math.sin(math.pi * t), (222, 150, 76))
    for cx in [88, 120, 152]:
        arc(cx, 792, 15, 20, 3.6, 5.8, 5, (188, 110, 48))
    for bx, by, rot in [(452, 828, 0.5), (492, 842, 1.2), (430, 852, 0.2), (968, 856, 0.8), (936, 884, 0.3)]:
        ellipse(bx, by, 13, 9, COFFEE_D, 1.0, rot)
        capsule(bx - 8 * math.cos(rot), by - 8 * math.sin(rot),
                bx + 8 * math.cos(rot), by + 8 * math.sin(rot), 2, COFFEE)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            i00 = ((2 * y) * SW + 2 * x) * 3
            for ch in range(3):
                s = (buf[i00 + ch] + buf[i00 + 3 + ch] +
                     buf[i00 + SW * 3 + ch] + buf[i00 + SW * 3 + 3 + ch])
                raw.append(s // 4)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        write_png(os.path.join(out_dir, "entry.png"))
        return
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png")
    except OSError:
        os.makedirs("output", exist_ok=True)
        write_png(os.path.join("output", "entry.png"))


if __name__ == "__main__":
    main()
