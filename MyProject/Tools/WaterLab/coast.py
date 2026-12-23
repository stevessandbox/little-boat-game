"""Deterministic water-lab geometry. Coordinates are metres; colours are linear RGB."""

from math import cos, exp, sin, tau
from random import Random


def tint(color, factor):
    return tuple(c * factor for c in color)


class Mesh:
    def __init__(self):
        self.points = []
        self.colors = []
        self.uvs = []
        self.triangles = []

    def vertex(self, p, color, uv):
        self.points.append(p)
        self.colors.append(color)
        self.uvs.append(uv)

    def face(self, color, *points):
        start = len(self.points)
        for p, uv in zip(points, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            self.vertex(p, color, uv)
        self.triangles.append((start, start + 1, start + 2))
        if len(points) == 4:
            self.triangles.append((start, start + 2, start + 3))

    def loft(self, color, rings):
        """Connect counterclockwise horizontal outlines, keeping hard edges."""
        for lower, upper in zip(rings, rings[1:]):
            for i in range(len(lower)):
                self.face(color, lower[i - 1], lower[i], upper[i], upper[i - 1])
        for ring in [rings[0][::-1], rings[-1]]:
            for i in range(2, len(ring)):
                self.face(color, ring[0], ring[i - 1], ring[i])

    def box(self, color, center, size):
        x, y, z = center
        a, b, h = (s / 2 for s in size)
        self.loft(color, [[(x-a, y-b, k), (x+a, y-b, k), (x+a, y+b, k),
                           (x-a, y+b, k)] for k in (z-h, z+h)])


def shore(y):
    return 11.0 + 2.6 * sin(0.29 * y) + 1.2 * sin(0.62 * y)


def height(x, y):
    # A shallow, gently corrugated shelf with a steeper drop beyond the boat.
    d = shore(y) - x
    bank = 0.64 * exp(-((x - 3) ** 2 + (y - 8) ** 2) / 25)
    slope = -0.16 * d - 0.038 * max(0, d - 12) ** 2
    return max(-16, min(3.8, slope + bank + 0.07 * sin(2 * x + 0.8 * y)))


def shelf():
    mesh = Mesh()
    count = 201
    for j in range(count):
        y = j * 0.5 - 50
        for i in range(count):
            x = i * 0.5 - 50
            z = height(x, y)
            meadow = max(0, min(1, (z - 0.39 + 0.07 * sin(y * 2)) / 0.64))
            color = (0.78 - 0.45 * meadow, 0.66 - 0.19 * meadow, 0.45 - 0.34 * meadow)
            light = 0.93 + 0.06 * sin(x + y * 0.5) + 0.04 * cos(3 * y - x)
            mesh.vertex((x, y, z), tint(color, light), (i / 200, j / 200))
            if i and j:
                k = j * count + i
                mesh.triangles.extend([(k-count-1, k-count, k), (k-count-1, k, k-1)])
    return mesh


def rock():
    mesh = Mesh()
    outline = [(1, 0), (0.48, 0.7), (-0.35, 0.78), (-1, 0.22),
               (-0.8, -0.39), (-0.23, -0.7), (0.7, -0.52)]
    mesh.loft((0.24, 0.22, 0.20), [
        [(x * s + dx, y * s, z + y * 0.12) for x, y in outline]
        for s, z, dx in [(1, -0.38, 0), (0.94, 0.34, 0), (0.61, 0.68, -0.12)]])
    return mesh


def grass():
    mesh = Mesh()
    rng = Random(4)
    for i in range(28):
        angle = tau * i / 11
        dx, dy = cos(angle), sin(angle)
        r = rng.uniform(0.04, 0.52)
        x, y = dx * r, dy * r
        h = rng.uniform(0.24, 0.83)
        color = rng.choice([(0.09, 0.34, 0.22), (0.28, 0.49, 0.14), (0.48, 0.59, 0.13)])
        mesh.face(color, (x - dy * 0.075, y + dx * 0.075, -0.16),
                  (x + dy * 0.075, y - dx * 0.075, -0.16),
                  (x + 0.19 * dx, y + 0.19 * dy, h))
    return mesh


def pine():
    mesh = Mesh()
    mesh.box((0.19, 0.09, 0.04), (0, 0, 0.68), (0.24, 0.25, 2.1))
    for i, rgb in enumerate([(0.035, 0.18, 0.12), (0.06, 0.27, 0.14),
                             (0.12, 0.36, 0.16)]):
        angles = [tau * k / 7 + i for k in range(7)]
        radius = 1.18 - 0.23 * i
        mesh.loft(rgb, [[(radius * r * cos(a) + 0.16 * i,
                          radius * r * sin(a), 0.95 + i * 0.84 + h + 0.12 * cos(a))
                         for a in angles] for r, h in [(1, 0), (0.69, 0.89), (0.07, 1.94)]])
    return mesh


def dock():
    mesh = Mesh()
    wood = (0.37, 0.175, 0.07)
    for i in range(23):
        mesh.box(tint(wood, 1 + 0.13 * sin(i * 13)), (i * 0.33, 0, 0.51),
                 (0.313, 1.88 + 0.07 * sin(i * 3), 0.13))
    for side in [-1, 1]:
        mesh.box(tint(wood, 0.58), (3.65, side * 0.66, 0.33), (7.7, 0.22, 0.24))
        for x in [0, 2.64, 5.28, 7.26]:
            mesh.box(tint(wood, 0.62), (x, side, -0.64), (0.2, 0.2, 3.24))
            mesh.box((0.82, 0.68, 0.38), (x, side, 0.82), (0.22, 0.22, 0.1))
    return mesh


def boat():
    mesh = Mesh()
    timber = (0.39, 0.16, 0.055)
    navy = (0.026, 0.071, 0.095)
    outline = [(2.45, 0), (1.05, 0.76), (-0.56, 0.87), (-2, 0.55),
               (-2, -0.55), (-0.56, -0.87), (1.05, -0.76)]

    def ring(scale, z):
        return [(x * scale, y * scale, z) for x, y in outline]

    mesh.loft(navy, [ring(0.64, -0.42), ring(1, 0.42)])
    mesh.loft(timber, [ring(1.02, 0.42), ring(1.02, 0.51)])
    mesh.loft(tint(timber, 0.5), [ring(0.88, 0.51), ring(0.88, 0.52)])
    for x in [-1.28, -0.48, 0.62]:
        mesh.box(timber, (x, 0, 0.59), (0.26, 1.29, 0.11))
    mesh.box(navy, (0.52, 0, 2.52), (0.1, 0.1, 4.0))
    # A curved, reef-striped sail with a short pennant.
    linen, red = (0.95, 0.81, 0.52), (0.9, 0.12, 0.035)

    def sail(t, u):
        return (0.47 - 2.32 * u * (1 - t),
                -(0.65 * u + 0.45 * sin(u * 3.14159)) * (1 - t),
                1.16 + t * 3.04 + 0.24 * u * (1 - t))

    for lo, hi in [(0, 0.09), (0.09, 0.15), (0.15, 0.69), (0.69, 0.98)]:
        for i in range(5):
            a, b = i / 5, (i + 1) / 5
            mesh.face(red if lo in (0.09, 0.69) else linen,
                      sail(lo, a), sail(lo, b), sail(hi, b), sail(hi, a))
    mesh.face(red, (0.51, 0, 4.54), (-0.5, 0.13, 4.48), (0.51, 0, 4.23))
    return mesh


def scene():
    unit = (1, 1, 1)
    yield "Shelf", shelf(), [("Sand shelf", (0, 0, 0), 0, unit)]
    yield "Pier", dock(), [("Tide pier", (6.4, 4, 0), 0, unit)]
    yield "Boat", boat(), [("Boat proxy", (0, 0, 0), 150, unit)]
    rng = Random(29)
    rocks, plants = [], []
    for depth in [0.5, 2, 4, 8, 13]:
        # Match the same two subjects at known depths along one transect.
        y = 7.5
        near, far = shore(y), -40
        for _ in range(20):
            x = (near + far) / 2
            if height(x, y) > -depth:
                near = x
            else:
                far = x
        rocks.append((f"Rock | {depth} m", (x, y, -depth), 15, unit))
        plants.append((f"Grass | {depth} m", (x, y + 1, height(x, y + 1)), 0, unit))
    for x, y, size in [(11, -3, 2.7), (16, 12, 3.1), (9, 14, 2.6), (8, -7, 1.9),
                       (-6, 12, 1.7), (2, -6, 0.95), (-5, 1, 0.85), (12, 24, 4.2)]:
        for i in range(7):
            a, b = x + rng.uniform(-size, size), y + rng.uniform(-size, size)
            s = size * (1 if i == 0 else rng.uniform(0.16, 0.66))
            rocks.append(("Outcrop", (a, b, height(a, b)), rng.randrange(360),
                          (s, s, s * rng.uniform(0.64, 1.65))))
        for i in range(13):
            a, b = x + rng.uniform(-2, 2), y + rng.uniform(-2, 2)
            s = rng.uniform(0.45, 1.35)
            plants.append(("Tussock", (a, b, height(a, b)), rng.randrange(360),
                           (s, s, s)))
    yield "Rock", rock(), rocks
    yield "Grass", grass(), plants
    grove = []
    for y in [-7, -5, -4, -1, 0, 1, 8, 9, 12, 16, 18, 19, 22]:
        x = shore(y) + rng.uniform(4, 7)
        s = rng.uniform(0.62, 1.38)
        grove.append(("Shore pine", (x, y, height(x, y)), rng.randrange(360), (s, s, s)))
    yield "Pine", pine(), grove
