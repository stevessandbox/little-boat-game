"""Build the isolated NW01 native ocean map. Refuses a populated destination."""
from pathlib import Path

import unreal as ue


ROOT = "/Game/NativeWaterLab"
LEVEL = ROOT + "/L_NW01_Ocean"
NATIVE_OCEAN_MATERIAL = "/Water/Materials/WaterSurface/Water_Material_Ocean"
NATIVE_OCEAN_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD"
NATIVE_UNDERWATER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume"
NATIVE_WATER_INFO = "/Water/Materials/WaterInfo/DrawWaterInfo"
NATIVE_OCEAN_WAVES = "/Water/Waves/GerstnerWaves_Ocean"
PLANE = "/Engine/BasicShapes/Plane"

assets = ue.EditorAssetLibrary
materials = ue.MaterialEditingLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def check(result, operation):
    if not result:
        raise RuntimeError(f"NativeWaterLab: {operation} failed")
    return result


def scan_water():
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous(["/Water"], True)


def load(path):
    asset = ue.load_object(None, path if "." in path.rsplit("/", 1)[-1] else f"{path}.{path.rsplit('/', 1)[-1]}")
    if asset is None:
        asset = assets.load_asset(path)
    return check(asset, f"load {path}")


def vector(point):
    return ue.Vector(*(v * 100.0 for v in point))


def spawn(kind, label, point, yaw=0.0, pitch=0.0):
    rotation = ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw)
    actor = check(actors.spawn_actor_from_class(kind, vector(point), rotation), label)
    actor.set_actor_label(label)
    return actor


def new_asset(name, asset_type, factory):
    return check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, asset_type, factory), name)


def seabed_material():
    material = new_asset("M_NW01_Seabed", ue.Material, ue.MaterialFactoryNew())
    colour = materials.create_material_expression(material, ue.MaterialExpressionConstant3Vector, -320, 0)
    colour.set_editor_property("constant", ue.LinearColor(0.62, 0.54, 0.38, 1.0))
    roughness = materials.create_material_expression(material, ue.MaterialExpressionConstant, -320, 140)
    roughness.set_editor_property("r", 0.86)
    check(materials.connect_material_property(colour, "", ue.MaterialProperty.MP_BASE_COLOR), "seabed colour")
    check(materials.connect_material_property(roughness, "", ue.MaterialProperty.MP_ROUGHNESS), "seabed roughness")
    errors = materials.recompile_material(material)
    if errors:
        raise RuntimeError("seabed compile: " + "\n".join(errors))
    assets.save_loaded_asset(material)
    return material


def add_terrain(actor):
    existing = actor.get_component_by_class(ue.WaterTerrainComponent)
    if existing:
        return existing
    subsystem = ue.get_engine_subsystem(ue.SubobjectDataSubsystem)
    handles = subsystem.k2_gather_subobject_data_for_instance(actor)
    check(handles, "seabed subobject handles")
    params = ue.AddNewSubobjectParams()
    params.set_editor_property("parent_handle", handles[0])
    params.set_editor_property("new_class", ue.WaterTerrainComponent)
    subsystem.add_new_subobject(params)
    return check(actor.get_component_by_class(ue.WaterTerrainComponent), "WaterTerrainComponent")


def spawn_plane(label, point, scale, material):
    actor = spawn(ue.StaticMeshActor, label, point)
    mesh = actor.static_mesh_component
    mesh.set_static_mesh(load(PLANE))
    mesh.set_material(0, material)
    actor.set_actor_scale3d(ue.Vector(*scale))
    add_terrain(actor)
    return actor


def assign_waves(ocean, waves_asset):
    cls = ue.load_class(None, "/Script/Water.WaterWavesAssetReference")
    check(cls, "WaterWavesAssetReference class")
    reference = ue.new_object(cls, ocean)
    assigned = False
    for name in ("WaterWavesAsset", "water_waves_asset"):
        try:
            reference.set_editor_property(name, waves_asset)
            assigned = True
            break
        except Exception:
            continue
    if not assigned and hasattr(reference, "set_water_waves_asset"):
        reference.set_water_waves_asset(waves_asset)
        assigned = True
    check(assigned, "assign waves asset to reference")
    ocean.set_water_waves(reference)
    return reference


def lighting():
    sun = spawn(ue.DirectionalLight, "Afternoon sun", (0, 0, 18), -109, -50)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=8.0, atmosphere_sun_light=True, light_source_angle=2.2))
    light.set_light_color(ue.LinearColor(1, 0.93, 0.85, 1))
    spawn(ue.SkyAtmosphere, "Maritime sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 15))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=3.2))
    volume = spawn(ue.PostProcessVolume, "Fixed exposure", (0, 0, 12))
    settings = ue.PostProcessSettings()
    for name, value in [("auto_exposure_min_brightness", 0.55),
                        ("auto_exposure_max_brightness", 0.55),
                        ("auto_exposure_bias", 0.0), ("motion_blur_amount", 0.0)]:
        settings.set_editor_property("override_" + name, True)
        settings.set_editor_property(name, value)
    volume.set_editor_properties(dict(unbound=True, settings=settings))


def cameras():
    for label, point, pitch, yaw, fov in [
        ("Gameplay", (0, -21, 25), -46, 90, 60),
        ("Overhead", (0, 4, 43), -90, 90, 68),
        ("Low", (-6, -13, 6.3), -23.2, 65, 54),
        ("Crest", (-11, -9, 1.28), -9, 38, 48),
    ]:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(
            dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
            start = spawn(ue.PlayerStart, "PlayerStart", point, yaw, pitch)
            start.set_actor_label("PlayerStart")


def water_info_mesh_name(ocean):
    info = next(
        (component for component in ocean.get_components_by_class(ue.StaticMeshComponent)
         if component.get_name() == "WaterInfoMeshComponent"),
        None,
    )
    mesh = info.static_mesh if info else None
    return mesh.get_name() if mesh else None


def relocate_ocean_island(ocean, body):
    """WaterBodyOcean uses its spline as the island hole, not the ocean outline.

    The editor factory leaves a 200 m island on the origin, which covers the
    comparison cameras. Shrink that island in place to 4 m. Moving the island
    off-centre breaks native ocean meshing in UE 5.9, so the hole stays on the
    origin and the cameras remain in open water around it.

    Python spline edits do not rebuild the saved Water Info mesh.
    K2_SynchronizeAndBroadcastDataChange uses an interactive change, and UE 5.9
    skips water-mesh updates during interactive edits. FillWaterZoneWithOcean
    rebuilds the native info mesh from the current spline. Default ShapeDilation
    is 4096 cm, which is larger than the 4 m hole and clears the dilated mesh,
    so dilation is reduced to 256 cm before the rebuild.
    """
    spline = body.get_water_spline()
    check(spline, "ocean spline")
    island = (
        (-200.0, -200.0, 0.0),
        (200.0, -200.0, 0.0),
        (200.0, 200.0, 0.0),
        (-200.0, 200.0, 0.0),
    )
    if hasattr(spline, "reset_spline"):
        spline.reset_spline([ue.Vector(*point) for point in island])
    else:
        check(spline.get_number_of_spline_points() == 4, "factory ocean spline")
        for index, point in enumerate(island):
            spline.set_location_at_spline_point(index, ue.Vector(*point), ue.SplineCoordinateSpace.LOCAL, False)
            try:
                spline.set_spline_point_type(index, ue.SplinePointType.LINEAR, False)
            except Exception:
                pass
        spline.update_spline()
    body.set_editor_property("shape_dilation", 256.0)
    before = water_info_mesh_name(ocean)
    body.call_method("FillWaterZoneWithOcean")
    after = water_info_mesh_name(ocean)
    check(after and after != before, "ocean info mesh rebuild")
    dilated = next(
        (component for component in ocean.get_components_by_class(ue.StaticMeshComponent)
         if component.get_name() == "DilatedWaterInfoMeshComponent"),
        None,
    )
    check(dilated and dilated.static_mesh, "dilated ocean info mesh")
    return spline


def configure_ocean(ocean, zone):
    body = ocean.get_water_body_component()
    body.set_water_material(load(NATIVE_OCEAN_MATERIAL))
    body.set_water_static_mesh_material(load(NATIVE_OCEAN_LOD))
    body.set_underwater_post_process_material(load(NATIVE_UNDERWATER))
    body.set_water_info_material(load(NATIVE_WATER_INFO))
    try:
        body.set_editor_property("affects_landscape", False)
    except Exception:
        body.set_editor_property("bAffectsLandscape", False)
    assign_waves(ocean, load(NATIVE_OCEAN_WAVES))
    relocate_ocean_island(ocean, body)
    mesh = zone.get_editor_property("WaterMesh")
    far_mesh = load("/Water/Materials/WaterSurface/Water_FarMesh")
    try:
        mesh.set_editor_property("far_distance_material", far_mesh)
        mesh.set_editor_property("far_distance_mesh_extent", 4000000.0)
    except Exception as exc:
        ue.log_warning(f"Could not assign far mesh defaults: {exc}")
    ocean.set_actor_label("WaterBodyOcean")
    zone.set_actor_label("WaterZone")
    return body


def build():
    scan_water()
    if assets.does_directory_exist(ROOT) and assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use a clean output folder.")
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new map")
    sand = seabed_material()
    spawn_plane("Seabed deep", (0, 0, -8.0), (400.0, 400.0, 1.0), sand)
    spawn_plane("Seabed shallow shelf", (18.0, 8.0, -1.2), (80.0, 80.0, 1.0), sand)
    zone = spawn(ue.WaterZone, "WaterZone", (0, 0, 0))
    ocean = spawn(ue.WaterBodyOcean, "WaterBodyOcean", (0, 0, 0))
    configure_ocean(ocean, zone)
    lighting()
    cameras()
    spawn(ue.Actor, "NW02 Query Origin", (0, 0, 0))
    actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "content save")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "map save")
    body = ocean.get_water_body_component()
    ue.log(f"NW01 built: {LEVEL}")
    ue.log(f"Ocean material: {body.get_water_material()}")
    ue.log(f"Ocean waves: {ocean.get_editor_property('WaterWaves')}")
    mesh = zone.get_editor_property("WaterMesh")
    ue.log(f"Water mesh tile={mesh.get_editor_property('tile_size')} tess={mesh.get_editor_property('tessellation_factor')}")


if __name__ == "__main__":
    build()
