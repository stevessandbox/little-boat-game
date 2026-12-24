"""Offline wash checks from WashRun CSV plus coast.height. Requires NumPy."""
import csv
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import coast
import wash as wash_mesh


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


def verify_mesh():
    shelf, rocks = wash_mesh.scene_shelf_and_rocks()
    band = wash_mesh.wash_band(shelf)
    require(wash_mesh.matches_shelf(band, shelf), "wash vertices left the generated shelf")
    zs = [p[2] - wash_mesh.LIFT_M for p in band.points]
    ys = [p[1] for p in band.points]
    require(min(zs) < -0.2, "wash does not reach offshore of the mean waterline")
    require(max(zs) > 0.25, "wash does not extend inland of the mean waterline")
    require(min(ys) <= -49.5 and max(ys) >= 49.5, "wash does not reach the shelf shoreline ends")
    require(len(band.triangles) < len(shelf.triangles) * 0.45, "wash mesh is not shoreline-local")
    missing = []
    for i in range(201):
        y = -50.0 + i * 0.5
        waterline = wash_mesh.waterline_x(y)
        if not any(abs(p[1] - y) <= 0.25 and abs(p[0] - waterline) <= 1.2 for p in band.points):
            missing.append(y)
    require(not missing, f"wash leaves the waterline at y={missing[:8]}")
    print(f"Mesh: {len(band.points)} verts, {len(band.triangles)} tris, "
          f"beach z {min(zs):.3f}..{max(zs):.3f} m, y {min(ys):.3f}..{max(ys):.3f}, "
          f"rocks {len(rocks)}")
    print("Mesh: PASS")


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
    if len(sys.argv) == 1 or sys.argv[1] == "--mesh":
        verify_mesh()
    else:
        verify(Path(sys.argv[1]))
