"""Test deeper-water connectivity gates for the beach sheet."""
from collections import deque
from math import sqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import diag_beach_inlet as waves
import diag_beach_connect as diag
import terrain_beach as terrain

XS = [i * 0.25 for i in range(-48, 9)]
YS = [j * 0.25 for j in range(-128, -87)]
TIMES = (0.00, 0.80, 1.60, 2.00, 2.40, 2.80)


def connected_deep(x_m, y_m, seconds, deep_cm, steps=16, step_cm=22.0):
    mag, normal = terrain.slope(x_m, y_m)
    sx, sy = normal[0], normal[1]
    length = sqrt(sx * sx + sy * sy)
    if length <= 1e-5:
        return 1.0, "flat"
    sx /= length
    sy /= length
    for step in range(1, steps + 1):
        dist_cm = step_cm * step
        sample_x = x_m + sx * dist_cm * 0.01
        sample_y = y_m + sy * dist_cm * 0.01
        sample_terrain = terrain.height(sample_x, sample_y) * 100.0
        sample = waves.inverse_sample(sample_x * 100.0, sample_y * 100.0, seconds)
        sample_depth = sample["height"] - sample_terrain
        if sample_depth < 0.0:
            return 0.0, f"dry@{dist_cm:.0f} d={sample_depth:.1f}"
        if sample_depth > deep_cm:
            return 1.0, f"deep@{dist_cm:.0f} d={sample_depth:.1f}"
    return 0.0, "undecided"


def candidate(x, y, seconds):
    depth = diag.depth_now(x, y, seconds)
    mag, normal = terrain.slope(x, y)
    slope = sqrt(normal[0] ** 2 + normal[1] ** 2) / max(normal[2], 0.08)
    gentle = 1.0 - diag.smoothstep(0.22, 0.70, slope)
    inland = diag.smoothstep(-diag.FILM_CM, -1.2, depth)
    seaward = 1.0 - diag.smoothstep(5.0, 16.0, depth)
    leading = max(0.0, min(1.0, (depth + diag.FILM_CM) / diag.FILM_CM))
    return inland * seaward * leading * gentle > 0.20, depth


def flood_sizes(mask):
    ny, nx = len(mask), len(mask[0])
    seen = [[False] * nx for _ in range(ny)]
    sizes = []
    for j in range(ny):
        for i in range(nx):
            if not mask[j][i] or seen[j][i]:
                continue
            queue = deque([(i, j)])
            seen[j][i] = True
            size = 0
            while queue:
                x, y = queue.popleft()
                size += 1
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx_i, ny_j = x + dx, y + dy
                    if 0 <= nx_i < nx and 0 <= ny_j < ny and mask[ny_j][nx_i] and not seen[ny_j][nx_i]:
                        seen[ny_j][nx_i] = True
                        queue.append((nx_i, ny_j))
            sizes.append(size)
    sizes.sort(reverse=True)
    return sizes


def main():
    print("leftover sample t=0.00 (-1.5,-25.5)")
    mag, normal = terrain.slope(-1.5, -25.5)
    print(" slope", mag, "normal", normal, "depth", diag.depth_now(-1.5, -25.5, 0.0))
    print(" seaward march:")
    sx, sy = normal[0], normal[1]
    length = sqrt(sx * sx + sy * sy)
    sx /= length
    sy /= length
    print(" dir", sx, sy)
    for step in range(0, 17):
        dist = 22.0 * step
        x = -1.5 + sx * dist * 0.01
        y = -25.5 + sy * dist * 0.01
        print(f"  {dist:5.0f}cm x={x:.2f} y={y:.2f} d={diag.depth_now(x, y, 0.0):.1f} z={terrain.height(x, y):.3f}")

    for deep in (8.0, 20.0, 30.0, 40.0, 55.0):
        print(f"\n=== deep gate {deep:.0f} cm, 16x22cm march ===")
        for seconds in TIMES:
            mask = []
            kept = 0
            rejected = 0
            for y in YS:
                row = []
                for x in XS:
                    cand, depth = candidate(x, y, seconds)
                    conn, _ = connected_deep(x, y, seconds, deep)
                    on = cand and conn > 0.5
                    row.append(on)
                    if cand and not on:
                        rejected += 1
                    if on:
                        kept += 1
                mask.append(row)
            sizes = flood_sizes(mask)
            print(f"t={seconds:.2f} kept={kept} rejected={rejected} comps={sizes[:5]}")


if __name__ == "__main__":
    main()
