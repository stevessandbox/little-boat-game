"""Build the isolated Archipelago Prototype 01 map. Never write protected maps."""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import os
import struct
import sys
import zlib

import unreal as ue

ROOT = "/Game/Archipelago/Prototype01"
LEVEL = ROOT + "/L_Archipelago_01"
PROTECTED = (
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
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "Archipelago" / "Prototype01"

LANDSCAPE_COMPONENTS = 8
LANDSCAPE_SECTIONS = 2
LANDSCAPE_QUADS = 63
LANDSCAPE_SCALE = 100.0
LANDSCAPE_RES = LANDSCAPE_COMPONENTS * LANDSCAPE_SECTIONS * LANDSCAPE_QUADS + 1
LANDSCAPE_HALF_CM = (LANDSCAPE_RES - 1) * LANDSCAPE_SCALE * 0.5
ZONE_EXTENT = 100800.0

OCEAN_MAT = "/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean"
OCEAN_LOD = "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD"
UNDERWATER = "/Water/Materials/PostProcessing/M_UnderWater_PostProcess_Volume.M_UnderWater_PostProcess_Volume"
WATER_INFO = "/Water/Materials/WaterInfo/DrawWaterInfo.DrawWaterInfo"
FAR_MESH = "/Water/Materials/WaterSurface/Water_FarMesh.Water_FarMesh"
HLOD = "/Water/Materials/HLOD/HLODWater.HLODWater"
OCEAN_WAVES = "/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean"
TERN = "/Game/BoatFactory/Tern/BP_Rowboat.BP_Rowboat_C"

MAIN = dict(cx=-28.0, cy=8.0, rx=86.0, ry=62.0, peak=36.0, warp=0.72)
ISLE_A = dict(cx=118.0, cy=74.0, rx=32.0, ry=26.0, peak=24.0, warp=2.15)
ISLE_B = dict(cx=92.0, cy=-102.0, rx=52.0, ry=32.0, peak=11.5, warp=2.95)


def check(result, operation):
    if not result:
        raise RuntimeError("Archipelago: " + operation)
    return result


def vector(point):
    return ue.Vector(*(v * 100.0 for v in point))


def spawn(kind, label, point, yaw=0.0, pitch=0.0):
    actor = check(
        ue.get_editor_subsystem(ue.EditorActorSubsystem).spawn_actor_from_class(
            kind, vector(point), ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw)),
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


def n2(x, y):
    return (
        sin(x * 0.071 + y * 0.043) * cos(y * 0.053 - x * 0.029)
        + 0.55 * sin(x * 0.131 - y * 0.117)
        + 0.28 * cos(x * 0.27 + y * 0.19)
    )


def island_radius(island, x, y):
    dx = (x - island["cx"]) / island["rx"]
    dy = (y - island["cy"]) / island["ry"]
    radius = hypot(dx, dy)
    angle = atan2(dy, dx)
    warp = island["warp"]
    edge = 1.0 + 0.24 * sin(angle * 3.0 + warp) + 0.13 * cos(angle * 5.0 - warp * 1.4)
    edge += 0.08 * sin(angle * 7.0 + warp * 0.6)
    edge += 0.05 * cos(angle * 2.0 - warp)
    return radius / max(0.68, edge)


def island_height(island, x, y, cliff_bias):
    t = island_radius(island, x, y)
    if t >= 1.0:
        return None
    inland = 1.0 - t
    beach = min(1.0, inland / 0.24)
    # Keep a readable beach ring, then lift a chunky inland spine rather than a dome.
    rise = inland ** 0.64
    height = -70.0 + 200.0 * beach + island["peak"] * 100.0 * rise
    ridge = abs(sin((x - island["cx"]) * 0.036 + cliff_bias) * cos((y - island["cy"]) * 0.029 - cliff_bias * 0.7))
    height += (260.0 + 10.0 * island["peak"]) * ridge * (inland ** 0.75)
    knoll = max(0.0, 1.0 - hypot(
        (x - island["cx"] - island["rx"] * 0.12) / (island["rx"] * 0.36),
        (y - island["cy"] + island["ry"] * 0.10) / (island["ry"] * 0.32)))
    height += island["peak"] * 32.0 * knoll
    height += 150.0 * n2(x * 0.42, y * 0.42) * inland
    height += 70.0 * n2(x * 1.15, y * 1.15) * inland
    angle = atan2(y - island["cy"], x - island["cx"])
    cliff = max(0.0, cos(angle - cliff_bias))
    cove = max(0.0, cos(angle - cliff_bias + 2.2))
    if t > 0.40:
        height += cliff * 780.0 * ((t - 0.40) / 0.60) ** 0.52
    if t > 0.70:
        height -= cove * 240.0
        height -= (1.0 - cliff) * 110.0
    if t > 0.80:
        height = min(height, 70.0 + 380.0 * (1.0 - t) / 0.20)
    return height


def segment_distance(x, y, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    length2 = vx * vx + vy * vy
    t = 0.0 if length2 < 1e-6 else max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / length2))
    return hypot(x - (ax + vx * t), y - (ay + vy * t))


def shelf_field(x, y):
    main = hypot((x - MAIN["cx"]) / 168.0, (y - MAIN["cy"]) / 148.0)
    a = hypot((x - ISLE_A["cx"]) / 92.0, (y - ISLE_A["cy"]) / 84.0)
    b = hypot((x - ISLE_B["cx"]) / 108.0, (y - ISLE_B["cy"]) / 90.0)
    link_a = segment_distance(x, y, MAIN["cx"], MAIN["cy"], ISLE_A["cx"], ISLE_A["cy"]) / 58.0
    link_b = segment_distance(x, y, MAIN["cx"], MAIN["cy"], ISLE_B["cx"], ISLE_B["cy"]) / 62.0
    field = min(main, a, b, link_a, link_b)
    field += 0.07 * n2(x * 0.35, y * 0.35)
    return field


def height_cm(x_m, y_m):
    land = None
    for island, bias in ((MAIN, 2.3), (ISLE_A, -0.4), (ISLE_B, 0.9)):
        value = island_height(island, x_m, y_m, bias)
        if value is not None:
            land = value if land is None else max(land, value)
    if land is not None:
        harbour = hypot((x_m - 20.0) / 20.0, (y_m + 20.0) / 15.0)
        if harbour < 1.0:
            terrace = 95.0 + 55.0 * harbour
            land = land * harbour + terrace * (1.0 - harbour)
        return land

    field = shelf_field(x_m, y_m)
    noise = n2(x_m, y_m)
    if field < 1.0:
        depth = 140.0 + 240.0 * field + 55.0 * noise
        # Sandbars and shallow bowls keep the inner water from reading as a flat plate.
        depth += 45.0 * sin(x_m * 0.09) * cos(y_m * 0.08)
        depth += 30.0 * n2(x_m * 1.6, y_m * 1.6)
        if 0.38 < field < 0.68:
            depth -= 55.0
        return -max(80.0, depth)

    if field < 1.62:
        t = (field - 1.0) / 0.62
        t = t * t * (3.0 - 2.0 * t)
        shallow = 280.0 + 80.0 * noise
        deep = 3400.0 + 700.0 * t
        return -(shallow + (deep - shallow) * t)

    extra = min(1.0, (field - 1.62) / 1.4)
    return -(4100.0 + 900.0 * extra + 80.0 * noise)


def write_heightmap():
    samples = []
    land = shelf = deep = 0
    min_h = 1e9
    max_h = -1e9
    for j in range(LANDSCAPE_RES):
        y_m = -LANDSCAPE_HALF_CM / 100.0 + j * LANDSCAPE_SCALE / 100.0
        for i in range(LANDSCAPE_RES):
            x_m = -LANDSCAPE_HALF_CM / 100.0 + i * LANDSCAPE_SCALE / 100.0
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
        points.append((cx + rx * cos(angle), cy + ry * sin(angle), z))
    return points


def palm_mesh():
    mesh = Mesh()
    bark = (0.42, 0.26, 0.14)
    leaf = (0.16, 0.46, 0.14)
    leaf2 = (0.24, 0.54, 0.16)
    mesh.loft(bark, [
        ring(0, 0, 0.0, 0.30, 0.30, 7),
        ring(0.10, 0.04, 2.5, 0.23, 0.23, 7),
        ring(0.18, 0.06, 5.2, 0.16, 0.16, 7),
        ring(0.22, 0.08, 6.5, 0.12, 0.12, 7),
    ])
    crown = (0.22, 0.08, 6.4)
    for i in range(9):
        angle = i * 2.0 * pi / 9.0 + 0.18
        mesh.frond(leaf if i % 2 == 0 else leaf2, crown, angle, 2.7 + 0.22 * (i % 2), 0.40, 0.72 + 0.10 * (i % 3))
    mesh.loft((0.34, 0.22, 0.10), [ring(0.22, 0.08, 6.15, 0.30, 0.30, 6), ring(0.22, 0.08, 6.62, 0.12, 0.12, 6)])
    return mesh


def bush_mesh():
    mesh = Mesh()
    mesh.loft((0.16, 0.40, 0.14), [
        ring(0, 0, 0.0, 1.25, 1.10, 8),
        ring(0.10, -0.08, 0.85, 1.55, 1.35, 8),
        ring(-0.06, 0.08, 1.7, 1.15, 1.00, 8),
        ring(0, 0, 2.35, 0.42, 0.36, 8),
    ])
    mesh.loft((0.24, 0.50, 0.16), [ring(0.95, 0.40, 0.12, 0.78, 0.68, 7), ring(1.00, 0.36, 1.25, 0.48, 0.42, 7)])
    mesh.loft((0.20, 0.46, 0.13), [ring(-0.82, -0.30, 0.08, 0.64, 0.56, 6), ring(-0.84, -0.26, 1.10, 0.38, 0.34, 6)])
    return mesh


def rock_mesh():
    mesh = Mesh()
    mesh.loft((0.56, 0.42, 0.30), [
        ring(0, 0, 0.0, 1.8, 1.4, 6, 0.2),
        ring(0.2, -0.15, 1.0, 2.1, 1.5, 6, 0.55),
        ring(-0.15, 0.18, 2.1, 1.3, 1.05, 6, 0.95),
        ring(0.08, 0.04, 3.1, 0.55, 0.42, 6, 1.2),
    ])
    mesh.loft((0.48, 0.36, 0.26), [
        ring(1.1, -0.6, 0.0, 0.9, 0.7, 5, 0.4),
        ring(1.2, -0.55, 1.3, 0.55, 0.45, 5, 0.8),
    ])
    return mesh


def seastack_mesh():
    mesh = Mesh()
    mesh.loft((0.58, 0.40, 0.28), [
        ring(0, 0, -2.5, 4.2, 3.4, 7, 0.1),
        ring(0.3, -0.2, 2.0, 3.6, 3.0, 7, 0.4),
        ring(-0.2, 0.25, 7.5, 3.1, 2.6, 7, 0.8),
        ring(0.15, 0.1, 12.5, 2.4, 2.1, 7, 1.1),
        ring(0.0, 0.0, 16.0, 1.3, 1.1, 7, 1.4),
    ])
    return mesh


def hut_mesh():
    mesh = Mesh()
    mesh.box((0.74, 0.60, 0.40), (0, 0, 1.7), (5.4, 4.4, 3.4))
    mesh.loft((0.55, 0.22, 0.16), [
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
    stone = (0.62, 0.52, 0.40)
    dark = (0.40, 0.32, 0.26)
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
    rough.set_editor_property("r", 0.82)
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
    custom.set_editor_property("description", "Stylised island colour bands")
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("code", """
float3 wp = WorldPos;
float3 n = normalize(Normal);
float h = wp.z;
float slope = 1.0 - saturate(n.z);
float nse = sin(wp.x * 0.00071 + wp.y * 0.00053) * cos(wp.y * 0.00047 - wp.x * 0.00029);
float nse2 = sin(wp.x * 0.0021 - wp.y * 0.0017);
float3 sand = float3(0.88, 0.76, 0.52);
float3 wet = float3(0.74, 0.62, 0.42);
float3 grass = float3(0.18, 0.42, 0.14);
float3 grass2 = float3(0.28, 0.52, 0.16);
float3 cliff0 = float3(0.74, 0.48, 0.30);
float3 cliff1 = float3(0.54, 0.32, 0.22);
float3 cliff2 = float3(0.82, 0.68, 0.48);
float3 cliff3 = float3(0.62, 0.40, 0.26);
float3 seaSand = float3(0.78, 0.70, 0.46);
float3 seaRock = float3(0.34, 0.40, 0.34);
float3 deepBed = float3(0.16, 0.22, 0.24);
float3 col = sand;
if (h < -40.0) {
    float rock = saturate(0.38 + 0.55 * nse + 0.32 * slope);
    col = lerp(seaSand, seaRock, rock);
    col = lerp(col, deepBed, saturate((-h - 700.0) / 2600.0));
    col *= 0.92 + 0.08 * nse2;
} else if (h < 210.0) {
    col = lerp(wet, sand, saturate((h + 40.0) / 250.0));
} else if (slope > 0.34) {
    float band = frac((h + 50.0 * nse) / 240.0);
    col = cliff0;
    if (band > 0.25) col = cliff1;
    if (band > 0.50) col = cliff2;
    if (band > 0.75) col = cliff3;
    col = lerp(col, sand, saturate((0.40 - slope) * 2.2));
} else {
    col = lerp(grass, grass2, saturate(0.5 + 0.5 * nse));
    col = lerp(sand, col, saturate((h - 160.0) / 120.0));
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
    errors = ue.MaterialEditingLibrary.recompile_material(mat)
    if errors:
        raise RuntimeError("land material: " + "\n".join(errors))
    ue.EditorAssetLibrary.save_asset(mat.get_path_name())
    return mat


def place_mesh(mesh, label, point, yaw=0.0, scale=1.0, folder="Archipelago"):
    actor = spawn(ue.StaticMeshActor, label, point, yaw)
    actor.set_folder_path(folder)
    actor.set_actor_scale3d(ue.Vector(scale, scale, scale))
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_mobility(ue.ComponentMobility.STATIC)
    return actor


def ground_z(x, y):
    return height_cm(x, y) / 100.0


def scatter(mesh, prefix, points, folder):
    for i, (x, y, yaw, scale) in enumerate(points):
        z = ground_z(x, y)
        if z < 0.4:
            continue
        place_mesh(mesh, "{0}_{1:02d}".format(prefix, i), (x, y, z), yaw, scale, folder)


def look_at(origin, target):
    dx = target[0] - origin[0]
    dy = target[1] - origin[1]
    dz = target[2] - origin[2]
    yaw = atan2(dy, dx) * 180.0 / pi
    pitch = atan2(dz, max(0.01, hypot(dx, dy))) * 180.0 / pi
    return pitch, yaw


def cameras():
    specs = [
        ("Aerial", (0.0, -40.0, 640.0), (10.0, -10.0, 0.0), 60.0),
        ("SailApproach", (-42.0, -156.0, 5.4), (-28.0, 8.0, 14.0), 68.0),
        ("SailMain", (-132.0, -92.0, 5.6), (-36.0, -6.0, 10.0), 64.0),
        ("SailPassage", (28.0, -62.0, 5.0), (78.0, -78.0, 6.0), 68.0),
        ("SailDeep", (-18.0, -278.0, 5.6), (-20.0, -40.0, 10.0), 70.0),
        ("MainShore", (-118.0, -86.0, 5.4), (-62.0, -22.0, 4.0), 62.0),
        ("MainHarbour", (34.0, -58.0, 5.2), (20.0, -20.0, 3.5), 60.0),
        ("ShallowPassage", (62.0, -8.0, 5.6), (96.0, 28.0, 4.0), 68.0),
        ("ShelfToDeep", (4.0, -188.0, 11.0), (0.0, -36.0, 2.0), 66.0),
        ("CliffBand", (-6.0, 118.0, 8.8), (-18.0, 46.0, 12.0), 58.0),
        ("Vegetation", (-138.0, -28.0, 6.6), (-40.0, 16.0, 18.0), 58.0),
        ("IsleA", (98.0, 18.0, 5.4), (118.0, 74.0, 10.0), 64.0),
        ("IsleB", (42.0, -62.0, 5.2), (92.0, -102.0, 5.5), 64.0),
        ("TowerSilhouette", (-110.0, -40.0, 6.2), (-12.0, 36.0, 28.0), 58.0),
        ("SeaStack", (8.0, 92.0, 5.8), (46.0, 48.0, 8.0), 56.0),
    ]
    views = []
    for label, origin, target, fov in specs:
        pitch, yaw = look_at(origin, target)
        views.append((label, origin, pitch, yaw, fov))
    return views


def apply_ocean_defaults(body):
    component = body.get_water_body_component()
    component.set_water_material(load_asset(OCEAN_MAT))
    component.set_water_static_mesh_material(load_asset(OCEAN_LOD))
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
    sun = spawn(ue.DirectionalLight, "Sun", (0, 0, 40), -118, -48)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=8.2, atmosphere_sun_light=True, light_source_angle=2.2))
    light.set_light_color(ue.LinearColor(1.0, 0.95, 0.86, 1.0))
    spawn(ue.SkyAtmosphere, "Sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 20))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=3.0))
    fog = spawn(ue.ExponentialHeightFog, "Haze", (0, 0, 0))
    fog_comp = fog.get_component_by_class(ue.ExponentialHeightFogComponent)
    if fog_comp:
        fog_comp.set_editor_properties(dict(fog_density=0.006, fog_height_falloff=0.22))


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if ue.EditorAssetLibrary.does_directory_exist(ROOT) and ue.EditorAssetLibrary.list_assets(ROOT, recursive=True):
        if os.environ.get("ARCHIPELAGO_REBUILD") != "1" and "--rebuild" not in sys.argv:
            raise RuntimeError("Refusing to replace assets in " + ROOT)
        check(ue.EditorAssetLibrary.delete_directory(ROOT), "clear previous archipelago assets")

    SAVED.mkdir(parents=True, exist_ok=True)
    height_path = write_heightmap()
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new archipelago map")
    land = land_material()
    props = prop_material()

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
    mesh.set_editor_property("far_distance_material", load_asset(FAR_MESH))
    mesh.set_editor_property("far_distance_mesh_extent", 4000000.0)
    zone.set_far_mesh_material(load_asset(FAR_MESH))
    zone.set_editor_property("render_target_resolution", ue.IntPoint(4096, 4096))

    ocean = spawn(ue.WaterBodyOcean, "Water | Ocean", (0, 0, 0))
    ocean.set_folder_path("Water")
    ocean_comp = apply_ocean_defaults(ocean)
    # Ocean spline is a hole in the water-info mesh. A coast-sized loop left the
    # inner archipelago dry, so the hole sits outside the landscape and Water Info
    # clipping against the authored terrain defines the island shores.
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

    palm = bake("Palm", palm_mesh(), props)
    bush = bake("Bush", bush_mesh(), props)
    rock = bake("Rock", rock_mesh(), props)
    stack = bake("SeaStack", seastack_mesh(), props)
    hut = bake("Hut", hut_mesh(), props)
    dock = bake("Dock", dock_mesh(), props)
    tower = bake("Tower", tower_mesh(), props)

    scatter(palm, "PalmMain", [
        (-54, 18, 20, 1.12), (-48, 26, 80, 0.96), (-40, 30, 140, 1.18),
        (-32, 28, 200, 0.92), (-22, 24, 40, 1.06), (-44, 8, 260, 1.14),
        (-34, 4, 310, 0.98), (-24, 12, 10, 1.08), (-52, 6, 170, 0.88),
        (-14, 18, 70, 0.94), (-38, 20, 120, 1.16), (-28, -2, 250, 0.90),
        (-46, 22, 190, 1.02), (-20, 34, 30, 0.86), (-6, 10, 160, 0.92),
        (-36, 14, 55, 1.04), (-18, 6, 95, 0.88), (-42, 0, 215, 1.10),
        (-10, 26, 145, 0.84), (-30, 34, 25, 0.98), (-50, 14, 175, 1.06),
        (-16, -4, 285, 0.90), (2, 16, 65, 0.82), (-26, 20, 135, 1.00),
    ], "MainIsland/Vegetation")
    scatter(bush, "BushMain", [
        (-50, 14, 0, 1.18), (-40, 22, 40, 0.96), (-28, 18, 80, 1.08),
        (-16, 28, 120, 0.90), (-34, 10, 200, 1.20), (-8, 14, 250, 0.98),
        (-44, 28, 70, 1.10), (-22, 8, 150, 0.92), (-12, 20, 20, 1.04),
        (-32, 0, 280, 0.88), (-46, 4, 110, 1.02), (-18, 14, 190, 0.94),
        (-36, 26, 30, 1.12), (-6, 4, 240, 0.86), (-24, 30, 75, 1.00),
    ], "MainIsland/Vegetation")
    scatter(palm, "PalmB", [
        (82, -96, 15, 1.00), (94, -110, 70, 1.10), (106, -96, 130, 0.92),
        (76, -108, 200, 1.04), (90, -92, 40, 0.88), (100, -102, 180, 1.12),
        (112, -108, 95, 0.94), (86, -104, 55, 0.90), (98, -98, 160, 1.06),
        (108, -100, 25, 0.86),
    ], "SmallIsland02/Vegetation")
    scatter(bush, "BushB", [
        (88, -100, 10, 1.08), (98, -96, 50, 0.94), (82, -106, 90, 1.14),
        (104, -104, 140, 0.90), (94, -108, 210, 1.02), (90, -94, 170, 0.96),
        (102, -110, 80, 1.00),
    ], "SmallIsland02/Vegetation")
    scatter(bush, "BushA", [
        (114, 70, 0, 0.78), (122, 78, 40, 0.70), (118, 80, 90, 0.66),
    ], "SmallIsland01/Vegetation")
    scatter(rock, "RockMain", [
        (-6, 52, 20, 1.3), (8, 46, 80, 1.1), (-18, 56, 140, 1.5),
        (18, 28, 200, 1.0), (-62, -18, 40, 1.2),
    ], "MainIsland/Rocks")
    scatter(rock, "RockA", [
        (108, 68, 10, 1.4), (126, 80, 70, 1.6), (114, 86, 130, 1.2),
        (130, 66, 190, 1.1),
    ], "SmallIsland01/Rocks")
    scatter(rock, "RockB", [
        (118, -96, 30, 1.1), (70, -90, 90, 0.9),
    ], "SmallIsland02/Rocks")

    place_mesh(stack, "Landmark | Sea Stack", (46.0, 48.0, ground_z(46.0, 48.0) - 1.2), 25.0, 1.15, "Landmarks")
    place_mesh(tower, "Landmark | Tower", (-12.0, 36.0, max(ground_z(-12.0, 36.0), 8.0)), 12.0, 1.0, "Landmarks")
    harbour_z = max(ground_z(18.0, -22.0), 0.8)
    place_mesh(hut, "Harbour | Hut A", (16.0, -18.0, harbour_z), 28.0, 1.0, "Landmarks/Harbour")
    place_mesh(hut, "Harbour | Hut B", (20.0, -16.0, max(ground_z(20.0, -16.0), 0.8)), -18.0, 0.90, "Landmarks/Harbour")
    place_mesh(dock, "Harbour | Dock", (22.0, -32.0, 0.15), 18.0, 1.08, "Landmarks/Harbour")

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
    ue.log("Archipelago built: " + LEVEL)


if __name__ == "__main__":
    build()
