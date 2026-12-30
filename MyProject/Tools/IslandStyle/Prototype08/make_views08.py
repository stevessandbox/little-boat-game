"""Review cameras shared by the before and after captures.

Numbered views show the full scene. `T_` views inspect every tree with the
surrounding scenery hidden and shadows off at capture time only.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common08 import OLD, SAVED, T, sites  # noqa: E402
import layout_art03 as L  # noqa: E402

LAY = np.load(OLD / "layers.npz")
ROCK, GRASS = LAY["rock"], LAY["grass"]
spines = json.loads((SAVED / "root_spines.json").read_text())
S = {s["label"]: s for s in sites()}
SUN = math.atan2(-0.82, -0.57)
SIZE = {"SM_BushDense": 1.9, "SM_BushOpen": 1.3, "SM_BushFlower": 1.4, "SM_Broadleaf": 1.3, "SM_Banana": 1.8,
        "SM_Fern": 1.1, "SM_Hibiscus": 1.4, "SM_HibiscusPink": 1.4, "SM_Flower": 0.5, "SM_Palm": 0.6, "SM_PalmB": 0.6}
PL = np.array([[*it["p"][:2], SIZE[it["mesh"]] * it["s"]] for it in L.items if it["mesh"] in SIZE])
views = []


def rock(x, y, A=ROCK):
    i = np.clip(((np.asarray(x) + 80) / 160 * 1024).astype(int), 0, 1023)
    j = np.clip(((np.asarray(y) + 80) / 160 * 1024).astype(int), 0, 1023)
    return A[j, i]


def clutter(e, t, plants=True):
    u = np.linspace(0, 0.85, 12)[:, None]
    P = e[:2] + (t[:2] - e[:2]) * u
    c = float(rock(P[:, 0], P[:, 1]).sum()) * 2
    if plants:
        c += float((np.linalg.norm(P[:, None] - PL[None, :, :2], axis=2) < PL[None, :, 2]).sum())
    return c


def add(name, e, t, fov, **kw):
    views.append(dict(name=name, eye=L.ue(e), target=L.ue(t), fov=fov, **kw))


def eye(t, a, dist, lift):
    x, y = t[0] + math.cos(a) * dist, t[1] + math.sin(a) * dist
    return np.array([x, y, max(float(T(x, y)), 0) + lift])


def roots(label):
    return [dict(r, p=np.array(r["p"]), r=np.array(r["r"])) for r in spines if r["tree"] == label]


def close(name, label, pick, at, dist, lift, fov=60, side=0.5, bare=0.0):
    s = S[label]
    best = None
    for r in filter(pick, roots(label)):
        t = r["p"][int(at * (len(r["p"]) - 1))].copy()
        t[2] = max(t[2], T(*t[:2])) + 0.15
        out = math.atan2(t[1] - s["pos"][1], t[0] - s["pos"][0])
        for o in (-side, 0, side):
            e = eye(t, out + o, dist, lift)
            sc = clutter(e, t) - 3 * math.cos(out + o - SUN)
            u = np.linspace(0, 1, 8)
            sc += bare * float(rock(e[0] + (t[0] - e[0]) * u, e[1] + (t[1] - e[1]) * u, GRASS).mean())
            if best is None or sc < best[0]:
                best = (sc, e, t)
    print(name, round(best[0], 1))
    add(name, best[1], best[2], fov)


H = "TreeHero_002"
h = S[H]
c = np.array([*h["pos"][:2], float(T(*h["pos"][:2]))])
for i, n in enumerate(("01_Front", "02_Rear", "03_Left", "04_Right")):
    a0 = SUN + (0, 180, 90, 270)[i] * math.pi / 180
    t = c + [0, 0, 5.5]
    e = min((eye(t, a0 + o, 27, 6) for o in np.linspace(-0.3, 0.3, 7)), key=lambda e: clutter(e, t))
    if i == 1:  # Dense shrubs stand behind the tree.
        e[2] = c[2] + 14
    add(n, e, t, 60)
main = lambda f: (lambda r: r["parent"] < 0 and r["family"] in f)
close("05_MajorJunction", H, main(("Buttress", "Fork")), 0.3, 4.5, 1.8, 65)
close("06_SmallJunction", H, main(("Grip",)), 0.35, 3.6, 1.6, 65, 0.9)
close("07_Branching", H, lambda r: r["parent"] >= 0, 0.3, 3.8, 2.6, 60, 1.0)
close("08_RootEnds", H, main(("Runner", "Fork", "Buttress")), 0.8, 2.6, 1.5, 60, 1.2, 40)
close("09_RootsOnSlope", H, lambda r: r["parent"] < 0 and r["p"][-1, 2] < c[2] - 0.5, 0.45, 6.0, 1.8, 65, 0.9)
old = {v["name"]: v for v in json.loads((OLD / "views.json").read_text())}
views.append(dict(old["06_TrunkRoots"], name="10_PreviousCloseup"))
add("11_Underside", c + [math.cos(SUN) * 10, math.sin(SUN) * 10, -6], c, 65, no_ground=True, no_grass=True, solo=H)
views.append(dict(old["01_Aerial"], name="12_Aerial"))

for label, s in S.items():
    c = np.array([*s["pos"][:2], float(T(*s["pos"][:2]))])
    tr = s["tr"]
    for i in range(4):
        a0 = SUN + i * math.pi / 2
        t = c + [0, 0, tr * 0.9]
        e = eye(t, a0, tr * 6 + 2, tr * 1.5 + 0.8)
        e[2] = max(e[2], c[2] + tr * 1.5 + 0.6)
        if e[2] > c[2] + tr * 4:  # Stay below the canopy on steep uphill sides.
            e = eye(t, a0, tr * 4 + 1.5, 0.8)
        add(f"T_{label[4:]}_{i}", e, t, 70, no_grass=True, solo=label, flat=True)
(SAVED / "views.json").write_text(json.dumps(views, indent=1))
