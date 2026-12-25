"""Build the isolated NW04 nearshore wash map. Does not modify NW01, NW02 or WaterLab."""
from pathlib import Path

import unreal as ue


ROOT = "/Game/NativeWaterLab"
LEVEL = ROOT + "/L_NW04_NearshoreWash"
NATIVE_UNDERWATER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume"
NATIVE_WATER_INFO = "/Water/Materials/WaterInfo/DrawWaterInfo"
SOURCE_OCEAN_MI = ROOT + "/MI_NW01_Ocean"
SOURCE_OCEAN_LOD = ROOT + "/MI_NW01_Ocean_LOD"
SOURCE_WAVES = ROOT + "/GW_NW01_Boat"
MI_OCEAN = ROOT + "/MI_NW04_Ocean"
MI_OCEAN_LOD = ROOT + "/MI_NW04_Ocean_LOD"
WAVES = ROOT + "/GW_NW04_Shore"
BEACH_MESH = ROOT + "/SM_NW04_Beach"
SHEET_MESH = ROOT + "/SM_NW04_WashSheet"
SHEET_MAT = ROOT + "/M_NW04_WashSheet"
SAND_MAT = ROOT + "/M_NW04_Sand"
SEABED_MAT = ROOT + "/M_NW04_Seabed"
PLANE = "/Engine/BasicShapes/Plane"
REPORT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW04" / "build_nw04.txt"

SHORE_Y = -36.0
SLOPE = 0.065
LAND_HALF_X = 40.0
LAND_NORTH = 36.0

assets = ue.EditorAssetLibrary
materials = ue.MaterialEditingLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LINES = []

ISLAND_SPLINE_M = (
    (-LAND_HALF_X, SHORE_Y),
    (LAND_HALF_X, SHORE_Y),
    (LAND_HALF_X, LAND_NORTH),
    (-LAND_HALF_X, LAND_NORTH),
)


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def check(result, operation):
    if not result:
        raise RuntimeError("NativeWaterLab NW04: " + operation + " failed")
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
    if assets.does_asset_exist(ROOT + "/" + name):
        check(assets.delete_asset(ROOT + "/" + name), "delete " + name)
    return check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, asset_type, factory), name)


def ensure_duplicate(source, dest):
    if assets.does_asset_exist(dest):
        return load(dest)
    return check(assets.duplicate_asset(source, dest), "duplicate " + dest)


def node(material, expression, x, y, **properties):
    result = check(materials.create_material_expression(material, expression, x, y), expression.__name__)
    if properties:
        result.set_editor_properties(properties)
    return result


def connect(source, destination, pin):
    check(materials.connect_material_expressions(source, "", destination, pin), pin)


def custom(mat, name, code, size, x, y, **pins):
    expr = node(mat, ue.MaterialExpressionCustom, x, y, description=name, code=code,
                output_type=getattr(ue.CustomMaterialOutputType, f"CMOT_FLOAT{size}"))
    for pin, source in pins.items():
        materials.add_custom_input(expr, pin)
        connect(source, expr, pin)
    return expr


def scalar(mat, name, value, x, y):
    return node(mat, ue.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=value)


def vector(mat, name, colour, x, y):
    return node(mat, ue.MaterialExpressionVectorParameter, x, y,
                parameter_name=name, default_value=ue.LinearColor(*colour))


def rgba_param(mat, name, x, y):
    param = vector(mat, name, (0, 0, 0, 0), x, y)
    rgba = node(mat, ue.MaterialExpressionAppendVector, x + 280, y)
    connect(param, rgba, "A")
    check(materials.connect_material_expressions(param, "A", rgba, "B"), name)
    return rgba


def wash_texture(mat, x, y):
    tex = node(mat, ue.MaterialExpressionTextureObjectParameter, x, y, parameter_name="WashState")
    white = assets.load_asset("/Engine/EngineResources/WhiteSquareTexture")
    if white:
        tex.set_editor_property("texture", white)
    try:
        tex.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    except Exception:
        pass
    return tex


SHEET_CODE = """
float2 UV = (WorldPos.xy - WashRect.xy) * WashRect.zw;
float4 State = WashState.SampleLevel(WashStateSampler, saturate(UV), 0);
float FrontY = State.r;
float LineY = State.g;
float CoverSample = State.a;
float2 WorldMin = WashRect.xy;
float2 WorldMax = WashRect.xy + 1.0 / max(WashRect.zw, float2(1e-5, 1e-5));
float Side = smoothstep(WorldMin.x, WorldMin.x + SideFadeCm, WorldPos.x) * (1.0 - smoothstep(WorldMax.x - SideFadeCm, WorldMax.x, WorldPos.x));
float Inland = smoothstep(LineY - JoinCm, LineY - 24.0, WorldPos.y);
float Leading = 1.0 - smoothstep(FrontY - LeadCm, FrontY + 6.0, WorldPos.y);
float Open = smoothstep(0.0, 16.0, FrontY - LineY);
float Cover = saturate(max(CoverSample, Inland * Leading) * Open * Side * SheetAmount);
float Width = max(FrontY - LineY, 18.0);
float Thin = saturate((FrontY - WorldPos.y) / Width);
float Opacity = Cover * lerp(MinOpacity, MaxOpacity, Thin);
if (DebugMode > 0.5)
{
    float3 DebugColour = float3(0.05, 0.05, 0.06);
    if (DebugMode < 1.5) DebugColour = abs(WorldPos.y - LineY) < 8.0 ? float3(1.0, 0.85, 0.15) : DebugColour;
    else if (DebugMode < 2.5) DebugColour = Cover > 0.2 ? float3(0.15, 0.75, 0.95) : DebugColour;
    else if (DebugMode < 3.5) DebugColour = abs(WorldPos.y - FrontY) < 10.0 ? float3(1.0, 0.35, 0.15) : DebugColour;
    else if (DebugMode < 4.5) DebugColour = (WorldPos.y > FrontY && State.b > 0.15) ? float3(0.85, 0.45, 0.15) : DebugColour;
    else if (DebugMode < 5.5) DebugColour = float3(State.b, State.b * 0.7, 0.15);
    else DebugColour = WorldPos.y >= LineY ? float3(0.25, 0.85, 0.35) : float3(0.15, 0.25, 0.55);
    return float4(DebugColour, 1.0);
}
float3 Colour = lerp(DeepColour.rgb, ShallowColour.rgb, Thin);
return float4(Colour, Opacity);
"""

SAND_CODE = """
float2 UV = (WorldPos.xy - WashRect.xy) * WashRect.zw;
float Wet = 0.0;
float Cover = 0.0;
float LineY = MeanLineY;
float FrontY = MeanFrontY;
if (UV.x >= 0.0 && UV.x <= 1.0 && UV.y >= 0.0 && UV.y <= 1.0)
{
    float4 State = WashState.SampleLevel(WashStateSampler, UV, 0);
    FrontY = State.r;
    LineY = State.g;
    Wet = State.b;
    Cover = State.a;
}
Wet = saturate(Wet * WetAmount);
float Inland = smoothstep(LineY - JoinCm, LineY - 24.0, WorldPos.y);
float Leading = 1.0 - smoothstep(FrontY - LeadCm, FrontY + 6.0, WorldPos.y);
float Side = smoothstep(-4000.0, -4000.0 + SideFadeCm, WorldPos.x) * (1.0 - smoothstep(4000.0 - SideFadeCm, 4000.0, WorldPos.x));
float Open = smoothstep(0.0, 16.0, FrontY - LineY);
float FilmCover = saturate(max(Cover, Inland * Leading) * Open * Side * SheetAmount);
float Width = max(FrontY - LineY, 18.0);
float Thin = saturate((FrontY - WorldPos.y) / Width);
float Film = FilmCover * lerp(0.42, 0.94, Thin);
if (DebugMode > 0.5)
{
    float3 DebugColour = DryColour.rgb * 0.35;
    if (DebugMode < 1.5) DebugColour = abs(WorldPos.y - LineY) < 8.0 ? float3(1.0, 0.85, 0.15) : DebugColour;
    else if (DebugMode < 2.5) DebugColour = FilmCover > 0.2 ? float3(0.15, 0.75, 0.95) : DebugColour;
    else if (DebugMode < 3.5) DebugColour = abs(WorldPos.y - FrontY) < 10.0 ? float3(1.0, 0.35, 0.15) : DebugColour;
    else if (DebugMode < 4.5) DebugColour = (WorldPos.y > FrontY && Wet > 0.15) ? float3(0.85, 0.45, 0.15) : DebugColour;
    else if (DebugMode < 5.5) DebugColour = lerp(float3(0.12, 0.10, 0.08), float3(0.15, 0.55, 0.95), Wet);
    else DebugColour = (UV.x >= 0.0 && UV.x <= 1.0 && UV.y >= 0.0 && UV.y <= 1.0 && WorldPos.y >= LineY) ? float3(0.25, 0.85, 0.35) : float3(0.18, 0.16, 0.14);
    return float4(DebugColour, 0.92);
}
float3 SandColour = lerp(DryColour.rgb, DryColour.rgb * WetTint.rgb, Wet);
float3 WashColour = lerp(DeepColour.rgb, ShallowColour.rgb, Thin);
float3 Colour = lerp(SandColour, WashColour, Film);
float Rough = lerp(lerp(DryRoughness, WetRoughness, Wet), 0.28, Film);
return float4(Colour, Rough);
"""


def sheet_material():
    mat = new_asset("M_NW04_WashSheet", ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    world = node(mat, ue.MaterialExpressionWorldPosition, -1600, 0)
    wash_rect = rgba_param(mat, "WashRect", -2200, -40)
    wash_state = wash_texture(mat, -2200, 180)
    inputs = {
        "WorldPos": world,
        "WashRect": wash_rect,
        "WashState": wash_state,
        "SheetAmount": scalar(mat, "SheetAmount", 1.0, -2200, 320),
        "JoinCm": scalar(mat, "JoinCm", 90.0, -2200, 400),
        "LeadCm": scalar(mat, "LeadCm", 36.0, -2200, 480),
        "SideFadeCm": scalar(mat, "SideFadeCm", 420.0, -2200, 520),
        "MinOpacity": scalar(mat, "MinOpacity", 0.34, -2200, 600),
        "MaxOpacity": scalar(mat, "MaxOpacity", 0.90, -2200, 680),
        "DebugMode": scalar(mat, "DebugMode", 0.0, -2200, 760),
        "DeepColour": vector(mat, "DeepColour", (0.14, 0.56, 0.62, 1.0), -2200, 840),
        "ShallowColour": vector(mat, "ShallowColour", (0.32, 0.74, 0.74, 1.0), -2200, 960),
    }
    packed = custom(mat, "NW04 wash sheet", SHEET_CODE, 4, -900, 0, **inputs)
    rgb = node(mat, ue.MaterialExpressionComponentMask, -520, -40, r=True, g=True, b=True, a=False)
    alpha = node(mat, ue.MaterialExpressionComponentMask, -520, 80, r=False, g=False, b=False, a=True)
    connect(packed, rgb, "")
    connect(packed, alpha, "")
    check(materials.connect_material_property(rgb, "", ue.MaterialProperty.MP_EMISSIVE_COLOR), "sheet colour")
    check(materials.connect_material_property(alpha, "", ue.MaterialProperty.MP_OPACITY), "sheet opacity")
    errors = materials.recompile_material(mat)
    if errors:
        raise RuntimeError("sheet compile: " + "\n".join(errors))
    assets.save_loaded_asset(mat)
    return mat


def sand_material():
    mat = new_asset("M_NW04_Sand", ue.Material, ue.MaterialFactoryNew())
    world = node(mat, ue.MaterialExpressionWorldPosition, -1600, 0)
    inputs = {
        "WorldPos": world,
        "WashRect": rgba_param(mat, "WashRect", -2200, -40),
        "WashState": wash_texture(mat, -2200, 180),
        "WetAmount": scalar(mat, "WetAmount", 1.0, -2200, 320),
        "SheetAmount": scalar(mat, "SheetAmount", 1.0, -2200, 360),
        "DebugMode": scalar(mat, "DebugMode", 0.0, -2200, 400),
        "MeanLineY": scalar(mat, "MeanLineY", -3600.0, -2200, 480),
        "MeanFrontY": scalar(mat, "MeanFrontY", -3600.0, -2200, 560),
        "JoinCm": scalar(mat, "JoinCm", 90.0, -2200, 600),
        "LeadCm": scalar(mat, "LeadCm", 36.0, -2200, 640),
        "SideFadeCm": scalar(mat, "SideFadeCm", 420.0, -2200, 680),
        "DryColour": vector(mat, "DryColour", (0.67, 0.58, 0.40, 1.0), -2200, 720),
        "WetTint": vector(mat, "WetTint", (0.58, 0.54, 0.46, 1.0), -2200, 800),
        "DeepColour": vector(mat, "DeepColour", (0.14, 0.56, 0.62, 1.0), -2200, 880),
        "ShallowColour": vector(mat, "ShallowColour", (0.32, 0.74, 0.74, 1.0), -2200, 960),
        "DryRoughness": scalar(mat, "DryRoughness", 0.88, -2200, 1040),
        "WetRoughness": scalar(mat, "WetRoughness", 0.48, -2200, 1120),
    }
    packed = custom(mat, "NW04 wet sand", SAND_CODE, 4, -900, 0, **inputs)
    rgb = node(mat, ue.MaterialExpressionComponentMask, -520, -40, r=True, g=True, b=True, a=False)
    rough = node(mat, ue.MaterialExpressionComponentMask, -520, 80, r=False, g=False, b=False, a=True)
    connect(packed, rgb, "")
    connect(packed, rough, "")
    check(materials.connect_material_property(rgb, "", ue.MaterialProperty.MP_BASE_COLOR), "sand colour")
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "sand roughness")
    errors = materials.recompile_material(mat)
    if errors:
        raise RuntimeError("sand compile: " + "\n".join(errors))
    assets.save_loaded_asset(mat)
    return mat


def solid_material(name, colour, roughness):
    mat = new_asset(name, ue.Material, ue.MaterialFactoryNew())
    colour_node = materials.create_material_expression(mat, ue.MaterialExpressionConstant3Vector, -320, 0)
    colour_node.set_editor_property("constant", ue.LinearColor(*colour, 1.0))
    rough = materials.create_material_expression(mat, ue.MaterialExpressionConstant, -320, 140)
    rough.set_editor_property("r", roughness)
    check(materials.connect_material_property(colour_node, "", ue.MaterialProperty.MP_BASE_COLOR), name + " colour")
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), name + " roughness")
    errors = materials.recompile_material(mat)
    if errors:
        raise RuntimeError(name + " compile: " + "\n".join(errors))
    assets.save_loaded_asset(mat)
    return mat


def terrain_height(x, y):
    if y >= SHORE_Y:
        z = min(2.2, SLOPE * (y - SHORE_Y))
        if abs(x) < 12.0 and y > -8.0:
            z = max(z, 2.4)
        return z
    return max(-6.5, -0.12 - 0.14 * (SHORE_Y - y))


def build_height_mesh(path, material, min_x, max_x, min_y, max_y, spacing, lift):
    if assets.does_asset_exist(path):
        check(assets.delete_asset(path), "delete " + path)
    xs = int(round((max_x - min_x) / spacing)) + 1
    ys = int(round((max_y - min_y) / spacing)) + 1
    points = []
    uvs = []
    colours = []
    for iy in range(ys):
        y = min_y + iy * spacing
        for ix in range(xs):
            x = min_x + ix * spacing
            z = terrain_height(x, y) + lift
            points.append((x, y, z))
            uvs.append((ix / max(xs - 1, 1), iy / max(ys - 1, 1)))
            sand = 0.62 if z > -0.2 else 0.50
            colours.append((sand, sand * 0.86, sand * 0.62))
    triangles = []
    for iy in range(ys - 1):
        for ix in range(xs - 1):
            a = iy * xs + ix
            b = a + 1
            c = a + xs
            d = c + 1
            triangles.append((a, b, c))
            triangles.append((b, d, c))
    buffers = ue.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [vector_m(p) for p in points]
    buffers.vertex_colors = [ue.LinearColor(*c, 1.0) for c in colours]
    buffers.uv0 = [ue.Vector2D(*uv) for uv in uvs]
    buffers.triangles = [ue.IntVector(a, c, b) for a, b, c in triangles]
    dynamic = ue.DynamicMesh()
    ue.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic, buffers)
    options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = True
    options.enable_recompute_tangents = True
    options.enable_collision = True
    mesh, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dynamic, path, options)
    check(mesh, f"mesh {path} {outcome}")
    mesh.set_material(0, material)
    assets.save_loaded_asset(mesh)
    log(f"mesh {path} verts={len(points)} tris={len(triangles)}")
    return mesh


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


def spawn_mesh(label, mesh, material, point, scale, yaw=0.0, terrain=True):
    actor = spawn(ue.StaticMeshActor, label, point, yaw)
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_material(0, material)
    actor.set_actor_scale3d(ue.Vector(*scale))
    if terrain:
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
        spline.set_closed_loop(True, False)
        spline.update_spline()
    # Curve tangents on a four-point rectangle bulge the ocean hole about 9 m
    # seaward. Linear points keep the native water against the geometric shore.
    for index in range(spline.get_number_of_spline_points()):
        spline.set_spline_point_type(index, ue.SplinePointType.LINEAR, False)
    spline.set_closed_loop(True, False)
    spline.update_spline()
    body.set_editor_property("shape_dilation", 256.0)
    before = water_info_mesh_name(ocean)
    body.call_method("FillWaterZoneWithOcean")
    after = water_info_mesh_name(ocean)
    log(f"info mesh before={before} after={after}")
    check(after, "ocean info mesh")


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
        ("Overview", (0.0, -78.0, 28.0), -22.0, 90.0, 58.0),
        ("LowBeach", (0.0, -54.0, 3.2), -14.0, 90.0, 54.0),
        ("ShoreClose", (0.0, -46.0, 2.4), -12.0, 90.0, 48.0),
        ("WashSide", (20.0, -30.0, 3.2), -12.0, 202.0, 48.0),
        ("TopDown", (0.0, -32.0, 22.0), -89.0, 90.0, 50.0),
    ]
    for label, point, pitch, yaw, fov in views:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(
            dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "LowBeach":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
            start = spawn(ue.PlayerStart, "PlayerStart", point, yaw, pitch)
            start.set_actor_label("PlayerStart")


def spawn_wash(sheet, sand):
    cls = ue.load_class(None, "/Script/NativeWaterLab.NearshoreWash")
    check(cls, "NearshoreWash class")
    actor = spawn(cls, "NW04 Nearshore Wash", (0.0, 0.0, 0.0))
    actor.set_editor_property("sheet_material", sheet)
    actor.set_editor_property("sand_material", sand)
    actor.set_editor_property("shore_y_cm", SHORE_Y * 100.0)
    actor.set_editor_property("beach_slope", SLOPE)
    actor.set_editor_property("runup_gain", 1.85)
    actor.set_editor_property("advance_cm_per_sec", 280.0)
    actor.set_editor_property("drain_cm_per_sec", 110.0)
    actor.set_editor_property("dry_tau_seconds", 5.5)
    return actor


def build():
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous(["/Water", ROOT], True)
    if assets.does_asset_exist(LEVEL):
        check(assets.delete_asset(LEVEL), "delete previous NW04 map")
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new map")
    sheet = sheet_material()
    sand = sand_material()
    seabed = solid_material("M_NW04_Seabed", (0.46, 0.42, 0.32), 0.90)
    ocean_mi = ensure_duplicate(SOURCE_OCEAN_MI, MI_OCEAN)
    ocean_lod = ensure_duplicate(SOURCE_OCEAN_LOD, MI_OCEAN_LOD)
    waves = ensure_duplicate(SOURCE_WAVES, WAVES)
    beach = build_height_mesh(BEACH_MESH, sand, -LAND_HALF_X, LAND_HALF_X, SHORE_Y - 28.0, LAND_NORTH, 0.5, 0.0)
    wash_mesh = build_height_mesh(SHEET_MESH, sheet, -40.0, 40.0, -46.0, -18.0, 0.5, 0.05)

    spawn_mesh("Seabed", load(PLANE), seabed, (0.0, 0.0, -8.0), (700.0, 700.0, 1.0))
    spawn_mesh("Beach", beach, sand, (0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
    spawn_mesh("WashSheet", wash_mesh, sheet, (0.0, 0.0, 0.0), (1.0, 1.0, 1.0), terrain=False)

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
    spawn_wash(sheet, sand)
    spawn(ue.Actor, "NW04 Query Origin", (0, 0, 0))
    actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "content save")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "map save")
    log(f"built {LEVEL}")
    log(f"shore_y={SHORE_Y} slope={SLOPE}")
    for label, x, y in (
        ("origin", 0.0, 0.0),
        ("waterline", 0.0, SHORE_Y),
        ("offshore", 0.0, SHORE_Y - 8.0),
        ("inland", 0.0, SHORE_Y + 10.0),
    ):
        log(f"height {label} ({x:.1f},{y:.1f})={terrain_height(x, y):.2f} m")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
