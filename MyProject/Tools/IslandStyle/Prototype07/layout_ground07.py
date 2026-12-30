"""Ground integration pass over the Prototype 06 layout.

Keeps the Prototype 06 composition, plants, flowers, sedge and dune drifts.
Grass is re-scattered with wider, clustered transitions, and the ground mask
is measured from the instances that were actually placed.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import root_fit as rf  # noqa: E402
import layout_art03 as L  # noqa: E402
from ground_scatter import Field, fbm, ss  # noqa: E402

OLD = rf.SAVED.parent / "Prototype06"
SRC = rf.SAVED / "source"
KIT = json.loads((OLD / "source" / "manifest.json").read_text())
T = rf.island_terrain()
F = Field(80.0, 1024, T, seed=707)
R = F.rng
X, Y, H = F.X, F.Y, F.H
F.layers.update({k: v.astype(float) for k, v in np.load(OLD / "layers.npz").items()})
G6 = json.loads((OLD / "ground.json").read_text())["instances"]
trees = [e for e in json.loads((rf.SAVED / "trees.json").read_text())["edits"] if "mesh" in e]
spines = json.loads((rf.SAVED / "root_spines.json").read_text())

# ------------------------------------------------------------------ new root footprint
F["wood"], F["rooty"] = F.zeros(), F.zeros()
for e in trees:
    F.stamp("wood", *e["pos"][:2], e["trunk"] * 1.25, e["trunk"] * 1.35)
    F.stamp("rooty", *e["pos"][:2], e["trunk"] * 2.0, e["trunk"] * 5.5 + 1.0)
for sp in spines:
    P, Rs = np.array(sp["p"]), np.array(sp["r"])
    for i in range(len(P) - 1):
        for t in (0, 0.5):
            p, r = P[i] * (1 - t) + P[i + 1] * t, Rs[i] * (1 - t) + Rs[i + 1] * t
            if p[2] + r * 0.8 > T(p[0], p[1]):
                F.stamp("wood", p[0], p[1], r * 0.9 + 0.04, r * 0.9 + 0.1)
F["dwood"] = F.distance(F["wood"], 6)
F["blocked"] = np.maximum.reduce([F["rock"], F["wood"], (F["core"] > 0.5) * 1.0, (H < 0.25) * 1.0])
F["clearance"] = F.distance(F["blocked"], 3)

# ------------------------------------------------------------------ layers
wx, wy = X + 3 * F.noise(10, 2), Y + 3 * F.noise(10, 3)
nA, nB = F["nA"], F["nB"]
nC = fbm(wx, wy, 2.2, 71)          # clumps
nD = fbm(X, Y, 0.9, 72, 2)         # fine breakup
beach = F["beach"]
path = 1 - ss(-0.3, 2.3, F["path"] + 1.4 * nA + 1.2 * nB + 0.6 * nC)
collar = (1 - ss(0.0, 1.7, F["dwood"] + 1.4 * nB + 0.8 * nC)) * (0.45 + 0.55 * F["rooty"])
apron = 1 - ss(-0.3, 1.8, F["drock"] + 1.6 * nB + 0.8 * nC)
worn = ss(0.22, 0.52, fbm(wx, wy, 7, 40) + 0.15 * nC)
steep = ss(0.3, 0.75, F["slope"])
F["bare"] = np.clip(np.maximum.reduce([path * 0.95, collar * 0.9, apron * 0.75, worn * 0.85, steep * 0.8]), 0, 1)
F["litter"] = np.clip(np.maximum(F["litter"], F["rooty"] * (0.6 + 1.0 * nB)), 0, 1)

land = ss(0.4, 0.8, H)
base = 0.9 + 0.2 * F["clear"] + 0.3 * F["shrub"] + 0.3 * F["lagoon"] + 0.45 * nA + 0.4 * nB
base = np.clip(base, 0.15, 1.1)
d = base * (1 - 0.97 * ss(0.15, 0.95, F["bare"])) * (1 - 0.55 * ss(0.5, 1.0, F["litter"]))
d = d * ss(0.0, 1.1, F["dwood"] + 0.7 * nC) * ss(0.0, 1.2, F["drock"] + 0.7 * nC)
gate = (1 - ss(0.15, 0.65, beach + 0.3 * nB + 0.15 * nC)) * land * (1 - F["blocked"])
# Small openings inside dense grass.
gaps = ss(0.32, 0.48, fbm(wx, wy, 3.0, 73))
d = d * (1 - 0.8 * gaps)
F["field"] = np.clip(d, 0, 1) * gate
# Clumping is strongest in the middle of a transition.
mid = 1 - np.abs(F["field"] - 0.45) / 0.55
F["grass"] = np.clip(F["field"] + (0.9 * nC + 0.5 * nD) * np.clip(mid, 0, 1) * (F["field"] > 0.03), 0, 1) * gate
F["grass"] *= (1 - 0.8 * F["taken"]) * (1 - 0.45 * F["bloom"])


def xy(r):
    return r[0] / 100, -r[1] / 100


# ------------------------------------------------------------------ carry over Prototype 06 dressing
for name, rows in G6.items():
    if name.startswith("SM_Root") or (name.startswith("SM_Grass") and name not in ("SM_Grass_Sedge", "SM_Grass_Dune")):
        continue
    for r in rows:
        x, y = xy(r)
        if F.at("wood", x, y) > 0.5:
            continue
        r = list(r)
        if name.startswith("SM_Litter"):
            r[2] -= 2.5 * r[9]          # settle leaves into the soil
        elif name == "SM_Stones_Small":
            r[2] -= 1.5 * r[9]
        F.out.setdefault(name, []).append(r)

# ------------------------------------------------------------------ targeted additions
def ok(x, y):
    return F.at("beach", x, y) < 0.3 and F.at("H_", x, y) > 0.6 and F.at("slope", x, y) < 0.7


for e in trees:
    mine = [np.array(s["p"]) for s in spines if s["tree"] == e["label"]]
    for P in [mine[i] for i in R.choice(len(mine), 7, replace=False)]:
        k = min(int(len(P) * R.uniform(0.5, 0.85)), len(P) - 2)
        dd = P[k + 1, :2] - P[k, :2]
        dd /= np.linalg.norm(dd) + 1e-9
        x, y = P[k, :2] + np.array([-dd[1], dd[0]]) * R.choice([-1, 1]) * R.uniform(0.45, 0.8)
        if not (F.free(x, y, 0.2) and ok(x, y)):
            continue
        q = R.random()
        if q < 0.35:
            F.emit("SM_Plant_FernSmall" if q < 0.2 else "SM_Plant_Broadleaf", x, y, R.uniform(0.7, 1.05), align=0.5, sink=0.04)
        elif q < 0.8:
            F.emit("SM_Litter_LeavesA" if q < 0.65 else "SM_Litter_LeavesB", x, y, R.uniform(0.9, 1.3), align=1.0, sink=0.03)
        else:
            F.emit("SM_Moss_Cushion", x, y, R.uniform(0.8, 1.3), align=1.0, sink=0.02)

cx, cy = F.candidates(4.0, (-60, -50, 60, 55))
for x, y in zip(cx, cy):
    if not ok(x, y) or not F.free(x, y, 0.3):
        continue
    q, g = R.random(), F.at("grass", x, y)
    if 0.4 < F.at("drock", x, y) < 1.6 and F.at("moist", x, y) > 0.3 and q < 0.5:
        F.cluster(["SM_Moss_Cushion"], x, y, 2, 0.6, (0.8, 1.4), 0.2, 1.0, 0.02, ok)
    elif 0.15 < g < 0.6 and q < 0.12:
        F.cluster(["SM_Stones_Small"], x, y, 2, 0.7, (0.8, 1.3), 0.3, 1.0, 0.025, ok)
F["gaps"] = gaps
cx, cy = F.candidates(2.5, (-60, -50, 60, 55))
for x, y in zip(cx, cy):
    if F.at("gaps", x, y) > 0.5 and F.at("bare", x, y) < 0.3 and ok(x, y) and F.free(x, y, 0.4) and R.random() < 0.35:
        F.emit(["SM_Litter_LeavesA", "SM_Litter_LeavesB", "SM_Stones_Small"][R.integers(3)], x, y, R.uniform(0.8, 1.2), align=1.0, sink=0.03)

# ------------------------------------------------------------------ grass
def put(mesh, x, y, s, h):
    F.emit(mesh, x, y, s, align=0.5, sink=0.03, sz=s * h)


def species(x, y, d):
    sp, mo, sh, cl = (F.at(k, x, y) for k in ("sp", "moist", "shrub", "clear"))
    q = R.random()
    if mo > 0.4 and sp > -0.05 and q < 0.35:
        return "SM_Grass_Broad"
    if (sh > 0.4 or sp < -0.3) and cl < 0.4 and q < 0.05 and d > 0.45 and F.at("drock", x, y) > 0.5:
        return "SM_Grass_Tall"
    if q < 0.12 + 0.1 * (sp > 0.2) + 0.15 * (1 - d):
        return "SM_Grass_Tuft"
    return "SM_Grass_MeadowB" if sp + R.normal(0, 0.15) > 0.05 else "SM_Grass_MeadowA"


def height(x, y, mesh):
    if mesh == "SM_Grass_Tall":
        return 1.0
    return float(np.clip(0.95 + 1.1 * F.at("hgt", x, y) - 0.15 * F.at("clear", x, y), 0.6, 1.4)) * R.uniform(0.85, 1.15)


# Main cover: ungridded candidates, thinning and shortening continuously.
n = int(128 * 114 / 0.32 ** 2)
cx, cy = R.uniform(-64, 64, n), R.uniform(-56, 58, n)
dens = F.at("grass", cx, cy)
keep = R.random(n) < ss(0.12, 0.85, dens)
for x, y, d in zip(cx[keep], cy[keep], dens[keep]):
    m = species(x, y, d)
    put(m, x, y, (0.62 + 0.5 * d) * R.uniform(0.9, 1.2) * 1.15, height(x, y, m) * (0.75 + 0.3 * d))

# Bridging clusters and strays in the transition band.
cx, cy = R.uniform(-64, 64, 26000), R.uniform(-56, 58, 26000)
fld = F.at("field", cx, cy)
sel = (fld > 0.04) & (fld < 0.6)
for x, y, f in zip(cx[sel], cy[sel], fld[sel]):
    if R.random() > 0.2 + 0.35 * f:
        continue
    k = int(R.integers(2, 6)) if f > 0.15 else int(R.integers(1, 3))
    a, rad = R.uniform(0, math.pi), R.uniform(0.3, 0.8)
    lead = "SM_Grass_Tuft" if R.random() < 0.6 else species(x, y, 0.4)
    for i in range(k):
        u, v = R.normal(0, rad), R.normal(0, rad * 0.5)
        px, py = x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)
        if not F.free(px, py, 0.15) or F.at("beach", px, py) > 0.7:
            continue
        m = lead if i == 0 and lead != "SM_Grass_Tall" else ("SM_Grass_Sparse" if R.random() < 0.7 else "SM_Grass_MeadowA")
        s = (0.75 + 0.5 * f) * R.uniform(0.8, 1.15) * (1.0 if i == 0 else 0.9)
        put(m, px, py, s * (1.25 if m == "SM_Grass_Sparse" else 1.0), height(px, py, m) * 0.9)

# A few strays reaching further onto bare ground.
near = F.blur(F["grass"], 1.5)
cx, cy = R.uniform(-64, 64, 30000), R.uniform(-56, 58, 30000)
sel = (F.at("field", cx, cy) < 0.08) & (F.at(near, cx, cy) > 0.12) & (F.at("clearance", cx, cy) > 0.4) & (F.at("beach", cx, cy) < 0.6)
for x, y in zip(cx[sel], cy[sel]):
    if R.random() < 0.12 and F.at("path", x, y) > 0.6:
        put("SM_Grass_Sparse", x, y, R.uniform(0.8, 1.2), R.uniform(0.8, 1.1))

# ------------------------------------------------------------------ mask from placed grass
cov = F.zeros()
for name, rows in F.out.items():
    if name.startswith("SM_Grass") and name != "SM_Grass_Dune":
        r = np.array(rows)
        i, j = F.idx(r[:, 0] / 100, -r[:, 1] / 100)
        np.add.at(cov, (j, i), KIT[name]["blades"] * r[:, 9] ** 2)
cov = F.blur(cov, 0.4) / F.cell ** 2          # blades per m2
full = np.percentile(cov[cov > 20], 80)
F["cover"] = np.clip(cov / full, 0, 1)
# Under shrub cores there is no grass; keep a little cover so they do not read as holes.
F["turf"] = np.maximum(F["cover"], F.blur((F["core"] > 0.5) * 0.5, 0.4))


def main():
    F.save_mask(SRC / "T_Floor07_Masks.png", "turf", "moist", "litter", np.clip(1 - F["drock"] / 4, 0, 1))
    F.save(rf.SAVED / "ground.json")
    np.savez_compressed(rf.SAVED / "layers.npz", **{k: v.astype(np.float32) for k, v in F.layers.items()})
    col = np.zeros(H.shape + (3,)) + (0.45, 0.32, 0.2)
    col += (np.array((0.35, 0.6, 0.15)) - col) * F["turf"][..., None]
    col += (np.array((0.9, 0.75, 0.45)) - col) * F["sand"][..., None]
    col[H < 0] = (0.2, 0.5, 0.7)
    col[F["rock"] > 0] = 0.2
    col[F["wood"] > 0] = (0.9, 0.2, 0.2)
    Image.fromarray((col[::-1] * 255).astype(np.uint8)).save(rf.SAVED / "previews" / "floor_map.png")
    tot = blades = 0
    for m in KIT:
        c = len(F.out.get(m, []))
        tot += c
        blades += c * KIT[m]["blades"]
        print(f"{m:22s}{len(G6.get(m, [])):7d}{c:7d}")
    area = (H > 1) & (F["rock"] == 0) & (F["sand"] < 0.5)
    old = np.load(OLD / "layers.npz")["grass"]
    for nm, g in (("06", old), ("07", F["grass"])):
        print(nm, "mid-density share", round(float(((g > 0.15) & (g < 0.7))[area].mean()), 3), "dense", round(float((g >= 0.7)[area].mean()), 3))
    print(f"total {tot} blades {blades}")


if __name__ == "__main__":
    main()
