"""Offline v0.7Terrain beach and inlet investigation. Does not launch Unreal."""
from collections import deque
from math import cos, pi, radians, sin, sqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import terrain_lab as terrain

WAVES = [
    (19.0, 10.8, 2.75, 14.0, 0.0),
    (10.5, 7.4, 2.23, -18.0, 73.0),
    (5.5, 5.4, 1.86, 64.0, 157.0),
    (2.5, 3.6, 1.51, -54.0, 241.0),
]
RATIO_REQUEST = 1.30
TIMES = (0.00, 0.50, 1.00, 1.50, 2.00, 2.50)
WASH_REACH_CM = 28.0
IRREGULARITY = 0.46
GENTLE_SLOPE = 0.22
STEEP_SLOPE = 0.70


def published():
    packed = []
    omega = []
    total = 0.0
    steepness = 0.0
    for amp, wavelength, period, direction, phase in WAVES:
        k = 2.0 * pi / (100.0 * max(1.0, wavelength))
        d = radians(direction)
        w = 2.0 * pi / max(0.2, period)
        packed.append([k * cos(d), k * sin(d), max(amp, 0.0), radians(phase)])
        omega.append(w)
        total += max(amp, 0.0)
        steepness += max(amp, 0.0) * k
    scale = min(1.0, 55.0 / max(0.001, total))
    limit = min(55.0 / max(0.001, total * scale), 0.4 / max(0.0001, steepness * scale))
    ratio = max(0.0, min(RATIO_REQUEST, min(3.0, limit)))
    for item in packed:
        item[2] *= scale
    return packed, omega, ratio, scale


PACKED, OMEGA, RATIO, SCALE = published()


def gerstner(u, v, seconds):
    height = 0.0
    dx = dy = 0.0
    dzx = dzy = 0.0
    speed = 0.0
    xx = yy = 1.0
    xy = 0.0
    drift_x = drift_y = 0.0
    for (kx, ky, amp, phase0), w in zip(PACKED, OMEGA):
        theta = kx * u + ky * v + phase0 - w * seconds
        s = sin(theta)
        c = cos(theta)
        height += amp * s
        dz = amp * c
        dzx += kx * dz
        dzy += ky * dz
        speed -= w * dz
        if RATIO > 0.0:
            b = RATIO * amp / sqrt(max(kx * kx + ky * ky, 1e-20))
            dx += kx * b * c
            dy += ky * b * c
            drift_x += kx * b * w * s
            drift_y += ky * b * w * s
            xx -= b * s * kx * kx
            xy -= b * s * kx * ky
            yy -= b * s * ky * ky
    return {
        "height": height, "dx": dx, "dy": dy, "dzx": dzx, "dzy": dzy,
        "speed": speed, "xx": xx, "xy": xy, "yy": yy,
        "drift_x": drift_x, "drift_y": drift_y,
    }


def inverse_sample(x_cm, y_cm, seconds):
    u = x_cm
    v = y_cm
    solved = False
    sample = None
    for _ in range(6):
        sample = gerstner(u, v, seconds)
        rx = u + sample["dx"] - x_cm
        ry = v + sample["dy"] - y_cm
        if rx * rx + ry * ry <= 1e-8:
            det = max(sample["xx"] * sample["yy"] - sample["xy"] * sample["xy"], 1e-8)
            gx = (sample["yy"] * sample["dzx"] - sample["xy"] * sample["dzy"]) / det
            gy = (sample["xx"] * sample["dzy"] - sample["xy"] * sample["dzx"]) / det
            speed = sample["speed"] - (gx * sample["drift_x"] + gy * sample["drift_y"])
            solved = True
            return {
                "height": sample["height"], "speed": speed, "gx": gx, "gy": gy,
                "solved": True, "rest_u": u, "rest_v": v,
            }
        det = max(sample["xx"] * sample["yy"] - sample["xy"] * sample["xy"], 1e-8)
        u -= (sample["yy"] * rx - sample["xy"] * ry) / det
        v -= (sample["xx"] * ry - sample["xy"] * rx) / det
    sample = gerstner(u, v, seconds)
    return {
        "height": sample["height"], "speed": sample["speed"],
        "gx": sample["dzx"], "gy": sample["dzy"],
        "solved": solved, "rest_u": u, "rest_v": v,
    }


def rest_height(x_cm, y_cm, seconds):
    return gerstner(x_cm, y_cm, seconds)["height"]


def smoothstep(edge0, edge1, value):
    if edge1 == edge0:
        return 0.0 if value < edge0 else 1.0
    t = max(0.0, min(1.0, (value - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def contact_wash(x_m, y_m, seconds):
    sample = inverse_sample(x_m * 100.0, y_m * 100.0, seconds)
    terrain_z = terrain.height(x_m, y_m) * 100.0
    depth = sample["height"] - terrain_z
    mag, normal = terrain.slope(x_m, y_m)
    slope = sqrt(normal[0] * normal[0] + normal[1] * normal[1]) / max(normal[2], 0.08)
    gentle = 1.0 - smoothstep(GENTLE_SLOPE, STEEP_SLOPE, slope)
    px = x_m
    py = y_m
    noise = 0.58 * sin(px * 2.15 + py * 1.37) + 0.42 * sin(px * 5.11 - py * 3.62 + PACKED[0][3] - OMEGA[0] * seconds)
    noise_b = 0.55 * sin(px * 1.21 - py * 1.83) + 0.45 * sin(px * 3.07 + py * 2.44)
    jagged = IRREGULARITY * (0.62 * noise + 0.38 * noise_b)
    advancing = max(0.0, min(1.0, sample["speed"] / 18.0))
    reach = max(WASH_REACH_CM, 4.0) * (1.0 + 0.22 * advancing) + 5.5 * jagged
    inland = smoothstep(-(reach + 8.0), -(0.18 * reach), depth)
    seaward = 1.0 - smoothstep(2.0, 10.0 + 4.0 * jagged, depth)
    wash = inland * seaward * gentle
    return {
        "depth": depth, "wash": wash, "gentle": gentle, "slope": slope,
        "solved": sample["solved"], "speed": sample["speed"],
        "water_z": sample["height"], "terrain_z": terrain_z, "reach": reach,
        "rest_z": rest_height(x_m * 100.0, y_m * 100.0, seconds),
    }


def first_crossing(values, xs, target=0.0):
    hits = []
    for i in range(1, len(values)):
        a = values[i - 1] - target
        b = values[i] - target
        if a == 0.0:
            hits.append(xs[i - 1])
        elif a * b < 0.0:
            t = a / (a - b)
            hits.append(xs[i - 1] + t * (xs[i] - xs[i - 1]))
    if values[-1] == target:
        hits.append(xs[-1])
    return hits


def components(mask):
    h = len(mask)
    w = len(mask[0]) if h else 0
    seen = [[False] * w for _ in range(h)]
    sizes = []
    for j in range(h):
        for i in range(w):
            if not mask[j][i] or seen[j][i]:
                continue
            q = deque([(i, j)])
            seen[j][i] = True
            count = 0
            while q:
                x, y = q.popleft()
                count += 1
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            sizes.append(count)
    sizes.sort(reverse=True)
    return sizes


def beach_report():
    print("Published scale", round(SCALE, 4), "ratio", round(RATIO, 4))
    print()
    print("Beach transect y=-28. Inland is +X. Distances in metres.")
    print("t, waterline_x, wash_inland_x, wash_inland_m, rest_waterline_x, rest_minus_inverse_m, unsolved")
    xs = [i * 0.05 for i in range(-240, 41)]
    for seconds in TIMES:
        depths = []
        washes = []
        rest_depths = []
        unsolved = 0
        for x in xs:
            sample = contact_wash(x, -28.0, seconds)
            depths.append(sample["depth"])
            washes.append(sample["wash"])
            rest_depths.append(sample["rest_z"] - sample["terrain_z"])
            unsolved += 0 if sample["solved"] else 1
        waterline = first_crossing(depths, xs, 0.0)
        rest_line = first_crossing(rest_depths, xs, 0.0)
        wash_xs = [x for x, wash in zip(xs, washes) if wash > 0.15]
        inland = max(wash_xs) if wash_xs else None
        wl = waterline[0] if waterline else None
        rest = rest_line[0] if rest_line else None
        inland_m = (inland - wl) if inland is not None and wl is not None else None
        rest_delta = (rest - wl) if rest is not None and wl is not None else None
        print(
            f"{seconds:.2f}, {wl}, {inland}, {None if inland_m is None else round(inland_m, 3)}, "
            f"{rest}, {None if rest_delta is None else round(rest_delta, 3)}, {unsolved}, "
            f"contours={len(waterline)}"
        )
    print()
    print("Beach grid wash vs DepthNow=0, 25 cm cells, x=-16..2, y=-36..-20")
    xs = [i * 0.25 for i in range(-64, 9)]
    ys = [j * 0.25 for j in range(-144, -79)]
    for seconds in TIMES:
        wash_mask = []
        wet_mask = []
        dry_inside_wash = 0
        wash_cells = 0
        unsolved = 0
        max_inland = -999.0
        waterline_x = []
        for y in ys:
            wash_row = []
            wet_row = []
            line = None
            prev = None
            for x in xs:
                sample = contact_wash(x, y, seconds)
                wash_on = sample["wash"] > 0.15
                wet_on = sample["depth"] > 0.0
                wash_row.append(wash_on)
                wet_row.append(wet_on)
                wash_cells += int(wash_on)
                dry_inside_wash += int(wash_on and sample["depth"] < 0.0)
                unsolved += 0 if sample["solved"] else 1
                if wash_on:
                    max_inland = max(max_inland, x)
                if prev is not None and prev["depth"] < 0.0 <= sample["depth"]:
                    line = x
                elif prev is not None and prev["depth"] > 0.0 >= sample["depth"] and line is None:
                    line = x
                prev = sample
            if line is not None:
                waterline_x.append(line)
            wash_mask.append(wash_row)
            wet_mask.append(wet_row)
        wash_cc = components(wash_mask)
        wet_cc = components(wet_mask)
        mean_line = sum(waterline_x) / len(waterline_x) if waterline_x else None
        print(
            f"t={seconds:.2f} wash_cells={wash_cells} dry_wash_cells={dry_inside_wash} "
            f"wash_components={len(wash_cc)} largest={wash_cc[:4]} "
            f"wet_components={len(wet_cc)} largest_wet={wet_cc[:4]} "
            f"mean_waterline_x={None if mean_line is None else round(mean_line, 2)} "
            f"max_wash_x={round(max_inland, 2)} unsolved={unsolved}"
        )


def inlet_report():
    print()
    print("Inlet centreline y=0.15. Floor, banks, water height.")
    print("x, terrain_z, bank_z_left, bank_z_right")
    for x in (-16.0, -12.4, -8.0, -4.0, 0.0, 4.0, 8.0, 10.2, 12.4):
        half = terrain.inlet_half_width(x) if -16.5 <= x <= 10.2 else 0.0
        print(
            f"{x:.1f}, {terrain.height(x, 0.15):.3f}, "
            f"{terrain.height(x, 0.15 - half - 1.4):.3f}, "
            f"{terrain.height(x, 0.15 + half + 1.4):.3f}"
        )
    print()
    print("Inlet water vs floor/banks over time. Depths in cm.")
    print("t, min_centre_depth, max_centre_depth, min_bank_clearance, dry_bank_samples, unsolved")
    xs = [i * 0.25 for i in range(-64, 49)]
    for seconds in TIMES:
        centre_depths = []
        bank_clear = []
        dry_banks = 0
        unsolved = 0
        for x in xs:
            sample = inverse_sample(x * 100.0, 15.0, seconds)
            unsolved += 0 if sample["solved"] else 1
            floor = terrain.height(x, 0.15) * 100.0
            centre_depths.append(sample["height"] - floor)
            half = terrain.inlet_half_width(x) if -16.5 <= x <= 10.2 else 1.85
            for sign in (-1.0, 1.0):
                y = 0.15 + sign * (half + 0.05)
                bank = inverse_sample(x * 100.0, y * 100.0, seconds)
                bank_z = terrain.height(x, y) * 100.0
                clearance = bank_z - bank["height"]
                bank_clear.append(clearance)
                if clearance > 0.0:
                    dry_banks += 1
        print(
            f"{seconds:.2f}, {min(centre_depths):.1f}, {max(centre_depths):.1f}, "
            f"{min(bank_clear):.1f}, {dry_banks}, {unsolved}"
        )
    print()
    print("Lake mouth and basin.")
    for name, x, y in (("lake mouth", 10.4, 0.2), ("lake centre", 16.2, 0.4), ("inlet mouth", -12.4, 0.2)):
        z = terrain.height(x, y)
        print(f"{name}: terrainZ={z:.3f} slope={terrain.slope(x, y)[0]:.3f}")
    print()
    print("Raised threshold search: max terrain along inlet centreline and lake mouth.")
    max_z = -999.0
    max_at = None
    x = -16.5
    while x <= 12.6:
        z = terrain.height(x, 0.15)
        if z > max_z:
            max_z = z
            max_at = x
        x += 0.05
    print(f"highest inlet/lake-mouth centreline z={max_z:.3f} at x={max_at:.2f}")
    print("A crest above mean water would be needed for overtopping. This map has none.")


def contour_report():
    print()
    print("DepthNow=0 contour count on beach transects.")
    xs = [i * 0.05 for i in range(-240, 41)]
    for seconds in TIMES:
        counts = []
        for y in (-34.0, -30.0, -28.0, -26.0, -22.0):
            depths = [contact_wash(x, y, seconds)["depth"] for x in xs]
            counts.append(len(first_crossing(depths, xs, 0.0)))
        print(f"t={seconds:.2f} crossings_per_transect={counts}")


def main():
    print("v0.7Terrain beach and inlet investigation")
    print("Contact wash uses DepthNow in centimetres, not a distance field.")
    print("WashReachCm=28 on slope 0.09 is about 3.1 m inland before jagged/advance terms.")
    print()
    beach_report()
    contour_report()
    inlet_report()


if __name__ == "__main__":
    main()
