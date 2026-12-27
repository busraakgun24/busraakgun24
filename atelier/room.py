"""The atelier itself: walls, shelves, window, desk and everything on it."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from engine import H, TAU, W, Canvas, bezier, mix, rgb, wave
from garden import foliage
from scenes import MOTIFS

KEY = "#ff00ff"
WOOD = ("#2c1510", "#4b281b", "#6d3f28", "#8f5a37", "#b67d4c")
GOLD = ("#6d4519", "#a87430", "#d8a649", "#f8dd90")
IVY = ("#143026", "#23503c", "#3d7653", "#70a06e")
PAPER = ("#a98a66", "#d8c19c", "#efe1c4", "#fcf3dd")
BOOKS = ("#1f5543", "#2f6d58", "#7f9a78", "#5c7a63", "#74402a", "#8d5836", "#c39a4d", "#e2cfa8",
         "#8a7aa3", "#a598bd", "#6e2f31", "#3a4a57", "#4a2b22")
WIN = (151, 50, 56, 138)     # centre x, half width, spring line, sill
GARDEN_AT = (91, 8)


def keyed_mask(c):
    a = np.asarray(c.img)
    return Image.fromarray(((a != np.array(rgb(KEY))).any(axis=2) * 255).astype(np.uint8))


def arch(cx, hw, spring, bottom, grow=0, rise=46):
    pts = [(cx - hw - grow, bottom + grow)]
    for i in range(25):
        a = math.pi * i / 24
        pts.append((cx - math.cos(a) * (hw + grow), spring - math.sin(a) * (rise + grow)))
    return pts + [(cx + hw + grow, bottom + grow)]


def planks(c, rng, x, y, w, h, vertical=False, base=2):
    c.rect(x, y, w, h, WOOD[base])
    for _ in range(w * h // 38):
        n = rng.randint(4, 18)
        u, v = rng.randint(x, x + w - 1), rng.randint(y, y + h - 1)
        col = WOOD[base + rng.choice((-1, -1, 1))]
        for i in range(n):
            a, b = (u, v + i) if vertical else (u + i, v)
            if a < x + w and b < y + h:
                c.px(a, b, mix(col, WOOD[base], .45))


# ------------------------------------------------------------------ walls and furniture
def wall(c, rng):
    base, tone = "#50695a", "#5c7765"
    c.rect(0, 0, W, H, base)
    motif = ("...a...", "..aaa..", ".a.a.a.", "aa.a.aa", ".a.a.a.", "..aaa..", "...a...", "..a.a..", "...a...")
    for j in range(0, 9):
        for i in range(-1, 24):
            c.sprite(i * 22 + (11 if j % 2 else 0), j * 19 + 8, motif, dict(a=tone))
    planks(c, rng, 0, 0, W, 9, base=1)
    c.rect(0, 9, W, 2, WOOD[0])
    c.rect(0, 0, W, 1, WOOD[3])
    c.rect(0, 11, W, 1, mix(base, "#000000", .35))


def book_row(c, rng, x, x1, floor, hmax):
    while x < x1 - 3:
        w = rng.choice((3, 4, 4, 5, 6, 7))
        if x + w > x1:
            break
        h = rng.randint(int(hmax * .62), hmax)
        col = rng.choice(BOOKS)
        if rng.random() < .1 and x + 11 < x1:          # a lying pile instead
            yy = floor
            for _ in range(rng.randint(2, 4)):
                col = rng.choice(BOOKS)
                hh = rng.choice((3, 4))
                yy -= hh
                c.rect(x, yy, 11, hh, col)
                c.rect(x, yy, 11, 1, mix(col, "#fff0cc", .3))
                c.rect(x + 2, yy, 1, hh, GOLD[2])
            x += 12
            continue
        c.rect(x, floor - h, w, h, col)
        c.rect(x, floor - h, 1, h, mix(col, "#fff0cc", .28))
        c.rect(x + w - 1, floor - h, 1, h, mix(col, "#000000", .4))
        c.rect(x, floor - h, w, 1, mix(col, "#fff0cc", .4))
        trim = GOLD[2] if sum(rgb(col)) < 440 else GOLD[0]
        c.rect(x + 1, floor - h + 3, w - 2, 1, trim)
        c.rect(x + 1, floor - 4, w - 2, 1, trim)
        if w >= 5:
            c.rect(x + 2, floor - h // 2 - 2, w - 4, 3, trim)
        x += w


def bookcase(c, rng):
    c.rect(0, 14, 84, 150, WOOD[0])
    c.rect(1, 18, 78, 146, mix(WOOD[0], "#000000", .25))
    rows = (48, 82, 116, 150)
    for i, y in enumerate(rows):
        top = rows[i - 1] + 4 if i else 21
        gap = {0: (50, 76), 1: (2, 20), 2: (56, 78)}.get(i)
        segs = [(2, 78)] if not gap else [s for s in ((2, gap[0]), (gap[1], 78)) if s[1] - s[0] > 6]
        for a, b in segs:
            book_row(c, rng, a, b, y, y - top - 3)
        c.rect(0, y, 80, 4, WOOD[2])
        c.rect(0, y, 80, 1, WOOD[4])
        c.rect(0, y + 3, 80, 1, WOOD[0])
    c.rect(78, 14, 6, 150, WOOD[2])
    c.rect(78, 14, 1, 150, WOOD[4])
    c.rect(83, 14, 1, 150, WOOD[0])
    c.rect(80, 26, 2, 118, WOOD[1])
    c.rect(0, 13, 88, 5, WOOD[3])
    c.rect(0, 13, 88, 1, WOOD[4])
    c.rect(0, 17, 88, 1, GOLD[1])
    # brass globe
    c.oval(63, 34, 9, 9, GOLD[0])
    c.oval(63, 34, 8, 8, "#3c7d78")
    c.poly([(58, 29), (64, 28), (66, 33), (61, 36), (57, 33)], "#c5ae72")
    c.poly([(65, 36), (69, 35), (68, 40), (64, 40)], "#a98f58")
    c.line([(59, 28), (60, 28)], "#a9d8c8")
    c.rect(62, 43, 3, 3, GOLD[1])
    c.rect(58, 45, 11, 3, GOLD[2])
    # potion bottle
    c.rect(8, 66, 6, 3, "#9c7650")
    c.rect(9, 69, 4, 3, "#a9c0b6")
    c.oval(11, 76, 6, 5, "#7e6d9e")
    c.oval(10, 75, 4, 3, "#a898c8")
    c.px(8, 73, "#f3ecff")
    # small plant pot
    c.poly([(61, 107), (73, 107), (71, 116), (63, 116)], "#a5623f")
    c.rect(60, 106, 14, 3, "#c27e54")
    foliage(c, rng, 67, 100, 9, 7, IVY, 0)


def pinned(c, rng, x, y, w, h, kind, tilt=0):
    c.poly([(x + 1, y + 2), (x + w + 1, y + tilt + 2), (x + w + 1 - tilt, y + h + tilt + 2), (x + 1 - tilt, y + h + 2)], "#37493f")
    c.poly([(x, y), (x + w, y + tilt), (x + w - tilt, y + h + tilt), (x - tilt, y + h)], PAPER[2])
    c.line([(x, y), (x + w, y + tilt)], PAPER[3])
    c.line([(x - tilt, y + h), (x + w - tilt, y + h + tilt)], PAPER[0])
    draw_motif(c, kind, x + 3, y + 4, w - 6, h - 7, 1.0, ink="#6a4636")
    c.rect(x + w // 2, y, 2, 2, "#b5483f")


def framed(c, x, y, w, h):
    c.rect(x + 1, y + 2, w, h, "#37493f")
    c.rect(x, y, w, h, GOLD[0])
    c.rect(x, y, w - 1, h - 1, GOLD[2])
    c.rect(x + 1, y + 1, w - 2, h - 2, GOLD[1])
    c.rect(x + 3, y + 3, w - 6, h - 6, "#2a4a46")
    a, b = x + 3, y + 3
    ww, hh = w - 6, h - 6
    c.rect(a, b, ww, hh // 2, "#d6c08a")
    c.rect(a, b + hh // 3, ww, hh // 4, "#c39a86")
    c.poly([(a, b + hh - 1), (a, b + hh * .6), (a + ww * .35, b + hh * .4), (a + ww * .7, b + hh * .62), (a + ww - 1, b + hh * .5),
            (a + ww - 1, b + hh - 1)], "#4a7362")
    c.rect(a, b + hh * .8, ww, hh - int(hh * .8), "#2f5548")
    c.oval(a + ww * .68, b + hh * .24, 2, 2, "#fbf0c8")


def dried_bunch(c, rng, x, y, cols):
    c.line([(x, y - 10), (x, y)], "#b99a6a")
    for i in range(15):
        a = math.radians(90 + rng.uniform(-30, 30))
        n = rng.uniform(15, 27)
        ex, ey = x + math.cos(a) * n, y + math.sin(a) * n
        c.line([(x, y), (ex, ey)], rng.choice(("#6f7a4c", "#8a8a58", "#5c6a45")))
        col = rng.choice(cols)
        c.rect(ex - 1, ey - 1, 3, 3, col)
        c.px(ex - 1, ey - 1, mix(col, "#ffffff", .35))
        c.px(ex + 1, ey + 1, mix(col, "#3a2018", .4))
    c.rect(x - 2, y + 2, 5, 3, "#b99a6a")
    c.rect(x - 2, y + 2, 5, 1, "#e3cb98")


def window_frame(c, sc):
    cx, hw, sp, bt = WIN
    c.poly(arch(cx, hw, sp, bt, 7), WOOD[0])
    c.poly(arch(cx, hw, sp, bt, 6), WOOD[2])
    c.poly(arch(cx, hw, sp, bt, 4), WOOD[3])
    c.poly(arch(cx, hw, sp, bt, 2), GOLD[1])
    c.poly(arch(cx, hw, sp, bt, 1), WOOD[0])
    c.poly(arch(cx, hw, sp, bt, 0), KEY)
    bar = lambda pts: (c.line(pts, WOOD[1], 3), c.line(pts, WOOD[3], 1))
    if not sc.get("open"):
        bar([(cx, 10), (cx, bt)])
        bar([(cx - hw, 97), (cx + hw, 97)])
    else:
        bar([(cx, 10), (cx, sp)])
    bar([(cx - hw, sp), (cx + hw, sp)])
    for sd in (-1, 1):                                     # tracery
        bar([(cx + sd * (25 + 25 * math.cos(a)), sp - 30 * math.sin(a)) for a in [math.pi * i / 12 for i in range(13)]])
    c.oval(cx, 22, 6, 6, WOOD[1])
    c.oval(cx, 22, 5, 5, GOLD[1])
    c.oval(cx, 22, 4, 4, "#5fa79c", 150)
    c.px(cx - 1, 20, "#d5fff0", 200)
    if sc.get("open"):
        for sd in (-1, 1):                                 # casements folded into the room
            x0, x1 = cx + sd * hw, cx + sd * (hw - 15)
            pane = [(x0, sp + 2), (x1, sp + 9), (x1, bt + 6), (x0, bt)]
            c.line(pane + pane[:1], WOOD[1], 4)
            c.line(pane + pane[:1], WOOD[3], 2)
            c.line([(x0, 97), (x1, 103)], WOOD[2], 2)
            c.line([(x0 - sd * 4, sp + 14), (x0 - sd * 9, sp + 26)], "#e4f2ec", 1, 120)
            c.line([(x0 - sd * 4, 106), (x0 - sd * 9, 118)], "#e4f2ec", 1, 120)
    c.rect(cx - hw - 10, bt, 2 * hw + 20, 6, WOOD[3])
    c.rect(cx - hw - 10, bt, 2 * hw + 20, 1, WOOD[4])
    c.rect(cx - hw - 10, bt + 5, 2 * hw + 20, 2, WOOD[0])


def wall_shelf(c, rng, sc):
    c.rect(436, 78, 44, 4, WOOD[3])
    c.rect(436, 78, 44, 1, WOOD[4])
    c.rect(436, 82, 44, 1, WOOD[0])
    c.line([(441, 83), (441, 90), (448, 83)], GOLD[1])
    for x, h, col in ((440, 12, "#7e6d9e"), (449, 9, "#3f8b80"), (457, 14, "#c08a43")):
        c.rect(x, 78 - h, 6, h, mix(col, "#1c2a28", .3))
        c.rect(x + 1, 78 - h + 3, 3, h - 4, col)
        c.px(x + 1, 78 - h + 4, "#fff5de")
        c.rect(x + 1, 75 - h, 4, 3, "#a47b50")
    c.poly([(465, 66), (479, 66), (477, 78), (467, 78)], "#9a5a3c")
    c.rect(464, 65, 16, 3, "#bf7b52")
    foliage(c, rng, 472, 58, 10, 8, IVY, 0)


# ------------------------------------------------------------------ desk layer
def pile(c, rng, x, y, n, wmax=46):
    for i in range(n):
        h = rng.choice((5, 6, 7))
        w = rng.randint(wmax - 12, wmax)
        o = rng.randint(-3, 3) + (wmax - w) // 2
        y -= h
        col = BOOKS[(i * 5 + 1) % len(BOOKS)] if i < 3 else rng.choice(BOOKS)
        c.rect(x + o, y, w, h, mix(col, "#000000", .4))
        c.rect(x + o, y, w - 1, h - 1, col)
        c.rect(x + o, y, w - 1, 1, mix(col, "#fff0cc", .35))
        c.rect(x + o + w - 6, y + 1, 5, h - 2, PAPER[1])
        c.rect(x + o + w - 6, y + h // 2, 5, 1, PAPER[0])
        c.rect(x + o + 4, y, 2, h - 1, GOLD[2])
        c.rect(x + o + w - 12, y, 2, h - 1, GOLD[1])
    return y


def desk(c, rng, sc):
    planks(c, rng, 0, 156, W, 26, base=2)
    c.rect(0, 156, W, 1, WOOD[4])
    for y in (165, 174):
        c.rect(0, y, W, 1, WOOD[1])
    c.rect(0, 180, W, 4, WOOD[3])
    c.rect(0, 180, W, 1, WOOD[4])
    c.rect(0, 184, W, 16, WOOD[1])
    c.rect(0, 184, W, 2, WOOD[0])
    for x in range(8, W, 118):                         # carved drawers
        c.rect(x, 188, 108, 12, WOOD[0])
        c.rect(x + 1, 189, 106, 11, WOOD[2])
        c.rect(x + 3, 191, 102, 9, WOOD[1])
        c.rect(x + 50, 193, 8, 3, GOLD[2])
        c.rect(x + 51, 193, 4, 1, GOLD[3])
        for sd in (-1, 1):
            for i in range(4):
                c.px(x + 54 + sd * (12 + i * 4), 194 + (i % 2) * 2, GOLD[1])
                c.px(x + 55 + sd * (12 + i * 4), 194 + (i % 2) * 2, GOLD[1])
    # book pile
    top = pile(c, rng, 8, 163, 6 if sc.get("books") else 4)
    if sc.get("books"):
        pile(c, rng, 58, 172, 3, 38)
    c.rect(24, top - 9, 13, 9, "#cdb596")              # little vase with dried flowers
    c.rect(24, top - 9, 4, 9, PAPER[3])
    c.rect(27, top - 11, 7, 2, "#a98a66")
    cols = sc["flowers"] if sc.get("blooms") else ("#a598bd", "#d9b9a0", "#d8b25a")
    for i in range(12):
        a = math.radians(-90 + rng.uniform(-48, 48))
        n = rng.uniform(9, 19)
        ex, ey = 30 + math.cos(a) * n, top - 11 + math.sin(a) * n
        c.line([(30, top - 11), (ex, ey)], IVY[2])
        c.rect(ex - 1, ey - 1, 3, 3, rng.choice(cols))
        c.px(ex, ey, GOLD[3])
    # inks
    for x, y, col in ((180, 160, "#27595a"), (192, 163, "#6d5a92"), (440, 163, "#7a2f35")):
        c.rect(x, y - 7, 10, 9, mix(col, "#0b1014", .5))
        c.rect(x + 1, y - 6, 8, 7, col)
        c.rect(x + 2, y - 5, 2, 4, mix(col, "#ffffff", .55))
        c.rect(x + 3, y - 10, 4, 3, GOLD[1])
        c.rect(x + 3, y - 10, 4, 1, GOLD[3])
    for i in range(18):                                # quill
        s = i / 17
        x, y = 445 + s * 14, 152 - s * 30 + s * s * 5
        w = 5 * math.sin(math.pi * min(1, s * .95 + .05)) if s > .25 else 0
        c.line([(x - w * .5, y - w * .2), (x + w * .6, y + w * .3)], PAPER[2])
        c.px(x, y, PAPER[0])
    monitor(c)
    brush_jar(c)
    # keyboard and loose sketches
    c.poly([(346, 163), (406, 163), (411, 173), (341, 173)], WOOD[0])
    c.poly([(347, 162), (405, 162), (410, 171), (342, 171)], "#b9a684")
    for j in range(3):
        for i in range(13):
            c.rect(348 - j + i * (4.4 + j * .15), 163 + j * 3, 3, 2, PAPER[3] if (i + j) % 5 else "#7f9a78")
    c.poly([(416, 170), (446, 167), (454, 177), (420, 179)], PAPER[0])
    c.poly([(416, 169), (446, 166), (454, 176), (420, 178)], PAPER[2])
    c.line([(424, 172), (432, 170), (438, 173), (446, 171)], "#8a654c")
    c.line([(428, 175), (440, 174)], "#8a654c")
    # sketchbook under her hands
    c.poly([(232, 158), (294, 158), (303, 176), (223, 176)], WOOD[0])
    c.poly([(233, 157), (293, 157), (301, 174), (225, 174)], PAPER[1])
    c.poly([(234, 157), (262, 157), (262, 173), (227, 173)], PAPER[2])
    c.poly([(264, 157), (292, 157), (299, 173), (264, 173)], PAPER[3])
    for i in range(5):
        c.rect(262, 158 + i * 3, 2, 2, GOLD[1])
    # open book
    c.poly([(108, 165), (134, 160), (161, 165), (166, 177), (135, 174), (102, 177)], "#5a2c24")
    c.poly([(109, 163), (121, 159), (134, 163), (134, 173), (118, 170), (104, 175)], PAPER[2])
    c.poly([(134, 163), (147, 159), (160, 163), (164, 175), (149, 170), (134, 173)], PAPER[3])
    c.line([(134, 162), (134, 173)], PAPER[0])
    for i in range(4):
        c.line([(112 - i, 164 + i * 2), (121 - i, 162 + i * 2), (130, 165 + i * 2)], PAPER[0])
        c.line([(139, 165 + i * 2), (147 + i, 162 + i * 2), (157 + i, 165 + i * 2)], PAPER[0])
    # gold lamp with an emerald glass shade
    c.oval(92, 165, 13, 3, GOLD[0])
    c.oval(92, 163, 12, 3, GOLD[2])
    c.line([(84, 162), (94, 162)], GOLD[3])
    c.rect(90, 122, 4, 40, GOLD[1])
    c.rect(90, 122, 1, 40, GOLD[3])
    for y in (128, 143, 157):
        c.rect(88, y, 8, 3, GOLD[2])
        c.rect(88, y, 8, 1, GOLD[3])
    c.line([(97, 124), (97, 133)], GOLD[2])
    c.px(97, 134, GOLD[3])
    # cup
    if sc.get("coffee"):
        c.oval(325, 175, 13, 3, "#8d6f57")
        c.oval(325, 174, 12, 3, PAPER[3])
        c.poly([(316, 162), (334, 162), (331, 174), (319, 174)], "#2c6b56")
        c.rect(317, 162, 3, 9, "#4b937a")
        c.line([(334, 164), (338, 165), (337, 169), (333, 170)], "#2c6b56", 2)
        c.oval(325, 162, 9, 2, GOLD[2])
        c.oval(325, 162, 8, 1, "#3a1d14")
        c.line([(319, 168), (331, 168)], GOLD[2])
    if sc.get("blooms"):                               # a generous bouquet and a flower basket
        for x, y, r, k in ((466, 146, 13, 26), (170, 151, 8, 14)):
            foliage(c, rng, x, y, r, r * .75, IVY, 0)
            for _ in range(k):
                a, q = rng.uniform(0, math.tau), rng.random() ** .5
                u, v = x + math.cos(a) * r * q, y - 1 + math.sin(a) * r * .8 * q
                col = rng.choice(sc["flowers"])
                c.rect(u - 1, v, 3, 1, col)
                c.rect(u, v - 1, 1, 3, col)
                c.px(u, v, GOLD[2])
            c.poly([(x - r * .6, y + 6), (x + r * .6, y + 6), (x + r * .45, y + 16), (x - r * .45, y + 16)], "#a5623f")
            c.line([(x - r * .6, y + 6), (x + r * .6, y + 6)], "#d99a6c", 2)
    if sc["key"] == "thursday":
        for x, y in ((170, 173), (208, 176), (330, 176), (62, 172), (468, 172)):
            col = rng.choice(("#d9782c", "#efb44c", "#a8421f"))
            c.poly([(x, y), (x + 3, y - 2), (x + 7, y - 1), (x + 4, y + 2)], col)
            c.line([(x - 2, y + 1), (x + 5, y - 1)], "#6b2c18")
        c.oval(466, 158, 9, 7, "#8a3f1e")
        c.oval(465, 157, 8, 6, "#c86f28")
        c.oval(464, 157, 3, 6, "#e39545")
        c.rect(464, 148, 3, 4, "#5c6a45")


def brush_jar(c):
    for dx, top, tip in ((-5, 128, "#2b7f78"), (-2, 121, "#6b2f31"), (1, 126, "#3a2018"), (4, 119, "#c8953c"), (6, 130, "#8f7bb0")):
        x = 325 + dx * .7
        c.line([(x, 148), (325 + dx * 1.6, top + 6)], WOOD[4] if dx % 2 else "#a8402f")
        c.rect(325 + dx * 1.6, top + 4, 2, 3, "#cfc6b4")
        c.rect(325 + dx * 1.6, top, 2, 4, tip)
    c.rect(318, 143, 14, 15, "#2a4f4a")
    c.rect(319, 143, 12, 14, "#4f8a80")
    c.rect(320, 144, 2, 12, "#a6d0c2")
    c.rect(318, 147, 14, 2, GOLD[2])


SCREEN = (346, 98, 66, 43)


def monitor(c):
    x, y, w, h = SCREEN
    c.rect(x + w // 2 - 6, y + h + 6, 12, 10, GOLD[0])
    c.rect(x + w // 2 - 5, y + h + 6, 3, 10, GOLD[2])
    c.oval(x + w // 2, 159, 19, 3, WOOD[0])
    c.oval(x + w // 2, 158, 18, 2, WOOD[3])
    c.rect(x - 7, y - 7, w + 14, h + 15, WOOD[0])
    c.rect(x - 6, y - 6, w + 12, h + 13, WOOD[2])
    c.rect(x - 6, y - 6, w + 12, 1, WOOD[4])
    c.rect(x - 3, y - 3, w + 6, h + 6, GOLD[0])
    c.rect(x - 2, y - 2, w + 4, h + 4, GOLD[2])
    c.rect(x - 1, y - 1, w + 2, h + 2, "#1a1512")
    for sx in (x - 6, x + w + 3):
        for sy in (y - 6, y + h + 4):
            c.rect(sx, sy, 3, 3, GOLD[2])
            c.px(sx, sy, GOLD[3])
    for i in range(3):
        c.rect(x + w - 8 + i * 4, y + h + 4, 2, 2, (GOLD[3], "#7f9a78", "#a598bd")[i])


def bake(sc, rng):
    """Returns (room layer, mask), (desk layer, mask)."""
    c = Canvas(color=KEY)
    wall(c, rng)
    bookcase(c, rng)
    framed(c, 362, 20, 34, 27)
    pinned(c, rng, 404, 24, 22, 26, sc["motif"], 1)
    pinned(c, rng, 372, 56, 20, 24, "flower" if sc["motif"] != "flower" else "moon", -1)
    pinned(c, rng, 400, 58, 24, 22, "leaf" if sc["motif"] != "leaf" else "sun")
    wall_shelf(c, rng, sc)
    dried_bunch(c, rng, 444, 20, ("#a598bd", "#c9b8d6", "#8a7aa3"))
    dried_bunch(c, rng, 466, 17, ("#d8b25a", "#e8d3a4", "#b9763f"))
    dried_bunch(c, rng, 219, 19, ("#c98f86", "#e2bfae", "#a598bd"))
    window_frame(c, sc)
    cx, hw, _, bt = WIN                                 # sill pots
    for x, col in ((cx + 22, "#a5623f"), (cx + 39, "#7f9a78")):
        c.poly([(x - 6, bt - 8), (x + 6, bt - 8), (x + 4, bt), (x - 4, bt)], col)
        c.rect(x - 7, bt - 10, 14, 3, mix(col, "#fff0cc", .25))
        foliage(c, rng, x, bt - 15, 8, 6, IVY, 60)
        for _ in range(9 if sc.get("blooms") else 4):
            u, v = x + rng.uniform(-7, 6), bt - 15 + rng.uniform(-6, 3)
            c.rect(u, v, 2, 2, rng.choice(sc["flowers"]), 80)
    room = (c, keyed_mask(c))
    f = Canvas(color=KEY)
    desk(f, rng, sc)
    return room, (f, keyed_mask(f))


# ------------------------------------------------------------------ animated props
def draw_motif(c, name, x, y, w, h, progress, ink=None, glow=0):
    strokes = MOTIFS[name]
    total = sum(math.dist(a, b) for _, s in strokes for a, b in zip(s, s[1:]))
    left = total * progress
    pen = None
    for col, s in strokes:
        for a, b in zip(s, s[1:]):
            if left <= 0:
                return pen
            n = math.dist(a, b)
            k = min(1, left / n)
            e = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            c.line([(x + a[0] * w, y + a[1] * h), (x + e[0] * w, y + e[1] * h)], ink or col, 1, glow)
            pen = (x + e[0] * w, y + e[1] * h)
            left -= n
    return pen


CODE = [(0, 7, "g"), (0, 12, "l"), (2, 9, "c"), (2, 13, "s"), (4, 8, "g"), (4, 11, "c"), (2, 6, "l"), (0, 0, "c"), (0, 10, "s"),
        (2, 12, "c"), (2, 7, "g"), (4, 10, "l"), (0, 5, "s")]


def screen(c, sc, t):
    x, y, w, h = SCREEN
    g = 225
    c.rect(x, y, w, h, "#28332f", g)
    c.rect(x, y, w, 4, "#40584c", g)
    for i, col in enumerate(("#c4665f", "#d8a649", "#7f9a78")):
        c.rect(x + 2 + i * 3, y + 1, 2, 2, col, g)
    c.rect(x + 1, y + 5, 4, h - 6, "#35463f", g)              # tool strip
    for i, col in enumerate(("#e2cfa8", "#a598bd", "#d8a649", "#5fa79c", "#c4665f", "#7f9a78", "#e2cfa8")):
        c.rect(x + 2, y + 7 + i * 5, 2, 3, col, g)
    c.rect(x + 7, y + 6, 35, h - 8, "#f5ead0", g)             # canvas
    prog = min(1, t / .80)
    if t < .95:
        pen = draw_motif(c, sc["motif"], x + 8, y + 7, 32, h - 11, prog, None, g)
        if pen and prog < 1:
            c.line([pen, (pen[0] + 3, pen[1] - 4)], "#3a2018", 1, g)
    c.rect(x + 44, y + 5, w - 45, h - 6, "#1f2926", g)        # code panel
    pal = dict(g="#d8a649", l="#a598bd", c="#e2cfa8", s="#7fae8e")
    typed = min(1, t / .88) * sum(n for _, n, _ in CODE) if t < .97 else 0
    for i, (ind, n, k) in enumerate(CODE):
        m = min(n, max(0, typed))
        typed -= n
        yy = y + 7 + i * 2.75
        if m > 0:
            c.rect(x + 46 + ind, yy, int(m), 1, pal[k], g)
        if -n < typed <= 0 and int(t * 20) % 2 == 0:
            c.rect(x + 47 + ind + int(m), yy - 1, 1, 2, "#fff3d6", g)


def lamp(c, on):
    glow = int(70 + 150 * on)
    a = mix("#1f5a49", "#6fc29a", on * .8)
    c.poly([(82, 100), (102, 100), (112, 121), (72, 121)], GOLD[0], 40)
    c.poly([(83, 101), (101, 101), (110, 119), (74, 119)], a, glow)
    c.poly([(84, 101), (90, 101), (86, 119), (75, 119)], mix(a, "#fdf3b5", .3 * on + .1), glow)
    for x0, x1 in ((88, 84), (92, 92), (96, 101)):
        c.line([(x0, 101), (x1, 119)], GOLD[1], 1, 90)
    c.rect(72, 119, 41, 3, GOLD[2], 60)
    c.rect(72, 119, 41, 1, GOLD[3], 120)
    for x in range(73, 113, 3):
        c.px(x, 122, GOLD[2], 60)
    c.rect(89, 96, 7, 5, GOLD[2])
    c.rect(89, 96, 7, 1, GOLD[3])
    c.rect(84, 122, 17, 1, mix(GOLD[1], "#fff3b8", on), int(255 * on))


def lantern(c, t, on):
    """The lantern from the portrait, hanging on a chain."""
    x = 338 + round(wave(t, 1) * 1.1)
    for i in range(6):
        c.px(338 + round((x - 338) * i / 6), 9 + i * 2, GOLD[2])
    c.poly([(x - 2, 21), (x + 2, 21), (x + 9, 31), (x - 9, 31)], WOOD[0])
    c.line([(x - 2, 21), (x - 9, 31), (x + 9, 31), (x + 2, 21)], GOLD[2])
    glass = mix("#2f6c66", "#8fd6bd", on)
    c.poly([(x - 8, 32), (x + 8, 32), (x + 6, 52), (x - 6, 52)], glass, int(80 + 150 * on))
    c.oval(x, 43, 4, 6, mix(glass, "#fff0b0", .55 * on + .1), int(100 + 150 * on))
    flame(c, x, 47, t, .3, 5)
    for a, b in ((-8, -6), (-3, -2), (3, 2), (8, 6)):
        c.line([(x + a, 32), (x + b, 52)], WOOD[1])
    c.line([(x - 8, 32), (x - 6, 52)], GOLD[2])
    c.poly([(x - 7, 53), (x + 7, 53), (x + 3, 57), (x - 3, 57)], GOLD[1])
    c.line([(x - 7, 53), (x + 7, 53)], GOLD[3])
    c.rect(x - 1, 58, 2, 3, GOLD[2])


def flame(c, x, y, t, ph, h=7):
    lean = round(wave(t, 5, ph) * .8)
    h = h + round(wave(t, 9, ph) * 1.2)
    c.poly([(x - 2, y), (x - 2, y - h * .45), (x + lean, y - h), (x + 2, y - h * .45), (x + 2, y)], "#f0983a", 255)
    c.poly([(x - 1, y), (x - 1, y - h * .4), (x, y - h * .7), (x + 1, y - h * .4), (x + 1, y)], "#ffe08a", 255)
    c.px(x, y - 1, "#fffbe8", 255)


CANDLES = [(196, 158, 15), (170, 156, 10), (334, 176, 9), (431, 160, 17), (466, 163, 11), (52, 48, 8)]


def candles(c, t, n, back=False):
    for i, (x, y, h) in enumerate(CANDLES[:n]):
        c.oval(x, y, 6, 2, GOLD[0])
        c.oval(x, y - 1, 5, 1, GOLD[2])
        c.rect(x - 3, y - h, 6, h, PAPER[1], 60)
        c.rect(x - 3, y - h, 2, h, PAPER[3], 90)
        c.rect(x - 3, y - h, 6, 2, "#ffe9b4", 180)
        c.rect(x + 2, y - h, 1, h // 2, PAPER[3], 90)
        c.px(x, y - h - 1, "#3a2018")
        flame(c, x, y - h - 1, t, i * .37)


def curtain(c, t, sc):
    cols = ("#463a5c", "#66577f", "#8c7ba6", "#b2a3c6")
    amp = 5 if sc.get("open") else 1.2
    cx, hw, _, bt = WIN
    for sd in (-1, 1):
        for i in range(17):
            s = i / 16
            u = cx + sd * (hw + 8)
            top = u - sd * s * 19
            fold = (0, 1, 2, 3, 2, 1)[i % 6]
            pts = []
            for k in range(13):
                v = k / 12
                tie = 1 - .62 * math.exp(-((v - .66) / .2) ** 2)
                w = 19 * s * tie * (1 - .1 * v)
                blow = amp * v * v * s * wave(t, 1, .25 * sd - v * .4 - s * .1)
                pts.append((u - sd * w + blow, 11 + v * 140))
            c.line(pts, cols[fold], 2)
        c.rect(u - (8 if sd > 0 else 0), 101, 9, 3, GOLD[2])
        c.rect(u - (8 if sd > 0 else 0), 101, 9, 1, GOLD[3])
    c.rect(cx - hw - 14, 9, 2 * hw + 28, 3, GOLD[1])
    c.rect(cx - hw - 14, 9, 2 * hw + 28, 1, GOLD[3])


class Ivy:
    def __init__(self, sc, rng):
        self.leaves, self.stems = [], []
        spots = [(x, 8, rng.randint(6, 16)) for x in range(226, 480, 9)] + [(x, 8, rng.randint(4, 10)) for x in range(4, 92, 9)]
        spots += [(84, 16, 62), (479, 60, 60), (474, 64, 44), (78, 104, 30), (330, 8, 26), (432, 8, 34), (60, 104, 16)]
        for x, y, n in spots:
            ph = rng.random()
            self.stems.append((x, y, n, ph))
            for k in range(0, n, 3):
                self.leaves.append((x, y, k, n, ph, rng.choice((-3, 1)), rng.randrange(1, 4), rng.random()))
        self.flowers = sc["flowers"] if sc.get("blooms") else None

    def draw(self, c, t):
        def at(x, y, k, ph):
            return x + 1.5 * math.sin(k * .16 + ph * 6) + (k / 40) * 1.6 * wave(t, 1, ph), y + k
        for x, y, n, ph in self.stems:
            c.line([at(x, y, k, ph) for k in range(0, n + 1, 3)], IVY[0])
        for x, y, k, n, ph, side, tone, q in self.leaves:
            u, v = at(x, y, k, ph)
            u += side
            col = IVY[tone]
            c.rect(u, v, 3, 2, IVY[max(0, tone - 1)])
            c.rect(u, v - 1, 2, 2, col)
            c.px(u + 1, v + 2, IVY[max(0, tone - 1)])
            if self.flowers and q < .3:
                c.rect(u, v, 3, 3, self.flowers[int(q * 100) % len(self.flowers)])
                c.px(u + 1, v + 1, GOLD[3])


def page(c, t):
    """A page of the open book lifting in the draught."""
    k = .5 + .5 * wave(t, 1, -.25)
    k = k * k * .85 + .06 * wave(t, 4) * k
    a = math.pi * (.10 + .55 * k)
    tx, ty = 134 + 27 * math.cos(a), 163 - 17 * math.sin(a)
    mx, my = 134 + 14 * math.cos(a * .8), 163 - 13 * math.sin(a * .8) - 2
    top = bezier([(134, 163), (mx, my), (mx, my), (tx, ty)], 8)
    bot = [(x + (x - 134) * .12, y + 10 + (i / 8) * 1.5) for i, (x, y) in enumerate(top)]
    c.poly(top + bot[::-1], PAPER[2] if k > .4 else PAPER[3])
    c.line(top, "#fffaf0")
    c.line([top[-1], bot[-1]], PAPER[0])
    for j in (3, 6):
        c.line([(x, y + j) for x, y in top[2:7]], PAPER[1])


def sketch(c, sc, t):
    """What her pencil leaves on the paper."""
    if t < .97:
        draw_motif(c, sc["motif"], 243, 158, 17, 13, min(1, t / .54), "#7a5240")
    draw_motif(c, "flower", 270, 158, 11, 9, 1, "#a98a66")


def steam(c, t, x, y, n=3):
    for i in range(n):
        for k in range(14):
            v = (k / 14 + t * 1) % 1
            a = math.sin(math.pi * v) * .5
            u = x + i * 4 - 4 + 2.2 * math.sin(TAU * (v * 1.2 + i * .33 - t))
            c.blend(u, y - v * 24, "#f6eee2", a)
            c.blend(u + 1, y - v * 24, "#f6eee2", a * .5)
