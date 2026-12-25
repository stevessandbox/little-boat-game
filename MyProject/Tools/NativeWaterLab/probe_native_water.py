"""Dump installed UE 5.9 Water plugin defaults. Does not write project assets."""
from pathlib import Path

import unreal as ue


OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "probe_native_water.txt"


def log(lines, text):
    lines.append(str(text))
    ue.log(str(text))


def load_any(path):
    candidates = [path]
    if "." not in path.rsplit("/", 1)[-1]:
        name = path.rsplit("/", 1)[-1]
        candidates.append(f"{path}.{name}")
    for candidate in candidates:
        obj = ue.load_object(None, candidate)
        if obj:
            return obj, candidate
        try:
            obj = ue.EditorAssetLibrary.load_asset(candidate)
        except Exception:
            obj = None
        if obj:
            return obj, candidate
    return None, None


def scan(lines):
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    for root in ("/Water", "/WaterExtras"):
        try:
            registry.scan_paths_synchronous([root], True)
            log(lines, f"scanned {root}")
        except Exception as exc:
            log(lines, f"scan {root} failed: {exc}")
        try:
            assets = list(ue.EditorAssetLibrary.list_assets(root, recursive=True, include_folder=False))
            log(lines, f"list {root} count={len(assets)}")
            for item in assets[:40]:
                log(lines, f"  {item}")
        except Exception as exc:
            log(lines, f"list {root} failed: {exc}")


def dump_material(lines, path):
    log(lines, f"=== material {path} ===")
    mat, used = load_any(path)
    if mat is None:
        log(lines, "MISSING")
        return
    log(lines, f"loaded via {used} class={mat.get_class().get_name()}")
    lib = ue.MaterialEditingLibrary
    try:
        if isinstance(mat, ue.MaterialInstance):
            log(lines, f"parent={mat.get_editor_property('parent')}")
    except Exception as exc:
        log(lines, f"parent failed: {exc}")
    for kind, getter_name in (
        ("scalar", "get_scalar_parameter_names"),
        ("vector", "get_vector_parameter_names"),
        ("texture", "get_texture_parameter_names"),
        ("static_switch", "get_static_switch_parameter_names"),
    ):
        getter = getattr(lib, getter_name, None)
        if getter is None:
            log(lines, f"{kind} names unavailable")
            continue
        try:
            names = list(getter(mat))
        except Exception as exc:
            log(lines, f"{kind} names failed: {exc}")
            continue
        log(lines, f"{kind} count={len(names)}")
        for name in names:
            value = None
            try:
                if kind == "scalar":
                    if isinstance(mat, ue.MaterialInstance):
                        value = lib.get_material_instance_scalar_parameter_value(mat, name)
                    else:
                        value = lib.get_material_default_scalar_parameter_value(mat, name)
                elif kind == "vector":
                    if isinstance(mat, ue.MaterialInstance):
                        value = lib.get_material_instance_vector_parameter_value(mat, name)
                    else:
                        value = lib.get_material_default_vector_parameter_value(mat, name)
                elif kind == "texture" and isinstance(mat, ue.MaterialInstance):
                    value = lib.get_material_instance_texture_parameter_value(mat, name)
                elif kind == "static_switch" and isinstance(mat, ue.MaterialInstance):
                    value = lib.get_material_instance_static_switch_parameter_value(mat, name)
            except Exception as exc:
                value = f"error {exc}"
            log(lines, f"  {kind} {name}={value}")


def dump_map(lines, path):
    log(lines, f"=== map {path} ===")
    loaded, used = load_any(path)
    log(lines, f"load_any={loaded} via {used} exists={ue.EditorAssetLibrary.does_asset_exist(path)}")
    if not ue.EditorLoadingAndSavingUtils.load_map(path):
        log(lines, "LOAD FAILED")
        return
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    log(lines, f"actor count={len(actors)}")
    for actor in actors:
        cls = actor.get_class().get_name()
        loc = actor.get_actor_location()
        log(lines, f"  {cls} '{actor.get_actor_label()}' loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
        if "WaterZone" in cls:
            try:
                log(lines, f"    zone_extent={actor.get_editor_property('zone_extent')}")
                mesh = actor.get_water_mesh_component()
                log(lines, f"    tile_size={mesh.get_editor_property('tile_size')} tess={mesh.get_editor_property('tessellation_factor')} lod_scale={mesh.get_editor_property('lod_scale')}")
            except Exception as exc:
                log(lines, f"    zone dump failed: {exc}")
        if "WaterBodyOcean" in cls:
            try:
                body = actor.get_water_body_component()
                log(lines, f"    water_material={body.get_water_material()}")
                log(lines, f"    waves={actor.get_water_waves()}")
                log(lines, f"    ocean_extents={body.get_editor_property('ocean_extents')}")
            except Exception as exc:
                log(lines, f"    ocean dump failed: {exc}")


def main():
    lines = []
    log(lines, f"engine={ue.SystemLibrary.get_engine_version()}")
    scan(lines)
    dump_material(lines, "/Water/Materials/WaterSurface/Water_Material_Ocean")
    dump_material(lines, "/Water/Materials/WaterSurface/Water_Material")
    dump_material(lines, "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD")
    dump_map(lines, "/WaterExtras/Maps/WaterTestMap")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
