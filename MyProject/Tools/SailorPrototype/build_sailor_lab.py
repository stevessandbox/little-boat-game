"""Build the isolated sailor inspection map. Does not load or save WaterLab assets."""

import unreal

ROOT = "/Game/SailorPrototype"
MAP_PATH = ROOT + "/L_SailorPrototype"
MATERIAL_PATH = ROOT + "/M_Sailor"

assets = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
materials = unreal.MaterialEditingLibrary


def check(value, label):
    if not value:
        raise RuntimeError(label)
    return value


def ensure_folder():
    if not assets.does_directory_exist(ROOT):
        assets.make_directory(ROOT)


def sailor_material():
    if assets.does_asset_exist(MATERIAL_PATH):
        return assets.load_asset(MATERIAL_PATH)

    factory = unreal.MaterialFactoryNew()
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_Sailor", ROOT, unreal.Material, factory)
    check(material, "create M_Sailor")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    material.set_editor_property("two_sided", True)
    vertex = materials.create_material_expression(material, unreal.MaterialExpressionVertexColor, -400, 0)
    materials.connect_material_property(vertex, "", unreal.MaterialProperty.MP_BASE_COLOR)
    roughness = materials.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 180)
    roughness.set_editor_property("r", 0.62)
    materials.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
    materials.recompile_material(material)
    assets.save_asset(MATERIAL_PATH)
    return material


def spawn(kind, label, location, rotation=None):
    actor = check(actors.spawn_actor_from_class(kind, location, rotation or unreal.Rotator()), label)
    actor.set_actor_label(label)
    return actor


def studio_material():
    path = ROOT + "/M_SailorStudio"
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    factory = unreal.MaterialFactoryNew()
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_SailorStudio", ROOT, unreal.Material, factory)
    check(material, "create M_SailorStudio")
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    vertex = materials.create_material_expression(material, unreal.MaterialExpressionVertexColor, -400, 0)
    materials.connect_material_property(vertex, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    materials.recompile_material(material)
    assets.save_asset(path)
    return material


def gray_material(name, color):
    path = ROOT + "/" + name
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    factory = unreal.MaterialFactoryNew()
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, unreal.Material, factory)
    material.set_editor_property("two_sided", True)
    constant = materials.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -300, 0)
    constant.set_editor_property("constant", unreal.LinearColor(color[0], color[1], color[2], 1.0))
    materials.connect_material_property(constant, "", unreal.MaterialProperty.MP_BASE_COLOR)
    roughness = materials.create_material_expression(material, unreal.MaterialExpressionConstant, -300, 160)
    roughness.set_editor_property("r", 0.9)
    materials.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
    materials.recompile_material(material)
    assets.save_asset(path)
    return material


def place_mesh(label, location, scale, material, mesh_path="/Engine/BasicShapes/Cube", rotation=None):
    actor = spawn(unreal.StaticMeshActor, label, location, rotation)
    component = actor.static_mesh_component
    component.set_static_mesh(unreal.EditorAssetLibrary.load_asset(mesh_path))
    actor.set_actor_scale3d(scale)
    component.set_material(0, material)
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    component.set_mobility(unreal.ComponentMobility.MOVABLE)
    return actor


def lighting():
    sun = spawn(unreal.DirectionalLight, "Key light", unreal.Vector(0, 0, 400), unreal.Rotator(pitch=-32, yaw=10, roll=0))
    light = sun.get_component_by_class(unreal.DirectionalLightComponent)
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=11.0, light_source_angle=3.2, atmosphere_sun_light=True, cast_shadows=False))
    light.set_light_color(unreal.LinearColor(1.0, 0.96, 0.90, 1.0))

    fill = spawn(unreal.DirectionalLight, "Fill light", unreal.Vector(0, 0, 360), unreal.Rotator(pitch=-14, yaw=-16, roll=0))
    fill_light = fill.get_component_by_class(unreal.DirectionalLightComponent)
    fill_light.set_mobility(unreal.ComponentMobility.MOVABLE)
    fill_light.set_editor_properties(dict(intensity=5.5, atmosphere_sun_light=False, cast_shadows=False))
    fill_light.set_light_color(unreal.LinearColor(0.78, 0.84, 0.95, 1.0))

    rim = spawn(unreal.DirectionalLight, "Rim light", unreal.Vector(0, 0, 340), unreal.Rotator(pitch=-14, yaw=150, roll=0))
    rim_light = rim.get_component_by_class(unreal.DirectionalLightComponent)
    rim_light.set_mobility(unreal.ComponentMobility.MOVABLE)
    rim_light.set_editor_properties(dict(intensity=3.0, atmosphere_sun_light=False, cast_shadows=False))
    rim_light.set_light_color(unreal.LinearColor(0.92, 0.94, 1.0, 1.0))

    back = spawn(unreal.DirectionalLight, "Back fill", unreal.Vector(0, 0, 320), unreal.Rotator(pitch=-22, yaw=160, roll=0))
    back_light = back.get_component_by_class(unreal.DirectionalLightComponent)
    back_light.set_mobility(unreal.ComponentMobility.MOVABLE)
    back_light.set_editor_properties(dict(intensity=5.5, atmosphere_sun_light=False, cast_shadows=False))
    back_light.set_light_color(unreal.LinearColor(0.92, 0.93, 0.96, 1.0))

    back_key = spawn(unreal.DirectionalLight, "Back key", unreal.Vector(0, 0, 300), unreal.Rotator(pitch=-32, yaw=180, roll=0))
    back_key_light = back_key.get_component_by_class(unreal.DirectionalLightComponent)
    back_key_light.set_mobility(unreal.ComponentMobility.MOVABLE)
    back_key_light.set_editor_properties(dict(intensity=9.0, atmosphere_sun_light=False, cast_shadows=False))
    back_key_light.set_light_color(unreal.LinearColor(0.95, 0.94, 0.90, 1.0))

    overhead = spawn(unreal.DirectionalLight, "Floor light", unreal.Vector(0, 0, 500), unreal.Rotator(pitch=-80, yaw=0, roll=0))
    overhead_light = overhead.get_component_by_class(unreal.DirectionalLightComponent)
    overhead_light.set_mobility(unreal.ComponentMobility.MOVABLE)
    overhead_light.set_editor_properties(dict(intensity=8.0, atmosphere_sun_light=False, cast_shadows=False))
    overhead_light.set_light_color(unreal.LinearColor(0.96, 0.96, 0.94, 1.0))

    spawn(unreal.SkyAtmosphere, "Neutral sky", unreal.Vector(0, 0, 0))
    sky = spawn(unreal.SkyLight, "Soft fill", unreal.Vector(0, 0, 300))
    sky_comp = sky.get_component_by_class(unreal.SkyLightComponent)
    sky_comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    sky_comp.set_editor_properties(dict(real_time_capture=True, intensity=4.4))

    volume = spawn(unreal.PostProcessVolume, "Fixed exposure", unreal.Vector(0, 0, 100))
    settings = unreal.PostProcessSettings()
    for name, value in [
        ("auto_exposure_min_brightness", 0.48),
        ("auto_exposure_max_brightness", 0.48),
        ("auto_exposure_bias", 0.1),
        ("motion_blur_amount", 0.0),
    ]:
        settings.set_editor_property("override_" + name, True)
        settings.set_editor_property(name, value)
    volume.set_editor_properties(dict(unbound=True, settings=settings))


def look_at(location, target):
    return unreal.MathLibrary.find_look_at_rotation(location, target)


def cameras():
    target = unreal.Vector(0, 0, 78)
    face_target = unreal.Vector(6, 0, 126)
    views = [
        ("Front", unreal.Vector(400, 0, 82), target, 46.0),
        ("Side", unreal.Vector(8, 400, 82), target, 46.0),
        ("ThreeQuarter", unreal.Vector(300, -270, 96), target, 46.0),
        ("Back", unreal.Vector(-400, 0, 82), target, 46.0),
        ("Face", unreal.Vector(214, -26, 128), face_target, 40.0),
    ]
    for label, location, look_target, fov in views:
        camera = spawn(unreal.CameraActor, label, location, look_at(location, look_target))
        camera.camera_component.set_editor_property("field_of_view", fov)


def build():
    ensure_folder()
    if assets.does_asset_exist(MAP_PATH):
        raise RuntimeError("Refusing to replace " + MAP_PATH + ". Delete only Content/SailorPrototype to rebuild.")

    world = check(unreal.EditorLoadingAndSavingUtils.new_blank_map(False), "new map")
    material = sailor_material()
    studio_mat = studio_material()
    lighting()
    cameras()

    studio_class = unreal.load_class(None, "/Script/SailorPrototype.SailorStudioActor")
    check(studio_class, "SailorStudioActor class")
    studio = spawn(studio_class, "Sailor | Studio", unreal.Vector(0, 0, 0))
    for component in studio.get_components_by_class(unreal.ProceduralMeshComponent):
        component.set_material(0, studio_mat)

    sailor_class = unreal.load_class(None, "/Script/SailorPrototype.SailorCharacterActor")
    check(sailor_class, "SailorCharacterActor class")
    sailor = spawn(sailor_class, "Sailor | Prototype", unreal.Vector(0, 0, 0))
    for component in sailor.get_components_by_class(unreal.ProceduralMeshComponent):
        component.set_material(0, material)

    check(unreal.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH), "save map")
    unreal.log("Sailor prototype built: " + MAP_PATH)


build()
