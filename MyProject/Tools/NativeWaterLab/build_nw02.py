"""Build the isolated NW02 shoreline test map. Does not modify NW01 or WaterLab."""
from pathlib import Path
import math

import unreal as ue


ROOT = "/Game/NativeWaterLab"
LEVEL = ROOT + "/L_NW02_Shoreline"
NATIVE_OCEAN = "/Water/Materials/WaterSurface/Water_Material_Ocean"
NATIVE_OCEAN_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD"
NATIVE_UNDERWATER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume"
NATIVE_WATER_INFO = "/Water/Materials/WaterInfo/DrawWaterInfo"
SOURCE_OCEAN_MI = ROOT + "/MI_NW01_Ocean"
SOURCE_OCEAN_LOD = ROOT + "/MI_NW01_Ocean_LOD"
SOURCE_WAVES = ROOT + "/GW_NW01_Boat"
MI_OCEAN = ROOT + "/MI_NW02_Ocean"
MI_OCEAN_LOD = ROOT + "/MI_NW02_Ocean_LOD"
WAVES = ROOT + "/GW_NW02_Shore"
MESH_PATH = ROOT + "/SM_NW02_Island"
PLANE = "/Engine/BasicShapes/Plane"
SPHERE = "/Engine/BasicShapes/Sphere"
CUBE = "/Engine/BasicShapes/Cube"
REPORT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "build_nw02.txt"

assets = ue.EditorAssetLibrary
materials = ue.MaterialEditingLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LINES = []

# Island coastline used as the native ocean hole. Water exists outside this spline.
# The inlet is cut into the spline so the channel stays on the water side.
# The north ridge and basin sit inside this loop so they are not open ocean.
ISLAND_SPLINE_M = (
    (-38.0, -34.0), (-22.0, -42.0), (-8.0, -44.0), (8.0, -44.0), (22.0, -40.0), (36.0, -32.0),
    (44.0, -18.0), (46.0, -8.0),
    (46.0, -6.5), (32.0, -5.5), (22.0, -4.0), (15.0, -3.2),
    (15.0, 3.2), (22.0, 4.0), (32.0, 5.5), (46.0, 6.5),
    (46.0, 8.0), (44.0, 20.0), (36.0, 36.0), (22.0, 46.0),
    (8.0, 50.0), (-8.0, 50.0), (-24.0, 44.0),
    (-38.0, 28.0), (-42.0, 8.0), (-42.0, -12.0), (-40.0, -26.0),
)


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def check(result, operation):
    if not result:
        raise RuntimeError("NativeWaterLab NW02: " + operation + " failed")
    return result


def load(path):
    asset = ue.load_object(None, path if "." in path.rsplit("/", 1)[-1] else f"{path}.{path.rsplit('/', 1)[-1]}")
    if asset is None:
        asset = assets.load_asset(path)
    return check(asset, "load " + path)


def vector_m(point):
    return ue.Vector(*(v * 100.0 for v in point))


def spawn(kind, label, point, yaw=0.0, pitch=0.0):
    rotation = ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw)
    actor = check(actors.spawn_actor_from_class(kind, vector_m(point), rotation), label)
    actor.set_actor_label(label)
    return actor


def new_asset(name, asset_type, factory):
    return check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, asset_type, factory), name)


def ensure_duplicate(source, dest):
    if assets.does_asset_exist(dest):
        return load(dest)
    return check(assets.duplicate_asset(source, dest), "duplicate " + dest)


def solid_material(name, colour, roughness):
    if assets.does_asset_exist(ROOT + "/" + name):
        return load(ROOT + "/" + name)
    material = new_asset(name, ue.Material, ue.MaterialFactoryNew())
    colour_node = materials.create_material_expression(material, ue.MaterialExpressionConstant3Vector, -320, 0)
    colour_node.set_editor_property("constant", ue.LinearColor(*colour, 1.0))
    rough = materials.create_material_expression(material, ue.MaterialExpressionConstant, -320, 140)
    rough.set_editor_property("r", roughness)
    check(materials.connect_material_property(colour_node, "", ue.MaterialProperty.MP_BASE_COLOR), name + " colour")
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), name + " roughness")
    errors = materials.recompile_material(material)
    if errors:
        raise RuntimeError(name + " compile: " + "\n".join(errors))
    assets.save_loaded_asset(material)
    return material


def add_terrain(actor):
    existing = actor.get_component_by_class(ue.WaterTerrainComponent)
    if existing:
        return existing
    subsystem = ue.get_engine_subsystem(ue.SubobjectDataSubsystem)
    handles = subsystem.k2_gather_subobject_data_for_instance(actor)
    check(handles, "terrain subobject handles")
    params = ue.AddNewSubobjectParams()
    params.set_editor_property("parent_handle", handles[0])
    params.set_editor_property("new_class", ue.WaterTerrainComponent)
    subsystem.add_new_subobject(params)
    return check(actor.get_component_by_class(ue.WaterTerrainComponent), "WaterTerrainComponent")


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(edge0, edge1, x):
    if edge1 == edge0:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def island_height(x, y):
    """Placeholder island height in metres. Water plane is z=0."""
    radius = math.hypot(x, y)
    z = -6.8

    # Soft island mound. Waterline sits near radius 44 m before local overrides.
    mound = 3.0 * (1.0 - smoothstep(10.0, 44.0, radius))
    shelf = -0.35 - 0.10 * max(0.0, radius - 44.0)
    z = max(z, mound if radius < 44.0 else shelf)

    # Area A: south sandy beach. Straight centre, curved southwest, steeper southeast.
    if y < -8.0 and x > -34.0:
        if x < -10.0:
            shore = -40.0 - 3.5 * math.sin((x + 10.0) * 0.09)
            slope = 0.070
        elif x > 12.0:
            shore = -38.0
            slope = 0.140
        else:
            shore = -43.0
            slope = 0.065
        if y >= shore:
            z = min(2.5, slope * (y - shore))
        else:
            z = max(-6.8, -0.18 - 0.16 * (shore - y))

    # Area D: west rocky shore, steeper than the south beach.
    if x < -12.0 and -24.0 < y < 26.0:
        shore = -40.0
        if x <= shore:
            z = max(-6.8, -0.55 - 0.22 * (shore - x))
        else:
            z = min(3.2, 0.18 + 0.26 * (x - shore))

    # Area B: east inlet and cove. Mouth is wider than the inner throat.
    if 8.0 < x < 50.0 and abs(y) < 16.0:
        cove = math.hypot(x - 18.0, y)
        if x > 34.0:
            half_width = 6.4
        elif x > 22.0:
            half_width = 3.6
        else:
            half_width = 5.2
        in_channel = abs(y) < half_width and 14.0 < x < 50.0
        if cove < 11.0:
            z = min(z, -1.25 + 0.07 * cove)
        elif in_channel:
            z = min(z, -1.55 if x > 34.0 else -1.05)
        else:
            bank = 1.7 + 0.10 * max(0.0, abs(y) - half_width)
            z = max(z, min(2.5, bank))

    # Area C: north raised ridge and inland basin. Basin stays below sea level.
    # The ridge is dry land; the basin is not connected by a carved channel.
    if y > 16.0 and abs(x) < 18.0:
        if y >= 50.0:
            z = max(-6.8, -0.22 - 0.16 * (y - 50.0))
        elif y >= 42.0:
            z = 0.09 * (50.0 - y)
        elif y >= 38.0:
            z = 1.15
        elif y >= 26.0:
            z = -0.85
        else:
            z = max(z, 0.35 + 0.14 * (26.0 - y))

    # Keep a dry plateau over the origin so any residual ocean-spline hole is covered.
    if radius < 12.0:
        z = max(z, 2.8)
    return z


def build_island_mesh(material):
    if assets.does_asset_exist(MESH_PATH):
        mesh = load(MESH_PATH)
        mesh.set_material(0, material)
        return mesh
    spacing = 2.0
    half = 120.0
    count = int(half * 2.0 / spacing) + 1
    points = []
    uvs = []
    colours = []
    for iy in range(count):
        y = -half + iy * spacing
        for ix in range(count):
            x = -half + ix * spacing
            z = island_height(x, y)
            points.append((x, y, z))
            uvs.append((ix / (count - 1), iy / (count - 1)))
            sand = 0.62 if z > -0.2 else 0.50
            colours.append((sand, sand * 0.86, sand * 0.62))
    triangles = []
    for iy in range(count - 1):
        for ix in range(count - 1):
            a = iy * count + ix
            b = a + 1
            c = a + count
            d = c + 1
            triangles.append((a, b, c))
            triangles.append((b, d, c))
    buffers = ue.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [vector_m(p) for p in points]
    buffers.vertex_colors = [ue.LinearColor(*c, 1.0) for c in colours]
    buffers.uv0 = [ue.Vector2D(*uv) for uv in uvs]
    # Geometry Script uses clockwise winding, opposite the generator.
    buffers.triangles = [ue.IntVector(a, c, b) for a, b, c in triangles]
    dynamic = ue.DynamicMesh()
    ue.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic, buffers)
    options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = True
    options.enable_recompute_tangents = True
    options.enable_collision = True
    mesh, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dynamic, MESH_PATH, options)
    check(mesh, f"island mesh {outcome}")
    mesh.set_material(0, material)
    assets.save_loaded_asset(mesh)
    log(f"island mesh verts={len(points)} tris={len(triangles)}")
    for label, x, y in (
        ("origin", 0.0, 0.0),
        ("south waterline", 0.0, -43.0),
        ("south offshore", 0.0, -58.0),
        ("inlet mouth", 40.0, 0.0),
        ("cove", 18.0, 0.0),
        ("ridge", 0.0, 40.0),
        ("basin", 0.0, 32.0),
        ("ridge camera", 16.0, 68.0),
        ("north waterline", 0.0, 50.0),
        ("west shore", -40.0, 0.0),
    ):
        log(f"height {label} ({x:.1f},{y:.1f})={island_height(x, y):.2f} m")
    return mesh


def spawn_mesh(label, mesh, material, point, scale, yaw=0.0):
    actor = spawn(ue.StaticMeshActor, label, point, yaw)
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_material(0, material)
    actor.set_actor_scale3d(ue.Vector(*scale))
    add_terrain(actor)
    return actor


def water_info_mesh_name(ocean):
    info = next(
        (component for component in ocean.get_components_by_class(ue.StaticMeshComponent)
         if component.get_name() == "WaterInfoMeshComponent"),
        None,
    )
    mesh = info.static_mesh if info else None
    return mesh.get_name() if mesh else None


def set_island_spline(ocean, body):
    spline = body.get_water_spline()
    check(spline, "ocean spline")
    points = [ue.Vector(x * 100.0, y * 100.0, 0.0) for x, y in ISLAND_SPLINE_M]
    if hasattr(spline, "reset_spline"):
        spline.reset_spline(points)
    else:
        check(spline.get_number_of_spline_points() >= 3, "factory ocean spline")
        while spline.get_number_of_spline_points() > len(points):
            spline.remove_spline_point(spline.get_number_of_spline_points() - 1, False)
        while spline.get_number_of_spline_points() < len(points):
            spline.add_spline_point(points[spline.get_number_of_spline_points()], ue.SplineCoordinateSpace.LOCAL, False)
        for index, point in enumerate(points):
            spline.set_location_at_spline_point(index, point, ue.SplineCoordinateSpace.LOCAL, False)
            try:
                spline.set_spline_point_type(index, ue.SplinePointType.LINEAR, False)
            except Exception:
                pass
        spline.set_closed_loop(True, False)
        spline.update_spline()
    # Inlet is about 10 m wide. Default 4096 cm dilation would close it.
    body.set_editor_property("shape_dilation", 256.0)
    before = water_info_mesh_name(ocean)
    body.call_method("FillWaterZoneWithOcean")
    after = water_info_mesh_name(ocean)
    log(f"info mesh before={before} after={after}")
    check(after, "ocean info mesh")
    dilated = next(
        (component for component in ocean.get_components_by_class(ue.StaticMeshComponent)
         if component.get_name() == "DilatedWaterInfoMeshComponent"),
        None,
    )
    check(dilated and dilated.static_mesh, "dilated ocean info mesh")
    log(f"spline_points={spline.get_number_of_spline_points()} dilation=256")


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
    check(assigned, "assign waves")
    ocean.set_water_waves(reference)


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
    views = [
        ("Overview", (0.0, -36.0, 128.0), -62.0, 90.0, 62.0),
        ("LowBeach", (0.0, -60.0, 6.0), -20.0, 90.0, 56.0),
        ("ShoreClose", (0.0, -52.0, 3.2), -18.0, 90.0, 50.0),
        ("Inlet", (54.0, 0.0, 5.4), -14.0, 180.0, 56.0),
        ("Ridge", (22.0, 54.0, 18.0), -28.0, -128.0, 80.0),
        ("Rocks", (-58.0, -2.0, 6.5), -18.0, 2.0, 52.0),
    ]
    for label, point, pitch, yaw, fov in views:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(
            dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Overview":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
            start = spawn(ue.PlayerStart, "PlayerStart", point, yaw, pitch)
            start.set_actor_label("PlayerStart")


def build():
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous(["/Water", ROOT], True)
    if assets.does_asset_exist(LEVEL):
        check(assets.delete_asset(LEVEL), "delete previous NW02 map")
    if assets.does_asset_exist(MESH_PATH):
        check(assets.delete_asset(MESH_PATH), "delete previous NW02 island mesh")
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new map")
    sand = solid_material("M_NW02_Sand", (0.67, 0.58, 0.40), 0.88)
    rock = solid_material("M_NW02_Rock", (0.38, 0.37, 0.35), 0.78)
    seabed = solid_material("M_NW02_Seabed", (0.46, 0.42, 0.32), 0.90)
    ocean_mi = ensure_duplicate(SOURCE_OCEAN_MI, MI_OCEAN)
    ocean_lod = ensure_duplicate(SOURCE_OCEAN_LOD, MI_OCEAN_LOD)
    waves = ensure_duplicate(SOURCE_WAVES, WAVES)
    island_mesh = build_island_mesh(sand)

    spawn_mesh("Seabed", load(PLANE), seabed, (0.0, 0.0, -8.0), (700.0, 700.0, 1.0))
    spawn_mesh("Island", island_mesh, sand, (0.0, 0.0, 0.0), (1.0, 1.0, 1.0))

    rocks = [
        ("Rock A", SPHERE, (-40.5, -6.0, 0.35), (3.2, 2.4, 2.0), 20.0),
        ("Rock B", CUBE, (-42.2, 2.0, 0.45), (2.6, 1.8, 2.4), 35.0),
        ("Rock C", SPHERE, (-39.2, 10.0, 0.25), (2.2, 2.8, 1.7), -15.0),
        ("Rock D", CUBE, (-43.5, -16.0, 0.15), (1.8, 2.4, 1.6), 55.0),
        ("Rock Cluster 1", SPHERE, (-42.6, 6.5, 0.12), (1.4, 1.2, 1.1), 0.0),
        ("Rock Cluster 2", CUBE, (-43.6, 7.6, 0.18), (1.1, 1.3, 1.4), 25.0),
        ("Rock Cluster 3", SPHERE, (-41.8, 8.4, 0.08), (1.0, 1.1, 0.9), 40.0),
    ]
    for label, path, point, scale, yaw in rocks:
        spawn_mesh(label, load(path), rock, point, scale, yaw)

    zone = spawn(ue.WaterZone, "WaterZone", (0, 0, 0))
    ocean = spawn(ue.WaterBodyOcean, "WaterBodyOcean", (0, 0, 0))
    body = ocean.get_water_body_component()
    body.set_water_material(ocean_mi)
    body.set_water_static_mesh_material(ocean_lod)
    body.set_underwater_post_process_material(load(NATIVE_UNDERWATER))
    body.set_water_info_material(load(NATIVE_WATER_INFO))
    try:
        body.set_editor_property("affects_landscape", False)
    except Exception:
        body.set_editor_property("bAffectsLandscape", False)
    try:
        body.set_editor_property("target_wave_mask_depth", 2048.0)
    except Exception as exc:
        log(f"target_wave_mask_depth not writable: {exc}")
    assign_waves(ocean, waves)
    set_island_spline(ocean, body)
    mesh = zone.get_editor_property("WaterMesh")
    try:
        mesh.set_editor_property("far_distance_material", load("/Water/Materials/WaterSurface/Water_FarMesh"))
        mesh.set_editor_property("far_distance_mesh_extent", 4000000.0)
    except Exception as exc:
        log(f"far mesh defaults skipped: {exc}")
    ocean.set_actor_label("WaterBodyOcean")
    zone.set_actor_label("WaterZone")

    lighting()
    cameras()
    spawn(ue.Actor, "NW02 Query Origin", (0, 0, 0))
    actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "content save")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "map save")
    log(f"built {LEVEL}")
    log(f"material={body.get_water_material()}")
    log(f"waves={WAVES}")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
