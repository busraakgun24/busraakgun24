# The Wandering Artist

A small pixel-art atelier that lives at the bottom of the profile page. Every day at midnight
(Turkey time) GitHub Actions paints a new looping GIF and publishes it to the `atelier-output` branch.

| Day | Scene |
|---|---|
| Monday | Rainy atelier |
| Tuesday | Sunny artist morning |
| Wednesday | Starry night |
| Thursday | Autumn garden |
| Friday | Drawing by candlelight |
| Saturday | Open window in bloom |
| Sunday | Books and coffee |

The weekday picks the atmosphere; the date itself reshuffles books, flowers, stars and leaves,
so two Mondays are never identical.

| File | Role |
|---|---|
| `scenes.py` | colours, light and weather of the seven days (start here to tweak) |
| `artist.py` | the artist: cached high-detail sprites, posed per frame |
| `assets/` | her approved face, crown and earrings as fixed pixel art, plus their masks |
| `garden.py` | the view outside and its weather |
| `room.py` | walls, shelves, desk and moving props |
| `engine.py` | pixel canvas, stepped light, GIF writer |
| `render.py` | command line entry point |

The room is painted in 2x pixels; the artist uses the full 960x400 grid so her face, hair and
embroidery have room for detail. Her face is never redrawn: it moves by whole pixels and only the
eyelids and irises are repainted. `design_sheet.py` makes local previews of her.

```bash
pip install -r requirements.txt
python render.py                     # build/today.gif
python render.py --date 2027-01-06   # any date
python render.py --week build/week   # all seven
python -m unittest -v
```
