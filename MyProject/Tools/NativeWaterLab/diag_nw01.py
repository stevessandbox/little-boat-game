"""Record NW01 native Water configuration. Does not modify WaterLab assets."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "diag_nw01.txt"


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
            try:
                log(lines, f"  render_target_resolution={actor.get_render_target_resolution()}")
            except Exception as exc:
                log(lines, f"  render_target_resolution failed: {exc}")
            mesh = actor.get_editor_property("WaterMesh")
            for name in ("tile_size", "tessellation_factor", "lod_scale", "force_collapse_density_level", "far_distance_mesh_extent"):
                try:
                    log(lines, f"  mesh.{name}={mesh.get_editor_property(name)}")
                except Exception as exc:
                    log(lines, f"  mesh.{name} failed: {exc}")
        if isinstance(actor, ue.WaterBodyOcean):
            body = actor.get_water_body_component()
            log(lines, f"  material={body.get_water_material()}")
            waves = actor.get_editor_property("WaterWaves")
            log(lines, f"  waves={waves} class={waves.get_class().get_name() if waves else None}")
            try:
                log(lines, f"  ocean_extents={body.get_editor_property('ocean_extents')}")
            except Exception as exc:
                log(lines, f"  ocean_extents failed: {exc}")
            try:
                log(lines, f"  shape_dilation={body.get_editor_property('shape_dilation')}")
            except Exception as exc:
                log(lines, f"  shape_dilation failed: {exc}")
            try:
                log(lines, f"  static_mesh_material={body.get_water_static_mesh_material()}")
            except Exception as exc:
                log(lines, f"  static_mesh_material failed: {exc}")
            spline = body.get_water_spline() if hasattr(body, "get_water_spline") else None
            if spline:
                log(lines, f"  island_spline_points={spline.get_number_of_spline_points()} closed={spline.is_closed_loop()}")
                for i in range(spline.get_number_of_spline_points()):
                    loc = spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.WORLD)
                    log(lines, f"  island_spline[{i}]=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
            inner = waves.get_water_waves() if waves and hasattr(waves, "get_water_waves") else None
            if inner is None and waves:
                try:
                    asset = waves.get_editor_property("WaterWavesAsset")
                    log(lines, f"  waves_asset={asset}")
                    inner = asset.get_editor_property("WaterWaves") if asset else None
                except Exception as exc:
                    log(lines, f"  waves asset lookup failed: {exc}")
            if inner:
                generator = inner.get_editor_property("gerstner_wave_generator")
                log(lines, f"  generator={generator}")
                if generator:
                    for name in (
                        "num_waves", "min_wavelength", "max_wavelength", "min_amplitude", "max_amplitude",
                        "wind_angle_deg", "direction_angular_spread_deg", "small_wave_steepness",
                        "large_wave_steepness",
                    ):
                        try:
                            log(lines, f"  generator.{name}={generator.get_editor_property(name)}")
                        except Exception:
                            pass
                try:
                    log(lines, f"  max_wave_height={inner.get_editor_property('max_wave_height')}")
                    generated = inner.get_editor_property("gerstner_waves")
                    log(lines, f"  generated_waves={len(generated) if generated is not None else None}")
                except Exception as exc:
                    log(lines, f"  generated dump failed: {exc}")
        if isinstance(actor, ue.DirectionalLight):
            light = actor.get_component_by_class(ue.DirectionalLightComponent)
            log(lines, f"  intensity={light.get_editor_property('intensity')} source_angle={light.get_editor_property('light_source_angle')}")
        if isinstance(actor, ue.PostProcessVolume):
            settings = actor.get_editor_property("settings")
            log(lines, f"  exposure_min={settings.get_editor_property('auto_exposure_min_brightness')} max={settings.get_editor_property('auto_exposure_max_brightness')}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
