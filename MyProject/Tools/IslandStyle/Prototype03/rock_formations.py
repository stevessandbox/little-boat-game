"""Individually composed volcanic formations. Seaward side faces -Y in Blender."""
import math

from rock_carve import Formation, tunnel


def skirt(f, cx, cy, rx, ry, count, hmin, hmax, rmin, rmax, a0=0.0, a1=math.tau, lean=0.15):
    """Irregular buttresses and fallen blocks around a larger body."""
    rng = f.rng
    for i in range(count):
        a = a0 + (a1 - a0) * (i + rng.uniform(-0.1, 1.1)) / count
        r = rng.uniform(rmin * 0.85, rmax * 1.15)
        h = rng.uniform(hmin, hmax)
        ca, sa = math.cos(a), math.sin(a)
        k = rng.uniform(0.88, 1.05)
        ln = lean * rng.uniform(0.6, 1.8)
        f.add(cx + ca * rx * k, cy + sa * ry * k, h, r * rng.uniform(1.0, 1.7), r * rng.uniform(0.75, 1.1),
              yaw=a + math.pi / 2 + rng.uniform(-0.6, 0.6),
              tilt=(f.lean[0] + sa * ln, f.lean[1] - ca * ln),
              taper=rng.uniform(0.12, 0.38), crown=rng.uniform(0.35, 1.0))


def headland():
    """SM_CoastFormationA: a long descending headland that frames the beach."""
    f = Formation(11, 0.16, detail=1.2, warp=0.8, groove=0.5, cell=3.8, floor=-5)
    f.lean = (0.06, 0.2)
    f.strata = 0.3
    spine = [(13, 2, 13.0, 6.5, 6.0), (5.5, 0.5, 11.0, 6.0, 5.4), (-2, -1, 8.4, 5.2, 4.8),
             (-8.5, -2.5, 5.8, 4.4, 4.0), (-13.5, -3.8, 3.6, 3.4, 3.2), (-17.5, -5, 1.9, 2.4, 2.2)]
    for x, y, t, rx, ry in spine:
        f.add(x, y, t * 0.85, rx * 1.05, ry * 1.05, core=True, taper=0.2, crown=0.3, bevel=0.3)
        f.add(x, y, t, rx * 0.95, ry * 0.9, taper=0.10, crown=0.4)
    for x, y, t, rx, ry in [(11, -4.2, 8.0, 4.2, 2.8), (3.5, -4.8, 6.4, 3.0, 2.8), (-2.5, -5.6, 4.6, 3.6, 2.4),
                            (-8, -6.2, 3.6, 2.4, 2.2), (-12.5, -6.8, 2.0, 2.4, 1.8), (10, 7, 9.0, 4.0, 3.0),
                            (2.5, 5, 6.5, 3.4, 2.8), (-5, 2.8, 4.4, 3.0, 2.4), (18.5, -1.5, 8.5, 3.4, 3.6),
                            (18, 6, 10, 3.8, 3.4), (7, -8, 3.0, 2.6, 2.0), (0.5, -8.6, 1.8, 2.0, 1.6),
                            (15, -6.8, 4.2, 2.8, 2.4), (-5.5, -8.5, 1.4, 1.6, 1.4)]:
        f.add(x, y, t, rx * 1.2, ry * 1.05, taper=f.rng.uniform(0.15, 0.35), crown=f.rng.uniform(0.4, 1.0),
              tilt=(f.rng.uniform(0.0, 0.22) if y < 0 else -0.12, f.rng.uniform(0.05, 0.32)))
    f.block((12, 1.5, 13.0), (3.6, 3.2, 2.8), tilt=(0.1, 0.25), yaw=0.4, taper=0.25, crown=0.6)
    f.block((4.5, -3.8, 9.6), (3.4, 2.6, 1.6), tilt=(-0.12, 0.15), yaw=0.2, taper=0.0, crown=0.3)
    f.block((-8.5, -2.8, 6.0), (2.4, 2.0, 1.8), tilt=(0.1, 0.3), taper=0.3, crown=0.7)
    return f


def sea_stack():
    """SM_CoastFormationB: a tall, leaning split stack with buttresses."""
    f = Formation(23, 0.15, detail=1.2, warp=0.8, groove=0.55, cell=3.6, floor=-5)
    f.lean = (-0.06, -0.12)
    f.strata = 0.35
    f.add(0, 1, 8, 10, 7, core=True, taper=0.3, bevel=0.3)
    f.add(-1.5, 0.5, 19.0, 4.8, 4.4, taper=0.16, crown=0.7, sides=6)
    f.add(4.5, 1.0, 14.5, 4.0, 4.0, taper=0.14, crown=0.6)
    f.add(-7, 1.5, 11.0, 3.8, 3.8, taper=0.14, crown=0.5)
    f.add(0.5, 5.0, 12.5, 4.4, 3.4, taper=0.12)
    f.add(0.8, -4.0, 9.5, 3.6, 2.8, taper=0.15, crown=0.6)
    skirt(f, 0.5, 0.8, 8.5, 6.0, 7, 4.0, 8.5, 2.8, 3.8, lean=0.22)
    skirt(f, 0.5, 0.5, 11, 8.0, 6, 1.4, 3.4, 1.8, 2.8, lean=0.2)
    f.block((-3.2, -3.4, 12.5), (2.6, 2.2, 3.4), tilt=(0.12, -0.2), taper=0.2, crown=0.6)
    f.block((4.0, -2.4, 11.0), (2.4, 2.0, 2.8), tilt=(0.1, 0.1), taper=0.15)
    return f


def arch_a():
    """SM_ArchA: broad, high sea arch. Root at +X, free leg at -X."""
    f = Formation(31, 0.15, detail=1.2, warp=0.8, groove=0.4, cell=3.6, floor=-5)
    f.strata = 0.25
    f.blend = 0.3
    f.core_blend = 2.0
    n = 13
    for i in range(n):
        t = i / (n - 1)
        a = math.pi * (1 - t)
        x = math.cos(a) * 11.0
        z = 4.0 + math.sin(a) * 9.5 + 1.5 * t
        th = 3.0 + 1.0 * t
        f.block((x, 0, z), (3.4, 3.3 + 0.8 * t, th), tilt=(0, -(a - math.pi / 2)), taper=0.0, crown=0.2,
                bevel=0.35, core=True, sides=7)
    f.add(-11.5, 0, 7, 4.0, 4.0, core=True, bevel=0.3)
    f.add(12, 0.5, 10, 5, 4.6, core=True, bevel=0.3)
    f.add(18, 1, 8, 6, 4.6, core=True, bevel=0.3, taper=0.2)
    # outer fractured masses, deliberately uneven
    for x, y, z, hx, hy, hz, ty in [(-11.5, -0.5, 9.5, 3.4, 4.0, 4.2, 0.35), (-7, 0.6, 13.6, 4.2, 3.8, 2.8, -0.6),
                                    (-0.5, -0.6, 15.2, 4.6, 3.9, 2.6, -0.1), (6.5, 0.5, 15.0, 4.0, 4.2, 3.2, 0.35),
                                    (11.5, -0.3, 11.5, 3.8, 4.8, 4.5, -0.2), (-3.5, -2.2, 13.2, 2.6, 2.0, 2.2, -0.3),
                                    (3.5, 2.4, 14.0, 3.0, 2.0, 2.4, 0.2)]:
        f.block((x, y, z), (hx, hy, hz), tilt=(0.05, ty), yaw=f.rng.uniform(-0.2, 0.2), taper=0.08, crown=0.45,
                bevel=0.1)
    f.add(-13, -1, 8, 3.8, 4.2, tilt=(0, 0.15), taper=0.15)
    f.add(-16, 1, 4.5, 3.0, 3.4, tilt=(0, 0.25), taper=0.25)
    f.add(-12, -4.2, 3.6, 3.0, 2.2, taper=0.2)
    f.add(-11.5, 4.2, 5.0, 3.0, 2.2, taper=0.2)
    f.add(-19, -1.5, 2.0, 2.2, 2.0, taper=0.25)
    f.add(13.5, -1.5, 12, 4.4, 4.4, tilt=(0, -0.1), taper=0.12)
    f.add(18, 1.5, 11.5, 4.8, 4.8, taper=0.12, crown=0.5)
    f.add(23, 1.5, 7.5, 4.0, 4.6, taper=0.15)
    skirt(f, 17, 1, 7.5, 5.0, 8, 3.0, 7.5, 2.4, 3.4, -2.2, 2.2)
    skirt(f, 17, 1, 10.5, 8.0, 6, 1.4, 3.0, 1.6, 2.4, -2.4, 2.0)
    for x, y, z, hx, hz, ty in [(-9.5, -3.4, 7.5, 2.6, 3.4, 0.3), (9.8, -4.0, 8.0, 3.0, 4.0, -0.2),
                                (1.5, -3.2, 14.6, 3.4, 1.8, 0.15), (-5, 3.2, 13.0, 3.0, 2.2, -0.4),
                                (10, 4.0, 9.0, 3.0, 3.6, -0.2), (-10, 3.4, 8.5, 2.4, 3.0, 0.3)]:
        f.block((x, y, z), (hx, 1.8, hz), tilt=(0.1, ty), taper=0.1, crown=0.5, bevel=0.08)
    f.cuts.append(tunnel(0.0, 3.0, 7.6, 8.0, flare=0.18, skew=0.08, k=0.5, depth=4.5, rough=0.16, seed=3))
    return f


def arch_b():
    """SM_ArchB: low, wide, asymmetric bridge with a heavy shoulder. Root at +X."""
    f = Formation(47, 0.15, detail=1.2, warp=0.8, groove=0.45, cell=3.4, floor=-5)
    f.lean = (0.0, -0.16)
    f.strata = 0.4
    f.blend = 0.25
    f.core_blend = 1.8
    for i in range(8):
        t = i / 7
        f.block((-11 + 22 * t, 0, 7.5 + 4.5 * t), (3.6, 3.6 + t, 2.6 + 1.2 * t), tilt=(0, -0.2), taper=0,
                crown=0.2, bevel=0.35, core=True)
    f.add(-12.5, 0, 7, 4.8, 4.6, core=True, bevel=0.3)
    f.add(13, 0.5, 11, 6, 4.8, core=True, bevel=0.3)
    f.add(-12.5, 0, 9.5, 4.8, 4.8, taper=0.12, crown=0.5)
    f.add(-17, -1, 5.0, 3.4, 3.8, taper=0.2)
    f.add(-13, -5, 3.8, 3.4, 2.4, taper=0.2)
    f.add(-12.5, 5, 5.0, 3.0, 2.6, taper=0.2)
    f.add(-20.5, -2.5, 2.0, 2.2, 2.0, taper=0.2)
    f.add(11.5, 0, 16.0, 5.0, 5.0, taper=0.12, crown=0.6)
    f.add(17, 1, 12, 4.5, 5.0, taper=0.12)
    f.add(22, 1, 8, 4.0, 4.5, taper=0.15)
    skirt(f, 16, 0.5, 7.5, 5.2, 8, 3.0, 8.5, 2.4, 3.4, -2.2, 2.2)
    skirt(f, 16, 0.5, 10.5, 8.2, 6, 1.4, 3.0, 1.6, 2.4, -2.4, 2.0)
    for x, y, z, hx, hz in [(-6.5, -0.4, 9.4, 4.8, 2.4), (0.5, 0.5, 11.0, 5.0, 2.5), (6, -0.5, 12.8, 4.0, 3.2)]:
        f.block((x, y, z), (hx, 4.3, hz), tilt=(0.04, -0.22), yaw=0.1, taper=0.05, crown=0.25, bevel=0.1)
    f.block((10, 0.5, 17.0), (2.8, 2.6, 2.8), tilt=(0, -0.25), taper=0.3, crown=0.8)
    for x, y, z, hx, hz in [(-3, -3.8, 10.2, 3.6, 1.6), (4, -4.0, 11.6, 3.0, 2.2), (-1, 3.8, 10.6, 3.6, 1.8),
                            (9, -4.4, 9, 2.8, 3.6), (-11, -4.2, 6.5, 2.6, 2.6)]:
        f.block((x, y, z), (hx, 1.6, hz), tilt=(0.1, -0.25), taper=0.1, crown=0.4, bevel=0.08)
    f.cuts.append(tunnel(-1.0, 1.5, 7.8, 6.0, flare=0.2, skew=0.35, k=0.5, depth=4.5, square=2.6, rough=0.16, seed=8))
    return f


def cliff(seed, heights, lean, spacing=5.0, depth=4.2):
    f = Formation(seed, 0.16, detail=1.1, warp=0.8, groove=0.5, cell=3.5, floor=-5)
    f.lean = lean
    f.strata = 0.35
    rng = f.rng
    n = len(heights)
    half = n * spacing / 2
    for i, h in enumerate(heights):
        x = (i - (n - 1) / 2) * spacing + rng.uniform(-1.2, 1.2)
        y = rng.uniform(-1.6, 1.6)
        f.add(x, y, h * 0.8, spacing * 0.9, depth, core=True, taper=0.2, bevel=0.3)
        f.add(x, y, h, spacing * rng.uniform(0.6, 0.95), depth * rng.uniform(0.85, 1.05),
              taper=rng.uniform(0.1, 0.3), crown=rng.uniform(0.35, 1.0))
    avg = sum(heights) / n
    skirt(f, 0, 0, half * 0.95, depth * 0.95, n + 2, avg * 0.35, avg * 0.75, 2.4, 3.6, lean=0.2)
    skirt(f, 0, -0.5, half * 1.05, depth * 1.5, n - 1, 1.2, avg * 0.35, 1.8, 2.8, math.pi - 0.3, math.tau + 0.3, 0.2)
    return f


def mesa():
    """SM_Mesa: flat-crowned inland crag that carries the hero tree."""
    f = Formation(59, 0.15, detail=1.0, warp=0.6, groove=0.45, cell=3.2, floor=-3)
    f.strata = 0.35
    f.add(0, 0, 8.6, 8.0, 7.0, core=True, taper=0.1, crown=0.03, bevel=0.2)
    f.add(0, 0, 9.0, 7.2, 6.2, taper=0.05, crown=0.04, sides=7)
    skirt(f, 0, 0, 7.4, 6.4, 8, 4.5, 8.8, 2.6, 3.6, lean=0.08)
    skirt(f, 0, 0, 10.5, 9.5, 7, 1.5, 4.0, 2.0, 3.0, lean=0.2)
    return f


def boulder(seed, kind):
    f = Formation(seed, 0.045, detail=0.42, warp=0.16, groove=0.16, cell=1.0, floor=-1.0)
    f.blend = 0.04
    f.strata = 0.08
    kw = dict(bevel=0.07, chips=6, sides=5)
    if kind == 0:  # split wedge
        f.add(-0.7, 0, 2.6, 2.0, 1.6, tilt=(0.12, -0.22), crown=0.8, taper=0.3, **kw)
        f.add(1.5, 0.3, 1.8, 1.4, 1.3, tilt=(0.05, 0.3), crown=0.7, taper=0.3, **kw)
        f.add(0.5, -1.5, 0.8, 1.0, 0.7, tilt=(0.2, 0.1), crown=0.6, taper=0.35, **kw)
        f.add(-1.9, 1.0, 1.0, 0.9, 0.8, crown=0.6, taper=0.3, **kw)
    elif kind == 1:  # tilted slab
        f.add(0, 0, 1.6, 3.0, 1.9, tilt=(0.15, 0.18), crown=0.3, taper=0.2, **kw)
        f.add(2.2, -1.0, 0.9, 1.4, 1.0, tilt=(0.1, 0.25), crown=0.5, taper=0.3, **kw)
        f.add(-1.8, 1.3, 1.1, 1.3, 1.0, tilt=(-0.1, 0.2), crown=0.5, taper=0.3, **kw)
        f.block((-0.4, 0.2, 1.7), (1.5, 1.0, 0.5), tilt=(0.15, 0.2), yaw=0.3, crown=0.3, **kw)
    else:  # leaning crag
        f.add(0, 0, 3.6, 1.8, 1.5, tilt=(0.1, 0.22), crown=1.0, taper=0.3, **kw)
        f.add(1.6, 0.5, 2.2, 1.4, 1.2, tilt=(0, 0.3), crown=0.8, taper=0.3, **kw)
        f.add(-1.6, -0.5, 1.6, 1.5, 1.1, tilt=(0.1, 0.15), crown=0.7, taper=0.35, **kw)
        f.add(0.4, -1.5, 0.9, 1.1, 0.8, tilt=(0.25, 0.1), crown=0.6, taper=0.3, **kw)
    return f


def shore(seed, kind):
    f = Formation(seed, 0.035, detail=0.24, warp=0.14, groove=0.1, cell=0.8, floor=-1.0)
    f.blend = 0.04
    kw = dict(soft=0.3, bevel=0.14, chips=5, sides=5, taper=0.35)
    if kind == 0:
        f.add(0, 0, 1.1, 1.7, 1.2, tilt=(0.1, 0.15), crown=0.6, **kw)
        f.add(1.5, 0.3, 0.6, 1.0, 0.8, crown=0.5, **kw)
        f.add(-0.6, -1.1, 0.4, 0.7, 0.5, crown=0.5, **kw)
    else:
        f.add(0, 0, 1.6, 1.3, 1.0, tilt=(0.1, 0.3), crown=0.9, **kw)
        f.add(-1.1, -0.4, 0.7, 1.0, 0.8, tilt=(0.1, 0.2), crown=0.6, **kw)
        f.add(1.0, -0.6, 0.5, 0.7, 0.6, crown=0.5, **kw)
    return f


def reef(seed, kind):
    f = Formation(seed, 0.07, detail=0.3, warp=0.35, groove=0.15, cell=1.3, floor=-1.0)
    rng = f.rng
    count = 7 if kind == 0 else 5
    for i in range(count):
        a = i * 2.4
        r = 0 if i == 0 else 1.6 + 0.35 * i
        s = 1.8 - 0.12 * i
        f.add(math.cos(a) * r * 1.3, math.sin(a) * r, rng.uniform(0.8, 1.4) * (1.1 if i == 0 else 1), s * 1.2, s * 0.9,
              crown=0.4, soft=0.25, bevel=0.14, taper=0.35, tilt=(0.1, 0.15))
    return f


def pebbles():
    f = Formation(91, 0.025, detail=0.03, warp=0.04, groove=0.0, cell=0.3, floor=-0.15)
    rng = f.rng
    for i in range(11):
        a = i * 2.4
        r = 0.25 + 0.11 * i
        s = rng.uniform(0.12, 0.26)
        f.add(math.cos(a) * r, math.sin(a) * r * 0.8, s * 0.9, s, s * 0.8, base=-0.3, soft=0.6, bevel=0.3, crown=0.3)
    return f


# name: (builder, target triangles, ao scale, moss amount)
ROCKS = {
    "SM_CoastFormationA": (headland, 70000, 1.6, 1.0),
    "SM_CoastFormationB": (sea_stack, 70000, 1.6, 0.9),
    "SM_ArchA": (arch_a, 70000, 1.6, 0.9),
    "SM_ArchB": (arch_b, 70000, 1.6, 0.9),
    "SM_CliffA": (lambda: cliff(61, [6, 9, 11, 8.5, 6.5], (0.04, 0.14)), 50000, 1.5, 1.0),
    "SM_CliffB": (lambda: cliff(67, [8, 7, 10.5, 12.5], (0.0, -0.16), 5.0), 50000, 1.5, 1.0),
    "SM_CliffC": (lambda: cliff(71, [5, 7.5, 6.5, 8.5, 5.5], (0.08, 0.08), 4.8, 4.4), 50000, 1.5, 1.0),
    "SM_Mesa": (mesa, 50000, 1.4, 1.3),
    "SM_BoulderA": (lambda: boulder(5, 0), 10000, 0.5, 0.6),
    "SM_BoulderB": (lambda: boulder(6, 1), 10000, 0.5, 0.7),
    "SM_BoulderC": (lambda: boulder(7, 2), 10000, 0.5, 0.6),
    "SM_ShoreRockA": (lambda: shore(8, 0), 6000, 0.4, 0.0),
    "SM_ShoreRockB": (lambda: shore(9, 1), 6000, 0.4, 0.0),
    "SM_SubmergedA": (lambda: reef(12, 0), 8000, 0.6, 0.0),
    "SM_SubmergedB": (lambda: reef(13, 1), 8000, 0.6, 0.0),
    "SM_Pebbles": (pebbles, 3000, 0.1, 0.0),
}
