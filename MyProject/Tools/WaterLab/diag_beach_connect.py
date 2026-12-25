"""Offline check of v0.8 beach-sheet coverage and seaward connectivity."""
from collections import deque
from math import sqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import diag_beach_inlet as waves
import terrain_beach as terrain

FILM_CM = 8.0
TIMES = (0.00, 0.80, 1.60, 2.00, 2.40, 2.80)


def smoothstep(edge0, edge1, value):
    if edge1 == edge0:
        return 0.0 if value < edge0 else 1.0
    t = max(0.0, min(1.0, (value - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def depth_now(x_m, y_m, seconds):
    sample = waves.inverse_sample(x_m * 100.0, y_m * 100.0, seconds)
    return sample["height"] - terrain.height(x_m, y_m) * 100.0


def connected(x_m, y_m, seconds, dry_gate, use_actual_terrain):
    mag, normal = terrain.slope(x_m, y_m)
    slope = sqrt(normal[0] * normal[0] + normal[1] * normal[1]) / max(normal[2], 0.08)
    sx, sy = normal[0], normal[1]
    length = sqrt(sx * sx + sy * sy)
    if length <= 1e-5:
        return 1.0, "flat"
    sx /= length
    sy /= length
    terrain_z = terrain.height(x_m, y_m) * 100.0
    for step in range(1, 11):
        dist_cm = 22.0 * step
        sample_x = x_m + sx * dist_cm * 0.01
        sample_y = y_m + sy * dist_cm * 0.01
        if use_actual_terrain:
            sample_terrain = terrain.height(sample_x, sample_y) * 100.0
        else:
            sample_terrain = terrain_z - dist_cm * slope
        sample = waves.inverse_sample(sample_x * 100.0, sample_y * 100.0, seconds)
        sample_depth = sample["height"] - sample_terrain
        if sample_depth < dry_gate:
            return 0.0, f"dry@{dist_cm:.0f}cm d={sample_depth:.1f}"
        if sample_depth > 8.0:
            return 1.0, f"deep@{dist_cm:.0f}cm d={sample_depth:.1f}"
    return 0.0, "undecided"


def cover(x_m, y_m, seconds, dry_gate, use_actual_terrain):
    depth = depth_now(x_m, y_m, seconds)
    mag, normal = terrain.slope(x_m, y_m)
    slope = sqrt(normal[0] * normal[0] + normal[1] * normal[1]) / max(normal[2], 0.08)
    gentle = 1.0 - smoothstep(0.22, 0.70, slope)
    inland = smoothstep(-FILM_CM, -1.2, depth)
    seaward = 1.0 - smoothstep(5.0, 16.0, depth)
    leading = max(0.0, min(1.0, (depth + FILM_CM) / FILM_CM))
    conn, _ = connected(x_m, y_m, seconds, dry_gate, use_actual_terrain)
    return inland * seaward * leading * conn * gentle, depth, conn


def components(mask, nx, ny):
    seen = [[False] * nx for _ in range(ny)]
    count = 0
    sizes = []
    for j in range(ny):
        for i in range(nx):
            if not mask[j][i] or seen[j][i]:
                continue
            count += 1
            size = 0
            queue = deque([(i, j)])
            seen[j][i] = True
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
    return count, sizes[:6]


def main():
    print("Beach y=-28 terrain and DepthNow")
    for x in (-8.0, -6.0, -5.0, -4.0, -3.0, -2.0, -1.0, 0.0, 1.0):
        print(f"  x={x:.1f} z={terrain.height(x, -28.0):.3f} shore={terrain_lab_shore(-28.0):.3f}")
    print()
    print("y=-28 connectivity along x")
    for seconds in TIMES:
        print(f"t={seconds:.2f}")
        for x in (-6.0, -5.0, -4.0, -3.0, -2.0, -1.0, 0.0):
            depth = depth_now(x, -28.0, seconds)
            c15, r15 = connected(x, -28.0, seconds, -1.5, False)
            c00, r00 = connected(x, -28.0, seconds, 0.0, False)
            cact, ract = connected(x, -28.0, seconds, 0.0, True)
            print(f"  x={x:.1f} d={depth:6.1f} lin-1.5={c15:.0f}/{r15} lin0={c00:.0f}/{r00} act0={cact:.0f}/{ract}")
    print()
    xs = [i * 0.25 for i in range(-48, 9)]
    ys = [j * 0.25 for j in range(-128, -87)]
    print(f"Beach grid {len(xs)}x{len(ys)}")
    for seconds in TIMES:
        raw = []
        lin15 = []
        lin0 = []
        act0 = []
        wet = 0
        for y in ys:
            raw_row, a_row, b_row, c_row = [], [], [], []
            for x in xs:
                depth = depth_now(x, y, seconds)
                mag, normal = terrain.slope(x, y)
                slope = sqrt(normal[0] ** 2 + normal[1] ** 2) / max(normal[2], 0.08)
                gentle = 1.0 - smoothstep(0.22, 0.70, slope)
                inland = smoothstep(-FILM_CM, -1.2, depth)
                seaward = 1.0 - smoothstep(5.0, 16.0, depth)
                leading = max(0.0, min(1.0, (depth + FILM_CM) / FILM_CM))
                candidate = inland * seaward * leading * gentle > 0.20
                raw_row.append(candidate)
                if candidate:
                    wet += 1
                a, _, _ = cover(x, y, seconds, -1.5, False)
                b, _, _ = cover(x, y, seconds, 0.0, False)
                c, _, _ = cover(x, y, seconds, 0.0, True)
                a_row.append(a > 0.20)
                b_row.append(b > 0.20)
                c_row.append(c > 0.20)
            raw.append(raw_row)
            lin15.append(a_row)
            lin0.append(b_row)
            act0.append(c_row)
        print(f"t={seconds:.2f} candidate={wet} "
              f"raw={components(raw, len(xs), len(ys))} "
              f"lin-1.5={components(lin15, len(xs), len(ys))} "
              f"lin0={components(lin0, len(xs), len(ys))} "
              f"act0={components(act0, len(xs), len(ys))}")


def terrain_lab_shore(y):
    import terrain_lab as base
    return base.beach_shore(y)


if __name__ == "__main__":
    main()
