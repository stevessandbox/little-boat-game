"""Compare the v08.4 HLSL shelf replica with terrain_lab.height. Offline."""
from math import sin, sqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import terrain_lab


def smooth(low, high, value):
    if high == low:
        return 0.0 if value < low else 1.0
    f = max(0.0, min(1.0, (value - low) / (high - low)))
    return f * f * (3.0 - 2.0 * f)


def lerp(a, b, t):
    return a + (b - a) * t


def shelf_height_m(x, y):
    z = -3.55 - 0.015 * max(-x - 28.0, 0.0)

    beach_w = smooth(-15.5, -20.5, y)
    if beach_w > 0.0:
        shore = -5.2 + 1.5 * sin(0.19 * y) + 0.55 * sin(0.47 * y + 0.8)
        beach_z = 0.090 * (x - shore)
        beach_z = max(-3.4, min(2.05, beach_z))
        z = lerp(z, beach_z, beach_w)

    cliff_w = smooth(12.5, 17.0, y)
    if cliff_w > 0.0:
        face = 0.4 + 0.55 * sin(0.16 * y) + 0.25 * sin(0.41 * y + 1.1)
        cliff_z = lerp(-2.55, 2.85, smooth(face - 1.15, face + 0.55, x))
        if x > face + 0.55:
            cliff_z = 2.85 + 0.035 * (x - face - 0.55)
        if x < face - 1.15:
            cliff_z = -2.55 - 0.04 * (face - 1.15 - x)
        z = lerp(z, cliff_z, cliff_w)

    mid_w = (1.0 - beach_w) * (1.0 - cliff_w)
    if mid_w > 0.0:
        west_shore = -8.4 + 0.45 * sin(0.27 * y)
        bank = smooth(west_shore - 2.4, west_shore + 1.6, x)
        island_z = lerp(-3.35, 1.12 + 0.05 * sin(0.31 * x + 0.18 * y), bank)
        if x > 10.0:
            island_z = max(island_z, 1.18)
        z = lerp(z, island_z, mid_w)

    if -16.5 <= x <= 10.2:
        half = 1.85 - 0.35 * smooth(-4.0, 7.5, x)
        across = abs(y - 0.15)
        channel = 1.0 - smooth(half, half + 1.05, across)
        bank = smooth(half + 0.15, half + 1.35, across) * (1.0 - smooth(half + 2.6, half + 3.8, across))
        if bank > 0.0:
            z = lerp(z, max(z, 0.92), bank * max(mid_w, 0.35))
        if channel > 0.0:
            floor = -1.16 + 0.05 * sin(0.55 * x)
            z = lerp(z, floor, channel)

    radius = sqrt((x - 16.2) ** 2 + (y - 0.4) ** 2)
    if radius < 8.4:
        basin = 1.0 - smooth(6.15, 8.15, radius)
        floor = -1.38 + 0.06 * sin(0.7 * x - 0.4 * y)
        z = lerp(z, floor, basin)
        rim = smooth(6.15, 7.05, radius) * (1.0 - smooth(7.55, 8.35, radius))
        mouth = 1.0 if (x < 12.4 and abs(y - 0.15) < (1.85 - 0.35 * smooth(-4.0, 7.5, min(x, 9.4))) + 0.35) else 0.0
        z = lerp(z, max(z, 1.22), rim * (1.0 - mouth))

    return max(-8.0, min(3.6, z))


def main():
    worst = 0.0
    worst_at = None
    samples = 0
    for j in range(0, 401, 2):
        y = -50.0 + j * 0.25
        for i in range(0, 401, 2):
            x = -50.0 + i * 0.25
            a = terrain_lab.height(x, y)
            b = shelf_height_m(x, y)
            err = abs(a - b)
            samples += 1
            if err > worst:
                worst = err
                worst_at = (x, y, a, b)
    print(f"samples={samples} max_abs_m={worst} at={worst_at}")
    if worst > 1e-9:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
