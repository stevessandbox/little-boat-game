"""Measure junction and overlap problems in the Prototype 07 fitted roots."""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common08 import SAVED, OLD, T, overlaps, rf, sites  # noqa: E402

spines = json.loads((OLD / "root_spines.json").read_text())
out = {}
for s in sites():
    roots = [(np.array(r["p"]), np.array(r["r"])) for r in spines if r["tree"] == s["label"]]
    _, rec = rf.spines(s["src"])
    W = rf.to_world(rec[0][0], s["pos"], s["yaw"], s["s"])
    RW = rec[0][1] * s["s"]
    main, kink, exposed = [], 0, 0
    for i, (P, R) in enumerate(roots):
        if not any(np.linalg.norm(Q - P[0], axis=1).min() < 0.01 for Q, _ in roots[:i]):
            main.append(math.atan2(*(P[3, :2] - P[0, :2])[::-1]))
            c = np.array([np.interp(P[0, 2], W[:, 2], W[:, k]) for k in (0, 1)])
            r = np.interp(P[0, 2], W[:, 2], RW)
            # Open start cap reaching outside the trunk wall.
            exposed += np.linalg.norm(P[0, :2] - c) + R[0] > r * 0.9
        d = np.diff(P, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        kink += np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))).max() > 35
    a = np.sort(main)
    gap = np.degrees(np.diff(np.append(a, a[0] + math.tau))).min()
    out[s["label"]] = dict(roots=len(roots), main=len(main), overlaps=len(overlaps(roots, T, s["pos"][:2], s["tr"])),
                           kinks=int(kink), caps_near_surface=int(exposed), min_spacing_deg=round(float(gap)))
    print(s["label"], out[s["label"]])
(SAVED / "diagnosis.json").write_text(json.dumps(out, indent=1))
