"""Pick review cameras from the authored layers. Each ground view searches
candidate targets and chooses an unobstructed, sunlit camera position."""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "Prototype03")]
import layout_art03 as L  # noqa: E402

SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype06"
A = dict(np.load(SAVED / "layers.npz"))
G = json.loads((SAVED / "ground.json").read_text())["instances"]
N = 1024


def at(k, x, y):
    i = np.clip(((np.asarray(x) + 80) / 160 * N).astype(int), 0, N - 1)
    j = np.clip(((np.asarray(y) + 80) / 160 * N).astype(int), 0, N - 1)
    return A[k][j, i]


# Occupancy of the existing undergrowth, for clear sight lines.
occ = np.zeros((320, 320))
SIZE = {"SM_BushDense": 1.9, "SM_BushOpen": 1.3, "SM_BushFlower": 1.4, "SM_Broadleaf": 1.3, "SM_Banana": 1.8,
        "SM_Fern": 1.1, "SM_Hibiscus": 1.4, "SM_HibiscusPink": 1.4, "SM_Flower": 0.5, "SM_Palm": 0.6, "SM_PalmB": 0.6}
g = -80 + (np.arange(320) + 0.5) * 0.5
GX, GY = np.meshgrid(g, g)
for it in L.items:
    if it["mesh"] in SIZE and it["folder"] != "Vegetation/OnRock":
        x, y = it["p"][:2]
        occ[np.hypot(GX - x, GY - y) < SIZE[it["mesh"]] * it["s"]] = 1


def blocked(x, y):
    i = np.clip(((np.asarray(x) + 80) * 2).astype(int), 0, 319)
    j = np.clip(((np.asarray(y) + 80) * 2).astype(int), 0, 319)
    return occ[j, i] + at("rock", x, y) + at("wood", x, y)


def pts(*names):
    r = np.array([row for n in names for row in G.get(n, [])])
    return np.stack([r[:, 0] / 100, -r[:, 1] / 100], 1)


def count(P, x, y, r):
    return int((np.hypot(P[:, 0] - x, P[:, 1] - y) < r).sum())


views = []


def add(name, e, t, fov):
    views.append(dict(name=name, eye=L.ue(e), target=L.ue(t), fov=fov))


def cam(name, targets, dist, lift, tlift=0.2, fov=60, stop=0.85, score=lambda x, y: 0.0, eye_score=lambda x, y: 0.0):
    best = None
    for tx, ty in targets:
        s0 = score(tx, ty)
        for a in np.linspace(0, math.tau, 24, endpoint=False):
            dx, dy = math.cos(a), math.sin(a)
            ex, ey = tx + dx * dist, ty + dy * dist
            t = np.linspace(-0.1, stop, 14)
            b = blocked(ex + (tx - ex) * t, ey + (ty - ey) * t).sum()
            b += blocked(ex + np.array([0.7, -0.7, 0, 0]), ey + np.array([0, 0, 0.7, -0.7])).sum()
            sun = dx * -0.57 + dy * -0.82
            s = s0 - 3 * b + 1.5 * sun - abs(sun - 0.7) + eye_score(ex, ey)
            if best is None or s > best[0]:
                best = (s, ex, ey, tx, ty, b)
    _, ex, ey, tx, ty, b = best
    print(f"{name}: eye ({ex:.1f},{ey:.1f}) target ({tx:.1f},{ty:.1f}) blocked {b}")
    add(name, (ex, ey, L.g(ex, ey) + lift), (tx, ty, L.g(tx, ty) + tlift), fov)


def grid(x0, y0, x1, y1, st=1.0):
    return [(x, y) for x in np.arange(x0, x1, st) for y in np.arange(y0, y1, st)]


def avg(k, x, y, r=1.5):
    o = np.linspace(-r, r, 5)
    return float(at(k, x + o[:, None], y + o[None]).mean())


add("01_Aerial", (4, -120, 95), (0, 2, 0), 55)
add("02_Clearing", (-25, -13, L.g(-25, -13) + 4.5), (-16, 0, L.g(-16, 0) + 0.5), 65)
area = grid(-30, -12, 8, 12)
cam("03_DenseGrass", area, 4.0, 1.5, score=lambda x, y: 10 * avg("grass", x, y, 2.5))
cam("04_SparseSoil", area, 4.0, 1.6, score=lambda x, y: -20 * abs(avg("grass", x, y, 2) - 0.3) + 3 * avg("bare", x, y))
bare_eye = lambda x, y: -12 * float(at("grass", x, y))
cam("05_CloseBlades", [p for p in area if at("shade", *p) < 0.1 and at("beach", *p) < 0.02 and at("bloom", *p) < 0.05], 1.5, 0.6, 0.15, 55, score=lambda x, y: 10 * avg("grass", x, y, 0.6), eye_score=bare_eye)
roots = pts("SM_Root_A", "SM_Root_B")
cam("06_TreeRoots", [p for p in roots if p[0] < 0 and p[1] < 20] or roots, 6.5, 2.6, 0.5, 65, 0.7)
plants = pts("SM_Plant_FernSmall", "SM_Plant_Broadleaf", "SM_Plant_Creeper")
cam("07_PlantCluster", [p for p in plants[::2] if -35 < p[0] < 15 and -15 < p[1] < 20], 3.2, 1.8, 0.2, score=lambda x, y: count(plants, x, y, 1.8) - 4 * at("shade", x, y), eye_score=lambda x, y: 0.3 * bare_eye(x, y))
cam("08_NearRocks", [p for p in grid(-34, -2, 0, 22, 1.0) if 1.0 < at("drock", *p) < 2.0 and p[1] < 16], 5.0, 1.8, 0.8, 65, 0.9,
    score=lambda x, y: 4 * avg("grass", x, y, 1.5) + 0.3 * count(plants, x, y, 2.5) + 3 * float(at("rock", x, y + 3) + at("rock", x + 2, y + 3)))
dune = pts("SM_Grass_Dune")
cam("09_BeachTransition", [p for p in grid(-26, -20, -6, -8) if 0.35 < at("beach", *p) < 0.6], 7.0, 2.2, 0.3, 65,
    score=lambda x, y: 0.5 * count(dune, x, y, 3) + 4 * avg("grass", x, y + 4, 2), eye_score=lambda x, y: 4 * float(at("beach", x, y)))
add("10_Sailing", (-16, -76, 5.0), (-16, -24, 3.5), 62)
add("11_Lagoon", (8, -6, 14), (14, 9, 1), 60)
add("12_GroundDetail", L.eye(-19, -8, 1.4), L.eye(-16, -2, 0.3), 65)
(SAVED / "views.json").write_text(json.dumps(views, indent=1))
