"""Record NW02 shoreline configuration. Does not modify WaterLab or NW01."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW02_Shoreline"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "diag_nw02.txt"


def log(lines, text):
    lines.append(str(text))
    ue.log(str(text))


def main():
    lines = []
    log(lines, f"engine={ue.SystemLibrary.get_engine_version()}")
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    log(lines, f"actor_count={len(actors)}")
    for actor in actors:
        loc = actor.get_actor_location()
        rot = actor.get_actor_rotation()
        log(lines, f"{actor.get_class().get_name()} '{actor.get_actor_label()}' loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) rot=({rot.pitch:.1f},{rot.yaw:.1f},{rot.roll:.1f})")
        if isinstance(actor, ue.CameraActor):
            log(lines, f"  fov={actor.camera_component.field_of_view}")
        if isinstance(actor, ue.WaterZone):
            log(lines, f"  zone_extent={actor.get_editor_property('zone_extent')}")
            mesh = actor.get_editor_property("WaterMesh")
            for name in ("tile_size", "tessellation_factor", "lod_scale", "far_distance_mesh_extent"):
                log(lines, f"  mesh.{name}={mesh.get_editor_property(name)}")
        if isinstance(actor, ue.WaterBodyOcean):
            body = actor.get_water_body_component()
            log(lines, f"  material={body.get_water_material()}")
            log(lines, f"  ocean_extents={body.get_editor_property('ocean_extents')}")
            log(lines, f"  shape_dilation={body.get_editor_property('shape_dilation')}")
            try:
                log(lines, f"  target_wave_mask_depth={body.get_editor_property('target_wave_mask_depth')}")
            except Exception as exc:
                log(lines, f"  target_wave_mask_depth failed: {exc}")
            spline = body.get_water_spline()
            log(lines, f"  island_spline_points={spline.get_number_of_spline_points()}")
            waves = actor.get_editor_property("WaterWaves")
            log(lines, f"  waves={waves}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Wrote " + str(OUT))


if __name__ == "__main__":
    main()
