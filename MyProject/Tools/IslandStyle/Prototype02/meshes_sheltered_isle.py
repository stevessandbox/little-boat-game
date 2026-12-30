"""Organic volcanic rock and lush vegetation meshes for Sheltered Isle."""
from math import cos, pi, sin, sqrt


class Mesh:
    def __init__(self, share=True):
        self.points = []
        self.colors = []
        self.uvs = []
        self.triangles = []
        self.share = share
        self.index = {}

    def vertex(self, point, color, uv):
        if self.share:
            key = (
                round(point[0], 4),
                round(point[1], 4),
                round(point[2], 4),
                round(color[0], 3),
                round(color[1], 3),
                round(color[2], 3),
            )
            found = self.index.get(key)
            if found is not None:
                return found
            found = len(self.points)
            self.index[key] = found
        else:
            found = len(self.points)
        self.points.append(point)
        self.colors.append(color)
        self.uvs.append(uv)
        return found

    def tri(self, color, a, b, c, uvs=((0, 0), (1, 0), (0.5, 1))):
        ia = self.vertex(a, color, uvs[0])
        ib = self.vertex(b, color, uvs[1])
        ic = self.vertex(c, color, uvs[2])
        if ia != ib and ib != ic and ic != ia:
            self.triangles.append((ia, ib, ic))

    def quad(self, color, a, b, c, d):
        self.tri(color, a, b, c, ((0, 0), (1, 0), (1, 1)))
        self.tri(color, a, c, d, ((0, 0), (1, 1), (0, 1)))

    def card(self, color, origin, angle, length, width, droop, segs=3):
        dx, dy = cos(angle), sin(angle)
        px, py = -sin(angle), cos(angle)
        ox, oy, oz = origin
        rings = []
        for s in range(segs + 1):
            t = s / float(segs)
            taper = 1.0 - 0.82 * t * t
            z = oz - droop * t * t
            cx = ox + dx * length * t
            cy = oy + dy * length * t
            rings.append((
                (cx + px * width * taper, cy + py * width * taper, z),
                (cx - px * width * taper, cy - py * width * taper, z),
            ))
        for s in range(segs):
            a, b = rings[s]
            c, d = rings[s + 1][1], rings[s + 1][0]
            self.quad(color, a, b, c, d)
            self.quad(color, d, c, b, a)

    def loft(self, color, rings, cap=True):
        ids = []
        for r, ring in enumerate(rings):
            row = []
            v = r / float(max(1, len(rings) - 1))
            for i, point in enumerate(ring):
                u = i / float(len(ring))
                row.append(self.vertex(point, color, (u, v)))
            ids.append(row)
        for lower, upper in zip(ids, ids[1:]):
            count = len(lower)
            for i in range(count):
                a, b = lower[i - 1], lower[i]
                c, d = upper[i], upper[i - 1]
                if a != b and b != c and c != a:
                    self.triangles.append((a, b, c))
                if a != c and c != d and d != a:
                    self.triangles.append((a, c, d))
        if cap:
            self._cap(color, rings[0], ids[0], True)
            self._cap(color, rings[-1], ids[-1], False)

    def _cap(self, color, ring, ids, reverse):
        cx = sum(p[0] for p in ring) / len(ring)
        cy = sum(p[1] for p in ring) / len(ring)
        cz = sum(p[2] for p in ring) / len(ring)
        center = self.vertex((cx, cy, cz), color, (0.5, 0.5))
        for i in range(len(ids)):
            a = ids[i - 1]
            b = ids[i]
            if reverse:
                self.triangles.append((center, b, a))
            else:
                self.triangles.append((center, a, b))


def hash01(seed, i, j=0):
    value = sin(seed * 12.9898 + i * 78.233 + j * 37.719) * 43758.5453
    return value - int(value)


def tint(color, amount):
    return (
        max(0.02, min(0.98, color[0] + amount)),
        max(0.02, min(0.98, color[1] + amount * 0.85)),
        max(0.02, min(0.98, color[2] + amount * 0.70)),
    )


def ring(cx, cy, z, rx, ry, sides, twist=0.0, seed=1.0, jag=0.08):
    points = []
    for i in range(sides):
        angle = twist + 2.0 * pi * i / sides
        wobble = 1.0 + jag * (hash01(seed, i, int(abs(z) * 13)) * 2.0 - 1.0)
        wobble += 0.07 * sin(angle * 2.0 + seed) + 0.045 * cos(angle * 3.0 - seed)
        wobble += 0.025 * sin(angle * 5.0 + seed * 1.4)
        points.append((cx + rx * wobble * cos(angle), cy + ry * wobble * sin(angle), z))
    return points


def rock_blob(mesh, origin, size, seed, color, sides=20, rings=14, jag=0.07, flatten=1.0):
    ox, oy, oz = origin
    sx, sy, sz = size
    layers = []
    lean_x = 0.12 * sx * (hash01(seed, 4) * 2.0 - 1.0)
    lean_y = 0.10 * sy * (hash01(seed, 5) * 2.0 - 1.0)
    for r in range(rings):
        t = r / float(rings - 1)
        z = oz + sz * (t - 0.03)
        profile = sin(pi * min(0.985, max(0.015, t))) ** 0.50
        if t > 0.76:
            profile *= 1.0 - 0.16 * (t - 0.76) / 0.24
        if 0.26 < t < 0.50:
            profile *= 1.06
        layer = 0.06 * sin(t * 7.0 + seed)
        cx = ox + lean_x * t + 0.10 * sx * sin(seed + t * 2.6) + layer * sx
        cy = oy + lean_y * t + 0.09 * sy * cos(seed * 1.2 + t * 2.2)
        shade = tint(color, 0.04 * sin(t * 6.0 + seed) - 0.02 * t)
        layers.append((
            shade,
            ring(cx, cy, z, sx * profile, sy * profile * flatten, sides, seed + t * 0.55, seed + r, jag),
        ))
    for i in range(len(layers) - 1):
        shade, lower = layers[i]
        _, upper = layers[i + 1]
        mesh.loft(shade, [lower, upper], cap=False)
    mesh.loft(layers[0][0], [layers[0][1]], cap=True)
    mesh.loft(layers[-1][0], [layers[-1][1]], cap=True)


def tube(mesh, color, start, end, r0, r1, sides=12, rings=5, jag=0.05):
    sx, sy, sz = start
    ex, ey, ez = end
    dx, dy, dz = ex - sx, ey - sy, ez - sz
    length = max(0.001, sqrt(dx * dx + dy * dy + dz * dz))
    dx, dy, dz = dx / length, dy / length, dz / length
    if abs(dz) < 0.9:
        px, py, pz = -dy, dx, 0.0
    else:
        px, py, pz = 1.0, 0.0, 0.0
    plen = max(0.001, sqrt(px * px + py * py + pz * pz))
    px, py, pz = px / plen, py / plen, pz / plen
    qx = dy * pz - dz * py
    qy = dz * px - dx * pz
    qz = dx * py - dy * px
    loft_rings = []
    for r in range(rings):
        t = r / float(rings - 1)
        radius = r0 + (r1 - r0) * t
        cx = sx + (ex - sx) * t
        cy = sy + (ey - sy) * t
        cz = sz + (ez - sz) * t
        ring_pts = []
        for i in range(sides):
            ang = 2.0 * pi * i / sides
            wobble = 1.0 + jag * sin(ang * 3.0 + t * 4.0)
            ring_pts.append((
                cx + (px * cos(ang) + qx * sin(ang)) * radius * wobble,
                cy + (py * cos(ang) + qy * sin(ang)) * radius * wobble,
                cz + (pz * cos(ang) + qz * sin(ang)) * radius * wobble,
            ))
        loft_rings.append(ring_pts)
    mesh.loft(color, loft_rings)


def sweep(mesh, color, path, radii, sides=16, jag=0.06, seed=1.0):
    rings = []
    for i, ((cx, cy, cz), radius) in enumerate(zip(path, radii)):
        if i == 0:
            tx, ty, tz = path[1][0] - cx, path[1][1] - cy, path[1][2] - cz
        elif i == len(path) - 1:
            tx, ty, tz = cx - path[i - 1][0], cy - path[i - 1][1], cz - path[i - 1][2]
        else:
            tx = path[i + 1][0] - path[i - 1][0]
            ty = path[i + 1][1] - path[i - 1][1]
            tz = path[i + 1][2] - path[i - 1][2]
        length = max(0.001, sqrt(tx * tx + ty * ty + tz * tz))
        tx, ty, tz = tx / length, ty / length, tz / length
        if abs(tz) < 0.92:
            px, py, pz = -ty, tx, 0.0
        else:
            px, py, pz = 1.0, 0.0, 0.0
        plen = max(0.001, sqrt(px * px + py * py + pz * pz))
        px, py, pz = px / plen, py / plen, pz / plen
        qx = ty * pz - tz * py
        qy = tz * px - tx * pz
        qz = tx * py - ty * px
        ring_pts = []
        rx, ry = radius if isinstance(radius, tuple) else (radius, radius * 0.86)
        for s in range(sides):
            ang = 2.0 * pi * s / sides
            wobble = 1.0 + jag * (hash01(seed, s, i) * 2.0 - 1.0)
            wobble += 0.04 * sin(ang * 3.0 + seed + i * 0.4)
            ring_pts.append((
                cx + (px * cos(ang) + qx * sin(ang)) * rx * wobble,
                cy + (py * cos(ang) + qy * sin(ang)) * ry * wobble,
                cz + (pz * cos(ang) + qz * sin(ang)) * ((rx + ry) * 0.5) * wobble,
            ))
        rings.append(ring_pts)
    mesh.loft(color, rings)


BASALT = (
    (0.16, 0.15, 0.15),
    (0.11, 0.11, 0.12),
    (0.22, 0.20, 0.19),
    (0.13, 0.13, 0.14),
    (0.19, 0.17, 0.16),
    (0.09, 0.10, 0.11),
)


def wall_mass(seed, length, depth, height, lobes=5):
    mesh = Mesh()
    for i in range(lobes):
        t = i / float(max(1, lobes - 1))
        x = (t - 0.5) * length + 0.08 * length * sin(seed + i * 1.7)
        y = 0.22 * depth * sin(seed + i * 1.3) + 0.08 * depth * cos(seed * 0.7 + i)
        z = 0.04 * height * (i % 3)
        sx = length * (0.20 + 0.10 * hash01(seed, i))
        sy = depth * (0.46 + 0.14 * hash01(seed, i, 2))
        sz = height * (0.50 + 0.46 * hash01(seed, i, 3))
        if i in (0, lobes - 1):
            sz *= 0.74
        rock_blob(mesh, (x, y, z), (sx, sy, sz), seed + i * 1.7, BASALT[i % 6], 20, 13, 0.062)
    rock_blob(mesh, (0.04 * length, 0.06 * depth, height * 0.18), (length * 0.50, depth * 0.44, height * 0.36), seed + 7, BASALT[3], 20, 13, 0.062)
    rock_blob(mesh, (length * 0.10, depth * 0.26, height * 0.46), (length * 0.20, depth * 0.30, height * 0.30), seed + 8, BASALT[2], 18, 12, 0.070)
    rock_blob(mesh, (-length * 0.18, -depth * 0.20, 0.02), (length * 0.16, depth * 0.24, height * 0.24), seed + 9, BASALT[1], 16, 11, 0.080)
    rock_blob(mesh, (length * 0.30, -depth * 0.34, -0.08), (length * 0.18, depth * 0.28, height * 0.20), seed + 10, BASALT[4], 16, 10, 0.082)
    rock_blob(mesh, (-length * 0.34, depth * 0.30, -0.06), (length * 0.16, depth * 0.26, height * 0.18), seed + 11, BASALT[0], 16, 10, 0.082)
    rock_blob(mesh, (length * 0.02, -depth * 0.08, height * 0.62), (length * 0.16, depth * 0.22, height * 0.22), seed + 12, BASALT[5], 16, 10, 0.074)
    rock_blob(mesh, (-length * 0.08, depth * 0.12, -height * 0.08), (length * 0.28, depth * 0.36, height * 0.16), seed + 13, BASALT[1], 16, 9, 0.070)
    return mesh


def arch_mass(seed, span=10.2, rise=7.6, thick=2.8):
    mesh = Mesh()
    rock_blob(mesh, (-span * 0.46, 0.04, -0.10), (thick * 1.55, thick * 1.35, rise * 0.62), seed + 1, BASALT[1], 20, 14, 0.070)
    rock_blob(mesh, (span * 0.48, -0.06, -0.08), (thick * 1.62, thick * 1.28, rise * 0.66), seed + 2, BASALT[3], 20, 14, 0.070)
    rock_blob(mesh, (0.08, 0.10, rise * 0.78), (span * 0.42, thick * 1.18, rise * 0.34), seed + 3, BASALT[0], 20, 13, 0.064)
    rock_blob(mesh, (-span * 0.18, thick * 0.42, rise * 0.22), (thick * 0.95, thick * 0.82, rise * 0.38), seed + 4, BASALT[2], 18, 12, 0.072)
    rock_blob(mesh, (span * 0.20, -thick * 0.38, rise * 0.18), (thick * 0.90, thick * 0.78, rise * 0.36), seed + 5, BASALT[4], 18, 12, 0.072)
    rock_blob(mesh, (0.0, 0.0, rise * 0.98), (span * 0.28, thick * 0.92, rise * 0.22), seed + 6, BASALT[5], 16, 11, 0.068)
    rock_blob(mesh, (-span * 0.52, -thick * 0.55, -0.04), (thick * 0.72, thick * 0.62, rise * 0.22), seed + 7, BASALT[0], 14, 9, 0.080)
    rock_blob(mesh, (span * 0.54, thick * 0.50, -0.02), (thick * 0.68, thick * 0.58, rise * 0.20), seed + 8, BASALT[2], 14, 9, 0.080)
    return mesh


def arch_cutter(seed, span=10.2, rise=7.6, thick=2.8):
    mesh = Mesh()
    path = []
    radii = []
    steps = 18
    for i in range(steps):
        t = i / float(steps - 1)
        ang = pi * t
        x = cos(ang) * span * 0.34
        z = 0.55 + sin(ang) * rise * 0.62
        y = 0.10 * sin(ang * 2.0 + seed)
        path.append((x, y, z))
        bulge = 1.0 + 0.10 * sin(ang * 3.0 + seed)
        radii.append((thick * 0.62 * bulge, thick * 1.55 * bulge))
    sweep(mesh, BASALT[0], path, radii, 16, 0.04, seed)
    rock_blob(mesh, (0.0, 0.0, rise * 0.42), (span * 0.22, thick * 1.70, rise * 0.28), seed + 9, BASALT[1], 16, 10, 0.04)
    return mesh


def arch_mesh(seed, span=9.5, rise=7.2, thick=2.4):
    mesh = Mesh()
    path = []
    radii = []
    steps = 22
    for i in range(steps):
        t = i / float(steps - 1)
        ang = pi * t
        x = cos(ang) * span * 0.5
        z = sin(ang) * rise
        y = 0.22 * sin(ang * 2.0 + seed)
        path.append((x, y, z))
        bulge = 1.0 + 0.18 * sin(ang * 3.0 + seed) + 0.10 * hash01(seed, i)
        if t < 0.12 or t > 0.88:
            bulge *= 1.22
        radii.append((thick * 0.72 * bulge, thick * 0.58 * bulge))
    sweep(mesh, BASALT[0], path, radii, 18, 0.055, seed)
    rock_blob(mesh, (-span * 0.48, 0.05, 0.0), (thick * 1.15, thick * 0.95, rise * 0.42), seed + 2, BASALT[1], 18, 12, 0.06)
    rock_blob(mesh, (span * 0.50, -0.08, 0.0), (thick * 1.20, thick * 0.90, rise * 0.46), seed + 3, BASALT[3], 18, 12, 0.06)
    rock_blob(mesh, (0.15, 0.10, rise * 0.92), (thick * 0.95, thick * 0.70, thick * 0.55), seed + 4, BASALT[2], 16, 10, 0.06)
    rock_blob(mesh, (-span * 0.18, thick * 0.55, 0.04), (0.70, 0.52, 0.38), seed + 5, BASALT[4], 14, 8, 0.07)
    rock_blob(mesh, (span * 0.22, -thick * 0.48, 0.03), (0.62, 0.48, 0.34), seed + 6, BASALT[5], 14, 8, 0.07)
    return mesh


def boulder(seed, size=1.6):
    mesh = Mesh()
    rock_blob(mesh, (0, 0, 0), (size * 1.22, size * 0.96, size * 0.78), seed, BASALT[0], 18, 12, 0.06)
    rock_blob(mesh, (size * 0.52, -size * 0.18, 0.03), (size * 0.58, size * 0.46, size * 0.36), seed + 1, BASALT[2], 16, 10, 0.06)
    rock_blob(mesh, (-size * 0.40, size * 0.24, 0.02), (size * 0.38, size * 0.32, size * 0.24), seed + 2, BASALT[4], 14, 8, 0.07)
    return mesh


def submerged_rock(seed, size=1.8):
    mesh = Mesh()
    rock_blob(mesh, (0, 0, -size * 0.35), (size * 1.30, size * 1.05, size * 0.72), seed, BASALT[1], 18, 11, 0.06, 0.92)
    rock_blob(mesh, (size * 0.40, -size * 0.20, -size * 0.18), (size * 0.62, size * 0.50, size * 0.38), seed + 1, BASALT[3], 16, 9, 0.06)
    return mesh


def pebble_cluster(seed):
    mesh = Mesh()
    for i in range(11):
        ang = hash01(seed, i) * 2.0 * pi
        dist = 0.10 + 0.70 * hash01(seed, i, 2)
        s = 0.12 + 0.20 * hash01(seed, i, 3)
        rock_blob(mesh, (cos(ang) * dist, sin(ang) * dist, 0.02), (s * 1.28, s, s * 0.48), seed + i, BASALT[i % 6], 12, 7, 0.08)
    return mesh


def canopy_mass(mesh, origin, radius, color, seed, flatten=0.92):
    ox, oy, oz = origin
    rock_blob(mesh, (ox, oy, oz - radius * 0.10), (radius * 0.96, radius * 0.88, radius * flatten), seed, color, 16, 12, 0.11, 0.96)
    for i in range(7):
        ang = seed + i * 0.92
        dist = radius * (0.38 + 0.14 * hash01(seed, i))
        lobe = radius * (0.36 + 0.14 * hash01(seed, i, 2))
        rock_blob(
            mesh,
            (ox + cos(ang) * dist, oy + sin(ang) * dist * 0.94, oz + 0.22 * radius * (hash01(seed, i, 3) - 0.28)),
            (lobe * 1.08, lobe * 0.92, lobe * (0.86 + 0.16 * hash01(seed, i, 4))),
            seed + i + 2,
            tint(color, 0.035 if i % 2 == 0 else -0.03),
            14,
            10,
            0.12,
            0.94,
        )


def tree_mesh(kind="canopy"):
    mesh = Mesh()
    bark = (0.30, 0.18, 0.10)
    bark2 = (0.24, 0.14, 0.08)
    leaf = (0.08, 0.30, 0.09)
    leaf2 = (0.14, 0.40, 0.11)
    leaf3 = (0.06, 0.24, 0.08)
    if kind == "tall":
        height, crown, lean, trunk = 11.2, 2.15, 0.26, 0.40
        branches = 7
    elif kind == "spread":
        height, crown, lean, trunk = 7.0, 3.6, -0.20, 0.48
        branches = 8
    else:
        height, crown, lean, trunk = 8.6, 3.0, 0.12, 0.44
        branches = 7
    tube(mesh, bark, (0, 0, 0), (lean * 0.35, 0.04, height * 0.42), trunk, trunk * 0.74, 14, 6, 0.04)
    tube(mesh, bark, (lean * 0.35, 0.04, height * 0.42), (lean, 0.08, height * 0.72), trunk * 0.74, trunk * 0.46, 12, 5, 0.04)
    tube(mesh, bark2, (lean, 0.08, height * 0.72), (lean * 1.08, 0.10, height * 0.88), trunk * 0.46, trunk * 0.26, 10, 4, 0.04)
    for i in range(7):
        ang = i * 2.0 * pi / 7.0 + 0.16
        tube(mesh, bark2, (0, 0, 0.42), (cos(ang) * 1.45, sin(ang) * 1.28, 0.02), 0.16, 0.045, 8, 4, 0.05)
        tube(mesh, bark2, (cos(ang) * 0.58, sin(ang) * 0.50, 0.12), (cos(ang + 0.22) * 1.95, sin(ang + 0.18) * 1.70, -0.05), 0.07, 0.024, 7, 3, 0.05)
    canopy_mass(mesh, (lean, 0.08, height * 0.78), crown * 1.02, leaf2, 0.6, 0.90)
    canopy_mass(mesh, (lean * 0.55, -0.22, height * 0.66), crown * 0.80, leaf, 1.4, 0.86)
    for i in range(branches):
        ang = i * 2.0 * pi / branches + 0.24
        reach = crown * (0.70 + 0.16 * (i % 2))
        z0 = height * (0.48 + 0.05 * (i % 3))
        tip = (lean + cos(ang) * reach, sin(ang) * reach * 0.90, z0 + 0.42 + 0.18 * (i % 2))
        tube(mesh, bark, (lean * 0.55, 0.06, z0), tip, 0.11, 0.040, 8, 4, 0.04)
        canopy_mass(mesh, tip, crown * (0.40 + 0.06 * (i % 2)), leaf if i % 2 == 0 else leaf2, ang, 0.84)
    canopy_mass(mesh, (lean * 0.2, 0.18, height * 0.92), crown * 0.48, leaf3, 2.4, 0.82)
    return mesh


def leaf_cluster():
    mesh = Mesh(share=False)
    leaf = (0.10, 0.36, 0.11)
    leaf2 = (0.16, 0.44, 0.13)
    leaf3 = (0.07, 0.28, 0.09)
    for i in range(10):
        ang = i * 2.0 * pi / 10.0 + 0.12
        mesh.card(leaf if i % 2 == 0 else leaf2, (0, 0, 0.08), ang, 0.85 + 0.18 * (i % 3), 0.16, 0.22, 4)
        mesh.card(leaf3, (0.04, -0.02, 0.16), ang + 0.28, 0.58, 0.11, 0.16, 3)
    return mesh


def bush_mesh(dense=True):
    mesh = Mesh()
    leaf = (0.09, 0.32, 0.10)
    leaf2 = (0.16, 0.42, 0.12)
    leaf3 = (0.20, 0.38, 0.11)
    count = 8 if dense else 6
    canopy_mass(mesh, (0, 0, 0.82), 1.18 if dense else 0.90, leaf, 0.3, 0.76)
    for i in range(count):
        ang = i * 2.0 * pi / count
        dist = 0.40 + 0.20 * (i % 2)
        origin = (cos(ang) * dist, sin(ang) * dist * 0.9, 0.58 + 0.12 * (i % 3))
        canopy_mass(mesh, origin, 0.58 if dense else 0.46, leaf if i % 2 == 0 else leaf2, ang, 0.72)
    canopy_mass(mesh, (0.08, -0.06, 1.22), 0.70 if dense else 0.52, leaf3, 0.8, 0.68)
    return mesh


def broadleaf_mesh():
    mesh = Mesh(share=False)
    stem = (0.24, 0.18, 0.08)
    leaf = (0.11, 0.40, 0.12)
    leaf2 = (0.18, 0.48, 0.14)
    solid = Mesh()
    tube(solid, stem, (0, 0, 0), (0.05, 0.03, 1.62), 0.07, 0.030, 10, 5, 0.04)
    mesh.points.extend(solid.points)
    mesh.colors.extend(solid.colors)
    mesh.uvs.extend(solid.uvs)
    mesh.triangles.extend(solid.triangles)
    offset = 0
    for i in range(11):
        ang = i * 2.0 * pi / 11.0
        mesh.card(leaf if i % 2 == 0 else leaf2, (0.05, 0.03, 0.38 + 0.10 * i), ang, 1.52, 0.38, 0.26, 4)
        mesh.card(leaf2 if i % 2 == 0 else leaf, (0.03, 0.02, 0.58 + 0.08 * i), ang + 0.32, 1.10, 0.26, 0.16, 3)
    return mesh


def fern_mesh():
    mesh = Mesh(share=False)
    leaf = (0.10, 0.38, 0.13)
    leaf2 = (0.16, 0.46, 0.16)
    for i in range(11):
        ang = i * 2.0 * pi / 11.0 + 0.06
        mesh.card(leaf if i % 2 == 0 else leaf2, (0, 0, 0.08), ang, 1.18, 0.13, 0.38, 4)
        mesh.card(leaf2, (0, 0, 0.16), ang + 0.16, 0.76, 0.09, 0.26, 3)
    return mesh


def grass_mesh():
    mesh = Mesh(share=False)
    blade = (0.15, 0.44, 0.13)
    blade2 = (0.22, 0.50, 0.16)
    for i in range(16):
        ang = i * 2.0 * pi / 16.0
        mesh.card(blade if i % 2 == 0 else blade2, (0, 0, 0.02), ang, 0.58 + 0.16 * (i % 3), 0.045, 0.20, 3)
    return mesh


def reed_mesh():
    mesh = Mesh()
    stem = (0.24, 0.38, 0.14)
    cards = Mesh(share=False)
    tip = (0.42, 0.36, 0.16)
    for i in range(9):
        ang = i * 2.0 * pi / 9.0
        x, y = cos(ang) * 0.18, sin(ang) * 0.18
        tube(mesh, stem, (x, y, 0), (x + cos(ang) * 0.10, y + sin(ang) * 0.10, 1.58 + 0.20 * (i % 3)), 0.028, 0.012, 8, 4, 0.04)
        cards.card(tip, (x, y, 1.44), ang, 0.28, 0.035, 0.12, 3)
    mesh.points.extend(cards.points)
    mesh.colors.extend(cards.colors)
    mesh.uvs.extend(cards.uvs)
    base = len(mesh.points) - len(cards.points)
    mesh.triangles.extend((a + base, b + base, c + base) for a, b, c in cards.triangles)
    return mesh


def flower_mesh():
    mesh = Mesh()
    stem = (0.16, 0.34, 0.12)
    petal = (0.82, 0.38, 0.42)
    petal2 = (0.90, 0.72, 0.28)
    petal3 = (0.78, 0.46, 0.62)
    leaf = (0.14, 0.38, 0.12)
    cards = Mesh(share=False)
    colors = (petal, petal2, petal3)
    for i in range(6):
        ang = i * 1.15
        x, y = cos(ang) * 0.16, sin(ang) * 0.16
        tube(mesh, stem, (x, y, 0), (x, y, 0.50 + 0.06 * (i % 2)), 0.020, 0.010, 7, 3, 0.04)
        cards.card(leaf, (x, y, 0.16), ang, 0.26, 0.07, 0.05, 3)
        canopy_mass(mesh, (x, y, 0.54), 0.10, colors[i % 3], ang, 0.52)
        for p in range(6):
            cards.card(colors[i % 3], (x, y, 0.52), ang + p * 1.05, 0.15, 0.055, 0.025, 3)
    mesh.points.extend(cards.points)
    mesh.colors.extend(cards.colors)
    mesh.uvs.extend(cards.uvs)
    base = len(mesh.points) - len(cards.points)
    mesh.triangles.extend((a + base, b + base, c + base) for a, b, c in cards.triangles)
    return mesh


def roots_mesh():
    mesh = Mesh()
    bark = (0.28, 0.17, 0.09)
    for i in range(8):
        ang = i * 2.0 * pi / 8.0 + 0.10
        tube(mesh, bark, (0, 0, 0.26), (cos(ang) * 2.05, sin(ang) * 1.82, -0.06), 0.12, 0.035, 9, 5, 0.05)
        tube(mesh, bark, (cos(ang) * 1.00, sin(ang) * 0.88, 0.07), (cos(ang + 0.26) * 2.55, sin(ang + 0.20) * 2.20, -0.14), 0.055, 0.018, 8, 4, 0.05)
    return mesh


def litter_mesh():
    mesh = Mesh(share=False)
    colors = ((0.40, 0.28, 0.12), (0.32, 0.24, 0.10), (0.46, 0.34, 0.14), (0.26, 0.32, 0.11))
    for i in range(12):
        ang = i * 0.62
        mesh.card(colors[i % 4], (cos(ang) * 0.30, sin(ang) * 0.26, 0.02), ang, 0.24, 0.08, 0.02, 2)
    return mesh


def wall_a():
    return wall_mass(1.3, 18.5, 8.2, 11.4, 7)


def wall_b():
    return wall_mass(2.9, 16.0, 7.6, 13.2, 6)


def wall_c():
    return wall_mass(4.4, 20.0, 8.6, 10.2, 7)


def wall_d():
    return wall_mass(5.8, 15.2, 7.2, 12.0, 6)


def arch_a():
    return arch_mesh(1.6, 11.0, 8.0, 3.0)


def arch_b():
    return arch_mesh(3.7, 9.6, 7.2, 2.7)


def arch_cut_a():
    return arch_cutter(1.6, 10.8, 8.0, 3.0)


def arch_cut_b():
    return arch_cutter(3.7, 9.4, 7.2, 2.7)


def boulder_a():
    return boulder(1.8, 1.70)


def boulder_b():
    return boulder(3.6, 1.20)


def submerged_a():
    return submerged_rock(2.2, 2.1)


def submerged_b():
    return submerged_rock(4.5, 1.5)
