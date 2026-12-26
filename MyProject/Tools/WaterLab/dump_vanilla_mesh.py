"""Dump vanilla water mesh and info-mesh visibility."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "mesh.txt"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    lines = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if isinstance(actor, ue.WaterZone):
            mesh = actor.get_editor_property("water_mesh")
            lines.append(f"zone mesh={mesh}")
            if mesh:
                for name in (
                    "visible", "hidden_in_game", "tile_size", "tessellation_factor",
                    "lod_scale", "far_distance_mesh_extent", "far_distance_material",
                    "material",
                ):
                    try:
                        lines.append(f"  {name}={mesh.get_editor_property(name)}")
                    except Exception as exc:
                        lines.append(f"  {name}=error:{exc}")
                origin, extent = actor.get_actor_bounds(False)
                lines.append(f"  bounds origin={origin} extent={extent}")
        if isinstance(actor, (ue.WaterBodyOcean, ue.WaterBodyLake, ue.WaterBodyRiver)):
            component = actor.get_water_body_component()
            lines.append(actor.get_actor_label())
            for name in ("visible", "hidden_in_game", "water_material"):
                try:
                    lines.append(f"  {name}={component.get_editor_property(name)}")
                except Exception as exc:
                    lines.append(f"  {name}=error:{exc}")
            for child in actor.get_components_by_class(ue.ActorComponent):
                cname = child.get_class().get_name()
                vis = "?"
                hid = "?"
                try:
                    vis = child.is_visible()
                except Exception:
                    pass
                try:
                    hid = child.get_editor_property("hidden_in_game")
                except Exception:
                    pass
                lines.append(f"  comp {child.get_name()} class={cname} visible={vis} hidden_in_game={hid}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Vanilla mesh dump written")


main()
