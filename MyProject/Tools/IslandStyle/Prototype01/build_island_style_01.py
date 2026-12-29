"""Build the isolated Island Style Prototype 01 map. Never write Archipelago or protected maps."""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import os
import struct
import sys
import zlib

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
from height_island_style_01 import (
    LANDSCAPE_COMPONENTS,
    LANDSCAPE_QUADS,
    LANDSCAPE_RES,
    LANDSCAPE_SCALE,
    LANDSCAPE_SECTIONS,
    height_cm,
)
from meshes_island_style_01 import (
    boulder_a,
    boulder_b,
    broadleaf_mesh,
    bush_mesh,
    cliff_a,
    cliff_b,
    cliff_c,
    fern_mesh,
    flower_mesh,
    grass_mesh,
    litter_mesh,
    pebble_cluster,
    reed_mesh,
    rock_formation_a,
    rock_formation_b,
    rock_formation_c,
    roots_mesh,
    tree_mesh,
)

ROOT = "/Game/IslandStyle/Prototype01"
LEVEL = ROOT + "/L_IslandStyle_01"
PROTECTED = (
    "/Game/Archipelago/Prototype01",
    "/Game/Archipelago/Prototype02",
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v086VanillaWater",
    "/Game/WaterLab_v088NativeWaterArt",
    "/Game/BoatFactory/Tern",
    "/Game/BoatFactory/TernDryInterior",
    "/Game/BoatFactory/TernWaterLook",
    "/Game/BoatFactory/StylisedWater",
    "/Game/BoatFactory/PainterlyWater",
    "/Game/RegionalWaterRamp",
)
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype01"
ZONE_EXTENT = 50400.0

OCEAN_MAT = "/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean"
OCEAN_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD"
UNDERWATER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume.M_UnderWater_PostProcess_Volume"
WATER_INFO = "/Water/Materials/WaterInfo/DrawWaterInfo.DrawWaterInfo"
FAR_MESH = "/Water/Materials/WaterSurface/Water_FarMesh.Water_FarMesh"
HLOD = "/Water/Materials/HLOD/HLODWater.HLODWater"
OCEAN_WAVES = "/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean"
TERN = "/Game/BoatFactory/Tern/BP_Rowboat.BP_Rowboat_C"

OCEAN_VECTORS = {
    "Water Albedo": (0.44, 0.60, 0.78, 0.46),
    "Scattering": (0.14, 0.42, 0.86, 0.50),
    "Absorption": (12.0, 98.0, 390.0, 7.2),
}
OCEAN_SCALARS = {
    "Water Roughness": 0.048,
    "Water Specular": 0.17,
    "Water Fresnel Roughness": 0.11,
    "Water Fresnel Specular": 0.17,
    "Default Near Normal Strength": 0.20,
    "Default Distant Normal Strength": 0.23,
    "Default Distant Normal StrengthB": 0.17,
    "Refraction": 1.10,
    "Foam Opacity": 0.58,
    "Foam Boost": 0.62,
    "FoamContrast": 0.70,
}


def check(result, operation):
    if not result:
        raise RuntimeError("IslandStyle01: " + operation)
    return result


def vector(point):
    return ue.Vector(*(v * 100.0 for v in point))


def spawn(kind, label, point, yaw=0.0, pitch=0.0, roll=0.0):
    actor = check(
        ue.get_editor_subsystem(ue.EditorActorSubsystem).spawn_actor_from_class(
            kind, vector(point), ue.Rotator(roll=roll, pitch=pitch, yaw=yaw)),
        label)
    actor.set_actor_label(label)
    return actor


def load_asset(path):
    asset = ue.load_asset(path)
    if asset is None:
        raise RuntimeError("Missing asset " + path)
    return asset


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


def write_heightmap():
    samples = []
    land = shelf = deep = 0
    min_h = 1e9
    max_h = -1e9
    half = (LANDSCAPE_RES - 1) * LANDSCAPE_SCALE * 0.5
    for j in range(LANDSCAPE_RES):
        y_m = -half / 100.0 + j * LANDSCAPE_SCALE / 100.0
        for i in range(LANDSCAPE_RES):
            x_m = -half / 100.0 + i * LANDSCAPE_SCALE / 100.0
            height = height_cm(x_m, y_m)
            min_h = min(min_h, height)
            max_h = max(max_h, height)
            if height > 0.0:
                land += 1
            elif height > -500.0:
                shelf += 1
            else:
                deep += 1
            stored = int(round(32768.0 + height * 128.0 / LANDSCAPE_SCALE))
            samples.append(max(0, min(65535, stored)))
    path = SAVED / "island_height.png"
    write_png16(path, LANDSCAPE_RES, LANDSCAPE_RES, samples)
    (SAVED / "height_stats.txt").write_text(
        "res={0}\nmin_cm={1:.1f}\nmax_cm={2:.1f}\nland={3}\nshelf={4}\ndeep={5}\n".format(
            LANDSCAPE_RES, min_h, max_h, land, shelf, deep),
        encoding="utf-8")
    return path


def bake(name, shape, material):
    buffers = ue.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [vector(p) for p in shape.points]
    buffers.vertex_colors = [ue.LinearColor(*c, 1.0) for c in shape.colors]
    buffers.uv0 = [ue.Vector2D(*uv) for uv in shape.uvs]
    buffers.triangles = [ue.IntVector(a, c, b) for a, b, c in shape.triangles]
    dynamic = ue.DynamicMesh()
    ue.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic, buffers)
    options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = True
    options.enable_recompute_tangents = True
    options.enable_collision = True
    mesh, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dynamic, ROOT + "/SM_" + name, options)
    check(mesh, "mesh {0}: {1}".format(name, outcome))
    mesh.set_material(0, material)
    ue.EditorAssetLibrary.save_asset(mesh.get_path_name())
    return mesh


def make_material(name, two_sided=False):
    mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, ue.Material, ue.MaterialFactoryNew())
    check(mat, name)
    if two_sided:
        mat.set_editor_property("two_sided", True)
    return mat


def finish_material(mat, label):
    errors = ue.MaterialEditingLibrary.recompile_material(mat)
    if errors:
        raise RuntimeError(label + ": " + "\n".join(errors))
    ue.EditorAssetLibrary.save_asset(mat.get_path_name())
    return mat


def foliage_material():
    mat = make_material("M_Foliage", True)
    color = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionVertexColor, -420, 0)
    world = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionWorldPosition, -420, 120)
    custom = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionCustom, -180, 40)
    custom.set_editor_property("description", "Foliage colour variation")
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", """
float3 vc = VertexColor;
float nse = sin(WorldPos.x * 0.0041 + WorldPos.y * 0.0033);
float nse2 = cos(WorldPos.z * 0.018 + WorldPos.x * 0.0022);
float3 col = vc * (0.90 + 0.12 * nse);
col = lerp(col, col * float3(1.08, 1.04, 0.86), saturate(nse2) * 0.22);
return col;
""")
    ue.MaterialEditingLibrary.add_custom_input(custom, "VertexColor")
    ue.MaterialEditingLibrary.add_custom_input(custom, "WorldPos")
    check(ue.MaterialEditingLibrary.connect_material_expressions(color, "", custom, "VertexColor"), "foliage vc")
    check(ue.MaterialEditingLibrary.connect_material_expressions(world, "", custom, "WorldPos"), "foliage wp")
    rough = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionConstant, -180, 180)
    rough.set_editor_property("r", 0.72)
    check(ue.MaterialEditingLibrary.connect_material_property(custom, "", ue.MaterialProperty.MP_BASE_COLOR), "foliage colour")
    check(ue.MaterialEditingLibrary.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "foliage roughness")
    return finish_material(mat, "foliage material")


def rock_material():
    mat = make_material("M_Rock")
    color = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionVertexColor, -520, -40)
    world = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionWorldPosition, -520, 80)
    normal = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionPixelNormalWS, -520, 180)
    custom = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionCustom, -220, 40)
    custom.set_editor_property("description", "Stylised rock strata")
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", """
float3 vc = VertexColor;
float3 wp = WorldPos;
float3 n = normalize(Normal);
float slope = 1.0 - saturate(n.z);
float nse = sin(wp.x * 0.0034 + wp.y * 0.0027);
float nse2 = cos(wp.x * 0.0071 - wp.y * 0.0058);
float strata = 0.5 + 0.5 * sin((wp.z + 40.0 * nse) * 0.045);
float crack = saturate(abs(sin(wp.x * 0.012 - wp.y * 0.009 + nse)) - 0.78) * 3.4;
float3 warm = float3(0.70, 0.48, 0.28);
float3 dark = float3(0.42, 0.28, 0.18);
float3 light = float3(0.78, 0.60, 0.38);
float3 col = lerp(vc, warm, 0.18);
col = lerp(col, dark, strata * 0.28);
col = lerp(col, light, saturate(nse2) * 0.16);
col = lerp(col, dark, crack * 0.35);
col = lerp(col, dark, saturate((slope - 0.55) * 1.2) * 0.18);
return col;
""")
    ue.MaterialEditingLibrary.add_custom_input(custom, "VertexColor")
    ue.MaterialEditingLibrary.add_custom_input(custom, "WorldPos")
    ue.MaterialEditingLibrary.add_custom_input(custom, "Normal")
    check(ue.MaterialEditingLibrary.connect_material_expressions(color, "", custom, "VertexColor"), "rock vc")
    check(ue.MaterialEditingLibrary.connect_material_expressions(world, "", custom, "WorldPos"), "rock wp")
    check(ue.MaterialEditingLibrary.connect_material_expressions(normal, "", custom, "Normal"), "rock n")
    rough = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionConstant, -220, 200)
    rough.set_editor_property("r", 0.84)
    check(ue.MaterialEditingLibrary.connect_material_property(custom, "", ue.MaterialProperty.MP_BASE_COLOR), "rock colour")
    check(ue.MaterialEditingLibrary.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "rock roughness")
    return finish_material(mat, "rock material")


def land_material():
    mat = make_material("M_IslandLand")
    world = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionWorldPosition, -980, -80)
    normal = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionPixelNormalWS, -980, 80)
    custom = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionCustom, -620, 0)
    custom.set_editor_property("description", "Island ground colour")
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", """
float3 wp = WorldPos;
float3 n = normalize(Normal);
float h = wp.z;
float slope = 1.0 - saturate(n.z);
float nse = sin(wp.x * 0.00081 + wp.y * 0.00057) * cos(wp.y * 0.00049 - wp.x * 0.00031);
float nse2 = sin(wp.x * 0.0024 - wp.y * 0.0019);
float nse3 = sin(wp.x * 0.00037 - wp.y * 0.00044 + 1.4);
float nse4 = cos(wp.x * 0.0048 + wp.y * 0.0039);
float3 sand = float3(0.74, 0.58, 0.34);
float3 wet = float3(0.58, 0.44, 0.26);
float3 soil = float3(0.40, 0.26, 0.15);
float3 soil2 = float3(0.48, 0.32, 0.17);
float3 grass = float3(0.09, 0.30, 0.08);
float3 grass2 = float3(0.16, 0.40, 0.10);
float3 grass3 = float3(0.12, 0.34, 0.11);
float3 rockA = float3(0.66, 0.44, 0.26);
float3 rockB = float3(0.50, 0.32, 0.19);
float3 rockC = float3(0.74, 0.54, 0.33);
float3 seaSand = float3(0.70, 0.60, 0.38);
float3 seaRock = float3(0.28, 0.34, 0.30);
float3 deepBed = float3(0.12, 0.18, 0.22);
float3 col = sand;
if (h < -30.0) {
    float rock = saturate(0.36 + 0.52 * nse + 0.30 * slope);
    col = lerp(seaSand, seaRock, rock);
    col = lerp(col, deepBed, saturate((-h - 600.0) / 1800.0));
    col *= 0.92 + 0.08 * nse2;
} else if (h < 160.0) {
    col = lerp(wet, sand, saturate((h + 30.0) / 190.0));
    col = lerp(col, soil, saturate((slope - 0.18) * 1.4) * 0.35);
    col = lerp(col, rockC, saturate((slope - 0.32) * 1.5) * 0.40);
} else {
    float patch = saturate(0.5 + 0.55 * nse + 0.25 * nse2);
    float soilPatch = saturate(0.42 + 0.50 * nse3 - 0.20 * nse4);
    float3 turf = lerp(grass, grass2, patch);
    turf = lerp(turf, grass3, saturate(0.5 + 0.5 * nse3));
    turf = lerp(turf, soil2, soilPatch * 0.38);
    float strata = 0.5 + 0.5 * sin((h + 180.0 * nse) * 0.018);
    float3 rock = lerp(rockB, rockA, strata);
    rock = lerp(rock, rockC, saturate(nse2) * 0.40);
    float cliff = saturate((slope - 0.12) / 0.10);
    col = lerp(turf, rock, cliff);
    col = lerp(sand, col, saturate((h - 110.0) / 70.0));
    col = lerp(col, soil, saturate((0.22 - slope) * 1.6) * soilPatch * 0.22);
}
return col;
""")
    ue.MaterialEditingLibrary.add_custom_input(custom, "WorldPos")
    ue.MaterialEditingLibrary.add_custom_input(custom, "Normal")
    check(ue.MaterialEditingLibrary.connect_material_expressions(world, "", custom, "WorldPos"), "world pos")
    check(ue.MaterialEditingLibrary.connect_material_expressions(normal, "", custom, "Normal"), "normal")
    rough = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionConstant, -320, 180)
    rough.set_editor_property("r", 0.84)
    check(ue.MaterialEditingLibrary.connect_material_property(custom, "", ue.MaterialProperty.MP_BASE_COLOR), "land colour")
    check(ue.MaterialEditingLibrary.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "land roughness")
    return finish_material(mat, "land material")


def duplicate_to(source, dest_name):
    dest = ROOT + "/" + dest_name
    check(ue.EditorAssetLibrary.duplicate_asset(source, dest), "duplicate " + dest_name)
    return load_asset(dest + "." + dest_name)


def tune_water(material):
    for name, value in OCEAN_SCALARS.items():
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(material, name, float(value))
    for name, rgba in OCEAN_VECTORS.items():
        ue.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
            material, name, ue.LinearColor(rgba[0], rgba[1], rgba[2], rgba[3]))
    ue.MaterialEditingLibrary.update_material_instance(material)
    ue.EditorAssetLibrary.save_asset(material.get_path_name())


def place_mesh(mesh, label, point, yaw=0.0, scale=1.0, folder="Island", pitch=0.0, roll=0.0):
    actor = spawn(ue.StaticMeshActor, label, point, yaw, pitch, roll)
    actor.set_folder_path(folder)
    if isinstance(scale, tuple):
        actor.set_actor_scale3d(ue.Vector(*scale))
    else:
        actor.set_actor_scale3d(ue.Vector(scale, scale, scale))
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_mobility(ue.ComponentMobility.STATIC)
    return actor


def ground_z(x, y):
    return height_cm(x, y) / 100.0


def slope_at(x, y):
    hx = height_cm(x + 1.2, y) - height_cm(x - 1.2, y)
    hy = height_cm(x, y + 1.2) - height_cm(x, y - 1.2)
    return hypot(hx, hy) / 240.0


def cluster(mesh, prefix, centres, folder, zmin=1.2, zmax=24.0, max_slope=0.52):
    index = 0
    for cx, cy, count, radius, yaw0, scale0 in centres:
        for i in range(count):
            angle = yaw0 + i * 2.399 + 0.35 * sin(i * 1.7 + cx)
            dist = radius * (0.16 + 0.84 * ((i * 0.37) % 1.0))
            x = cx + dist * cos(angle)
            y = cy + dist * sin(angle * 1.13)
            z = ground_z(x, y)
            if z < zmin or z > zmax or slope_at(x, y) > max_slope:
                continue
            scale = scale0 * (0.82 + 0.28 * ((i * 0.53) % 1.0))
            place_mesh(mesh, "{0}_{1:02d}".format(prefix, index), (x, y, z), (yaw0 * 40.0 + i * 27.0) % 360.0, scale, folder)
            index += 1


def scatter(mesh, prefix, points, folder, sink=0.0):
    for i, item in enumerate(points):
        x, y, yaw, scale = item[:4]
        pitch = item[4] if len(item) > 4 else 0.0
        roll = item[5] if len(item) > 5 else 0.0
        z = ground_z(x, y)
        place_mesh(
            mesh,
            "{0}_{1:02d}".format(prefix, i),
            (x, y, z - sink),
            yaw,
            scale,
            folder,
            pitch,
            roll,
        )


def place_cliff(mesh, prefix, points, folder):
    for i, item in enumerate(points):
        x, y, yaw, scale, drop = item[:5]
        pitch = item[5] if len(item) > 5 else 0.0
        roll = item[6] if len(item) > 6 else 0.0
        z = max(1.2, ground_z(x, y) - drop)
        place_mesh(mesh, "{0}_{1:02d}".format(prefix, i), (x, y, z), yaw, scale, folder, pitch, roll)


def eye(x, y, lift=1.7):
    return (x, y, max(ground_z(x, y), 0.4) + lift)


def look_at(origin, target):
    dx = target[0] - origin[0]
    dy = target[1] - origin[1]
    dz = target[2] - origin[2]
    yaw = atan2(dy, dx) * 180.0 / pi
    pitch = atan2(dz, max(0.01, hypot(dx, dy))) * 180.0 / pi
    return pitch, yaw


def cameras():
    specs = [
        ("Aerial", (8.0, -18.0, 210.0), (0.0, 4.0, 8.0), 58.0),
        ("AerialClose", (-12.0, -8.0, 92.0), (4.0, 6.0, 10.0), 56.0),
        ("DistantNorth", (0.0, 168.0, 28.0), (0.0, 8.0, 12.0), 52.0),
        ("DistantSouth", (6.0, -172.0, 22.0), (0.0, -8.0, 8.0), 52.0),
        ("SilhouetteEast", (168.0, -6.0, 18.0), (8.0, 4.0, 12.0), 50.0),
        ("SilhouetteWest", (-170.0, 10.0, 18.0), (-8.0, 6.0, 12.0), 50.0),
        ("SilhouetteNorth", (-18.0, 158.0, 16.0), (-4.0, 20.0, 14.0), 50.0),
        ("SilhouetteSouth", (12.0, -160.0, 14.0), (4.0, -20.0, 8.0), 52.0),
        ("GroundClearing", eye(10.0, -16.0), eye(2.0, -8.0, 1.2), 62.0),
        ("GroundRidge", eye(-16.0, 8.0), eye(-6.0, 16.0, 1.4), 60.0),
        ("GroundVegetation", eye(-14.0, -8.0, 1.8), eye(-28.0, 4.0, 3.4), 58.0),
        ("CliffCloseA", (2.0, 98.0, 6.4), (0.0, 62.0, 7.0), 54.0),
        ("CliffCloseB", (-98.0, 12.0, 6.0), (-68.0, 12.0, 7.0), 54.0),
        ("RockFormation", eye(28.0, 18.0, 2.4), (18.0, 30.0, ground_z(18.0, 30.0) + 3.2), 52.0),
        ("ShoreSouthCove", (6.0, -86.0, 3.4), (4.0, -54.0, 2.2), 60.0),
        ("ShoreWest", (-96.0, -8.0, 3.6), (-68.0, 8.0, 4.0), 58.0),
        ("ShoreNorth", (8.0, 96.0, 4.2), (2.0, 62.0, 7.0), 56.0),
        ("ShoreRoots", (-48.0, -70.0, 3.6), (-30.0, -50.0, 3.2), 56.0),
        ("VegSilhouette", eye(22.0, -26.0, 2.0), eye(8.0, -12.0, 3.6), 50.0),
        ("VegCluster", eye(-4.0, -2.0, 1.9), eye(-18.0, 8.0, 3.6), 54.0),
        ("MediumView", (48.0, -72.0, 8.6), (8.0, -18.0, 10.0), 58.0),
        ("CloseGround", eye(12.0, -18.0, 1.20), eye(6.0, -12.0, 0.35), 64.0),
        ("TernScale", (18.0, -92.0, 3.8), (8.0, -70.0, 1.2), 58.0),
        ("SailApproach", (10.0, -118.0, 4.6), (2.0, -40.0, 10.0), 64.0),
    ]
    views = []
    for label, origin, target, fov in specs:
        pitch, yaw = look_at(origin, target)
        views.append((label, origin, pitch, yaw, fov))
    return views


def apply_ocean(body, ocean_mi, lod_mi):
    component = body.get_water_body_component()
    component.set_water_material(ocean_mi)
    component.set_water_static_mesh_material(lod_mi)
    component.set_editor_property("water_hlod_material", load_asset(HLOD))
    component.set_underwater_post_process_material(load_asset(UNDERWATER))
    component.set_water_info_material(load_asset(WATER_INFO))
    if component.get_water_waves() is None:
        reference = ue.WaterWavesAssetReference()
        reference.set_editor_property("water_waves_asset", load_asset(OCEAN_WAVES))
        body.set_water_waves(reference)
    component.set_editor_property("affects_landscape", False)
    return component


def lighting():
    sun = spawn(ue.DirectionalLight, "Sun", (0, 0, 40), -124, -42)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=9.6, atmosphere_sun_light=True, light_source_angle=2.1))
    light.set_light_color(ue.LinearColor(1.0, 0.92, 0.80, 1.0))
    spawn(ue.SkyAtmosphere, "Sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 20))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=1.22))
    fog = spawn(ue.ExponentialHeightFog, "Haze", (0, 0, 0))
    fog_comp = fog.get_component_by_class(ue.ExponentialHeightFogComponent)
    if fog_comp:
        fog_comp.set_editor_properties(dict(fog_density=0.0062, fog_height_falloff=0.22))
    volume = spawn(ue.PostProcessVolume, "Fixed exposure", (0, 0, 12))
    settings = ue.PostProcessSettings()
    for name, value in (
        ("auto_exposure_min_brightness", 0.58),
        ("auto_exposure_max_brightness", 0.58),
        ("auto_exposure_bias", 0.04),
        ("motion_blur_amount", 0.0),
    ):
        settings.set_editor_property("override_" + name, True)
        settings.set_editor_property(name, value)
    volume.set_editor_properties(dict(unbound=True, settings=settings))
    volume.set_folder_path("Lighting")


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if ue.EditorAssetLibrary.does_directory_exist(ROOT) and ue.EditorAssetLibrary.list_assets(ROOT, recursive=True):
        if os.environ.get("ISLANDSTYLE01_REBUILD") != "1" and "--rebuild" not in sys.argv:
            raise RuntimeError("Refusing to replace assets in " + ROOT)
        check(ue.EditorAssetLibrary.delete_directory(ROOT), "clear previous Island Style assets")

    SAVED.mkdir(parents=True, exist_ok=True)
    height_path = write_heightmap()
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new island style map")
    land = land_material()
    rocks = rock_material()
    foliage = foliage_material()

    ocean_mi = duplicate_to("/Water/Materials/WaterSurface/Water_Material_Ocean", "MI_Water_Ocean")
    lod_mi = duplicate_to("/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD", "MI_Water_Ocean_LOD")
    far_mi = duplicate_to("/Water/Materials/WaterSurface/Water_FarMesh", "MI_Water_FarMesh")
    for material in (ocean_mi, lod_mi, far_mi):
        tune_water(material)

    landscape_sub = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
    landscape = check(landscape_sub.create_landscape(
        ue.Vector(0.0, 0.0, 0.0),
        ue.Rotator(0.0, 0.0, 0.0),
        ue.Vector(LANDSCAPE_SCALE, LANDSCAPE_SCALE, LANDSCAPE_SCALE),
        ue.IntPoint(LANDSCAPE_COMPONENTS, LANDSCAPE_COMPONENTS),
        LANDSCAPE_SECTIONS,
        LANDSCAPE_QUADS,
        land,
        2), "create landscape")
    landscape.set_actor_label("Landscape | Island")
    landscape.set_folder_path("Island")
    landscape_sub.import_heightmap_from_file(landscape, "Layer", str(height_path), False, False)

    zone = spawn(ue.WaterZone, "Water | Zone", (0, 0, 0))
    zone.set_folder_path("Water")
    zone.set_editor_property("zone_extent", ue.Vector2D(ZONE_EXTENT, ZONE_EXTENT))
    mesh = zone.get_editor_property("water_mesh")
    mesh.set_editor_property("far_distance_material", far_mi)
    mesh.set_editor_property("far_distance_mesh_extent", 4000000.0)
    zone.set_far_mesh_material(far_mi)
    zone.set_editor_property("render_target_resolution", ue.IntPoint(2048, 2048))

    ocean = spawn(ue.WaterBodyOcean, "Water | Ocean", (0, 0, 0))
    ocean.set_folder_path("Water")
    ocean_comp = apply_ocean(ocean, ocean_mi, lod_mi)
    coast = []
    hole_x, hole_y, hole_r = 24600.0, 24600.0, 280.0
    for i in range(8):
        angle = 2.0 * pi * i / 8.0
        coast.append((hole_x + hole_r * cos(angle), hole_y + hole_r * sin(angle), 0.0))
    spline = ocean_comp.get_water_spline()
    spline.set_spline_points([ue.Vector(x, y, z) for x, y, z in coast], ue.SplineCoordinateSpace.LOCAL, True)
    spline.k2_synchronize_and_broadcast_data_change()
    ocean_comp.set_editor_property("collision_extents", ue.Vector(ZONE_EXTENT * 0.5, ZONE_EXTENT * 0.5, 8000.0))
    ocean_comp.set_editor_property("ocean_extents", ue.Vector2D(ZONE_EXTENT, ZONE_EXTENT))
    if hasattr(ocean_comp, "fill_water_zone_with_ocean"):
        ocean_comp.fill_water_zone_with_ocean()

    form_a = bake("RockFormationA", rock_formation_a(), rocks)
    form_b = bake("RockFormationB", rock_formation_b(), rocks)
    form_c = bake("RockFormationC", rock_formation_c(), rocks)
    cliff_mesh_a = bake("CliffA", cliff_a(), rocks)
    cliff_mesh_b = bake("CliffB", cliff_b(), rocks)
    cliff_mesh_c = bake("CliffC", cliff_c(), rocks)
    boulder_mesh_a = bake("BoulderA", boulder_a(), rocks)
    boulder_mesh_b = bake("BoulderB", boulder_b(), rocks)
    pebbles = bake("Pebbles", pebble_cluster(2.4), rocks)
    tree_canopy = bake("TreeCanopy", tree_mesh("canopy"), foliage)
    tree_tall = bake("TreeTall", tree_mesh("tall"), foliage)
    tree_spread = bake("TreeSpread", tree_mesh("spread"), foliage)
    bush_dense = bake("BushDense", bush_mesh(True), foliage)
    bush_open = bake("BushOpen", bush_mesh(False), foliage)
    broadleaf = bake("Broadleaf", broadleaf_mesh(), foliage)
    fern = bake("Fern", fern_mesh(), foliage)
    grass = bake("Grass", grass_mesh(), foliage)
    reed = bake("Reed", reed_mesh(), foliage)
    flower = bake("Flower", flower_mesh(), foliage)
    roots = bake("Roots", roots_mesh(), foliage)
    litter = bake("Litter", litter_mesh(), foliage)

    scatter(form_a, "FormA", [
        (18.0, 30.0, 24, 1.35), (-22.0, 36.0, 140, 1.22), (8.0, 46.0, 10, 1.10),
    ], "Island/Rocks", sink=0.55)
    scatter(form_b, "FormB", [
        (-10.0, 48.0, 8, 1.28), (-46.0, 16.0, 70, 1.30), (36.0, 8.0, 200, 1.12),
    ], "Island/Rocks", sink=0.60)
    scatter(form_c, "FormC", [
        (-36.0, -28.0, 40, 1.18), (42.0, -22.0, 120, 1.08), (-56.0, -8.0, 85, 1.05),
        (22.0, -46.0, 15, 1.00), (4.0, -52.0, 12, 0.92), (-8.0, -50.0, 40, 0.86),
    ], "Island/Rocks", sink=0.40)
    place_cliff(cliff_mesh_a, "CliffA", [
        (-14.0, 62.0, 18, 1.18, 0.6, 4.0, -3.0), (10.0, 61.0, 42, 1.02, 0.5, 2.0, 3.0),
        (-28.0, 61.0, 338, 1.10, 0.6, -3.0, -2.0),
    ], "Island/Rocks")
    place_cliff(cliff_mesh_b, "CliffB", [
        (-69.0, 8.0, 78, 1.16, 0.5, 4.0, 2.0), (-67.0, 24.0, 62, 1.04, 0.6, -2.0, 3.0),
        (-70.0, 16.0, 104, 0.96, 0.4, 3.0, -2.0),
    ], "Island/Rocks")
    place_cliff(cliff_mesh_c, "CliffC", [
        (18.0, 59.0, 28, 1.08, 0.5, 3.0, -2.0), (-38.0, 59.0, 332, 1.00, 0.6, 2.0, 2.0),
        (-18.0, -53.0, 196, 0.62, 0.2, 4.0, -2.0), (24.0, -49.0, 154, 0.58, 0.2, -3.0, 2.0),
        (68.0, -6.0, 98, 0.70, 0.3, 3.0, 2.0),
    ], "Island/Rocks")
    scatter(boulder_mesh_a, "BoulderA", [
        (28.0, -36.0, 20, 1.10), (-18.0, -42.0, 80, 0.95), (48.0, 4.0, 140, 1.05),
        (-62.0, 8.0, 30, 0.88), (6.0, 22.0, 200, 0.92), (-8.0, -18.0, 50, 0.80),
        (34.0, 18.0, 110, 0.86), (-28.0, 8.0, 15, 0.90),
    ], "Island/Rocks", sink=0.12)
    scatter(boulder_mesh_b, "BoulderB", [
        (16.0, -40.0, 40, 1.00), (-24.0, -36.0, 90, 0.92), (40.0, -8.0, 160, 0.86),
        (-44.0, -16.0, 20, 0.94), (10.0, 8.0, 70, 0.80), (-12.0, 28.0, 25, 0.88),
        (26.0, -12.0, 130, 0.84), (-52.0, -22.0, 55, 0.90),
    ], "Island/Rocks", sink=0.08)
    scatter(pebbles, "Pebbles", [
        (4.0, -50.0, 10, 1.2), (-8.0, -52.0, 40, 1.1), (14.0, -46.0, 80, 1.0),
        (-20.0, -48.0, 20, 1.15), (22.0, -8.0, 60, 0.9), (-6.0, -6.0, 15, 1.0),
        (8.0, 2.0, 90, 0.95), (-14.0, 4.0, 30, 1.05), (30.0, -28.0, 50, 1.0),
        (-32.0, -20.0, 70, 0.92),
    ], "Island/Ground")

    cluster(tree_canopy, "TreeCanopy", [
        (-30.0, 4.0, 7, 7.5, 0.4, 1.12), (-18.0, 12.0, 6, 6.0, 1.3, 1.04),
        (16.0, 8.0, 6, 6.5, 0.8, 1.08), (-8.0, -4.0, 4, 5.0, 2.0, 0.98),
    ], "Island/Vegetation", zmax=24.0)
    cluster(tree_tall, "TreeTall", [
        (-36.0, 14.0, 5, 5.5, 0.6, 1.10), (8.0, 16.0, 4, 5.0, 1.5, 1.14),
        (-22.0, -8.0, 4, 4.5, 2.1, 1.02),
    ], "Island/Vegetation", zmax=24.0)
    cluster(tree_spread, "TreeSpread", [
        (22.0, -6.0, 5, 6.0, 0.3, 1.08), (-42.0, -6.0, 4, 5.5, 1.1, 1.02),
        (4.0, -16.0, 4, 4.5, 1.8, 0.96),
    ], "Island/Vegetation", zmax=20.0)
    cluster(bush_dense, "BushDense", [
        (-28.0, 2.0, 8, 6.0, 0.5, 1.16), (-12.0, 10.0, 7, 5.5, 1.4, 1.08),
        (14.0, 4.0, 6, 5.0, 2.0, 1.04), (-6.0, -12.0, 6, 5.0, 0.7, 1.00),
        (24.0, -14.0, 5, 4.5, 1.6, 0.96), (2.0, -8.0, 5, 4.5, 0.9, 1.02),
    ], "Island/Vegetation", zmax=20.0)
    cluster(bush_open, "BushOpen", [
        (-20.0, -2.0, 7, 6.0, 0.2, 1.08), (6.0, 6.0, 6, 5.0, 1.2, 1.00),
        (-38.0, 8.0, 5, 4.5, 0.8, 0.96), (18.0, -20.0, 5, 4.5, 1.7, 0.94),
    ], "Island/Vegetation", zmin=1.0, zmax=20.0)
    cluster(broadleaf, "Broadleaf", [
        (-26.0, -4.0, 8, 6.0, 0.4, 1.16), (10.0, -2.0, 7, 5.5, 1.3, 1.10),
        (-8.0, 8.0, 6, 5.0, 2.0, 1.06), (20.0, 12.0, 5, 4.5, 0.7, 1.00),
        (-34.0, -14.0, 5, 4.5, 1.5, 0.98), (6.0, -10.0, 5, 4.0, 0.5, 1.04),
    ], "Island/Vegetation", zmin=1.0, zmax=20.0)
    cluster(fern, "Fern", [
        (-24.0, 0.0, 10, 6.5, 0.3, 1.18), (2.0, 4.0, 8, 6.0, 1.1, 1.10),
        (-10.0, -10.0, 8, 5.5, 1.8, 1.06), (16.0, -8.0, 6, 5.0, 0.6, 1.00),
        (-32.0, 10.0, 6, 5.0, 1.4, 0.98), (8.0, -8.0, 6, 4.5, 0.8, 1.08),
    ], "Island/Ground", zmin=1.0, zmax=20.0)
    cluster(grass, "Grass", [
        (-16.0, -6.0, 12, 8.0, 0.2, 1.35), (8.0, -8.0, 11, 7.0, 1.0, 1.28),
        (-4.0, 6.0, 10, 6.5, 1.6, 1.22), (20.0, 0.0, 8, 6.0, 0.7, 1.16),
        (-28.0, -12.0, 8, 6.0, 1.3, 1.14), (4.0, -12.0, 8, 5.0, 0.5, 1.24),
        (18.0, -18.0, 7, 5.5, 1.1, 1.16), (-8.0, -20.0, 7, 5.5, 0.4, 1.12),
        (30.0, 2.0, 6, 5.0, 1.6, 1.08),
    ], "Island/Ground", zmin=1.0, zmax=18.0, max_slope=0.42)
    cluster(flower, "Flower", [
        (4.0, -12.0, 7, 4.5, 0.4, 1.20), (-12.0, -8.0, 6, 4.0, 1.2, 1.12),
        (12.0, 2.0, 5, 3.5, 1.8, 1.08),
    ], "Island/Ground", zmin=1.2, zmax=16.0, max_slope=0.36)
    cluster(litter, "Litter", [
        (-18.0, 2.0, 6, 5.0, 0.3, 1.05), (6.0, -4.0, 5, 4.5, 1.1, 1.00),
        (-6.0, 10.0, 4, 4.0, 1.7, 0.96),
    ], "Island/Ground", zmin=1.2, zmax=16.0)
    scatter(reed, "Reed", [
        (2.0, -56.0, 10, 1.05), (-6.0, -54.0, 40, 0.96), (10.0, -54.0, 80, 1.00),
        (-14.0, -52.0, 20, 0.92), (16.0, -50.0, 60, 0.88), (-2.0, -58.0, 15, 1.02),
        (22.0, -46.0, 35, 0.90), (-20.0, -48.0, 70, 0.86),
    ], "Island/Shore")
    scatter(roots, "Roots", [
        (-28.0, -44.0, 20, 1.05), (18.0, -42.0, 80, 0.96), (-40.0, -30.0, 40, 1.00),
        (32.0, -28.0, 120, 0.92), (-8.0, 20.0, 15, 0.88), (6.0, 18.0, 200, 0.90),
    ], "Island/Shore")

    boat_cls = ue.load_class(None, TERN)
    check(boat_cls, "BP_Rowboat class")
    boat = spawn(boat_cls, "Tern scale reference", (8.0, -78.0, 0.4), 28.0)
    boat.set_folder_path("Scale")

    lighting()
    for label, point, pitch, yaw, fov in cameras():
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_folder_path("Cameras")
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "SailApproach":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    start = spawn(ue.PlayerStart, "Player start", (8.0, -82.0, 1.2), 28.0)
    start.set_folder_path("Scale")

    ue.get_editor_subsystem(ue.EditorActorSubsystem).select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "save island style content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save island style map")
    ue.log("IslandStyle01 built: " + LEVEL)


if __name__ == "__main__":
    build()
