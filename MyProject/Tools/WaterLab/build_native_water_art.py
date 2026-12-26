"""Build the isolated v08.8 native Water artistic experiment from v08.7. Never write protected maps."""
from pathlib import Path

import unreal as ue

ROOT = "/Game/WaterLab_v088NativeWaterArt"
LEVEL = ROOT + "/L_WaterLab_v088NativeWaterArt"
SOURCE_ROOT = "/Game/WaterLab_v087NativeWaterReview"
SOURCE_LEVEL = SOURCE_ROOT + "/L_WaterLab_v087NativeWaterReview"
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v081SimpleBeach",
    "/Game/WaterLab_v084TerrainBoundary",
    "/Game/WaterLab_v085HybridWater",
    "/Game/WaterLab_v086VanillaWater",
    SOURCE_ROOT,
)
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v088NativeWaterArt"

ENGINE = {
    "ocean": "/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean",
    "lake": "/Water/Materials/WaterSurface/Water_Material_Lake.Water_Material_Lake",
    "river": "/Water/Materials/WaterSurface/Water_Material_River.Water_Material_River",
    "ocean_lod": "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD",
    "lake_lod": "/Water/Materials/WaterSurface/LODs/Water_Material_Lake_LOD.Water_Material_Lake_LOD",
    "river_lod": "/Water/Materials/WaterSurface/LODs/Water_Material_River_LOD.Water_Material_River_LOD",
    "river_ocean": "/Water/Materials/WaterSurface/Transitions/Water_Material_River_To_Ocean_Transition.Water_Material_River_To_Ocean_Transition",
    "river_lake": "/Water/Materials/WaterSurface/Transitions/Water_Material_River_To_Lake_Transition.Water_Material_River_To_Lake_Transition",
    "far": "/Water/Materials/WaterSurface/Water_FarMesh.Water_FarMesh",
    "ocean_waves": "/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean",
    "lake_waves": "/Water/Waves/GerstnerWaves_Lake.GerstnerWaves_Lake",
}

# Primary stylised look: turquoise shallows, deeper blue offshore, softer specular, restrained foam.
ART_VECTORS = {
    "Water Albedo": (0.38, 0.58, 0.64, 0.42),
    "Scattering": (0.16, 0.70, 0.78, 0.52),
    "Absorption": (22.0, 78.0, 210.0, 6.5),
}
ART_SCALARS = {
    "Water Roughness": 0.075,
    "Water Specular": 0.155,
    "Water Fresnel Roughness": 0.145,
    "Water Fresnel Specular": 0.155,
    "Default Near Normal Strength": 0.17,
    "Default Distant Normal Strength": 0.20,
    "Default Distant Normal StrengthB": 0.16,
    "Refraction": 1.08,
    "Foam Opacity": 0.42,
    "Foam Boost": 0.48,
    "FoamContrast": 0.65,
}

OCEAN_WAVES = {
    "num_waves": 16,
    "seed": 0,
    "randomness": 0.12,
    "min_wavelength": 980.0,
    "max_wavelength": 7600.0,
    "wavelength_falloff": 2.0,
    "min_amplitude": 3.0,
    "max_amplitude": 36.0,
    "amplitude_falloff": 2.0,
    "wind_angle_deg": 28.0,
    "direction_angular_spread_deg": 48.0,
    "small_wave_steepness": 0.055,
    "large_wave_steepness": 0.10,
    "steepness_falloff": 1.0,
}
LAKE_WAVES = {
    "num_waves": 10,
    "seed": 3,
    "randomness": 0.08,
    "min_wavelength": 720.0,
    "max_wavelength": 3800.0,
    "wavelength_falloff": 2.0,
    "min_amplitude": 1.4,
    "max_amplitude": 12.0,
    "amplitude_falloff": 2.0,
    "wind_angle_deg": 18.0,
    "direction_angular_spread_deg": 26.0,
    "small_wave_steepness": 0.07,
    "large_wave_steepness": 0.055,
    "steepness_falloff": 1.0,
}


def check(result, operation):
    if not result:
        raise RuntimeError("WaterLab v08.8: " + operation + " failed")
    return result


def load_asset(path):
    asset = ue.load_asset(path)
    if asset is None:
        raise RuntimeError("Missing asset " + path)
    return asset


def duplicate_to(source, dest):
    if ue.EditorAssetLibrary.does_asset_exist(dest):
        return load_asset(dest)
    check(ue.EditorAssetLibrary.duplicate_asset(source, dest), "duplicate " + source)
    return load_asset(dest)


def set_scalar(material, name, value):
    try:
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(material, name, float(value))
        return True
    except Exception:
        return False


def set_vector(material, name, rgba):
    try:
        ue.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
            material, name, ue.LinearColor(rgba[0], rgba[1], rgba[2], rgba[3])
        )
        return True
    except Exception:
        return False


def reparent(material, parent, notes, label):
    material.set_editor_property("parent", parent)
    try:
        ue.MaterialEditingLibrary.update_material_instance(material)
    except Exception:
        pass
    ue.EditorAssetLibrary.save_asset(material.get_path_name())
    notes.append(f"{label} parent -> {parent.get_path_name()}")


def apply_art(material, notes, label):
    applied = []
    skipped = []
    for name, value in ART_SCALARS.items():
        (applied if set_scalar(material, name, value) else skipped).append(name)
    for name, value in ART_VECTORS.items():
        (applied if set_vector(material, name, value) else skipped).append(name)
    try:
        ue.MaterialEditingLibrary.update_material_instance(material)
    except Exception:
        pass
    ue.EditorAssetLibrary.save_asset(material.get_path_name())
    notes.append(f"{label} applied={','.join(applied)} skipped={','.join(skipped) if skipped else 'none'}")


def waves_source(asset):
    if hasattr(asset, "get_water_waves"):
        source = asset.get_water_waves()
        if source:
            return source
    for name in ("WaterWaves", "water_waves", "waves_source"):
        try:
            source = asset.get_editor_property(name)
        except Exception:
            source = None
        if source:
            return source
    raise RuntimeError("Could not read waves source from " + asset.get_path_name())


def configure_waves(asset, values, notes, label):
    source = waves_source(asset)
    generator = source.get_editor_property("gerstner_wave_generator")
    for name, value in values.items():
        generator.set_editor_property(name, value)
    source.set_editor_properties({"gerstner_wave_generator": generator})
    if hasattr(source, "recompute_waves"):
        source.recompute_waves(False)
    try:
        asset.set_editor_property("water_waves", source)
    except Exception:
        pass
    ue.EditorAssetLibrary.save_asset(asset.get_path_name())
    notes.append(
        "{0} amp={1}-{2} steep={3}/{4} spread={5} max_height={6}".format(
            label,
            values["min_amplitude"],
            values["max_amplitude"],
            values["small_wave_steepness"],
            values["large_wave_steepness"],
            values["direction_angular_spread_deg"],
            source.get_editor_property("max_wave_height"),
        )
    )


def assign_waves(body, waves):
    reference = None
    try:
        reference = body.get_water_waves()
    except Exception:
        reference = None
    if reference is None and hasattr(body, "get_water_body_component"):
        try:
            reference = body.get_water_body_component().get_water_waves()
        except Exception:
            reference = None
    if reference is None:
        raise RuntimeError("Water body has no waves reference to retarget")
    assigned = False
    for name in ("WaterWavesAsset", "water_waves_asset"):
        try:
            reference.set_editor_property(name, waves)
            assigned = True
            break
        except Exception:
            continue
    if not assigned:
        raise RuntimeError("Could not assign wave asset " + waves.get_path_name())
    if hasattr(body, "set_water_waves"):
        body.set_water_waves(reference)


def retarget_boats(boat_class, notes):
    subsystem = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    old = []
    for actor in subsystem.get_all_level_actors():
        if actor.get_actor_label().startswith("Boat |"):
            old.append(actor)
    for actor in old:
        label = actor.get_actor_label()
        loc = actor.get_actor_location()
        rot = actor.get_actor_rotation()
        scale = actor.get_actor_scale3d()
        subsystem.destroy_actor(actor)
        spawned = subsystem.spawn_actor_from_class(boat_class, loc, rot)
        check(spawned, "spawn " + label)
        spawned.set_actor_label(label)
        spawned.set_actor_scale3d(scale)
        notes.append(f"retarget {label} -> {boat_class.get_path_name()}")


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if ue.EditorAssetLibrary.does_directory_exist(ROOT) and ue.EditorAssetLibrary.list_assets(ROOT, recursive=True):
        existing = [str(path) for path in ue.EditorAssetLibrary.list_assets(ROOT, recursive=True)]
        complete = (SAVED / "build_notes.txt").exists()
        if complete:
            raise RuntimeError(f"Refusing to replace assets in {ROOT}.")
        notes_cleanup = existing
    else:
        notes_cleanup = []
    if not ue.EditorAssetLibrary.does_asset_exist(SOURCE_LEVEL):
        raise RuntimeError("Missing source map " + SOURCE_LEVEL)

    SAVED.mkdir(parents=True, exist_ok=True)
    notes = ["source=" + SOURCE_LEVEL]
    if notes_cleanup:
        notes.append("resuming incomplete folder: " + ",".join(notes_cleanup))

    if not ue.EditorAssetLibrary.does_asset_exist(LEVEL):
        check(ue.EditorAssetLibrary.duplicate_directory(SOURCE_ROOT, ROOT), "duplicate v08.7 folder")
        duplicated_map = ROOT + "/L_WaterLab_v087NativeWaterReview"
        if ue.EditorAssetLibrary.does_asset_exist(duplicated_map):
            check(ue.EditorAssetLibrary.rename_asset(duplicated_map, LEVEL), "rename duplicated map")
        elif not ue.EditorAssetLibrary.does_asset_exist(LEVEL):
            raise RuntimeError("Duplicated map was not created")
    island_asset = duplicate_to(SOURCE_ROOT + "/M_Island.M_Island", ROOT + "/M_Island")
    boat_asset = duplicate_to(SOURCE_ROOT + "/BP_NativeTestBoat.BP_NativeTestBoat", ROOT + "/BP_NativeTestBoat")
    ue.EditorAssetLibrary.save_asset(island_asset.get_path_name())
    ue.EditorAssetLibrary.save_asset(boat_asset.get_path_name())
    notes.append("island=" + island_asset.get_path_name())
    notes.append("boat=" + boat_asset.get_path_name())

    copies = {
        "ocean": duplicate_to(ENGINE["ocean"], ROOT + "/MI_Water_Ocean_Art"),
        "lake": duplicate_to(ENGINE["lake"], ROOT + "/MI_Water_Lake_Art"),
        "river": duplicate_to(ENGINE["river"], ROOT + "/MI_Water_River_Art"),
        "ocean_lod": duplicate_to(ENGINE["ocean_lod"], ROOT + "/MI_Water_Ocean_LOD_Art"),
        "lake_lod": duplicate_to(ENGINE["lake_lod"], ROOT + "/MI_Water_Lake_LOD_Art"),
        "river_lod": duplicate_to(ENGINE["river_lod"], ROOT + "/MI_Water_River_LOD_Art"),
        "river_ocean": duplicate_to(ENGINE["river_ocean"], ROOT + "/MI_Water_River_To_Ocean_Art"),
        "river_lake": duplicate_to(ENGINE["river_lake"], ROOT + "/MI_Water_River_To_Lake_Art"),
        "ocean_waves": duplicate_to(ENGINE["ocean_waves"], ROOT + "/GerstnerWaves_Ocean_Art"),
        "lake_waves": duplicate_to(ENGINE["lake_waves"], ROOT + "/GerstnerWaves_Lake_Art"),
    }

    far_source = load_asset(ENGINE["far"])
    far_class = far_source.get_class().get_name()
    notes.append("far_mesh_class=" + far_class)
    if far_class == "MaterialInstanceConstant":
        copies["far"] = duplicate_to(ENGINE["far"], ROOT + "/MI_Water_FarMesh_Art")
    else:
        copies["far"] = far_source
        notes.append("far mesh kept as engine asset because it is not a material instance")

    island = island_asset
    boat_bp = boat_asset
    boat_class = boat_bp.generated_class()

    for key in ("ocean", "lake", "river"):
        apply_art(copies[key], notes, key)
    reparent(copies["ocean_lod"], copies["ocean"], notes, "ocean_lod")
    reparent(copies["lake_lod"], copies["lake"], notes, "lake_lod")
    reparent(copies["river_lod"], copies["river"], notes, "river_lod")
    reparent(copies["river_ocean"], copies["river"], notes, "river_ocean")
    reparent(copies["river_lake"], copies["river"], notes, "river_lake")
    for key in ("ocean_lod", "lake_lod", "river_lod", "river_ocean", "river_lake"):
        apply_art(copies[key], notes, key)
    if "far" in copies and copies["far"].get_class().get_name() == "MaterialInstanceConstant":
        apply_art(copies["far"], notes, "far")

    configure_waves(copies["ocean_waves"], OCEAN_WAVES, notes, "ocean_waves")
    configure_waves(copies["lake_waves"], LAKE_WAVES, notes, "lake_waves")

    if not ue.EditorLoadingAndSavingUtils.load_map(LEVEL):
        raise RuntimeError("Could not load " + LEVEL)

    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if isinstance(actor, ue.Landscape):
            actor.set_editor_property("landscape_material", island)
            notes.append("landscape material -> " + island.get_path_name())
        if isinstance(actor, ue.WaterZone):
            mesh = actor.get_editor_property("water_mesh")
            if copies.get("far") is not None:
                mesh.set_editor_property("far_distance_material", copies["far"])
                actor.set_far_mesh_material(copies["far"])
                notes.append("far mesh -> " + copies["far"].get_path_name())
        if isinstance(actor, ue.WaterBodyOcean):
            component = actor.get_water_body_component()
            component.set_water_material(copies["ocean"])
            component.set_water_static_mesh_material(copies["ocean_lod"])
            assign_waves(actor, copies["ocean_waves"])
            notes.append("ocean material/waves assigned")
        elif isinstance(actor, ue.WaterBodyLake):
            component = actor.get_water_body_component()
            component.set_water_material(copies["lake"])
            component.set_water_static_mesh_material(copies["lake_lod"])
            assign_waves(actor, copies["lake_waves"])
            notes.append("lake material/waves assigned")
        elif isinstance(actor, ue.WaterBodyRiver):
            component = actor.get_water_body_component()
            component.set_water_material(copies["river"])
            component.set_water_static_mesh_material(copies["river_lod"])
            component.set_ocean_transition_material(copies["river_ocean"])
            component.set_lake_transition_material(copies["river_lake"])
            notes.append("river material/transitions assigned")

    retarget_boats(boat_class, notes)

    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(True, True), "save v08.8 packages")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save v08.8 map")
    (SAVED / "build_notes.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.log("Native water art built: " + LEVEL)


if __name__ == "__main__":
    build()
