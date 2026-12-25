"""Dump NW02 ocean spline, dilation and terrain components. Does not save."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW02_Shoreline"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "probe_spline.txt"
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
ocean = next(a for a in actors if isinstance(a, ue.WaterBodyOcean))
body = ocean.get_water_body_component()
spline = body.get_water_spline()
log(f"spline_points={spline.get_number_of_spline_points()} closed={spline.is_closed_loop()}")
log(f"shape_dilation={body.get_editor_property('shape_dilation')}")
for i in range(spline.get_number_of_spline_points()):
    loc = spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.WORLD)
    log(f"  spline[{i}] ({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")

for actor in actors:
    terrain = actor.get_component_by_class(ue.WaterTerrainComponent)
    if terrain:
        log(f"terrain '{actor.get_actor_label()}' {terrain.get_name()}")

info = next((c for c in ocean.get_components_by_class(ue.StaticMeshComponent) if c.get_name() == "WaterInfoMeshComponent"), None)
if info and info.static_mesh:
    bounds = info.static_mesh.get_bounding_box()
    log(f"info mesh bounds min=({bounds.min.x:.1f},{bounds.min.y:.1f},{bounds.min.z:.1f}) max=({bounds.max.x:.1f},{bounds.max.y:.1f},{bounds.max.z:.1f})")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
log("Wrote " + str(OUT))
