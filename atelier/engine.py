"""Small pixel-art engine: canvas, lock/leaf primitives, banded light, GIF output."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFile

W, H = 480, 200          # native pixel-art resolution
SCALE = 2                # nearest-neighbour upscale used in the GIF
FRAMES = 60
FRAME_MS = 100           # 60 x 100 ms = a 6 second loop
TAU = math.tau

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def rgb(h):
    if isinstance(h, tuple):
        return h
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def wave(t, cycles=1, phase=0.0):
    """Sine that always closes over the loop (cycles must be an integer)."""
    return math.sin(TAU * (t * cycles + phase))


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pulse(t, start, end, ease=0.05):
    """0 -> 1 -> 0 window inside the loop."""
    return smooth((t - start) / ease) * (1 - smooth((t - end) / ease))


class Canvas:
    """RGB picture plus an emission mask (255 = ignores room lighting)."""

    def __init__(self, w=W, h=H, color="#000000"):
        self.img = Image.new("RGB", (w, h), rgb(color))
        self.emi = Image.new("L", (w, h), 0)
        self._bind()

    def _bind(self):
        self.d = ImageDraw.Draw(self.img)
        self.e = ImageDraw.Draw(self.emi)
        self.d.fontmode = self.e.fontmode = "1"

    def copy(self):
        c = Canvas.__new__(Canvas)
        c.img, c.emi = self.img.copy(), self.emi.copy()
        c._bind()
        return c

    @staticmethod
    def _r(pts):
        return [(int(round(x)), int(round(y))) for x, y in pts]

    def poly(self, pts, c, glow=0):
        pts = self._r(pts)
        self.d.polygon(pts, fill=rgb(c))
        self.e.polygon(pts, fill=glow)

    def line(self, pts, c, w=1, glow=0):
        pts = self._r(pts)
        self.d.line(pts, fill=rgb(c), width=w)
        self.e.line(pts, fill=glow, width=w)

    def rect(self, x, y, w, h, c, glow=0):
        if w <= 0 or h <= 0:
            return
        x, y, w, h = (int(round(v)) for v in (x, y, w, h))
        box = (x, y, x + w - 1, y + h - 1)
        self.d.rectangle(box, fill=rgb(c))
        self.e.rectangle(box, fill=glow)

    def oval(self, cx, cy, rx, ry, c, glow=0):
        box = tuple(int(round(v)) for v in (cx - rx, cy - ry, cx + rx, cy + ry))
        self.d.ellipse(box, fill=rgb(c))
        self.e.ellipse(box, fill=glow)

    def px(self, x, y, c, glow=0):
        x, y = int(round(x)), int(round(y))
        self.d.point((x, y), fill=rgb(c))
        self.e.point((x, y), fill=glow)

    def sprite(self, x, y, rows, pal, glow=0, flip=False):
        for j, row in enumerate(rows):
            if flip:
                row = row[::-1]
            for i, ch in enumerate(row):
                if ch in pal:
                    self.px(x + i, y + j, pal[ch], glow)

    def paste(self, other, xy, mask=None):
        self.img.paste(other.img, xy, mask)
        self.emi.paste(other.emi, xy, mask)

    def blend(self, x, y, c, a, glow=None):
        """Soft single pixel."""
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.img.width and 0 <= y < self.img.height:
            self.d.point((x, y), fill=mix(self.img.getpixel((x, y)), c, a))
            if glow is not None:
                self.e.point((x, y), fill=max(glow, self.emi.getpixel((x, y))))


def bezier(p, n=16):
    out = []
    for i in range(n + 1):
        s = i / n
        a, b, c, d = (1 - s) ** 3, 3 * s * (1 - s) ** 2, 3 * s * s * (1 - s), s ** 3
        out.append((a * p[0][0] + b * p[1][0] + c * p[2][0] + d * p[3][0],
                    a * p[0][1] + b * p[1][1] + c * p[2][1] + d * p[3][1]))
    return out


def ribbon(spine, widths):
    """Closed outline of a variable-width stroke."""
    left, right = [], []
    n = len(spine)
    for i, (x, y) in enumerate(spine):
        x0, y0 = spine[max(0, i - 1)]
        x1, y1 = spine[min(n - 1, i + 1)]
        dx, dy = x1 - x0, y1 - y0
        m = math.hypot(dx, dy) or 1
        nx, ny = -dy / m, dx / m
        w = widths[i] / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return left + right[::-1]


_YY, _XX = np.mgrid[0:H, 0:W]
_DITHER = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]


def light_map(ambient, lights, bands=9):
    """Stepped, lightly dithered radial lights. Each light: x, y, radius, color, power."""
    out = np.ones((H, W, 3)) * np.array(ambient)
    for x, y, r, color, power in lights:
        d = np.sqrt((_XX - x) ** 2 + ((_YY - y) * 1.15) ** 2) / r
        f = np.clip(1 - d, 0, 1) ** 1.5
        f = np.floor(f * bands + _DITHER * 0.75) / bands
        out += f[..., None] * (np.array(rgb(color)) / 255.0) * power
    return out


def compose(canvas, light, overlay=None):
    a = np.asarray(canvas.img, dtype=np.float32)
    e = np.asarray(canvas.emi, dtype=np.float32)[..., None] / 255.0
    out = a * light * (1 - e) + a * e
    if overlay is not None:
        out = out + overlay * (1 - out / 255.0).clip(0, 1)
    return out.clip(0, 255).astype(np.uint8)


def build_palette(frames, colors=160, keep=()):
    """One palette for the whole loop; small accents are weighted up so gold/teal survive."""
    colors -= len(keep)
    sample = np.concatenate([f.reshape(-1, 3) for f in frames[::max(1, len(frames) // 8)]])
    key = (sample.astype(np.uint32) >> 2) @ np.array([4096, 64, 1], dtype=np.uint32)
    _, idx, count = np.unique(key, return_index=True, return_counts=True)
    rep = np.ceil(count ** 0.42).astype(int)
    pix = np.repeat(sample[idx], rep, axis=0)
    side = int(math.ceil(math.sqrt(len(pix))))
    pad = np.resize(pix, (side * side, 3)).reshape(side, side, 3)
    pal = Image.fromarray(pad).quantize(colors, method=Image.Quantize.MEDIANCUT, kmeans=2)
    lut = pal.getpalette()[:colors * 3]
    lut += [0] * (colors * 3 - len(lut)) + [int(v) for c in keep for v in c]
    pal.putpalette(lut)
    return pal


def settle(frames, tolerance):
    """Hold a pixel at its last shown colour until it changes visibly (keeps GIF deltas small)."""
    shown = frames[0].copy()
    out = [shown.copy()]
    for f in frames[1:]:
        moved = np.abs(f.astype(np.int16) - shown).max(axis=2) > tolerance
        shown[moved] = f[moved]
        out.append(shown.copy())
    return out


def save_gif(path, frames, colors=240, tolerance=8, keep=()):
    """keep: exact colours that must survive quantisation (the artist's ramps)."""
    pal = build_palette(frames, colors, keep)
    lut = np.array(pal.getpalette()[:colors * 3], dtype=np.uint8).reshape(-1, 3)
    clear = colors                                  # transparent index = "same as before"
    h, w = frames[0].shape[:2]
    seq, prev = [], None
    for f in settle(frames, tolerance):
        idx = np.asarray(Image.fromarray(f).quantize(palette=pal, dither=Image.Dither.NONE)).copy()
        cur = idx.copy()
        if prev is not None:
            idx[idx == prev] = clear
        prev = cur
        im = Image.frombytes("P", (w, h), idx.tobytes())
        im.putpalette(np.vstack([lut, [[0, 0, 0]]]).astype(np.uint8).tobytes())
        seq.append(im)
    write_gif(path, seq, clear)


def write_gif(path, seq, clear):
    """Write pre-differenced frames as they are, cropped to what changed."""
    w, h = seq[0].size
    head = seq[0].getpalette()
    bits = max(1, math.ceil(math.log2(clear + 1)))
    table = bytes(head[:3 * 2 ** bits]).ljust(3 * 2 ** bits, b"\0")
    le = lambda v: int(v).to_bytes(2, "little")
    with open(path, "wb") as fp:
        fp.write(b"GIF89a" + le(w) + le(h) + bytes([0xF0 | (bits - 1), 0, 0]) + table)
        fp.write(b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\0\0\0")          # loop forever
        for k, im in enumerate(seq):
            box = (0, 0, w, h)
            if k:
                a = np.asarray(im) != clear
                ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]
                box = (xs[0], ys[0], xs[-1] + 1, ys[-1] + 1) if len(ys) else (0, 0, 1, 1)
                box = tuple(int(v) for v in box)
            part = im.crop(box)
            fp.write(b"\x21\xF9\x04" + bytes([0x04 | (1 if k else 0)]) + le(FRAME_MS // 10) + bytes([clear, 0]))
            fp.write(b"\x2C" + le(box[0]) + le(box[1]) + le(part.width) + le(part.height) + b"\0" + bytes([bits]))
            part.encoderconfig = (bits, False)
            ImageFile._save(part, fp, [("gif", (0, 0) + part.size, 0, "P")])
            fp.write(b"\0")
        fp.write(b"\x3B")
