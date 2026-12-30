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

SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype07"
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


old = {v["name"]: v for v in json.loads((SAVED.parent / "Prototype06" / "views.json").read_text())}
trees = {e["label"]: e for e in json.loads((SAVED / "trees.json").read_text())["edits"] if "mesh" in e}
spines = json.loads((SAVED / "root_spines.json").read_text())


def reuse(name, src):
    views.append(dict(old[src], name=name))


def tips(label):
    return [tuple(np.array(sp["p"])[int(len(sp["p"]) * 0.7), :2]) for sp in spines if sp["tree"] == label and sp["r"][0] > trees[label]["trunk"] * 0.25]


def outward(label):
    c = trees[label]["pos"]
    return lambda x, y: 2.0 * math.hypot(x - c[0], y - c[1])


bare_eye = lambda x, y: -12 * float(at("grass", x, y))
area = grid(-30, -12, 8, 12)
reuse("01_Aerial", "01_Aerial")
cam("02_DenseToSparse", [p for p in area if at("beach", *p) < 0.01 and p[1] > -6], 4.5, 1.8, score=lambda x, y: -20 * abs(avg("field", x, y, 1.5) - 0.5) + 6 * avg("field", x, y + 3, 1.5))
reuse("03_SparseToSoil", "04_SparseSoil")
reuse("04_CloseBlades", "05_CloseBlades")
cam("05_GroundBetweenBlades", [p for p in area if at("shade", *p) < 0.1 and at("beach", *p) < 0.02], 1.3, 1.3, 0.0, 55,
    score=lambda x, y: -20 * abs(avg("cover", x, y, 0.8) - 0.5))
reuse("06_TrunkRoots", "06_TreeRoots")
cam("07_RootEnds", tips("TreeHero_002"), 3.2, 1.3, 0.1, 60, 0.8, eye_score=outward("TreeHero_002"))
# The hero tree has the largest drop across its base (1.3 m) and an open view.
cam("08_RootsOnSlope", [(-8.5, -1.0)], 6.5, 2.0, 0.3, 65, 0.7,
    score=lambda x, y: -2 * L.g(x, y), eye_score=lambda x, y: -1.5 * L.g(x, y) + (6 if y > 0.5 and x < -12 else 0))
reuse("09_NearRocks", "08_NearRocks")
fl = [tuple(it["p"][:2]) for it in L.items if it["mesh"] == "SM_Flower" and -30 < it["p"][0] < 10 and -12 < it["p"][1] < 12]
cam("10_FlowersShrubs", fl, 3.5, 1.6, 0.3, 60, 0.7, score=lambda x, y: 3 * avg("shrub", x, y, 3) - 10 * at("shade", x, y))
sedge = [tuple(p) for p in pts("SM_Grass_Sedge")]
cam("11_Lagoon", sedge, 6.0, 2.5, 0.3, 65, 0.9, score=lambda x, y: 6 * avg("grass", x, y, 3), eye_score=lambda x, y: 0.0 if L.g(x, y) > 0.3 else -10)
reuse("12_Sailing", "10_Sailing")
(SAVED / "views.json").write_text(json.dumps(views, indent=1))
