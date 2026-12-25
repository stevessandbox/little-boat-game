"""Connectivity = seaward path stays wet. No early accept on local depth."""
from collections import deque
from math import sqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import diag_beach_connect as diag
import diag_beach_connect_deep as deep
import terrain_beach as terrain

TIMES = (0.00, 0.80, 1.60, 2.00, 2.40, 2.80)


def path_connected(x, y, seconds, steps, step_cm=22.0):
    mag, normal = terrain.slope(x, y)
    sx, sy = normal[0], normal[1]
    length = sqrt(sx * sx + sy * sy)
    if length <= 1e-5:
        return 1.0
    sx /= length
    sy /= length
    for step in range(1, steps + 1):
        dist_cm = step_cm * step
        sample_x = x + sx * dist_cm * 0.01
        sample_y = y + sy * dist_cm * 0.01
        sample_terrain = terrain.height(sample_x, sample_y) * 100.0
        sample = deep.waves.inverse_sample(sample_x * 100.0, sample_y * 100.0, seconds)
        if sample["height"] - sample_terrain < 0.0:
            return 0.0
    return 1.0


def sizes_for(seconds, steps, xs, ys):
    mask = []
    kept = 0
    for y in ys:
        row = []
        for x in xs:
            cand, _ = deep.candidate(x, y, seconds)
            on = cand and path_connected(x, y, seconds, steps) > 0.5
            row.append(on)
            kept += int(on)
        mask.append(row)
    return kept, deep.flood_sizes(mask)


def main():
    xs = [i * 0.25 for i in range(-56, 13)]
    ys = [j * 0.25 for j in range(-140, -79)]
    print(f"expanded grid {len(xs)}x{len(ys)}")
    for steps in (10, 12, 16):
        print(f"\n=== path stays wet, {steps} x 22cm ===")
        for seconds in TIMES:
            kept, sizes = sizes_for(seconds, steps, xs, ys)
            print(f"t={seconds:.2f} kept={kept} comps={sizes[:6]}")

    print("\nleftover probes with 12-step path")
    for seconds, point in ((1.60, (-7.5, -31.5)), (2.80, (-7.25, -22.0)), (0.00, (-1.5, -25.5))):
        x, y = point
        print(f"t={seconds:.2f} {point} depth={diag.depth_now(x, y, seconds):.1f} "
              f"path10={path_connected(x, y, seconds, 10):.0f} "
              f"path12={path_connected(x, y, seconds, 12):.0f} "
              f"path16={path_connected(x, y, seconds, 16):.0f}")
        mag, normal = terrain.slope(x, y)
        sx, sy = normal[0], normal[1]
        length = sqrt(sx * sx + sy * sy)
        sx /= max(length, 1e-6)
        sy /= max(length, 1e-6)
        for step in range(0, 17):
            dist = 22.0 * step
            px = x + sx * dist * 0.01
            py = y + sy * dist * 0.01
            print(f"  {dist:5.0f} x={px:.2f} y={py:.2f} d={diag.depth_now(px, py, seconds):.1f}")


if __name__ == "__main__":
    main()
