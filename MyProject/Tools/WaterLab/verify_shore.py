"""Offline shoreline checks from ShoreRun CSV plus coast.height. Requires NumPy."""
import csv
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import coast


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    groups = {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            groups.setdefault(row["case"], []).append(row)
    return groups


def waterlines(rows):
    grouped = {}
    for row in rows:
        grouped.setdefault((float(row["time"]), float(row["y"])), []).append(row)
    found = {}
    for (t, y), samples in grouped.items():
        samples.sort(key=lambda r: float(r["x"]))
        xs = np.array([float(r["x"]) for r in samples])
        depth = np.array([float(r["waterZ"]) - 100 * coast.height(float(r["x"]), y) for r in samples])
        require(np.isfinite(depth).all(), "non-finite shoreline sample")
        crossing = None
        for i in range(1, len(xs)):
            if depth[i - 1] == 0 or depth[i - 1] * depth[i] <= 0:
                span = depth[i] - depth[i - 1]
                u = 0 if abs(span) < 1e-9 else -depth[i - 1] / span
                crossing = xs[i - 1] + u * (xs[i] - xs[i - 1])
                break
        require(crossing is not None, f"no waterline at t={t} y={y}")
        found.setdefault(y, []).append((t, crossing))
    return {y: np.array([x for _, x in sorted(pairs)]) for y, pairs in found.items()}


def verify(path):
    cases = load(path)
    if path.stem == "Cases":
        expected = {"Flat", "Lagoon", "Reduced", "Increased", "Rotated", "Fast"}
        require(set(cases) == expected, f"missing cases {expected - set(cases)}")
        ranges = {}
        for name, rows in cases.items():
            lines = waterlines(rows)
            ranges[name] = float(np.mean([np.ptp(lines[y]) for y in lines]))
            print(f"Cases {name}: mean waterline travel {ranges[name]:.3f} m")
            if name == "Flat":
                require(ranges[name] < 0.04, "flat water shoreline moved")
            else:
                require(ranges[name] > 0.12, f"{name}: shoreline did not follow waves")
        print("Cases: PASS")
        return

    if path.stem == "Film":
        require(set(cases) == {"Overhead", "Low", "Gameplay", "Shore"}, "incomplete film cases")
        poses = [waterlines(rows) for rows in cases.values()]
        for other in poses[1:]:
            for y in poses[0]:
                require(np.max(np.abs(poses[0][y] - other[y])) < 1e-4, "film cameras out of sync")
        travel = np.mean([np.ptp(poses[0][y]) for y in poses[0]])
        require(travel > 0.15, f"film waterline barely moved ({travel:.3f} m)")
        print(f"Film: mean waterline travel {travel:.3f} m")
        print("Film: PASS")
        return

    expected = {"Flat", "Lagoon", "Reduced", "Increased", "Rotated", "Fast"}
    require(set(cases) == expected, f"missing cases {expected - set(cases)}")
    ranges = {}
    for name, rows in cases.items():
        require(len(rows) == 241 * 5 * 71, f"{name}: incomplete samples {len(rows)}")
        lines = waterlines(rows)
        travel = np.array([np.ptp(lines[y]) for y in lines])
        ranges[name] = float(travel.mean())
        print(f"{name}: mean waterline travel {ranges[name]:.3f} m  "
              f"per-y {np.round(travel, 3)}")
        if name == "Flat":
            require(ranges[name] < 0.04, "flat water shoreline moved")
        else:
            require(ranges[name] > 0.12, f"{name}: shoreline did not follow waves")
    require(ranges["Increased"] > ranges["Lagoon"] > ranges["Reduced"],
            "amplitude did not widen the swash")
    lagoon = waterlines(cases["Lagoon"])
    rotated = waterlines(cases["Rotated"])
    delta = np.mean([np.mean(np.abs(lagoon[y] - rotated[y])) for y in lagoon])
    require(delta > 0.02, f"rotated waves did not change the waterline ({delta:.3f} m)")
    require(ranges["Fast"] > 0.12, "faster waves produced no swash")
    print("Check: PASS")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
