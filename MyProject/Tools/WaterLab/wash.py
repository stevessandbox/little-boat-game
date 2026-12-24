"""Extract a shoreline wash mesh from a generated shelf. Coordinates are metres."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
import coast


# Inland of the highest expected run-up, and far enough offshore to overlap
# the lagoon. The wash follows this height band along the exposed beach.
Z_MIN = -0.95
Z_MAX = 0.68
# Keep the extracted band on the winding waterline. These margins contain
# the measured swash corridor and reject inland meadow or deep open water.
SEAWARD_M = 11.0
INLAND_M = 7.0
# Small lift keeps the inland film from z-fighting the shelf. At and seaward of
# the waterline the material drapes the mesh onto the published lagoon surface,
# so this lift must not appear as a floating sheet at the connection.
# Coverage uses ShoreFilmCm in the wash material; keep this lift smaller than
# that film so the sheet stays on the beach instead of hovering above it.
# Sand and the lagoon do not write CustomDepth. Rocks, grass, pines, the pier and the boat do.
LIFT_M = 0.015


def waterline_x(y, water_z=0.0):
    """Mean-water crossing of coast.height along +X. The beach has one shore."""
    guess = coast.shore(y)
    lo, hi = guess - 8.0, guess + 8.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if coast.height(mid, y) > water_z:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def wash_band(shelf, lift_m=LIFT_M, z_min=Z_MIN, z_max=Z_MAX,
              seaward_m=SEAWARD_M, inland_m=INLAND_M):
    """Copy shelf triangles that meet the swash band along the exposed shore."""
    mesh = coast.Mesh()
    remap = {}
    for tri in shelf.triangles:
        pts = [shelf.points[i] for i in tri]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        if max(zs) < z_min or min(zs) > z_max:
            continue
        waterline = waterline_x(sum(ys) / 3.0)
        if max(xs) < waterline - seaward_m or min(xs) > waterline + inland_m:
            continue
        ids = []
        for i in tri:
            if i not in remap:
                remap[i] = len(mesh.points)
                x, y, z = shelf.points[i]
                mesh.vertex((x, y, z + lift_m), shelf.colors[i], shelf.uvs[i])
            ids.append(remap[i])
        mesh.triangles.append(tuple(ids))
    if not mesh.triangles:
        raise ValueError("wash band extracted no triangles")
    return mesh


def matches_shelf(wash, shelf, lift_m=LIFT_M):
    """True when every wash vertex is a lifted copy of a shelf sample."""
    lookup = {(round(x, 6), round(y, 6), round(z, 6)) for x, y, z in shelf.points}
    return all((round(x, 6), round(y, 6), round(z - lift_m, 6)) in lookup
               for x, y, z in wash.points)


def scene_shelf_and_rocks():
    rocks = []
    shelf = None
    for name, shape, placements in coast.scene(living=True, shoreline_detail=True):
        if name == "Shelf":
            shelf = shape
        elif name == "Rock":
            rocks.extend(placements)
    if shelf is None:
        raise ValueError("living scene has no shelf")
    return shelf, rocks


if __name__ == "__main__":
    shelf, rocks = scene_shelf_and_rocks()
    wash = wash_band(shelf)
    zs = [p[2] - LIFT_M for p in wash.points]
    xs = [p[0] for p in wash.points]
    ys = [p[1] for p in wash.points]
    print(f"shelf {len(shelf.points)} verts {len(shelf.triangles)} tris")
    print(f"wash {len(wash.points)} verts {len(wash.triangles)} tris")
    print(f"wash bounds x {min(xs):.3f}..{max(xs):.3f} y {min(ys):.3f}..{max(ys):.3f}")
    print(f"wash beach z {min(zs):.3f} .. {max(zs):.3f} m, lift {LIFT_M * 100:.1f} cm")
    print(f"rocks {len(rocks)}")
    if not matches_shelf(wash, shelf):
        raise SystemExit("wash vertices drifted from the shelf")
    print("wash mesh matches shelf: PASS")
