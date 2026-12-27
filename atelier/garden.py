"""The fantastic garden outside the window (120 x 136 view)."""
from __future__ import annotations

import math

from engine import Canvas, mix, wave
from scenes import LEAF

GW, GH = 120, 136


def foliage(c, rng, cx, cy, rx, ry, ramp, glow=255, density=1.0):
    c.oval(cx, cy, rx, ry, ramp[0], glow)
    for _ in range(int(rx * ry * .55 * density)):
        a, q = rng.uniform(0, math.tau), math.sqrt(rng.random()) * 1.08
        x, y = cx + math.cos(a) * rx * q, cy + math.sin(a) * ry * q
        lit = (-(x - cx) / rx * .5 - (y - cy) / ry) * .5 + .5 + rng.uniform(-.25, .25)
        col = ramp[1] if lit < .45 else ramp[2] if lit < .85 else ramp[3]
        c.px(x, y, col, glow)
        c.px(x + 1, y, col, glow)
        if rng.random() < .5:
            c.px(x, y - 1, col, glow)


def bake(sc, rng):
    c = Canvas(GW, GH, sc["sky"][0])
    c.emi.paste(255, (0, 0, GW, GH))
    sky = sc["sky"]
    n = 14
    for i in range(n):                       # stepped sky with a dithered seam
        f = i / (n - 1) * (len(sky) - 1)
        k = min(int(f), len(sky) - 2)
        col = mix(sky[k], sky[k + 1], f - k)
        y = i * 6
        c.rect(0, y, GW, 60 if i == n - 1 else 6, col, 255)
        for x in range(i % 2, GW, 2):
            c.px(x, y - 1, col, 255)
    if sc["sun"] == "sun":
        for r, a in ((15, .3), (11, .55), (7, 1)):
            c.oval(84, 34, r, r, mix(sky[1], "#fff3c4", a), 255)
    if sc["sun"] == "moon":
        for r, a in ((15, .12), (12, .22)):
            c.oval(82, 32, r, r, mix(sky[1], "#e9e0ff", a), 255)
        c.oval(82, 32, 8, 8, "#f6eccb", 255)
        c.oval(86, 30, 7, 7, mix(sky[1], "#e9e0ff", .2), 255)
    elif sc["sun"] is None:                  # soft clouds
        for x, y, w in ((22, 30, 17), (80, 22, 20), (96, 44, 15)):
            for dx, dy, r in ((-w * .5, 2, w * .3), (0, 0, w * .42), (w * .5, 2, w * .3)):
                c.oval(x + dx, y + dy, r, r * .5, mix(sky[2], "#ffffff", .18), 255)
    # hills, far tower
    c.poly([(0, 82), (22, 70), (46, 78), (74, 66), (100, 76), (120, 70), (120, 136), (0, 136)], mix(sc["hill"][0], sky[-1], .35), 255)
    far = mix(sc["hill"][1], sky[-1], .22)
    for x, w, top in ((66, 7, 48), (74, 11, 40), (86, 6, 54)):
        c.rect(x, top, w, 80 - top, far, 255)
        c.poly([(x - 1, top), (x + w / 2 - .5, top - 13), (x + w, top)], mix(far, "#4b3a63", .4), 255)
        c.rect(x + w // 2, top + 6, 1, 3, "#f6d98a", 255)
        c.line([(x, top), (x, 78)], mix(far, sky[-1], .35), 1, 255)
    c.poly([(0, 94), (30, 82), (60, 90), (92, 80), (120, 90), (120, 136), (0, 136)], sc["hill"][0], 255)
    ramp = LEAF[sc["leaf"]]
    for x in range(4, 120, 13):
        foliage(c, rng, x, 98 + rng.randint(-3, 3), 9, 8, [mix(r, sc["hill"][0], .45) for r in ramp])
    # lawn, winding path, pond
    lawn = mix(ramp[1], sc["hill"][1], .5)
    c.rect(0, 101, GW, 40, lawn, 255)
    c.poly([(61, 101), (66, 101), (67, 106), (65, 112), (69, 119), (78, 128), (82, 136), (44, 136), (50, 127), (56, 119), (57, 112), (60, 106)], mix("#cbb089", sky[1], .35), 255)
    for _ in range(60):
        c.px(rng.randint(0, GW), rng.randint(103, 135), rng.choice(ramp[1:3]), 255)
    for _ in range(150 if sc.get("blooms") else 70):   # flower meadow
        x, y = rng.randint(14, 108), rng.randint(105, 134)
        if not 44 < x < 82:
            col = rng.choice(sc["flowers"])
            c.rect(x, y, 2 if y > 116 else 1, 1, col, 255)
            c.px(x, y + 1, ramp[2], 255)
    c.oval(94, 115, 17, 5, mix(ramp[0], sky[0], .4), 255)
    c.oval(94, 115, 15, 4, mix(sky[1], "#4a8f92", .4), 255)
    # garden arch
    wood = mix("#8a6a4c", sky[0], .3)
    for x in (52, 72):
        c.rect(x, 82, 2, 28, wood, 255)
    for i in range(20):
        a = math.pi * i / 19
        x, y = 63 - math.cos(a) * 11, 83 - math.sin(a) * 11
        c.rect(x, y, 2, 2, wood, 255)
        if i % 2 == 0:
            foliage(c, rng, x, y, 2.6, 2.4, ramp)
        if i % 4 == 1:
            c.rect(x, y, 2, 2, rng.choice(sc["flowers"]), 255)
    # tall tree on the left
    bark = mix("#4a2f24", sky[0], .15)
    c.poly([(8, 136), (12, 100), (10, 72), (15, 70), (18, 98), (24, 136)], bark, 255)
    c.line([(13, 84), (26, 66)], bark, 2, 255)
    c.line([(14, 80), (3, 62)], bark, 2, 255)
    for x, y, rx, ry in ((4, 58, 17, 13), (30, 56, 16, 11), (16, 42, 20, 14), (36, 40, 12, 8), (6, 30, 15, 10)):
        foliage(c, rng, x, y, rx, ry, ramp)
    # near flower beds
    for x, y, rx, ry in ((8, 130, 18, 9), (100, 131, 24, 9), (34, 134, 11, 6)):
        foliage(c, rng, x, y, rx, ry, ramp)
        for _ in range(int(rx * (1.8 if sc.get("blooms") else .9))):
            fx, fy = x + rng.uniform(-rx, rx), y - rng.uniform(-2, ry)
            col = rng.choice(sc["flowers"])
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                c.px(fx + dx, fy + dy, col, 255)
            c.px(fx, fy, mix(col, "#ffffff", .5), 255)
    return c


class Weather:
    """Animated things outside; each one completes whole cycles per loop."""

    def __init__(self, sc, rng):
        self.sc, self.kind = sc, sc["weather"]
        n = dict(rain=80, stars=46, leaves=20, petals=20, fireflies=14, butterflies=4, birds=4)[self.kind]
        self.p = [(rng.uniform(0, GW), rng.uniform(0, GH), rng.randint(1, 3), rng.random(), rng.randrange(4)) for _ in range(n)]
        self.glints = [(rng.uniform(0, 48), rng.uniform(24, 66), rng.random()) for _ in range(26)]
        self.drops = [(rng.uniform(4, GW - 4), rng.uniform(10, 120), rng.random(), rng.random() < .3) for _ in range(26)]

    def draw(self, c, t):
        sc, ramp = self.sc, LEAF[self.sc["leaf"]]
        for x, y, ph in self.glints:                 # leaves stirring on the tree
            if wave(t, 2, ph) > .35:
                c.px(x + 1, y, ramp[3], 255)
                c.px(x, y, ramp[2], 255)
        for i in range(5):                           # pond ripples
            x = 83 + i * 5 + round(wave(t, 1, i * .3) * 2)
            c.line([(x, 113 + i % 3 * 2), (x + 3, 113 + i % 3 * 2)], mix(sc["sky"][2], "#ffffff", .25), 1, 255)
        getattr(self, "_" + self.kind)(c, t)

    def _rain(self, c, t):
        for x, y, k, ph, _ in self.p:
            v = (y + (5 + 2 * k) * GH * t + ph * GH) % GH
            u = (x - v * .16) % GW
            c.line([(u, v), (u - 1, v + 5 + k)], mix(self.sc["sky"][3], "#e6f0f2", .25 * k), 1, 255)

    def _stars(self, c, t):
        for x, y, k, ph, s in self.p:
            y = y * .5
            if (x - 82) ** 2 + (y - 32) ** 2 < 260 or c.img.getpixel((min(int(x), GW - 1), int(y)))[2] < 70 and y > 20 and x < 50:
                continue
            b = .55 + .45 * wave(t, k, ph)
            col = mix(self.sc["sky"][1], "#fff6d8", round(b * 4) / 4)
            c.px(x, y, col, 255)
            if s == 0 and b > .6:
                for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    c.px(x + dx, y + dy, mix(self.sc["sky"][1], "#fff6d8", .45), 255)
        s = (t - .30) / .09                          # one shooting star per loop
        if 0 <= s <= 1:
            x, y = 104 - 52 * s, 8 + 26 * s
            for i in range(9):
                c.px(x + i * 1.6, y - i * .8, mix("#fffbe6", self.sc["sky"][1], i / 9), 255)
        self._fireflies(c, t, 8)

    def _fireflies(self, c, t, n=99):
        for x, y, k, ph, _ in self.p[:n]:
            b = wave(t, k, ph)
            if b > 0:
                u, v = x + 5 * wave(t, 1, ph), 88 + y * .3 + 4 * wave(t, 2, ph)
                c.px(u, v, "#fff0a0", 255)
                if b > .6:
                    for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        c.blend(u + dx, v + dy, "#e8c45a", .55)

    def _fall(self, c, t, cols):
        for x, y, k, ph, s in self.p:
            v = (y + (1 + k % 2) * (GH + 8) * t) % (GH + 8) - 4
            u = (x + 7 * wave(t, 2, ph) - v * .25) % GW
            col = cols[s % len(cols)]
            c.px(u, v, col, 255)
            c.px(u + 1, v + (1 if wave(t, 4, ph) > 0 else 0), mix(col, "#ffffff", .2), 255)
            if k == 3:
                c.px(u, v + 1, mix(col, "#40201a", .25), 255)

    def _leaves(self, c, t):
        self._fall(c, t, ("#d9782c", "#efb44c", "#a8421f", "#e39a3a"))

    def _petals(self, c, t):
        self._fall(c, t, self.sc["flowers"])

    def _butterflies(self, c, t):
        for i, (x, y, k, ph, _) in enumerate(self.p):
            u, v = 60 + 38 * wave(t, 1, ph) + i * 3, 86 + y * .2 + 8 * wave(t, 2, ph)
            col = self.sc["flowers"][i % 3]
            w = 2 if wave(t, 15, ph) > 0 else 1
            for j in range(1, w + 1):
                for sd in (-1, 1):
                    c.px(u + sd * j, v - j + 1, col, 255)
                    c.px(u + sd * j, v - j, mix(col, "#ffffff", .3), 255)
            c.px(u, v, "#4a2c22", 255)

    def _birds(self, c, t):
        for i, (x, y, k, ph, _) in enumerate(self.p):
            u, v = (x + GW * 1.3 * t) % (GW * 1.3) - 10, 18 + i * 7 + 2 * wave(t, 2, ph)
            up = -1 if wave(t, 10, ph) > 0 else 1
            for dx, dy in ((0, 0), (-1, up), (1, up), (-2, up), (2, up)):
                c.px(u + dx, v + dy, "#6a5a60", 255)

    def glass(self, c, t):
        """Droplets on the pane, only when it rains."""
        if self.kind != "rain":
            return
        for x, y, ph, runs in self.drops:
            v = (y + (GH * t if runs else 0)) % GH
            if runs:
                for j in range(1, 7):
                    c.blend(x, v - j, "#dfeaec", .22)
            c.px(x, v, "#e9f3f3", 255)
            c.blend(x, v + 1, "#3d4e5c", .5)
            c.blend(x + 1, v, "#b9c9cf", .6)
