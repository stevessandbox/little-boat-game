"""Build the isolated Sheltered Isle Prototype 02 map. Never write Prototype 01 or protected maps."""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import os
import struct
import sys
import zlib

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
from height_sheltered_isle import (
    LANDSCAPE_COMPONENTS,
    LANDSCAPE_QUADS,
    LANDSCAPE_RES,
    LANDSCAPE_SCALE,
    LANDSCAPE_SECTIONS,
    TIDE_POOLS,
    beach_weight,
    height_cm,
    shore_point,
)
from meshes_sheltered_isle import (
    arch_a,
    arch_b,
    arch_cut_a,
    arch_cut_b,
    boulder_a,
    boulder_b,
    broadleaf_mesh,
    bush_mesh,
    fern_mesh,
    flower_mesh,
    grass_mesh,
    leaf_cluster,
    litter_mesh,
    pebble_cluster,
    reed_mesh,
    roots_mesh,
    submerged_a,
    submerged_b,
    tree_mesh,
    wall_a,
    wall_b,
    wall_c,
    wall_d,
)

ROOT = "/Game/IslandStyle/Prototype02"
LEVEL = ROOT + "/L_ShelteredIsle"
PROTECTED = (
    "/Game/IslandStyle/Prototype01",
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
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype02"
ZONE_EXTENT = 63000.0

OCEAN_MAT = "/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean"
OCEAN_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD"
UNDERWATER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume.M_UnderWater_PostProcess_Volume"
WATER_INFO = "/Water/Materials/WaterInfo/DrawWaterInfo.DrawWaterInfo"
FAR_MESH = "/Water/Materials/WaterSurface/Water_FarMesh.Water_FarMesh"
HLOD = "/Water/Materials/HLOD/HLODWater.HLODWater"
OCEAN_WAVES = "/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean"
TERN = "/Game/BoatFactory/Tern/BP_Rowboat.BP_Rowboat_C"

OCEAN_VECTORS = {
    "Water Albedo": (0.44, 0.60, 0.78, 0.42),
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
        raise RuntimeError("ShelteredIsle: " + operation)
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


def empty_selection():
    return ue.GeometryScriptMeshSelection()


def sculpt_solid(dynamic, seed, rocky=True):
    notes = []
    try:
        weld = ue.GeometryScriptWeldEdgesOptions()
        weld.set_editor_property("tolerance", 0.08)
        weld.set_editor_property("only_unique_pairs", False)
        ue.GeometryScript_MeshRepair.weld_mesh_edges(dynamic, weld)
        ue.GeometryScript_MeshRepair.compact_mesh(dynamic)
        notes.append("weld")
    except Exception as exc:
        notes.append("weld_err=" + str(exc))
    try:
        calc = ue.GeometryScriptCalculateNormalsOptions()
        ue.GeometryScript_Normals.recompute_normals(dynamic, calc)
        options = ue.GeometryScriptPNTessellateOptions()
        options.set_editor_property("recompute_normals", True)
        ue.GeometryScript_MeshSubdivide.apply_pn_tessellation(dynamic, options, 1)
        notes.append("pn")
    except Exception as exc:
        notes.append("pn_err=" + str(exc))
        try:
            if hasattr(ue, "GeometryScript_OpenSubdiv"):
                ue.GeometryScript_OpenSubdiv.apply_triangle_loop_sub_d(dynamic, 1)
                notes.append("loop_fallback")
        except Exception as exc2:
            notes.append("loop_err=" + str(exc2))
    try:
        smooth = ue.GeometryScriptImplicitMeshSmoothingOptions()
        smooth.set_editor_property("smoothness", 0.17)
        smooth.set_editor_property("num_iterations", 2)
        smooth.set_editor_property("volume_correction", 0.18)
        ue.GeometryScript_MeshDeformers.apply_implicit_smoothing_to_mesh(dynamic, empty_selection(), smooth)
        notes.append("smooth")
    except Exception as exc:
        notes.append("smooth_err=" + str(exc))
        try:
            iterative = ue.GeometryScriptIterativeMeshSmoothingOptions()
            iterative.set_editor_property("num_iterations", 8)
            iterative.set_editor_property("alpha", 0.22)
            ue.GeometryScript_MeshDeformers.apply_iterative_smoothing_to_mesh(dynamic, empty_selection(), iterative)
            notes.append("iterative")
        except Exception as exc2:
            notes.append("iterative_err=" + str(exc2))
    if rocky:
        try:
            noise = ue.GeometryScriptPerlinNoiseOptions()
            layer = noise.get_editor_property("base_layer")
            layer.set_editor_property("magnitude", 12.0)
            layer.set_editor_property("frequency", 0.070)
            layer.set_editor_property("random_seed", int(seed * 17) % 97)
            noise.set_editor_property("base_layer", layer)
            noise.set_editor_property("apply_along_normal", True)
            ue.GeometryScript_MeshDeformers.apply_perlin_noise_to_mesh2(dynamic, empty_selection(), noise)
            notes.append("noise")
        except Exception as exc:
            notes.append("noise_err=" + str(exc))
    try:
        ue.GeometryScript_Normals.set_per_vertex_normals(dynamic)
        notes.append("normals")
    except Exception as exc:
        notes.append("normals_err=" + str(exc))
    return notes


def shape_mesh(shape):
    buffers = ue.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [vector(p) for p in shape.points]
    buffers.vertex_colors = [ue.LinearColor(*c, 1.0) for c in shape.colors]
    buffers.uv0 = [ue.Vector2D(*uv) for uv in shape.uvs]
    buffers.triangles = [ue.IntVector(a, c, b) for a, b, c in shape.triangles]
    dynamic = ue.DynamicMesh()
    ue.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic, buffers)
    return dynamic


def bake_dynamic(name, dynamic, material, solid=True, seed=1.0, rocky=True, notes=None):
    notes = list(notes or [])
    if solid:
        notes.extend(sculpt_solid(dynamic, seed, rocky))
    options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = not solid
    options.enable_recompute_tangents = True
    options.enable_collision = True
    mesh, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dynamic, ROOT + "/SM_" + name, options)
    check(mesh, "mesh {0}: {1}".format(name, outcome))
    mesh.set_material(0, material)
    ue.EditorAssetLibrary.save_asset(mesh.get_path_name())
    ue.log("ShelteredIsle bake {0} {1}".format(name, " ".join(notes)))
    return mesh


def bake(name, shape, material, solid=True, seed=1.0, rocky=True):
    dynamic = shape_mesh(shape)
    notes = []
    if solid:
        notes = sculpt_solid(dynamic, seed, rocky)
    options = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = not solid
    options.enable_recompute_tangents = True
    options.enable_collision = True
    mesh, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dynamic, ROOT + "/SM_" + name, options)
    check(mesh, "mesh {0}: {1}".format(name, outcome))
    mesh.set_material(0, material)
    ue.EditorAssetLibrary.save_asset(mesh.get_path_name())
    ue.log("ShelteredIsle bake {0} verts={1} tris={2} {3}".format(
        name, len(shape.points), len(shape.triangles), " ".join(notes)))
    return mesh


def bake_arch(name, mass, cutter, material, seed):
    target = shape_mesh(mass)
    tool = shape_mesh(cutter)
    notes = []
    try:
        options = ue.GeometryScriptMeshBooleanOptions()
        options.set_editor_property("fill_holes", True)
        options.set_editor_property("simplify_output", True)
        identity = ue.Transform()
        ue.GeometryScript_MeshBooleans.apply_mesh_boolean(
            target,
            identity,
            tool,
            identity,
            ue.GeometryScriptBooleanOperation.SUBTRACT,
            options,
        )
        notes.append("boolean")
    except Exception as exc:
        notes.append("boolean_err=" + str(exc))
        ue.log_warning("ShelteredIsle arch boolean failed: " + str(exc))
    return bake_dynamic(name, target, material, True, seed, True, notes)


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
    custom.set_editor_property("description", "Lush foliage colour")
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", """
float3 vc = VertexColor;
float nse = sin(WorldPos.x * 0.0038 + WorldPos.y * 0.0031);
float nse2 = cos(WorldPos.z * 0.016 + WorldPos.x * 0.0020);
float3 col = vc * (0.88 + 0.14 * nse);
col = lerp(col, col * float3(1.10, 1.05, 0.82), saturate(nse2) * 0.24);
col = lerp(col, col * float3(0.82, 0.92, 0.78), saturate(-nse) * 0.16);
return col;
""")
    ue.MaterialEditingLibrary.add_custom_input(custom, "VertexColor")
    ue.MaterialEditingLibrary.add_custom_input(custom, "WorldPos")
    check(ue.MaterialEditingLibrary.connect_material_expressions(color, "", custom, "VertexColor"), "foliage vc")
    check(ue.MaterialEditingLibrary.connect_material_expressions(world, "", custom, "WorldPos"), "foliage wp")
    rough = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionConstant, -180, 180)
    rough.set_editor_property("r", 0.70)
    check(ue.MaterialEditingLibrary.connect_material_property(custom, "", ue.MaterialProperty.MP_BASE_COLOR), "foliage colour")
    check(ue.MaterialEditingLibrary.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "foliage roughness")
    return finish_material(mat, "foliage material")


def rock_material():
    mat = make_material("M_Basalt")
    color = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionVertexColor, -520, -40)
    world = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionWorldPosition, -520, 80)
    normal = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionPixelNormalWS, -520, 180)
    custom = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionCustom, -220, 40)
    custom.set_editor_property("description", "Dark volcanic basalt")
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", """
float3 vc = VertexColor;
float3 wp = WorldPos;
float3 n = normalize(Normal);
float slope = 1.0 - saturate(n.z);
float nse = sin(wp.x * 0.0041 + wp.y * 0.0033);
float nse2 = cos(wp.x * 0.0084 - wp.y * 0.0066);
float strata = 0.5 + 0.5 * sin((wp.z + 28.0 * nse) * 0.038);
float crack = saturate(abs(sin(wp.x * 0.014 - wp.y * 0.011 + nse)) - 0.80) * 3.2;
float wet = saturate((-wp.z + 40.0) / 180.0);
float3 dark = float3(0.035, 0.036, 0.040);
float3 mid = float3(0.08, 0.078, 0.082);
float3 light = float3(0.14, 0.13, 0.12);
float3 wetc = float3(0.025, 0.035, 0.040);
float3 col = lerp(vc, mid, 0.55);
col = lerp(col, dark, strata * 0.34);
col = lerp(col, light, saturate(nse2) * 0.18);
col = lerp(col, dark, crack * 0.40);
col = lerp(col, dark, saturate((slope - 0.48) * 1.1) * 0.16);
col = lerp(col, wetc, wet * 0.42);
return col;
""")
    ue.MaterialEditingLibrary.add_custom_input(custom, "VertexColor")
    ue.MaterialEditingLibrary.add_custom_input(custom, "WorldPos")
    ue.MaterialEditingLibrary.add_custom_input(custom, "Normal")
    check(ue.MaterialEditingLibrary.connect_material_expressions(color, "", custom, "VertexColor"), "rock vc")
    check(ue.MaterialEditingLibrary.connect_material_expressions(world, "", custom, "WorldPos"), "rock wp")
    check(ue.MaterialEditingLibrary.connect_material_expressions(normal, "", custom, "Normal"), "rock n")
    rough = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionConstant, -220, 200)
    rough.set_editor_property("r", 0.78)
    check(ue.MaterialEditingLibrary.connect_material_property(custom, "", ue.MaterialProperty.MP_BASE_COLOR), "rock colour")
    check(ue.MaterialEditingLibrary.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "rock roughness")
    return finish_material(mat, "rock material")


def land_material():
    mat = make_material("M_ShelteredLand")
    world = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionWorldPosition, -980, -80)
    normal = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionPixelNormalWS, -980, 80)
    custom = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionCustom, -620, 0)
    custom.set_editor_property("description", "Sheltered isle ground colour")
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", """
float3 wp = WorldPos;
float3 n = normalize(Normal);
float h = wp.z;
float slope = 1.0 - saturate(n.z);
float nse = sin(wp.x * 0.00074 + wp.y * 0.00051) * cos(wp.y * 0.00046 - wp.x * 0.00029);
float nse2 = sin(wp.x * 0.0022 - wp.y * 0.0018);
float nse3 = sin(wp.x * 0.00034 - wp.y * 0.00041 + 1.4);
float nse4 = cos(wp.x * 0.0044 + wp.y * 0.0036);
float south = saturate((-wp.y - 3800.0) / 3200.0);
float beach = south * saturate(1.0 - abs(wp.x) / 7000.0);
float3 sand = float3(0.80, 0.64, 0.34);
float3 wet = float3(0.64, 0.50, 0.26);
float3 soil = float3(0.26, 0.16, 0.09);
float3 soil2 = float3(0.32, 0.20, 0.11);
float3 grass = float3(0.06, 0.22, 0.06);
float3 grass2 = float3(0.11, 0.32, 0.08);
float3 grass3 = float3(0.08, 0.26, 0.09);
float3 rockA = float3(0.12, 0.11, 0.11);
float3 rockB = float3(0.07, 0.07, 0.08);
float3 rockC = float3(0.18, 0.16, 0.15);
float3 seaSand = float3(0.58, 0.50, 0.30);
float3 seaRock = float3(0.07, 0.08, 0.09);
float3 deepBed = float3(0.05, 0.08, 0.12);
float3 col = sand;
if (h < -20.0) {
    float rock = saturate(0.50 + 0.40 * nse + 0.30 * slope);
    col = lerp(seaRock, deepBed, saturate((-h - 180.0) / 1400.0));
    col = lerp(col, seaRock, rock * 0.35);
    col = lerp(col, seaSand, beach * 0.88);
    col *= 0.92 + 0.08 * nse2;
} else if (h < 190.0 && beach > 0.16) {
    col = lerp(wet, sand, saturate((h + 20.0) / 210.0));
    col = lerp(col, soil, saturate((slope - 0.16) * 1.2) * 0.22);
} else if (h < 160.0) {
    col = lerp(rockB, rockA, saturate((h + 20.0) / 180.0));
    col = lerp(col, soil, saturate((0.28 - slope) * 1.2) * 0.28);
    col = lerp(col, rockC, saturate((slope - 0.18) * 1.3) * 0.42);
} else {
    float patch = saturate(0.5 + 0.55 * nse + 0.25 * nse2);
    float soilPatch = saturate(0.40 + 0.50 * nse3 - 0.18 * nse4);
    float3 turf = lerp(grass, grass2, patch);
    turf = lerp(turf, grass3, saturate(0.5 + 0.5 * nse3));
    turf = lerp(turf, soil2, soilPatch * 0.38);
    float strata = 0.5 + 0.5 * sin((h + 160.0 * nse) * 0.016);
    float3 rock = lerp(rockB, rockA, strata);
    rock = lerp(rock, rockC, saturate(nse2) * 0.35);
    float cliff = saturate((slope - 0.14) / 0.10);
    col = lerp(turf, rock, cliff);
    col = lerp(col, sand, beach * saturate((170.0 - h) / 90.0));
    col = lerp(col, soil, saturate((0.20 - slope) * 1.5) * soilPatch * 0.22);
}
return col;
""")
    ue.MaterialEditingLibrary.add_custom_input(custom, "WorldPos")
    ue.MaterialEditingLibrary.add_custom_input(custom, "Normal")
    check(ue.MaterialEditingLibrary.connect_material_expressions(world, "", custom, "WorldPos"), "world pos")
    check(ue.MaterialEditingLibrary.connect_material_expressions(normal, "", custom, "Normal"), "normal")
    rough = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionConstant, -320, 180)
    rough.set_editor_property("r", 0.86)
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


def cluster(mesh, prefix, centres, folder, zmin=1.2, zmax=28.0, max_slope=0.52):
    index = 0
    for cx, cy, count, radius, yaw0, scale0 in centres:
        for i in range(count):
            angle = yaw0 + i * 2.399 + 0.35 * sin(i * 1.7 + cx)
            dist = radius * (0.14 + 0.86 * ((i * 0.37) % 1.0))
            x = cx + dist * cos(angle)
            y = cy + dist * sin(angle * 1.13)
            z = ground_z(x, y)
            if z < zmin or z > zmax or slope_at(x, y) > max_slope:
                continue
            if beach_weight(atan2(y - 2.0, x)) > 0.55 and z < 2.4:
                continue
            scale = scale0 * (0.80 + 0.30 * ((i * 0.53) % 1.0))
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


def shore_place(angle, inset=6.0):
    x, y, radius = shore_point(angle, 60.0)
    nx, ny = cos(angle), sin(angle)
    return x - nx * inset, y - ny * inset, radius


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
    east_shore = shore_point(-0.28, 40.0)
    west_shore = shore_point(2.72, 40.0)
    north_shore = shore_point(1.22, 40.0)
    specs = [
        ("Aerial", (8.0, -18.0, 230.0), (0.0, 4.0, 8.0), 56.0),
        ("AerialClose", (-12.0, -8.0, 105.0), (4.0, 6.0, 10.0), 54.0),
        ("DistantSouth", (6.0, -200.0, 24.0), (0.0, -16.0, 8.0), 50.0),
        ("DistantNorth", (0.0, 200.0, 28.0), (0.0, 12.0, 12.0), 50.0),
        ("SilhouetteEast", (210.0, -6.0, 20.0), (16.0, 4.0, 12.0), 48.0),
        ("SilhouetteWest", (-205.0, 10.0, 20.0), (-14.0, 6.0, 12.0), 48.0),
        ("SailApproach", (4.0, -148.0, 4.8), (0.0, -62.0, 7.0), 62.0),
        ("BeachApproach", (2.0, -112.0, 3.4), (0.0, -70.0, 2.2), 60.0),
        ("BeachCrescent", (16.0, -104.0, 4.0), (-2.0, -72.0, 1.8), 58.0),
        ("VolcanicCloseA", (east_shore[0] + 26.0, east_shore[1] - 6.0, 5.2), (east_shore[0] - 4.0, east_shore[1], 5.0), 52.0),
        ("VolcanicCloseB", (west_shore[0] - 26.0, west_shore[1] + 8.0, 5.0), (west_shore[0] + 4.0, west_shore[1], 4.8), 52.0),
        ("VolcanicCloseC", (north_shore[0] + 6.0, north_shore[1] + 26.0, 5.4), (north_shore[0], north_shore[1] - 4.0, 5.2), 52.0),
        ("ArchWest", None, None, 52.0),
        ("ArchNorth", None, None, 52.0),
        ("TidePoolEast", (106.0, 14.0, max(ground_z(106.0, 14.0), 2.0) + 8.2), (124.0, 26.0, 0.1), 60.0),
        ("TidePoolWest", (-76.0, 6.0, max(ground_z(-76.0, 6.0), 2.0) + 8.0), (-94.0, 14.0, 0.1), 60.0),
        ("TidePoolNorth", (2.0, 70.0, max(ground_z(2.0, 70.0), 2.0) + 8.2), (10.0, 90.0, 0.1), 60.0),
        ("InteriorLight", eye(-6.0, 4.0, 1.8), eye(8.0, 14.0, 5.4), 58.0),
        ("InteriorCanopy", eye(-16.0, 6.0, 1.9), eye(-4.0, 16.0, 6.4), 54.0),
        ("FoliageClose", eye(-16.0, -6.0, 1.35), eye(-20.0, -1.0, 0.85), 64.0),
        ("GroundDetail", eye(-8.0, -8.0, 1.35), eye(-14.0, -2.0, 0.45), 64.0),
        ("ShoreBeach", (3.0, -96.0, 2.4), (0.0, -74.0, 1.2), 58.0),
        ("UnderwaterBeach", (1.0, -104.0, -0.75), (0.0, -82.0, -0.30), 64.0),
        ("UnderwaterRock", (148.0, 18.0, -0.70), (128.0, 20.0, -0.20), 60.0),
        ("TernScale", (8.0, -118.0, 3.6), (3.0, -96.0, 0.8), 58.0),
        ("MediumCoast", (east_shore[0] + 28.0, east_shore[1] - 22.0, 8.5), (east_shore[0] - 6.0, east_shore[1] + 4.0, 6.0), 56.0),
    ]
    west_arch = shore_place(3.05, 2.4)
    north_arch = shore_place(0.72, 2.2)
    views = []
    for label, origin, target, fov in specs:
        if label == "ArchWest":
            origin = (west_arch[0] - 32.0, west_arch[1] - 14.0, 5.0)
            target = (west_arch[0] + 2.0, west_arch[1] + 1.0, 4.8)
        elif label == "ArchNorth":
            origin = (north_arch[0] + 22.0, north_arch[1] + 30.0, 5.2)
            target = (north_arch[0] - 1.0, north_arch[1] - 2.0, 4.6)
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
    sun = spawn(ue.DirectionalLight, "Sun", (0, 0, 40), -118, -36)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=7.1, atmosphere_sun_light=True, light_source_angle=1.6))
    light.set_light_color(ue.LinearColor(1.0, 0.90, 0.74, 1.0))
    spawn(ue.SkyAtmosphere, "Sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 20))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=0.96))
    fog = spawn(ue.ExponentialHeightFog, "Haze", (0, 0, 0))
    fog_comp = fog.get_component_by_class(ue.ExponentialHeightFogComponent)
    if fog_comp:
        fog_comp.set_editor_properties(dict(fog_density=0.0074, fog_height_falloff=0.20))
    volume = spawn(ue.PostProcessVolume, "Fixed exposure", (0, 0, 12))
    settings = ue.PostProcessSettings()
    for name, value in (
        ("auto_exposure_min_brightness", 0.50),
        ("auto_exposure_max_brightness", 0.50),
        ("auto_exposure_bias", 0.0),
        ("motion_blur_amount", 0.0),
    ):
        settings.set_editor_property("override_" + name, True)
        settings.set_editor_property(name, value)
    volume.set_editor_properties(dict(unbound=True, settings=settings))
    volume.set_folder_path("Lighting")


def perimeter_walls():
    walls = []
    angles = []
    angle = -0.78
    while angle < 2.48:
        angles.append(angle)
        angle += 0.118
    angle = 2.68
    while angle < 5.42:
        wrapped = angle if angle <= pi else angle - 2.0 * pi
        angles.append(wrapped)
        angle += 0.118
    meshes = ("A", "B", "C", "D")
    for i, ang in enumerate(angles):
        if beach_weight(ang) > 0.18:
            continue
        if abs(((ang - 3.05 + pi) % (2.0 * pi)) - pi) < 0.16:
            continue
        if abs(((ang - 0.72 + pi) % (2.0 * pi)) - pi) < 0.16:
            continue
        if any(abs(((ang - pool_ang + pi) % (2.0 * pi)) - pi) < 0.12 for pool_ang in (0.18, 3.04, 1.48, 1.92, -0.43)):
            continue
        inset = 3.4 + 1.1 * sin(i * 1.3)
        x, y, _ = shore_place(ang, inset)
        yaw = ang * 180.0 / pi + 90.0
        scale = 1.18 + 0.16 * sin(i * 0.9)
        walls.append((meshes[i % 4], x, y, yaw, scale, 0.70 + 0.14 * (i % 3)))
        if i % 2 == 0:
            x2, y2, _ = shore_place(ang + 0.04, inset + 3.6)
            walls.append((meshes[(i + 1) % 4], x2, y2, yaw + 8.0, scale * 0.86, 0.45))
    return walls


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if ue.EditorAssetLibrary.does_directory_exist(ROOT) and ue.EditorAssetLibrary.list_assets(ROOT, recursive=True):
        if os.environ.get("SHELTEREDISLE_REBUILD") != "1" and "--rebuild" not in sys.argv:
            raise RuntimeError("Refusing to replace assets in " + ROOT)
        check(ue.EditorAssetLibrary.delete_directory(ROOT), "clear previous Sheltered Isle assets")

    SAVED.mkdir(parents=True, exist_ok=True)
    height_path = write_heightmap()
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new sheltered isle map")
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
    hole_x, hole_y, hole_r = 30800.0, 30800.0, 280.0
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

    wall_meshes = {
        "A": bake("WallA", wall_a(), rocks, True, 1.3),
        "B": bake("WallB", wall_b(), rocks, True, 2.9),
        "C": bake("WallC", wall_c(), rocks, True, 4.4),
        "D": bake("WallD", wall_d(), rocks, True, 5.8),
    }
    arch_mesh_a = bake("ArchA", arch_a(), rocks, True, 1.6)
    arch_mesh_b = bake("ArchB", arch_b(), rocks, True, 3.7)
    boulder_mesh_a = bake("BoulderA", boulder_a(), rocks, True, 1.8)
    boulder_mesh_b = bake("BoulderB", boulder_b(), rocks, True, 3.6)
    submerged_mesh_a = bake("SubmergedA", submerged_a(), rocks, True, 2.2)
    submerged_mesh_b = bake("SubmergedB", submerged_b(), rocks, True, 4.5)
    pebbles = bake("Pebbles", pebble_cluster(2.6), rocks, True, 2.6)
    tree_canopy = bake("TreeCanopy", tree_mesh("canopy"), foliage, True, 0.6, False)
    tree_tall = bake("TreeTall", tree_mesh("tall"), foliage, True, 1.4, False)
    tree_spread = bake("TreeSpread", tree_mesh("spread"), foliage, True, 2.2, False)
    leaves = bake("LeafCluster", leaf_cluster(), foliage, False, 0.4)
    bush_dense = bake("BushDense", bush_mesh(True), foliage, True, 0.3, False)
    bush_open = bake("BushOpen", bush_mesh(False), foliage, True, 0.8, False)
    broadleaf = bake("Broadleaf", broadleaf_mesh(), foliage, False, 1.1)
    fern = bake("Fern", fern_mesh(), foliage, False, 1.5)
    grass = bake("Grass", grass_mesh(), foliage, False, 1.7)
    reed = bake("Reed", reed_mesh(), foliage, False, 1.9)
    flower = bake("Flower", flower_mesh(), foliage, False, 2.1)
    roots = bake("Roots", roots_mesh(), foliage, True, 2.4, False)
    litter = bake("Litter", litter_mesh(), foliage, False, 2.8)

    for i, (kind, x, y, yaw, scale, sink) in enumerate(perimeter_walls()):
        place_mesh(wall_meshes[kind], "Wall_{0:02d}".format(i), (x, y, ground_z(x, y) - sink), yaw, scale, "Island/Volcanic")

    west_arch = shore_place(3.05, 1.6)
    north_arch = shore_place(0.72, 1.4)
    place_mesh(arch_mesh_a, "ArchWest", (west_arch[0], west_arch[1], max(-0.2, ground_z(west_arch[0], west_arch[1]) - 0.55)), 3.05 * 180.0 / pi + 90.0, 1.22, "Island/Volcanic")
    place_mesh(arch_mesh_b, "ArchNorth", (north_arch[0], north_arch[1], max(-0.2, ground_z(north_arch[0], north_arch[1]) - 0.50)), 0.72 * 180.0 / pi + 90.0, 1.16, "Island/Volcanic")
    west_flank_a = shore_place(2.86, 2.4)
    west_flank_b = shore_place(3.24, 2.4)
    north_flank_a = shore_place(0.54, 2.2)
    north_flank_b = shore_place(0.90, 2.2)
    place_mesh(wall_meshes["A"], "ArchWestFlankA", (west_flank_a[0], west_flank_a[1], ground_z(west_flank_a[0], west_flank_a[1]) - 0.55), 2.86 * 180.0 / pi + 90.0, 1.08, "Island/Volcanic")
    place_mesh(wall_meshes["C"], "ArchWestFlankB", (west_flank_b[0], west_flank_b[1], ground_z(west_flank_b[0], west_flank_b[1]) - 0.50), 3.24 * 180.0 / pi + 90.0, 1.04, "Island/Volcanic")
    place_mesh(wall_meshes["B"], "ArchNorthFlankA", (north_flank_a[0], north_flank_a[1], ground_z(north_flank_a[0], north_flank_a[1]) - 0.50), 0.54 * 180.0 / pi + 90.0, 1.06, "Island/Volcanic")
    place_mesh(wall_meshes["D"], "ArchNorthFlankB", (north_flank_b[0], north_flank_b[1], ground_z(north_flank_b[0], north_flank_b[1]) - 0.48), 0.90 * 180.0 / pi + 90.0, 1.02, "Island/Volcanic")

    beach_left = shore_place(-2.22, 4.0)
    beach_right = shore_place(-0.92, 4.0)
    place_mesh(wall_meshes["B"], "BeachFrameL", (beach_left[0], beach_left[1], ground_z(beach_left[0], beach_left[1]) - 0.45), -2.22 * 180.0 / pi + 90.0, 1.12, "Island/Volcanic")
    place_mesh(wall_meshes["D"], "BeachFrameR", (beach_right[0], beach_right[1], ground_z(beach_right[0], beach_right[1]) - 0.40), -0.92 * 180.0 / pi + 90.0, 1.08, "Island/Volcanic")

    scatter(boulder_mesh_a, "BoulderA", [
        (18.0, -78.0, 20, 1.05), (-16.0, -80.0, 80, 0.96), (42.0, -62.0, 140, 1.00),
        (-48.0, -58.0, 30, 0.92), (8.0, 28.0, 200, 0.88), (-22.0, 18.0, 15, 0.90),
        (34.0, 8.0, 110, 0.84), (-36.0, -8.0, 55, 0.86),
    ], "Island/Rocks", sink=0.14)
    scatter(boulder_mesh_b, "BoulderB", [
        (12.0, -74.0, 40, 1.00), (-10.0, -76.0, 90, 0.94), (28.0, 22.0, 160, 0.86),
        (-28.0, 26.0, 20, 0.92), (6.0, 14.0, 70, 0.80), (-8.0, -18.0, 25, 0.88),
        (22.0, -12.0, 130, 0.84), (-18.0, 4.0, 55, 0.90),
    ], "Island/Rocks", sink=0.08)

    submerged = []
    for i, ang in enumerate((-0.40, 0.20, 0.95, 1.70, 2.40, 3.20, 4.10, 4.90)):
        x, y, radius = shore_point(ang, 0.0)
        submerged.append((x + cos(ang) * 8.0, y + sin(ang) * 8.0, ang * 40.0, 1.05 + 0.12 * (i % 3)))
    scatter(submerged_mesh_a, "SubmergedA", submerged[::2], "Island/Water", sink=0.0)
    scatter(submerged_mesh_b, "SubmergedB", submerged[1::2], "Island/Water", sink=0.0)

    for i, pool in enumerate(TIDE_POOLS):
        scatter(submerged_mesh_b, "PoolRock{0}".format(i), [
            (pool["cx"] + 1.8, pool["cy"] - 1.2, 20, 0.78),
            (pool["cx"] - 2.0, pool["cy"] + 1.5, 80, 0.70),
            (pool["cx"] + 0.4, pool["cy"] + 0.6, 140, 0.58),
        ], "Island/Pools", sink=0.0)
        scatter(boulder_mesh_b, "PoolRimA{0}".format(i), [
            (pool["cx"] + pool["ox"] * pool["rx"] * 0.85, pool["cy"] + pool["oy"] * pool["ry"] * 0.85, 30, 0.92),
            (pool["cx"] - pool["oy"] * pool["rx"] * 1.20, pool["cy"] + pool["ox"] * pool["ry"] * 1.20, 110, 0.84),
        ], "Island/Pools", sink=0.12)
        scatter(boulder_mesh_b, "PoolRimB{0}".format(i), [
            (pool["cx"] + pool["oy"] * pool["rx"] * 1.15, pool["cy"] - pool["ox"] * pool["ry"] * 1.15, 200, 0.80),
        ], "Island/Pools", sink=0.10)
        scatter(bush_open, "PoolBush{0}".format(i), [
            (pool["cx"] - pool["ox"] * (pool["rx"] + 4.2), pool["cy"] - pool["oy"] * (pool["ry"] + 3.6), 25, 0.92),
        ], "Island/Pools")

    scatter(pebbles, "Pebbles", [
        (4.0, -84.0, 10, 1.2), (-6.0, -86.0, 40, 1.1), (12.0, -80.0, 80, 1.0),
        (-14.0, -82.0, 20, 1.15), (18.0, -8.0, 60, 0.9), (-8.0, 2.0, 15, 1.0),
        (8.0, 10.0, 90, 0.95), (-12.0, 8.0, 30, 1.05), (26.0, -20.0, 50, 1.0),
        (-24.0, -16.0, 70, 0.92), (2.0, -72.0, 25, 1.08), (-4.0, -70.0, 55, 1.02),
    ], "Island/Ground")

    cluster(tree_canopy, "TreeCanopy", [
        (-28.0, 8.0, 14, 9.5, 0.4, 1.18), (-14.0, 16.0, 13, 8.0, 1.3, 1.10),
        (18.0, 12.0, 13, 8.5, 0.8, 1.14), (-6.0, -2.0, 11, 7.0, 2.0, 1.04),
        (8.0, 24.0, 12, 7.5, 1.1, 1.08), (-34.0, -4.0, 11, 7.0, 0.6, 1.02),
        (28.0, 2.0, 10, 6.5, 1.7, 1.06), (-18.0, 26.0, 10, 6.5, 0.9, 1.04),
        (36.0, 16.0, 9, 6.0, 0.5, 1.02), (-42.0, 8.0, 9, 6.0, 1.6, 1.00),
        (8.0, -28.0, 8, 6.0, 0.2, 0.98), (-8.0, 36.0, 8, 6.0, 1.4, 1.00),
        (22.0, 30.0, 8, 6.0, 0.7, 1.02), (-46.0, -8.0, 7, 5.5, 1.1, 0.96),
        (40.0, -6.0, 7, 5.5, 0.3, 0.98), (2.0, 8.0, 8, 5.5, 1.8, 1.04),
        (48.0, 18.0, 7, 6.0, 0.5, 1.00), (-52.0, 12.0, 7, 6.0, 1.2, 0.98),
        (12.0, 46.0, 7, 6.0, 0.8, 1.00), (-16.0, 44.0, 6, 5.5, 1.5, 0.96),
        (36.0, -22.0, 6, 5.5, 0.4, 0.96), (-30.0, -24.0, 6, 5.5, 1.1, 0.94),
    ], "Island/Vegetation", zmax=28.0)
    cluster(tree_tall, "TreeTall", [
        (-36.0, 16.0, 10, 7.5, 0.6, 1.16), (10.0, 20.0, 9, 7.0, 1.5, 1.20),
        (-20.0, -6.0, 9, 6.5, 2.1, 1.08), (24.0, 4.0, 8, 6.0, 0.9, 1.12),
        (-8.0, 30.0, 8, 6.0, 1.2, 1.10), (32.0, 18.0, 7, 5.5, 0.4, 1.08),
        (-40.0, 4.0, 7, 5.5, 1.7, 1.06), (6.0, -8.0, 6, 5.0, 0.8, 1.04),
    ], "Island/Vegetation", zmax=28.0)
    cluster(tree_spread, "TreeSpread", [
        (22.0, -4.0, 10, 8.0, 0.3, 1.14), (-40.0, -2.0, 9, 7.0, 1.1, 1.08),
        (4.0, -14.0, 9, 6.5, 1.8, 1.02), (-10.0, 28.0, 8, 6.0, 0.5, 1.06),
        (14.0, 26.0, 8, 6.0, 1.4, 1.04), (-24.0, 14.0, 7, 5.5, 0.9, 1.02),
        (30.0, 8.0, 7, 5.5, 1.6, 1.00), (-6.0, 18.0, 6, 5.0, 0.2, 1.00),
    ], "Island/Vegetation", zmax=24.0)
    cluster(leaves, "LeafCluster", [
        (-26.0, 10.0, 14, 8.0, 0.4, 1.28), (16.0, 10.0, 13, 7.0, 1.2, 1.22),
        (-8.0, 18.0, 12, 6.5, 1.8, 1.18), (6.0, -4.0, 11, 5.5, 0.7, 1.14),
        (-20.0, 4.0, 10, 6.0, 1.0, 1.16), (12.0, 18.0, 10, 5.5, 1.5, 1.12),
        (-30.0, 18.0, 9, 5.5, 0.6, 1.14), (24.0, -2.0, 9, 5.5, 1.3, 1.10),
        (-4.0, 8.0, 8, 5.0, 0.8, 1.08), (8.0, 22.0, 8, 5.0, 1.1, 1.06),
    ], "Island/Vegetation", zmin=1.4, zmax=8.0)
    cluster(bush_dense, "BushDense", [
        (-26.0, 4.0, 16, 8.0, 0.5, 1.24), (-10.0, 12.0, 15, 7.5, 1.4, 1.16),
        (16.0, 6.0, 14, 7.0, 2.0, 1.12), (-4.0, -10.0, 13, 7.0, 0.7, 1.08),
        (24.0, -10.0, 12, 6.5, 1.6, 1.04), (2.0, -6.0, 12, 6.5, 0.9, 1.10),
        (-32.0, 14.0, 12, 6.5, 1.1, 1.06), (10.0, 16.0, 11, 6.0, 0.3, 1.04),
        (-18.0, 24.0, 10, 5.5, 1.5, 1.02), (28.0, 12.0, 10, 5.5, 0.6, 1.02),
        (-38.0, -6.0, 9, 5.5, 1.2, 1.00), (6.0, 30.0, 8, 5.0, 0.8, 0.98),
    ], "Island/Vegetation", zmax=24.0)
    cluster(bush_open, "BushOpen", [
        (-18.0, 0.0, 14, 8.0, 0.2, 1.14), (8.0, 8.0, 13, 7.0, 1.2, 1.06),
        (-36.0, 10.0, 12, 6.5, 0.8, 1.02), (20.0, -16.0, 11, 6.5, 1.7, 1.00),
        (0.0, -22.0, 10, 6.0, 0.4, 0.98), (-8.0, 22.0, 10, 6.0, 1.3, 1.00),
        (32.0, 4.0, 9, 5.5, 0.7, 0.98), (-28.0, 20.0, 9, 5.5, 1.5, 0.98),
    ], "Island/Vegetation", zmin=1.0, zmax=24.0)
    cluster(broadleaf, "Broadleaf", [
        (-24.0, -2.0, 16, 8.0, 0.4, 1.24), (12.0, 0.0, 15, 7.5, 1.3, 1.18),
        (-6.0, 10.0, 14, 7.0, 2.0, 1.14), (22.0, 14.0, 12, 6.5, 0.7, 1.08),
        (-32.0, -12.0, 12, 6.5, 1.5, 1.06), (6.0, -8.0, 12, 6.0, 0.5, 1.12),
        (-8.0, -20.0, 11, 5.5, 1.1, 1.04), (16.0, 22.0, 10, 5.5, 0.8, 1.02),
        (-40.0, 6.0, 9, 5.5, 1.4, 1.00), (28.0, -8.0, 9, 5.5, 0.3, 1.00),
    ], "Island/Vegetation", zmin=1.0, zmax=24.0)
    cluster(fern, "Fern", [
        (-22.0, 2.0, 18, 8.5, 0.3, 1.26), (4.0, 6.0, 16, 8.0, 1.1, 1.18),
        (-8.0, -8.0, 16, 7.5, 1.8, 1.14), (18.0, -6.0, 14, 7.0, 0.6, 1.08),
        (-30.0, 12.0, 13, 7.0, 1.4, 1.06), (10.0, -6.0, 13, 6.5, 0.8, 1.16),
        (-4.0, 20.0, 12, 6.5, 1.6, 1.10), (20.0, 8.0, 11, 6.0, 0.5, 1.06),
        (-14.0, 14.0, 11, 6.0, 1.2, 1.08), (26.0, 16.0, 10, 5.5, 0.9, 1.04),
        (-36.0, 2.0, 10, 5.5, 0.4, 1.02), (2.0, -16.0, 9, 5.0, 1.7, 1.04),
    ], "Island/Ground", zmin=1.0, zmax=24.0)
    cluster(grass, "Grass", [
        (-14.0, -4.0, 20, 10.0, 0.2, 1.42), (10.0, -6.0, 18, 9.0, 1.0, 1.36),
        (-2.0, 8.0, 18, 8.5, 1.6, 1.30), (22.0, 2.0, 16, 8.0, 0.7, 1.24),
        (-26.0, -10.0, 16, 8.0, 1.3, 1.22), (4.0, -10.0, 16, 7.0, 0.5, 1.32),
        (16.0, -16.0, 14, 7.5, 1.1, 1.24), (-6.0, -18.0, 14, 7.5, 0.4, 1.20),
        (28.0, 6.0, 12, 7.0, 1.6, 1.16), (-12.0, 22.0, 12, 7.0, 0.9, 1.14),
        (-34.0, 8.0, 11, 6.5, 1.2, 1.12), (12.0, 24.0, 11, 6.5, 0.6, 1.10),
    ], "Island/Ground", zmin=1.0, zmax=22.0, max_slope=0.42)
    cluster(flower, "Flower", [
        (4.0, -10.0, 14, 6.5, 0.4, 1.28), (-12.0, -6.0, 13, 6.0, 1.2, 1.20),
        (14.0, 4.0, 12, 5.5, 1.8, 1.16), (-4.0, 8.0, 12, 5.5, 0.6, 1.14),
        (8.0, -18.0, 11, 5.0, 1.4, 1.10), (-18.0, 6.0, 10, 5.0, 0.9, 1.08),
        (-6.0, 16.0, 9, 4.5, 1.6, 1.06), (18.0, 10.0, 9, 4.5, 0.5, 1.04),
        (-24.0, -8.0, 8, 4.5, 1.1, 1.02), (6.0, 2.0, 8, 4.0, 0.7, 1.04),
    ], "Island/Ground", zmin=1.2, zmax=20.0, max_slope=0.36)
    cluster(litter, "Litter", [
        (-16.0, 4.0, 7, 5.5, 0.3, 1.06), (8.0, -2.0, 6, 5.0, 1.1, 1.02),
        (-4.0, 12.0, 5, 4.5, 1.7, 0.98),
    ], "Island/Ground", zmin=1.2, zmax=18.0)
    scatter(reed, "Reed", [
        (2.0, -88.0, 10, 1.05), (-6.0, -86.0, 40, 0.96), (10.0, -86.0, 80, 1.00),
        (-14.0, -84.0, 20, 0.92), (16.0, -82.0, 60, 0.88), (-2.0, -90.0, 15, 1.02),
        (96.0, 16.0, 35, 0.90), (-94.0, 12.0, 70, 0.86), (22.0, 86.0, 25, 0.88),
    ], "Island/Shore")
    scatter(roots, "Roots", [
        (-26.0, 6.0, 20, 1.08), (16.0, 8.0, 80, 0.98), (-18.0, 18.0, 40, 1.02),
        (8.0, 22.0, 120, 0.94), (-8.0, -4.0, 15, 0.90), (4.0, 2.0, 200, 0.92),
        (22.0, -68.0, 30, 0.88), (-20.0, -66.0, 70, 0.86),
        (-34.0, 10.0, 50, 1.00), (28.0, 4.0, 95, 0.94), (-12.0, 26.0, 15, 0.92),
        (10.0, -6.0, 140, 0.90), (-40.0, -2.0, 60, 0.88), (18.0, 20.0, 25, 0.90),
    ], "Island/Ground")

    boat_cls = ue.load_class(None, TERN)
    check(boat_cls, "BP_Rowboat class")
    boat = spawn(boat_cls, "Tern scale reference", (4.0, -112.0, 0.4), 18.0)
    boat.set_folder_path("Scale")

    lighting()
    for label, point, pitch, yaw, fov in cameras():
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_folder_path("Cameras")
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "SailApproach":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    start = spawn(ue.PlayerStart, "Player start", (4.0, -116.0, 1.2), 18.0)
    start.set_folder_path("Scale")

    ue.get_editor_subsystem(ue.EditorActorSubsystem).select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "save sheltered isle content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save sheltered isle map")
    ue.log("ShelteredIsle built: " + LEVEL)


if __name__ == "__main__":
    build()
