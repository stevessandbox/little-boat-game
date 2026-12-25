"""Offline terrain-contact investigation. Does not launch Unreal."""
from math import cos, pi, radians, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import terrain_lab as terrain

# Saved lagoon profile, matching build_blue.PROFILE / RATIO.
WAVES = [
    (19, 10.8, 2.75, 14, 0),
    (10.5, 7.4, 2.23, -18, 73),
    (5.5, 5.4, 1.86, 64, 157),
    (2.5, 3.6, 1.51, -54, 241),
]
RATIO = 1.30


def gerstner(x_cm, y_cm, seconds):
    height = 0.0
    dx = dy = 0.0
    for amp, wavelength, period, direction, phase in WAVES:
        k = 2.0 * pi / (100.0 * wavelength)
        d = radians(direction)
        kx, ky = k * cos(d), k * sin(d)
        w = 2.0 * pi / period
        theta = kx * x_cm + ky * y_cm + radians(phase) - w * seconds
        height += amp * sin(theta)
        dx += RATIO * amp * cos(d) * cos(theta)
        dy += RATIO * amp * sin(d) * cos(theta)
    return height, dx, dy


def inverse_height(x_m, y_m, seconds):
    target = (x_m * 100.0, y_m * 100.0)
    u = [target[0], target[1]]
    for _ in range(6):
        height, dx, dy = gerstner(u[0], u[1], seconds)
        rx, ry = u[0] + dx - target[0], u[1] + dy - target[1]
        if rx * rx + ry * ry <= 1e-8:
            return height
        u[0] -= rx
        u[1] -= ry
    height, _, _ = gerstner(u[0], u[1], seconds)
    return height


def main():
    print("Terrain-contact investigation")
    print("Gerstner evaluation ignores terrain height and shoreline shape.")
    print()
    sites = [
        ("gentle beach", -4.0, -28.0),
        ("steep cliff", -0.5, 28.0),
        ("inlet", -6.0, 0.15),
        ("lake", 16.2, 0.4),
        ("open water", -30.0, -8.0),
        ("beach rock", -9.8, -26.4),
    ]
    print("site, terrainZ_m, slope, class, waterZ_t0_cm, waterZ_t1_cm, depth_t0_cm")
    for name, x, y in sites:
        z = terrain.height(x, y)
        mag, _ = terrain.slope(x, y)
        h0 = inverse_height(x, y, 0.0)
        h1 = inverse_height(x, y, 1.0)
        print(f"{name}, {z:.3f}, {mag:.3f}, {terrain.classify(x, y)}, {h0:.2f}, {h1:.2f}, {h0 - z * 100:.2f}")
    print()
    print("Same published waves at open water and beside the cliff:")
    open_h = inverse_height(-30.0, 28.0, 0.75)
    cliff_h = inverse_height(-0.5, 28.0, 0.75)
    print(f"  open y=28 t=0.75 waterZ={open_h:.2f} cm")
    print(f"  cliff waterline t=0.75 waterZ={cliff_h:.2f} cm")
    print("A height difference here is Gerstner phase in XY, not land damping.")
    print()
    print("Slope split: gentle beach ~0.09, cliff face ~4.6, inlet floor ~0.03.")
    print("Rocks are separate meshes; the shelf height does not include them.")
    print("Water passing behind a rock is ordinary depth occlusion of the same Gerstner patch.")


if __name__ == "__main__":
    main()
