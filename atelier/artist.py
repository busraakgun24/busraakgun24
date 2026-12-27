"""The Wandering Artist, high-detail rig.

Drawn on the full 960x400 grid (twice the density of the room). Her face is a fixed piece of
pixel art (assets/head.png): it is only ever moved by whole pixels, and only the eyelids and
irises are repainted, so her features cannot drift between frames. Hair, clothes and hands
are cached sprites made of flat ramp colours: no anti-aliasing, no gradients.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from engine import pulse, rgb, smooth, wave

ASSETS = Path(__file__).resolve().parent / "assets"
SS = 4                                   # shapes are point-sampled from a 4x grid
VW, VH = 330, 400                        # sprite canvas
NECK = (165, 207)                        # base of the neck
ORIGIN = (359, 0)                        # where the canvas sits in the 960x400 scene
HEAD = (78, 47)                          # where assets/head.png sits on the sprite canvas

FACE_SKIN = ["#4a2018", "#74382a", "#96513b", "#b56a4d", "#cb7f5e", "#dc9270", "#eaa57f", "#f4b58d", "#fbc39b", "#ffd2ad"]
SKIN = [FACE_SKIN[i] for i in (1, 2, 3, 4, 6, 7, 8, 9)]
HAIR = ["#150c0c", "#150c0c", "#221311", "#311c18", "#432820", "#56352b", "#694133", "#7c4f3e"]
INK, LID_INK = "#1b0c0b", FACE_SKIN[3]
IRIS = dict(pupil="#170c0c", shade="#2b1512", rim="#3d1b15", body="#5e3024", glow="#82483a", glint="#fff8ee")
WHITE = ["#a58a80", "#c9b5a8", "#e6d8ca"]
GREEN = ["#061614", "#0a2420", "#10352d", "#18483c", "#225d4d", "#317561"]
TEAL = ["#07262a", "#0c393c", "#125050", "#1a6865", "#28837c", "#44a094"]
CREAM = ["#6d5444", "#9b7f66", "#c0a586", "#dcc7a6", "#eee0c5", "#faf1dc", "#fffaf0"]
GOLD = ["#4f2f12", "#85571f", "#b8842f", "#dcae4c", "#f5d684", "#fff3c2"]
LEATHER = ["#29120c", "#4a2417", "#6a3823", "#8a5033", "#ab6e48"]

YY, XX = np.mgrid[0:VH, 0:VW].astype(np.float32) + .5


def g(x, y, cx, cy, sx, sy):
    return np.exp(-(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2))


def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def spline(pts, closed=False, n=8):
    """Catmull-Rom curve through the points."""
    p = [tuple(map(float, q)) for q in pts]
    p = [p[-1]] + p + p[:2] if closed else [p[0]] + p + [p[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                   + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    if not closed:
        out.append(p[-2])
    return out


def interp(v, s):
    """Sample a list of keys at s in 0..1."""
    x = s * (len(v) - 1)
    i = min(int(x), len(v) - 2)
    return v[i] + (v[i + 1] - v[i]) * (x - i)


def tube(path, widths):
    n, L, R = len(path), [], []
    for i, (x, y) in enumerate(path):
        x0, y0 = path[max(0, i - 1)]
        x1, y1 = path[min(n - 1, i + 1)]
        m = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny, w = -(y1 - y0) / m, (x1 - x0) / m, interp(widths, i / (n - 1)) / 2
        L.append((x + nx * w, y + ny * w))
        R.append((x - nx * w, y - ny * w))
    return L + R[::-1]


class Art:
    """RGBA sprite with crisp, unaliased shapes in a local (optionally tilted) frame."""

    def __init__(self, origin=(0, 0), tilt=0.0):
        self.a = np.zeros((VH, VW, 4), np.uint8)
        self.frame(origin, tilt)

    def frame(self, origin, tilt=0.0):
        self.o, self.c, self.s = origin, math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        dx, dy = XX - origin[0], YY - origin[1]
        self.x, self.y = dx * self.c + dy * self.s, -dx * self.s + dy * self.c
        return self

    def at(self, x, y):
        return self.o[0] + x * self.c - y * self.s, self.o[1] + x * self.s + y * self.c

    def mask(self, pts):
        q = [self.at(*p) for p in pts]
        im = Image.new("1", (VW * SS, VH * SS))
        ImageDraw.Draw(im).polygon([(x * SS, y * SS) for x, y in q], fill=1)
        return np.asarray(im)[SS // 2::SS, SS // 2::SS]

    def put(self, m, color):
        self.a[m] = (*rgb(color), 255)

    def poly(self, pts, color, clip=None):
        m = self.mask(pts)
        self.put(m if clip is None else m & clip, color)

    def curve(self, pts, w, color, clip=None, n=8):
        self.poly(tube(spline(pts, n=n), w if isinstance(w, (list, tuple)) else [w, w]), color, clip)

    def shade(self, m, v, ramp):
        """Quantise a light field v (0..1) into ramp colours inside a mask."""
        k = np.clip((v * len(ramp)).astype(int), 0, len(ramp) - 1)
        pal = np.array([rgb(c) for c in ramp], np.uint8)
        self.a[m, :3] = pal[k[m]]
        self.a[m, 3] = 255

    def disc(self, x, y, r, color, ry=None, clip=None):
        ry = ry or r
        self.poly([(x + r * math.cos(i * math.tau / 24), y + ry * math.sin(i * math.tau / 24)) for i in range(24)], color, clip)

    def dot(self, x, y, color, clip=None):
        u, v = self.at(x, y)
        u, v = int(u), int(v)
        if 0 <= u < VW and 0 <= v < VH and (clip is None or clip[v, u]):
            self.a[v, u] = (*rgb(color), 255)

    def outline(self, color, inside=None):
        """One-pixel contour just inside the sprite's own silhouette."""
        op = self.a[..., 3] > 0
        p = np.pad(op, 1)
        edge = op & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
        self.put(edge if inside is None else edge & inside, color)


def over(*layers):
    out = np.zeros((VH, VW, 4), np.uint8)
    for a, dx, dy in layers:
        b = shift(a, dx, dy)
        m = b[..., 3] > 0
        out[m] = b[m]
    return out


def shift(a, dx, dy):
    if not dx and not dy:
        return a
    b = np.zeros_like(a)
    h, w = a.shape[:2]
    b[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return b


# ================================================================== face
UNIT = .16                               # eye curves are in portrait units, one unit = .16 px
EYES = [dict(outer="left", wing=[(391, 470), (410, 491)], iris=(486, 510),
             up=[(425, 495), (450, 490), (480, 486), (515, 492), (543, 514), (563, 546)],
             low=[(428, 511), (455, 531), (486, 541), (520, 544), (546, 545), (563, 547)],
             lids=[(414, 478), (440, 466), (478, 464), (520, 472), (552, 498), (566, 530), (566, 548), (540, 547), (500, 545), (466, 537), (436, 520)],
             white=[(442, 508), (455, 500), (475, 496), (500, 498), (524, 507), (542, 521), (552, 538), (530, 541), (500, 536), (465, 527)]),
        dict(outer="right", wing=[(796, 568), (814, 565)], iris=(708, 559),
             up=[(660, 569), (676, 554), (697, 543), (724, 540), (752, 545), (785, 562)],
             low=[(661, 571), (682, 579), (706, 586), (732, 590), (760, 589), (787, 574)],
             lids=[(658, 564), (672, 546), (694, 530), (726, 524), (760, 527), (792, 544), (808, 554), (802, 564), (790, 576), (762, 590), (730, 591), (704, 587), (680, 579)],
             white=[(668, 567), (687, 551), (705, 546), (730, 549), (757, 557), (772, 570), (760, 581), (730, 585), (700, 578)])]


@lru_cache(None)
def asset(name):
    return np.asarray(Image.open(ASSETS / f"{name}.png"))


def on_canvas(a):
    out = np.zeros((VH, VW, a.shape[2]), np.uint8)
    h, w = a.shape[:2]
    out[HEAD[1]:HEAD[1] + h, HEAD[0]:HEAD[0] + w] = a
    return out


@lru_cache(None)
def head(lid=0.0, gaze=(0, 0)):
    """Face, crown and scarf. lid: 0 as in the portrait .. 1 closed. gaze: iris travel in portrait units."""
    a = asset("head").copy()
    if lid or gaze != (0, 0):
        face = asset("masks")[..., 0] > 0
        for e in EYES:
            paint_eye(a, face, e, lid, gaze)
    return on_canvas(a)


def paint_eye(a, face, e, lid, gaze):
    h, w = face.shape
    Y, X = (np.mgrid[0:h, 0:w] + .5) / UNIT

    def mask(pts):
        im = Image.new("1", (w * SS, h * SS))
        ImageDraw.Draw(im).polygon([(x * UNIT * SS, y * UNIT * SS) for x, y in pts], fill=1)
        return np.asarray(im)[SS // 2::SS, SS // 2::SS]

    def put(m, color):
        a[m & face, :3] = rgb(color)

    left = e["outer"] == "left"
    edge = [(u[0] + (v[0] - u[0]) * lid, u[1] + (v[1] - u[1]) * lid) for u, v in zip(e["up"], e["low"])]
    ex = [p[0] for p in edge]
    brim = np.interp(X, ex, [p[1] for p in edge])             # height of the lid edge above each pixel
    opening = mask(e["white"])
    if lid:                                                   # skin of the lowered eyelid
        area = mask(e["lids"])
        ux = [p[0] for p in e["up"]]
        top = np.interp(X, ux, [p[1] for p in e["up"]])
        f = (Y - top) / np.maximum(brim - top, 1)
        put(area, FACE_SKIN[5])
        put(area & (f > -.35), FACE_SKIN[6])
        put(area & (((X - np.mean(ux) + 4) / 44) ** 2 + ((f - .42) / .34) ** 2 < 1), FACE_SKIN[7])
        put(area & (f > .86), FACE_SKIN[5])
        crease = [(x, y - 5) for x, y in (e["up"][1:-1] if left else e["up"][1:])]
        put(mask(tube(spline(crease), [3.2, 4.6, 3.4])), LID_INK)
        opening = mask(spline(edge) + spline(e["low"])[::-1]) if lid < 1 else np.zeros((h, w), bool)
    # eyeball
    ix, iy = e["iris"][0] + gaze[0], e["iris"][1] + gaze[1]
    r = np.hypot(X - ix, Y - iy)
    put(opening, WHITE[1] if lid else WHITE[2])
    put(opening & (Y - brim < 19), WHITE[0] if lid else WHITE[1])
    put(opening & (r < 25), IRIS["rim"])
    put(opening & (r < 21), IRIS["body"])
    put(opening & (r < 20) & (Y > iy + 5), IRIS["glow"])
    put(opening & (np.hypot(X - ix, Y - iy + 3) < 10), IRIS["pupil"])
    put(opening & (Y - brim < 9) & ((r < 25) | (lid == 0)), IRIS["shade"])
    if lid < .5:
        a[int((iy - 7) * UNIT), int((ix + 1) * UNIT), :3] = rgb(IRIS["glint"])
    if lid:                                                   # winged lash line on the new lid edge
        line = e["wing"] + edge if left else edge + e["wing"]
        width = [3, 11, 14, 13, 11, 9, 6] if lid == 1 else [3, 11, 13, 11, 9, 8, 5]
        put(mask(tube(spline(line), width if left else width[::-1])), INK)
        path = spline(edge, n=10)
        for q in (.10, .22, .34, .46, .58, .70)[:6 if lid == 1 else 1]:
            x, y = path[int((q if left else 1 - q) * (len(path) - 1))]
            o = -1 if left else 1
            put(mask(tube([(x, y), (x + o * 4, y + 9), (x + o * 9, y + 15)], [5.5, 3.6])), INK)


@lru_cache(None)
def earrings():
    return on_canvas(asset("earrings"))


# ================================================================== hair
def lock(d, path, width, seed, bias=0.0, amp=6.0, period=84.0, phase=0.0, t=0.0, sway=2.4, lead=(0, 0), n=40, gloss=(.16, .07)):
    """A broad S-waved lock painted as a mesh of flowing strands into a tone image."""
    rnd = np.random.RandomState(seed)
    sp = spline(path, n=8)
    ln = np.cumsum([0] + [math.dist(a, b) for a, b in zip(sp, sp[1:])])
    S = np.linspace(0, 1, n + 1)
    px, py = np.interp(S * ln[-1], ln, [p[0] for p in sp]), np.interp(S * ln[-1], ln, [p[1] for p in sp])
    tx, ty = np.gradient(px), np.gradient(py)
    m = np.hypot(tx, ty) + 1e-6
    nx, ny = -ty / m, tx / m
    grow = sm((S * ln[-1] - 34) / 60)                       # roots lie smooth, waves open further down
    th = math.tau * (py / period + phase)
    wv = np.sin(th) * amp * grow
    mv = sway * S ** 2 * np.sin(math.tau * (t - S * .35 + phase * .5))
    px = px + nx * wv + mv + lead[0] * (1 - S) ** 1.2
    py = py + ny * wv + lead[1] * (1 - S) ** 1.2
    w = np.array([interp(width, s) for s in S]) / 2
    k = max(5, int(max(width) / 1.5))
    U = np.linspace(-1, 1, k + 1)
    root = .20 * np.exp(-(S * ln[-1] / 6.0) ** 2)
    streak = rnd.uniform(-.085, .085, k)
    drift = rnd.uniform(0, 1, k)
    side = np.sign(np.mean(nx)) or 1
    for i in range(n):
        s = S[i]
        glow = .30 * math.exp(-((s - gloss[0]) / gloss[1]) ** 2)
        crest = math.cos(th[i] - .6) * grow[i]
        for j in range(k):
            u = (U[j] + U[j + 1]) / 2
            lit = -(u * side)                               # light comes from the upper left
            tone = .40 + bias + streak[j] + .17 * lit - .16 * abs(u) ** 3 + .27 * max(0, crest) * (1 - abs(u - .1)) - .13 * max(0, -crest)
            tone += glow * (.6 + .8 * drift[j]) - .10 * s ** 3 - root[i]
            if abs(u) > 1 - 1.6 / k:
                tone -= .16
            q = max(0, min(7, int(tone * 8)))
            a, b = U[j] - .03, U[j + 1] + .03
            d.polygon([((px[i] + nx[i] * a * w[i]) * SS, (py[i] + ny[i] * a * w[i]) * SS),
                       ((px[i] + nx[i] * b * w[i]) * SS, (py[i] + ny[i] * b * w[i]) * SS),
                       ((px[i + 1] + nx[i + 1] * b * w[i + 1]) * SS, (py[i + 1] + ny[i + 1] * b * w[i + 1]) * SS),
                       ((px[i + 1] + nx[i + 1] * a * w[i + 1]) * SS, (py[i + 1] + ny[i + 1] * a * w[i + 1]) * SS)], fill=q + 1)


def tone_layer(paint):
    im = Image.new("L", (VW * SS, VH * SS))
    paint(ImageDraw.Draw(im))
    k = np.asarray(im)[SS // 2::SS, SS // 2::SS]
    pal = np.array([(0, 0, 0, 0)] + [(*rgb(c), 255) for c in HAIR], np.uint8)
    return pal[k]


# long natural waves: path, widths (in quarter portrait units), seed, bias, wave phase
WAVE = .64
LOCKS = dict(
    behind=[([(92, 170), (96, 205), (92, 240), (88, 280)], [10, 18, 18, 6], 13, -.20, .30),
            ([(206, 190), (196, 205), (184, 222), (182, 245)], [8, 16, 16, 8], 14, -.18, .70)],
    right=[([(206, 36), (233, 68), (247, 116), (250, 170), (247, 214), (252, 262)], [8, 20, 23, 23, 20, 6], 11, -.05, .55),
           ([(208, 66), (227, 98), (236, 136), (236, 178), (232, 216), (238, 268)], [5, 14, 18, 20, 18, 5], 12, .02, .62),
           ([(210, 84), (221, 116), (224, 152), (221, 190), (216, 222), (220, 262)], [4, 11, 14, 16, 14, 4], 15, .05, .68)],
    front=[([(60, 74), (45, 98), (36, 146), (39, 205), (35, 258), (44, 318)], [2, 14, 22, 24, 21, 5], 21, .00, .02),
           ([(70, 86), (55, 114), (48, 160), (52, 210), (50, 264), (58, 340)], [2, 14, 20, 22, 19, 5], 22, .05, .08),
           ([(80, 98), (68, 126), (61, 168), (66, 214), (66, 262), (72, 322)], [2, 11, 16, 18, 15, 4], 23, .07, .14),
           ([(80, 122), (74, 150), (75, 190), (81, 226), (81, 258), (84, 296)], [2, 7, 10, 12, 10, 3], 24, .05, .20),
           ([(214, 112), (217, 150), (208, 188), (197, 222), (198, 262), (190, 316)], [2, 11, 15, 16, 14, 4], 25, .02, .60),
           ([(212, 134), (209, 168), (199, 198), (189, 228), (189, 262), (184, 294)], [2, 7, 9, 10, 9, 3], 26, .06, .66)])


def on_head(pts):
    return [(x * WAVE + HEAD[0], y * WAVE + HEAD[1]) for x, y in pts]


@lru_cache(None)
def hair(kind, phase, lead):
    """One group of swaying locks; the roots follow the head, the tips lag behind."""
    def paint(d):
        for path, w, seed, bias, ph in LOCKS[kind]:
            path = [(x, y if y < 220 else 220 + (y - 220) * 1.22) for x, y in path]
            lock(d, on_head(path), [v * WAVE for v in w], seed, bias=bias, phase=ph - HEAD[1] / (80 * WAVE), amp=6.2 * WAVE,
                 period=80 * WAVE, t=phase / 30, sway=1.5, lead=lead, gloss=(.26, .13), n=110)
    a = tone_layer(paint)
    if kind != "behind":                                      # never over her face; the parting covers the roots
        m = shift(on_canvas(asset("masks")), *lead) > 0
        a[m[..., 1]] = 0
        if kind == "right":
            a[m[..., 2]] = 0
    return a


@lru_cache(None)
def nape():
    c = Art()
    c.poly(on_head([(88, 150), (80, 262), (112, 272), (168, 250), (200, 262), (222, 232), (214, 150)]), HAIR[0])
    return c.a


# ================================================================== embroidery
def flower(c, x, y, r, petal, light, core=GOLD[3], clip=None, n=5, turn=0.0):
    for i in range(n):
        a = math.tau * i / n - math.pi / 2 + turn
        c.disc(x + math.cos(a) * r * .62, y + math.sin(a) * r * .62, r * .44, petal, clip=clip)
    for i in range(n):
        a = math.tau * i / n - math.pi / 2 + turn
        c.dot(x + math.cos(a) * r * .75 - .3, y + math.sin(a) * r * .75 - .3, light, clip)
    c.disc(x, y, max(.8, r * .26), core, clip=clip)


def star(c, x, y, r, color=GOLD[4], core=GOLD[5], clip=None):
    p = []
    for i in range(8):
        a, q = math.tau * i / 8 - math.pi / 2, r if i % 2 == 0 else r * .34
        p.append((x + math.cos(a) * q, y + math.sin(a) * q))
    c.poly(p, color, clip)
    c.dot(x, y, core, clip)


# ================================================================== torso
@lru_cache(None)
def torso():
    c = Art(NECK)
    x, y = c.x, c.y
    # blouse
    m = c.mask(spline([(-30, 2), (-62, 10), (-82, 26), (-86, 60), (-70, 118), (70, 118), (86, 60), (82, 26), (62, 10), (30, 2)], True))
    gather = np.sin(x * .62 + 2.2 * np.sin(y * .045)) * sm((y - 30) / 12) * (1 - .55 * sm((y - 60) / 30))
    v = .70 - .16 * sm((x - 6) / 40) + .13 * gather - .10 * g(x, y, 0, 96, 40, 14) + .08 * g(x, y, -14, 62, 12, 20) - .12 * g(x, y, 17, 66, 8, 26)
    c.shade(m, v, CREAM)
    # bodice front
    bm = c.mask([(-28, 82)] + spline([(-28, 82), (-14, 88), (0, 94), (14, 88), (28, 82)]) + [(30, 122), (-30, 122)])
    c.shade(bm, .45 - .2 * sm(x / 30) + .10 * np.sin(x * .5), GREEN)
    c.curve([(-28, 82), (-14, 88), (0, 94), (14, 88), (28, 82)], 2.2, GOLD[1])
    c.curve([(-28, 81.6), (-14, 87.6), (0, 93.6), (14, 87.6), (28, 81.6)], 1.1, GOLD[4])
    for sd in (-1, 1):
        vest_panel(c, sd)
    # neck, collarbones and chest
    nk = c.mask(spline([(-23, -46), (-22, -18), (-24, -6), (-35, 4), (-27, 18), (-14, 29), (0, 33), (14, 29), (27, 18), (35, 4), (25, -6), (22, -18), (23, -46)], True))
    v = .72 - .13 * sm((x - 2) / 26) - .34 * sm((-y - 7 + .32 * x) / 8)
    v += .07 * g(x, y, -13, 9, 12, 3) + .05 * g(x, y, 14, 9, 11, 3) - .10 * g(x, y, 0, 7, 3.4, 3.4)
    c.shade(nk, v, FACE_SKIN[:9])
    c.curve([(-23, 6), (-12, 8.4), (-4, 10.4)], [.7, 1.2, .8], FACE_SKIN[4])
    c.curve([(23, 6), (12, 8.4), (4, 10.4)], [.7, 1.2, .8], FACE_SKIN[3])
    c.curve([(-22, -30), (-22, -16), (-24, -6), (-34, 3)], 1.1, FACE_SKIN[2])
    c.curve([(22, -30), (22, -16), (25, -6), (34, 3)], 1.2, FACE_SKIN[1])
    for w, col, dy in ((3.0, CREAM[5], 0), (1.0, CREAM[2], 1.6)):
        c.curve([(-34, 5 + dy), (-27, 19 + dy), (-14, 30 + dy), (0, 34 + dy), (14, 30 + dy), (27, 19 + dy), (34, 5 + dy)], w, col)
    necklaces(c)
    return c.a


def vest_panel(c, sd):
    x, y = c.x * sd, c.y
    V = lambda pts: [(sd * a, b) for a, b in pts]
    edge = [(31, 2), (31, 20), (28, 42), (23, 64), (21, 88), (23, 118)]
    m = c.mask(V(spline(edge) + spline([(70, 118), (74, 66), (72, 30), (60, 9), (44, 3)])))
    weave = (((XX.astype(int) + YY.astype(int)) % 4) == 0) * .055 + (((XX.astype(int) - YY.astype(int)) % 4) == 0) * .03
    v = .47 + weave - (.17 if sd > 0 else .02) + .16 * g(x, y, 42, 46, 12, 34) - .16 * sm((x - 58) / 12) - .12 * sm((y - 88) / 22)
    c.shade(m, v, GREEN)
    # embroidered vine
    vine = [(40, 116), (47, 104), (38, 92), (36, 80), (48, 70), (49, 58), (39, 48), (40, 36), (50, 28), (47, 14)]
    c.curve(V(vine), 1.6, GOLD[1], m)
    c.curve(V([(a - .4, b - .4) for a, b in vine]), 1.0, GOLD[3], m)
    for i, (a, b, s) in enumerate(((44, 109, 1), (37, 96, -1), (41, 77, -1), (50, 64, 1), (43, 52, -1), (37, 42, -1), (47, 31, 1), (51, 20, 1))):
        curl = [(a, b), (a + 5 * s, b - 1), (a + 7 * s, b - 5), (a + 4.5 * s, b - 7), (a + 3 * s, b - 5)]
        c.curve(V(curl), [1.2, 1.5, 1.1, .8], GOLD[3] if i % 2 else GOLD[4], m)
        c.curve(V([(a - 1 * s, b - 1), (a - 4 * s, b - 4), (a - 5 * s, b - 7)]), [.9, 2.2, .7], GOLD[2], m)
    flower(c, sd * 56, 82, 6.4, "#2b9a9c", "#a4ece2", GOLD[4], m)
    flower(c, sd * 40, 65, 5.6, "#48b4b1", "#c2f6ea", GOLD[4], m)
    flower(c, sd * 57, 44, 5.4, "#ead1c0", "#fff6ea", GOLD[3], m)
    flower(c, sd * 40, 22, 4.4, "#2b9a9c", "#a4ece2", GOLD[4], m)
    # gold piping and beaded trim
    for off, w, col in ((1.6, 4.6, GREEN[0]), (1.2, 2.2, GOLD[1]), (.9, 1.1, GOLD[4]), (5.2, 1.0, GOLD[2])):
        c.curve(V([(a + off, b) for a, b in edge]), w, col, m)
    sp = spline([(a + 3.4, b) for a, b in edge], n=9)
    for i in range(0, len(sp), 3):
        c.dot(sd * sp[i][0], sp[i][1], GOLD[3], m)


def necklaces(c):
    def chain(w, drop, y0, light=GOLD[4], dark=GOLD[2], tilt=0):
        pts = [(w * math.cos(a), y0 + drop * math.sin(a) ** .9 + tilt * math.cos(a)) for a in np.linspace(math.pi, 0, int(w * 2.0 + drop * 1.5))]
        for i, (a, b) in enumerate(pts):
            c.dot(a, b + 1, GOLD[0] if i % 2 else SKIN[2])
        for i, (a, b) in enumerate(pts):
            c.dot(a, b, light if i % 2 else dark)
        return pts
    p = chain(16.5, 9, -6)
    for k in (.2, .35, .5, .65, .8):                          # star choker
        a, b = p[int(k * (len(p) - 1))]
        star(c, a, b + 2.4, 3.0, GOLD[3])
    chain(23, 33, 1)
    chain(26, 51, 1, tilt=1)
    chain(27, 74, 2, tilt=-1)
    # sun, medallion, star
    for i in range(12):
        a = math.tau * i / 12
        c.curve([(1 + 2.6 * math.cos(a), 36.5 + 2.6 * math.sin(a)), (1 + 6 * math.cos(a), 36.5 + 6 * math.sin(a))], [1.5, .8], GOLD[3])
    c.disc(1, 36.5, 3.4, GOLD[1])
    c.disc(1, 36.5, 2.6, GOLD[4])
    c.dot(0, 35.5, GOLD[5])
    c.disc(-1, 57, 7.0, GOLD[0], 8.2)
    c.disc(-1, 57, 6.2, GOLD[3], 7.4)
    c.disc(-1, 57, 4.9, GOLD[2], 6.0)
    c.curve([(-6, 54), (-4, 51), (0, 50)], 1.0, GOLD[5])
    star(c, -1, 57, 4.4)
    star(c, 0, 79, 6.6, GOLD[3])
    star(c, 0, 79, 4.0, GOLD[4])


def cape_shape():
    return spline([(24, -4), (44, -10), (66, -4), (86, 8), (99, 30), (107, 62), (112, 92), (113, 112), (102, 118), (88, 113), (74, 118), (62, 112), (58, 78), (50, 44), (38, 18)], True)


@lru_cache(None)
def cape():
    c = Art(NECK)
    x, y = c.x, c.y
    m = c.mask(cape_shape())
    q = np.arctan2(x - 26, y + 34)                            # folds fan out from the shoulder
    v = .50 + .19 * np.sin(q * 15 + .8) * sm((y - 2) / 40) + .22 * g(x, y, 60, 2, 22, 9) - .20 * sm((x - 90) / 20) - .14 * sm((54 + y * .1 - x) / 10) * sm((y - 20) / 20)
    v += (((XX.astype(int) + 2 * YY.astype(int)) % 5) == 0) * .035
    c.shade(m, v, TEAL)
    # crescent moon
    mx, my = 80, 42
    moon = c.mask([(mx + 14 * math.cos(a), my + 14 * math.sin(a)) for a in np.linspace(0, math.tau, 40)])
    bite = c.mask([(mx - 5 + 11.6 * math.cos(a), my - 3 + 11.6 * math.sin(a)) for a in np.linspace(0, math.tau, 40)])
    cr = moon & ~bite
    c.shade(cr, .62 - .02 * (y - my) + .10 * np.sin((x + y) * 1.3), GOLD)
    for a, b, r in ((78, 39, 4.0), (69, 20, 4.6), (93, 66, 6.6), (74, 72, 4.6), (86, 88, 4.0), (98, 44, 3.2), (54, 6, 3.4), (84, 14, 3.4)):
        star(c, a, b, r, GOLD[3] if r > 4.2 else GOLD[4], GOLD[5], m)
    for a, b in ((72, 56), (88, 76), (64, 32), (79, 26), (96, 84), (70, 88)):
        c.dot(a, b, GOLD[4], m)
    # embroidered hem and inner border
    hem = [(113, 108), (102, 114), (88, 109), (74, 114), (61, 108)]
    for off, w, col in ((0, 5.4, TEAL[0]), (.8, 1.4, GOLD[3]), (-3.6, 1.2, GOLD[2])):
        c.curve([(a, b + off) for a, b in hem], w, col, m)
    sp = spline([(a, b - 1.4) for a, b in hem])
    for i in range(1, len(sp), 3):
        c.dot(*sp[i], GOLD[4], m)
    sp = spline([(a, b - 9) for a, b in hem], n=3)
    for i, p in enumerate(sp):
        flower(c, p[0], p[1], 2.8, GOLD[3] if i % 2 else TEAL[5], GOLD[5], TEAL[1], m, n=4)
    ed = [(26, -3), (40, 18), (52, 44), (60, 78), (63, 110)]
    c.curve(ed, 3.4, TEAL[0], m)
    c.curve([(a + 1, b) for a, b in ed], 1.3, GOLD[3], m)
    c.outline(TEAL[0])
    # satchel strap
    st = [(29, 0), (40, 24), (49, 56), (54, 90), (55, 117)]
    c.curve(st, 11.5, LEATHER[0])
    c.curve(st, 9.5, LEATHER[2])
    c.curve([(a - 2.4, b) for a, b in st], 2.6, LEATHER[3])
    for off in (-3.8, 3.8):
        sp = spline([(a + off, b) for a, b in st], n=16)
        for i in range(0, len(sp), 3):
            c.dot(*sp[i], LEATHER[4])
    B = lambda pts: [(50.5 + a * .97 - b * .22, 68 + a * .22 + b * .97) for a, b in pts]
    c.poly(B([(-9.5, -8), (9.5, -8), (9.5, 8), (-9.5, 8)]), GOLD[0])
    c.poly(B([(-8.5, -7), (8.5, -7), (8.5, 7), (-8.5, 7)]), GOLD[3])
    c.poly(B([(-8.5, -7), (8.5, -7), (8.5, -5.6), (-7, -5.6), (-7, 7), (-8.5, 7)]), GOLD[5])
    c.poly(B([(-5.6, -4), (5.6, -4), (5.6, 4), (-5.6, 4)]), LEATHER[1])
    c.poly(B([(-1, -6), (1, -6), (1, 4.4), (-1, 4.4)]), GOLD[4])
    return c.a


# ================================================================== arms and hands
def finger(c, pts, w=5.4, tone=5, nail=False):
    c.curve(pts, [w + 1.6, w + 1.4, w + .6], SKIN[1])
    c.curve(pts, [w, w - .2, w - 1.2], SKIN[tone])
    c.curve([(a - .3, b - w * .22) for a, b in pts], [w * .4, w * .36, w * .25], SKIN[min(7, tone + 1)])
    if nail:
        c.disc(pts[-1][0], pts[-1][1] - .4, 1.3, "#f3b3a0", 1.1)


@lru_cache(None)
def resting_arm():
    """Her left arm; mostly under the cape, the hand steadies the sketchbook."""
    c = Art(NECK)
    x, y = c.x, c.y
    m = c.mask(spline([(48, 110), (72, 98), (96, 102), (100, 116), (84, 130), (60, 133), (47, 129)], True))
    c.shade(m, .60 + .16 * np.sin((x * .5 - y * .8) * .55) - .16 * sm((y - 114) / 16), CREAM)
    c.outline(CREAM[0])
    hm = c.mask(spline([(49, 111), (38, 110), (28, 113), (22, 118), (26, 126), (38, 130), (49, 128)], True))
    c.shade(hm, .80 - .22 * sm((y - 114) / 14) + .05 * np.sin(y * .9), SKIN)
    finger(c, [(30, 126), (22, 129), (14, 131)], 4.6, 4)
    finger(c, [(28, 122), (17, 125.5), (7, 128)], 5.0, 5)
    finger(c, [(28, 118), (16, 120.5), (5, 123.5)], 5.2, 5)
    finger(c, [(30, 114.5), (19, 115.5), (9, 118)], 5.0, 5)
    finger(c, [(40, 111), (31, 108.4), (23, 110)], 5.0, 5)
    c.curve([(33, 114), (31, 119), (32, 125)], [.7, 1.2, .7], SKIN[3])
    c.curve([(21, 117.6), (20.4, 120), (20.6, 123)], 2.2, GOLD[1])
    c.curve([(20.8, 117.8), (20.2, 120), (20.4, 122.6)], 1.2, GOLD[4])
    cuff = [(49, 108), (50.5, 119), (49, 131)]
    c.curve(cuff, 7.0, GOLD[0])
    c.curve(cuff, 5.4, GREEN[3])
    for off in (-2.2, 2.2):
        c.curve([(a + off, b) for a, b in cuff], 1.2, GOLD[4] if off < 0 else GOLD[2])
    for b in (112, 117, 122, 127):
        c.dot(50.2, b, GOLD[4])
    return c.a


@lru_cache(None)
def drawing_arm(dx=0, dy=0, pencil=True):
    """Her right arm; the tip of the pencil sits at (-12 + dx, 121 + dy)."""
    c = Art(NECK)
    x, y = c.x, c.y
    T = (-12 + dx, 121 + dy)
    wx, wy = T[0] - 33, T[1] - 7
    # full gathered sleeve: upper arm, then forearm on the desk
    up = c.mask(spline([(-56, 12), (-74, 14), (-92, 32), (-106, 62), (-116, 92), (-116, 112), (-100, 124), (-84, 116), (-72, 92), (-62, 66), (-56, 40)], True))
    v = .72 + .15 * np.sin((x * .9 + y * .32) * .30 + 1.0) - .24 * sm((x + 84 + (y - 40) * .30) / 22) - .16 * sm((y - 98) / 20) + .07 * g(x, y, -92, 56, 9, 26)
    c.shade(up, v, CREAM)
    fo = c.mask(spline([(-114, 100), (-96, 90), (-76, 96), (wx - 4, wy - 11), (wx + 2, wy - 8), (wx + 2, wy + 9), (wx - 5, wy + 12), (-80, 131), (-104, 128), (-116, 116)], True))
    v = .76 - .30 * sm((y - 102) / 24) + .15 * np.sin((x * .75 - y * .55) * .34) * sm((x + 112) / 14)
    c.shade(fo, v, CREAM)
    c.curve([(-98, 91), (-86, 99), (-80, 108)], [.8, 1.8, .8], CREAM[2])
    c.curve([(-91, 90), (-76, 98), (-64, 100)], [.8, 1.5, .8], CREAM[3])
    c.curve([(-106, 104), (-94, 114), (-78, 117)], [.8, 1.7, .7], CREAM[2])
    c.curve([(-88, 28), (-98, 58), (-104, 84)], [.7, 1.6, .7], CREAM[3])
    c.curve([(-70, 24), (-78, 52), (-84, 82)], [.7, 1.9, .7], CREAM[2])
    c.outline(CREAM[0])
    H = lambda pts: [(T[0] + a, T[1] + b) for a, b in pts]
    # hand: back of the hand, curled fingers, then thumb over the pencil
    hm = c.mask(H(spline([(-33, -15), (-24, -20), (-14, -19), (-8, -13), (-9, -4), (-16, 2), (-26, 3), (-33, 0)], True)))
    c.put(c.mask(H(spline([(-34, -16), (-24, -21.2), (-13.4, -20.2), (-6.8, -13), (-8, -3), (-16, 3.2), (-26, 4.2), (-34, 1)], True))), SKIN[1])
    c.shade(hm, .84 - .26 * sm((y - T[1] + 12) / 14) - .06 * sm((x - T[0] + 18) / 10), SKIN)
    finger(c, H([(-20, -2), (-13, 1), (-8, 0.4)]), 4.8, 4)
    finger(c, H([(-19, -6), (-11, -3), (-5.4, -2.4)]), 5.0, 4)
    if pencil:
        pt = H([(0, 0), (-3, -7), (-19, -45)])
        c.poly(tube(pt[1:], [5.0, 5.0]), "#3b1c10")
        c.poly(tube(pt[1:], [3.2, 3.2]), "#2b7f78")
        c.poly(tube([(a - .9, b) for a, b in pt[1:]], [1.1, 1.1]), "#6cc0b2")
        c.poly(tube(H([(-17.6, -41.6), (-19, -45)]), [5.0, 5.0]), GOLD[3])
        c.poly(tube(H([(-19, -45), (-20.2, -48)]), [4.6, 4.0]), "#b9605a")
        c.poly(H([(0, 0), (-5.4, -6), (-1, -8)]), "#e8c48f")
        c.poly(H([(0.4, 0.4), (-2.2, -2.6), (-.4, -3.4)]), "#1c1210")
    finger(c, H([(-20, -17), (-11, -17.4), (-4.4, -9)]), 5.4, 6)
    finger(c, H([(-26, -7), (-16, -8.4), (-7.4, -8.2)]), 5.4, 5, True)
    c.curve(H([(-24, -13), (-20, -12), (-17, -12.4)]), [.7, 1.1, .7], SKIN[3])
    c.curve(H([(-12.6, -20), (-11, -17), (-11.4, -14.4)]), 2.2, GOLD[1])
    c.curve(H([(-13, -19.6), (-11.4, -17), (-11.8, -14.8)]), 1.1, GOLD[4])
    cuff = [(wx + 1, wy - 11), (wx + 3, wy), (wx + 1, wy + 11)]
    c.curve(cuff, 7.4, GOLD[0])
    c.curve(cuff, 5.8, GREEN[3])
    for off in (-2.4, 2.4):
        c.curve([(a + off, b) for a, b in cuff], 1.2, GOLD[4] if off < 0 else GOLD[2])
    for b in (-7, -2, 3, 8):
        c.dot(wx + 2.4, wy + b, GOLD[4])
    return c.a


# ================================================================== posing
BLINKS = (.19, .575, .70, .87)
DRAWING, MONITOR = .42, 0.0                                   # eyelids while drawing / looking up


def pose(t):
    """Timeline of the 6 s loop: draw, glance at the monitor, return."""
    look = pulse(t, .56, .80, .07)
    k = smooth(look)
    shut = max({-1: .7, 0: 1, 1: 1, 2: .6}.get(round((t - b) * 60), 0) for b in BLINKS)
    lid = DRAWING * (1 - k)
    lid += (1 - lid) * shut
    if shut or 0 < k < 1:
        lid = round(lid * 12) / 12
    gaze = (round(4 + 27 * k), round(11 - 7 * k))             # sketchbook -> monitor
    draw = 1 - pulse(t, .53, .84, .05)
    breath = round(.5 + .5 * wave(t, 2))
    return dict(t=t, look=look, lid=lid, gaze=gaze, draw=draw, breath=breath,
                lead=(round(2 * look), round(2 * (1 - look)) - breath))


def hair_phase(t):
    return round(t * 30) % 30


def figure(lid=0.0, gaze=(0, 0), lead=(0, 0), breath=0, phase=0):
    b = -breath
    return over((nape(), 0, b), (hair("behind", phase, lead), 0, 0), (torso(), 0, b), (head(lid, gaze), *lead),
                (hair("right", phase, lead), 0, 0), (cape(), 0, b), (hair("front", phase, lead), 0, 0), (earrings(), *lead))


def back_sprite(p):
    """All that sits behind the desk."""
    return figure(p["lid"], p["gaze"], p["lead"], p["breath"], hair_phase(p["t"]))


def tip(p):
    k, t = p["draw"], p["t"]
    return round(k * (11 * wave(t, 3) + 3.5 * wave(t, 13))), round(k * (3.4 * wave(t, 5, .2) + 1.8 * wave(t, 17)))


def arm_sprite(p):
    return over((resting_arm(), 0, 0), (drawing_arm(*tip(p)), 0, 0))
