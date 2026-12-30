"""Choose shared before/after viewpoints in Unreal metres."""
import json
import math
from pathlib import Path

import numpy as np

SAVED = Path(r"d:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype05")
OLD = SAVED.parent / "Prototype03"
L = json.loads((OLD / "layout.json").read_text())
CAMS = {c["name"]: c for c in L["cameras"]}


def inst(label):
    return next(i for i in L["items"] if i["label"] == label)


def to_world(it, p, vec=False):
    x, y, z = p[0], -p[1], p[2]
    a = math.radians(it["yaw"])
    c, s = math.cos(a), math.sin(a)
    w = np.array([x * c - y * s, x * s + y * c, z])
    return w if vec else w * it["s"] + np.array(it["p"])


views = []


def add(name, eye, tgt, fov=55):
    views.append(dict(name=name, eye=[round(float(v), 2) for v in eye], target=[round(float(v), 2) for v in tgt], fov=fov))


PREV = {v["name"]: v for v in json.loads((SAVED.parent / "Prototype04" / "views.json").read_text())}


def shot(name, label, key, dist):
    """Frame one fracture ("F3") or intact site ("I3") of a placed formation.
    The picks were chosen by eye from a survey of the sunlit candidates."""
    it = inst(label)
    data = json.loads((SAVED / "source" / (it["mesh"] + ".json")).read_text())
    fr = data["intact" if key[0] == "I" else "fractures"][int(key[1:])]
    c, n = to_world(it, fr.get("mid", fr["c"])), to_world(it, fr["n"], True)
    d = n * np.array([1, 1, 0.3]) + np.array([0, 0, 0.1])
    add(name, c + d / np.linalg.norm(d) * dist, c)


for n in ("Fracture_Stack", "Fracture_Stack2", "Fracture_Headland"):
    views.append(dict(PREV[n], name="Old_" + n))
for args in (
    ("Dominant_Stack", "BeachStack", "F0", 11),
    ("Dominant_Arch", "ArchWest", "F0", 11),
    ("MajorAndSecondary_Stack", "BeachStack", "F7", 9),
    ("MajorAndSecondary_Arch", "ArchWest", "F3", 11),
    ("Varied_Headland", "Headland", "F7", 11),
    ("Varied_Arch", "ArchEast", "F6", 11),
    ("Secondary_Cluster", "BeachStack", "F8", 8),
    ("Secondary_Isolated", "ArchWest", "F15", 8),
    ("Secondary_Arch", "ArchEast", "F10", 8),
    ("Secondary_Headland", "Headland", "F9", 8),
    ("Intact_Arch", "ArchEast", "I4", 11),
    ("Intact_Headland", "Headland", "I16", 11),
):
    shot(*args)
for n in ("RockDetail", "RockDetailB", "VolcanicCloseB", "VolcanicCloseC", "ArchWest"):
    views.append(CAMS[n])
(SAVED / "views.json").write_text(json.dumps(views, indent=1))
print(len(views), "views")
