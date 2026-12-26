"""Tern: a small clinker dinghy. Authoring units are cm; +X bow, +Y starboard, Z=0 waterline."""
from dataclasses import dataclass
from math import cos, sin, pi


def tint(rgb, factor):
    return tuple(c * factor for c in rgb)


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


# Linear colours. The golden cut edges, pale boot stripe and teal sheer are
# shared between the boat and blades, including the small painted end details.
OAK = (.51, .205, .058)
HONEY = (.75, .384, .124)
WALNUT = (.21, .065, .028)
TAR = (.043, .021, .019)
TEAL = (.012, .195, .219)
INK = (.012, .053, .080)
IVORY = (.95, .79, .48)
BRASS = (.92, .49, .095)
RED = (.72, .079, .024)


class Mesh:
    """Each loft is a closed solid. Keep indices shared for collision and split at render facets."""
    def __init__(self):
        self.points = []
        self.faces = []

    def loft(self, rings, color, edges=None):
        n = len(rings[0])
        start = len(self.points)
        for ring in rings:
            assert len(ring) == n
            self.points.extend(ring)
        faces = []
        for j in range(len(rings)-1):
            for i in range(n):
                a = start + j*n + i
                b = start + j*n + (i+1) % n
                paint = edges.get(i, color) if edges else color
                faces.append(((a, b, b+n, a+n), paint))
        end = start + (len(rings)-1)*n
        for i in range(1, n-1):
            faces.append(((start, start+i+1, start+i), color))
            faces.append(((end, end+i, end+i+1), color))
        # Mirroring port/starboard reverses the orientation. Check signed
        # volume once per solid rather than relying on a two-sided material.
        volume = 0
        for face, _ in faces:
            a, b, c, *rest = (self.points[k] for k in face)
            volume += dot(a, cross(b, c))
            if rest:
                volume += dot(a, cross(c, rest[0]))
        if abs(volume) < .0001:
            raise ValueError("Collapsed loft")
        for face, paint in faces:
            self.faces.append((face if volume > 0 else face[::-1], paint))

    def lathe(self, axis, origin, profile, color, sides=10):
        # Profiles are (station, radius[, second radius]) about a principal axis.
        rings = []
        for t, r, *ry in profile:
            ring = []
            for i in range(sides):
                angle = 2*pi*i/sides
                p = list(origin)
                p[axis] += t
                p[(axis+1) % 3] += r*cos(angle)
                p[(axis+2) % 3] += (ry[0] if ry else r)*sin(angle)
                ring.append(tuple(p))
            rings.append(ring)
        self.loft(rings, color)

    def triangles(self):
        for face, color in self.faces:
            for i in range(1, len(face)-1):
                yield (face[0], face[i], face[i+1]), color


def bevel(y, z, w, h, b):
    """Eight-sided plank section, centred at y,z."""
    l, r, low, high = y-w/2, y+w/2, z-h/2, z+h/2
    return [(l+b, low), (r-b, low), (r, low+b), (r, high-b),
            (r-b, high), (l+b, high), (l, high-b), (l, low+b)]


def board(mesh, x, y, z, length, width, thick, paint, transverse=False):
    rings = []
    for d in (-length/2, length/2):
        rings.append([(x+v, y+d, z+h) if transverse else (x+d, y+v, z+h)
                      for v, h in bevel(0, 0, width, thick, min(.75, thick*.24))])
    mesh.loft(rings, paint, {3: tint(paint, 1.18), 5: tint(paint, 1.18), 0: WALNUT})


@dataclass(frozen=True)
class Rowboat:
    length: float = 400
    beam: float = 164
    depth: float = 68

    def __post_init__(self):
        for name, lo, hi in (("length", 340, 460), ("beam", 145, 185), ("depth", 60, 80)):
            if not lo <= getattr(self, name) <= hi:
                raise ValueError(f"{name} must be {lo}–{hi} cm")

    def station(self, s, h, breadth):
        """Normalised run -1..1, height fraction, half-breadth fraction."""
        bow = max(s, 0)
        sheer = .19*s*s + .165*bow**4
        rocker = .16*s*s + .25*bow**4
        width = 1 - .39*s*s - .56*bow**3
        x = self.length*.5*s*(1 - (1-h)*(.045+.065*bow**4))
        z = self.depth*(-.34 + rocker + h*(1+sheer-rocker))
        return x, self.beam*.5*width*breadth, z

    # Chine, bilge and flared topsides; the same stations drive the physics envelope.
    section = ((0, .22), (.12, .53), (.27, .73), (.43, .845),
               (.59, .918), (.755, .967), (.825, .98), (1, 1))

    def proxy(self):
        mesh = Mesh()
        rings = []
        for s in (-1, -.65, -.3, 0, .35, .62, .83, 1):
            half = [self.station(s, *self.section[k]) for k in (0, 2, 4, 7)]
            rings.append(half + [(x, -y, z) for x, y, z in reversed(half)])
        mesh.loft(rings, TAR)
        return mesh

    def hull(self):
        mesh = Mesh()
        stations = [i/14 for i in range(-14, 15)]
        colors = [INK, WALNUT, (.33, .102, .036), (.47, .167, .044), OAK, IVORY, TEAL]
        for side in (-1, 1):
            # Overlap the bevels slightly; leave a dark reveal under each strake.
            for k, ((h, b), (hh, bb)) in enumerate(zip(self.section, self.section[1:])):
                rings = []
                for s in stations:
                    x, y, z = self.station(s, h, b)
                    u, v, w = self.station(s, hh, bb)
                    inner = min(3.3, .74*y)
                    rings.append([(x, side*(y-inner), z-.18), (x, side*(y+.65), z-.18),
                                  (x, side*(y+1.55), z+.65), (u, side*v, w+.14),
                                  (u, side*(v-min(3.3, .74*v)), w+.14)])
                mesh.loft(rings, colors[k], {0: TAR, 1: tint(colors[k], .58),
                                             3: WALNUT, 4: tint(OAK, .58+.058*k)})
            # Rolled rubbing rail with a lighter bevel.
            rail = []
            for s in stations:
                x, y, z = self.station(s, 1, 1)
                rail.append([(x, side*v, w) for v, w in bevel(y-.9, z+.55, 8, 4.7, 1.1)])
            mesh.loft(rail, WALNUT, {3: HONEY, 4: OAK, 5: HONEY})
            for j in range(-12, 13, 3):
                s = j/14
                x, y, z = self.station(s, .92, .991)
                mesh.lathe(1, (x, side*y, z), [(-1*side, 1.15), (1.7*side, 1.15),
                                                (2.15*side, .72)], BRASS, 8)
            # Bent inner frames reach from the bottom to the underside of the rail.
            for s in (-.83, -.61, -.36, -.12, .14, .39, .62, .78):
                rings = []
                for h, b in self.section:
                    x, y, z = self.station(s, h, b)
                    rings.append([(x+dx, side*(y+dy), z) for dx, dy in
                                  ((-2.4, -2), (2.4, -2), (2.4, -6), (-2.4, -6))])
                mesh.loft(rings, WALNUT, {2: tint(OAK, .82)})

        # Bottom, keel and transverse plank closures at the transom and stem.
        bottom, keel = [], []
        for s in stations:
            x, y, z = self.station(s, 0, .22)
            bottom.append([(x, v, z+h) for v, h in ((-y-1, 0), (y+1, 0), (y+1, 4), (-y-1, 4))])
            keel.append([(x, v, z+h) for v, h in bevel(0, -1, 7, 6, 1)])
        mesh.loft(bottom, WALNUT)
        mesh.loft(keel, INK)
        for end in (-1, 1):
            rings = []
            for h, b in self.section:
                x, y, z = self.station(end, h, b)
                y += 1.4
                rings.append([(x+end*dx, v, z) for dx, v in
                              ((-4, -y), (1, -y), (1, y), (-4, y))])
            mesh.loft(rings, WALNUT, {1: OAK if end < 0 else TEAL})
        x, y, z = self.station(-1, 1, 1)
        board(mesh, x+1, 0, z+.55, 2*y+4, 7, 4.8, OAK, True)
        stem = []
        for h in (0, .43, 1, 1.09):
            x, _, z = self.station(1, h, 1)
            stem.append([(x+dx, v, z) for dx, v in bevel(0, 0, 9, 11, 1.5)])
        mesh.loft(stem, WALNUT, {1: HONEY, 2: OAK, 3: HONEY})
        self.interior(mesh)
        return mesh

    def inside_width(self, x, z):
        """Half-width at a seat corner, allowing for rake, rocker and plank thickness."""
        s = x*2/self.length
        for _ in range(5):
            _, _, bottom = self.station(s, 0, 1)
            _, _, rail = self.station(s, 1, 1)
            h = (z-bottom)/(rail-bottom)
            s += (x-self.station(s, h, 1)[0])*2/self.length
        for (low, a), (high, b) in zip(self.section, self.section[1:]):
            if low <= h <= high:
                breadth = a+(b-a)*(h-low)/(high-low)
                return self.station(s, h, breadth)[1]-3.3
        raise ValueError("Seat outside hull")

    def interior(self, mesh):
        d, l, b = self.depth, self.length, self.beam
        # Floor bearers tie the slats into the bottom, clear of the outer skin.
        for s in (-.49, -.12, .29):
            x, _, bottom = self.station(s, 0, .22)
            top = -.057*d-1.7
            rings = []
            for z, width in ((bottom+3, b*.16), (top, b*.49)):
                rings.append([(x+dx, side*width/2, z) for dx, side in
                              ((-3, -1), (3, -1), (3, 1), (-3, 1))])
            mesh.loft(rings, WALNUT)
        # Shorter outboard floorboards follow the narrowing bilge.
        for j in range(-4, 5):
            n = abs(j)/4
            aft, fore = -.41+.13*n*n, .33-.14*n*n
            board(mesh, l*(aft+fore)/2, j*b*.054, -.057*d, l*(fore-aft),
                  b*.054-.65, 3.8, tint(OAK, .74+.12*cos(2.6*j)))
        for s in (-.69, -.07, .485):
            z = .405*d
            for i in (-1, 1):
                x = l*.5*s + i*7.3
                paint = tint(HONEY, .91+i*.075)
                rings = []
                for side in (-1, 1):
                    rings.append([(x+u, side*(self.inside_width(x+u, z+v)+1), z+v)
                                  for u, v in bevel(0, 0, 14, 4.4, .75)])
                mesh.loft(rings, paint, {3: tint(paint, 1.18), 5: tint(paint, 1.18), 0: WALNUT})
                y = self.inside_width(x, z)
                for side in (-1, 1):
                    mesh.lathe(2, (x, side*(y-12), z), [(2, 1.25), (2.4, 1.25)], WALNUT, 8)
                    mesh.lathe(2, (x, side*(y-12), z), [(2.35, .74), (2.55, .74)], BRASS, 8)
                # Fine, tapered grain marks in the exposed tops of the thwarts.
                for k in (-1, 1):
                    mesh.loft([[(x+k*3+u+sin(t*4+k)*.6, t*y, z+v) for u, v in
                                ((-a, 2.16), (a, 2.16), (a, 2.24), (-a, 2.24))]
                               for t, a in ((-.68, .04), (-.25, .23), (.23, .17), (.59, .03))],
                              tint(OAK, 1.07))
            for side in (-1, 1):
                rings = []
                for x in (l*.5*s-16, l*.5*s, l*.5*s+16):
                    rings.append([(x, side*(self.inside_width(x, h)+u), h)
                                  for u, h in bevel(-3, z-5.1, 8, 6.2, .75)])
                mesh.loft(rings, WALNUT)
                # Land on a full-length inner slat even at the aft bench.
                mesh.lathe(2, (l*.5*s, side*b*.108, 0),
                           [(-.06*d, 3.5), (z-4, 3.5), (z-2, 5.5)], WALNUT, 8)
        # A small fan-shaped foredeck and a mooring post wrapped with line.
        for j in range(6):
            rings = []
            for s in (.69+j*.05, .69+(j+1)*.05-.0018):
                x, y, z = self.station(s, 1, 1)
                y = max(2, y-2)
                rings.append([(x, v, z+h) for v, h in ((-y, -5), (y, -5), (y, 0), (-y, 0))])
            mesh.loft(rings, tint(OAK, 1+.12*cos(j*4)), {2: tint(HONEY, .9+.09*cos(j*4))})
        x, _, z = self.station(.79, 1, 1)
        mesh.lathe(2, (x, 0, z), [(-5, 4), (10, 4), (11, 6), (14, 6), (15, 5)], TEAL)
        for j in range(3):
            mesh.lathe(2, (x, 0, z), [(4+j*1.7, 4.4), (4.8+j*1.7, 5),
                                        (5.6+j*1.7, 4.4)], IVORY, 14)
        for side in (-1, 1):
            x, y, z = self.lock()
            mesh.lathe(2, (x, side*y, z), [(-13, 4.4), (-9, 4.4), (-8, 2.1),
                                            (-4, 2.1), (-2.7, 3.8)], BRASS)
            for sign in (-1, 1):
                mesh.lathe(2, (x+sign*3.75, side*(y+sign*2.7), z),
                           [(-4, 1.1), (3, 1.25), (4, 1.6), (5, 1.15)], BRASS, 8)

    def lock(self):
        x, y, z = self.station(.17, 1, 1)
        return x, y-1, z+11.8

    def oar(self):
        mesh = Mesh()
        # Local X runs outboard from the leather sleeve. One mesh, two pivots.
        grip = -.42*self.beam
        mesh.lathe(0, (0, 0, 0), [(grip, 1.7), (grip+1, 2.1), (grip+13, 1.9),
                                    (grip+16, 2.65), (10, 2.45), (93, 1.95)], HONEY, 12)
        mesh.lathe(0, (0, 0, 0), [(-9, 2.8), (9, 2.8)], WALNUT, 12)
        for x in (-10, 9):
            mesh.lathe(0, (0, 0, 0), [(x, 3.1), (x+1.4, 3.1)], BRASS, 12)
        for x, u, w, v, color in ((86, 103, 2.2, 7.2, OAK), (103, 133, 7.2, 9, TEAL),
                                   (133, 137, 9, 9, IVORY), (137, 146, 9, 9, RED),
                                   (146, 149, 9, 6.5, RED)):
            mesh.lathe(0, (0, 0, 0), [(x, w, 2.5-w*.14), (u, v, 2.5-v*.14)], color, 8)
        return mesh

    def pontoons(self):
        for s in (-.74, -.25, .23, .69):
            x, y, _ = self.station(s, .4, .62)
            for sign in (-1, 1):
                yield x, sign*y, -5, 34
