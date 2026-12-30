"""Ground-cover composition for The Sheltered Isle (Prototype 06).

Reads the Prototype 03 layout and the current rock surfaces, derives shared
layers (grass, bare earth, moisture, litter) and writes the ground masks and
ground.json. The ground material and the instances use the same layers.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "Prototype03")]
import layout_art03 as L  # noqa: E402
from foliage_build import VEG  # noqa: E402
from ground_scatter import Field, fbm, ss  # noqa: E402

SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype06"
SRC = SAVED / "source"
KIT = json.loads((SRC / "manifest.json").read_text())
REMOVE = ("SM_Grass", "SM_GroundCover")
TRUNK = {"SM_TreeHero": 1.3, "SM_TreeTall": 0.8, "SM_TreeSpread": 0.8, "SM_TreeFlower": 0.55}

F = Field(80.0, 1024, lambda x, y: L.at(L.H, x, y), seed=606)
R = F.rng
X, Y, H = F.X, F.Y, F.H


def world(P, it):
    c, s = math.cos(math.radians(it["yaw"])), math.sin(math.radians(it["yaw"]))
    P = np.asarray(P, float) * it["s"]
    return np.stack([P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c, P[:, 2]], 1) + it["p"]


def sample(V, T, n=20000):
    A = V[T]
    w = np.random.default_rng(1).dirichlet((1, 1, 1), n)
    i = np.random.default_rng(2).integers(len(A), size=n)
    return (A[i] * w[..., None]).sum(1)


# ------------------------------------------------------------------ occupancy
for k in ("rock", "wood", "core", "shade", "shrub", "bloom"):
    F[k] = F.zeros()
rocks = np.load(SAVED / "rock_points.npz")
trees, palms, shrubs, blooms, boulders = [], [], [], [], []
wood = {m: sample(*VEG[m]().arrays()[:2], 60000) for m in list(TRUNK) + ["SM_Roots"]}
CORE = {"SM_BushDense": 1.0, "SM_BushOpen": 0.6, "SM_BushFlower": 0.7, "SM_Broadleaf": 0.3, "SM_Banana": 0.4,
        "SM_Fern": 0.25, "SM_Hibiscus": 0.35, "SM_HibiscusPink": 0.35, "SM_Flower": 0.25, "SM_Reed": 0.4, "SM_Palm": 0.45, "SM_PalmB": 0.45}
for it in L.items:
    m, (x, y, z), s = it["mesh"], it["p"], it["s"]
    if abs(x) > 110 or abs(y) > 110:
        continue
    if m in rocks.files:
        P = world(rocks[m], it)
        P = P[(np.abs(P[:, :2]) < 79.5).all(1)]
        dz = P[:, 2] - F.height(P[:, 0], P[:, 1])
        F.points("rock", P[dz > -0.05])
        if "Boulder" in m and z > 0.5 and it["folder"] == "Rocks":
            boulders.append(it)
    elif it["folder"] == "Vegetation/OnRock" or m in REMOVE:
        continue
    elif m in wood:
        P = world(wood[m], it)
        dz = P[:, 2] - F.height(P[:, 0], P[:, 1])
        F.points("wood", P[(dz > -0.02) & (dz < 1.5)])
        if m in TRUNK:
            trees.append(it)
            F.stamp("wood", x, y, TRUNK[m] * s * 1.2, TRUNK[m] * s * 1.3)
            F.stamp("shade", x, y, 3 * s, 9 * s)
    elif m in CORE:
        F.stamp("core", x, y, CORE[m] * s, CORE[m] * s + 0.05)
        if "Palm" in m:
            palms.append(it)
        elif "Bush" in m:
            shrubs.append(it)
            F.stamp("shrub", x, y, 1.5 * s, 3.5 * s)
            F.stamp("shade", x, y, 1.0 * s, 3.0 * s, 0.7)
        elif "Flower" in m or "Hibiscus" in m:
            blooms.append(it)
            F.stamp("bloom", x, y, 0.6 * s, 1.6 * s)
        else:
            F.stamp("shrub", x, y, 0.8 * s, 2.2 * s, 0.8)
F["rock"] = (F.blur(F["rock"], 0.12) > 0.2).astype(float)
F["wood"] = (F.blur(F["wood"], 0.1) > 0.25).astype(float)
F["drock"] = F.distance(F["rock"], 8)
F["dwood"] = F.distance(F["wood"], 6)
F["blocked"] = np.maximum.reduce([F["rock"], F["wood"], (F["core"] > 0.5) * 1.0, (H < 0.25) * 1.0])
F["clearance"] = F.distance(F["blocked"], 3)

# ------------------------------------------------------------------ layers
gy, gx = np.gradient(H, F.cell)
F["slope"] = np.hypot(gx, gy)
F["sand"] = L.at(L.sand_m, X, Y)
F["path"] = L.at(L.pathd, X, Y)
F["clear"] = L.at(L.clear_m, X, Y)
F["pool"] = L.at(L.POOL, X, Y)
lag = np.hypot((X - 14) / 9.0, (Y - 10) / 6.5)
F["lagoon"] = 1 - ss(1.3, 2.6, lag + 0.3 * F.noise(8, 1))
beach = F["sand"] * (1 - ss(0.0, 0.3, F["pool"]))
F["beach"] = beach
wx, wy = X + 3 * F.noise(10, 2), Y + 3 * F.noise(10, 3)
nA, nB, nC = fbm(wx, wy, 11, 10), fbm(wx, wy, 4, 20), F.noise(1.6, 30)
F["nA"], F["nB"] = nA, nB

# Bare earth: the existing paths, collars around trunks, rock aprons, occasional worn patches.
path = 1 - ss(0.3, 2.0, F["path"] + 1.2 * nA + 1.0 * nB)
collar = 1 - ss(0.2, 1.7, F["dwood"] + 1.2 * nB)
apron = 1 - ss(0.1, 1.5, F["drock"] + 1.3 * nB)
worn = ss(0.26, 0.46, fbm(wx, wy, 7, 40))
steep = ss(0.35, 0.7, F["slope"])
bare = np.maximum.reduce([path * 0.95, collar * 0.9, apron * 0.8, worn * 0.85, steep * 0.8])
F["bare"] = np.clip(bare, 0, 1)

# Moist soil: lagoon shore, deep shade, low hollows.
hollow = np.clip((F.blur(H, 4) - H) * 2.5, 0, 1)
F["moist"] = np.clip(np.maximum(F["lagoon"], F["shade"] * 0.75 + hollow * 0.5) + 0.5 * nA - 0.1, 0, 1) * (1 - beach)
F["litter"] = np.clip(np.maximum(F["shade"], (1 - ss(1, 5, F["dwood"])) * 0.9) * (0.75 + 1.2 * nB + 0.5 * nA), 0, 1) * (1 - beach)

# Grass density.
land = ss(0.4, 0.8, H)
d = 0.72 + 0.25 * F["clear"] + 0.3 * F["shrub"] + 0.3 * F["lagoon"] + 0.15 * F["bloom"] + 0.55 * nA + 0.45 * nB + 0.2 * nC
d = d * (1 - 0.95 * ss(0.15, 0.85, F["bare"])) * (1 - 0.6 * ss(0.5, 1.0, F["litter"]))
d = d * ss(0.15, 1.6, F["dwood"] + 0.5 * nC) * ss(0.1, 1.3, F["drock"] + 0.5 * nC)
d = d * (1 - ss(0.2, 0.6, beach + 0.25 * nB)) * land
F["grass"] = np.clip(d, 0, 1) * (1 - F["blocked"])
F["turf"] = np.clip(F.blur(np.maximum(F["grass"], (1 - F["bare"]) * 0.6 * (1 - F["wood"]) * land), 0.5) * 1.5, 0, 1)

# ------------------------------------------------------------------ ground cover first, so grass can flow around it
F["taken"] = F.zeros()


def ok(x, y):
    return F.at("beach", x, y) < 0.3 and F.at("H_", x, y) > 0.6 and F.at("path", x, y) > 1.6 and F.at("slope", x, y) < 0.6


F["H_"] = H
FERN, BROAD, CREEP = ["SM_Plant_FernSmall"], ["SM_Plant_Broadleaf"], ["SM_Plant_Creeper", "SM_Plant_CreeperB"]
LEAVES = ["SM_Litter_LeavesA", "SM_Litter_LeavesA", "SM_Litter_LeavesB"]
FLOWERS = ["SM_Flower_White", "SM_Flower_Coral", "SM_Flower_Gold"]
anchors = []


def group(kind, x, y, r=1.2):
    if kind == "fern":
        n = F.cluster(FERN, x, y, int(R.integers(3, 6)), r, (0.9, 1.7), 0.35, 0.5, 0.03, ok)
        F.cluster(BROAD, x + 0.8, y + 0.4, 2, r, (0.8, 1.2), 0.35, 0.4, 0.03, ok)
    elif kind == "broad":
        n = F.cluster(BROAD, x, y, int(R.integers(2, 5)), r, (0.8, 1.4), 0.35, 0.4, 0.03, ok)
        F.cluster(CREEP, x - 0.6, y, 2, r, (1.0, 1.5), 0.5, 1.0, 0.01, ok)
    else:
        n = F.cluster(CREEP, x, y, int(R.integers(3, 6)), r * 1.3, (1.0, 1.7), 0.5, 1.0, 0.01, ok)
    if n:
        F.stamp("taken", x, y, r * 0.6, r * 1.5, 0.85)
        anchors.append((kind, x, y))


def ring(it, a, r):
    return it["p"][0] + math.cos(a) * r, it["p"][1] + math.sin(a) * r


for it in trees:
    s, tr = it["s"], TRUNK[it["mesh"]] * it["s"]
    a0 = R.uniform(0, 6.3)
    for k in range(int(R.integers(3, 5))):
        a = a0 + k * 1.7 + R.normal(0, 0.4)
        x, y = ring(it, a, tr * 1.3)
        mesh = "SM_Root_A" if k % 2 == 0 and tr > 0.6 else "SM_Root_B"
        ln = KIT[mesh]["max"][0] * s
        ex, ey = x + math.cos(a) * ln, y + math.sin(a) * ln
        if F.at("drock", ex, ey) > 0.5:
            F.emit(mesh, x, y, s * R.uniform(0.9, 1.25), a, 1.0, 0.05)
    for k in range(3):
        a = a0 + 0.8 + k * 2.1 + R.normal(0, 0.5)
        group(["fern", "broad", "creep"][k], *ring(it, a, tr * 2.5 + R.uniform(1.5, 3)), 1.3)
    leaves = LEAVES + (["SM_Litter_Petals"] * 3 if "Flower" in it["mesh"] else [])
    for k in range(4):
        F.cluster(leaves, *ring(it, R.uniform(0, 6.3), tr + R.uniform(1.5, 4)), 5, 1.3, (1.0, 1.6), 0.3, 1.0, 0.0, ok)
    F.cluster(["SM_Moss_Cushion"], *ring(it, R.uniform(0, 6.3), tr * 2.5 + 1), 3, 0.8, (1.0, 1.8), 0.3, 1.0, 0.01, ok)
    F.cluster(["SM_Litter_Twigs"], *ring(it, R.uniform(0, 6.3), tr + 3), 3, 1.5, (1.0, 1.5), 0.3, 1.0, 0.0, ok)

for it in palms:
    group("creep" if R.random() < 0.5 else "broad", *ring(it, R.uniform(0, 6.3), 1.3), 0.8)

for it in boulders:
    a = R.uniform(0, 6.3)
    r = 3.0 * it["s"]
    group("fern", *ring(it, a, r + 0.6), 1.1)
    F.cluster(["SM_Stones_Mossy"], *ring(it, a + 2.2, r + 0.6), 1, 0.6, (1.0, 1.5), 0.5, 0.8, 0.05, ok)
    F.cluster(["SM_Stones_Small"], *ring(it, a + 3.5, r + 0.4), 4, 1.2, (1.0, 1.8), 0.3, 1.0, 0.01, ok)
    F.cluster(["SM_Moss_Cushion"], *ring(it, a + 4.6, r), 2, 0.8, (1.0, 1.6), 0.2, 1.0, 0.01, ok)

# Along the foot of the inland formations.
cx, cy = F.candidates(5.0, (-60, -50, 60, 55))
for x, y in zip(cx, cy):
    dr = F.at("drock", x, y)
    if 0.6 < dr < 3.0 and ok(x, y):
        q = R.random()
        if q < 0.3:
            group("fern" if F.at("moist", x, y) > 0.3 else "broad", x, y, 1.2)
        elif q < 0.55:
            F.cluster(["SM_Stones_Small"], x, y, 4, 1.2, (1.0, 2.0), 0.3, 1.0, 0.01, ok)
            if R.random() < 0.6:
                F.cluster(["SM_Stones_Mossy"], x, y, 1, 0.5, (1.0, 1.6), 0.5, 0.8, 0.05, ok)
        elif q < 0.65:
            F.cluster(["SM_Moss_Cushion"], x, y, 3, 0.8, (1.0, 1.8), 0.3, 1.0, 0.01, ok)

# Beside shrubs and in sheltered hollows.
for it in shrubs:
    q = R.random()
    x, y = ring(it, R.uniform(0, 6.3), 2.0 * it["s"])
    if q < 0.22:
        group(["fern", "broad", "creep"][R.integers(3)], x, y, 1.0)
    elif q < 0.45:
        F.cluster(LEAVES, x, y, 3, 1.0, (1.0, 1.5), 0.3, 1.0, 0.0, ok)

cx, cy = F.candidates(6.0, (-60, -50, 60, 55))
for x, y in zip(cx, cy):
    if not ok(x, y) or not F.free(x, y, 0.5):
        continue
    q = R.random()
    if F.at("bare", x, y) > 0.5 and q < 0.5:
        F.cluster(["SM_Stones_Small"], x, y, 3, 1.0, (0.9, 1.6), 0.3, 1.0, 0.01, ok)
        if q < 0.2:
            F.cluster(["SM_Litter_Twigs"] + LEAVES, x, y, 3, 1.0, (1.0, 1.4), 0.4, 1.0, 0.0, ok)
    elif F.at("litter", x, y) > 0.5 and q < 0.5:
        F.cluster(LEAVES, x, y, 4, 1.2, (1.0, 1.6), 0.3, 1.0, 0.0, ok)
    elif q > 0.85:
        group("creep", x, y, 1.2)

# Stones along the path edges.
for pts in (L.PATH, L.PATH2):
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        for t in (0.3, 0.75):
            if R.random() < 0.6:
                nx, ny = -(by - ay), bx - ax
                ln = math.hypot(nx, ny)
                o = R.choice([-1, 1]) * R.uniform(1.2, 2.4) / ln
                F.cluster(["SM_Stones_Small"], ax + (bx - ax) * t + nx * o, ay + (by - ay) * t + ny * o, 3, 0.8, (0.9, 1.6), 0.3, 1.0, 0.01,
                          lambda x, y: F.at("beach", x, y) < 0.2)

# Flowers: companions around existing blooms, plus a few lone drifts.
for i, it in enumerate(blooms):
    big = "Hibiscus" in it["mesh"]
    x, y = ring(it, R.uniform(0, 6.3), (1.3 if big else 0.9) * it["s"])
    F.cluster(CREEP, x, y, 3 if big else 1, 0.8, (1.0, 1.5), 0.3, 1.0, 0.01, ok)
    if big:
        F.cluster(["SM_Litter_Petals"], *ring(it, R.uniform(0, 6.3), 2.6), 3, 0.8, (1.2, 1.6), 0.3, 1.0, 0.0, ok)
        group("fern", *ring(it, R.uniform(0, 6.3), 3.0), 0.9)
    if big or i % 2 == 0:
        col = "SM_Flower_Coral" if "Pink" in it["mesh"] else FLOWERS[(i // 2) % 3]
        F.cluster([col], *ring(it, R.uniform(0, 6.3), 1.4 * it["s"] + 0.6), int(R.integers(2, 5)), 0.9, (1.2, 1.7), 0.2, 0.3, 0.02, ok)
cx, cy = F.candidates(10.0, (-55, -40, 55, 50))
for i, (x, y) in enumerate(zip(cx, cy)):
    if ok(x, y) and F.at("grass", x, y) > 0.5 and R.random() < 0.4:
        F.cluster([FLOWERS[i % 3]], x, y, int(R.integers(3, 6)), 1.1, (1.2, 1.7), 0.2, 0.3, 0.02, ok)

# ------------------------------------------------------------------ grass
species = fbm(wx, wy, 9, 50)
F["sp"] = species
F["hgt"] = fbm(wx, wy, 5, 60)
cx, cy = F.candidates(0.32, (-64, -56, 64, 58))
dens = F.at("grass", cx, cy) * (1 - F.at("taken", cx, cy)) * (1 - 0.5 * F.at("bloom", cx, cy))
keep = R.random(len(cx)) < np.maximum(dens ** 1.2, 0.3 * (dens > 0.1))
cx, cy, dens = cx[keep], cy[keep], dens[keep]
sp, mo, sh, cl, dr, hg = (F.at(k, cx, cy) for k in ("sp", "moist", "shrub", "clear", "drock", "hgt"))
for i in range(len(cx)):
    x, y, d = cx[i], cy[i], dens[i]
    q = R.random()
    sz = 0.7 + 0.4 * d
    if d < 0.45:
        mesh = "SM_Grass_Sparse" if q < 0.75 else "SM_Grass_Tuft"
        sz = 1.0 + 0.5 * d
    elif mo[i] > 0.4 and sp[i] > -0.05 and q < 0.35:
        mesh = "SM_Grass_Broad"
    elif (sh[i] > 0.4 or sp[i] < -0.3) and cl[i] < 0.4 and q < 0.05:
        mesh = "SM_Grass_Tall"
    elif q < 0.12 + 0.1 * (sp[i] > 0.2):
        mesh = "SM_Grass_Tuft"
    else:
        mesh = "SM_Grass_MeadowB" if (sp[i] + R.normal(0, 0.15)) > 0.05 else "SM_Grass_MeadowA"
    if dr[i] < 0.5 and mesh == "SM_Grass_Tall":
        mesh = "SM_Grass_Tuft"
    s = sz * R.uniform(0.9, 1.2) * 1.15
    h = np.clip(0.95 + 1.1 * hg[i] - 0.15 * cl[i], 0.6, 1.4) if mesh != "SM_Grass_Tall" else 1.0
    F.emit(mesh, x, y, s, align=0.5, sink=0.02, sz=s * h * R.uniform(0.85, 1.15))

# Sedge drifts on the lagoon shore.
for k in range(30):
    a = R.uniform(0, 6.3)
    r = R.uniform(1.25, 1.6)
    F.cluster(["SM_Grass_Sedge"], 14 + math.cos(a) * 9 * r, 10 + math.sin(a) * 6.5 * r, int(R.integers(3, 8)), 1.2, (0.8, 1.3), 0.3, 0.3, 0.04,
              lambda x, y: F.at("H_", x, y) > 0.3 and F.at("path", x, y) > 1.5)

# Dune grass in loose drifts across the beach transition.
cx, cy = F.candidates(2.0, (-45, -42, 12, -4))
for x, y in zip(cx, cy):
    b = F.at("beach", x, y)
    if 0.15 < b < 0.75 and F.at("nB", x, y) > -0.2 and F.at("path", x, y) > 2:
        F.cluster(["SM_Grass_Dune", "SM_Grass_Dune", "SM_Grass_Sparse"], x, y, int(R.integers(3, 9)), 1.0, (1.0, 1.7), 0.3, 0.4, 0.03,
                  lambda x, y: F.at("beach", x, y) < 0.85 and F.at("H_", x, y) > 0.5)


# ------------------------------------------------------------------ output
def main():
    F.save_mask(SRC / "T_Floor06_Masks.png", "turf", "moist", "litter", np.clip(1 - F["drock"] / 4, 0, 1))
    F.save(SAVED / "ground.json", remove=list(REMOVE))
    np.savez_compressed(SAVED / "layers.npz", **{k: v.astype(np.float32) for k, v in F.layers.items()})
    col = np.zeros(H.shape + (3,)) + (0.45, 0.32, 0.2)
    col += (np.array((0.25, 0.16, 0.1)) - col) * (F["litter"] * 0.8)[..., None]
    col += (np.array((0.35, 0.6, 0.15)) - col) * F["turf"][..., None]
    col += (np.array((0.9, 0.75, 0.45)) - col) * F["sand"][..., None]
    col[H < 0] = (0.2, 0.5, 0.7)
    col[F["rock"] > 0] = 0.2
    col[F["wood"] > 0] = (0.9, 0.2, 0.2)
    col[F["core"] > 0.5] = (0.1, 0.3, 0.1)
    Image.fromarray((col[::-1] * 255).astype(np.uint8)).save(SAVED / "previews" / "floor_map.png")
    tot = blades = tris = 0
    for m in KIT:
        n = len(F.out.get(m, []))
        tot += n
        blades += n * KIT[m]["blades"]
        tris += n * KIT[m]["tris"]
        print(f"{m:22s}{n:7d}")
    area = ((H > 1) & (F["rock"] == 0) & (F["sand"] < 0.5)).sum() * F.cell ** 2
    print(f"total {tot} blades {blades} tris {tris / 1e6:.1f}M area {area:.0f} turf {(F['turf'] > 0.5).sum() * F.cell ** 2 / area:.2f}")


if __name__ == "__main__":
    main()
