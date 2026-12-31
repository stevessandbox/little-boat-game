"""Composition of underwater life around the Sheltered Isle.

Writes underwater.json (instances, bubble emitters) and views.json.
Layout space, metres. The beach bay lies around x -40..8, y -25..-70.
"""
import json
import math

import numpy as np
from PIL import Image, ImageDraw

from common09 import KIT, ROCKS, SAVED, T, seabed, seg_dist
from seabed_scatter import fbm, ss

B = seabed()
rng = B.rng
C = lambda *n: ["SM_Coral_" + s for s in n]
W = lambda *n: ["SM_Weed_" + s for s in n]
D = lambda *n: ["SM_Bed_" + s for s in n]

TALL = C("BranchA", "BranchB", "Tubes")
MID = C("Fingers", "Dome", "Cushion", "Tubes", "Fingers")
LOW = C("CrustA", "CrustB", "Shelves", "Cushion")
GRAND = C("GrandTable", "GrandFan", "GrandTree")
SHORT = W("Seagrass", "Lettuce", "Paddle")
BUSH = W("Branching", "Feather")
KELP = W("Kelp", "Kelp", "KelpBroad", "Ribbon")
SHELLS = D("Scallop", "Spiral", "Cowrie", "ShellMix")
SMALL = D("Tufts", "Sprouts")
SCHEMES = [("Coral", "Amber", "Rose"), ("Rose", "Amber", "Violet"), ("Amber", "Coral", "Ochre"), ("Violet", "Coral", "Amber"), ("Ochre", "Rose", "Teal")]

POOLS = [(38, -34, 9.5, 7.5), (55, -20, 6.5, 5.5), (-60, 2, 7.5, 6.5), (14, 10, 9.0, 6.5)]
LANE = [(-17, -30), (-15, -45), (-17, -60), (-20, -80), (-20, -110)]   # sailing approach to the beach
BOAT = (-12, -50)

# Hero sites: name, x, y. Cameras are derived from these.
CORAL_SITE = (-24.5, -62.0)
WEED_SITE = (-12.5, -77)
GARDENS = [CORAL_SITE, (-24, -41), (-6, -45), (-3, -52), (-36, -55), (-25, -50.5), (-44, -52), (-1, -64), (-30, -70), (22, -60)]
GROVES = [WEED_SITE, (-40, -70), (4, -72), (-28, -77), (28, -66), (-52, -58)]


def shelter(x, y):
    """1 in the bay and tide pools, falling off around the exposed coast."""
    bay = 1 - ss(18, 42, np.hypot((np.asarray(x) + 17) * 0.85, np.asarray(y) + 52))
    for cx, cy, rx, ry in POOLS:
        bay = np.maximum(bay, 1 - ss(0.9, 1.6, np.hypot((x - cx) / rx, (y - cy) / ry)))
    return bay


def in_pool(x, y):
    return any(math.hypot((x - cx) / rx, (y - cy) / ry) < 1.3 for cx, cy, rx, ry in POOLS)


def limit(x, y):
    if in_pool(x, y):
        return -0.3
    d = -float(T(x, y))
    return -(0.4 + 0.5 * float(ss(1.5, 4, d)))   # keep the sailing column clear


def allowed(x, y):
    return seg_dist(LANE, x, y) > 3.5 and math.hypot(x - BOAT[0], y - BOAT[1]) > 4.5


B.limit, B.allowed = limit, allowed


def scheme(sc=None):
    sc = sc or SCHEMES[rng.integers(len(SCHEMES))]
    return lambda m: sc[0] if rng.random() < 0.55 else sc[1 + rng.integers(2)]


# ------------------------------------------------------------------ cameras
def ground(x, y):
    return float(B.surface(x, y))


def clear_view(eye, target):
    for t in np.linspace(0, 0.85, 20):
        p = np.array(eye) + (np.array(target) - eye) * t
        if ground(p[0], p[1]) > p[2] - 0.15:
            return False
    return True


def orbit(target, dist, lift, prefer=(-0.57, -0.82), cap=-0.6):
    """Pick an unobstructed underwater eye, preferring the sunlit side."""
    a0 = math.atan2(prefer[1], prefer[0])
    for k in range(24):
        a = a0 + (k + 1) // 2 * (0.26 if k % 2 else -0.26)
        x, y = target[0] + math.cos(a) * dist, target[1] + math.sin(a) * dist
        eye = (x, y, min(cap, max(ground(x, y) + 0.6, target[2] + lift)))
        if eye[2] > ground(x, y) + 0.4 and clear_view(eye, target):
            return eye
    raise RuntimeError(f"no clear view of {target}")


def keep_clear(eye, target, width=0.7):
    n = int(math.dist(eye[:2], target[:2]) / 0.5)
    for t in np.linspace(-0.1, 0.6, max(n, 2)):
        B.reserve(eye[0] + (target[0] - eye[0]) * t, eye[1] + (target[1] - eye[1]) * t, width)


# ------------------------------------------------------------------ bubbles
emitters = []
order = sorted(range(len(ROCKS)), key=lambda i: (not ROCKS[i]["folder"].endswith("Underwater"), math.dist(ROCKS[i]["p"][:2], (-18, -58))))
for i in order:
    r = ROCKS[i]
    if len(emitters) >= 10 or not r["name"].startswith(("SM_Submerged", "SM_Shore", "SM_Boulder")):
        continue
    c = B.crevice(i, 1.8, 4.5)
    if not c or any(math.dist(c[:2], e["p"][:2]) < 9 for e in emitters):
        continue
    if len(emitters) >= 5 and shelter(c[0], c[1]) > 0.5:
        continue
    kind = ("Lively", "Steady", "Sparse")[len(emitters) % 3]
    emitters.append(dict(rock=r["label"], p=[round(v, 2) for v in c[:3]], notch=round(c[3], 2), kind=kind, size=round(float(rng.uniform(0.85, 1.2)), 2)))
    B.reserve(c[0], c[1], 0.6)
print("emitters", emitters)

views = []


def view(name, eye, target, fov=60):
    views.append(dict(name=name, eye=[eye[0], -eye[1], eye[2]], target=[target[0], -target[1], target[2]], fov=fov))


def hero(mesh, x, y, s, pal=None, yaw=None, reach=4.0, must=True, **kw):
    for k in range(300):
        a, d = rng.uniform(0, 6.28), (0 if k == 0 else reach * math.sqrt(rng.random()))
        rec = B.place(mesh, x + math.cos(a) * d, y + math.sin(a) * d, s, pal, yaw, **kw)
        if rec:
            return rec
    if must:
        raise RuntimeError(f"cannot place {mesh} at {x},{y}: {B.rejected}")


def garden(x, y, size=1.0, sc=None, grand=True):
    pal = scheme(sc)
    if grand and rng.random() < 0.8:
        B.group(GRAND, x, y, 1, 2.0, (0.9, 1.25), pal)
    B.group(TALL, x, y, int(5 * size), 3.0 * size, (1.0, 1.6), pal)
    B.group(MID, x, y, int(10 * size), 4.0 * size, (1.0, 1.7), pal)
    B.group(LOW, x, y, int(8 * size), 4.5 * size, (1.0, 1.6), pal, space=0.7)
    B.group(BUSH + SHORT, x, y, int(6 * size), 5.0 * size, (0.9, 1.4), space=0.7)
    B.group(SMALL + SHELLS + D("Pebbles"), x, y, int(7 * size), 5.5 * size, (1.0, 1.6), space=0.7)


def grove(x, y, size=1.0, n=9):
    B.group(KELP, x, y, int(n * size), 4.0 * size, (0.8, 1.2), space=0.75, pad=0.35)
    B.group(BUSH + W("Ribbon"), x, y, int(6 * size), 5.0 * size, (0.9, 1.4), space=0.7, pad=0.2)
    B.group(SHORT + D("Stones"), x, y, int(6 * size), 5.0 * size, (1.0, 1.5), space=0.7)


# Hero coral and its camera.
h = hero("SM_Coral_GrandTable", *CORAL_SITE, 1.1, "Amber")
tgt = (h["p"][0], h["p"][1], h["p"][2] + 0.7)
eye = orbit(tgt, 3.6, 0.5)
keep_clear(eye, tgt, 0.8)
view("04_CoralCloseup", eye, tgt, 62)
side = math.atan2(tgt[1] - eye[1], tgt[0] - eye[0])
for off, dist, m, p, s in ((0.8, 2.3, "SM_Coral_BranchA", "Coral", 1.5), (-0.9, 2.2, "SM_Coral_Tubes", "Violet", 1.5),
                           (1.6, 1.9, "SM_Coral_Fingers", "Rose", 1.5), (-1.7, 1.8, "SM_Coral_Dome", "Ochre", 1.2)):
    hero(m, tgt[0] + math.cos(side + off) * dist, tgt[1] + math.sin(side + off) * dist, s, p, reach=1.2, must=False)
garden(tgt[0] + math.cos(side) * 2, tgt[1] + math.sin(side) * 2, 1.3, SCHEMES[0], False)

# Hero kelp.
h = hero("SM_Weed_Kelp", *WEED_SITE, 1.0, "Golden", pad=0.35)
tgt = (h["p"][0], h["p"][1], h["p"][2] + 1.4)
eye = orbit(tgt, 5.2, 0.1)
keep_clear(eye, tgt, 0.9)
view("05_SeaweedCloseup", eye, tgt, 70)
side = math.atan2(tgt[1] - eye[1], tgt[0] - eye[0])
hero("SM_Weed_Branching", tgt[0] + math.cos(side + 1.4) * 1.5, tgt[1] + math.sin(side + 1.4) * 1.5, 1.3, "Olive", reach=1.5, must=False)
hero("SM_Weed_Feather", tgt[0] + math.cos(side - 1.4) * 1.5, tgt[1] + math.sin(side - 1.4) * 1.5, 1.2, "Russet", reach=1.5, must=False)
grove(tgt[0] + math.cos(side) * 3, tgt[1] + math.sin(side) * 3, 1.2)

# Bubbles.
e = emitters[0]["p"]
tgt = (e[0], e[1], e[2] * 0.55)
eye = orbit(tgt, 3.6, 0.3, prefer=(-1, 0), cap=-0.5)
keep_clear(eye, tgt, 1.1)
view("07_Bubbles", eye, tgt, 72)

# Submerged rocks.
rk = next(r for r in ROCKS if r["label"] == "SubmergedB_005")
tgt = (rk["p"][0], rk["p"][1], max(float(T(*rk["p"][:2])) + 0.6, -2.6))
eye = orbit(tgt, 10.0, 1.2, (0.3, -1))
keep_clear(eye, tgt, 0.8)
view("06_SubmergedRocks", eye, tgt, 65)

# ------------------------------------------------------------------ composed areas
for i, (x, y) in enumerate(GARDENS[1:]):
    garden(x, y, rng.uniform(0.9, 1.3), SCHEMES[(i + 1) % len(SCHEMES)])
for x, y in GROVES[1:]:
    grove(x, y)

# Occasional formations.
for m, x, y in (("SM_Bed_Hoop", -10, -60), ("SM_Bed_Spires", -27, -48), ("SM_Bed_Vents", -9, -55), ("SM_Bed_Spires", -38, -66),
                ("SM_Bed_Hoop", 0, -70), ("SM_Bed_Vents", 30, -62)):
    hero(m, x, y, 1.0, reach=6)

# Tide pools.
for i, (cx, cy, rx, ry) in enumerate(POOLS):
    for k in range(4):
        a = k * 1.6 + i
        x, y = cx + math.cos(a) * rx * 0.45, cy + math.sin(a) * ry * 0.45
        pal = scheme(SCHEMES[(i + k) % 5])
        B.group(MID + C("BranchA"), x, y, 5, 2.2, (0.7, 1.1), pal)
        B.group(LOW, x, y, 4, 2.5, (0.8, 1.2), pal, space=0.7)
        B.group(SHORT + SMALL + SHELLS, x, y, 5, 2.8, (0.8, 1.2), space=0.7)

# Seagrass meadows and shell drifts in the bay.
for x, y, r in ((-10, -38, 4), (-29, -36, 3), (-8, -50, 3), (2, -58, 4), (-24, -50, 3)):
    B.group(W("Seagrass", "Seagrass", "Paddle"), x, y, 22, r, (0.9, 1.5), space=0.6, stretch=2.0)
for x, y in ((-20, -35), (-11, -34), (-5, -38), (-22, -45), (-9, -42)):
    B.group(SHELLS, x, y, 5, 2.5, (1.2, 1.8), stretch=2.2)
    B.group(D("Pebbles") + SMALL, x, y, 3, 3, (1.0, 1.4))

# ------------------------------------------------------------------ around rocks
for i, r in enumerate(ROCKS):
    x, y, _ = r["p"]
    small = r["name"].startswith(("SM_Submerged", "SM_Shore", "SM_Boulder"))
    jj, ii = np.nonzero(B.owner == i)
    if not len(jj):
        continue
    pick = rng.integers(len(jj), size=min(len(jj), 4000))
    X, Y = (ii[pick] + 0.5) * B.cell - B.half, (jj[pick] + 0.5) * B.cell - B.half
    Z = B.rock[jj[pick], ii[pick]]
    ok = (Z > T(X, Y) + 0.1) & (Z < -0.8)
    X, Y = X[ok], Y[ok]
    if not len(X):
        continue
    sh = float(shelter(x, y))
    pal = scheme() if sh > 0.3 else (lambda m: "Muted" if rng.random() < 0.6 else "Ochre" if rng.random() < 0.5 else "Teal")
    want, made = (9 if small else 10) if sh > 0.3 else (4 if small else 3), 0
    for px, py in zip(X, Y):
        if made >= want:
            break
        m = (LOW + MID + W("Lettuce", "Paddle"))[rng.integers(8)]
        made += bool(B.place(m, px, py, rng.uniform(0.7, 1.1), pal(m) if "Coral" in m else None, on_rock=True))
    for _ in range((3 if small else 2) if sh > 0.3 else 1):
        k = rng.integers(len(X))
        a = rng.uniform(0, 6.28)
        px, py = X[k] + math.cos(a) * 3, Y[k] + math.sin(a) * 3
        if sh > 0.3:
            B.group(MID + TALL + LOW, px, py, 6, 3, (0.9, 1.4), pal)
        B.group(BUSH + SHORT + D("Stones", "Pebbles"), px, py, 5, 3, (0.9, 1.4), space=0.7)

# ------------------------------------------------------------------ the wider coast
centres = []
for _ in range(4000):
    x, y = rng.uniform(-120, 120, 2)
    d = -float(T(x, y))
    if not 1.2 < d < 13 or in_pool(x, y):
        continue
    sh = float(shelter(x, y))
    n = float(fbm(np.array(x), np.array(y), 22, 91))
    p = (0.12 + 0.88 * sh) * float(ss(0.0, 0.35, n)) * (1 - 0.9 * float(ss(5, 10, d)))
    if rng.random() > p or any(math.dist((x, y), c) < 11 for c in centres):
        continue
    centres.append((x, y))
    roll = rng.random()
    if d > 6.5:      # deep: sparse, subdued
        B.group(D("Stones", "Spires") + W("Ribbon"), x, y, 3, 4, (0.9, 1.4))
        B.group(C("Tubes", "Dome", "BranchB"), x, y, 2, 3, (1.0, 1.4), "Muted")
    elif roll < 0.15 + 0.5 * sh:
        if sh > 0.4:
            garden(x, y, 0.7)
        else:
            B.group(MID + LOW, x, y, 7, 3.5, (0.9, 1.4), lambda m: ("Muted", "Ochre", "Teal")[rng.integers(3)])
    elif roll < 0.75 and d > 3:
        grove(x, y, 0.8, 7)
    elif roll < 0.93:
        B.group(W("Seagrass", "Paddle", "Branching"), x, y, 14, 4, (0.9, 1.5), space=0.6, stretch=2)
    else:
        B.group(D("Hoop", "Spires", "Vents"), x, y, 1, 2, (0.9, 1.3))
        B.group(D("Stones", "Pebbles") + SMALL, x, y, 6, 3, (1, 1.5))

# ------------------------------------------------------------------ remaining views
view("01_Aerial", (8, -175, 125), (6, -2, 0), 52)
view("02_SailingApproach", (-14, -98, 7), (-16, -40, 0), 60)
view("03_ShallowBeach", (-19, -33, 5.0), (-24, -42, -1.2), 65)
view("08_ShallowToDeep", (0, -52, 34), (-30, -80, -6), 65)
view("09_OverheadReef", (-22, -74, 16), (-24, -56, -2.5), 55)
view("10_TidePool", (46, -50, 14), (38, -34, -1), 55)
views.sort(key=lambda v: v["name"])

out = dict(instances=B.instances(), emitters=[dict(e, p=[e["p"][0] * 100, -e["p"][1] * 100, e["p"][2] * 100]) for e in emitters],
           rejected=B.rejected, on_rock=sum(p["rock"] for p in B.placed),
           min_clearance=round(min(-p["top"] for p in B.placed), 2))
(SAVED / "underwater.json").write_text(json.dumps(out))
(SAVED / "views.json").write_text(json.dumps(views, indent=1))
print(len(B.placed), "instances,", len(out["instances"]), "types,", out["on_rock"], "on rock", B.rejected)
dep = np.array([-p["p"][2] for p in B.placed])
print("depth bands", np.histogram(dep, [0, 2, 4, 6, 9, 20])[0])

# Map preview.
a = np.arange(-128, 128, 0.25)
X, Y = np.meshgrid(a, a)
H, R = T(X, Y), B.rock_at(X, Y)
img = np.stack([np.clip(1 + H / 10, 0, 1) * 0.5, np.clip(1 + H / 12, 0, 1) * 0.8, np.full(H.shape, 0.7)], -1)
img[H > 0] = (0.45, 0.55, 0.3)
img[R > H] = (0.3, 0.28, 0.28)
im = Image.fromarray((img[::-1] * 255).astype(np.uint8))
dr = ImageDraw.Draw(im)
col = dict(Coral=(255, 110, 90), Seaweed=(60, 200, 60), Dressing=(240, 240, 220))
f = lambda x, y: ((x + 128) * 4, (128 - y) * 4)
for p in B.placed:
    u, v = f(*p["p"][:2])
    dr.ellipse((u - 2, v - 2, u + 2, v + 2), fill=col[KIT[p["mesh"]]["family"]])
for e in emitters:
    u, v = f(*e["p"][:2])
    dr.ellipse((u - 5, v - 5, u + 5, v + 5), outline=(255, 255, 0), width=2)
im.save(SAVED / "previews" / "placement.png")
