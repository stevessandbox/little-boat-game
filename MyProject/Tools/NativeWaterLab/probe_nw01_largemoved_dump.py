"""Dump large-moved island spline and water-info mesh bounds."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_IslandLargeMoved"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "island_variants" / "large_moved_dump.txt"
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
ocean = next(a for a in actors if isinstance(a, ue.WaterBodyOcean))
zone = next(a for a in actors if isinstance(a, ue.WaterZone))
body = ocean.get_water_body_component()
spline = body.get_water_spline()
log(f"ocean_loc={ocean.get_actor_location()}")
log(f"ocean_bounds={ocean.get_actor_bounds(False)}")
log(f"zone_extent={zone.get_editor_property('zone_extent')}")
log(f"ocean_extents={body.get_editor_property('ocean_extents')}")
log(f"spline_points={spline.get_number_of_spline_points()} closed={spline.is_closed_loop()}")
for i in range(spline.get_number_of_spline_points()):
    log(f"spline_world[{i}]={spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.WORLD)}")
    log(f"spline_local[{i}]={spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.LOCAL)}")
try:
    polyline = spline.convert_spline_to_poly_line(ue.SplineCoordinateSpace.WORLD, 100.0)
    log(f"polyline={polyline}")
except Exception as exc:
    log(f"polyline failed: {exc}")
    try:
        verts = []
        # Fallback: sample the spline densely.
        length = spline.get_spline_length()
        steps = 32
        for i in range(steps):
            verts.append(spline.get_location_at_distance_along_spline(length * i / steps, ue.SplineCoordinateSpace.WORLD))
        log(f"sampled={verts}")
    except Exception as exc2:
        log(f"sample failed: {exc2}")

for component in ocean.get_components_by_class(ue.StaticMeshComponent):
    mesh = component.static_mesh
    log(f"comp {component.get_name()} mesh={mesh}")
    if mesh:
        bounds = mesh.get_bounding_box()
        log(f"  bbox min={bounds.min} max={bounds.max}")

OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
ue.log("Wrote " + str(OUT))
