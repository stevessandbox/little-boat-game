"""Build the isolated v08.7 native Water shoreline and buoyancy review. Never write protected maps."""
from math import atan2, cos, exp, hypot, pi, sin
from pathlib import Path
import struct
import sys
import zlib

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
from build_lab import check, spawn

ROOT = "/Game/WaterLab_v087NativeWaterReview"
LEVEL = ROOT + "/L_WaterLab_v087NativeWaterReview"
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v081SimpleBeach",
    "/Game/WaterLab_v084TerrainBoundary",
    "/Game/WaterLab_v085HybridWater",
    "/Game/WaterLab_v086VanillaWater",
)
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview"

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
        ("Gameplay", (-170.0, -185.0, 14.0), -16.0, 44.0, 70.0),
        ("Overhead", (0.0, 0.0, 240.0), -90.0, 90.0, 70.0),
        ("BeachGentle", (6.0, -148.0, 3.2), -8.0, 88.0, 62.0),
        ("BeachCurved", (-118.0, -92.0, 3.4), -8.0, 38.0, 60.0),
        ("RockShore", (148.0, -8.0, 4.0), -8.0, 188.0, 58.0),
        ("SteepCoast", (8.0, 148.0, 6.0), -10.0, -92.0, 58.0),
        ("InletClose", (0.0, -118.0, 3.6), -6.0, 90.0, 62.0),
        ("InletOcean", (2.0, -138.0, 3.0), -4.0, 90.0, 64.0),
        ("LakeClose", (4.0, 28.0, 4.2), -12.0, 80.0, 60.0),
        ("Underwater", (-80.0, -155.0, -2.6), 6.0, 40.0, 80.0),
        ("UnderwaterUp", (-80.0, -155.0, -3.4), 58.0, 18.0, 80.0),
        ("SurfaceCross", (-80.0, -155.0, 0.4), -2.0, 40.0, 75.0),
        ("BoatOcean", (-48.0, -168.0, 3.6), -8.0, 48.0, 55.0),
        ("BoatShallow", (8.0, -142.0, 3.4), -8.0, 80.0, 58.0),
        ("BoatInlet", (0.0, -108.0, 3.8), -8.0, 90.0, 58.0),
        ("BoatLake", (8.0, 40.0, 4.0), -12.0, 30.0, 55.0),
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
    """Island with a long south beach, curved west shore, east rocks, inlet, lake and steep north."""
    radius = hypot(x_m, y_m)
    shore = 122.0 + 8.0 * sin(x_m * 0.03) + 6.0 * cos(y_m * 0.025)
    if x_m > 50.0:
        shore -= 6.0
    inland = shore - radius

    if inland < -28.0:
        height = -380.0 - 6.0 * (-inland - 28.0)
    elif inland < 0.0:
        t = (inland + 28.0) / 28.0
        height = -140.0 + 140.0 * t
    else:
        height = 28.0 + min(inland, 36.0) * 12.0

    # Long gentle south beach.
    if y_m < -55.0 and abs(x_m) < 78.0:
        beach = max(0.0, min(1.0, (-55.0 - y_m) / 78.0))
        beach_h = 55.0 - 150.0 * beach
        height = height * (1.0 - 0.72 * beach) + beach_h * 0.72 * beach

    # Curved south-west shelf.
    curve = hypot(x_m + 70.0, y_m + 70.0)
    if curve < 55.0 and x_m < -20.0 and y_m < -20.0:
        t = 1.0 - curve / 55.0
        height = min(height, 20.0 - 90.0 * t)

    # Steep north coast.
    if y_m > 68.0:
        steep = max(0.0, min(1.0, (y_m - 68.0) / 28.0))
        height += 480.0 * steep

    # Irregular east headland.
    if x_m > 62.0:
        rock = 80.0 * sin(y_m * 0.23) * cos(x_m * 0.19) + 55.0 * sin((x_m + y_m) * 0.15)
        height += max(-20.0, rock) * max(0.0, min(1.0, (x_m - 62.0) / 28.0))

    # Narrow winding south inlet.
    inlet_x = 6.0 * sin((y_m + 20.0) * 0.045)
    if y_m < -18.0 and abs(x_m - inlet_x) < 13.0:
        channel = max(0.0, 1.0 - abs(x_m - inlet_x) / 13.0)
        height = min(height, 8.0 - 150.0 * channel)

    # Sheltered lake bowl.
    lake = hypot(x_m - 4.0, y_m - 46.0)
    if lake < 36.0:
        bowl = 1.0 - lake / 36.0
        height = min(height, 18.0 - 260.0 * bowl)

    if radius > 205.0:
        height = min(height, -340.0)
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
    stations = (
        (40.0, 36.0, -24.0, 34.0),
        (40.0, -36.0, -24.0, 34.0),
        (14.0, 40.0, -26.0, 36.0),
        (14.0, -40.0, -26.0, 36.0),
        (-14.0, 40.0, -26.0, 36.0),
        (-14.0, -40.0, -26.0, 36.0),
        (-40.0, 36.0, -24.0, 34.0),
        (-40.0, -36.0, -24.0, 34.0),
    )
    for x, y, z, radius in stations:
        pontoon = ue.SphericalPontoon()
        pontoon.set_editor_property("relative_location", ue.Vector(x, y, z))
        pontoon.set_editor_property("radius", radius)
        pontoons.append(pontoon)
    data.set_editor_property("pontoons", pontoons)
    data.set_editor_property("buoyancy_coefficient", 1.4)
    data.set_editor_property("buoyancy_damp", 800.0)
    data.set_editor_property("buoyancy_damp2", 1.0)
    try:
        data.set_editor_property("apply_drag_forces_in_water", True)
    except Exception:
        pass
    buoyancy.set_editor_property("buoyancy_data", data)


def configure_boat_mesh(mesh):
    mesh.set_mobility(ue.ComponentMobility.MOVABLE)
    mesh.set_static_mesh(load_asset("/Engine/BasicShapes/Cube.Cube"))
    mesh.set_collision_profile_name("PhysicsActor")
    mesh.set_collision_object_type(ue.CollisionChannel.ECC_PHYSICS_BODY)
    mesh.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
    mesh.set_editor_property("generate_overlap_events", True)
    mesh.set_simulate_physics(True)
    mesh.set_enable_gravity(True)
    mesh.set_mass_override_in_kg(ue.Name("None"), 80.0, True)
    mesh.set_linear_damping(0.25)
    mesh.set_angular_damping(1.6)


def create_boat_class():
    factory = ue.BlueprintFactory()
    factory.set_editor_property("parent_class", ue.StaticMeshActor)
    blueprint = check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "BP_NativeTestBoat", ROOT, ue.Blueprint, factory), "boat blueprint")
    buoyancy = add_blueprint_component(blueprint, ue.BuoyancyComponent.static_class())
    configure_pontoons(buoyancy)
    check(ue.BlueprintEditorLibrary.compile_blueprint(blueprint), "compile boat blueprint")
    generated = blueprint.generated_class()
    defaults = ue.get_default_object(generated)
    mesh = defaults.static_mesh_component
    check(mesh, "boat mesh default")
    configure_boat_mesh(mesh)
    check(ue.BlueprintEditorLibrary.compile_blueprint(blueprint), "recompile boat blueprint")
    defaults = ue.get_default_object(blueprint.generated_class())
    configure_boat_mesh(defaults.static_mesh_component)
    buoyancy = defaults.get_component_by_class(ue.BuoyancyComponent)
    if buoyancy:
        configure_pontoons(buoyancy)
    check(ue.BlueprintEditorLibrary.compile_blueprint(blueprint), "final boat compile")
    defaults = ue.get_default_object(blueprint.generated_class())
    configure_boat_mesh(defaults.static_mesh_component)
    ue.EditorAssetLibrary.save_asset(blueprint.get_path_name())
    return blueprint.generated_class()


def spawn_boat(label, point, yaw, boat_class):
    actor = spawn(boat_class, label, point, yaw)
    actor.set_actor_scale3d(ue.Vector(4.0, 1.4, 0.5))
    mesh = actor.static_mesh_component
    check(mesh, "boat mesh " + label)
    configure_boat_mesh(mesh)
    return actor


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if ue.EditorAssetLibrary.does_directory_exist(ROOT) and ue.EditorAssetLibrary.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}.")

    SAVED.mkdir(parents=True, exist_ok=True)
    height_path = write_heightmap()
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new native water review")
    material = landscape_material()

    landscape_sub = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
    landscape = check(landscape_sub.create_landscape(
        ue.Vector(0.0, 0.0, 0.0),
        ue.Rotator(roll=0.0, pitch=0.0, yaw=0.0),
        ue.Vector(LANDSCAPE_SCALE, LANDSCAPE_SCALE, LANDSCAPE_SCALE),
        ue.IntPoint(LANDSCAPE_COMPONENTS, LANDSCAPE_COMPONENTS),
        1,
        LANDSCAPE_QUADS,
        material,
        2), "create landscape")
    landscape.set_actor_label("Landscape | Review island")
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
            brush_cls, ue.Vector(0, 0, 0), ue.Rotator(roll=0.0, pitch=0.0, yaw=0.0)), "brush manager")
    brush.set_actor_label("Water | Brush manager")
    if hasattr(brush, "setup_default_materials"):
        brush.setup_default_materials()

    ocean = spawn(ue.WaterBodyOcean, "Water | Ocean", (0, 0, 0))
    ocean_comp = apply_body_defaults(ocean, OCEAN_MAT, OCEAN_LOD, UNDERWATER, OCEAN_WAVES)
    coast = []
    for i in range(32):
        angle = 2.0 * pi * i / 32.0
        radius = 12400.0 + 700.0 * sin(angle * 3.0) + 400.0 * cos(angle * 2.0)
        coast.append((radius * cos(angle), radius * sin(angle), 0.0))
    reset_spline(ocean, coast)
    ocean_comp.set_editor_property("collision_extents", ue.Vector(25600.0, 25600.0, 10000.0))
    ocean_comp.set_editor_property("ocean_extents", ue.Vector2D(51200.0, 51200.0))

    lake = spawn(ue.WaterBodyLake, "Water | Lake", (4.0, 46.0, 0.2))
    apply_body_defaults(lake, LAKE_MAT, LAKE_LOD, UNDERWATER, LAKE_WAVES)
    lake_pts = []
    for i in range(16):
        angle = 2.0 * pi * i / 16.0
        lake_pts.append((3200.0 * cos(angle), 3000.0 * sin(angle), 0.0))
    reset_spline(lake, lake_pts)

    river = spawn(ue.WaterBodyRiver, "Water | River", (0, 0, 0))
    river_comp = apply_body_defaults(river, RIVER_MAT, RIVER_LOD, UNDERWATER)
    river_comp.set_lake_transition_material(load_asset(RIVER_TO_LAKE))
    river_comp.set_ocean_transition_material(load_asset(RIVER_TO_OCEAN))
    river_pts = []
    for y in (2200.0, 400.0, -1800.0, -4200.0, -7000.0, -9800.0, -12400.0):
        river_pts.append((600.0 * sin((y + 2000.0) * 0.00045), y, 0.0))
    reset_spline(river, river_pts)

    boat_class = create_boat_class()
    spawn_boat("Boat | Ocean", (-42.0, -162.0, 4.8), 20.0, boat_class)
    spawn_boat("Boat | Lake", (6.0, 44.0, 5.0), 10.0, boat_class)
    spawn_boat("Boat | Inlet", (2.0, -108.0, 0.9), 90.0, boat_class)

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
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "native water review content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "native water review map")
    ue.log(f"Native water review built: {LEVEL}")


if __name__ == "__main__":
    build()
