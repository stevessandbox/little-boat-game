"""Dump NW01 water-mesh readiness. Does not modify WaterLab assets."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "diag_nw01_mesh.txt"


def log(lines, text):
    lines.append(str(text))
    ue.log(str(text))


def prop(obj, name):
    try:
        return obj.get_editor_property(name)
    except Exception as exc:
        return f"<{exc}>"


def main():
    lines = []
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    zone = next((a for a in actors if isinstance(a, ue.WaterZone)), None)
    ocean = next((a for a in actors if isinstance(a, ue.WaterBodyOcean)), None)
    log(lines, f"zone={zone} ocean={ocean}")
    if zone:
        mesh = zone.get_editor_property("WaterMesh")
        log(lines, f"mesh.enabled={mesh.is_enabled() if hasattr(mesh, 'is_enabled') else prop(mesh, 'bIsEnabled')}")
        for name in (
            "tile_size", "tessellation_factor", "lod_scale", "far_distance_mesh_extent",
            "far_distance_material", "force_collapse_density_level", "b_use_far_mesh_without_ocean",
        ):
            log(lines, f"mesh.{name}={prop(mesh, name)}")
        log(lines, f"zone.render_target_resolution={prop(zone, 'render_target_resolution')}")
        log(lines, f"zone.local_tessellation_extent={prop(zone, 'local_tessellation_extent')}")
        log(lines, f"zone.enable_local_only_tessellation={prop(zone, 'enable_local_only_tessellation')}")
        try:
            log(lines, f"zone.water_info_texture={zone.get_water_info_texture()}")
        except Exception as exc:
            log(lines, f"zone.water_info_texture failed: {exc}")
        try:
            bodies = []
            zone.for_each_water_body_component(lambda body: bodies.append(body) or True)
            log(lines, f"zone.water_bodies={len(bodies)}")
        except Exception as exc:
            log(lines, f"zone.for_each_water_body_component failed: {exc}")
    if ocean:
        body = ocean.get_water_body_component()
        log(lines, f"ocean.water_zone={body.get_water_zone() if hasattr(body, 'get_water_zone') else prop(body, 'owning_water_zone')}")
        spline = body.get_water_spline() if hasattr(body, "get_water_spline") else None
        if spline:
            log(lines, f"spline.points={spline.get_number_of_spline_points()} segments={spline.get_number_of_spline_segments()} closed={spline.is_closed_loop()}")
            for i in range(spline.get_number_of_spline_points()):
                loc = spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.LOCAL)
                log(lines, f"  spline[{i}]=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
        info = None
        try:
            info = body.get_water_info_mesh_component()
        except Exception as exc:
            log(lines, f"info mesh lookup failed: {exc}")
        if info:
            mesh_asset = info.get_static_mesh() if hasattr(info, "get_static_mesh") else prop(info, "static_mesh")
            log(lines, f"info_mesh={info} static_mesh={mesh_asset}")
            if mesh_asset and not isinstance(mesh_asset, str):
                try:
                    log(lines, f"info_mesh.lods={mesh_asset.get_num_lods()} bounds={mesh_asset.get_bounds()}")
                except Exception as exc:
                    log(lines, f"info_mesh bounds failed: {exc}")
        else:
            log(lines, "info_mesh=None")
        for name in (
            "affects_landscape", "affects_water_mesh", "affects_water_info",
            "water_body_index", "overlap_material_priority", "target_wave_mask_depth",
            "max_wave_height_offset", "shape_dilation",
        ):
            log(lines, f"body.{name}={prop(body, name)}")
        try:
            log(lines, f"body.should_generate_water_mesh_tile={body.should_generate_water_mesh_tile()}")
        except Exception as exc:
            log(lines, f"should_generate_water_mesh_tile failed: {exc}")
        try:
            log(lines, f"body.water_material_instance={body.get_water_material_instance()}")
        except Exception as exc:
            log(lines, f"water_material_instance failed: {exc}")
    for actor in actors:
        terrain = actor.get_component_by_class(ue.WaterTerrainComponent)
        if terrain:
            log(lines, f"terrain on '{actor.get_actor_label()}' {terrain}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
