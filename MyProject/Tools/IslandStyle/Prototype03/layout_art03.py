"""Hand-composed layout for The Sheltered Isle, Prototype 03.

Run with system Python (numpy, PIL). Writes the heightfield, the ground mask
and layout.json (placements, cameras, water samples) for build_art03.py.

Layout space is right-handed like Blender: +x is screen right and +y is away
from the main viewing side. Export converts to Unreal as (x, -y) and -yaw.
"""
import json
import math
import struct
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SAVED = Path(r"d:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype03")
SRC = SAVED / "source"
ROCKS = json.loads((SRC / "manifest.json").read_text())

COMPONENTS, SECTIONS, QUADS = 4, 2, 63
RES = COMPONENTS * SECTIONS * QUADS + 1
STEP = 0.8
HALF = (RES - 1) * STEP / 2
MASK_HALF = 128.0

ax = -HALF + np.arange(RES) * STEP
X, Y = np.meshgrid(ax, ax)  # row = +y in layout space
rng = np.random.default_rng(7)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def vnoise(x, y, seed):
    g = np.random.default_rng(seed).uniform(-1, 1, (64, 64))
    fx, fy = np.floor(x), np.floor(y)
    tx, ty = x - fx, y - fy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    i, j = fx.astype(int) % 64, fy.astype(int) % 64
    i1, j1 = (i + 1) % 64, (j + 1) % 64
    return (g[i, j] * (1 - tx) + g[i1, j] * tx) * (1 - ty) + (g[i, j1] * (1 - tx) + g[i1, j1] * tx) * ty


def fbm(x, y, f, seed):
    return (vnoise(x * f, y * f, seed) + 0.5 * vnoise(x * f * 2.1, y * f * 2.1, seed + 1)
            + 0.25 * vnoise(x * f * 4.3, y * f * 4.3, seed + 2)) / 1.75


def blob(cx, cy, rx, ry=None):
    ry = ry or rx
    return np.exp(-(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2))


def seg_dist(pts, x=X, y=Y):
    d = np.full(np.shape(x), 1e9)
    for (ax_, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        vx, vy = bx - ax_, by - ay
        t = np.clip(((x - ax_) * vx + (y - ay) * vy) / (vx * vx + vy * vy), 0, 1)
        d = np.minimum(d, np.hypot(x - ax_ - t * vx, y - ay - t * vy))
    return d


def poly_sdf(pts):
    """Positive inside."""
    d = seg_dist(pts + pts[:1])
    inside = np.zeros(X.shape, bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        c = ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0 + 1e-12) + x0)
        inside ^= c
    return np.where(inside, d, -d)


def smooth_poly(pts, n=6):
    p = np.array(pts, float)
    out = []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


# ------------------------------------------------------------------ composition
# Coastline. The bay between (-40,-38) and (8,-42) is the beach.
COAST = [(-44, -40), (-36, -31), (-26, -26), (-15, -25), (-5, -28), (3, -35), (8, -46), (18, -50),
         (30, -42), (42, -36), (52, -24), (58, -8), (56, 8), (60, 20), (50, 34), (36, 44), (20, 52),
         (4, 50), (-12, 54), (-28, 46), (-40, 40), (-48, 28), (-58, 16), (-60, 0), (-54, -14), (-52, -28)]
BEACH = [(-40, -36), (-34, -30), (-25, -26), (-15, -25), (-6, -28), (2, -34), (6, -42)]
POOLS = [(38, -34, 9.5, 7.5, 1.3), (55, -20, 6.5, 5.5, 1.1), (-60, 2, 7.5, 6.5, 1.2), (14, 10, 9.0, 6.5, 1.4)]
CLEARINGS = [(-18, -4, 11, 8), (-30, 18, 8, 7), (28, 26, 9, 7), (6, -12, 7, 5)]
PATH = [(-17, -20), (-19, -10), (-16, -2), (-10, 6), (-14, 14), (-24, 18)]
PATH2 = [(-14, -4), (-4, -8), (6, -10), (10, -2), (12, 3)]

# mesh, x, y, yaw (deg, CCW), scale, z (None = on ground)
HERO = [
    ("SM_CoastFormationB", -49, -36, 20, 1.0, -0.5),          # left beach frame
    ("SM_CoastFormationA", 16, -50, 62, 1.05, -0.5),          # right headland, tip toward viewer
    ("SM_ArchA", -62, 44, -18, 1.0, 0.0),                     # back-left arch
    ("SM_ArchB", 80, 14, 165, 1.0, 0.0),                      # right arch
    ("SM_CoastFormationB", 18, 52, 200, 0.95, -0.5),          # rear stack
    ("SM_CoastFormationA", 57, 2, 260, 0.7, -0.8),
]
CLIFFS = [
    ("SM_CliffA", -56, -20, -75, 0.85), ("SM_CliffC", -55, 20, -115, 0.85), ("SM_CliffB", -24, 48, -205, 1.1),
    ("SM_CliffA", -4, 52, 180, 1.05), ("SM_CliffC", 38, 44, 150, 1.1), ("SM_CliffB", 54, 28, 125, 1.0),
    ("SM_CliffA", 44, -49, 30, 0.55), ("SM_CliffC", 66, -24, 75, 0.5), ("SM_CliffC", -72, 2, -95, 0.5),
    ("SM_CliffB", 30, -54, 20, 0.55), ("SM_CliffB", 58, -38, 50, 0.45), ("SM_CliffC", -68, -10, -60, 0.4),
]
INLAND = [  # mesh, x, y, yaw, scale, sink
    ("SM_Mesa", -2, 24, 10, 1.0, 0.6),
    ("SM_CliffC", -34, 30, -20, 0.55, 1.6),
    ("SM_CliffA", 14, 21, -15, 0.5, 1.8),
    ("SM_CliffB", 36, 8, -60, 0.5, 2.0),
    ("SM_CliffC", -40, 2, 60, 0.42, 1.5),
]


def terrain():
    wx = X + 5 * fbm(X, Y, 0.05, 3)
    wy = Y + 5 * fbm(X, Y, 0.05, 9)
    d = poly_sdf(smooth_poly(COAST)) + 3.0 * fbm(wx, wy, 0.08, 21)
    bd = seg_dist(BEACH)
    # beach influence: a wide soft band around the bay
    bw = 1 - ss(10, 26, bd + 4 * fbm(X, Y, 0.1, 5))
    bw = np.maximum(bw, (1 - ss(14, 34, np.hypot((X + 17) * 0.8, (Y + 48)))) )
    # rocky coast rises quickly; beach rises gently
    rocky = 3.2 * ss(-1.5, 7, d) + 2.0 * ss(5, 40, d)
    sand = np.clip(d, -60, 60) * 0.075 + 0.9 * ss(12, 30, d)
    land = rocky * (1 - bw) + sand * bw
    hills = (5.5 * blob(-2, 26, 20, 15) + 3.5 * blob(-32, 30, 14, 10) + 3.0 * blob(30, 32, 14, 10)
             + 2.2 * blob(34, 4, 10, 12) + 2.0 * blob(-40, 4, 9, 10) + 1.6 * blob(2, -4, 8, 6)
             + 1.4 * blob(22, -16, 9, 7))
    roll = 1.3 * fbm(X, Y, 0.06, 40) + 0.35 * fbm(X, Y, 0.18, 50)
    hollows = sum(1.1 * blob(cx, cy, rx, ry) for cx, cy, rx, ry in CLEARINGS)
    inner = ss(2, 16, d) * (1 - 0.8 * bw)
    land = land + inner * (hills + roll - hollows)
    # seabed
    o = np.maximum(-d, 0)
    shelf = -1.0 - 2.2 * ss(0, 14, o) - 1.5 * ss(10, 30, o)
    shelf = shelf * ss(-0.5, 3, o)
    bay = -np.maximum(-d, 0) * 0.1
    sea = shelf * (1 - bw) + bay * bw
    sea = sea - 16 * ss(30, 95, o + 10 * fbm(X, Y, 0.03, 77) - 12 * bw) - 0.4 * fbm(X, Y, 0.1, 80) * ss(2, 10, o)
    h = np.where(d > 0, land, sea)
    h = np.where(d > 0, np.maximum(h, 0.0), h)
    # keep the channel under each arch open
    for _, cx, cy, *_r in HERO[2:4]:
        h = np.minimum(h, -3.2 + 40 * ss(9, 22, np.hypot(X - cx, Y - cy)))
    pool = np.zeros_like(h)
    for cx, cy, rx, ry, dep in POOLS:
        r = np.hypot((X - cx) / rx, (Y - cy) / ry) + 0.18 * fbm(X, Y, 0.15, int(cx) + 100)
        bowl = -dep + (dep + 0.0) * ss(0.45, 1.0, r)
        w = 1 - ss(0.95, 1.9, r)
        target = np.where(r < 1, bowl, (r - 1) * 3.0)
        h = h * (1 - w) + np.minimum(h, target) * w
        pool = np.maximum(pool, 1 - ss(0.9, 1.3, r))
    return h, d, bw, pool


H, D, BW, POOL = terrain()


def at(A, x, y):
    fx = np.clip((np.asarray(x) + HALF) / STEP, 0, RES - 1.001)
    fy = np.clip((np.asarray(y) + HALF) / STEP, 0, RES - 1.001)
    i, j = fx.astype(int), fy.astype(int)
    tx, ty = fx - i, fy - j
    return (A[j, i] * (1 - tx) + A[j, i + 1] * tx) * (1 - ty) + (A[j + 1, i] * (1 - tx) + A[j + 1, i + 1] * tx) * ty


def g(x, y):
    return float(at(H, x, y))


ROCKH = np.full(H.shape, -99.0)
items = []


def rot(x, y, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return x * c - y * s, x * s + y * c


def put(mesh, x, y, z, yaw=0.0, s=1.0, folder="Vegetation", label=None):
    items.append(dict(mesh=mesh, p=[round(float(x), 2), round(float(y), 2), round(float(z), 2)],
                      yaw=round(float(yaw) % 360, 1), s=round(float(s), 3), folder=folder, label=label))


def rock(mesh, x, y, z, yaw, s, folder="Volcanic", label=None):
    put(mesh, x, y, z, yaw, s, folder, label)
    gr = ROCKS[mesh]["grid"]
    G = np.array(gr["z"])
    ox, oy = gr["origin"]
    cell = gr["cell"]
    R = max(abs(v) for v in ROCKS[mesh]["min"][:2] + ROCKS[mesh]["max"][:2]) * s * 1.2
    i0, i1 = int((x - R + HALF) / STEP), int((x + R + HALF) / STEP) + 1
    j0, j1 = int((y - R + HALF) / STEP), int((y + R + HALF) / STEP) + 1
    lx, ly = rot(X[j0:j1, i0:i1] - x, Y[j0:j1, i0:i1] - y, -yaw)
    gi = np.floor((lx / s - ox) / cell).astype(int)
    gj = np.floor((ly / s - oy) / cell).astype(int)
    ok = (gi >= 0) & (gi < G.shape[0]) & (gj >= 0) & (gj < G.shape[1])
    v = np.where(ok, G[np.clip(gi, 0, G.shape[0] - 1), np.clip(gj, 0, G.shape[1] - 1)], -99)
    v = np.where(v > -90, z + v * s, -99)
    ROCKH[j0:j1, i0:i1] = np.maximum(ROCKH[j0:j1, i0:i1], v)


def on_rock(x, y, pad=0.0):
    if pad == 0:
        return float(at(ROCKH, x, y)) > g(x, y) - 0.3
    return any(float(at(ROCKH, x + dx, y + dy)) > g(x, y) - 0.3 for dx, dy in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)))


for k, (m, x, y, yaw, s, z) in enumerate(HERO):
    rock(m, x, y, z, yaw, s, label=["BeachStack", "Headland", "ArchWest", "ArchEast", "RearStack", "EastHeadland"][k])
for m, x, y, yaw, s in CLIFFS:
    rock(m, x, y, -0.6, yaw, s)
for m, x, y, yaw, s, sink in INLAND:
    rock(m, x, y, g(x, y) - sink, yaw, s, "Volcanic/Inland", "Mesa" if m == "SM_Mesa" else None)
big = list(items)

# boulders framing the beach and dotting the interior
BOULDERS = [(-37, -27, 1.1), (-36, -34, 0.7), (-39, -46, 1.0), (4, -27, 0.9), (3, -42, 0.8),
            (-27, 4, 1.3), (-8, 9, 0.9), (24, 18, 1.2), (22, -4, 1.0), (-44, 14, 1.1), (10, 38, 1.3),
            (-30, -14, 1.0), (30, -14, 1.2), (-12, 40, 1.2), (40, 22, 1.0), (-33, -46, 1.0), (-2, -62, 1.1)]
for i, (x, y, s) in enumerate(BOULDERS):
    rock("SM_Boulder" + "ABC"[i % 3], x, y, g(x, y) - 0.35 * s, i * 77, s, "Rocks")
# rims around tide pools
for pi_, (cx, cy, rx, ry, _) in enumerate(POOLS):
    for i in range(5):
        a = i * math.tau / 5 + rng.uniform(-0.3, 0.3)
        if pi_ == 3 and -2.4 < math.atan2(math.sin(a), math.cos(a)) < -0.6:
            continue
        x, y = cx + math.cos(a) * rx * 1.15, cy + math.sin(a) * ry * 1.15
        s = rng.uniform(0.5, 0.85)
        rock("SM_Boulder" + "ABC"[(i + pi_) % 3], x, y, g(x, y) - 0.4, rng.uniform(0, 360), s, "Pools")
    rock("SM_SubmergedB", cx + 1.5, cy, g(cx + 1.5, cy) - 0.6, pi_ * 60, 0.55, "Pools")
for i, (x, y, s) in enumerate([(-32, -30, 0.8), (-1, -33, 0.7), (-27, -18, 0.6), (-35, -40, 1.1),
                               (-29, -45, 1.2), (-26, -47, 0.7), (-2, -56, 1.1), (-86, 52, 1.8), (104, 24, 1.6), (70, -30, 1.6), (-10, 66, 1.8), (-72, -20, 1.6)]):
    rock("SM_ShoreRock" + "AB"[i % 2], x, y, max(g(x, y), -1.0) - 0.15, i * 53, s, "Shore")
REEFS = [(-28, -54, 1.3), (-34, -62, 1.0), (-8, -66, 1.1),
         (-64, 50, 1.0), (82, 22, 1.0), (-70, -36, 1.4), (-76, 0, 1.3),
         (70, -14, 1.3), (40, -60, 1.3), (0, 70, 1.4), (50, 54, 1.3), (-40, 62, 1.3)]
for i, (x, y, s) in enumerate(REEFS):
    z = min(g(x, y) - 0.5, -0.9 - 1.9 * s)
    rock("SM_Submerged" + "AB"[i % 2], x, y, z, i * 41, s, "Underwater")
for i in range(5):
    t = rng.uniform(0, len(BEACH) - 1)
    k = min(int(t), len(BEACH) - 2)
    bx, by = np.array(BEACH[k]) + (np.array(BEACH[k + 1]) - BEACH[k]) * (t - k)
    x, y = bx + rng.uniform(-2, 2), by + rng.uniform(0, 9)
    put("SM_Pebbles", x, y, g(x, y), rng.uniform(0, 360), rng.uniform(0.7, 1.1), "Shore")

# ------------------------------------------------------------------ masks
n1 = fbm(X, Y, 0.12, 300)
n2 = fbm(X, Y, 0.3, 310)
sand_m = (1 - ss(9, 19, D + 6 * n1)) * ss(0.25, 0.7, BW)
sand_m = np.maximum(sand_m, np.where(D < 0, ss(0.1, 0.6, BW), 0))
sand_m = np.maximum(sand_m, POOL)
pathd = np.minimum(seg_dist(PATH), seg_dist(PATH2))
soil_m = (1 - ss(0.8, 3.2, pathd + 2.0 * n1 + n2)) * 0.9
soil_m = np.maximum(soil_m, ss(0.35, 0.6, fbm(X, Y, 0.09, 320)) * 0.8)
clear_m = np.clip(sum(blob(cx, cy, rx, ry) for cx, cy, rx, ry in CLEARINGS) * 1.3 + 0.3 * n1, 0, 1)
clear_m = np.maximum(clear_m, 1 - ss(2, 5, pathd))

# ------------------------------------------------------------------ cameras (layout space)
def eye(x, y, lift=1.8):
    return (x, y, max(g(x, y), 0) + lift)


def rel(item, lx, ly, lz):
    dx, dy = rot(lx * item["s"], ly * item["s"], item["yaw"])
    return (item["p"][0] + dx, item["p"][1] + dy, item["p"][2] + lz * item["s"])


stack, head, archA, archB = big[0], big[1], big[2], big[3]
BOAT = (-12, -50)
CAMS = [
    ("Aerial", (8, -175, 125), (6, -2, 0), 52),
    ("AerialTop", (6, -40, 230), (6, -2, 0), 52),
    ("Silhouette", (6, -210, 12), (8, 0, 10), 50),
    ("SilhouetteWest", (-170, -110, 14), (0, 0, 10), 52),
    ("SailApproach", (-18, -112, 8.0), (-16, -25, 6), 60),
    ("BeachApproach", (-16, -76, 5.0), (-16, -24, 3.5), 62),
    ("BeachCrescent", (-4, -40, 6), (-26, -24, 1.5), 62),
    ("VolcanicCloseA", (62, -88, 16), (16, -50, 6), 55),
    ("VolcanicCloseB", (-22, -92, 10), (14, -50, 7), 50),
    ("VolcanicCloseC", rel(stack, -10, -46, 12), rel(stack, 0, 0, 8), 52),
    ("RockDetail", (-10, -62, 6), (12, -52, 6), 50),
    ("RockDetailB", rel(stack, 6, -24, 7), rel(stack, 0, -4, 7), 50),
    ("ArchWest", rel(archA, -14, -62, 12), rel(archA, 0, 0, 8), 52),
    ("ArchEast", rel(archB, -8, 62, 12), rel(archB, 2, 0, 8), 52),
    ("TidePoolEast", (62, -70, 26), (44, -30, 0), 55),
    ("TidePoolWest", (-92, -14, 22), (-60, 2, 0), 55),
    ("Lagoon", (4, -18, 24), (14, 12, 1), 60),
    ("InteriorCanopy", (-14, -30, 16), (-12, 8, 8), 60),
    ("InteriorLight", eye(-22, -10, 2.0), eye(-12, 8, 4.5), 68),
    ("FoliageClose", eye(-24, -4, 1.6), eye(-30, 2, 1.2), 65),
    ("GroundDetail", eye(-19, -8, 1.4), eye(-16, -2, 0.3), 65),
    ("UnderwaterRock", (-24, -76, 14), (-31, -58, -2), 50),
    ("UnderwaterBeach", (-20, -66, -1.5), (-28, -54, -2.6), 70),
    ("TernScale", (-4, -64, 3.5), (-13, -48, 1.5), 55),
]
KEEP = [(c[1][0], c[1][1]) for c in CAMS if c[0] in ("InteriorLight", "FoliageClose", "GroundDetail")]
SIGHT = [((c[1][0], c[1][1]), (c[2][0], c[2][1])) for c in CAMS if c[0] in ("InteriorLight", "FoliageClose", "GroundDetail")]


def blocked_view(x, y, r):
    return any(float(seg_dist([a, b], np.array(x), np.array(y))) < r for a, b in SIGHT[:1]) or any(math.hypot(x - a, y - b) < min(r, 1.8) for a, b in KEEP)


def plantable(x, y, pad=0.8):
    return (g(x, y) > 0.9 and at(sand_m, x, y) < 0.35 and at(POOL, x, y) < 0.05 and not on_rock(x, y, pad))


def plant(mesh, x, y, s, folder="Vegetation", yaw=None, sink=0.05):
    put(mesh, x, y, g(x, y) - sink, rng.uniform(0, 360) if yaw is None else yaw, s, folder)


# ------------------------------------------------------------------ hero planting
mesa = [i for i in big if i["label"] == "Mesa"][0]
top = float(at(ROCKH, mesa["p"][0], mesa["p"][1]))
put("SM_TreeHero", mesa["p"][0], mesa["p"][1], top - 0.3, 200, 0.95, "Vegetation/Trees", "HeroTree")
TREES = [("SM_TreeHero", -6, -2, 0.9), ("SM_TreeTall", 34, 16, 1.1), ("SM_TreeSpread", -40, 16, 1.0),
         ("SM_TreeTall", -22, 36, 1.1), ("SM_TreeSpread", 22, 38, 0.95), ("SM_TreeFlower", 12, 40, 1.1),
         ("SM_TreeFlower", -34, -8, 1.0), ("SM_TreeSpread", 26, -12, 0.9), ("SM_TreeTall", 42, 2, 1.0),
         ("SM_TreeSpread", -46, 28, 0.8), ("SM_TreeTall", 4, 42, 1.0)]
placed_trees = []
for m, x, y, s in TREES:
    plant(m, x, y, s, "Vegetation/Trees", sink=0.3)
    placed_trees.append((x, y))
    for k in range(1):
        a = rng.uniform(0, 360)
        dx, dy = rot(1.2, 0, a)
        plant("SM_Roots", x + dx, y + dy, 1.0 * s, "Vegetation/Ground", a, 0.12)
    soil_m = np.maximum(soil_m, 0.7 * blob(x, y, 3.5) * (0.7 + 0.6 * n1))

PALMS = [(-30, -17), (-27, -13), (-3, -17), (1, -14), (-36, 6), (-24, 26), (8, 18), (24, 6), (28, -22),
         (18, -24), (40, 30), (-14, 30), (-44, -6), (12, -14)]
for i, (x, y) in enumerate(PALMS):
    if plantable(x, y):
        plant("SM_Palm" if i % 2 else "SM_PalmB", x, y, rng.uniform(0.9, 1.25), "Vegetation/Trees", sink=0.2)

for i, (x, y) in enumerate([(-28, 10), (-9, -12), (26, -26), (22, 2), (20, 30), (-24, 22)]):
    plant("SM_HibiscusPink" if i % 2 == 0 else "SM_Hibiscus", x, y, 1.9, "Vegetation/Flowers")

# ------------------------------------------------------------------ undergrowth
dens = fbm(X, Y, 0.07, 400)


def fill(meshes, spacing, srange, folder, accept, sink=0.05, clear_r=2.5):
    for gx in np.arange(-64, 64, spacing):
        for gy in np.arange(-56, 58, spacing):
            x, y = gx + rng.uniform(-0.45, 0.45) * spacing, gy + rng.uniform(-0.45, 0.45) * spacing
            if not plantable(x, y) or blocked_view(x, y, clear_r):
                continue
            c, dn = float(at(clear_m, x, y)), float(at(dens, x, y))
            if rng.random() > accept(c, dn):
                continue
            if any(math.hypot(x - a, y - b) < 2.2 for a, b in placed_trees):
                continue
            plant(meshes[rng.integers(len(meshes))], x, y, rng.uniform(*srange) * (1.1 - 0.4 * c), folder, sink=sink)


fill(["SM_BushDense"] * 4 + ["SM_BushOpen"] * 2 + ["SM_BushFlower"], 3.0, (1.0, 1.9), "Vegetation/Shrubs",
     lambda c, d: (1 - c) ** 2 * (0.75 + 0.8 * d), 0.2, 4.0)
fill(["SM_Banana", "SM_Broadleaf", "SM_Broadleaf"], 3.4, (1.0, 1.7), "Vegetation/Understory",
     lambda c, d: (1 - 0.9 * c) * (0.6 - 0.8 * d), 0.05, 3.0)
fill(["SM_Fern"], 2.8, (1.1, 1.9), "Vegetation/Understory", lambda c, d: 0.7 * (1 - 0.85 * c), 0.05, 2.2)
fill(["SM_GroundCover"], 3.2, (1.0, 1.8), "Vegetation/Ground", lambda c, d: 0.6, 0.0, 1.0)
fill(["SM_Grass"], 2.2, (0.9, 1.6), "Vegetation/Ground", lambda c, d: 0.3 + 0.5 * c, 0.05, 1.5)
fill(["SM_Flower"], 3.5, (1.2, 2.0), "Vegetation/Flowers", lambda c, d: 0.5 * c, 0.02, 1.5)

# grass tufts softening the sand edge
for _ in range(500):
    x, y = rng.uniform(-42, 8), rng.uniform(-40, -6)
    sm = float(at(sand_m, x, y))
    if 0.3 < sm < 0.75 and g(x, y) > 0.6 and not on_rock(x, y) and rng.random() < 0.5:
        plant("SM_Grass" if rng.random() < 0.75 else "SM_Fern", x, y, rng.uniform(0.9, 1.5), "Vegetation/Ground")
for i in range(10):
    a = rng.uniform(0, math.tau)
    x, y = 14 + math.cos(a) * 10.5, 10 + math.sin(a) * 8
    if g(x, y) > 0.1 and not on_rock(x, y):
        plant("SM_Reed", x, y, rng.uniform(0.9, 1.3), "Vegetation/Ground")

# planting on mossy rock crowns
for it in big:
    if it["label"] == "Mesa":
        anchors = [a for a in ROCKS[it["mesh"]]["anchors"] if math.hypot(a[0], a[1]) > 3][:3]
    else:
        anchors = ROCKS[it["mesh"]]["anchors"][:3 if it["s"] > 0.7 else 1]
    for k, (ax_, ay, az) in enumerate(anchors):
        p = rel(it, ax_, ay, az)
        if p[2] < float(at(ROCKH, p[0], p[1])) - 1.0 or p[2] < g(p[0], p[1]):
            continue
        m = ["SM_BushOpen", "SM_Fern", "SM_BushDense", "SM_Broadleaf"][k % 4]
        if k == 0 and it["label"] in ("Headland", "ArchEast"):
            m = "SM_Hibiscus"
        if k == 1 and it["mesh"].startswith("SM_Cliff") and it["folder"] == "Volcanic" and rng.random() < 0.5:
            m = "SM_PalmB"
        s = {"SM_Fern": 1.5, "SM_Broadleaf": 1.2, "SM_Hibiscus": 1.7, "SM_PalmB": 0.85}.get(m, 0.95)
        put(m, p[0], p[1], p[2] - 0.25, rng.uniform(0, 360), s * rng.uniform(0.85, 1.15), "Vegetation/OnRock")
for it in big:
    if it["folder"] == "Volcanic/Inland":
        for k in range(3):
            a = math.radians(-90 + (k - 1) * 40)
            r = (8.5 if it["mesh"] == "SM_Mesa" else 9) * it["s"]
            x, y = it["p"][0] + math.cos(a) * r, it["p"][1] + math.sin(a) * r
            z = float(at(ROCKH, x, y))
            if z > g(x, y) + 3:
                put("SM_Vine", x, y, z - 0.2, math.degrees(a) + 90, 1.3, "Vegetation/OnRock")


# ------------------------------------------------------------------ export
def write_png16(path, A):
    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
    raw = b"".join(b"\0" + row.astype(">u2").tobytes() for row in A)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", A.shape[1], A.shape[0], 16, 0, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def ue(p):
    return [round(float(p[0]), 2), round(float(-p[1]), 2), round(float(p[2]), 2)]


def main():
    enc = np.clip(np.round(32768 + H * 100 * 128 / (STEP * 100)), 0, 65535).astype(np.uint16)
    write_png16(SAVED / "island_height.png", enc[::-1])
    # Ground mask in Unreal orientation: u = +X, v = +Y (image row).
    m = np.linspace(-MASK_HALF, MASK_HALF, 1024)
    MX, MY = np.meshgrid(m, -m)
    near = (ROCKH > H).astype(float)
    for _ in range(4):
        near = (near + np.roll(near, 1, 0) + np.roll(near, -1, 0) + np.roll(near, 1, 1) + np.roll(near, -1, 1)) / 5
    soil = np.clip(np.maximum(soil_m, near * 0.9), 0, 1)
    lush = np.clip(0.5 + dens - 0.5 * clear_m, 0, 1)
    mask = np.stack([at(sand_m, MX, MY), at(soil, MX, MY), at(lush, MX, MY), at(np.clip(near * 1.5, 0, 1), MX, MY)], -1)
    Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8), "RGBA").save(SRC / "T_GroundMask.png")

    out = [dict(i, p=ue(i["p"]), yaw=round((-i["yaw"]) % 360, 1)) for i in items]
    cams = [dict(name=n, eye=ue(e), target=ue(t), fov=f) for n, e, t, f in CAMS]
    samples = {"beach_shallow": (-16, -40), "arch_west": (-62, 44), "arch_east": (80, 14), "deep": (0, -150),
               "tide_pool_east": (38, -34), "tide_pool_west": (-60, 2), "lagoon": (14, 10), "land": (-18, -4)}
    (SAVED / "layout.json").write_text(json.dumps(dict(
        landscape=dict(components=COMPONENTS, sections=SECTIONS, quads=QUADS, scale=STEP * 100, res=RES),
        mask_half=MASK_HALF, items=out, cameras=cams, boat=ue((*BOAT, 0.4)),
        samples={k: ue((*v, 0)) for k, v in samples.items()})))
    (SAVED / "height_stats.txt").write_text(
        f"res={RES}\nstep_m={STEP}\nmin_m={H.min():.2f}\nmax_m={H.max():.2f}\nland_m2={(H > 0).sum() * STEP ** 2:.0f}\n"
        + "".join(f"{k}={g(*v):.2f}\n" for k, v in samples.items()) + f"boat={g(*BOAT):.2f}\n")

    # top-down preview
    col = np.zeros(H.shape + (3,))
    col[:] = (0.1, 0.25, 0.5)
    col = col + (np.array((0.2, 0.7, 0.7)) - col) * ss(-8, 0, H)[..., None]
    landc = np.array((0.3, 0.55, 0.15)) * (0.7 + H / 20)[..., None]
    landc = landc + (np.array((0.9, 0.75, 0.45)) - landc) * sand_m[..., None]
    landc = landc + (np.array((0.5, 0.35, 0.2)) - landc) * (soil * (1 - sand_m))[..., None]
    col = np.where((H > 0)[..., None], landc, col)
    col = np.where((ROCKH > np.maximum(H, 0))[..., None], (0.2 + ROCKH / 40)[..., None] * np.ones(3), col)
    c0, c1 = int((HALF - 120) / STEP), int((HALF + 120) / STEP)
    im = Image.fromarray((np.clip(col[c0:c1, c0:c1][::-1], 0, 1) * 255).astype(np.uint8)).resize((900, 900))
    dr = ImageDraw.Draw(im)
    px = lambda x, y: ((x + 120) * 3.75, (120 - y) * 3.75)
    for i in items:
        if i["folder"].startswith("Vegetation"):
            x, y = px(*i["p"][:2])
            r = 14 if "Tree" in i["mesh"] else 2
            dr.ellipse([x - r, y - r, x + r, y + r], outline=(0, 60, 0) if r > 2 else (20, 90, 20))
    for n, e, t, f in CAMS:
        dr.line([px(*e[:2]), px(*t[:2])], fill=(255, 60, 60))
    im.save(SAVED / "previews" / "layout.png")
    counts = {}
    for i in items:
        counts[i["mesh"]] = counts.get(i["mesh"], 0) + 1
    print(len(items), counts)
    print((SAVED / "height_stats.txt").read_text())
    for n, e, t, f in CAMS:
        top_ = max(g(e[0], e[1]), float(at(ROCKH, e[0], e[1])))
        if abs(e[0]) < HALF and abs(e[1]) < HALF and e[2] < top_ + 0.5:
            print("CAMERA BLOCKED", n, e, top_)


if __name__ == "__main__":
    main()
