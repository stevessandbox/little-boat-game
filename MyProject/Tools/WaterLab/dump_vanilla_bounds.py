"""Dump landscape and water-zone bounds for Water Info diagnosis."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "bounds.txt"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    lines = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if isinstance(actor, (ue.Landscape, ue.WaterZone, ue.WaterBodyOcean)):
            origin, extent = actor.get_actor_bounds(False)
            lines.append(
                f"{actor.get_actor_label()} loc={actor.get_actor_location()} "
                f"origin={origin} extent={extent} "
                f"z=[{origin.z - extent.z:.1f},{origin.z + extent.z:.1f}]"
            )
            if isinstance(actor, ue.WaterZone):
                for name in (
                    "auto_include_landscapes_as_terrain",
                    "capture_z_offset",
                    "water_height_extents",
                    "ground_z_min",
                ):
                    try:
                        lines.append(f"  {name}={actor.get_editor_property(name)}")
                    except Exception as exc:
                        lines.append(f"  {name}=error:{exc}")
            if isinstance(actor, ue.Landscape):
                lines.append(f"  material={actor.get_editor_property('landscape_material')}")
                try:
                    lines.append(f"  bounds={actor.get_actor_bounds(True)}")
                except Exception as exc:
                    lines.append(f"  bounds_true=error:{exc}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Vanilla bounds written")


main()
