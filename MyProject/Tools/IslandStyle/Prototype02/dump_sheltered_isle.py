"""Read-only dump of the isolated Sheltered Isle Prototype 02 map."""
from pathlib import Path

import unreal as ue

MAP = "/Game/IslandStyle/Prototype02/L_ShelteredIsle"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype02" / "dump.txt"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
        raise RuntimeError("Could not load " + MAP)
    lines = ["map=" + MAP]
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    lines.append("actors=" + str(len(actors)))
    mesh_counts = {}
    for actor in actors:
        loc = actor.get_actor_location()
        lines.append("ACTOR {0} class={1} loc=({2:.1f},{3:.1f},{4:.1f})".format(
            actor.get_actor_label(), actor.get_class().get_name(), loc.x, loc.y, loc.z))
        if isinstance(actor, ue.StaticMeshActor):
            mesh = actor.static_mesh_component.static_mesh
            name = mesh.get_name() if mesh else "None"
            mesh_counts[name] = mesh_counts.get(name, 0) + 1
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
            try:
                lines.append("  render_target_resolution=" + str(actor.get_editor_property("render_target_resolution")))
            except Exception as exc:
                lines.append("  rt_err=" + str(exc))
        if actor.get_class().get_name() == "WaterBodyOcean":
            component = actor.get_water_body_component()
            lines.append("  material=" + str(component.get_water_material()))
            lines.append("  affects_landscape=" + str(component.get_editor_property("affects_landscape")))
            spline = component.get_water_spline()
            lines.append("  spline_points=" + str(spline.get_number_of_spline_points()))
            if spline.get_number_of_spline_points():
                p = spline.get_location_at_spline_point(0, ue.SplineCoordinateSpace.WORLD)
                lines.append("  spline0=({0:.1f},{1:.1f},{2:.1f})".format(p.x, p.y, p.z))
    lines.append("mesh_counts=" + str(mesh_counts))
    ocean_mi = ue.load_asset("/Game/IslandStyle/Prototype02/MI_Water_Ocean.MI_Water_Ocean")
    if ocean_mi:
        lines.append("ocean_mi scattering=" + str(ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(ocean_mi, "Scattering")))
        lines.append("ocean_mi absorption=" + str(ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(ocean_mi, "Absorption")))
        lines.append("ocean_mi albedo=" + str(ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(ocean_mi, "Water Albedo")))
    assets = ue.EditorAssetLibrary.list_assets("/Game/IslandStyle/Prototype02", recursive=True)
    lines.append("assets=" + str(len(assets)))
    for asset in assets:
        lines.append("ASSET " + asset)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("ShelteredIsle dump written")


if __name__ == "__main__":
    main()
