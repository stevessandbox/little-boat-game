"""Authored Sheltered Isle height field. No Unreal imports."""
from math import atan2, cos, hypot, pi, sin

LANDSCAPE_COMPONENTS = 5
LANDSCAPE_SECTIONS = 2
LANDSCAPE_QUADS = 63
LANDSCAPE_SCALE = 100.0
LANDSCAPE_RES = LANDSCAPE_COMPONENTS * LANDSCAPE_SECTIONS * LANDSCAPE_QUADS + 1
LANDSCAPE_HALF_CM = (LANDSCAPE_RES - 1) * LANDSCAPE_SCALE * 0.5

ISLAND = dict(cx=0.0, cy=2.0, rx=108.0, ry=90.0)
BEACH_ANGLE = -pi * 0.5
BEACH_HALF = 0.62

TIDE_POOLS = (
    dict(cx=122.0, cy=24.0, rx=12.4, ry=9.2, depth=-96.0, ox=0.97, oy=0.22),
    dict(cx=-92.0, cy=12.0, rx=12.0, ry=9.0, depth=-92.0, ox=-0.98, oy=0.16),
    dict(cx=8.0, cy=88.0, rx=11.6, ry=8.8, depth=-90.0, ox=0.08, oy=1.00),
    dict(cx=-28.0, cy=76.0, rx=11.0, ry=8.4, depth=-86.0, ox=-0.34, oy=0.94),
    dict(cx=74.0, cy=-32.0, rx=10.6, ry=8.0, depth=-84.0, ox=0.90, oy=-0.42),
)


def n2(x, y):
    return (
        sin(x * 0.061 + y * 0.047) * cos(y * 0.049 - x * 0.033)
        + 0.52 * sin(x * 0.127 - y * 0.109)
        + 0.26 * cos(x * 0.241 + y * 0.173)
        + 0.14 * sin(x * 0.41 - y * 0.37)
    )


def gauss(x, y, cx, cy, rx, ry):
    return max(0.0, 1.0 - hypot((x - cx) / rx, (y - cy) / ry)) ** 1.28


def angle_delta(angle, target):
    delta = (angle - target + pi) % (2.0 * pi) - pi
    return abs(delta)


def beach_weight(angle):
    delta = angle_delta(angle, BEACH_ANGLE)
    if delta >= BEACH_HALF:
        return 0.0
    u = 1.0 - delta / BEACH_HALF
    return u * u * (3.0 - 2.0 * u)


def island_radius(x, y):
    dx = (x - ISLAND["cx"]) / ISLAND["rx"]
    dy = (y - ISLAND["cy"]) / ISLAND["ry"]
    radius = hypot(dx, dy)
    angle = atan2(dy, dx)
    edge = 1.0
    edge += 0.12 * sin(angle * 3.0 + 0.42)
    edge += 0.08 * cos(angle * 5.0 - 0.70)
    edge += 0.05 * sin(angle * 8.0 + 1.10)
    edge += 0.10 * max(0.0, cos(angle - 0.20)) ** 1.4
    edge += 0.09 * max(0.0, sin(angle + 0.55)) ** 1.5
    edge += 0.07 * max(0.0, -cos(angle + 0.85)) ** 1.55
    edge -= 0.08 * max(0.0, cos(angle + 1.35)) ** 1.3
    edge -= 0.06 * max(0.0, sin(angle - 1.05)) ** 1.35
    beach = beach_weight(angle)
    edge -= 0.16 * beach
    edge = max(0.76, min(1.30, edge))
    return radius / edge


def pool_channel(x, y, pool):
    dx = x - pool["cx"]
    dy = y - pool["cy"]
    along = dx * pool["ox"] + dy * pool["oy"]
    across = abs(-dx * pool["oy"] + dy * pool["ox"])
    if along < -2.0 or along > 34.0:
        return 0.0
    width = 8.2 + 2.6 * max(0.0, along) / 34.0
    if across > width:
        return 0.0
    return (1.0 - across / width) * max(0.0, 1.0 - abs(along - 14.0) / 24.0)


def island_height(x, y):
    t = island_radius(x, y)
    if t >= 1.0:
        best = 0.0
        chosen = None
        for pool in TIDE_POOLS:
            channel = pool_channel(x, y, pool)
            if channel > best:
                best = channel
                chosen = pool
        if chosen is not None and best > 0.06 and t < 1.36:
            return chosen["depth"] * 0.70 * best - 22.0
        return None
    inland = 1.0 - t
    angle = atan2(y - ISLAND["cy"], x - ISLAND["cx"])
    beach = beach_weight(angle)
    volcanic = 1.0 - beach

    rise = inland ** 0.52
    height = -8.0 + 210.0 * min(1.0, inland / 0.07) + 760.0 * rise

    ridge = (
        gauss(x, y, -22.0, 16.0, 28.0, 15.0)
        + 0.86 * gauss(x, y, 24.0, 20.0, 20.0, 12.0)
        + 0.64 * gauss(x, y, 4.0, 34.0, 17.0, 11.0)
        + 0.48 * gauss(x, y, -8.0, -4.0, 15.0, 10.0)
        + 0.36 * gauss(x, y, 32.0, -8.0, 14.0, 9.0)
        + 0.30 * gauss(x, y, -36.0, 10.0, 13.0, 9.0)
    )
    height += 1080.0 * ridge
    height += 210.0 * abs(sin((x + 6.0) * 0.048) * cos((y - 4.0) * 0.042)) * inland
    height += 140.0 * n2(x * 0.46, y * 0.46) * inland
    height += 70.0 * n2(x * 1.20, y * 1.20) * inland

    clearing = gauss(x, y, 8.0, 4.0, 13.0, 10.0)
    hollow = gauss(x, y, -12.0, 6.0, 11.0, 8.5)
    height -= 160.0 * clearing * inland
    height -= 110.0 * hollow * inland

    if beach > 0.04:
        crescent = beach ** 1.18
        inner = 0.54 - 0.06 * crescent
        if t > inner:
            u = min(1.0, max(0.0, (t - inner) / max(0.08, 1.04 - inner)))
            sand = 210.0 * (1.0 - u) ** 1.12 + 6.0
            sand += 10.0 * n2(x * 0.85, y * 0.85)
            sand -= 22.0 * (1.0 - crescent) * u
            height = height * (1.0 - crescent) + sand * crescent
        else:
            blend = crescent * 0.34
            height = height * (1.0 - blend) + (250.0 + 70.0 * inland) * blend

    if volcanic > 0.18 and t > 0.80:
        shore = ((t - 0.80) / 0.20) ** 0.78
        height += volcanic * 55.0 * shore
        height += volcanic * 110.0 * max(0.0, sin(angle * 5.0 + 0.4)) * shore
        height -= volcanic * 35.0 * shore

    for pool in TIDE_POOLS:
        bowl = gauss(x, y, pool["cx"], pool["cy"], pool["rx"], pool["ry"])
        channel = pool_channel(x, y, pool)
        if bowl > 0.0:
            rim = gauss(x, y, pool["cx"], pool["cy"], pool["rx"] * 1.38, pool["ry"] * 1.38)
            height += 28.0 * max(0.0, rim - bowl)
            height = height * (1.0 - bowl) + pool["depth"] * bowl
        if channel > 0.0:
            carved = pool["depth"] * 0.78
            height = min(height, height * (1.0 - channel) + carved * channel)
            if channel > 0.28:
                height = min(height, carved)

    return height


def height_cm(x_m, y_m):
    land = island_height(x_m, y_m)
    angle = atan2(y_m - ISLAND["cy"], x_m - ISLAND["cx"])
    beach = beach_weight(angle)
    t = island_radius(x_m, y_m)
    noise = n2(x_m, y_m)
    if land is not None:
        return land
    if beach > 0.18 and t < 1.38:
        u = (t - 1.0) / 0.38
        depth = 36.0 + 78.0 * u + 10.0 * noise
        return -max(24.0, depth)
    if t < 1.14:
        depth = 120.0 + 130.0 * (t - 1.0) / 0.14 + 24.0 * noise
        return -max(80.0, depth)
    if t < 1.80:
        u = (t - 1.14) / 0.66
        u = u * u * (3.0 - 2.0 * u)
        shallow = 240.0 + 36.0 * noise
        deep = 980.0 + 520.0 * u
        return -(shallow + (deep - shallow) * u)
    extra = min(1.0, (t - 1.80) / 1.15)
    return -(1500.0 + 720.0 * extra + 40.0 * noise)


def ground_z(x, y):
    return height_cm(x, y) / 100.0


def shore_point(angle, target_h=20.0):
    last_land = 40.0
    radius = 40.0
    while radius <= 175.0:
        x = ISLAND["cx"] + radius * cos(angle)
        y = ISLAND["cy"] + radius * sin(angle)
        if height_cm(x, y) > target_h:
            last_land = radius
        elif last_land > 40.0:
            break
        radius += 1.0
    lo, hi = last_land, min(175.0, last_land + 2.0)
    for _ in range(16):
        mid = 0.5 * (lo + hi)
        x = ISLAND["cx"] + mid * cos(angle)
        y = ISLAND["cy"] + mid * sin(angle)
        if height_cm(x, y) > target_h:
            lo = mid
        else:
            hi = mid
    radius = lo
    return (
        ISLAND["cx"] + radius * cos(angle),
        ISLAND["cy"] + radius * sin(angle),
        radius,
    )
