"""Save the selected NW05 horizon settings onto L_NW05_Horizon only."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW05_Horizon"
REPORT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW05" / "apply_nw05.txt"
LINES = []

# Lightweight review map. Do not copy these values onto NW01 or later maps.
# The original 4 km / 8192 experiment remains in captures and archive_4km_8192.
ZONE_EXTENT = 204800.0
RT_RESOLUTION = 4096
TILE_SIZE = 2400.0
TESSELLATION = 6
LOD_SCALE = 1.0
FAR_EXTENT = 4000000.0


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def main():
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    zone = next(actor for actor in actors if isinstance(actor, ue.WaterZone))
    ocean = next(actor for actor in actors if isinstance(actor, ue.WaterBodyOcean))
    body = ocean.get_water_body_component()
    mesh = zone.get_editor_property("WaterMesh")

    extent = ue.Vector2D(ZONE_EXTENT, ZONE_EXTENT)
    zone.set_editor_property("zone_extent", extent)
    body.set_editor_property("ocean_extents", extent)
    body.call_method("FillWaterZoneWithOcean")
    try:
        zone.call_method("SetRenderTargetResolution", (ue.IntPoint(RT_RESOLUTION, RT_RESOLUTION),))
    except Exception:
        zone.set_editor_property("render_target_resolution", ue.IntPoint(RT_RESOLUTION, RT_RESOLUTION))
    mesh.set_editor_property("tile_size", TILE_SIZE)
    mesh.set_editor_property("tessellation_factor", TESSELLATION)
    mesh.set_editor_property("lod_scale", LOD_SCALE)
    mesh.set_editor_property("far_distance_mesh_extent", FAR_EXTENT)
    try:
        zone.call_method("ForceUpdateWaterInfoTexture")
    except Exception as exc:
        log(f"ForceUpdateWaterInfoTexture failed: {exc}")

    log(f"zone_extent={zone.get_editor_property('zone_extent')}")
    log(f"ocean_extents={body.get_editor_property('ocean_extents')}")
    log(f"render_target_resolution={zone.get_editor_property('render_target_resolution')}")
    log(f"tile_size={mesh.get_editor_property('tile_size')}")
    log(f"tessellation_factor={mesh.get_editor_property('tessellation_factor')}")
    log(f"lod_scale={mesh.get_editor_property('lod_scale')}")
    log(f"far_distance_mesh_extent={mesh.get_editor_property('far_distance_mesh_extent')}")
    if not ue.EditorLoadingAndSavingUtils.save_map(ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world(), MAP_PATH):
        raise RuntimeError("Could not save " + MAP_PATH)
    log("NW05 applied and saved: " + MAP_PATH)
    log("NW01 and later maps were not modified")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log("ERROR " + str(exc))
        REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
        raise
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
