"""Build the isolated v08.6 vanilla UE Water baseline. Never write protected maps."""
from math import cos, exp, hypot, pi, sin
from pathlib import Path
import struct
import sys
import zlib

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
from build_lab import check, spawn

ROOT = "/Game/WaterLab_v086VanillaWater"
LEVEL = ROOT + "/L_WaterLab_v086VanillaWater"
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v081SimpleBeach",
    "/Game/WaterLab_v084TerrainBoundary",
    "/Game/WaterLab_v085HybridWater",
)
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater"

# Landscape: 8 x 8 components, 63 quads, 100 cm quads. 504 m square, centred on origin.
LANDSCAPE_COMPONENTS = 8
LANDSCAPE_QUADS = 63
LANDSCAPE_SCALE = 100.0
LANDSCAPE_RES = LANDSCAPE_COMPONENTS * LANDSCAPE_QUADS + 1
LANDSCAPE_HALF_CM = (LANDSCAPE_RES - 1) * LANDSCAPE_SCALE * 0.5

OCEAN_MAT = "/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean"
LAKE_MAT = "/Water/Materials/WaterSurface/Water_Material_Lake.Water_Material_Lake"
RIVER_MAT = "/Water/Materials/WaterSurface/Water_Material_River.Water_Material_River"
OCEAN_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD"
LAKE_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Lake_LOD.Water_Material_Lake_LOD"
RIVER_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_River_LOD.Water_Material_River_LOD"
UNDERWATER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume.M_UnderWater_PostProcess_Volume"
WATER_INFO = "/Water/Materials/WaterInfo/DrawWaterInfo.DrawWaterInfo"
FAR_MESH = "/Water/Materials/WaterSurface/Water_FarMesh.Water_FarMesh"
HLOD = "/Water/Materials/HLOD/HLODWater.HLODWater"
OCEAN_WAVES = "/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean"
LAKE_WAVES = "/Water/Waves/GerstnerWaves_Lake.GerstnerWaves_Lake"
RIVER_TO_OCEAN = "/Water/Materials/WaterSurface/Transitions/Water_Material_River_To_Ocean_Transition.Water_Material_River_To_Ocean_Transition"
RIVER_TO_LAKE = "/Water/Materials/WaterSurface/Transitions/Water_Material_River_To_Lake_Transition.Water_Material_River_To_Lake_Transition"


def cameras():
    return [
        ("Gameplay", (-180.0, -190.0, 16.0), -18.0, 42.0, 70.0),
        ("Low", (-95.0, -155.0, 1.8), -6.0, 28.0, 75.0),
        ("Overhead", (0.0, 0.0, 220.0), -90.0, 90.0, 70.0),
        ("HorizonSouth", (0.0, -210.0, 4.0), -2.0, 90.0, 80.0),
        ("HorizonEast", (210.0, 0.0, 4.0), -2.0, 0.0, 80.0),
        ("HorizonNorth", (0.0, 210.0, 4.0), -2.0, -90.0, 80.0),
        ("HorizonWest", (-210.0, 0.0, 4.0), -2.0, 180.0, 80.0),
        ("HorizonHigh", (0.0, -180.0, 25.0), -8.0, 90.0, 75.0),
        ("DistantHorizon", (-40.0, -230.0, 8.0), -1.0, 70.0, 70.0),
        ("BeachGentle", (8.0, -168.0, 4.5), -12.0, 95.0, 60.0),
        ("BeachCurved", (-95.0, -130.0, 4.2), -10.0, 40.0, 58.0),
        ("RockShore", (176.0, 12.0, 11.0), -10.0, -172.0, 58.0),
        ("SteepCoast", (18.0, 168.0, 14.0), -16.0, -100.0, 58.0),
        ("InletClose", (0.0, -95.0, 5.0), -12.0, 90.0, 60.0),
        ("LakeClose", (6.0, 42.0, 6.0), -14.0, 20.0, 60.0),
        ("Underwater", (-70.0, -150.0, -2.4), 8.0, 35.0, 80.0),
        ("UnderwaterUp", (-70.0, -150.0, -3.2), 55.0, 20.0, 80.0),
        ("BuoyancyOcean", (-55.0, -175.0, 4.0), -10.0, 50.0, 55.0),
        ("BuoyancyLake", (10.0, 44.0, 8.0), -28.0, 20.0, 60.0),
    ]


def write_png16(path, width, height, samples):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    for y in range(height):
        raw.append(0)
        row = samples[y * width:(y + 1) * width]
        raw.extend(struct.pack(">" + "H" * width, *row))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 16, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def height_cm(x_m, y_m):
    """Compact island with beach, inlet, lake bowl, rocks and a steep north coast."""
    radius = hypot(x_m, y_m)
    angle = (180.0 / pi) * (0.0 if radius < 1e-4 else __import__("math").atan2(y_m, x_m))

    # Base island mask with a curved south-west beach and a narrower east shelf.
    shore = 128.0 + 10.0 * sin(x_m * 0.035) + 8.0 * cos(y_m * 0.028)
    if x_m > 40.0:
        shore -= 8.0
    inland = shore - radius

    if inland < -18.0:
        height = -420.0 - 8.0 * (-inland - 18.0)
    elif inland < 0.0:
        t = (inland + 18.0) / 18.0
        height = -180.0 + 180.0 * t
    else:
        height = 40.0 + min(inland, 28.0) * 18.0

    # Gentle south beach.
    if y_m < -70.0 and abs(x_m) < 70.0:
        beach = max(0.0, min(1.0, (-70.0 - y_m) / 55.0))
        height = height * (1.0 - 0.55 * beach) + (-40.0 + 90.0 * (1.0 - beach)) * 0.55 * beach

    # Steep north coast.
    if y_m > 70.0:
        steep = max(0.0, min(1.0, (y_m - 70.0) / 40.0))
        height += 520.0 * steep

    # Rocky east headland.
    if x_m > 70.0:
        rock = 90.0 * sin(y_m * 0.21) * cos(x_m * 0.17) + 70.0 * sin((x_m + y_m) * 0.13)
        height += max(0.0, rock) * max(0.0, min(1.0, (x_m - 70.0) / 30.0))

    # Narrow south inlet.
    inlet = abs(x_m) < 11.0 and y_m < -20.0
    if inlet:
        channel = max(0.0, 1.0 - abs(x_m) / 11.0)
        height = min(height, 20.0 - 160.0 * channel)

    # Sheltered lake bowl.
    lake = hypot(x_m - 4.0, y_m - 46.0)
    if lake < 38.0:
        bowl = 1.0 - lake / 38.0
        height = min(height, 30.0 - 280.0 * bowl)

    # Keep the outer landscape underwater so the ocean has a seabed.
    if radius > 210.0:
        height = min(height, -350.0)
    return height


def write_heightmap():
    samples = []
    for j in range(LANDSCAPE_RES):
        y_m = -LANDSCAPE_HALF_CM / 100.0 + j * LANDSCAPE_SCALE / 100.0
        for i in range(LANDSCAPE_RES):
            x_m = -LANDSCAPE_HALF_CM / 100.0 + i * LANDSCAPE_SCALE / 100.0
            stored = int(round(32768.0 + height_cm(x_m, y_m) * 128.0 / LANDSCAPE_SCALE))
            samples.append(max(0, min(65535, stored)))
    path = SAVED / "island_height.png"
    write_png16(path, LANDSCAPE_RES, LANDSCAPE_RES, samples)
    return path


def landscape_material():
    mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_Island", ROOT, ue.Material, ue.MaterialFactoryNew())
    check(mat, "island material")
    color = ue.MaterialEditingLibrary.create_material_expression(
        mat, ue.MaterialExpressionConstant3Vector, -320, 0)
    color.set_editor_property("constant", ue.LinearColor(0.62, 0.54, 0.38, 1.0))
    rough = ue.MaterialEditingLibrary.create_material_expression(
        mat, ue.MaterialExpressionConstant, -320, 140)
    rough.set_editor_property("r", 0.86)
    check(ue.MaterialEditingLibrary.connect_material_property(
        color, "", ue.MaterialProperty.MP_BASE_COLOR), "island colour")
    check(ue.MaterialEditingLibrary.connect_material_property(
        rough, "", ue.MaterialProperty.MP_ROUGHNESS), "island roughness")
    errors = ue.MaterialEditingLibrary.recompile_material(mat)
    if errors:
        raise RuntimeError("island material: " + "\n".join(errors))
    return mat


def load_asset(path):
    asset = ue.load_asset(path)
    if asset is None:
        raise RuntimeError("Missing engine asset " + path)
    return asset


def apply_body_defaults(body, material, lod, underwater, waves=None):
    component = body.get_water_body_component()
    component.set_water_material(load_asset(material))
    component.set_water_static_mesh_material(load_asset(lod))
    component.set_editor_property("water_hlod_material", load_asset(HLOD))
    component.set_underwater_post_process_material(load_asset(underwater))
    component.set_water_info_material(load_asset(WATER_INFO))
    if waves and component.get_water_waves() is None:
        reference = ue.WaterWavesAssetReference()
        reference.set_editor_property("water_waves_asset", load_asset(waves))
        body.set_water_waves(reference)
    return component


def reset_spline(body, points):
    spline = body.get_water_body_component().get_water_spline()
    spline.set_spline_points(
        [ue.Vector(x, y, z) for x, y, z in points],
        ue.SplineCoordinateSpace.LOCAL,
        True)
    # SetSplinePoints does not broadcast WaterSplineDataChanged.
    spline.k2_synchronize_and_broadcast_data_change()


def lighting():
    sun = spawn(ue.DirectionalLight, "Sun", (0, 0, 40), -109, -50)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=8.0, atmosphere_sun_light=True, light_source_angle=2.2))
    spawn(ue.SkyAtmosphere, "Sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 20))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=3.0))


def add_blueprint_component(blueprint, component_class):
    subsystem = ue.get_engine_subsystem(ue.SubobjectDataSubsystem)
    handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
    check(handles, "blueprint subobject handles")
    params = ue.AddNewSubobjectParams()
    params.set_editor_property("parent_handle", handles[0])
    params.set_editor_property("new_class", component_class)
    params.set_editor_property("blueprint_context", blueprint)
    handle, fail_reason = subsystem.add_new_subobject(params)
    if fail_reason and str(fail_reason):
        raise RuntimeError(f"Could not add {component_class}: {fail_reason}")
    data = subsystem.k2_find_subobject_data_from_handle(handle)
    component = ue.SubobjectDataBlueprintFunctionLibrary.get_object_for_blueprint(data, blueprint)
    return check(component, "blueprint component " + str(component_class))


def configure_pontoons(buoyancy):
    data = buoyancy.get_editor_property("buoyancy_data")
    pontoons = []
    for offset in ((30, 30, -20), (30, -30, -20), (-30, 30, -20), (-30, -30, -20)):
        pontoon = ue.SphericalPontoon()
        pontoon.set_editor_property("relative_location", ue.Vector(*offset))
        pontoon.set_editor_property("radius", 28.0)
        pontoons.append(pontoon)
    data.set_editor_property("pontoons", pontoons)
    buoyancy.set_editor_property("buoyancy_data", data)


def create_float_class():
    factory = ue.BlueprintFactory()
    factory.set_editor_property("parent_class", ue.StaticMeshActor)
    blueprint = check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "BP_VanillaFloat", ROOT, ue.Blueprint, factory), "float blueprint")
    buoyancy = add_blueprint_component(blueprint, ue.BuoyancyComponent.static_class())
    configure_pontoons(buoyancy)
    check(ue.BlueprintEditorLibrary.compile_blueprint(blueprint), "compile float blueprint")
    generated = blueprint.generated_class()
    defaults = ue.get_default_object(generated)
    mesh = defaults.static_mesh_component
    check(mesh, "float mesh default")
    mesh.set_mobility(ue.ComponentMobility.MOVABLE)
    mesh.set_static_mesh(load_asset("/Engine/BasicShapes/Cube.Cube"))
    mesh.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
    mesh.set_collision_object_type(ue.CollisionChannel.ECC_PHYSICS_BODY)
    mesh.set_simulate_physics(True)
    mesh.set_enable_gravity(True)
    mesh.set_mass_override_in_kg(ue.Name("None"), 40.0, True)
    check(ue.BlueprintEditorLibrary.compile_blueprint(blueprint), "recompile float blueprint")
    ue.EditorAssetLibrary.save_asset(blueprint.get_path_name())
    return generated


def spawn_float(label, point, scale, float_class):
    actor = spawn(float_class, label, point)
    actor.set_actor_scale3d(ue.Vector(*scale))
    mesh = actor.static_mesh_component
    check(mesh, "float mesh " + label)
    mesh.set_simulate_physics(True)
    return actor


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if ue.EditorAssetLibrary.does_directory_exist(ROOT) and ue.EditorAssetLibrary.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}.")

    SAVED.mkdir(parents=True, exist_ok=True)
    height_path = write_heightmap()
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new vanilla water")
    material = landscape_material()

    landscape_sub = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
    landscape = check(landscape_sub.create_landscape(
        ue.Vector(0.0, 0.0, 0.0),
        ue.Rotator(0.0, 0.0, 0.0),
        ue.Vector(LANDSCAPE_SCALE, LANDSCAPE_SCALE, LANDSCAPE_SCALE),
        ue.IntPoint(LANDSCAPE_COMPONENTS, LANDSCAPE_COMPONENTS),
        1,
        LANDSCAPE_QUADS,
        material,
        2), "create landscape")
    landscape.set_actor_label("Landscape | Vanilla island")
    landscape_sub.import_heightmap_from_file(landscape, "Layer", str(height_path), False, False)

    zone = spawn(ue.WaterZone, "Water | Zone", (0, 0, 0))
    mesh = zone.get_editor_property("water_mesh")
    mesh.set_editor_property("far_distance_material", load_asset(FAR_MESH))
    mesh.set_editor_property("far_distance_mesh_extent", 4000000.0)
    zone.set_far_mesh_material(load_asset(FAR_MESH))
    zone.set_editor_property("render_target_resolution", ue.IntPoint(1024, 1024))

    brushes = [
        actor for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
        if actor.get_class().get_name() == "WaterBrushManager"
    ]
    if brushes:
        brush = brushes[0]
    else:
        brush_cls = ue.load_class(None, "/Script/WaterEditor.WaterBrushManager")
        check(brush_cls, "WaterBrushManager class")
        brush = check(ue.get_editor_subsystem(ue.EditorActorSubsystem).spawn_actor_from_class(
            brush_cls, ue.Vector(0, 0, 0), ue.Rotator(0, 0, 0)), "brush manager")
    brush.set_actor_label("Water | Brush manager")
    if hasattr(brush, "setup_default_materials"):
        brush.setup_default_materials()

    ocean = spawn(ue.WaterBodyOcean, "Water | Ocean", (0, 0, 0))
    ocean_comp = apply_body_defaults(ocean, OCEAN_MAT, OCEAN_LOD, UNDERWATER, OCEAN_WAVES)
    # Ocean spline is the landscape-brush shoreline. A factory 200 m square carved
    # the sculpted island, so the spline follows the intended coast instead.
    coast = []
    for i in range(24):
        angle = 2.0 * pi * i / 24.0
        radius = 12600.0 + 800.0 * sin(angle * 3.0) + 500.0 * cos(angle * 2.0)
        coast.append((radius * cos(angle), radius * sin(angle), 0.0))
    reset_spline(ocean, coast)
    ocean_comp.set_editor_property("collision_extents", ue.Vector(25600.0, 25600.0, 10000.0))
    ocean_comp.set_editor_property("ocean_extents", ue.Vector2D(51200.0, 51200.0))
    if hasattr(ocean_comp, "fill_water_zone_with_ocean"):
        ocean_comp.fill_water_zone_with_ocean()

    lake = spawn(ue.WaterBodyLake, "Water | Lake", (4.0, 46.0, 0.3))
    apply_body_defaults(lake, LAKE_MAT, LAKE_LOD, UNDERWATER, LAKE_WAVES)
    reset_spline(lake, ((-2800, -2200, 0), (3000, -1800, 0), (2600, 2400, 0), (-2400, 2200, 0)))

    river = spawn(ue.WaterBodyRiver, "Water | River", (0, 0, 0))
    river_comp = apply_body_defaults(river, RIVER_MAT, RIVER_LOD, UNDERWATER)
    river_comp.set_lake_transition_material(load_asset(RIVER_TO_LAKE))
    river_comp.set_ocean_transition_material(load_asset(RIVER_TO_OCEAN))
    reset_spline(river, ((200, 1800, 20), (80, -2000, 10), (0, -7000, 0), (0, -12000, 0)))

    float_class = create_float_class()
    spawn_float("Float | Ocean crate", (-40.0, -165.0, 1.2), (1.2, 1.2, 0.7), float_class)
    spawn_float("Float | Lake crate", (10.0, 44.0, 1.4), (1.0, 1.0, 0.6), float_class)

    lighting()
    for label, point, pitch, yaw, fov in cameras():
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    if hasattr(brush, "force_update"):
        brush.force_update()

    ue.get_editor_subsystem(ue.EditorActorSubsystem).select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "vanilla water content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "vanilla water map")
    ue.log(f"Vanilla water built: {LEVEL}")


if __name__ == "__main__":
    build()
