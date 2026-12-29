"""Sculpted rock and vegetation meshes for Island Style Prototype 01."""
from math import cos, pi, sin


class Mesh:
    def __init__(self):
        self.points = []
        self.colors = []
        self.uvs = []
        self.triangles = []

    def vertex(self, point, color, uv):
        self.points.append(point)
        self.colors.append(color)
        self.uvs.append(uv)

    def face(self, color, *points):
        start = len(self.points)
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for point, uv in zip(points, uvs):
            self.vertex(point, color, uv)
        self.triangles.append((start, start + 1, start + 2))
        if len(points) == 4:
            self.triangles.append((start, start + 2, start + 3))

    def card(self, color, origin, angle, length, width, droop):
        dx, dy = cos(angle), sin(angle)
        px, py = -sin(angle), cos(angle)
        ox, oy, oz = origin
        mid = (ox + dx * length * 0.52, oy + dy * length * 0.52, oz - droop * 0.28)
        tip = (ox + dx * length, oy + dy * length, oz - droop)
        faces = (
            (
                (ox + px * width, oy + py * width, oz),
                (ox - px * width, oy - py * width, oz),
                (mid[0] - px * width * 0.62, mid[1] - py * width * 0.62, mid[2]),
                (mid[0] + px * width * 0.62, mid[1] + py * width * 0.62, mid[2]),
            ),
            (
                (mid[0] + px * width * 0.62, mid[1] + py * width * 0.62, mid[2]),
                (mid[0] - px * width * 0.62, mid[1] - py * width * 0.62, mid[2]),
                (tip[0] - px * 0.04, tip[1] - py * 0.04, tip[2]),
                (tip[0] + px * 0.04, tip[1] + py * 0.04, tip[2]),
            ),
        )
        for a, b, c, d in faces:
            self.face(color, a, b, c, d)
            self.face(color, d, c, b, a)

    def loft(self, color, rings):
        for lower, upper in zip(rings, rings[1:]):
            for i in range(len(lower)):
                self.face(color, lower[i - 1], lower[i], upper[i], upper[i - 1])
        for ring in (rings[0][::-1], rings[-1]):
            for i in range(2, len(ring)):
                self.face(color, ring[0], ring[i - 1], ring[i])


def hash01(seed, i, j=0):
    value = sin(seed * 12.9898 + i * 78.233 + j * 37.719) * 43758.5453
    return value - int(value)


def tint(color, amount):
    return (
        max(0.02, min(0.98, color[0] + amount)),
        max(0.02, min(0.98, color[1] + amount * 0.8)),
        max(0.02, min(0.98, color[2] + amount * 0.55)),
    )


def ring(cx, cy, z, rx, ry, sides, twist=0.0, seed=1.0, jag=0.18):
    points = []
    for i in range(sides):
        angle = twist + 2.0 * pi * i / sides
        wobble = 1.0 + jag * (hash01(seed, i, int(abs(z) * 17)) * 2.0 - 1.0)
        wobble += 0.10 * sin(angle * 3.0 + seed) + 0.06 * cos(angle * 5.0 - seed)
        wobble += 0.04 * sin(angle * 8.0 + seed * 1.7)
        points.append((cx + rx * wobble * cos(angle), cy + ry * wobble * sin(angle), z))
    return points


def rock_blob(mesh, origin, size, seed, color, sides=9, rings=7, jag=0.10):
    ox, oy, oz = origin
    sx, sy, sz = size
    layers = []
    for r in range(rings):
        t = r / float(rings - 1)
        z = oz + sz * (t - 0.04)
        profile = sin(pi * min(0.98, max(0.02, t))) ** 0.62
        if t > 0.74:
            profile *= 1.0 - 0.28 * (t - 0.74) / 0.26
        if 0.30 < t < 0.48:
            profile *= 1.06
        layer = 0.04 * sin(t * 10.0 + seed)
        cx = ox + 0.14 * sx * sin(seed + t * 3.4) + layer * sx
        cy = oy + 0.12 * sy * cos(seed * 1.3 + t * 2.8)
        shade = tint(color, 0.06 * sin(t * 7.0 + seed) - 0.03 * t)
        layers.append((shade, ring(cx, cy, z, sx * profile, sy * profile * 0.90, sides, seed + t * 0.8, seed + r, jag)))
    for i in range(len(layers) - 1):
        shade, lower = layers[i]
        _, upper = layers[i + 1]
        mesh.loft(shade, [lower, upper])
    mesh.loft(layers[0][0], [layers[0][1][::-1], layers[0][1]])
    mesh.loft(layers[-1][0], [layers[-1][1], layers[-1][1]])


def slab(mesh, origin, size, seed, color):
    ox, oy, oz = origin
    sx, sy, sz = size
    layers = [
        ring(ox, oy, oz, sx, sy, 8, seed, seed, 0.16),
        ring(ox + 0.08 * sx, oy - 0.05 * sy, oz + sz, sx * 0.92, sy * 0.90, 8, seed + 0.4, seed + 1, 0.18),
    ]
    mesh.loft(color, layers)


def formation(seed, masses, debris=6, slabs=2):
    mesh = Mesh()
    colors = (
        (0.64, 0.43, 0.26),
        (0.52, 0.33, 0.20),
        (0.72, 0.52, 0.32),
        (0.46, 0.30, 0.19),
        (0.58, 0.40, 0.24),
    )
    for i, (origin, size) in enumerate(masses):
        rock_blob(mesh, origin, size, seed + i * 1.7, colors[i % 5], 9, 7, 0.11)
    for i in range(slabs):
        ang = hash01(seed, i, 8) * 2.0 * pi
        slab(
            mesh,
            (cos(ang) * 1.1, sin(ang) * 0.9, 0.8 + i * 1.1),
            (1.6 + 0.4 * i, 1.1, 0.28),
            seed + 20 + i,
            colors[(i + 2) % 5],
        )
    for i in range(debris):
        ang = hash01(seed, i, 3) * 2.0 * pi
        dist = 1.8 + 2.6 * hash01(seed, i, 4)
        scale = 0.26 + 0.42 * hash01(seed, i, 5)
        rock_blob(
            mesh,
            (cos(ang) * dist, sin(ang) * dist, 0.04),
            (scale * 1.35, scale, scale * 0.62),
            seed + 9 + i,
            colors[(i + 1) % 5],
            7,
            5,
            0.10,
        )
    return mesh


def cliff_section(seed, width=8.0, height=7.5, depth=3.4, overhang=1.4):
    mesh = Mesh()
    rock = (0.64, 0.44, 0.27)
    dark = (0.48, 0.31, 0.19)
    light = (0.74, 0.55, 0.34)
    layers = []
    steps = 11
    for i in range(steps):
        t = i / float(steps - 1)
        z = t * height
        flare = 1.0 + 0.16 * sin(t * pi) + 0.08 * sin(t * 11.0 + seed)
        y = -depth * 0.12 + overhang * max(0.0, t - 0.58) / 0.42
        y += 0.18 * sin(t * 7.0 + seed)
        layers.append(ring(0.0, y, z, width * 0.5 * flare, depth * 0.42, 10, seed + t, seed + i, 0.09))
    mesh.loft(rock, layers)
    rock_blob(mesh, (-width * 0.42, 0.15, 0.15), (2.1, 1.6, 2.9), seed + 2, dark, 8, 6, 0.10)
    rock_blob(mesh, (width * 0.40, -0.12, 0.25), (1.9, 1.5, 3.4), seed + 3, light, 8, 6, 0.10)
    rock_blob(mesh, (0.35, overhang * 0.55, height * 0.70), (2.5, 1.7, 1.6), seed + 4, rock, 8, 6, 0.09)
    rock_blob(mesh, (-0.8, overhang * 0.85, height * 0.88), (1.7, 1.3, 1.2), seed + 7, light, 8, 5, 0.09)
    slab(mesh, (0.2, 0.1, height * 0.38), (width * 0.42, depth * 0.28, 0.32), seed + 8, dark)
    slab(mesh, (-0.4, 0.2, height * 0.62), (width * 0.36, depth * 0.24, 0.28), seed + 9, light)
    rock_blob(mesh, (-1.6, -depth * 0.72, 0.04), (0.78, 0.55, 0.42), seed + 5, dark, 7, 4)
    rock_blob(mesh, (1.9, -depth * 0.68, 0.04), (0.62, 0.48, 0.36), seed + 6, light, 7, 4)
    rock_blob(mesh, (0.3, -depth * 0.80, 0.03), (0.42, 0.34, 0.24), seed + 10, rock, 6, 4)
    return mesh


def boulder(seed, size=1.4):
    mesh = Mesh()
    rock_blob(mesh, (0, 0, 0), (size * 1.18, size * 0.92, size * 0.86), seed, (0.60, 0.40, 0.25), 8, 6, 0.10)
    rock_blob(mesh, (size * 0.58, -size * 0.22, 0.04), (size * 0.58, size * 0.44, size * 0.38), seed + 1, (0.50, 0.32, 0.20), 7, 5, 0.09)
    rock_blob(mesh, (-size * 0.42, size * 0.28, 0.03), (size * 0.36, size * 0.30, size * 0.24), seed + 2, (0.70, 0.50, 0.32), 7, 4, 0.09)
    return mesh


def pebble_cluster(seed):
    mesh = Mesh()
    for i in range(9):
        ang = hash01(seed, i) * 2.0 * pi
        dist = 0.12 + 0.62 * hash01(seed, i, 2)
        s = 0.10 + 0.18 * hash01(seed, i, 3)
        rock_blob(mesh, (cos(ang) * dist, sin(ang) * dist, 0.02), (s * 1.25, s, s * 0.52), seed + i, (0.54, 0.41, 0.28), 6, 4, 0.18)
    return mesh


def tube(mesh, color, start, end, r0, r1, sides=7):
    sx, sy, sz = start
    ex, ey, ez = end
    dx, dy, dz = ex - sx, ey - sy, ez - sz
    length = max(0.001, (dx * dx + dy * dy + dz * dz) ** 0.5)
    dx, dy, dz = dx / length, dy / length, dz / length
    if abs(dz) < 0.9:
        px, py, pz = -dy, dx, 0.0
    else:
        px, py, pz = 1.0, 0.0, 0.0
    plen = max(0.001, (px * px + py * py + pz * pz) ** 0.5)
    px, py, pz = px / plen, py / plen, pz / plen
    qx = dy * pz - dz * py
    qy = dz * px - dx * pz
    qz = dx * py - dy * px
    rings = []
    for t, radius in ((0.0, r0), (0.55, (r0 + r1) * 0.52), (1.0, r1)):
        cx = sx + (ex - sx) * t
        cy = sy + (ey - sy) * t
        cz = sz + (ez - sz) * t
        ring_pts = []
        for i in range(sides):
            ang = 2.0 * pi * i / sides
            wobble = 1.0 + 0.08 * sin(ang * 3.0 + t * 4.0)
            ring_pts.append((
                cx + (px * cos(ang) + qx * sin(ang)) * radius * wobble,
                cy + (py * cos(ang) + qy * sin(ang)) * radius * wobble,
                cz + (pz * cos(ang) + qz * sin(ang)) * radius * wobble,
            ))
        rings.append(ring_pts)
    mesh.loft(color, rings)


def foliage_volume(mesh, origin, radius, color, seed, lobes=4):
    ox, oy, oz = origin
    for i in range(lobes):
        ang = seed + i * 2.15
        dist = radius * 0.26 * hash01(seed, i)
        rock_blob(
            mesh,
            (ox + cos(ang) * dist, oy + sin(ang) * dist, oz + 0.06 * i),
            (radius * (0.52 + 0.18 * hash01(seed, i, 2)), radius * 0.46, radius * 0.34),
            seed + i,
            tint(color, 0.04 if i % 2 == 0 else -0.03),
            8,
            5,
            0.16,
        )


def leaf_spray(mesh, origin, angle, count, length, width, color, color2, seed):
    ox, oy, oz = origin
    for i in range(count):
        a = angle + (hash01(seed, i) - 0.5) * 1.35
        lift = (hash01(seed, i, 2) - 0.35) * 0.28
        mesh.card(
            color if i % 2 == 0 else color2,
            (ox, oy, oz + lift),
            a,
            length * (0.72 + 0.38 * hash01(seed, i, 3)),
            width * (0.78 + 0.30 * hash01(seed, i, 4)),
            0.18 + 0.22 * hash01(seed, i, 5),
        )


def canopy_mass(mesh, origin, radius, color, seed, flatten=0.86):
    ox, oy, oz = origin
    layers = []
    sides = 10
    rings = 6
    for r in range(rings):
        t = r / float(rings - 1)
        z = oz + radius * flatten * (t - 0.5) * 1.35
        profile = sin(pi * min(0.98, max(0.02, t))) ** 0.78
        layers.append(ring(
            ox + 0.12 * radius * sin(seed + t * 3.4),
            oy + 0.10 * radius * cos(seed * 1.2 + t * 2.8),
            z,
            radius * profile * (0.92 + 0.10 * sin(seed + t * 5.0)),
            radius * profile * 0.84,
            sides,
            seed + t * 0.7,
            seed + r,
            0.12,
        ))
    mesh.loft(color, layers)
    if radius > 0.7:
        for i in range(3):
            ang = seed + i * 2.1
            layers = []
            lobe_r = radius * 0.46
            lx = ox + cos(ang) * radius * 0.42
            ly = oy + sin(ang) * radius * 0.38
            lz = oz + 0.08 * radius * (i - 1)
            for r in range(5):
                t = r / 4.0
                z = lz + lobe_r * flatten * (t - 0.5) * 1.25
                profile = sin(pi * min(0.98, max(0.02, t))) ** 0.78
                layers.append(ring(lx, ly, z, lobe_r * profile, lobe_r * profile * 0.86, 8, seed + i + t, seed + i + r, 0.11))
            mesh.loft(tint(color, 0.03 if i % 2 == 0 else -0.025), layers)


def tree_mesh(kind="canopy"):
    mesh = Mesh()
    bark = (0.34, 0.21, 0.11)
    bark2 = (0.28, 0.17, 0.09)
    leaf = (0.10, 0.34, 0.10)
    leaf2 = (0.17, 0.44, 0.12)
    leaf3 = (0.08, 0.28, 0.09)
    if kind == "tall":
        height, crown, lean, trunk = 10.4, 2.0, 0.28, 0.38
        branches = 6
    elif kind == "spread":
        height, crown, lean, trunk = 6.6, 3.4, -0.22, 0.46
        branches = 7
    else:
        height, crown, lean, trunk = 8.0, 2.8, 0.14, 0.42
        branches = 6
    tube(mesh, bark, (0, 0, 0), (lean * 0.35, 0.04, height * 0.42), trunk, trunk * 0.72, 8)
    tube(mesh, bark, (lean * 0.35, 0.04, height * 0.42), (lean, 0.08, height * 0.70), trunk * 0.72, trunk * 0.48, 7)
    tube(mesh, bark2, (lean, 0.08, height * 0.70), (lean * 1.1, 0.10, height * 0.86), trunk * 0.48, trunk * 0.28, 6)
    for i in range(6):
        ang = i * 2.0 * pi / 6.0 + 0.18
        tube(mesh, bark2, (0, 0, 0.48), (cos(ang) * 1.35, sin(ang) * 1.20, 0.02), 0.18, 0.05, 5)
        tube(mesh, bark2, (cos(ang) * 0.55, sin(ang) * 0.48, 0.14), (cos(ang + 0.25) * 1.85, sin(ang + 0.2) * 1.6, -0.04), 0.08, 0.028, 4)
    canopy_mass(mesh, (lean, 0.08, height * 0.78), crown * 0.92, leaf2, 0.6, 0.70)
    canopy_mass(mesh, (lean * 0.6, -0.2, height * 0.68), crown * 0.72, leaf, 1.4, 0.66)
    for i in range(branches):
        ang = i * 2.0 * pi / branches + 0.28
        reach = crown * (0.62 + 0.18 * (i % 2))
        z0 = height * (0.50 + 0.06 * (i % 3))
        tip = (lean + cos(ang) * reach, sin(ang) * reach * 0.90, z0 + 0.55 + 0.22 * (i % 2))
        tube(mesh, bark, (lean * 0.55, 0.06, z0), tip, 0.12, 0.045, 5)
        canopy_mass(mesh, tip, crown * (0.38 + 0.06 * (i % 2)), leaf if i % 2 == 0 else leaf2, ang, 0.64)
        leaf_spray(mesh, tip, ang, 4, crown * 0.28, 0.16, leaf2, leaf3, ang + i)
    leaf_spray(mesh, (lean, 0.1, height * 0.82), 0.4, 6, crown * 0.32, 0.18, leaf, leaf2, 2.2)
    return mesh


def bush_mesh(dense=True):
    mesh = Mesh()
    leaf = (0.10, 0.34, 0.10)
    leaf2 = (0.18, 0.44, 0.13)
    leaf3 = (0.22, 0.40, 0.12)
    count = 7 if dense else 5
    canopy_mass(mesh, (0, 0, 0.85), 1.15 if dense else 0.88, leaf, 0.3, 0.78)
    for i in range(count):
        ang = i * 2.0 * pi / count
        dist = 0.42 + 0.22 * (i % 2)
        origin = (cos(ang) * dist, sin(ang) * dist * 0.9, 0.62 + 0.14 * (i % 3))
        canopy_mass(mesh, origin, 0.62 if dense else 0.48, leaf if i % 2 == 0 else leaf2, ang, 0.74)
        leaf_spray(mesh, origin, ang, 3, 0.42 if dense else 0.34, 0.12, leaf2, leaf3, ang)
    canopy_mass(mesh, (0.1, -0.08, 1.25), 0.72 if dense else 0.54, leaf3, 0.8, 0.70)
    return mesh


def broadleaf_mesh():
    mesh = Mesh()
    stem = (0.26, 0.20, 0.09)
    leaf = (0.13, 0.42, 0.12)
    leaf2 = (0.20, 0.50, 0.14)
    tube(mesh, stem, (0, 0, 0), (0.06, 0.03, 1.55), 0.08, 0.035, 5)
    for i in range(9):
        ang = i * 2.0 * pi / 9.0
        mesh.card(leaf if i % 2 == 0 else leaf2, (0.06, 0.03, 0.42 + 0.11 * i), ang, 1.45, 0.42, 0.28)
        mesh.card(leaf2 if i % 2 == 0 else leaf, (0.04, 0.02, 0.62 + 0.09 * i), ang + 0.35, 1.05, 0.28, 0.18)
    return mesh


def fern_mesh():
    mesh = Mesh()
    leaf = (0.11, 0.40, 0.13)
    leaf2 = (0.18, 0.48, 0.16)
    for i in range(9):
        ang = i * 2.0 * pi / 9.0 + 0.08
        mesh.card(leaf if i % 2 == 0 else leaf2, (0, 0, 0.10), ang, 1.12, 0.15, 0.40)
        mesh.card(leaf2, (0, 0, 0.18), ang + 0.18, 0.72, 0.10, 0.28)
    return mesh


def grass_mesh():
    mesh = Mesh()
    blade = (0.17, 0.46, 0.13)
    blade2 = (0.24, 0.52, 0.16)
    for i in range(14):
        ang = i * 2.0 * pi / 14.0
        mesh.card(blade if i % 2 == 0 else blade2, (0, 0, 0.02), ang, 0.62 + 0.14 * (i % 3), 0.06, 0.22)
    return mesh


def reed_mesh():
    mesh = Mesh()
    stem = (0.26, 0.40, 0.15)
    tip = (0.44, 0.38, 0.17)
    for i in range(8):
        ang = i * 2.0 * pi / 8.0
        x, y = cos(ang) * 0.20, sin(ang) * 0.20
        tube(mesh, stem, (x, y, 0), (x + cos(ang) * 0.10, y + sin(ang) * 0.10, 1.55 + 0.22 * (i % 3)), 0.032, 0.014, 4)
        mesh.card(tip, (x, y, 1.42), ang, 0.30, 0.04, 0.14)
    return mesh


def flower_mesh():
    mesh = Mesh()
    stem = (0.18, 0.36, 0.13)
    petal = (0.80, 0.40, 0.36)
    petal2 = (0.88, 0.74, 0.30)
    leaf = (0.16, 0.40, 0.12)
    for i in range(5):
        ang = i * 1.25
        x, y = cos(ang) * 0.14, sin(ang) * 0.14
        tube(mesh, stem, (x, y, 0), (x, y, 0.48 + 0.06 * (i % 2)), 0.022, 0.012, 4)
        mesh.card(leaf, (x, y, 0.16), ang, 0.28, 0.08, 0.06)
        canopy_mass(mesh, (x, y, 0.52), 0.11, petal if i % 2 == 0 else petal2, ang, 0.55)
        for p in range(5):
            mesh.card(petal if i % 2 == 0 else petal2, (x, y, 0.50), ang + p * 1.25, 0.16, 0.06, 0.03)
    return mesh


def roots_mesh():
    mesh = Mesh()
    bark = (0.32, 0.20, 0.11)
    for i in range(7):
        ang = i * 2.0 * pi / 7.0 + 0.12
        tube(mesh, bark, (0, 0, 0.28), (cos(ang) * 1.9, sin(ang) * 1.7, -0.06), 0.13, 0.04, 5)
        tube(mesh, bark, (cos(ang) * 0.95, sin(ang) * 0.82, 0.08), (cos(ang + 0.28) * 2.4, sin(ang + 0.22) * 2.1, -0.14), 0.06, 0.022, 4)
    return mesh


def litter_mesh():
    mesh = Mesh()
    colors = ((0.42, 0.31, 0.13), (0.34, 0.26, 0.11), (0.48, 0.36, 0.15), (0.28, 0.34, 0.12))
    for i in range(10):
        ang = i * 0.72
        mesh.card(colors[i % 4], (cos(ang) * 0.28, sin(ang) * 0.24, 0.02), ang, 0.26, 0.09, 0.02)
    return mesh


def rock_formation_a():
    return formation(1.2, [
        ((0.0, 0.0, 0.0), (3.5, 2.7, 5.0)),
        ((2.3, -0.9, 0.15), (2.3, 1.9, 3.4)),
        ((-1.9, 1.2, 0.25), (2.1, 1.8, 3.8)),
        ((0.7, 1.5, 2.5), (1.9, 1.5, 2.3)),
        ((-0.5, -1.7, 1.3), (1.7, 1.4, 2.1)),
        ((1.1, 0.2, 3.6), (1.4, 1.1, 1.6)),
    ], 7, 3)


def rock_formation_b():
    return formation(2.8, [
        ((0.0, 0.0, 0.0), (2.9, 2.5, 6.4)),
        ((1.7, 1.3, 0.2), (2.1, 1.7, 3.6)),
        ((-1.6, -1.0, 0.15), (1.9, 1.6, 3.0)),
        ((0.4, -1.6, 2.9), (1.6, 1.3, 2.5)),
        ((-0.3, 0.8, 4.4), (1.3, 1.1, 1.8)),
    ], 6, 2)


def rock_formation_c():
    return formation(4.1, [
        ((0.0, 0.0, 0.0), (4.4, 2.3, 3.5)),
        ((-2.5, 0.7, 0.15), (2.1, 1.9, 2.7)),
        ((2.7, -0.5, 0.2), (1.9, 1.7, 3.0)),
        ((0.3, 1.6, 1.7), (2.3, 1.5, 2.1)),
        ((-0.9, -1.5, 1.15), (1.6, 1.3, 1.9)),
        ((1.4, 0.8, 2.4), (1.3, 1.0, 1.5)),
    ], 8, 3)


def cliff_a():
    return cliff_section(1.4, 9.2, 8.4, 3.7, 1.7)


def cliff_b():
    return cliff_section(3.3, 7.6, 6.8, 3.3, 1.3)


def cliff_c():
    return cliff_section(5.0, 10.4, 7.6, 3.9, 1.9)


def boulder_a():
    return boulder(1.7, 1.55)


def boulder_b():
    return boulder(3.9, 1.15)
