"""Build the isolated Archipelago Prototype 02 map. Never write Prototype 01 or protected maps."""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import os
import struct
import sys
import zlib

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
from height_archipelago_02 import (
    LANDSCAPE_COMPONENTS,
    LANDSCAPE_QUADS,
    LANDSCAPE_RES,
    LANDSCAPE_SCALE,
    LANDSCAPE_SECTIONS,
    height_cm,
)

ROOT = "/Game/Archipelago/Prototype02"
LEVEL = ROOT + "/L_Archipelago_02"
PROTECTED = (
    "/Game/Archipelago/Prototype01",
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
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "Archipelago" / "Prototype02"
ZONE_EXTENT = 100800.0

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
        raise RuntimeError("Archipelago02: " + operation)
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
    path = SAVED / "archipelago_height.png"
    write_png16(path, LANDSCAPE_RES, LANDSCAPE_RES, samples)
    (SAVED / "height_stats.txt").write_text(
        "res={0}\nmin_cm={1:.1f}\nmax_cm={2:.1f}\nland={3}\nshelf={4}\ndeep={5}\n".format(
            LANDSCAPE_RES, min_h, max_h, land, shelf, deep),
        encoding="utf-8")
    return path


class Mesh:
    def __init__(self):
        self.points = []
        self.colors = []
        self.uvs = []
        self.triangles = []

    def vertex(self, point, color, uv):
        self.points.append(point)
        self.colors.append(color)
        self.uvs.append(uv)

    def face(self, color, *points):
        start = len(self.points)
        for point, uv in zip(points, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            self.vertex(point, color, uv)
        self.triangles.append((start, start + 1, start + 2))
        if len(points) == 4:
            self.triangles.append((start, start + 2, start + 3))

    def frond(self, color, origin, angle, length, width, droop):
        dx, dy = cos(angle), sin(angle)
        px, py = -sin(angle), cos(angle)
        ox, oy, oz = origin
        mid = (ox + dx * length * 0.52, oy + dy * length * 0.52, oz - droop * 0.32)
        tip = (ox + dx * length, oy + dy * length, oz - droop)
        faces = (
            (
                (ox + px * width, oy + py * width, oz),
                (ox - px * width, oy - py * width, oz),
                (mid[0] - px * width * 0.70, mid[1] - py * width * 0.70, mid[2]),
                (mid[0] + px * width * 0.70, mid[1] + py * width * 0.70, mid[2]),
            ),
            (
                (mid[0] + px * width * 0.70, mid[1] + py * width * 0.70, mid[2]),
                (mid[0] - px * width * 0.70, mid[1] - py * width * 0.70, mid[2]),
                (tip[0] - px * 0.05, tip[1] - py * 0.05, tip[2]),
                (tip[0] + px * 0.05, tip[1] + py * 0.05, tip[2]),
            ),
        )
        for a, b, c, d in faces:
            self.face(color, a, b, c, d)
            self.face(color, d, c, b, a)

    def loft(self, color, rings):
        for lower, upper in zip(rings, rings[1:]):
            for i in range(len(lower)):
                self.face(color, lower[i - 1], lower[i], upper[i], upper[i - 1])
        for ring in (rings[0][::-1], rings[-1]):
            for i in range(2, len(ring)):
                self.face(color, ring[0], ring[i - 1], ring[i])

    def box(self, color, center, size):
        x, y, z = center
        a, b, h = (s / 2.0 for s in size)
        self.loft(color, [[(x - a, y - b, k), (x + a, y - b, k), (x + a, y + b, k), (x - a, y + b, k)] for k in (z - h, z + h)])


def ring(cx, cy, z, rx, ry, sides, twist=0.0):
    points = []
    for i in range(sides):
        angle = twist + 2.0 * pi * i / sides
        wobble = 1.0 + 0.12 * sin(angle * 3.0 + twist) + 0.06 * cos(angle * 5.0)
        points.append((cx + rx * wobble * cos(angle), cy + ry * wobble * sin(angle), z))
    return points


def palm_mesh(tall=False):
    mesh = Mesh()
    bark = (0.40, 0.24, 0.12)
    leaf = (0.12, 0.40, 0.12)
    leaf2 = (0.20, 0.50, 0.14)
    top = 8.4 if tall else 6.6
    mesh.loft(bark, [
        ring(0, 0, 0.0, 0.32, 0.32, 7),
        ring(0.10, 0.04, top * 0.38, 0.24, 0.24, 7),
        ring(0.18, 0.06, top * 0.78, 0.16, 0.16, 7),
        ring(0.22, 0.08, top, 0.12, 0.12, 7),
    ])
    crown = (0.22, 0.08, top - 0.1)
    fronds = 11 if tall else 9
    for i in range(fronds):
        angle = i * 2.0 * pi / fronds + 0.18
        mesh.frond(leaf if i % 2 == 0 else leaf2, crown, angle, 2.9 + 0.28 * (i % 2), 0.42, 0.78 + 0.12 * (i % 3))
    mesh.loft((0.32, 0.20, 0.10), [ring(0.22, 0.08, top - 0.25, 0.32, 0.32, 6), ring(0.22, 0.08, top + 0.18, 0.12, 0.12, 6)])
    return mesh


def broadleaf_mesh():
    mesh = Mesh()
    bark = (0.36, 0.22, 0.12)
    leaf = (0.14, 0.42, 0.12)
    leaf2 = (0.22, 0.50, 0.16)
    mesh.loft(bark, [ring(0, 0, 0.0, 0.28, 0.26, 6), ring(0.04, 0.02, 2.4, 0.18, 0.16, 6), ring(0.02, 0.0, 3.6, 0.12, 0.11, 6)])
    mesh.loft(leaf, [
        ring(0.0, 0.0, 3.1, 1.7, 1.5, 8),
        ring(0.08, -0.04, 4.4, 2.3, 2.0, 8),
        ring(-0.04, 0.06, 5.6, 1.6, 1.4, 8),
        ring(0.0, 0.0, 6.5, 0.45, 0.40, 8),
    ])
    mesh.loft(leaf2, [ring(1.1, 0.4, 3.4, 1.0, 0.9, 7), ring(1.15, 0.36, 4.8, 0.55, 0.48, 7)])
    mesh.loft(leaf, [ring(-0.9, -0.5, 3.3, 0.9, 0.8, 7), ring(-0.94, -0.46, 4.6, 0.48, 0.42, 7)])
    return mesh


def bush_mesh():
    mesh = Mesh()
    mesh.loft((0.12, 0.36, 0.11), [
        ring(0, 0, 0.0, 1.45, 1.25, 8),
        ring(0.12, -0.08, 0.95, 1.85, 1.55, 8),
        ring(-0.08, 0.10, 1.9, 1.35, 1.15, 8),
        ring(0, 0, 2.65, 0.48, 0.40, 8),
    ])
    mesh.loft((0.20, 0.46, 0.14), [ring(1.05, 0.42, 0.10, 0.92, 0.78, 7), ring(1.10, 0.38, 1.45, 0.55, 0.48, 7)])
    mesh.loft((0.16, 0.40, 0.12), [ring(-0.95, -0.34, 0.08, 0.78, 0.66, 6), ring(-0.98, -0.30, 1.28, 0.44, 0.38, 6)])
    return mesh


def shrub_mesh():
    mesh = Mesh()
    mesh.loft((0.18, 0.44, 0.13), [
        ring(0, 0, 0.0, 0.85, 0.72, 7),
        ring(0.06, -0.04, 0.45, 1.05, 0.88, 7),
        ring(0.0, 0.0, 0.95, 0.42, 0.36, 7),
    ])
    mesh.loft((0.24, 0.50, 0.16), [ring(0.55, 0.22, 0.04, 0.48, 0.40, 6), ring(0.58, 0.20, 0.62, 0.28, 0.24, 6)])
    return mesh


def rock_mesh():
    mesh = Mesh()
    mesh.loft((0.62, 0.42, 0.28), [
        ring(0, 0, 0.0, 2.2, 1.7, 7, 0.2),
        ring(0.25, -0.18, 1.2, 2.5, 1.8, 7, 0.55),
        ring(-0.18, 0.22, 2.5, 1.6, 1.25, 7, 0.95),
        ring(0.10, 0.05, 3.6, 0.62, 0.48, 7, 1.2),
    ])
    mesh.loft((0.52, 0.34, 0.22), [
        ring(1.3, -0.7, 0.0, 1.1, 0.85, 6, 0.4),
        ring(1.4, -0.62, 1.5, 0.62, 0.50, 6, 0.8),
    ])
    return mesh


def cliffrock_mesh():
    mesh = Mesh()
    mesh.loft((0.68, 0.46, 0.28), [
        ring(0, 0, 0.0, 2.6, 1.8, 7, 0.15),
        ring(0.25, -0.15, 1.4, 3.0, 2.0, 7, 0.45),
        ring(-0.15, 0.18, 2.8, 2.2, 1.5, 7, 0.8),
        ring(0.10, 0.05, 4.2, 1.1, 0.8, 7, 1.1),
    ])
    mesh.loft((0.56, 0.36, 0.22), [
        ring(1.5, -0.7, 0.1, 1.4, 1.0, 6, 0.3),
        ring(1.6, -0.6, 1.8, 0.9, 0.7, 6, 0.7),
        ring(1.5, -0.5, 3.0, 0.4, 0.3, 6, 1.0),
    ])
    mesh.loft((0.60, 0.40, 0.26), [
        ring(-1.3, 0.8, 0.1, 1.2, 0.9, 6, 0.5),
        ring(-1.2, 0.85, 1.6, 0.7, 0.55, 6, 0.9),
    ])
    return mesh


def seastack_mesh():
    mesh = Mesh()
    mesh.loft((0.60, 0.40, 0.26), [
        ring(0, 0, -2.5, 4.6, 3.6, 7, 0.1),
        ring(0.35, -0.22, 2.4, 3.8, 3.1, 7, 0.4),
        ring(-0.25, 0.28, 8.0, 3.2, 2.6, 7, 0.8),
        ring(0.18, 0.12, 13.2, 2.3, 2.0, 7, 1.1),
        ring(0.0, 0.0, 17.0, 1.2, 1.0, 7, 1.4),
    ])
    return mesh


def hut_mesh():
    mesh = Mesh()
    mesh.box((0.76, 0.60, 0.38), (0, 0, 1.7), (5.4, 4.4, 3.4))
    mesh.loft((0.52, 0.20, 0.14), [
        [(-3.2, -2.6, 3.3), (3.2, -2.6, 3.3), (3.2, 2.6, 3.3), (-3.2, 2.6, 3.3)],
        [(-0.25, -0.25, 5.6), (0.25, -0.25, 5.6), (0.25, 0.25, 5.6), (-0.25, 0.25, 5.6)],
    ])
    mesh.box((0.28, 0.18, 0.12), (0, -2.25, 1.3), (1.1, 0.14, 2.0))
    return mesh


def dock_mesh():
    mesh = Mesh()
    wood = (0.46, 0.32, 0.20)
    mesh.box(wood, (0, 0, 0.55), (14.0, 2.4, 0.28))
    for x in (-5.5, -1.8, 1.8, 5.5):
        mesh.box(wood, (x, -0.9, -0.4), (0.28, 0.28, 2.0))
        mesh.box(wood, (x, 0.9, -0.4), (0.28, 0.28, 2.0))
    return mesh


def tower_mesh():
    mesh = Mesh()
    stone = (0.64, 0.50, 0.36)
    dark = (0.40, 0.30, 0.24)
    mesh.loft(stone, [ring(0, 0, 0.0, 4.2, 4.2, 8), ring(0, 0, 16.0, 3.4, 3.4, 8), ring(0, 0, 18.4, 3.9, 3.9, 8)])
    mesh.box(dark, (0, -3.6, 3.0), (1.5, 0.35, 3.0))
    mesh.box(dark, (3.3, 0.5, 10.4), (0.35, 1.2, 1.7))
    mesh.loft(stone, [ring(0.2, -0.1, 18.4, 3.2, 3.1, 7), ring(0.4, 0.2, 22.0, 2.0, 1.9, 7)])
    mesh.loft((0.48, 0.22, 0.16), [ring(0.3, 0.1, 21.8, 2.5, 2.4, 7), ring(0.3, 0.1, 25.2, 0.40, 0.36, 7)])
    mesh.box(stone, (5.4, -1.2, 2.2), (3.6, 1.1, 4.4))
    mesh.box(dark, (6.6, -1.2, 4.6), (1.4, 1.2, 0.5))
    return mesh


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


def prop_material():
    mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_Prop", ROOT, ue.Material, ue.MaterialFactoryNew())
    check(mat, "prop material")
    color = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionVertexColor, -320, 0)
    rough = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionConstant, -320, 140)
    rough.set_editor_property("r", 0.78)
    check(ue.MaterialEditingLibrary.connect_material_property(color, "", ue.MaterialProperty.MP_BASE_COLOR), "prop colour")
    check(ue.MaterialEditingLibrary.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "prop roughness")
    errors = ue.MaterialEditingLibrary.recompile_material(mat)
    if errors:
        raise RuntimeError("prop material: " + "\n".join(errors))
    ue.EditorAssetLibrary.save_asset(mat.get_path_name())
    return mat


def land_material():
    mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_ArchipelagoLand", ROOT, ue.Material, ue.MaterialFactoryNew())
    check(mat, "land material")
    world = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionWorldPosition, -980, -80)
    normal = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionPixelNormalWS, -980, 80)
    custom = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionCustom, -620, 0)
    custom.set_editor_property("description", "Sculpted island colour")
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", """
float3 wp = WorldPos;
float3 n = normalize(Normal);
float h = wp.z;
float slope = 1.0 - saturate(n.z);
float nse = sin(wp.x * 0.00071 + wp.y * 0.00053) * cos(wp.y * 0.00047 - wp.x * 0.00029);
float nse2 = sin(wp.x * 0.0021 - wp.y * 0.0017);
float nse3 = sin(wp.x * 0.00033 - wp.y * 0.00041 + 1.7);
float3 sand = float3(0.84, 0.68, 0.40);
float3 wet = float3(0.70, 0.54, 0.32);
float3 grass = float3(0.12, 0.36, 0.10);
float3 grass2 = float3(0.20, 0.46, 0.12);
float3 grass3 = float3(0.16, 0.40, 0.14);
float3 rockA = float3(0.72, 0.48, 0.28);
float3 rockB = float3(0.58, 0.36, 0.22);
float3 rockC = float3(0.80, 0.60, 0.38);
float3 rockD = float3(0.50, 0.32, 0.20);
float3 seaSand = float3(0.76, 0.66, 0.42);
float3 seaRock = float3(0.32, 0.38, 0.32);
float3 deepBed = float3(0.14, 0.20, 0.24);
float3 col = sand;
if (h < -40.0) {
    float rock = saturate(0.38 + 0.55 * nse + 0.32 * slope);
    col = lerp(seaSand, seaRock, rock);
    col = lerp(col, deepBed, saturate((-h - 700.0) / 2600.0));
    col *= 0.92 + 0.08 * nse2;
} else if (h < 190.0) {
    col = lerp(wet, sand, saturate((h + 40.0) / 230.0));
    col = lerp(col, rockC, saturate((slope - 0.28) * 1.6) * 0.45);
} else {
    float warp = 220.0 * nse + 130.0 * nse3 + 80.0 * sin(wp.x * 0.0017 - wp.y * 0.0013);
    float strata = 0.5 + 0.5 * sin((h + warp) * 0.016);
    float patch = saturate(0.5 + 0.5 * nse2);
    float streak = 0.5 + 0.5 * sin(wp.x * 0.0055 + wp.y * 0.0042 + nse);
    float crack = saturate(abs(sin(wp.x * 0.0038 - wp.y * 0.0031 + nse3 * 2.0)) - 0.74) * 3.2;
    float3 rock = lerp(rockB, rockA, strata);
    rock = lerp(rock, rockC, patch * 0.62);
    rock = lerp(rock, rockD, saturate(-nse3) * 0.42);
    rock = lerp(rock, rockA, streak * 0.22);
    rock = lerp(rock, rockD, crack * 0.50);
    rock = lerp(rock, rockD, saturate((slope - 0.42) * 1.3) * 0.28);
    rock *= 0.93 + 0.10 * nse;
    float grassMix = saturate(0.5 + 0.5 * nse);
    float3 turf = lerp(grass, grass2, grassMix);
    turf = lerp(turf, grass3, saturate(0.5 + 0.5 * nse3));
    float cliff = saturate((slope - 0.22) / 0.14);
    col = lerp(turf, rock, cliff);
    col = lerp(sand, col, saturate((h - 140.0) / 80.0));
    col = lerp(col, turf, saturate((0.26 - slope) * 2.0) * saturate((h - 240.0) / 90.0) * 0.28);
}
return col;
""")
    ue.MaterialEditingLibrary.add_custom_input(custom, "WorldPos")
    ue.MaterialEditingLibrary.add_custom_input(custom, "Normal")
    check(ue.MaterialEditingLibrary.connect_material_expressions(world, "", custom, "WorldPos"), "world pos")
    check(ue.MaterialEditingLibrary.connect_material_expressions(normal, "", custom, "Normal"), "normal")
    rough = ue.MaterialEditingLibrary.create_material_expression(mat, ue.MaterialExpressionConstant, -320, 180)
    rough.set_editor_property("r", 0.82)
    check(ue.MaterialEditingLibrary.connect_material_property(custom, "", ue.MaterialProperty.MP_BASE_COLOR), "land colour")
    check(ue.MaterialEditingLibrary.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "land roughness")
    errors = ue.MaterialEditingLibrary.recompile_material(mat)
    if errors:
        raise RuntimeError("land material: " + "\n".join(errors))
    ue.EditorAssetLibrary.save_asset(mat.get_path_name())
    return mat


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


def place_mesh(mesh, label, point, yaw=0.0, scale=1.0, folder="Archipelago", pitch=0.0, roll=0.0):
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


def cluster(mesh, prefix, centres, folder, zmin=1.4, zmax=24.0, max_slope=0.48):
    index = 0
    for cx, cy, count, radius, yaw0, scale0 in centres:
        for i in range(count):
            angle = yaw0 + i * 2.399 + 0.35 * sin(i * 1.7 + cx)
            dist = radius * (0.18 + 0.82 * ((i * 0.37) % 1.0))
            x = cx + dist * cos(angle)
            y = cy + dist * sin(angle * 1.13)
            z = ground_z(x, y)
            if z < zmin or z > zmax or slope_at(x, y) > max_slope:
                continue
            scale = scale0 * (0.82 + 0.28 * ((i * 0.53) % 1.0))
            place_mesh(mesh, "{0}_{1:02d}".format(prefix, index), (x, y, z), (yaw0 * 40.0 + i * 27.0) % 360.0, scale, folder)
            index += 1


def scatter(mesh, prefix, points, folder):
    for i, item in enumerate(points):
        x, y, yaw, scale = item[:4]
        pitch = item[4] if len(item) > 4 else 0.0
        roll = item[5] if len(item) > 5 else 0.0
        z = ground_z(x, y)
        if z < 0.15 and pitch == 0.0:
            continue
        place_mesh(mesh, "{0}_{1:02d}".format(prefix, i), (x, y, max(z, 0.2) - (0.4 if pitch else 0.0)), yaw, scale, folder, pitch, roll)


def look_at(origin, target):
    dx = target[0] - origin[0]
    dy = target[1] - origin[1]
    dz = target[2] - origin[2]
    yaw = atan2(dy, dx) * 180.0 / pi
    pitch = atan2(dz, max(0.01, hypot(dx, dy))) * 180.0 / pi
    return pitch, yaw


def cameras():
    specs = [
        ("Aerial", (0.0, -40.0, 640.0), (8.0, -8.0, 0.0), 60.0),
        ("SailApproach", (-42.0, -156.0, 5.4), (-28.0, 8.0, 16.0), 68.0),
        ("SailMain", (-132.0, -92.0, 5.6), (-36.0, -6.0, 12.0), 64.0),
        ("SailPassage", (28.0, -62.0, 5.0), (78.0, -78.0, 6.0), 68.0),
        ("SailDeep", (-18.0, -278.0, 5.6), (-20.0, -40.0, 12.0), 70.0),
        ("MainShore", (-118.0, -86.0, 5.4), (-62.0, -18.0, 6.0), 62.0),
        ("MainHarbour", (36.0, -62.0, 5.2), (18.0, -22.0, 3.5), 60.0),
        ("ShallowPassage", (62.0, -8.0, 5.6), (96.0, 28.0, 4.0), 68.0),
        ("ShelfToDeep", (4.0, -188.0, 11.0), (0.0, -36.0, 2.0), 66.0),
        ("CliffBand", (-8.0, 122.0, 9.2), (-18.0, 42.0, 16.0), 58.0),
        ("Vegetation", (8.0, -78.0, 6.6), (-28.0, 4.0, 14.0), 56.0),
        ("IsleA", (98.0, 18.0, 5.4), (118.0, 74.0, 12.0), 64.0),
        ("IsleB", (42.0, -62.0, 5.2), (92.0, -102.0, 5.5), 64.0),
        ("SilhouetteNorth", (-18.0, 168.0, 8.4), (-28.0, 20.0, 18.0), 58.0),
        ("SilhouetteEast", (128.0, -18.0, 7.6), (-10.0, 8.0, 16.0), 58.0),
        ("SilhouetteWest", (-168.0, 18.0, 7.8), (-40.0, 10.0, 16.0), 58.0),
        ("CliffClose", (-28.0, 108.0, 8.2), (-30.0, 70.0, 10.0), 54.0),
        ("BeachCove", (48.0, -78.0, 5.0), (18.0, -28.0, 3.0), 60.0),
        ("WaterSail", (-42.0, -156.0, 4.2), (-20.0, -40.0, 1.0), 70.0),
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
    sun = spawn(ue.DirectionalLight, "Sun", (0, 0, 40), -118, -46)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=10.4, atmosphere_sun_light=True, light_source_angle=1.8))
    light.set_light_color(ue.LinearColor(1.0, 0.93, 0.82, 1.0))
    spawn(ue.SkyAtmosphere, "Sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 20))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=1.35))
    fog = spawn(ue.ExponentialHeightFog, "Haze", (0, 0, 0))
    fog_comp = fog.get_component_by_class(ue.ExponentialHeightFogComponent)
    if fog_comp:
        fog_comp.set_editor_properties(dict(fog_density=0.0048, fog_height_falloff=0.20))
    volume = spawn(ue.PostProcessVolume, "Fixed exposure", (0, 0, 12))
    settings = ue.PostProcessSettings()
    for name, value in (
        ("auto_exposure_min_brightness", 0.62),
        ("auto_exposure_max_brightness", 0.62),
        ("auto_exposure_bias", 0.08),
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
        if os.environ.get("ARCHIPELAGO02_REBUILD") != "1" and "--rebuild" not in sys.argv:
            raise RuntimeError("Refusing to replace assets in " + ROOT)
        check(ue.EditorAssetLibrary.delete_directory(ROOT), "clear previous Prototype 02 assets")

    SAVED.mkdir(parents=True, exist_ok=True)
    height_path = write_heightmap()
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new archipelago map")
    land = land_material()
    props = prop_material()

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
    landscape.set_actor_label("Landscape | Archipelago")
    landscape.set_folder_path("Archipelago")
    landscape_sub.import_heightmap_from_file(landscape, "Layer", str(height_path), False, False)

    zone = spawn(ue.WaterZone, "Water | Zone", (0, 0, 0))
    zone.set_folder_path("Water")
    zone.set_editor_property("zone_extent", ue.Vector2D(ZONE_EXTENT, ZONE_EXTENT))
    mesh = zone.get_editor_property("water_mesh")
    mesh.set_editor_property("far_distance_material", far_mi)
    mesh.set_editor_property("far_distance_mesh_extent", 4000000.0)
    zone.set_far_mesh_material(far_mi)
    zone.set_editor_property("render_target_resolution", ue.IntPoint(4096, 4096))

    ocean = spawn(ue.WaterBodyOcean, "Water | Ocean", (0, 0, 0))
    ocean.set_folder_path("Water")
    ocean_comp = apply_ocean(ocean, ocean_mi, lod_mi)
    coast = []
    hole_x, hole_y, hole_r = 49200.0, 49200.0, 350.0
    for i in range(8):
        angle = 2.0 * pi * i / 8.0
        coast.append((hole_x + hole_r * cos(angle), hole_y + hole_r * sin(angle), 0.0))
    spline = ocean_comp.get_water_spline()
    spline.set_spline_points([ue.Vector(x, y, z) for x, y, z in coast], ue.SplineCoordinateSpace.LOCAL, True)
    spline.k2_synchronize_and_broadcast_data_change()
    ocean_comp.set_editor_property("collision_extents", ue.Vector(ZONE_EXTENT * 0.5, ZONE_EXTENT * 0.5, 12000.0))
    ocean_comp.set_editor_property("ocean_extents", ue.Vector2D(ZONE_EXTENT, ZONE_EXTENT))
    if hasattr(ocean_comp, "fill_water_zone_with_ocean"):
        ocean_comp.fill_water_zone_with_ocean()

    palm = bake("Palm", palm_mesh(False), props)
    palm_tall = bake("PalmTall", palm_mesh(True), props)
    broadleaf = bake("Broadleaf", broadleaf_mesh(), props)
    bush = bake("Bush", bush_mesh(), props)
    shrub = bake("Shrub", shrub_mesh(), props)
    rock = bake("Rock", rock_mesh(), props)
    cliffrock = bake("CliffRock", cliffrock_mesh(), props)
    stack = bake("SeaStack", seastack_mesh(), props)
    hut = bake("Hut", hut_mesh(), props)
    dock = bake("Dock", dock_mesh(), props)
    tower = bake("Tower", tower_mesh(), props)

    cluster(palm, "PalmGroveA", [(-54.0, 6.0, 8, 8.5, 0.4, 1.08), (-46.0, 14.0, 6, 6.5, 1.2, 0.98), (-62.0, -4.0, 5, 6.0, 0.9, 1.02)], "MainIsland/Vegetation", zmax=22.0)
    cluster(palm_tall, "PalmGroveB", [(-34.0, 16.0, 7, 7.0, 0.8, 1.10), (-16.0, 14.0, 6, 6.0, 2.1, 1.14), (-8.0, 4.0, 4, 5.0, 1.4, 1.00)], "MainIsland/Vegetation", zmax=22.0)
    cluster(broadleaf, "BroadleafA", [(-40.0, -4.0, 6, 7.0, 0.3, 1.04), (-22.0, 6.0, 5, 5.5, 1.6, 0.96), (-50.0, 18.0, 4, 5.0, 0.7, 0.90)], "MainIsland/Vegetation", zmax=22.0)
    cluster(bush, "BushMain", [(-50.0, 2.0, 7, 6.5, 0.5, 1.14), (-30.0, 10.0, 6, 6.0, 1.4, 1.06), (-14.0, 4.0, 5, 5.5, 2.2, 1.00), (-58.0, 10.0, 4, 4.5, 0.8, 0.94)], "MainIsland/Vegetation", zmax=20.0)
    cluster(shrub, "ShrubMain", [(-46.0, -2.0, 9, 8.0, 0.2, 1.08), (-24.0, 0.0, 8, 7.0, 1.1, 1.00), (-8.0, 10.0, 6, 5.5, 2.0, 0.94), (-58.0, 16.0, 5, 5.0, 0.7, 0.90), (-36.0, 8.0, 5, 5.0, 1.8, 0.92)], "MainIsland/Vegetation", zmin=1.2, zmax=20.0)
    cluster(palm, "PalmB", [(88.0, -100.0, 6, 8.0, 0.4, 1.02), (100.0, -108.0, 4, 5.5, 1.5, 0.94)], "SmallIsland02/Vegetation", zmax=10.0)
    cluster(bush, "BushB", [(92.0, -98.0, 5, 6.0, 0.6, 1.04)], "SmallIsland02/Vegetation", zmax=10.0)
    cluster(shrub, "ShrubB", [(84.0, -104.0, 5, 6.5, 0.3, 0.96), (104.0, -100.0, 4, 5.0, 1.2, 0.90)], "SmallIsland02/Vegetation", zmax=10.0)
    cluster(shrub, "ShrubA", [(116.0, 72.0, 4, 5.0, 0.4, 0.78)], "SmallIsland01/Vegetation", zmin=2.0, zmax=18.0, max_slope=0.40)

    scatter(rock, "RockMain", [
        (-78.0, 22.0, 20, 1.35), (8.0, -34.0, 40, 1.15), (-88.0, -8.0, 200, 1.25),
        (28.0, 18.0, 90, 1.05), (-8.0, -36.0, 15, 1.10), (42.0, -8.0, 160, 1.20),
        (18.0, -28.0, 70, 1.00), (-62.0, -30.0, 110, 1.18),
    ], "MainIsland/Rocks")
    scatter(cliffrock, "CliffRock", [
        (-54.0, 69.0, 25, 0.95, 2.0, -3.0), (-42.0, 69.5, 80, 1.05, 3.0, 2.0),
        (-30.0, 70.0, 140, 0.92, 2.0, -2.0), (-18.0, 70.0, 200, 1.00, 3.0, 3.0),
        (-6.0, 69.5, 40, 0.90, 2.0, -2.0), (4.0, 63.5, 95, 0.96, 3.0, 2.0),
        (-106.0, 16.0, 15, 1.00, 3.0, 3.0), (-102.0, 0.0, 70, 0.92, 2.0, -3.0),
        (-102.0, -12.0, 130, 0.98, 2.0, 2.0), (48.0, 4.0, 40, 0.94, 3.0, -2.0),
        (42.0, -6.0, 180, 0.88, 2.0, 3.0), (24.0, 50.0, 55, 0.90, 2.0, -2.0),
        (-70.0, 65.0, 110, 0.86, 3.0, 2.0), (-90.0, 26.0, 20, 0.92, 3.0, -2.0),
    ], "MainIsland/Rocks")
    scatter(rock, "RockA", [
        (104.0, 56.0, 10, 1.25), (134.0, 74.0, 70, 1.35), (110.0, 94.0, 130, 1.15),
        (138.0, 66.0, 190, 1.10), (116.0, 52.0, 50, 1.05), (128.0, 90.0, 80, 1.12),
    ], "SmallIsland01/Rocks")
    scatter(rock, "RockB", [
        (118.0, -96.0, 30, 1.10), (70.0, -90.0, 90, 0.95), (80.0, -112.0, 40, 0.88),
    ], "SmallIsland02/Rocks")

    place_mesh(stack, "Landmark | Sea Stack", (46.0, 48.0, ground_z(46.0, 48.0) - 1.2), 25.0, 1.15, "Landmarks")
    place_mesh(tower, "Landmark | Tower", (-12.0, 36.0, max(ground_z(-12.0, 36.0), 8.0)), 12.0, 1.0, "Landmarks")
    harbour_z = max(ground_z(18.0, -22.0), 0.8)
    place_mesh(hut, "Harbour | Hut A", (16.0, -18.0, harbour_z), 28.0, 1.0, "Landmarks/Harbour")
    place_mesh(hut, "Harbour | Hut B", (20.0, -16.0, max(ground_z(20.0, -16.0), 0.8)), -18.0, 0.90, "Landmarks/Harbour")
    place_mesh(dock, "Harbour | Dock", (24.0, -44.0, 0.15), 18.0, 1.08, "Landmarks/Harbour")

    boat_cls = ue.load_class(None, TERN)
    check(boat_cls, "BP_Rowboat class")
    boat = spawn(boat_cls, "Tern scale reference", (12.0, -62.0, 0.4), 42.0)
    boat.set_folder_path("Scale")

    lighting()
    for label, point, pitch, yaw, fov in cameras():
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_folder_path("Cameras")
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "SailApproach":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    start = spawn(ue.PlayerStart, "Player start", (10.0, -66.0, 1.2), 42.0)
    start.set_folder_path("Scale")

    ue.get_editor_subsystem(ue.EditorActorSubsystem).select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "save archipelago content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save archipelago map")
    ue.log("Archipelago02 built: " + LEVEL)


if __name__ == "__main__":
    build()
