"""Render the living atelier.

    python render.py                      today's scene -> build/today.gif
    python render.py --date 2027-01-06    the scene of any date
    python render.py --week build/week    one GIF per weekday
"""
from __future__ import annotations

import argparse
import datetime as dt
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import artist
import garden
import room
from engine import FRAMES, H, SCALE, W, Canvas, compose, light_map, rgb, save_gif, wave
from scenes import SCENES

HERE = Path(__file__).resolve().parent


def today():
    """Date in Turkey (UTC+3 all year), so the scene turns over at local midnight."""
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).date()


def shafts(sc):
    """Stepped sunbeams falling from the window into the room."""
    if "shafts" not in sc:
        return None
    color, power = sc["shafts"]
    yy, xx = np.mgrid[0:H, 0:W]
    out = np.zeros((H, W, 3), dtype=np.float32)
    u = xx - yy * 0.95                       # slanted coordinate
    for lo, hi, a in ((62, 82, 1), (90, 104, .7), (112, 136, .85)):
        inside = (u > lo) & (u < hi) & (yy > 24) & (xx > 108)
        fade = np.clip(1 - (yy - 24) / 170, 0, 1)
        out[inside] += (np.array(rgb(color)) * power * a)[None] * (np.floor(fade[inside] * 6) / 6)[:, None]
    return out


def double(a):
    return a.repeat(SCALE, axis=0).repeat(SCALE, axis=1)


def paste(pic, src, mask):
    pic[mask] = src[mask]


def view(pic):
    """The part of the picture covered by the artist's sprite canvas."""
    x, y = artist.ORIGIN
    return pic[y:y + artist.VH, x:x + artist.VW]


class Atelier:
    def __init__(self, date):
        self.date, self.sc = date, SCENES[date.weekday()]
        rng = random.Random(date.toordinal())      # small details differ every single day
        self.garden = garden.bake(self.sc, rng)
        self.weather = garden.Weather(self.sc, rng)
        self.room, self.desk = room.bake(self.sc, rng)
        self.ivy = room.Ivy(self.sc, rng)
        self.beams = shafts(self.sc)
        self._tint = None
        self.motes = [(rng.uniform(90, 470), rng.uniform(20, 170), rng.randint(1, 2), rng.random(), rng.uniform(3, 9))
                      for _ in range(self.sc["motes"])]
        self.petals = [(rng.uniform(110, 330), rng.random(), rng.random(), rng.randrange(9)) for _ in range(9)]

    def flicker(self, t, ph=0.0, depth=.12):
        f = 1 - depth + depth * (.6 * wave(t, 4, ph) + .4 * wave(t, 11, ph * 2))
        return round(f * 25) / 25                  # stepped, so still areas stay still

    def frame(self, i):
        """One finished 960x400 picture: the room in 2x pixels, the artist in full detail."""
        t, sc = i / FRAMES, self.sc
        p = artist.pose(t)
        fl, fa = self.flicker(t), self.flicker(t, .37, .16)
        lm = self.light(t, fl, fa)
        back = self.background(t, fa)
        pic = double(compose(back, lm))
        self.place(pic, artist.back_sprite(p), fl)

        front = self.desk[0].copy()
        room.screen(front, sc, t)
        room.lamp(front, sc["lamp"] * fl)
        room.page(front, t)
        room.sketch(front, sc, t)
        paste(pic, double(compose(front, lm)), double(np.asarray(room.keyed_mask(front)) > 0))
        arms = artist.arm_sprite(p)
        shade = artist.shift(arms, -3, 5)[..., 3] > 0       # contact shadow on the desk
        view(pic)[shade & (artist.YY > 305)] = view(pic)[shade & (artist.YY > 305)] * .62
        self.place(pic, arms, fl)

        top = Canvas(color=room.KEY)
        room.candles(top, t, sc["candles"])
        if sc["weather"] == "petals":
            self.draw_petals(top, t)
        paste(pic, double(compose(top, lm)), double(np.asarray(room.keyed_mask(top)) > 0))
        if sc.get("coffee"):
            low = Canvas()
            low.img.paste(Image.fromarray(pic[::SCALE, ::SCALE]))
            before = np.asarray(low.img).copy()
            room.steam(low, t, 325, 159)
            after = np.asarray(low.img)
            paste(pic, double(after), double((after != before).any(axis=2)))
        glow = double(self.overlay(t))
        return (pic + glow * (1 - pic / 255.0)).clip(0, 255).astype(np.uint8)

    def background(self, t, fa):
        g = self.garden.copy()
        self.weather.draw(g, t)
        self.weather.glass(g, t)
        c = Canvas()
        c.paste(g, room.GARDEN_AT)
        c.paste(self.room[0], (0, 0), self.room[1])
        room.curtain(c, t, self.sc)
        self.ivy.draw(c, t)
        room.lantern(c, t, self.sc["lantern"] * fa)
        return c

    def tint(self):
        """One steady light colour for the whole figure, so her hand-picked ramps stay intact."""
        if self._tint is None:
            m = self.light(0, 1, 1)[40:160, 215:318].mean(axis=(0, 1))
            m = m / m.max() * np.clip(m.max(), .92, 1.0)
            self._tint = m * .45 + m.mean() * .55 + np.array((.035, 0, -.01))
        return self._tint

    def place(self, pic, sprite, fl):
        m = sprite[..., 3] > 0
        col = sprite[..., :3].astype(np.float32) * self.tint()
        color, power = self.sc["window"]                    # rim of window and lamp light on her left side
        if self.sc["lamp"] > .5 or self.sc["candles"]:
            color, power = "#ffbf70", .34 * fl
        rim = m & ~artist.shift(sprite, 2, 0)[..., 3].astype(bool) & (artist.XX < 200)
        col[rim] += (np.array(rgb(color)) - col[rim]).clip(0) * power * .8
        view(pic)[m] = col[m].clip(0, 255)

    def ramps(self):
        """Her most used colours under today's light; reserved in the GIF palette."""
        s = np.concatenate([artist.back_sprite(artist.pose(t)).reshape(-1, 4) for t in (0, .68)])
        u, n = np.unique(s[s[:, 3] > 0][:, :3], axis=0, return_counts=True)
        u = u[np.argsort(-n)][:84]
        return np.unique((u * self.tint()).clip(0, 255).astype(np.uint8), axis=0)

    def light(self, t, fl, fa):
        sc = self.sc
        lights = [(151, 80, 190, *sc["window"]),
                  (92, 124, 150, "#ffc878", sc["lamp"] * fl),
                  (338, 44, 110, "#ffd08a", sc["lantern"] * fa * .8),
                  (379, 120, 70, "#dfe6c8", .22),
                  (250, 92, 112, "#ffc992", sc["face"])]          # soft key light on the artist
        for k, (x, y, h) in enumerate(room.CANDLES[:sc["candles"]]):
            lights.append((x, y - h - 4, 92, "#ffb055", .52 * self.flicker(t, k * .23, .18)))
        return light_map(sc["ambient"], lights)

    def overlay(self, t):
        o = np.zeros((H, W, 3), dtype=np.float32)
        if self.beams is not None:
            o += self.beams
        for x, y, k, ph, r in self.motes:
            b = wave(t, k, ph)
            if b <= 0:
                continue
            u = int(x + r * wave(t, 1, ph))
            v = int(y + r * .8 * wave(t, 1, ph + .3) - 4 * wave(t, 2, ph))
            if 240 < u < 290 and 42 < v < 98:            # never land on her face
                continue
            if 1 <= u < W - 1 and 1 <= v < H - 1:
                b = .5 if b < .5 else 1
                col = np.array((255, 220, 140))
                o[v, u] += col * b
                if b == 1:
                    for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        o[v + dy, u + dx] += col * .3
        return o

    def draw_petals(self, c, t):
        for x, q, ph, s in self.petals:
            v = (q + t) % 1
            u = x + 60 * v + 9 * wave(t, 2, ph)
            col = self.sc["flowers"][s % 3]
            c.rect(u, 40 + v * 135, 2, 1, col)
            c.px(u + (1 if wave(t, 5, ph) > 0 else 0), 41 + v * 135, col)

    def frames(self):
        return [self.frame(i) for i in range(FRAMES)]


def render(date, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    a = Atelier(date)
    save_gif(path, a.frames(), keep=a.ramps())
    print(f"{date} {a.sc['key']:<10} {a.sc['title']:<24} {path.stat().st_size / 1e6:.2f} MB  {path}")
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--date", type=dt.date.fromisoformat, default=None)
    ap.add_argument("--out", default=str(HERE / "build" / "today.gif"))
    ap.add_argument("--week", metavar="DIR", help="render all seven weekdays into DIR")
    a = ap.parse_args()
    date = a.date or today()
    if a.week:
        monday = date - dt.timedelta(days=date.weekday())
        days = [monday + dt.timedelta(days=i) for i in range(7)]
        with ProcessPoolExecutor(max_workers=4) as pool:
            list(pool.map(render, days, [Path(a.week) / f"{i + 1}-{sc['key']}.gif" for i, sc in enumerate(SCENES)]))
    else:
        render(date, a.out)


if __name__ == "__main__":
    main()
