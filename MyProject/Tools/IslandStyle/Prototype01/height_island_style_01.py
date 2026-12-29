"""Authored Island Style Prototype 01 height field. No Unreal imports."""
from math import atan2, cos, hypot, sin

LANDSCAPE_COMPONENTS = 4
LANDSCAPE_SECTIONS = 2
LANDSCAPE_QUADS = 63
LANDSCAPE_SCALE = 100.0
LANDSCAPE_RES = LANDSCAPE_COMPONENTS * LANDSCAPE_SECTIONS * LANDSCAPE_QUADS + 1
LANDSCAPE_HALF_CM = (LANDSCAPE_RES - 1) * LANDSCAPE_SCALE * 0.5

ISLAND = dict(cx=0.0, cy=0.0, rx=78.0, ry=62.0)


def n2(x, y):
    return (
        sin(x * 0.071 + y * 0.043) * cos(y * 0.053 - x * 0.029)
        + 0.55 * sin(x * 0.131 - y * 0.117)
        + 0.28 * cos(x * 0.27 + y * 0.19)
    )


def gauss(x, y, cx, cy, rx, ry):
    return max(0.0, 1.0 - hypot((x - cx) / rx, (y - cy) / ry)) ** 1.35


def island_radius(x, y):
    dx = (x - ISLAND["cx"]) / ISLAND["rx"]
    dy = (y - ISLAND["cy"]) / ISLAND["ry"]
    radius = hypot(dx, dy)
    angle = atan2(dy, dx)
    edge = 1.0
    edge += 0.12 * sin(angle * 3.0 + 0.55)
    edge += 0.08 * cos(angle * 5.0 - 0.80)
    edge += 0.05 * sin(angle * 7.0 + 1.20)
    edge += 0.18 * max(0.0, cos(angle + 2.20)) ** 1.45
    edge += 0.14 * max(0.0, sin(angle - 0.15)) ** 1.5
    edge += 0.10 * max(0.0, cos(angle - 0.40)) ** 1.6
    edge -= 0.18 * max(0.0, -sin(angle + 0.25)) ** 1.2
    edge -= 0.14 * max(0.0, -cos(angle - 0.55)) ** 1.25
    edge -= 0.11 * max(0.0, sin(angle + 1.10)) ** 1.35
    edge = max(0.76, min(1.30, edge))
    return radius / edge


def island_height(x, y):
    t = island_radius(x, y)
    if t >= 1.0:
        return None
    inland = 1.0 - t
    angle = atan2(y - ISLAND["cy"], x - ISLAND["cx"])
    beach_width = 0.12 + 0.08 * (0.5 + 0.5 * sin(angle * 3.0 + 0.3))
    beach_width += 0.07 * max(0.0, -sin(angle + 0.25))
    beach = min(1.0, inland / max(0.07, beach_width))
    rise = inland ** 0.55
    height = -80.0 + 170.0 * beach + 860.0 * rise

    ridge = gauss(x, y, -18.0, 12.0, 30.0, 14.0) + 0.78 * gauss(x, y, 20.0, 18.0, 20.0, 12.0)
    height += 1320.0 * ridge
    height += 320.0 * abs(sin((x + 4.0) * 0.062) * cos((y - 2.0) * 0.054)) * inland
    height += 180.0 * n2(x * 0.48, y * 0.48) * inland
    height += 90.0 * n2(x * 1.25, y * 1.25) * inland

    clearing = gauss(x, y, 8.0, -12.0, 15.0, 11.0)
    height -= 280.0 * clearing * inland
    hollow = gauss(x, y, -8.0, -22.0, 12.0, 9.0)
    height -= 160.0 * hollow * inland

    north = max(0.0, sin(angle + 0.05))
    west = max(0.0, -cos(angle - 0.25))
    buttress = max(0.0, cos(angle * 5.0 + 0.4)) ** 1.5
    gully = max(0.0, sin(angle * 4.0 - 0.5)) ** 1.35
    if t > 0.34:
        cliff_t = ((t - 0.34) / 0.66) ** 0.38
        height += north * 1040.0 * cliff_t
        height += west * 780.0 * cliff_t
        height += (north + west) * buttress * 520.0 * cliff_t
        height -= (north + 0.55 * west) * gully * 340.0 * cliff_t
    if 0.46 < t < 0.84:
        height += 220.0 * sin(angle * 6.0) * (north + 0.4 * west)

    spur = gauss(x, y, -58.0, 18.0, 12.0, 9.0) + gauss(x, y, 22.0, 48.0, 11.0, 8.0)
    height += 420.0 * spur

    if t > 0.84 and north < 0.38 and west < 0.40:
        shore = 42.0 + 64.0 * (1.0 - t) / 0.16
        height = min(height, shore + 24.0 * n2(x, y))
    if t > 0.70 and (north > 0.38 or west > 0.44):
        face = ((t - 0.70) / 0.30) ** 0.55
        height = max(height, 220.0 + 520.0 * max(north, west) * (1.0 - face) + 80.0 * face)
        if t > 0.92:
            height = min(height, 180.0 + 90.0 * (1.0 - t) / 0.08)
    return height


def height_cm(x_m, y_m):
    land = island_height(x_m, y_m)
    if land is not None:
        return land
    t = island_radius(x_m, y_m)
    noise = n2(x_m, y_m)
    if t < 1.18:
        depth = 110.0 + 90.0 * (t - 1.0) / 0.18 + 25.0 * noise
        return -max(70.0, depth)
    if t < 1.85:
        u = (t - 1.18) / 0.67
        u = u * u * (3.0 - 2.0 * u)
        shallow = 220.0 + 40.0 * noise
        deep = 900.0 + 500.0 * u
        return -(shallow + (deep - shallow) * u)
    extra = min(1.0, (t - 1.85) / 1.2)
    return -(1450.0 + 700.0 * extra + 40.0 * noise)


def ground_z(x, y):
    return height_cm(x, y) / 100.0
