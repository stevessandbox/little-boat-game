"""Authored Prototype 02 height field. No Unreal imports."""
from math import atan2, cos, hypot, pi, sin

LANDSCAPE_COMPONENTS = 8
LANDSCAPE_SECTIONS = 2
LANDSCAPE_QUADS = 63
LANDSCAPE_SCALE = 100.0
LANDSCAPE_RES = LANDSCAPE_COMPONENTS * LANDSCAPE_SECTIONS * LANDSCAPE_QUADS + 1
LANDSCAPE_HALF_CM = (LANDSCAPE_RES - 1) * LANDSCAPE_SCALE * 0.5

# Same island centres and general sizes as Prototype 01.
MAIN = dict(cx=-28.0, cy=8.0, rx=86.0, ry=62.0, peak=38.0)
ISLE_A = dict(cx=118.0, cy=74.0, rx=32.0, ry=26.0, peak=26.0)
ISLE_B = dict(cx=92.0, cy=-102.0, rx=52.0, ry=32.0, peak=12.5)


def n2(x, y):
    return (
        sin(x * 0.071 + y * 0.043) * cos(y * 0.053 - x * 0.029)
        + 0.55 * sin(x * 0.131 - y * 0.117)
        + 0.28 * cos(x * 0.27 + y * 0.19)
    )


def gauss(x, y, cx, cy, rx, ry):
    return max(0.0, 1.0 - hypot((x - cx) / rx, (y - cy) / ry)) ** 1.35


def main_radius(x, y):
    dx = (x - MAIN["cx"]) / MAIN["rx"]
    dy = (y - MAIN["cy"]) / MAIN["ry"]
    radius = hypot(dx, dy)
    angle = atan2(dy, dx)
    edge = 1.0
    edge += 0.08 * sin(angle * 3.0 + 0.55)
    edge += 0.05 * cos(angle * 5.0 - 0.85)
    edge += 0.035 * sin(angle * 7.0 + 1.10)
    edge += 0.02 * cos(angle * 9.0 - 0.30)
    # Local headlands and recessed coves, clamped so the south harbour shore remains.
    edge += 0.13 * max(0.0, sin(angle + 0.10)) ** 1.6
    edge += 0.11 * max(0.0, cos(angle + 2.35)) ** 1.5
    edge += 0.09 * max(0.0, cos(angle - 0.15)) ** 1.7
    edge -= 0.11 * max(0.0, -sin(angle - 0.18)) ** 1.35
    edge -= 0.09 * max(0.0, -cos(angle + 0.22)) ** 1.45
    edge -= 0.07 * max(0.0, cos(angle - 0.70)) ** 1.55
    edge = max(0.84, min(1.22, edge))
    return radius / edge


def isle_a_radius(x, y):
    dx = (x - ISLE_A["cx"]) / ISLE_A["rx"]
    dy = (y - ISLE_A["cy"]) / ISLE_A["ry"]
    radius = hypot(dx, dy)
    angle = atan2(dy, dx)
    edge = 1.0
    edge += 0.22 * sin(angle * 3.0 + 2.15)
    edge += 0.14 * cos(angle * 5.0 - 1.4)
    edge += 0.09 * sin(angle * 8.0 + 0.6)
    edge += 0.05 * cos(angle * 11.0)
    edge -= 0.10 * max(0.0, cos(angle - 1.1)) ** 1.4
    return radius / max(0.62, edge)


def isle_b_radius(x, y):
    dx = (x - ISLE_B["cx"]) / ISLE_B["rx"]
    dy = (y - ISLE_B["cy"]) / ISLE_B["ry"]
    radius = hypot(dx, dy)
    angle = atan2(dy, dx)
    edge = 1.0
    edge += 0.18 * sin(angle * 2.0 + 2.95)
    edge += 0.10 * cos(angle * 4.0 - 0.7)
    edge += 0.06 * sin(angle * 6.0 + 1.4)
    # Crescent bite on the inner/north side.
    bite = max(0.0, sin(angle + 0.35))
    edge -= 0.16 * bite ** 1.35
    return radius / max(0.64, edge)


def main_height(x, y):
    t = main_radius(x, y)
    if t >= 1.0:
        return None
    inland = 1.0 - t
    angle = atan2(y - MAIN["cy"], x - MAIN["cx"])
    beach_width = 0.14 + 0.10 * (0.5 + 0.5 * sin(angle * 3.0 + 0.4))
    beach_width += 0.08 * max(0.0, -sin(angle - 0.22))
    beach = min(1.0, inland / max(0.08, beach_width))
    rise = inland ** 0.58
    height = -80.0 + 210.0 * beach + 1680.0 * rise

    peak_w = gauss(x, y, -46.0, 18.0, 28.0, 20.0)
    peak_e = gauss(x, y, -6.0, 26.0, 22.0, 18.0)
    saddle = gauss(x, y, -26.0, 16.0, 16.0, 12.0)
    ridge = abs(sin((x + 28.0) * 0.048 + 0.4) * cos((y - 8.0) * 0.041 - 0.7))
    height += 1680.0 * peak_w + 1320.0 * peak_e + 460.0 * ridge * inland
    height -= 340.0 * saddle * inland
    height += 180.0 * n2(x * 0.38, y * 0.38) * inland
    height += 90.0 * n2(x * 1.05, y * 1.05) * inland

    # Northern sculpted cliff mass, broken by buttresses and gullies.
    north = max(0.0, sin(angle + 0.08))
    west_cliff = max(0.0, -cos(angle - 0.35))
    east_cliff = max(0.0, cos(angle - 0.20))
    buttress = max(0.0, cos(angle * 5.0 + 0.35)) ** 1.7
    gully = max(0.0, sin(angle * 4.0 - 0.55)) ** 1.5
    notch = 0.55 + 0.45 * sin(angle * 6.0 + 0.7) * cos(angle * 3.0)
    if t > 0.36:
        cliff_t = ((t - 0.36) / 0.64) ** 0.42
        height += north * (980.0 + 280.0 * notch) * cliff_t
        height += west_cliff * 720.0 * cliff_t
        height += east_cliff * 380.0 * cliff_t
        height += (north + west_cliff) * buttress * 680.0 * cliff_t
        height -= (north + 0.6 * west_cliff) * gully * 520.0 * cliff_t
    if 0.52 < t < 0.80:
        height += 260.0 * sin(angle * 6.0 + 0.4) * (north + 0.5 * west_cliff)
        height += 140.0 * n2(x * 1.4, y * 1.4) * (north + west_cliff)

    # Coastal rock spurs and uneven ridgeline.
    spur_a = gauss(x, y, -78.0, 22.0, 12.0, 9.0)
    spur_b = gauss(x, y, 18.0, 42.0, 11.0, 8.0)
    spur_c = gauss(x, y, -58.0, -28.0, 10.0, 8.0)
    spur_d = gauss(x, y, -92.0, 6.0, 9.0, 8.0)
    height += 560.0 * spur_a + 500.0 * spur_b + 300.0 * spur_c + 420.0 * spur_d

    # Keep beaches readable without flattening the whole rim into one contour.
    if t > 0.86 and north < 0.35 and west_cliff < 0.40 and east_cliff < 0.45:
        shore = 55.0 + 90.0 * (1.0 - t) / 0.14
        height = min(height, shore + 40.0 * n2(x, y))
    if t > 0.74 and (north > 0.40 or west_cliff > 0.45):
        height = max(height, 160.0 + 380.0 * max(north, west_cliff) * (t - 0.74) / 0.26)

    harbour = hypot((x - 20.0) / 22.0, (y + 22.0) / 16.0)
    if harbour < 1.0:
        terrace = 90.0 + 50.0 * harbour
        height = height * harbour + terrace * (1.0 - harbour)
    return height


def isle_a_height(x, y):
    t = isle_a_radius(x, y)
    if t >= 1.0:
        return None
    inland = 1.0 - t
    angle = atan2(y - ISLE_A["cy"], x - ISLE_A["cx"])
    beach = min(1.0, inland / 0.14)
    height = -70.0 + 140.0 * beach + 1580.0 * (inland ** 0.50)
    height += 420.0 * abs(sin(angle * 4.0 + 0.8)) * inland
    height += 260.0 * gauss(x, y, 122.0, 78.0, 12.0, 10.0)
    height += 160.0 * n2(x * 0.7, y * 0.7) * inland
    buttress = max(0.0, cos(angle * 5.0 + 0.4)) ** 1.6
    gully = max(0.0, sin(angle * 3.0 - 0.7)) ** 1.4
    if t > 0.48:
        cliff_t = ((t - 0.48) / 0.52) ** 0.50
        height += (260.0 + 620.0 * buttress) * cliff_t
        height -= 320.0 * gully * cliff_t
    if t > 0.86:
        height = min(height, 70.0 + 180.0 * (1.0 - t) / 0.14)
    return height


def isle_b_height(x, y):
    t = isle_b_radius(x, y)
    if t >= 1.0:
        return None
    inland = 1.0 - t
    angle = atan2(y - ISLE_B["cy"], x - ISLE_B["cx"])
    beach = min(1.0, inland / 0.30)
    height = -60.0 + 150.0 * beach + 780.0 * (inland ** 0.78)
    height += 160.0 * gauss(x, y, 86.0, -98.0, 18.0, 12.0)
    height += 70.0 * n2(x * 0.5, y * 0.5) * inland
    if t > 0.72 and sin(angle) > 0.2:
        height += 180.0 * ((t - 0.72) / 0.28)
    if t > 0.82:
        height = min(height, 50.0 + 80.0 * (1.0 - t) / 0.18)
    return height


def segment_distance(x, y, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    length2 = vx * vx + vy * vy
    t = 0.0 if length2 < 1e-6 else max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / length2))
    return hypot(x - (ax + vx * t), y - (ay + vy * t))


def shelf_field(x, y):
    # Identical Prototype 01 underwater shelf field.
    main = hypot((x - MAIN["cx"]) / 168.0, (y - MAIN["cy"]) / 148.0)
    a = hypot((x - ISLE_A["cx"]) / 92.0, (y - ISLE_A["cy"]) / 84.0)
    b = hypot((x - ISLE_B["cx"]) / 108.0, (y - ISLE_B["cy"]) / 90.0)
    link_a = segment_distance(x, y, MAIN["cx"], MAIN["cy"], ISLE_A["cx"], ISLE_A["cy"]) / 58.0
    link_b = segment_distance(x, y, MAIN["cx"], MAIN["cy"], ISLE_B["cx"], ISLE_B["cy"]) / 62.0
    field = min(main, a, b, link_a, link_b)
    field += 0.07 * n2(x * 0.35, y * 0.35)
    return field


def height_cm(x_m, y_m):
    land = None
    for fn in (main_height, isle_a_height, isle_b_height):
        value = fn(x_m, y_m)
        if value is not None:
            land = value if land is None else max(land, value)
    if land is not None:
        return land

    field = shelf_field(x_m, y_m)
    noise = n2(x_m, y_m)
    if field < 1.0:
        depth = 140.0 + 240.0 * field + 55.0 * noise
        depth += 45.0 * sin(x_m * 0.09) * cos(y_m * 0.08)
        depth += 30.0 * n2(x_m * 1.6, y_m * 1.6)
        if 0.38 < field < 0.68:
            depth -= 55.0
        return -max(80.0, depth)

    if field < 1.62:
        t = (field - 1.0) / 0.62
        t = t * t * (3.0 - 2.0 * t)
        shallow = 280.0 + 80.0 * noise
        deep = 3400.0 + 700.0 * t
        return -(shallow + (deep - shallow) * t)

    extra = min(1.0, (field - 1.62) / 1.4)
    return -(4100.0 + 900.0 * extra + 80.0 * noise)


def ground_z(x, y):
    return height_cm(x, y) / 100.0
