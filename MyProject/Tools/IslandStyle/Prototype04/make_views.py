"""Choose shared before/after viewpoints in Unreal metres."""
import json
import math
from pathlib import Path

import numpy as np

SAVED = Path(r"d:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype04")
OLD = SAVED.parent / "Prototype03"
L = json.loads((OLD / "layout.json").read_text())
MAN = json.loads((OLD / "source" / "manifest.json").read_text())
CAMS = {c["name"]: c for c in L["cameras"]}
SUN = np.array([-math.cos(math.radians(55)), math.sin(math.radians(55)), 0.0])


def inst(label):
    return next(i for i in L["items"] if i["label"] == label)


def to_world(it, p, vec=False):
    x, y, z = p[0], -p[1], p[2]
    a = math.radians(it["yaw"])
    c, s = math.cos(a), math.sin(a)
    w = np.array([x * c - y * s, x * s + y * c, z])
    return w if vec else w * it["s"] + np.array(it["p"])


def rock_h(it, q):
    rel = (np.array(q) - it["p"]) / it["s"]
    a = -math.radians(it["yaw"])
    c, s = math.cos(a), math.sin(a)
    x, y = rel[0] * c - rel[1] * s, -(rel[0] * s + rel[1] * c)
    g = MAN[it["mesh"]]["grid"]
    i, j = int((x - g["origin"][0]) // g["cell"]), int((y - g["origin"][1]) // g["cell"])
    Z = g["z"]
    if 0 <= i < len(Z) and 0 <= j < len(Z[0]):
        return Z[i][j] * it["s"] + it["p"][2]
    return -99


BIG = [i for i in L["items"] if i["folder"].startswith("Volcanic")]


def clear(eye, tgt):
    for f in np.linspace(0, 0.8, 12):
        q = eye + (tgt - eye) * f
        if any(rock_h(b, q) > q[2] - 0.3 for b in BIG):
            return False
    return eye[2] > 1.5


views = []


def add(name, eye, tgt, fov=55):
    views.append(dict(name=name, eye=[round(float(v), 2) for v in eye], target=[round(float(v), 2) for v in tgt], fov=fov))


def fracture_view(name, label, dist, skip=0, fov=55):
    it = inst(label)
    cands = []
    for fr in json.loads((SAVED / "source" / (it["mesh"] + ".json")).read_text())["fractures"]:
        c, n = to_world(it, fr["c"]), to_world(it, fr["n"], True)
        d = n * np.array([1, 1, 0.3]) + np.array([0, 0, 0.1])
        side = np.cross(d, [0, 0, 1.0])
        d = d / np.linalg.norm(d) + 0.15 * side / np.linalg.norm(side)
        d /= np.linalg.norm(d)
        eye = c + d * dist
        if c[2] < 4.5 or c[2] > 14 or not clear(eye, c):
            continue
        cam = np.array(CAMS[{"BeachStack": "VolcanicCloseC", "Headland": "VolcanicCloseB", "ArchWest": "ArchWest"}[label]]["eye"]) - c
        cam /= np.linalg.norm(cam)
        cands.append((n.dot(SUN) + 2 * n.dot(cam) + fr["L"] * fr["W"] * 0.3, c, eye))
    cands.sort(key=lambda k: -k[0])
    _, c, eye = cands[min(skip, len(cands) - 1)]
    add(name, eye, c, fov)


for n in ("VolcanicCloseB", "VolcanicCloseC", "RockDetail", "RockDetailB", "ArchWest", "ArchEast", "Silhouette"):
    views.append(CAMS[n])

fracture_view("Fracture_Stack", "BeachStack", 11)
fracture_view("Fracture_Stack2", "BeachStack", 11, 1)
fracture_view("Fracture_Headland", "Headland", 11)
fracture_view("Fracture_Arch", "ArchWest", 13)
fracture_view("Formation_Close", "BeachStack", 20, 2)

# Arch surfaces, seen from the same side as the existing arch cameras.
for label, cam, loc in (("ArchWest", "ArchWest", (-11, 0, 8)), ("ArchEast", "ArchEast", (8, 0, 9))):
    it = inst(label)
    c = to_world(it, loc)
    d = np.array(CAMS[cam]["eye"]) - c
    d /= np.linalg.norm(d)
    add("Arch_Surface_" + label[4:], c + d * 20, c)

# Moss: frame a plant anchor on a formation crown.
for label, cam in (("Headland", "RockDetail"), ("BeachStack", "VolcanicCloseC")):
    it = inst(label)
    eye0 = np.array(CAMS[cam]["eye"])
    A = sorted((to_world(it, a) for a in MAN[it["mesh"]]["anchors"]), key=lambda p: np.linalg.norm(p - eye0))
    for a in A:
        d = (eye0 - a) * [1, 1, 0]
        d /= np.linalg.norm(d)
        eye = a + d * 9 + [0, 0, 5]
        if clear(eye, a):
            add("Moss_" + label, eye, a)
            break

# Small rocks near the beach.
for k, (x, y) in enumerate(((4.0, 27.0), (-30.0, 14.0), (3.0, 42.0))):
    it = next(i for i in L["items"] if i["p"][:2] == [x, y])
    c = np.array(it["p"]) + [0, 0, 1.3 * it["s"]]
    d = SUN + np.array([0.3, 0.3, 0])
    d /= np.linalg.norm(d)
    add(f"Small_{it['mesh'][3:]}_{k}", c + d * 7.5 + [0, 0, 2.0], c)

(SAVED / "views.json").write_text(json.dumps(views, indent=1))
for v in views:
    print(v)
