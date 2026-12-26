"""Dump ocean extents, spline bounds and a merged-height grid."""
from pathlib import Path

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "extents.txt"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    lines = []
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    landscape = None
    for actor in actors:
        if isinstance(actor, ue.Landscape):
            landscape = actor
        if isinstance(actor, ue.WaterZone):
            lines.append(f"zone_extent={actor.get_editor_property('zone_extent')}")
            lines.append(f"zone_loc={actor.get_actor_location()}")
        if isinstance(actor, (ue.WaterBodyOcean, ue.WaterBodyLake, ue.WaterBodyRiver)):
            component = actor.get_water_body_component()
            spline = component.get_water_spline()
            lines.append(f"{actor.get_actor_label()} loc={actor.get_actor_location()}")
            for name in ("ocean_extents", "collision_extents", "channel_depth", "curve_settings"):
                try:
                    lines.append(f"  {name}={component.get_editor_property(name)}")
                except Exception as exc:
                    lines.append(f"  {name}=error:{exc}")
            count = spline.get_number_of_spline_points()
            for i in range(count):
                world = spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.WORLD)
                lines.append(f"  spline[{i}]={world}")
            origin, extent = actor.get_actor_bounds(False)
            lines.append(f"  bounds origin={origin} extent={extent}")
    if landscape:
        subsystem = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
        resolution = subsystem.get_landscape_resolution(landscape)
        heights = list(subsystem.get_heightmap_data(landscape, ""))
        loc = landscape.get_actor_location()
        scale = landscape.get_actor_scale3d()
        lines.append("merged_grid_m:")
        for y_m in range(-240, 241, 40):
            row = []
            for x_m in range(-240, 241, 40):
                ix = int(round((x_m * 100.0 - loc.x) / scale.x))
                iy = int(round((y_m * 100.0 - loc.y) / scale.y))
                ix = max(0, min(resolution.x - 1, ix))
                iy = max(0, min(resolution.y - 1, iy))
                row.append(f"{heights[iy * resolution.x + ix]:7.0f}")
            lines.append(f"y={y_m:4d} " + " ".join(row))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Vanilla extents written")


main()
