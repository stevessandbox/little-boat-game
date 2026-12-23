"""Offline verification of the actual actor and independent sample log. Requires NumPy."""
import csv
from pathlib import Path
import sys

import numpy as np


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    groups = {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            name = row.pop("case")
            groups.setdefault(name, []).append([float(v) for v in row.values()])
    return {k: np.array(v) for k, v in groups.items()}


def check(name, rows):
    # Independently solve a weighted least squares problem for the generated hull.
    # Observations are fresh queries at its world-space stations, not the spring targets.
    stations = [(x, sign*y, w) for x, y, w in
                [(155, 18, .5), (75, 58, .9), (-48, 68, 1), (-145, 44, .7)]
                for sign in (-1, 1)]
    x, y, weight = np.array(stations).T
    root = np.sqrt(weight)
    design = np.column_stack((np.ones_like(x), x, y))
    require(rows.shape[1] == 20 and np.isfinite(rows).all(), f"{name}: invalid telemetry")
    frame, t = rows[:, :2].T
    pose, target, samples = rows[:, 5:8], rows[:, 8:11], rows[:, 12:]
    require(np.array_equal(frame, np.arange(len(frame))), f"{name}: missed frame")
    require(np.all(np.diff(t) >= 0), f"{name}: clock reversal")
    require(np.max(abs(rows[:, 2:5] - [0, 0, 150])) < .001, f"{name}: XY/yaw drift")
    require(np.max(rows[:, 11]) < .001, f"{name}: disconnected mesh")
    z, sx, sy = np.linalg.lstsq(design * root[:, None], samples.T * root[:, None], rcond=None)[0]
    pitch = np.arctan(sx)
    roll = -np.arctan(sy * np.cos(pitch))
    fit = np.column_stack((z, np.degrees(pitch)*.96, np.degrees(roll)*.8))
    fit[:, 1:] = np.clip(fit[:, 1:], -12, 12)
    require(np.max(abs(fit - target)) < .001, f"{name}: plane, axes or signs disagree")
    require(np.all(np.max(abs(pose), axis=0) < [60, 14, 14]), f"{name}: unstable excursion")
    dt = np.diff(t)
    delta = np.diff(pose, axis=0)
    if name not in ("Live", "Crest", "Low", "Gameplay", "Overhead"):
        hz = {"Hz30": 30, "Hz120": 120}.get(name, 60)
        require(np.allclose(t, np.minimum(frame / hz, 10), atol=1.e-8, rtol=0),
                f"{name}: incorrect clock steps or missing freeze")
    require(np.all(abs(delta[dt == 0]) < 1.e-6), f"{name}: moved on frozen clock")
    moving = dt > 0
    require(moving.any(), f"{name}: no time samples")
    speed = np.max(abs(delta[moving] / dt[moving, None]), axis=0)
    require(np.all(speed < [250, 100, 100]), f"{name}: abrupt motion {speed}")
    if name == "Flat":
        require(np.max(abs(pose)) < .001, "Nonzero flat-water motion")
    else:
        # Ignore 3 s of settling after deliberately changing the entire wave input.
        keep = (t >= 3) & np.r_[True, moving]
        active = pose[keep]
        require(len(active) > 50, f"{name}: insufficient samples")
        require(np.all(np.ptp(active, axis=0) > [1, .1, .1]), f"{name}: missing response")
        require(np.all(np.std(active-target[keep], axis=0) < np.std(target[keep], axis=0)),
                f"{name}: worse tracking than static equilibrium")
        # Difference consecutive interval velocities at their midpoints. Live frames
        # are not equally spaced, so a constant-dt second difference would be misleading.
        intervals = np.diff(t[keep])[:, None]
        velocity = np.diff(active, axis=0) / intervals
        accel = np.max(abs(2 * np.diff(velocity, axis=0) / (intervals[1:] + intervals[:-1])), axis=0)
        require(np.all(accel < [1100, 400, 400]), f"{name}: discontinuity {accel}")
    print(f"{name}: n={len(t)} t={t[-1]:.3f}s  Z/pitch/roll min={pose.min(0).round(3)} "
          f"max={pose.max(0).round(3)} max speed={speed.round(2)}")


def verify(path):
    cases = load(path)
    lengths = {
        "Check": {"Flat": 631, "Lagoon": 631, "Sheltered": 631, "Beam": 631,
                  "Fast": 631, "Hz30": 331, "Hz120": 1231},
        "Film": {"Crest": 271, "Low": 271, "Gameplay": 271, "Overhead": 152},
    }
    if path.stem == "Live":
        require(set(cases) == {"Live"} and len(cases["Live"]) >= 900 and cases["Live"][-1, 1] >= 10,
                "Live: insufficient duration")
    else:
        require({k: len(v) for k, v in cases.items()} == lengths[path.stem], "Incomplete capture")
    for name, rows in cases.items():
        check(name, rows)
    if path.stem == "Check":
        for name, hz in (("Hz30", 30), ("Lagoon", 60)):
            diff = cases[name][3*hz:10*hz+1, 5:8] - cases["Hz120"][360:1201:120//hz, 5:8]
            error = np.max(abs(diff), axis=0)
            require(np.all(error < [.15, .08, .08]), f"{name}: rate-dependent response {error}")
            print(f"{hz} vs 120 Hz peak delta (cm, deg, deg): {error.round(5)}")
    elif path.stem == "Film":
        for name in ("Low", "Gameplay", "Overhead"):
            rows = cases[name][90:270, 5:8]
            require(np.max(abs(rows - cases["Crest"][90:90+len(rows), 5:8])) < .001,
                    f"{name}: camera runs out of sync")
    print(f"{path.stem}: PASS")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
