"""Wildlife for the Sheltered Isle bay. This is the only island-specific file.
Writes environment.json, population.json and views.json.
Positions below are in layout metres, like layout_reef10.py."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "Prototype09")]
import common09 as c9  # noqa: E402
from aquatic_env import EnvBaker  # noqa: E402

SAVED = c9.SAVED.parent / "Prototype11"
REEF = json.loads((c9.SAVED.parent / "Prototype10" / "reef.json").read_text())
OLD = {v["name"]: v for v in json.loads((c9.SAVED.parent / "Prototype10" / "views.json").read_text())}
B = c9.seabed()
ANCHORS = {g["name"]: tuple(g["at"]) for k in ("gardens", "groves") for g in REEF["stats"][k]}
ROCKS = {r["label"]: r for r in c9.ROCKS}

# ------------------------------------------------------------------ environment
E = EnvBaker(-68, 30, 48, 108, 0.5)
E.set_ground(lambda x, y: c9.T(x, -y), lambda x, y: B.rock_at(x, -y))
for key, rows in REEF["instances"].items():
    mesh = key.split("|")[0]
    k = c9.KIT[mesh]
    kind = {"Coral": "coral", "Seaweed": "weed"}.get(k["family"])
    if kind is None:
        if k["max"][2] < 0.5:
            continue
        kind = "rock"
    for r in rows:
        p = np.array(r[:3]) / 100
        if not (-70 < p[0] < 50 and 28 < p[1] < 110):
            continue
        h, rad = k["max"][2] * r[10], k["radius"] * r[9]
        if kind == "weed":
            E.add(kind, p[0], p[1], p[2], h, rad)
            continue
        f, up = np.array(r[3:6]), np.array(r[6:9])
        f = f - up * f.dot(up)
        f /= np.linalg.norm(f)
        side = np.cross(up, f)
        L = B.samples[mesh] * [1, -1, 1] * [r[9], r[9], r[10]]
        E.add_points(kind, L @ np.stack([f, side, up]) + p)
        E.add(kind, p[0], p[1], p[2], h, rad * 0.5, hard=False)
for i, r in enumerate(c9.ROCKS):
    x, y = r["p"][:2]
    if -66 < x < 46 and -106 < y < -32:
        jj, ii = np.nonzero((B.owner == i) & (B.rock > -20))
        if len(jj) < 30:
            continue
        cx, cy = (ii.mean() + 0.5) * B.cell - B.half, (jj.mean() + 0.5) * B.cell - B.half
        E.add_rock_feature(cx, -cy, float(B.rock[jj, ii].max()), min(4.0, float(np.sqrt(len(jj) / np.pi) * B.cell)))
env = E.export()
(SAVED / "environment.json").write_text(json.dumps(env))

# ------------------------------------------------------------------ population
pop = []


def put(label, species, at, count, radius, variant=-1, off=(0, 0)):
    x, y = (ANCHORS[at] if at in ANCHORS else ROCKS[at]["p"][:2]) if isinstance(at, str) else at
    x, y = x + off[0], y + off[1]
    pop.append(dict(label=label, species=species, center=[x * 100, -y * 100, 0], radius=radius * 100, count=count, variant=variant))
    print(f"{label:22s} {species:11s} x{count:<3d} at ({x:.1f}, {y:.1f}) depth {-float(B.surface(x, y)):.1f}")


# Coral gardens.
put("WestReef_Small", "Buttonfish", "West reef", 4, 6)
put("WestReef_Pair", "Sailfin", "West reef", 2, 7, 0, (2, -3))
put("InnerMeadow", "Buttonfish", "Inner meadow", 2, 4, 0, (2, 0))
put("EastThicket", "Buttonfish", "East thicket", 3, 4.5, 1, (-3, -2))
put("HeadlandReef", "Sailfin", "Headland reef", 1, 6, 2, (-3, -8))
put("EastCove", "Buttonfish", "East cove", 2, 5, 2)
# Seaweed.
put("KelpForest", "Sailfin", "Main kelp forest", 2, 8, 1)
put("WestKelp", "Sailfin", "West kelp", 1, 6)
# Rocks.
put("RichRock", "Buttonfish", "SubmergedA_002", 2, 4.5, 2)
put("WestRock", "Sailfin", "SubmergedB_005", 1, 5, 2, (-4, -1))
# Schools over open seabed.
put("School_WestOpen", "Glimmer", (-43, -60), 46, 10, 0)
put("School_Channel", "Glimmer", (-17.5, -67), 34, 8, 1)
put("School_EastOpen", "Glimmer", (5, -77), 26, 10, 0)
# Hunters and deeper water.
put("Hunter_West", "Snapjaw", (-31, -70), 1, 12, 0)
put("Hunter_East", "Snapjaw", (-4, -73), 1, 12, 1)
put("Deep_Pair", "Sailfin", (-40, -86), 2, 9, 0)
(SAVED / "population.json").write_text(json.dumps(pop, indent=1))

# ------------------------------------------------------------------ fixed views
views = []


def view(name, eye, target, fov=65):
    views.append(dict(name=name, eye=[eye[0], -eye[1], eye[2]], target=[target[0], -target[1], target[2]], fov=fov))


def reuse(name, old):
    views.append(dict(OLD[old], name=name))


reuse("01_AboveReef", "04_CoralGardenAbove")
view("02_SailingHeight", (-14, -82, 5.5), (-22, -62, -1), 65)
view("03_NearSurface", (-17, -72, 1.8), (-19, -66, -2), 65)
reuse("04_UnderCoral", "05_CoralGardenClose")
view("05_UnderRocks", (-43, -66.5, -1.4), (-34, -62.5, -1.8), 70)
view("06_UnderKelp", (-20, -85, -2.2), (-11, -80, -3.0), 70)
reuse("07_Overhead", "13_OverheadReef")
(SAVED / "views.json").write_text(json.dumps(views, indent=1))

# ------------------------------------------------------------------ map
k = 4
d = E.density()
depth = np.clip(-E.floor / 10, 0, 1)
img = np.stack([0.5 - depth * 0.4, 0.7 - depth * 0.5, np.full_like(depth, 0.7)], -1)
img = img * (1 - 0.6 * d["rock"][..., None])
img += d["coral"][..., None] * [0.5, 0.1, 0.1] + d["weed"][..., None] * [0, 0.35, 0]
im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((E.nx * k, E.ny * k))
dr = ImageDraw.Draw(im)
col = dict(Buttonfish=(255, 150, 0), Sailfin=(80, 120, 255), Snapjaw=(255, 0, 0), Glimmer=(255, 255, 255))
for p in pop:
    u, v = ((p["center"][0] / 100 - E.x0) / E.cell * k, (p["center"][1] / 100 - E.y0) / E.cell * k)
    r = p["radius"] / 100 / E.cell * k
    dr.ellipse((u - r, v - r, u + r, v + r), outline=col[p["species"]], width=2)
    dr.ellipse((u - 5, v - 5, u + 5, v + 5), fill=col[p["species"]])
    dr.text((u + 7, v - 5), f'{p["label"]} {p["count"]}', fill="white")
im.save(SAVED / "previews" / "population.png")
print(len(env["features"]), "features", E.nx, "x", E.ny)
