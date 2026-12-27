"""Seven atmospheres, one per weekday (0 = Monday)."""
from __future__ import annotations

LEAF = dict(green=("#16352b", "#275443", "#3f7a58", "#74a573"),
            dusk=("#101f30", "#1b3548", "#2c5160", "#4d7a80"),
            wet=("#1a332f", "#2c4f47", "#466f60", "#73968a"),
            autumn=("#4a2018", "#8a3f1e", "#c06e29", "#e6ad4e"),
            night=("#0c1726", "#142a38", "#214450", "#3d6a68"),
            bloom=("#1d3f31", "#33694c", "#5a9562", "#9cc381"))

SCENES = [
    dict(key="monday", title="Rainy atelier", motif="cloud",
         sky=("#4d5a6c", "#64707f", "#7d8792", "#98a09f"), hill=("#55686b", "#465c5a"), leaf="wet",
         flowers=("#b8a5c9", "#d9cfe0"), face=.42, ambient=(.60, .66, .70), window=("#8fa6b5", .28),
         lamp=.85, lantern=.6, candles=0, weather="rain", motes=12, sun=None),
    dict(key="tuesday", title="Sunny artist morning", motif="sun",
         sky=("#8fbfc4", "#b4d3c4", "#e6dfb4", "#f8e3ac"), hill=("#9fbb95", "#7ba27c"), leaf="green",
         flowers=("#f0c9b4", "#f6e6b0", "#c3add4"), face=.10, ambient=(.84, .82, .74), window=("#ffe2a0", .30),
         lamp=.25, lantern=.2, candles=0, weather="butterflies", motes=26, sun="sun", shafts=("#ffdf95", .30)),
    dict(key="wednesday", title="Starry night", motif="moon",
         sky=("#141a3a", "#232a55", "#3c3f72", "#69608f"), hill=("#2b335a", "#1f2b48"), leaf="night",
         flowers=("#a99ad0", "#8fb5c4"), face=.62, ambient=(.46, .48, .60), window=("#8d92d8", .32),
         lamp=.95, lantern=.7, candles=1, weather="stars", motes=22, sun="moon"),
    dict(key="thursday", title="Autumn garden", motif="leaf",
         sky=("#a79a9c", "#cdb09a", "#e8c795", "#f3d9a4"), hill=("#b08a5b", "#96683f"), leaf="autumn",
         flowers=("#d98a3c", "#efc569"), face=.24, ambient=(.80, .72, .62), window=("#ffc27a", .38),
         lamp=.55, lantern=.45, candles=0, weather="leaves", motes=16, sun=None, shafts=("#ffb865", .16)),
    dict(key="friday", title="Drawing by candlelight", motif="candle",
         sky=("#1c1930", "#2f2744", "#4d3b58", "#7a5668"), hill=("#352c47", "#272239"), leaf="dusk",
         flowers=("#8d7bab", "#a5899f"), face=.66, ambient=(.44, .38, .42), window=("#8a6f9d", .22),
         lamp=.35, lantern=.75, candles=6, weather="fireflies", motes=26, sun=None),
    dict(key="saturday", title="Open window in bloom", motif="flower",
         sky=("#9ccbd0", "#bcdcd2", "#dde8cf", "#f5ead0"), hill=("#a5c4a0", "#83ae88"), leaf="bloom",
         flowers=("#eeb7bd", "#c9b0de", "#fbf0d8", "#f0cf78"), face=.08, ambient=(.86, .87, .82), window=("#fff0cf", .24),
         lamp=.15, lantern=.15, candles=0, weather="petals", motes=20, sun=None, shafts=("#fff0c4", .18),
         open=True, blooms=True),
    dict(key="sunday", title="Books and coffee", motif="cup",
         sky=("#b7b6c4", "#d5c7c0", "#ecd8ba", "#f4e4c4"), hill=("#a9b39a", "#8a9c80"), leaf="green",
         flowers=("#d8c3dd", "#f1ddb8"), face=.24, ambient=(.82, .76, .68), window=("#ffe0b4", .32),
         lamp=.6, lantern=.4, candles=0, weather="birds", motes=16, sun=None, shafts=("#ffe0a8", .14),
         books=True, coffee=True),
]

# Little drawings that grow on the monitor and in the sketchbook (unit square strokes).
G, T, L, B, R = "#c8953c", "#2b7f78", "#8f7bb0", "#5a3526", "#c4665f"
MOTIFS = dict(
    moon=[(G, [(.62, .10), (.38, .16), (.22, .36), (.20, .60), (.34, .82), (.58, .92), (.80, .84)]),
          (G, [(.80, .84), (.58, .76), (.46, .56), (.46, .34), (.62, .10)]),
          (T, [(.74, .30), (.74, .50)]), (T, [(.64, .40), (.84, .40)]), (L, [(.88, .56), (.88, .68)]), (L, [(.82, .62), (.94, .62)])],
    sun=[(G, [(.50, .30), (.66, .36), (.71, .50), (.66, .65), (.50, .71), (.34, .65), (.29, .50), (.34, .36), (.50, .30)]),
         (R, [(.5, .06), (.5, .2)]), (R, [(.5, .8), (.5, .95)]), (R, [(.05, .5), (.2, .5)]), (R, [(.8, .5), (.95, .5)]),
         (G, [(.18, .18), (.28, .28)]), (G, [(.72, .72), (.84, .84)]), (G, [(.82, .18), (.72, .28)]), (G, [(.18, .82), (.28, .72)])],
    cloud=[(L, [(.20, .52), (.12, .40), (.24, .28), (.36, .30), (.46, .14), (.66, .16), (.72, .30), (.88, .34), (.88, .50), (.20, .52)]),
           (T, [(.30, .62), (.24, .78)]), (T, [(.50, .62), (.44, .86)]), (T, [(.70, .62), (.64, .78)])],
    leaf=[(G, [(.18, .90), (.40, .62), (.80, .12)]), (R, [(.30, .74), (.20, .44), (.44, .18), (.80, .12)]),
          (R, [(.80, .12), (.86, .46), (.62, .70), (.30, .74)]), (G, [(.44, .56), (.40, .34)]), (G, [(.54, .44), (.74, .46)])],
    candle=[(B, [(.38, .46), (.38, .84), (.62, .84), (.62, .46), (.38, .46)]), (R, [(.50, .46), (.50, .38)]),
            (G, [(.50, .38), (.40, .28), (.50, .06), (.60, .28), (.50, .38)]), (T, [(.20, .84), (.28, .94), (.72, .94), (.80, .84), (.20, .84)])],
    flower=[(L, [(.50, .40), (.36, .30), (.40, .10), (.50, .22), (.60, .10), (.64, .30), (.50, .40)]),
            (L, [(.50, .40), (.30, .42), (.24, .54), (.42, .52), (.50, .40)]), (L, [(.50, .40), (.70, .42), (.76, .54), (.58, .52), (.50, .40)]),
            (T, [(.50, .46), (.50, .94)]), (T, [(.50, .80), (.30, .70), (.26, .60)]), (T, [(.50, .86), (.70, .76), (.76, .66)])],
    cup=[(B, [(.20, .42), (.26, .82), (.60, .82), (.68, .42), (.20, .42)]), (B, [(.66, .50), (.84, .50), (.82, .68), (.63, .70)]),
         (G, [(.12, .90), (.76, .90)]), (L, [(.36, .32), (.30, .22), (.38, .12)]), (L, [(.52, .32), (.46, .22), (.54, .10)])],
)
