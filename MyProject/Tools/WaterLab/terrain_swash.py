"""Isolated straight-beach swash test geometry. Coordinates are metres."""

from math import cos, sin, sqrt

import coast

SHORE_X = -5.2
SLOPE = 0.090
LIFT_M = 0.015


def smooth(low, high, value):
    if high == low:
        return 0.0 if value < low else 1.0
    f = max(0.0, min(1.0, (value - low) / (high - low)))
    return f * f * (3.0 - 2.0 * f)


def lerp(a, b, t):
    return a + (b - a) * t


def height(x, y):
    """Straight uniformly sloping south beach. Inland is +X."""
    z = -3.55 - 0.015 * max(-x - 28.0, 0.0)
    beach_w = smooth(-15.5, -20.5, y)
    if beach_w > 0.0:
        beach_z = SLOPE * (x - SHORE_X)
        beach_z = max(-3.4, min(2.05, beach_z))
        z = lerp(z, beach_z, beach_w)
    return max(-8.0, min(3.6, z))


def slope(x, y, step=0.25):
    hx = (height(x + step, y) - height(x - step, y)) / (2.0 * step)
    hy = (height(x, y + step) - height(x, y - step)) / (2.0 * step)
    return sqrt(hx * hx + hy * hy), (-hx, -hy, 1.0)


def shelf():
    mesh = coast.Mesh()
    xs = [i * 0.25 for i in range(-200, 201)]
    ys = [j * 0.25 for j in range(-200, 201)]
    sand = (0.78, 0.66, 0.45)
    wet_bed = (0.46, 0.42, 0.32)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            z = height(x, y)
            colour = sand
            if z < -0.55:
                colour = coast.blend(sand, wet_bed, 0.45)
            meadow = smooth(1.15, 1.85, z)
            colour = coast.blend(colour, (0.33, 0.47, 0.11), meadow)
            light = 0.93 + 0.05 * sin(x + 0.5 * y) + 0.03 * cos(2.4 * y - x)
            mesh.vertex((x, y, z), coast.tint(colour, light), (x / 100.0 + 0.5, y / 100.0 + 0.5))
            if i and j:
                k = j * len(xs) + i
                prev = k - len(xs)
                mesh.triangles.extend([(prev - 1, prev, k), (prev - 1, k, k - 1)])
    return mesh


def sheet_band(shelf_mesh, lift_m=LIFT_M):
    """Lifted beach copy used as the shallow swash sheet."""
    mesh = coast.Mesh()
    remap = {}
    for tri in shelf_mesh.triangles:
        pts = [shelf_mesh.points[i] for i in tri]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        beach = (min(ys) < -20.8 and max(ys) > -36.5
                 and max(zs) > -0.85 and min(zs) < 0.72
                 and min(xs) < 3.5 and max(xs) > -16.0)
        if not beach:
            continue
        ids = []
        for i in tri:
            if i not in remap:
                remap[i] = len(mesh.points)
                x, y, z = shelf_mesh.points[i]
                mesh.vertex((x, y, z + lift_m), shelf_mesh.colors[i], shelf_mesh.uvs[i])
            ids.append(remap[i])
        mesh.triangles.append(tuple(ids))
    if not mesh.triangles:
        raise ValueError("swash sheet extracted no triangles")
    return mesh
