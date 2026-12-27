"""python -m unittest -v   (run inside atelier/)"""
import datetime as dt
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

import artist
import render
from engine import FRAME_MS, FRAMES, H, SCALE, W
from scenes import SCENES

REPO = Path(__file__).resolve().parent.parent
# native-pixel boxes (x0, y0, x1, y1) that must visibly live
REGIONS = dict(hair=(222, 100, 246, 146), hand=(236, 142, 262, 168), lamp=(72, 98, 114, 123), window=(108, 40, 190, 134),
               page=(134, 143, 165, 163), screen=(346, 98, 412, 141), lantern=(326, 20, 350, 60), eyes=(246, 60, 280, 78))


def decode(path):
    with Image.open(path) as im:
        out, ms = [], []
        for i in range(im.n_frames):
            im.seek(i)
            out.append(np.asarray(im.convert("RGB"))[::SCALE, ::SCALE].astype(int))
            ms.append(im.info["duration"])
        return out, ms, im.size, im.info.get("loop")


class DailyScene(unittest.TestCase):
    def test_each_weekday_has_its_own_scene(self):
        monday = dt.date(2026, 12, 28)
        keys = [render.Atelier(monday + dt.timedelta(days=i)).sc["key"] for i in range(7)]
        self.assertEqual(keys, ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])

    def test_same_date_is_reproducible_and_next_week_differs(self):
        d = dt.date(2026, 12, 28)
        a, b, c = (render.Atelier(x).frame(3) for x in (d, d, d + dt.timedelta(days=7)))
        self.assertTrue((a == b).all())
        self.assertFalse((a == c).all())

    def test_day_turns_at_istanbul_midnight(self):
        real = dt.datetime
        class Fake(real):
            @classmethod
            def now(cls, tz=None):
                return real(2026, 12, 28, 21, 7, tzinfo=dt.timezone.utc).astimezone(tz)
        render.dt.datetime = Fake
        try:
            self.assertEqual(render.today(), dt.date(2026, 12, 29))
        finally:
            render.dt.datetime = real


class Gif(unittest.TestCase):
    def check(self, day):
        date = dt.date(2026, 12, 28) + dt.timedelta(days=day)
        with tempfile.TemporaryDirectory() as tmp:
            path = render.render(date, Path(tmp) / "x.gif")
            size = path.stat().st_size
            frames, ms, dims, loop = decode(path)
        self.assertEqual((len(frames), dims, loop), (FRAMES, (W * SCALE, H * SCALE), 0))
        self.assertEqual(set(ms), {FRAME_MS})
        self.assertLess(size, 5_000_000)
        for name, (x0, y0, x1, y1) in REGIONS.items():
            v = np.stack([f[y0:y1, x0:x1] for f in frames])
            alive = ((v.max(0) - v.min(0)).max(axis=2) > 8).mean()
            self.assertGreater(alive, .02, f"{SCENES[day]['key']}: {name} is frozen")
        # decoded picture stays faithful to the painted one
        src = render.Atelier(date).frame(47)[::SCALE, ::SCALE].astype(int)
        self.assertLess(np.abs(src - frames[47]).mean(), 5)
        # last -> first step is no bigger than an ordinary step, so the loop has no jump
        steps = [np.abs(a - b).mean() for a, b in zip(frames, frames[1:] + frames[:1])]
        self.assertLess(steps[-1], max(steps[:-1]) * 1.5)


for _i, _s in enumerate(SCENES):
    setattr(Gif, f"test_{_i + 1}_{_s['key']}", lambda self, i=_i: self.check(i))


class Anatomy(unittest.TestCase):
    def test_face_never_deforms(self):
        """Outside the eyes every face pixel equals the approved portrait in all 60 frames."""
        a = artist.asset("head")
        still = artist.asset("masks")[..., 0] > 0
        for e in artist.EYES:
            x, y = zip(*(e["wing"] + e["up"] + e["low"] + e["lids"]))
            x0, x1, y0, y1 = (int(v * artist.UNIT) for v in (min(x) - 8, max(x) + 8, min(y) - 10, max(y) + 18))
            still[y0:y1 + 1, x0:x1 + 1] = False
        self.assertGreater(still.sum(), 4800)
        (hx, hy), (h, w) = artist.HEAD, still.shape
        for i in range(FRAMES):
            p = artist.pose(i / FRAMES)
            dx, dy = p["lead"]
            self.assertTrue(isinstance(dx, int) and isinstance(dy, int))
            part = artist.back_sprite(p)[hy + dy:hy + dy + h, hx + dx:hx + dx + w]
            self.assertTrue((part[still] == a[still]).all(), f"frame {i}")

    def test_head_moves_gently(self):
        s = [artist.pose(i / FRAMES)["lead"] for i in range(FRAMES + 1)]
        for a, b in zip(s, s[1:]):
            self.assertLessEqual(max(abs(a[0] - b[0]), abs(a[1] - b[1])), 1)

    def test_she_blinks_and_looks_at_the_monitor(self):
        p = [artist.pose(i / FRAMES) for i in range(FRAMES)]
        self.assertGreaterEqual(sum(q["lid"] == 1 for q in p), 3)
        self.assertGreater(sum(q["look"] > .9 and q["lid"] == 0 for q in p), 6)


class Wiring(unittest.TestCase):
    def test_readme_points_at_what_the_workflow_publishes(self):
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        flow = (REPO / ".github/workflows/atelier.yml").read_text(encoding="utf-8")
        m = re.search(r"raw\.githubusercontent\.com/([\w-]+/[\w-]+)/([\w-]+)/(\S+\.gif)", readme)
        self.assertEqual(m.group(1), "busraakgun24/busraakgun24")
        self.assertIn(f"OUTPUT_BRANCH: {m.group(2)}", flow)
        self.assertIn(f'"$out/{m.group(3)}"', flow)


if __name__ == "__main__":
    unittest.main()
