"""Create NW01 project-owned material and wave derivatives, then assign them."""
from pathlib import Path

import unreal as ue


ROOT = "/Game/NativeWaterLab"
MAP_PATH = ROOT + "/L_NW01_Ocean"
NATIVE_OCEAN = "/Water/Materials/WaterSurface/Water_Material_Ocean"
NATIVE_OCEAN_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD"
NATIVE_WAVES = "/Water/Waves/GerstnerWaves_Ocean"
MI_OCEAN = ROOT + "/MI_NW01_Ocean"
MI_OCEAN_LOD = ROOT + "/MI_NW01_Ocean_LOD"
WAVES = ROOT + "/GW_NW01_Boat"
REPORT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "adjust_nw01.txt"

assets = ue.EditorAssetLibrary
materials = ue.MaterialEditingLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LINES = []

# Native defaults, then two documented increments.
COLOUR = {
    "Water Albedo": ue.LinearColor(0.12, 0.42, 0.72, 0.50),
    "Scattering": ue.LinearColor(0.18, 0.58, 0.82, 0.45),
    "Absorption": ue.LinearColor(18.0, 90.0, 220.0, 6.0),
}
HIGHLIGHT = {
    "Water Roughness": 0.04,
    "Water Specular": 0.16,
    "Water Fresnel Roughness": 0.12,
    "Water Fresnel Specular": 0.16,
}
# Lagoon reference, not a copy: swell ~19 m / 11 cm, chop ~2.5 m.
# Native generator stays in charge of the 16-wave interference.
WAVES_BOAT = {
    "num_waves": 16,
    "min_wavelength": 250.0,
    "max_wavelength": 1900.0,
    "min_amplitude": 2.0,
    "max_amplitude": 22.0,
    "wind_angle_deg": 14.0,
    "direction_angular_spread_deg": 80.0,
    "small_wave_steepness": 0.35,
    "large_wave_steepness": 0.18,
}


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def check(result, operation):
    if not result:
        raise RuntimeError("NativeWaterLab: " + operation + " failed")
    return result


def load(path):
    asset = ue.load_object(None, f"{path}.{path.rsplit('/', 1)[-1]}")
    if asset is None:
        asset = assets.load_asset(path)
    return check(asset, "load " + path)


def ensure_mi(path, parent_path):
    if assets.does_asset_exist(path):
        instance = load(path)
    else:
        factory = ue.MaterialInstanceConstantFactoryNew()
        try:
            factory.set_editor_property("initial_parent", load(parent_path))
        except Exception:
            pass
        instance = check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
            path.rsplit("/", 1)[-1], ROOT, ue.MaterialInstanceConstant, factory), path)
        instance.set_editor_property("parent", load(parent_path))
    for name, value in COLOUR.items():
        check(materials.set_material_instance_vector_parameter_value(instance, name, value), name)
        log(f"{path} {name}={value.r:.3f},{value.g:.3f},{value.b:.3f},{value.a:.3f}")
    for name, value in HIGHLIGHT.items():
        check(materials.set_material_instance_scalar_parameter_value(instance, name, value), name)
        log(f"{path} {name}={value}")
    materials.update_material_instance(instance)
    assets.save_loaded_asset(instance)
    return instance


def ensure_waves():
    if assets.does_asset_exist(WAVES):
        asset = load(WAVES)
    else:
        asset = check(assets.duplicate_asset(NATIVE_WAVES, WAVES), "duplicate waves")
    waves = asset.get_editor_property("WaterWaves")
    generator = waves.get_editor_property("gerstner_wave_generator")
    for name, value in WAVES_BOAT.items():
        generator.set_editor_property(name, value)
        log(f"{WAVES} {name}={generator.get_editor_property(name)}")
    # Python generator edits do not recompute the cached Gerstner array.
    # Reassigning the generator on the waves object with ALWAYS notify does.
    waves.set_editor_property(
        "gerstner_wave_generator", generator, ue.PropertyAccessChangeNotifyMode.ALWAYS)
    log(f"max_wave_height={waves.get_editor_property('max_wave_height')}")
    generated = waves.get_editor_property("gerstner_waves")
    if generated:
        first = generated[0]
        log(f"first_wave amp={first.get_editor_property('amplitude')} wavelength={first.get_editor_property('wave_length')}")
    assets.save_loaded_asset(asset)
    return asset, waves


def assign_waves(ocean, waves_asset):
    cls = ue.load_class(None, "/Script/Water.WaterWavesAssetReference")
    reference = ue.new_object(cls, ocean)
    assigned = False
    for name in ("WaterWavesAsset", "water_waves_asset"):
        try:
            reference.set_editor_property(name, waves_asset)
            assigned = True
            break
        except Exception:
            continue
    check(assigned, "assign waves asset")
    ocean.set_water_waves(reference)


def main():
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous(["/Water", ROOT], True)
    check(ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH), "load map")
    ocean_mi = ensure_mi(MI_OCEAN, NATIVE_OCEAN)
    lod_mi = ensure_mi(MI_OCEAN_LOD, NATIVE_OCEAN_LOD)
    waves_asset, waves = ensure_waves()
    found = list(actors.get_all_level_actors())
    ocean = next(actor for actor in found if isinstance(actor, ue.WaterBodyOcean))
    body = ocean.get_water_body_component()
    body.set_water_material(ocean_mi)
    body.set_water_static_mesh_material(lod_mi)
    assign_waves(ocean, waves_asset)
    max_height = float(waves.get_editor_property("max_wave_height"))
    crest = next(actor for actor in found if isinstance(actor, ue.CameraActor) and actor.get_actor_label() == "Crest")
    loc = crest.get_actor_location()
    needed = max(128.0, max_height + 40.0)
    if loc.z < needed:
        crest.set_actor_location(ue.Vector(loc.x, loc.y, needed), False, False)
        log(f"Crest raised from {loc.z:.1f} to {needed:.1f} cm")
    else:
        log(f"Crest kept at {loc.z:.1f} cm; max_wave_height={max_height:.1f}")
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "save packages")
    check(ue.EditorLoadingAndSavingUtils.save_map(ue.EditorLevelLibrary.get_editor_world(), MAP_PATH), "save map")
    log("assigned " + MI_OCEAN)
    log("assigned " + WAVES)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
