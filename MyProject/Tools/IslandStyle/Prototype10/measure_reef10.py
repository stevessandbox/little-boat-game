"""Compare the spread of underwater instances in Prototypes 09 and 10."""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype09"))
from common09 import KIT, SAVED as OLD, T, seg_dist  # noqa: E402

SAVED = OLD.parent / "Prototype10"
LANE = [(-17, -30), (-15, -45), (-17, -60), (-20, -80), (-20, -110)]
BAY = (-50, 10, -85, -35)
gx, gy = np.meshgrid(np.arange(BAY[0], BAY[1], 1.0) + 0.5, np.arange(BAY[2], BAY[3], 1.0) + 0.5)
G = np.stack([gx.ravel(), gy.ravel()], 1)
G = G[-T(G[:, 0], G[:, 1]) > 1.0]


def measure(data):
    rows = [(k.split("|")[0], r) for k, v in data.items() for r in v]
    P = np.array([[r[0] / 100, -r[1] / 100] for _, r in rows])
    R = np.array([KIT[m]["radius"] * r[9] for m, r in rows])
    S = np.array([r[9] for _, r in rows])
    D = np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1])
    np.fill_diagonal(D, 1e9)
    nn = D.min(1)
    near = (D < 2.5).sum(1)
    overlap = (D < (R[:, None] + R[None, :]) * 0.8).any(1)
    E = np.hypot(G[:, None, 0] - P[None, :, 0], G[:, None, 1] - P[None, :, 1]).min(1)
    tilt = np.degrees(np.arccos(np.clip([r[8] for _, r in rows], -1, 1)))
    return dict(
        total=len(rows), types=len(data),
        families=dict(collections.Counter(KIT[m]["family"] for m, _ in rows)),
        large_coral=sum("Grand" in m for m, _ in rows),
        in_bay=int(((P[:, 0] > BAY[0]) & (P[:, 0] < BAY[1]) & (P[:, 1] > BAY[2]) & (P[:, 1] < BAY[3])).sum()),
        bay_open_3m=round(float((E > 3).mean() * 100)), bay_open_5m=round(float((E > 5).mean() * 100)),
        neighbours_median=float(np.median(near)), neighbours_p90=float(np.percentile(near, 90)),
        nn_median=round(float(np.median(nn)), 2), nn_variation=round(float(nn.std() / nn.mean()), 2),
        overlapping=round(float(overlap.mean() * 100)),
        scale_p5_p95=[round(float(v), 2) for v in np.percentile(S, [5, 95])],
        tilt_p90=round(float(np.percentile(tilt, 90)), 1),
        lane_min=round(float(seg_dist(LANE, P[:, 0], P[:, 1]).min()), 2),
        boat_min=round(float(np.hypot(P[:, 0] + 12, P[:, 1] + 50).min()), 2),
        triangles=sum(KIT[m]["tris"] for m, _ in rows))


out = {"p09": measure(json.loads((OLD / "underwater.json").read_text())["instances"]),
       "p10": measure(json.loads((SAVED / "reef.json").read_text())["instances"])}
(SAVED / "metrics.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
