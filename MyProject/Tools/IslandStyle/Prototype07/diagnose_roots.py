"""Measure how the Prototype 06 trunks and roots meet the actual landscape."""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import root_fit as rf  # noqa: E402
import layout_art03 as L  # noqa: E402

T = rf.island_terrain()
info = json.loads((rf.SAVED / "inspect_before.json").read_text())
lines = [f"max |landscape - layout height| = {np.abs(T.H - L.H).max():.4f} m"]
cache = {}


def measure(P, R):
    g = T(P[:, 0], P[:, 1])
    return P[-1, 2] - g[-1], (P[:, 2] - R - g)


tot = {"tree": [0, 0, 0.0], "SM_Roots": [0, 0, 0.0]}
for a in info["trees"]:
    mesh = a["mesh"].split(".")[-1]
    pos = np.array([a["loc"][0], -a["loc"][1], a["loc"][2]]) / 100
    yaw, s = -a["rot"][1], a["s"]
    if a["label"] == "HeroTree" or abs(pos[2] - T(*pos[:2])) > 1.5:
        lines.append(f"{a['label']}: on rock, skipped")
        continue
    if mesh not in cache:
        cache[mesh] = rf.spines(mesh)[1]
    rec = cache[mesh]
    if "Palm" in mesh:
        P, R, *_ = rec[0]
        W = rf.to_world(P, pos, yaw, s)
        gap = W[0, 2] - T.ring(*pos[:2], R[0] * s).min()
        lines.append(f"{a['label']}: slope {T.slope(*pos[:2]):.2f} trunk bottom {gap:+.2f} m vs lowest ground")
        continue
    if mesh in rf.TREES:
        tr, nr = rf.TREES[mesh]
        P, R, *_ = rec[0]
        W = rf.to_world(P, pos, yaw, s)
        ring = T.ring(*pos[:2], R[1] * s)
        head = f"{a['label']} ({pos[0]:.0f},{pos[1]:.0f}): slope {T.slope(*pos[:2], tr * 3 * s):.2f}, drop across base {np.ptp(ring):.2f}, trunk bottom {W[0, 2] - ring.min():+.2f}"
        roots, key = rec[1:1 + nr], "tree"
    else:
        head, roots, key = f"{a['label']} ({pos[0]:.0f},{pos[1]:.0f}):", rec, "SM_Roots"
    tips, gaps = [], []
    for P, R, *_ in roots:
        W = rf.to_world(P, pos, yaw, s)
        tip, gap = measure(W, R * s)
        tips.append(tip)
        gaps.append(gap[len(P) // 2:].max())
        tot[key][0] += 1
        tot[key][1] += tip > 0
        tot[key][2] = max(tot[key][2], tip)
    lines.append(f"{head}; tips above ground {sum(t > 0 for t in tips)}/{len(tips)}, worst tip {max(tips):+.2f}, worst underside gap {max(gaps):+.2f}")
for k, (n, f, w) in tot.items():
    lines.append(f"TOTAL {k}: {f}/{n} tips above ground, worst {w:+.2f} m")

# Prototype 06 instanced roots: rigid meshes tilted to the normal at their origin.
import ground_kit as gk  # noqa: E402
G = json.loads((rf.SAVED.parent / "Prototype06" / "ground.json").read_text())["instances"]
for name in ("SM_Root_A", "SM_Root_B"):
    V = gk.KIT[name][0]().arrays()[0]
    far = V[V[:, 0] > V[:, 0].max() * 0.85]
    res = []
    for r in G[name]:
        p = np.array([r[0], -r[1], r[2]]) / 100
        f, u = np.array([r[3], -r[4], r[5]]), np.array([r[6], -r[7], r[8]])
        sd = np.cross(u, f)
        W = p + (far[:, :1] * f + far[:, 1:2] * sd + far[:, 2:] * u) * r[9]
        res.append((W[:, 2] - T(W[:, 0], W[:, 1])).min())
    res = np.array(res)
    lines.append(f"TOTAL {name}: {(res > 0).sum()}/{len(res)} tips fully above ground, worst {res.max():+.2f} m")
(rf.SAVED / "root_diagnosis.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
