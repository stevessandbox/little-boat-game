"""Dump NW01 ocean bounds and spline polyline. Does not modify WaterLab assets."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "diag_nw01_bounds.txt"


def log(lines, text):
    lines.append(str(text))
    ue.log(str(text))


def main():
    lines = []
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    zone = next(a for a in actors if isinstance(a, ue.WaterZone))
    ocean = next(a for a in actors if isinstance(a, ue.WaterBodyOcean))
    body = ocean.get_water_body_component()
    origin, extent = ocean.get_actor_bounds(False)
    log(lines, f"ocean.actor_bounds origin={origin} extent={extent}")
    try:
        log(lines, f"body.bounds={body.bounds}")
    except Exception as exc:
        log(lines, f"body.bounds failed: {exc}")
    for name in ("ocean_extents", "collision_extents", "saved_zone_location", "center_on_water_zone"):
        try:
            log(lines, f"body.{name}={body.get_editor_property(name)}")
        except Exception as exc:
            log(lines, f"body.{name} failed: {exc}")
    spline = body.get_water_spline()
    log(lines, f"spline.closed={spline.is_closed_loop()} points={spline.get_number_of_spline_points()}")
    try:
        polyline = spline.convert_spline_to_poly_line(ue.SplineCoordinateSpace.WORLD, 100.0)
        log(lines, f"polyline={polyline}")
    except Exception as exc:
        log(lines, f"convert_spline_to_poly_line failed: {exc}")
        try:
            points = []
            spline.convert_spline_to_poly_line(ue.SplineCoordinateSpace.WORLD, 100.0, points)
            log(lines, f"polyline_out={points}")
        except Exception as exc2:
            log(lines, f"polyline out-param failed: {exc2}")
    zone_origin, zone_extent = zone.get_actor_bounds(False)
    log(lines, f"zone.actor_bounds origin={zone_origin} extent={zone_extent}")
    log(lines, f"zone.zone_extent={zone.get_editor_property('zone_extent')}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Wrote " + str(OUT))


if __name__ == "__main__":
    main()
