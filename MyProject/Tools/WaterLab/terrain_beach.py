"""Isolated beach-sheet and overtopping test geometry. Coordinates are metres."""

from math import cos, sin, sqrt

import coast
import terrain_lab as base

# Raised-threshold inlet. The crest sits above mean water so Gerstner cannot
# physically climb it. A separate sheet represents the spill.
SILL_Y = 8.0
SILL_HALF = 1.35
CREST_X = 0.60
CREST_Z = 0.08
APPROACH_X = -7.2
BASIN_C = (5.8, 8.0)
BASIN_R = 3.35
BASIN_FLOOR = -0.52
LIFT_M = 0.015


def raised_channel(x, y):
    across = abs(y - SILL_Y)
    along = 1.0 if APPROACH_X - 1.4 <= x <= BASIN_C[0] + BASIN_R + 0.4 else 0.0
    return along * (1.0 - base.smooth(SILL_HALF, SILL_HALF + 0.85, across))


def raised_bank(x, y):
    across = abs(y - SILL_Y)
    along = 1.0 if APPROACH_X - 1.0 <= x <= CREST_X + 1.6 else 0.0
    return along * base.smooth(SILL_HALF + 0.10, SILL_HALF + 0.70, across) * (
        1.0 - base.smooth(SILL_HALF + 1.55, SILL_HALF + 2.35, across))


def basin_weight(x, y):
    radius = sqrt((x - BASIN_C[0]) ** 2 + (y - BASIN_C[1]) ** 2)
    return 1.0 - base.smooth(BASIN_R - 0.55, BASIN_R + 0.35, radius)


def raised_profile(x):
    if x <= APPROACH_X:
        return -1.18
    if x < CREST_X - 0.55:
        t = base.smooth(APPROACH_X, CREST_X - 0.55, x)
        return base.lerp(-1.18, CREST_Z, t)
    if x <= CREST_X + 0.45:
        return CREST_Z
    if x < CREST_X + 2.4:
        t = base.smooth(CREST_X + 0.45, CREST_X + 2.4, x)
        return base.lerp(CREST_Z, BASIN_FLOOR, t)
    return BASIN_FLOOR


def height(x, y):
    z = base.height(x, y)
    bank = raised_bank(x, y)
    if bank > 0.0:
        z = base.lerp(z, max(z, 0.88), bank)
    channel = raised_channel(x, y)
    if channel > 0.0:
        z = base.lerp(z, raised_profile(x), channel)
    basin = basin_weight(x, y)
    if basin > 0.0:
        floor = BASIN_FLOOR + 0.03 * base.smooth(0.0, BASIN_R, sqrt(
            (x - BASIN_C[0]) ** 2 + (y - BASIN_C[1]) ** 2))
        z = base.lerp(z, floor, basin)
        rim = base.smooth(BASIN_R - 0.85, BASIN_R - 0.25, sqrt(
            (x - BASIN_C[0]) ** 2 + (y - BASIN_C[1]) ** 2)) * (
            1.0 - base.smooth(BASIN_R + 0.15, BASIN_R + 0.70, sqrt(
                (x - BASIN_C[0]) ** 2 + (y - BASIN_C[1]) ** 2)))
        mouth = 1.0 if x < BASIN_C[0] - 1.4 and abs(y - SILL_Y) < SILL_HALF + 0.45 else 0.0
        z = base.lerp(z, max(z, 0.92), rim * (1.0 - mouth))
    return max(-8.0, min(3.6, z))


def slope(x, y, step=0.25):
    hx = (height(x + step, y) - height(x - step, y)) / (2.0 * step)
    hy = (height(x, y + step) - height(x, y - step)) / (2.0 * step)
    return sqrt(hx * hx + hy * hy), (-hx, -hy, 1.0)


def hide_lagoon(x, y):
    """True where the Gerstner height field would leak behind the raised crest."""
    if basin_weight(x, y) > 0.15:
        return True
    return x > CREST_X + 0.35 and abs(y - SILL_Y) < SILL_HALF + 1.15 and x < BASIN_C[0] + BASIN_R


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
            steep = base.smooth(0.28, 0.62, mag)
            colour = coast.blend(sand, rock, steep)
            if (base.lake_radius(x, y) < 6.4
                    or (abs(y - 0.15) < 2.4 and -20 < x < 10 and z < -0.4)
                    or basin_weight(x, y) > 0.35
                    or (raised_channel(x, y) > 0.35 and z < -0.2)):
                colour = coast.blend(colour, lake_bed, 0.55)
            if steep > 0.45:
                colour = coast.blend(colour, wet_rock, 0.25)
            meadow = base.smooth(1.15, 1.85, z) * (1.0 - steep)
            colour = coast.blend(colour, (0.33, 0.47, 0.11), meadow)
            light = 0.93 + 0.05 * sin(x + 0.5 * y) + 0.03 * cos(2.4 * y - x)
            mesh.vertex((x, y, z), coast.tint(colour, light), (x / 100.0 + 0.5, y / 100.0 + 0.5))
            if i and j:
                k = j * len(xs) + i
                prev = k - len(xs)
                mesh.triangles.extend([(prev - 1, prev, k), (prev - 1, k, k - 1)])
    return mesh


def sheet_band(shelf_mesh, lift_m=LIFT_M):
    """Lifted shelf copy for the beach swash and the raised-threshold spill."""
    mesh = coast.Mesh()
    remap = {}
    for tri in shelf_mesh.triangles:
        pts = [shelf_mesh.points[i] for i in tri]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        beach = min(ys) < -18.0 and max(zs) > -0.85 and min(zs) < 0.62 and min(xs) < 3.5 and max(xs) > -16.0
        sill = (min(ys) < SILL_Y + 4.2 and max(ys) > SILL_Y - 4.2
                and min(xs) < BASIN_C[0] + BASIN_R + 0.6 and max(xs) > APPROACH_X - 1.2
                and max(zs) > -1.35 and min(zs) < 0.95)
        if not beach and not sill:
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
        raise ValueError("beach sheet extracted no triangles")
    return mesh


def rock_placements():
    return base.rock_placements()
