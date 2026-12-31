"""Shared paths and the Sheltered Isle seabed for Prototype 09."""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "Prototype07")]
import root_fit as rf  # noqa: E402
from seabed_scatter import Seabed  # noqa: E402

SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype09"
SRC = SAVED / "source"
T = rf.island_terrain()
KIT = json.loads((SRC / "manifest.json").read_text())
ROCKS = [r for r in json.loads((SAVED / "inspect.json").read_text())["rocks"] if "Pebbles" not in r["mesh"]]
for r in ROCKS:
    r["name"] = r["mesh"].split(".")[-1]
    r["p"] = (r["loc"][0] / 100, -r["loc"][1] / 100, r["loc"][2] / 100)


def seabed(seed=9):
    B = Seabed(T, KIT, dict(np.load(SRC / "samples.npz")), seed=seed)
    cache = SAVED / "rock_height.npz"
    if cache.exists():
        c = np.load(cache)
        B.rock, B.owner = c["rock"], c["owner"]
        return B
    tris = np.load(SAVED / "rock_tris.npz")
    for i, r in enumerate(ROCKS):
        A = tris[r["name"]].reshape(-1, 3)
        W = rf.to_world(A, np.array(r["p"]), -r["rot"][1], r["s"]).reshape(-1, 3, 3).astype(np.float32)
        B.add_rock(W, i)
    B.close()
    np.savez(cache, rock=B.rock, owner=B.owner)
    return B


def seg_dist(pts, x, y):
    d = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        vx, vy = bx - ax, by - ay
        t = np.clip(((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * vx, y - ay - t * vy))
    return d


def look(eye, target):
    return math.atan2(target[1] - eye[1], target[0] - eye[0])
