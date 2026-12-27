"""Local design previews (not used by the daily workflow).

    python design_sheet.py             build/character_sheet.png
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import artist as A

OUT = Path(__file__).resolve().parent / "build"
VELVET = ["#2b2138", "#3f3151", "#55446c", "#6f5b88", "#8c78a4"]
BG, FRAME, TEXT = (86, 110, 95), (184, 132, 47), (245, 214, 132)
TALL = 560


def tall(*parts):
    """Stack sprites whose neck sits at y = 207 + drop on a taller sheet."""
    im = Image.new("RGBA", (A.VW, TALL))
    for a, y in parts:
        s = Image.fromarray(a)
        im.paste(s, (0, y), s)
    return im


def chair():
    c = A.Art((165, 207))
    m = c.mask(A.spline([(-104, 200), (-112, 80), (-116, 0), (-98, -62), (-50, -92), (0, -100), (50, -92), (98, -62), (116, 0), (112, 80), (104, 200)], True))
    c.shade(m, .55 + .10 * np.sin(c.x * .11) * np.sin(c.y * .11 + .5) - .2 * A.sm((c.x - 20) / 90), VELVET)
    rail = [(-108, 190), (-114, 80), (-118, 0), (-100, -64), (-51, -95), (0, -103), (51, -95), (100, -64), (118, 0), (114, 80), (108, 190)]
    c.curve(rail, 10, A.LEATHER[0]); c.curve(rail, 8, A.LEATHER[2]); c.curve([(a - 1, b - 1) for a, b in rail], 2, A.LEATHER[4])
    c.curve([(a * .95, b * .95) for a, b in rail], 1.4, A.GOLD[3])
    return c.a


def lower():
    """Skirt, boots and chair seat; canvas origin is 60 px above the lap."""
    c = A.Art((165, -40))
    seat = c.mask(A.spline([(-112, 128), (-60, 118), (60, 118), (112, 128), (114, 172), (0, 180), (-114, 172)], True))
    c.shade(seat, .5 - .3 * A.sm((c.y - 150) / 24), VELVET)
    for sd in (-1, 1):                                    # legs and arm rests
        c.curve([(sd * 104, 168), (sd * 106, 240), (sd * 112, 322)], [12, 9, 7], A.LEATHER[1])
        c.curve([(sd * 102.6, 168), (sd * 104.6, 240), (sd * 110.6, 322)], [4, 3, 2], A.LEATHER[3])
    c.curve([(-112, 172), (0, 181), (112, 172)], 8, A.LEATHER[1]); c.curve([(-112, 171), (0, 179.4), (112, 171)], 2.4, A.LEATHER[4])
    for sd in (-1, 1):                                    # boots
        m = c.mask(A.spline([(sd * 14, 318), (sd * 46, 318), (sd * 50, 338), (sd * 42, 350), (sd * 18, 350), (sd * 10, 338)], True))
        c.shade(m, .62 - .3 * A.sm((c.y - 330) / 20), A.LEATHER); c.curve([(sd * 12, 349), (sd * 48, 349)], 3, A.LEATHER[0])
    m = c.mask(A.spline([(-66, 104), (-88, 134), (-92, 172), (-88, 230), (-94, 300), (-100, 326), (-50, 336), (0, 330), (50, 336), (100, 326), (94, 300), (88, 230), (92, 172), (88, 134), (66, 104)], True))
    x, y = c.x, c.y
    lap = A.g(x, y, -44, 158, 34, 26) + A.g(x, y, 44, 158, 32, 26)
    fall = A.sm((y - 172) / 34)
    v = .42 + .26 * lap - .13 * A.g(x, y, 0, 200, 12, 70) + .20 * np.sin(x * .17 + 1.4 * np.sin(y * .013) + .6) * fall - .14 * A.sm((x - 20) / 70)
    v += (((A.XX.astype(int) + A.YY.astype(int)) % 4) == 0) * .05
    c.shade(m, v, A.GREEN)
    hem = [(-99, 316), (-50, 325), (0, 319), (50, 325), (99, 316)]
    for off, w, col in ((0, 17, A.TEAL[1]), (-8, 1.6, A.GOLD[3]), (8, 2.0, A.GOLD[3]), (6, 1, A.GOLD[1])):
        c.curve([(a, b + off) for a, b in hem], w, col, m)
    sp = A.spline(hem, n=16)
    for i in range(3, len(sp), 6):
        a, b = sp[i]
        if i % 12 == 3:
            A.flower(c, a, b, 5.6, "#48b4b1", "#c2f6ea", A.GOLD[4], m)
        else:
            A.star(c, a, b, 4.6, clip=m)
    for x0, y0, sd in ((-62, 296, 1), (62, 296, -1)):     # climbing embroidery
        vine = [(x0, y0), (x0 + 9 * sd, y0 - 22), (x0 - 4 * sd, y0 - 44), (x0 + 7 * sd, y0 - 66), (x0, y0 - 88)]
        c.curve(vine, 1.5, A.GOLD[2], m)
        for k, (a, b) in enumerate(vine):
            s = sd if k % 2 else -sd
            c.curve([(a, b), (a + 6 * s, b - 1), (a + 9 * s, b - 6), (a + 5.5 * s, b - 9), (a + 4 * s, b - 6)], [1.2, 1.6, 1.2, .9], A.GOLD[3], m)
            c.curve([(a, b - 3), (a - 5 * s, b - 6), (a - 6 * s, b - 11)], [1, 2.8, .7], A.GOLD[2], m)
            if k % 2:
                A.flower(c, a, b, 5.6, "#ead1c0" if k == 1 else "#48b4b1", "#fff6ea", A.GOLD[4], m)
    c.outline(A.GREEN[0], m)
    # sketchbook on her lap
    c.poly([(-74, 108), (76, 108), (88, 145), (-86, 145)], A.LEATHER[0]); c.poly([(-72, 107), (74, 107), (85, 142), (-83, 142)], A.CREAM[3])
    c.poly([(-71, 107), (-1, 107), (-1, 140), (-81, 140)], A.CREAM[4]); c.poly([(2, 107), (73, 107), (83, 140), (2, 140)], A.CREAM[5])
    return c.a


def sheet():
    front = Image.fromarray(A.figure())
    bust = Image.fromarray(A.over((A.figure(), 0, 0), (A.drawing_arm(0, 0, False), 0, 0)))
    p = A.pose(.10)
    draw = Image.fromarray(A.over((A.back_sprite(p), 0, 0), (A.arm_sprite(p), 0, 0)))
    seated = tall((chair(), 0), (A.figure(), 0), (lower(), 247), (A.over((A.resting_arm(), 0, 0), (A.drawing_arm(0, 0), 0, 0)), 0))
    try:
        font = ImageFont.truetype("georgia.ttf", 26)
    except OSError:
        font = ImageFont.load_default(26)
    im = Image.new("RGB", (1980, 2090), (38, 28, 24))
    d = ImageDraw.Draw(im)

    def panel(x, y, w, h, art, box, z, title):
        d.rectangle((x - 4, y - 4, x + w + 3, y + h + 3), fill=FRAME)
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=BG)
        part = art.crop(box).resize(((box[2] - box[0]) * z, (box[3] - box[1]) * z), 0)
        im.paste(part, (x + (w - part.width) // 2, y + h - part.height), part)
        d.text((x + 14, y + 10), title, font=font, fill=TEXT)
    panel(30, 30, 900, 930, front, (75, 42, 255, 228), 5, "1  Önden portre")
    panel(960, 30, 990, 930, bust, (0, 40, 330, 299), 3, "2  Üst gövde")
    panel(30, 1000, 900, 1060, seated, (0, 36, 330, 560), 2, "3  Oturur poz")
    panel(960, 1000, 990, 1060, draw, (0, 40, 330, 345), 3, "4  Çizim pozu")
    OUT.mkdir(exist_ok=True)
    im.save(OUT / "character_sheet.png")


if __name__ == "__main__":
    sheet()
