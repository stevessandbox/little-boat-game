"""Isolated terrain-contact test geometry. Coordinates are metres."""

from math import cos, exp, sin, sqrt

import coast


def smooth(low, high, value):
    if high == low:
        return 0.0 if value < low else 1.0
    f = max(0.0, min(1.0, (value - low) / (high - low)))
    return f * f * (3.0 - 2.0 * f)


def lerp(a, b, t):
    return a + (b - a) * t


def beach_shore(y):
    return -5.2 + 1.5 * sin(0.19 * y) + 0.55 * sin(0.47 * y + 0.8)


def cliff_face(y):
    return 0.4 + 0.55 * sin(0.16 * y) + 0.25 * sin(0.41 * y + 1.1)


def lake_radius(x, y):
    return sqrt((x - 16.2) ** 2 + (y - 0.4) ** 2)


def inlet_half_width(x):
    # Narrower throat near the lake mouth so the passage is readable.
    return 1.85 - 0.35 * smooth(-4.0, 7.5, x)


def height(x, y):
    """Readable test bed: gentle south beach, steep north cliff, inlet, lake."""
    z = -3.55 - 0.015 * max(-x - 28.0, 0.0)

    # Southern gentle beach. Slope is about 0.09 rise/run through the waterline.
    beach_w = smooth(-15.5, -20.5, y)
    if beach_w > 0.0:
        shore = beach_shore(y)
        beach_z = 0.090 * (x - shore)
        beach_z = max(-3.4, min(2.05, beach_z))
        z = lerp(z, beach_z, beach_w)

    # Northern steep rocky coast. The face rises about 5 m over ~1.8 m.
    cliff_w = smooth(12.5, 17.0, y)
    if cliff_w > 0.0:
        face = cliff_face(y)
        cliff_z = lerp(-2.55, 2.85, smooth(face - 1.15, face + 0.55, x))
        if x > face + 0.55:
            cliff_z = 2.85 + 0.035 * (x - face - 0.55)
        if x < face - 1.15:
            cliff_z = -2.55 - 0.04 * (face - 1.15 - x)
        z = lerp(z, cliff_z, cliff_w)

    # Central island body between the beach and the cliff. The west shore
    # is a readable bank; the inlet is carved through it afterwards.
    mid_w = (1.0 - beach_w) * (1.0 - cliff_w)
    if mid_w > 0.0:
        west_shore = -8.4 + 0.45 * sin(0.27 * y)
        bank = smooth(west_shore - 2.4, west_shore + 1.6, x)
        island_z = lerp(-3.35, 1.12 + 0.05 * sin(0.31 * x + 0.18 * y), bank)
        if x > 10.0:
            island_z = max(island_z, 1.18)
        z = lerp(z, island_z, mid_w)

    # Narrow inlet from open water into the lake, with raised banks.
    if -16.5 <= x <= 10.2:
        half = inlet_half_width(x)
        across = abs(y - 0.15)
        channel = 1.0 - smooth(half, half + 1.05, across)
        bank = smooth(half + 0.15, half + 1.35, across) * (1.0 - smooth(half + 2.6, half + 3.8, across))
        if bank > 0.0:
            z = lerp(z, max(z, 0.92), bank * max(mid_w, 0.35))
        if channel > 0.0:
            floor = -1.16 + 0.05 * sin(0.55 * x)
            z = lerp(z, floor, channel)

    # Enclosed lake connected only through the inlet.
    radius = lake_radius(x, y)
    if radius < 8.4:
        basin = 1.0 - smooth(6.15, 8.15, radius)
        floor = -1.38 + 0.06 * sin(0.7 * x - 0.4 * y)
        z = lerp(z, floor, basin)
        rim = smooth(6.15, 7.05, radius) * (1.0 - smooth(7.55, 8.35, radius))
        # Leave the western mouth open where the inlet arrives.
        mouth = 1.0 if (x < 12.4 and abs(y - 0.15) < inlet_half_width(min(x, 9.4)) + 0.35) else 0.0
        z = lerp(z, max(z, 1.22), rim * (1.0 - mouth))

    return max(-8.0, min(3.6, z))


def slope(x, y, step=0.25):
    hx = (height(x + step, y) - height(x - step, y)) / (2.0 * step)
    hy = (height(x, y + step) - height(x, y - step)) / (2.0 * step)
    return sqrt(hx * hx + hy * hy), (-hx, -hy, 1.0)


def classify(x, y):
    mag, _ = slope(x, y)
    z = height(x, y)
    if mag >= 0.55:
        return "steep"
    if mag <= 0.18 and -0.55 <= z <= 0.70:
        return "gentle"
    if z < -0.55:
        return "water"
    return "land"


def waterline_x(y, water_z=0.0, x0=-30.0, x1=30.0):
    """First seaward-to-inland crossing of height = water_z along +X."""
    prev_x, prev_z = x0, height(x0, y)
    x = x0
    while x <= x1:
        z = height(x, y)
        if prev_z < water_z <= z or prev_z > water_z >= z:
            t = 0.0 if z == prev_z else (water_z - prev_z) / (z - prev_z)
            return prev_x + t * (x - prev_x)
        prev_x, prev_z = x, z
        x += 0.1
    return None


def shelf():
    mesh = coast.Mesh()
    xs = [i * 0.25 for i in range(-200, 201)]
    ys = [j * 0.25 for j in range(-200, 201)]
    sand = (0.78, 0.66, 0.45)
    rock = (0.22, 0.21, 0.19)
    wet_rock = (0.16, 0.17, 0.16)
    lake_bed = (0.46, 0.42, 0.32)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            z = height(x, y)
            mag, _ = slope(x, y)
            steep = smooth(0.28, 0.62, mag)
            colour = coast.blend(sand, rock, steep)
            if lake_radius(x, y) < 6.4 or (abs(y - 0.15) < 2.4 and -20 < x < 10 and z < -0.4):
                colour = coast.blend(colour, lake_bed, 0.55)
            if steep > 0.45:
                colour = coast.blend(colour, wet_rock, 0.25)
            meadow = smooth(1.15, 1.85, z) * (1.0 - steep)
            colour = coast.blend(colour, (0.33, 0.47, 0.11), meadow)
            light = 0.93 + 0.05 * sin(x + 0.5 * y) + 0.03 * cos(2.4 * y - x)
            mesh.vertex((x, y, z), coast.tint(colour, light), (x / 100.0 + 0.5, y / 100.0 + 0.5))
            if i and j:
                k = j * len(xs) + i
                prev = k - len(xs)
                mesh.triangles.extend([(prev - 1, prev, k), (prev - 1, k, k - 1)])
    return mesh


# Isolated rocks sit in water where waves can meet them. Labels stay readable.
ROCKS = [
    ("Rock | Beach west", (-9.8, -26.4, 0.0), 18, (1.55, 1.35, 1.85)),
    ("Rock | Beach mid", (-7.4, -21.0, 0.0), 74, (1.25, 1.15, 1.55)),
    ("Rock | Inlet mouth", (-12.4, 0.2, 0.0), 32, (1.45, 1.25, 2.25)),
    ("Rock | Cliff toe", (-0.7, 24.6, 0.0), 51, (1.55, 1.35, 1.85)),
    ("Rock | Cliff east", (-0.4, 30.2, 0.0), 12, (1.25, 1.15, 1.65)),
    ("Rock | Lake mouth", (10.4, 0.2, 0.0), 88, (1.15, 1.05, 2.35)),
]


def rock_placements():
    placed = []
    for label, (x, y, _), yaw, scale in ROCKS:
        placed.append((label, (x, y, height(x, y)), yaw, scale))
    return placed
