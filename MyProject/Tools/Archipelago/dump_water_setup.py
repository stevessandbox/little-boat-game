"""Editor dump of ocean/zone setup. Does not save."""
from pathlib import Path

import unreal as ue

MAP = "/Game/Archipelago/Prototype01/L_Archipelago_01"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "Archipelago" / "Prototype01" / "water_setup.txt"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
        raise RuntimeError("Could not load " + MAP)
    lines = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        label = actor.get_actor_label()
        if label not in ("Water | Ocean", "Water | Zone", "Landscape | Archipelago"):
            continue
        lines.append("ACTOR " + label + " class=" + actor.get_class().get_name())
        if label == "Water | Ocean":
            component = actor.get_water_body_component()
            for prop in (
                "ocean_extents", "collision_extents", "affects_landscape",
                "water_material", "target_wave_mask_depth",
            ):
                try:
                    lines.append("  " + prop + "=" + str(component.get_editor_property(prop)))
                except Exception as exc:
                    lines.append("  " + prop + " err=" + str(exc))
            spline = component.get_water_spline()
            lines.append("  spline_points=" + str(spline.get_number_of_spline_points()))
            if spline.get_number_of_spline_points():
                p0 = spline.get_location_at_spline_point(0, ue.SplineCoordinateSpace.WORLD)
                lines.append("  spline0=({0:.1f},{1:.1f},{2:.1f})".format(p0.x, p0.y, p0.z))
            for mesh_name in ("water_info_mesh_component", "dilated_water_info_mesh_component"):
                try:
                    mesh = component.get_editor_property(mesh_name)
                    lines.append("  {0} visible={1} hidden_in_game={2}".format(
                        mesh_name, mesh.is_visible(), mesh.get_editor_property("hidden_in_game")))
                except Exception as exc:
                    lines.append("  " + mesh_name + " err=" + str(exc))
        if label == "Water | Zone":
            for prop in (
                "zone_extent", "render_target_resolution", "auto_include_landscapes_as_terrain",
                "capture_z_offset", "owned_water_bodies",
            ):
                try:
                    lines.append("  " + prop + "=" + str(actor.get_editor_property(prop)))
                except Exception as exc:
                    lines.append("  " + prop + " err=" + str(exc))
            mesh = actor.get_editor_property("water_mesh")
            lines.append("  water_mesh=" + str(mesh))
            if mesh:
                lines.append("  water_mesh_visible=" + str(mesh.is_visible()))
        if label == "Landscape | Archipelago":
            lines.append("  material=" + str(actor.get_editor_property("landscape_material")))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Archipelago water setup dumped")


main()
