"""Dump water-zone ownership and render flags."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "zone.txt"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    lines = []
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    lines.append(f"world={world.get_path_name()}")
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if isinstance(actor, ue.WaterZone):
            lines.append("ZONE")
            for name in dir(actor):
                if "water" in name.lower() or "zone" in name.lower() or "bod" in name.lower():
                    lines.append(f"  attr {name}")
            for name in (
                "zone_extent", "render_target_resolution", "water_mesh",
                "owned_water_bodies", "water_bodies",
            ):
                try:
                    lines.append(f"  {name}={actor.get_editor_property(name)}")
                except Exception as exc:
                    lines.append(f"  {name}=error:{exc}")
        if isinstance(actor, (ue.WaterBodyOcean, ue.WaterBodyLake, ue.WaterBodyRiver)):
            component = actor.get_water_body_component()
            lines.append(actor.get_actor_label())
            for name in (
                "owning_water_zone", "water_zone_override", "affects_water_mesh",
                "affects_water_info", "water_body_index", "target_wave_mask_depth",
            ):
                try:
                    lines.append(f"  {name}={component.get_editor_property(name)}")
                except Exception as exc:
                    lines.append(f"  {name}=error:{exc}")
            if hasattr(component, "get_water_zone"):
                try:
                    lines.append(f"  get_water_zone={component.get_water_zone()}")
                except Exception as exc:
                    lines.append(f"  get_water_zone=error:{exc}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Vanilla zone dump written")


main()
