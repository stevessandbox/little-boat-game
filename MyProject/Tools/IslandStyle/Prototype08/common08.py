"""Shared paths and helpers for Prototype 08."""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / p) for p in ("Prototype07", "Prototype06", "Prototype03")]
import root_fit as rf  # noqa: E402

OLD = rf.SAVED
SAVED = OLD.parent / "Prototype08"
SRC = SAVED / "source"
T = rf.island_terrain()


def sites():
    """The 11 ground-standing trees with their Prototype 07 transforms."""
    info = {a["label"]: a for a in json.loads((OLD / "inspect_before.json").read_text())["trees"]}
    out = []
    for e in json.loads((OLD / "trees.json").read_text())["edits"]:
        if "mesh" in e:
            a = info[e["label"]]
            out.append(dict(label=e["label"], src=a["mesh"].split(".")[-1], old=e["mesh"], pos=np.array(e["pos"]),
                            yaw=-a["rot"][1], s=a["s"], tr=e["trunk"], slope=e["slope"]))
    return out


def rotm(yaw):
    c, n = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return np.array([[c, -n, 0], [n, c, 0], [0, 0, 1]])


def overlaps(roots, ground, centre, tr):
    """Pairs of unrelated roots whose visible bodies cross away from the trunk."""
    hits = []
    for i, (P, R) in enumerate(roots):
        for j in range(i):
            Q, S = roots[j]
            # Skip a branch against its parent.
            if np.linalg.norm(Q - P[0], axis=1).min() < 0.01 or np.linalg.norm(P - Q[0], axis=1).min() < 0.01:
                continue
            a = (np.linalg.norm(P[:, :2] - centre, axis=1) > tr * 2.2) & (P[:, 2] + R > ground(P[:, 0], P[:, 1]))
            b = (np.linalg.norm(Q[:, :2] - centre, axis=1) > tr * 2.2) & (Q[:, 2] + S > ground(Q[:, 0], Q[:, 1]))
            if a.any() and b.any():
                d = np.linalg.norm(P[a][:, None] - Q[b][None], axis=2) - (R[a][:, None] + S[b][None])
                if d.min() < 0:
                    hits.append((j, i))
    return hits
