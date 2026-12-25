"""Dump live native Water horizon settings. Does not save maps."""
from pathlib import Path
import sys

import unreal as ue


DEFAULT_MAP = "/Game/NativeWaterLab/L_NW01_Ocean"
command = ue.SystemLibrary.get_command_line()


def arg_value(flag, default):
    token = flag + "="
    index = command.find(token)
    if index < 0:
        return default
    rest = command[index + len(token):]
    return rest.split()[0].strip('"')


MAP_PATH = arg_value("-NW05Map", DEFAULT_MAP)
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW05" / (
    "probe_" + MAP_PATH.rsplit("/", 1)[-1] + ".txt")
OUT.parent.mkdir(parents=True, exist_ok=True)
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def try_prop(obj, names):
    for name in names:
        try:
            return name, obj.get_editor_property(name)
        except Exception:
            continue
    return None, None


def material_name(value):
    if value is None:
        return None
    try:
        return value.get_path_name()
    except Exception:
        return str(value)


def main():
    log(f"engine={ue.SystemLibrary.get_engine_version()}")
    log(f"map={MAP_PATH}")
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    log(f"actor_count={len(actors)}")
    for actor in actors:
        loc = actor.get_actor_location()
        rot = actor.get_actor_rotation()
        log(
            f"{actor.get_class().get_name()} '{actor.get_actor_label()}' "
            f"loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) "
            f"rot=({rot.pitch:.2f},{rot.yaw:.2f},{rot.roll:.2f})"
        )
        if isinstance(actor, ue.CameraActor):
            log(f"  fov={actor.camera_component.field_of_view}")
        if isinstance(actor, ue.WaterZone):
            log(f"  zone_extent={actor.get_editor_property('zone_extent')}")
            try:
                log(f"  zone_bounds={actor.get_zone_bounds()}")
            except Exception as exc:
                log(f"  zone_bounds failed: {exc}")
            for names in (
                ("render_target_resolution", "RenderTargetResolution"),
                ("enable_local_only_tessellation", "bEnableLocalOnlyTessellation"),
                ("local_tessellation_extent", "LocalTessellationExtent"),
            ):
                name, value = try_prop(actor, names)
                log(f"  {name or names[0]}={value}")
            mesh = actor.get_editor_property("WaterMesh")
            for names in (
                ("tile_size", "TileSize"),
                ("tessellation_factor", "TessellationFactor"),
                ("lod_scale", "LODScale"),
                ("force_collapse_density_level", "ForceCollapseDensityLevel"),
                ("far_distance_mesh_extent", "FarDistanceMeshExtent"),
                ("far_distance_material", "FarDistanceMaterial"),
                ("use_far_mesh_without_ocean", "bUseFarMeshWithoutOcean"),
            ):
                name, value = try_prop(mesh, names)
                if name is None:
                    log(f"  mesh.{names[0]} failed")
                elif "material" in names[0]:
                    log(f"  mesh.{name}={material_name(value)}")
                else:
                    log(f"  mesh.{name}={value}")
            try:
                log(f"  mesh.extent_in_tiles={mesh.get_extent_in_tiles()}")
            except Exception as exc:
                log(f"  mesh.extent_in_tiles failed: {exc}")
        if isinstance(actor, ue.WaterBodyOcean):
            body = actor.get_water_body_component()
            log(f"  material={material_name(body.get_water_material())}")
            name, value = try_prop(body, ("water_static_mesh_material", "WaterStaticMeshMaterial"))
            if name:
                log(f"  {name}={material_name(value)}")
            else:
                try:
                    log(f"  water_static_mesh_material={material_name(body.get_water_static_mesh_material())}")
                except Exception as exc:
                    log(f"  water_static_mesh_material failed: {exc}")
            for names in (
                ("ocean_extents", "OceanExtents"),
                ("shape_dilation", "ShapeDilation"),
            ):
                prop, value = try_prop(body, names)
                log(f"  {prop or names[0]}={value}")
            waves = actor.get_editor_property("WaterWaves")
            log(f"  waves={waves}")
    OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    log("Wrote " + str(OUT))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log("ERROR " + str(exc))
        OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
        raise
