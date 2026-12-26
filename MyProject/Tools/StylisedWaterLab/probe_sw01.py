"""Probe the saved SW01 map. Does not save."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/StylisedWaterLab/L_SW01_StylisedWater"
REPORT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "StylisedWaterLab_SW01" / "probe_sw01.txt"
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
boat = next(actor for actor in actors if actor.get_actor_label() == "Boat | Placeholder")
ocean = next(actor for actor in actors if actor.get_actor_label() == "Ocean | Stylised")
log(f"boat loc={boat.get_actor_location()} rot={boat.get_actor_rotation()}")
log(f"ocean seconds={ocean.get_editor_property('simulation_seconds')}")
for component in boat.get_components_by_class(ue.StaticMeshComponent):
    mesh = component.static_mesh
    material = component.get_material(0)
    loc = component.get_world_location()
    scale = component.get_world_scale()
    log(
        f"{component.get_name()} mesh={mesh.get_name() if mesh else None} "
        f"mat={material.get_name() if material else None} "
        f"visible={component.is_visible()} "
        f"loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) "
        f"scale=({scale.x:.2f},{scale.y:.2f},{scale.z:.2f})"
    )
for component in ocean.get_components_by_class(ue.StaticMeshComponent):
    material = component.get_material(0)
    log(f"ocean {component.get_name()} mat={material.get_name() if material else None}")

REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
