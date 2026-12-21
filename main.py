#!/usr/bin/env python3
"""One Image: A Snowman Waiting in Line for Hot Coffee.

Pure-stdlib rasterizer (no PIL): draws a cozy cafe scene at 2x and
box-downsamples to a 1024x1024 PNG, hand-encoded with zlib+struct.
A snowman queues behind a kid and a penguin at the coffee counter,
empty mug held out, quietly melting into a puddle while he waits --
for the one drink that could finish him off.
Writes $OUTPUT_DIR/entry.png (default /output/entry.png).
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024 * SS      # internal canvas
buf = bytearray(W * H * 3)


def _span(y, x0, x1, c):
    """Solid horizontal span in internal pixels."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def _blend_span(y, x0, x1, c, a):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    ia = 1.0 - a
    for x in range(x0, x1 + 1):
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * ia + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * ia + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * ia + c[2] * a)


# All drawing helpers below take 1024-space coordinates.

def rect(x, y, w, h, c, alpha=1.0):
    x0, x1 = int(x * SS), int((x + w) * SS) - 1
    for yy in range(int(y * SS), int((y + h) * SS)):
        if alpha >= 1.0:
            _span(yy, x0, x1, c)
        else:
            _blend_span(yy, x0, x1, c, alpha)


def ellipse(cx, cy, rx, ry, c, alpha=1.0):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        dy = (yy / SS - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        x0, x1 = int((cx - dx) * SS), int((cx + dx) * SS)
        if alpha >= 1.0:
            _span(yy, x0, x1, c)
        else:
            _blend_span(yy, x0, x1, c, alpha)


def circle(cx, cy, r, c, alpha=1.0):
    ellipse(cx, cy, r, r, c, alpha)


def rrect(x, y, w, h, r, c, alpha=1.0):
    r = min(r, w / 2, h / 2)
    rect(x + r, y, w - 2 * r, h, c, alpha)
    rect(x, y + r, w, h - 2 * r, c, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c, alpha)


def poly(points, c, alpha=1.0):
    ys = [p[1] for p in points]
    n = len(points)
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            if alpha >= 1.0:
                _span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), c)
            else:
                _blend_span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), c, alpha)


def line(x0, y0, x1, y1, w, c, alpha=1.0):
    """Thick round-capped line via stamped circles."""
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / max(1.0, w / 3)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c, alpha)


def arc(cx, cy, r, a0, a1, w, c, alpha=1.0):
    """Arc stroke; angles in degrees, 0 = +x, growing clockwise (y down)."""
    steps = max(2, int(abs(a1 - a0) / 3))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c, alpha)
        prev = p


def vgrad(x, y, w, h, top, bottom):
    bands = max(1, int(h // 6))
    for i in range(bands):
        t = i / max(1, bands - 1)
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        rect(x, y + h * i / bands, w, h / bands + 1, c)


FONT = {
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
}


def text(s, x, y, scale, c):
    cx = x
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rrect(cx + col * scale, y + row * scale,
                          scale + 1, scale + 1, scale * 0.35, c)
        cx += 6 * scale
    return cx - scale


# Palette
CREAM = (249, 231, 200)
PEACH = (243, 211, 161)
FLOOR_T = (192, 133, 82)
FLOOR_B = (169, 111, 62)
WOOD_D = (110, 69, 37)
WOOD = (150, 99, 58)
WOOD_L = (178, 125, 76)
BOARD = (46, 74, 62)
CHALK = (245, 234, 210)
SKY_T = (111, 159, 208)
SKY_B = (188, 217, 242)
SNOW = (255, 255, 255)
SNOW_SH = (199, 224, 240)
ICE = (169, 211, 234)
RED = (214, 69, 69)
RED_D = (178, 48, 48)
TEAL = (46, 139, 139)
TEAL_D = (34, 106, 110)
MUSTARD = (224, 163, 62)
NAVY = (43, 58, 85)
ORANGE = (240, 133, 44)
COAL = (38, 36, 40)
PINK = (244, 164, 164)
SKIN = (242, 196, 155)
BROWN = (90, 56, 32)
COFFEE = (74, 44, 26)
STEEL = (74, 79, 87)
GOLD = (242, 193, 78)


def draw_room():
    vgrad(0, 0, 1024, 772, CREAM, PEACH)
    vgrad(0, 772, 1024, 252, FLOOR_T, FLOOR_B)
    rect(0, 758, 1024, 16, WOOD_L)                      # baseboard
    for i in range(9):                                  # floor planks
        x = 40 + i * 125
        line(x, 776, x - 55, 1024, 4, (150, 96, 54), 0.55)
    line(0, 880, 1024, 880, 3, (150, 96, 54), 0.4)
    line(0, 960, 1024, 960, 3, (150, 96, 54), 0.35)

    # --- arched window onto the snow he came in from ---
    wx, wy, ww = 56, 150, 260
    rect(wx - 14, wy - 6, ww + 28, 424, WOOD_D)
    circle(wx + ww / 2, wy, ww / 2 + 14, WOOD_D)
    vgrad(wx, wy, ww, 404, SKY_T, SKY_B)
    circle(wx + ww / 2, wy, ww / 2, SKY_T)
    circle(252, 196, 27, (250, 243, 214))               # moon
    circle(240, 188, 23, SKY_T)
    for tx, ts in ((104, 1.0), (150, 0.72)):            # pines
        for j in range(3):
            tw = (64 - j * 15) * ts
            ty = 512 - j * 52 * ts
            poly([(tx - tw / 2, ty), (tx + tw / 2, ty),
                  (tx, ty - 78 * ts)], (43, 92, 96))
        rect(tx - 5 * ts, 508, 10 * ts, 26 * ts, BROWN)
    ellipse(186, 552, 128, 28, SNOW)                    # snowdrift
    ellipse(138, 544, 72, 22, (238, 247, 253))
    seed = 1234567                                      # falling snow
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sx = wx + 12 + seed % (ww - 24)
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        sy = wy - 96 + seed % 600
        if sy < wy and (sx - 186) ** 2 + (sy - wy) ** 2 > 118 ** 2:
            continue
        circle(sx, sy, 2.5 + seed % 4, SNOW, 0.9)
    rect(wx + ww / 2 - 6, wy - 118, 12, 472, WOOD_D)    # mullions
    rect(wx, 338, ww, 12, WOOD_D)
    ellipse(104, 534, 40, 24, SNOW, 0.45)               # frost
    ellipse(274, 538, 36, 22, SNOW, 0.4)
    rrect(wx - 26, 556, ww + 52, 26, 8, WOOD)           # sill
    # tiny plant on the sill, clear of the snowman's head
    poly([(76, 556), (110, 556), (104, 524), (82, 524)], (196, 96, 64))
    for a in (-50, -25, 0, 25, 50):
        ex = 93 + 30 * math.sin(math.radians(a))
        ey = 524 - 34 * math.cos(math.radians(a))
        line(93, 526, ex, ey, 7, (74, 140, 84))
        circle(ex, ey, 9, (90, 160, 98))

    # --- wall clock: he has been waiting a while ---
    circle(470, 222, 52, WOOD_D)
    circle(470, 222, 44, (253, 248, 235))
    for i in range(12):
        a = math.radians(i * 30)
        circle(470 + 36 * math.sin(a), 222 - 36 * math.cos(a), 3, BROWN)
    line(470, 222, 470, 192, 7, COAL)
    line(470, 222, 494, 234, 6, COAL)
    circle(470, 222, 6, RED)

    # --- pendant lamp + string lights ---
    ellipse(470, 150, 158, 116, (255, 214, 140), 0.16)
    ellipse(470, 150, 104, 76, (255, 220, 150), 0.16)
    line(470, 0, 470, 92, 5, COAL)
    poly([(416, 148), (524, 148), (492, 92), (448, 92)], MUSTARD)
    poly([(416, 148), (524, 148), (516, 132), (424, 132)], (196, 134, 44))
    circle(470, 152, 17, (255, 236, 180))
    for x0, x1, sag in ((320, 650, 46), (650, 1024, 40)):
        for i in range(13):
            t = i / 12
            x = x0 + (x1 - x0) * t
            y = 26 + sag * 4 * t * (1 - t)
            if i:
                line(px_, py_, x, y, 3, (120, 84, 52))
            px_, py_ = x, y
            if 0 < i < 12:
                circle(x, y + 10, 13, (255, 198, 96), 0.4)
                circle(x, y + 10, 6.5, (255, 214, 118))


def draw_counter():
    # --- menu board ---
    rrect(636, 76, 340, 222, 14, WOOD_D)
    rrect(650, 90, 312, 194, 10, BOARD)
    text("COFFEE", 700, 112, 7, CHALK)
    line(700, 176, 912, 176, 4, CHALK, 0.7)
    # chalk cup icon
    rrect(700, 202, 54, 40, 7, CHALK)
    rrect(706, 208, 42, 28, 5, BOARD)
    arc(762, 222, 13, -80, 80, 6, CHALK)
    for sx in (716, 734):
        arc(sx, 192, 9, 200, 340, 4, CHALK, 0.85)
    for i, wlen in enumerate((118, 92, 106)):           # menu lines
        rrect(806, 204 + i * 26, wlen, 9, 4, CHALK, 0.75)
        circle(944, 208 + i * 26, 5, CHALK, 0.75)

    # framed coffee-bean picture
    rrect(656, 336, 104, 104, 8, WOOD_D)
    rrect(666, 346, 84, 84, 6, (250, 240, 218))
    ellipse(708, 388, 27, 34, (122, 76, 42))
    arc(708, 388, 30, 100, 260, 6, (250, 240, 218))

    # --- counter body ---
    rect(596, 560, 428, 322, WOOD)
    for i in range(9):
        rect(626 + i * 46, 574, 5, 292, (128, 82, 46))
    rect(596, 848, 428, 34, WOOD_D)
    rrect(578, 526, 446, 40, 10, WOOD_D)                # counter top
    rect(578, 526, 446, 10, WOOD_L)

    # pastry dome
    ellipse(668, 528, 56, 10, (210, 220, 226))
    for cx, cy in ((640, 512), (672, 506), (700, 514)):
        ellipse(cx, cy, 24, 15, (222, 154, 78))
        arc(cx, cy - 2, 15, 180, 360, 5, (196, 122, 54))
    arc(668, 528, 54, 180, 360, 5, (225, 238, 244), 0.9)
    ellipse(668, 490, 50, 38, (225, 240, 248), 0.28)
    circle(668, 468, 8, STEEL)

    # espresso machine
    rrect(894, 414, 130, 114, 12, STEEL)
    rrect(894, 414, 130, 26, 12, (58, 62, 70))
    circle(928, 462, 13, (240, 240, 235))
    line(928, 462, 936, 454, 4, RED)
    rect(950, 452, 44, 12, (58, 62, 70))
    rect(962, 464, 10, 22, (40, 42, 48))
    rrect(948, 492, 38, 30, 6, SNOW)                    # cup under spout
    ellipse(967, 494, 17, 5, COFFEE)
    for sx in (960, 976):
        arc(sx, 478, 7, 200, 340, 4, SNOW, 0.8)
    rect(894, 516, 130, 12, (58, 62, 70))

    # --- THE prize: big steaming mug on the counter ---
    arc(858, 492, 27, -75, 75, 13, RED_D)               # handle
    rrect(742, 448, 112, 84, 16, RED)
    rrect(742, 448, 112, 22, 11, RED_D)
    ellipse(798, 452, 50, 13, COFFEE)
    ellipse(782, 450, 20, 6, (140, 96, 60))             # crema swirl
    circle(782, 496, 15, SNOW)                          # heart on mug
    circle(814, 496, 15, SNOW)
    poly([(768, 502), (828, 502), (798, 534)], SNOW)
    for sx, ph in ((772, 0), (798, 14), (824, 0)):      # steam curls
        pts = [(sx + 13 * math.sin((428 - y + ph) / 26), y)
               for y in range(428, 356, -8)]
        for p, q in zip(pts, pts[1:]):
            line(p[0], p[1], q[0], q[1], 9, SNOW, 0.55)
    # heart-shaped steam puff above
    circle(780, 330, 24, SNOW, 0.92)
    circle(820, 330, 24, SNOW, 0.92)
    poly([(758, 338), (842, 338), (800, 392)], SNOW, 0.92)


def draw_penguin():
    """Front of the queue, already at the counter, cup in flipper."""
    ellipse(748, 914, 78, 13, (120, 76, 44), 0.35)
    ellipse(714, 902, 28, 12, ORANGE)
    ellipse(784, 902, 28, 12, ORANGE)
    ellipse(748, 798, 74, 104, NAVY)
    ellipse(758, 828, 50, 76, SNOW)
    line(690, 756, 660, 830, 27, NAVY)                  # left flipper
    line(804, 770, 840, 810, 25, NAVY)                  # right flipper
    rrect(826, 784, 42, 36, 7, SNOW)                    # takeaway cup
    rect(826, 796, 42, 12, MUSTARD)
    rrect(824, 778, 46, 10, 4, (210, 210, 210))
    arc(847, 764, 8, 200, 340, 4, SNOW, 0.85)
    circle(748, 700, 54, NAVY)                          # head
    for dx in (-14, 0, 14):                             # tuft
        line(748 + dx, 652, 748 + dx * 1.7, 628, 6, NAVY)
    ellipse(758, 714, 42, 38, SNOW)                     # face
    circle(768, 700, 6.5, COAL)
    circle(796, 698, 6.5, COAL)
    circle(766, 697, 2.2, SNOW)
    circle(794, 695, 2.2, SNOW)
    poly([(784, 712), (820, 723), (782, 733)], ORANGE)  # beak
    ellipse(754, 728, 13, 8, PINK, 0.7)
    poly([(748, 758), (720, 744), (720, 772)], RED)     # bow tie
    poly([(748, 758), (776, 744), (776, 772)], RED)
    circle(748, 758, 8, RED_D)


def draw_kid():
    """Middle of the queue, coin ready, bouncing with impatience."""
    ellipse(600, 930, 76, 13, (120, 76, 44), 0.35)
    ellipse(566, 918, 27, 13, BROWN)                    # boots
    ellipse(624, 918, 27, 13, BROWN)
    rrect(546, 740, 108, 172, 36, TEAL)                 # coat
    rect(546, 884, 108, 16, TEAL_D)
    rect(546, 824, 108, 15, TEAL_D)                     # belt
    line(600, 752, 600, 884, 5, TEAL_D)
    for by in (772, 800, 856):
        circle(616, by, 6, GOLD)
    line(556, 778, 528, 844, 25, TEAL)                  # left arm
    circle(526, 856, 17, RED)                           # mitten
    line(640, 774, 682, 722, 26, TEAL)                  # right arm up
    circle(688, 714, 17, RED)
    circle(696, 680, 20, GOLD)                          # coin, ready to pay
    arc(696, 680, 13, 0, 360, 4, (214, 160, 50))
    circle(696, 680, 5, (214, 160, 50))
    circle(600, 700, 50, SKIN)                          # head
    ellipse(600, 658, 56, 40, MUSTARD)                  # hat dome
    ellipse(600, 704, 47, 43, SKIN)
    rrect(544, 646, 112, 25, 11, (196, 134, 44))        # hat band
    rrect(546, 664, 20, 42, 9, (196, 134, 44))          # earflaps
    rrect(634, 664, 20, 42, 9, (196, 134, 44))
    circle(600, 610, 18, RED)                           # pompom
    ellipse(600, 750, 47, 16, (240, 120, 90))           # scarf
    rrect(624, 756, 27, 58, 11, (240, 120, 90))
    line(624, 792, 651, 792, 6, (214, 96, 70))
    circle(622, 694, 6, COAL)                           # eyes, on the prize
    circle(648, 692, 6, COAL)
    circle(620, 691, 2, SNOW)
    circle(646, 689, 2, SNOW)
    arc(632, 706, 14, 15, 105, 5, BROWN)                # smile
    ellipse(608, 716, 12, 8, PINK, 0.75)
    circle(640, 704, 4, (232, 172, 128))


def draw_snowman():
    """Back of the queue and the hero: hopeful, patient, melting."""
    # wet footprints trailing in from the door
    ellipse(58, 974, 32, 9, ICE, 0.65)
    ellipse(132, 960, 30, 9, ICE, 0.7)
    # the puddle he is slowly becoming
    ellipse(298, 958, 192, 31, ICE, 0.9)
    ellipse(290, 954, 140, 20, (196, 226, 244), 0.9)
    ellipse(298, 950, 84, 12, (222, 240, 250), 0.9)
    ellipse(298, 940, 150, 12, (120, 76, 44), 0.13)     # ground shadow

    # body + head, blue crescent shading on the lower right
    ellipse(294, 822, 168, 146, SNOW_SH)
    ellipse(282, 808, 160, 140, SNOW)
    ellipse(320, 580, 112, 112, SNOW_SH)
    ellipse(308, 566, 108, 108, SNOW)
    ellipse(258, 508, 38, 25, (240, 248, 253), 0.55)    # head highlight
    for bx, by in ((298, 742), (294, 802), (292, 860)):  # coal buttons
        circle(bx, by, 11, COAL)
        circle(bx - 3, by - 3, 3, (110, 110, 118))

    # twig arms: left waving hopefully, right holding out his empty mug
    line(172, 754, 98, 678, 11, BROWN)
    for fx, fy in ((68, 640), (92, 630), (120, 642)):
        line(98, 678, fx, fy, 7, BROWN)
    line(426, 738, 498, 684, 11, BROWN)
    arc(492, 668, 17, 90, 270, 9, TEAL_D)               # mug handle
    rrect(490, 638, 68, 58, 11, TEAL)                   # the empty mug
    ellipse(524, 642, 31, 10, TEAL_D)
    ellipse(524, 642, 24, 6.5, (28, 58, 62))            # nothing in it yet
    for a in range(0, 360, 60):                         # snowflake on mug
        ex = 524 + 13 * math.cos(math.radians(a))
        ey = 670 + 13 * math.sin(math.radians(a))
        line(524, 670, ex, ey, 4, SNOW)
    circle(524, 670, 4, SNOW)
    for fx, fy in ((486, 652), (480, 676), (488, 698)):  # twig fingers
        line(498, 684, fx, fy, 6, BROWN)

    # scarf
    poly([(350, 688), (408, 694), (402, 806), (374, 788), (348, 808)],
         RED)
    for sy in (724, 758):
        line(352, sy, 404, sy + 4, 9, (250, 226, 200))
    for fx in (356, 372, 388):
        line(fx, 800, fx - 2, 822, 6, RED_D)
    ellipse(302, 668, 106, 34, RED)
    ellipse(302, 658, 100, 27, (226, 84, 84))
    for sx in (232, 282, 332, 378):
        arc(sx, 664, 24, 30, 150, 8, (250, 226, 200), 0.85)

    # earmuffs
    arc(308, 566, 110, 185, 355, 14, TEAL_D)
    circle(202, 574, 37, TEAL)
    circle(202, 574, 23, TEAL_D)
    circle(414, 566, 33, TEAL)
    circle(414, 566, 20, TEAL_D)

    # face: eyes fixed on the coffee, brows up, small brave smile
    arc(338, 522, 17, 200, 330, 6, COAL)
    arc(388, 518, 17, 210, 340, 6, COAL)
    circle(342, 542, 10.5, COAL)
    circle(390, 538, 10.5, COAL)
    circle(338, 538, 3.5, SNOW)
    circle(386, 534, 3.5, SNOW)
    poly([(362, 560), (474, 584), (360, 594)], ORANGE)  # carrot nose
    for t in (0.3, 0.55, 0.78):
        nx = 362 + 112 * t
        line(nx, 562 + 22 * t, nx - 4, 592 - 8 * t, 5, (214, 106, 32))
    for i in range(6):                                  # dotted coal smile
        a = math.radians(18 + i * 16)
        circle(356 + 34 * math.cos(a), 594 + 30 * math.sin(a), 4.5, COAL)
    ellipse(322, 598, 21, 12, PINK, 0.65)               # rosy cheeks
    ellipse(416, 592, 15, 10, PINK, 0.55)

    # melting: drips off the carrot, the chin, the forehead
    for dx, dy, dr in ((478, 624, 8), (432, 640, 9), (456, 694, 6),
                       (248, 480, 7)):
        poly([(dx - dr, dy), (dx + dr, dy), (dx, dy - dr * 2.2)], ICE)
        circle(dx, dy, dr, ICE)
        circle(dx - dr * 0.3, dy - dr * 0.3, dr * 0.32, SNOW, 0.9)
    ellipse(448, 952, 30, 7, (196, 226, 244), 0.9)      # splash ring


def render():
    draw_room()
    draw_counter()
    draw_penguin()
    draw_kid()
    draw_snowman()
    # box-downsample 2x -> 1024x1024
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"), render())
    print(f"wrote {out_dir}/entry.png 1024x1024 {size} bytes")


if __name__ == "__main__":
    main()
