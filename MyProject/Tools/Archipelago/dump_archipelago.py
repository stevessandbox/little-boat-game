"""Read-only dump of the isolated archipelago map."""
from pathlib import Path

import unreal as ue

MAP = "/Game/Archipelago/Prototype01/L_Archipelago_01"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "Archipelago" / "Prototype01" / "dump.txt"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
        raise RuntimeError("Could not load " + MAP)
    lines = ["map=" + MAP]
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    lines.append("actors=" + str(len(actors)))
    for actor in actors:
        loc = actor.get_actor_location()
        lines.append("ACTOR {0} class={1} loc=({2:.1f},{3:.1f},{4:.1f})".format(
            actor.get_actor_label(), actor.get_class().get_name(), loc.x, loc.y, loc.z))
        if isinstance(actor, ue.Landscape) or "Landscape" in actor.get_class().get_name():
            origin, extent = actor.get_actor_bounds(False)
            lines.append("  bounds origin=({0:.1f},{1:.1f},{2:.1f}) extent=({3:.1f},{4:.1f},{5:.1f})".format(
                origin.x, origin.y, origin.z, extent.x, extent.y, extent.z))
            try:
                lines.append("  material=" + str(actor.get_editor_property("landscape_material")))
            except Exception as exc:
                lines.append("  material_err=" + str(exc))
        if actor.get_class().get_name() == "WaterZone":
            lines.append("  zone_extent=" + str(actor.get_editor_property("zone_extent")))
        if actor.get_class().get_name() == "WaterBodyOcean":
            component = actor.get_water_body_component()
            lines.append("  material=" + str(component.get_water_material()))
            lines.append("  affects_landscape=" + str(component.get_editor_property("affects_landscape")))
            try:
                info = component.get_water_surface_info_at_location(ue.Vector(0.0, 0.0, 0.0))
                lines.append("  query_origin=" + str(info))
            except Exception as exc:
                lines.append("  query_err=" + str(exc))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Archipelago dump written")


main()
