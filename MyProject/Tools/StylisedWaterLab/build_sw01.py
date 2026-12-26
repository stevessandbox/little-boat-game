"""Build the isolated SW01 stylised water map. Does not modify NativeWaterLab or WaterLab."""
from pathlib import Path
import math

import unreal as ue


ROOT = "/Game/StylisedWaterLab"
LEVEL = ROOT + "/L_SW01_StylisedWater"
PLANE = "/Engine/BasicShapes/Plane"
SPHERE = "/Engine/BasicShapes/Sphere"
CUBE = "/Engine/BasicShapes/Cube"
CYLINDER = "/Engine/BasicShapes/Cylinder"
CONE = "/Engine/BasicShapes/Cone"
REPORT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "StylisedWaterLab_SW01" / "build_sw01.txt"

assets = ue.EditorAssetLibrary
materials = ue.MaterialEditingLibrary
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def check(result, operation):
    if not result:
        raise RuntimeError("SW01: " + operation + " failed")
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


def look_at(camera, target):
    camera.set_actor_rotation(ue.MathLibrary.find_look_at_rotation(
        camera.get_actor_location(), vector_m(target)), False)


def new_asset(name, asset_type, factory):
    return check(ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT, asset_type, factory), name)


def node(material, expression, x, y, **properties):
    result = check(materials.create_material_expression(material, expression, x, y),
                   expression.__name__)
    if properties:
        result.set_editor_properties(properties)
    return result


def connect(source, destination, pin):
    check(materials.connect_material_expressions(source, "", destination, pin), pin)


def finish(material, source, output):
    check(materials.connect_material_property(source, "", output), str(output))
    errors = materials.recompile_material(material)
    if errors:
        raise RuntimeError(f"{material.get_name()}: " + "\n".join(errors))
    assets.save_loaded_asset(material)
    return material


def scalar(material, name, value, x, y):
    return node(material, ue.MaterialExpressionScalarParameter, x, y,
                parameter_name=name, default_value=value)


def vector_param(material, name, rgb, x, y):
    return node(material, ue.MaterialExpressionVectorParameter, x, y,
                parameter_name=name, default_value=ue.LinearColor(*rgb, 1.0))


def solid_material(name, colour, roughness):
    material = new_asset(name, ue.Material, ue.MaterialFactoryNew())
    colour_node = node(material, ue.MaterialExpressionConstant3Vector, -320, 0,
                       constant=ue.LinearColor(*colour, 1.0))
    rough = node(material, ue.MaterialExpressionConstant, -320, 140, r=roughness)
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), name + " roughness")
    return finish(material, colour_node, ue.MaterialProperty.MP_BASE_COLOR)


def vertex_material(name, roughness):
    material = new_asset(name, ue.Material, ue.MaterialFactoryNew())
    colour = node(material, ue.MaterialExpressionVertexColor, -360, -40)
    rough = node(material, ue.MaterialExpressionConstant, -360, 140, r=roughness)
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), name + " roughness")
    return finish(material, colour, ue.MaterialProperty.MP_BASE_COLOR)


def island_material():
    material = new_asset("M_SW01_Island", ue.Material, ue.MaterialFactoryNew())
    colour = node(material, ue.MaterialExpressionVertexColor, -980, -80)
    world = node(material, ue.MaterialExpressionWorldPosition, -980, 80)
    time_node = node(material, ue.MaterialExpressionTime, -980, 240)
    shaded = node(material, ue.MaterialExpressionCustom, -520, 0,
                  description="Wet sand and shoreline foam",
                  output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float3 base = VertexColour.rgb;
float z = WorldPos.z;
float wet = 1.0 - smoothstep(8.0, 58.0, z);
float sand = saturate((base.r - base.b) * 2.4);
float3 wetColour = base * float3(0.70, 0.74, 0.68);
float3 colour = lerp(base, wetColour, wet * sand);
float foamBand = 1.0 - smoothstep(0.0, 18.0, abs(z - 18.0));
float pulse = 0.55 + 0.45 * sin(WorldPos.x * 0.035 + WorldPos.y * 0.028 - Seconds * 1.7);
float foam = foamBand * sand * pulse * 0.42;
return lerp(colour, float3(0.86, 0.93, 0.90), foam);
""")
    materials.add_custom_input(shaded, "VertexColour")
    materials.add_custom_input(shaded, "WorldPos")
    materials.add_custom_input(shaded, "Seconds")
    connect(colour, shaded, "VertexColour")
    connect(world, shaded, "WorldPos")
    connect(time_node, shaded, "Seconds")
    rough = node(material, ue.MaterialExpressionConstant, -520, 220, r=0.84)
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "island roughness")
    return finish(material, shaded, ue.MaterialProperty.MP_BASE_COLOR)


def wake_material():
    material = new_asset("M_SW01_Wake", ue.Material, ue.MaterialFactoryNew())
    material.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("two_sided", True)
    try:
        material.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    except Exception:
        pass
    uv = node(material, ue.MaterialExpressionTextureCoordinate, -720, 0)
    amount = scalar(material, "WakeAmount", 1.0, -720, 160)
    colour = node(material, ue.MaterialExpressionConstant3Vector, -720, -140,
                  constant=ue.LinearColor(0.78, 0.93, 0.95, 1.0))
    opacity = node(material, ue.MaterialExpressionCustom, -360, 40,
                   description="Soft wake fade",
                   output_type=ue.CustomMaterialOutputType.CMOT_FLOAT1, code="""
float along = saturate(UV.x);
float across = abs(UV.y * 2.0 - 1.0);
float body = (1.0 - smoothstep(0.08, 0.92, across)) * (1.0 - smoothstep(0.02, 1.0, along));
float edge = 1.0 - smoothstep(0.55, 1.0, across);
return body * edge * WakeAmount * 0.78;
""")
    materials.add_custom_input(opacity, "UV")
    materials.add_custom_input(opacity, "WakeAmount")
    connect(uv, opacity, "UV")
    connect(amount, opacity, "WakeAmount")
    check(materials.connect_material_property(opacity, "", ue.MaterialProperty.MP_OPACITY), "wake opacity")
    try:
        check(materials.connect_material_property(colour, "", ue.MaterialProperty.MP_EMISSIVE_COLOR), "wake emissive")
    except Exception:
        pass
    rough = node(material, ue.MaterialExpressionConstant, -360, 200, r=0.35)
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "wake roughness")
    return finish(material, colour, ue.MaterialProperty.MP_BASE_COLOR)


def wave_inputs(material, custom):
    position = node(material, ue.MaterialExpressionPreSkinnedPosition, -2600, -980)
    materials.add_custom_input(custom, "GridPosition")
    connect(position, custom, "GridPosition")
    for index, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        vector_node = node(material, ue.MaterialExpressionVectorParameter, -3000, -860 + 180 * index,
                           parameter_name=name, default_value=ue.LinearColor(0, 0, 0, 0))
        packed = node(material, ue.MaterialExpressionAppendVector, -2680, -860 + 180 * index)
        connect(vector_node, packed, "A")
        check(materials.connect_material_expressions(vector_node, "A", packed, "B"), name)
        pin = f"W{index}"
        materials.add_custom_input(custom, pin)
        connect(packed, custom, pin)
    scale = scalar(material, "WaveDisplacementScale", 1.0, -3000, -140)
    materials.add_custom_input(custom, "WaveDisplacementScale")
    connect(scale, custom, "WaveDisplacementScale")


def ocean_material(name, displacement_scale):
    material = new_asset(name, ue.Material, ue.MaterialFactoryNew())
    material.set_editor_property("max_world_position_offset_displacement", 80.0)
    water = node(material, ue.MaterialExpressionSubstrateSingleLayerWaterBSDF, -420, 0)
    connect(scalar(material, "Specular", 0.24, -860, -360), water, "Specular")
    connect(scalar(material, "Roughness", 0.13, -860, -200), water, "Roughness")

    albedo = vector_param(material, "WaterAlbedo", (0.028, 0.30, 0.58), -860, 360)
    extinction = vector_param(material, "WaterExtinction", (0.016, 0.0046, 0.0024), -860, 560)
    connect(albedo, water, "WaterAlbedo")
    connect(extinction, water, "WaterExtinction")

    legacy = node(material, ue.MaterialExpressionSingleLayerWaterMaterialOutput, -320, 900)
    scattering = node(material, ue.MaterialExpressionMultiply, -860, 900)
    absorption = node(material, ue.MaterialExpressionSubtract, -620, 1080)
    connect(albedo, scattering, "A")
    connect(extinction, scattering, "B")
    connect(extinction, absorption, "A")
    connect(scattering, absorption, "B")
    inputs = materials.get_material_expression_input_names(legacy)
    connect(scattering, legacy, inputs[0])
    connect(absorption, legacy, inputs[1])
    phase = scalar(material, "PhaseG", 0.0, -1150, 700)
    connect(phase, legacy, inputs[2])
    connect(phase, water, "WaterPhaseG")

    wave = node(material, ue.MaterialExpressionCustom, -2100, -620,
                description="Gentle sine waves",
                output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float2 xy = GridPosition.xy;
float4 kx = float4(W0.x, W1.x, W2.x, W3.x);
float4 ky = float4(W0.y, W1.y, W2.y, W3.y);
float4 amplitude = float4(W0.z, W1.z, W2.z, W3.z) * WaveDisplacementScale;
float4 theta = xy.x * kx + xy.y * ky + float4(W0.w, W1.w, W2.w, W3.w);
float4 slopes = amplitude * cos(theta);
return float3(dot(kx, slopes), dot(ky, slopes), dot(amplitude, sin(theta)));
""")
    wave_inputs(material, wave)
    offset = node(material, ue.MaterialExpressionMultiply, -1500, -780)
    vertical = node(material, ue.MaterialExpressionConstant3Vector, -1800, -980,
                    constant=ue.LinearColor(0, 0, 1, 1))
    connect(wave, offset, "A")
    connect(vertical, offset, "B")
    check(materials.connect_material_property(offset, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "wave displacement")

    slopes = node(material, ue.MaterialExpressionVertexInterpolator, -1500, -480)
    connect(wave, slopes, materials.get_material_expression_input_names(slopes)[0])
    seconds = scalar(material, "SurfaceSeconds", 0.0, -1740, 0)
    ripple = node(material, ue.MaterialExpressionCustom, -860, 40,
                  description="Soft painterly ripples",
                  output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float2 p = GridPosition.xy * 0.01;
float t = Seconds;
float2 drift = sin(p.x * float2(0.42, -0.31) + p.y * float2(0.27, 0.63) - t * float2(0.38, 0.51));
float2 q = p + 0.35 * drift;
float4 broad = sin(q.x * float4(1.85, -1.42, 1.18, 3.40)
                 + q.y * float4(0.82, 2.55, 3.10, -1.76)
                 - t * float4(0.92, 1.18, 1.41, 1.66));
float2 slope = float2(dot(broad, float4(0.62, -0.28, 0.16, 0.34)),
                      dot(broad, float4(0.24,  0.51, 0.44, -0.18)));
float fade = 1.0 - smoothstep(0.04, 0.20, length(fwidth(p)));
return normalize(float3(Strength * slope * fade - WaveSlopes.xy, 1));
""")
    materials.add_custom_input(ripple, "GridPosition")
    materials.add_custom_input(ripple, "Seconds")
    materials.add_custom_input(ripple, "Strength")
    materials.add_custom_input(ripple, "WaveSlopes")
    world = node(material, ue.MaterialExpressionWorldPosition, -1500, 40)
    connect(world, ripple, "GridPosition")
    connect(seconds, ripple, "Seconds")
    connect(scalar(material, "RippleStrength", 0.038, -1350, 180), ripple, "Strength")
    connect(slopes, ripple, "WaveSlopes")
    connect(ripple, water, "Normal")

    light = node(material, ue.MaterialExpressionCustom, -1320, 520,
                 description="Luminous shallow breakup",
                 output_type=ue.CustomMaterialOutputType.CMOT_FLOAT1, code="""
float2 p = GridPosition.xy * 0.01;
float t = Seconds;
float focus = sin(p.x * 3.4 + p.y * 1.7 - t * 1.05)
            + 0.7 * sin(p.x * -2.2 + p.y * 4.1 - t * 1.28);
float fleck = 1.0 - smoothstep(0.0, 0.62, abs(focus));
return 1.08 + Amount * (fleck - 0.12);
""")
    materials.add_custom_input(light, "GridPosition")
    materials.add_custom_input(light, "Seconds")
    materials.add_custom_input(light, "Amount")
    connect(world, light, "GridPosition")
    connect(seconds, light, "Seconds")
    connect(scalar(material, "ShallowLight", 0.14, -1740, 700), light, "Amount")
    connect(light, water, "ColorScaleBehindWater")
    connect(light, legacy, inputs[3])
    finish(material, water, ue.MaterialProperty.MP_FRONT_MATERIAL)

    instance = new_asset("MI_" + name[2:], ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    materials.set_material_instance_parent(instance, material)
    materials.set_material_instance_scalar_parameter_value(instance, "WaveDisplacementScale", displacement_scale)
    materials.update_material_instance(instance)
    assets.save_loaded_asset(instance)
    return instance


def bake_mesh(name, points, triangles, colours, uvs, material, collision=False):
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
    options.enable_collision = collision
    mesh, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dynamic, f"{ROOT}/{name}", options)
    check(mesh, f"mesh {name}: {outcome}")
    mesh.set_material(0, material)
    assets.save_loaded_asset(mesh)
    return mesh


def smoothstep(edge0, edge1, x):
    if edge1 == edge0:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def island_height(x, y):
    radius = math.hypot(x, y)
    theta = math.atan2(y, x)
    coast = 36.0 + 4.2 * math.sin(2.0 * theta + 0.4) + 2.4 * math.sin(3.0 * theta - 0.8) + 1.3 * math.sin(5.0 * theta)
    inland = coast - radius

    if inland > 0.0:
        hill = 4.6 * (1.0 - smoothstep(0.0, coast * 0.92, radius))
        beach = 0.18 + 0.42 * smoothstep(0.0, 9.0, inland)
        z = max(beach, hill + 0.12)
        if x < -8.0 and abs(y) < 22.0:
            z = max(z, 0.34 + 0.14 * inland)
        return z

    drop = smoothstep(0.0, 28.0, -inland)
    z = 0.10 * (1.0 - drop) + (-8.0) * drop
    if x < -10.0 and abs(y) < 24.0:
        z = max(z, -0.22 - 0.08 * (-inland))
    return z


def lerp_colour(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] * (1.0 - t) + b[i] * t for i in range(3))


def island_colour(x, y, z):
    radius = math.hypot(x, y)
    sand = (0.84, 0.74, 0.50)
    wet_sand = (0.70, 0.62, 0.42)
    shelf = (0.64, 0.60, 0.44)
    rock = (0.40, 0.39, 0.36)
    grass = (0.34, 0.54, 0.28)
    if z < 0.0:
        colour = lerp_colour(shelf, wet_sand, smoothstep(-1.4, 0.0, z))
        if x < -12.0:
            colour = lerp_colour((0.34, 0.36, 0.34), colour, 0.35)
        return colour
    colour = lerp_colour(wet_sand, sand, smoothstep(0.08, 0.42, z))
    if x < -10.0 and abs(y) < 24.0:
        colour = lerp_colour(rock, colour, smoothstep(1.6, 2.6, z))
    grass_amount = smoothstep(0.72, 1.35, z) * (1.0 - 0.35 * smoothstep(22.0, 30.0, radius))
    return lerp_colour(colour, grass, grass_amount)


def build_island(material):
    spacing = 0.5
    half = 120.0
    count = int(half * 2.0 / spacing) + 1
    points, uvs, colours, triangles = [], [], [], []
    for iy in range(count):
        y = -half + iy * spacing
        for ix in range(count):
            x = -half + ix * spacing
            z = island_height(x, y)
            points.append((x, y, z))
            uvs.append((ix / (count - 1), iy / (count - 1)))
            colours.append(island_colour(x, y, z))
    for iy in range(count - 1):
        for ix in range(count - 1):
            a = iy * count + ix
            b = a + 1
            c = a + count
            d = c + 1
            triangles.append((a, b, c))
            triangles.append((b, d, c))
    mesh = bake_mesh("SM_SW01_Island", points, triangles, colours, uvs, material, True)
    log(f"island verts={len(points)} tris={len(triangles)}")
    for label, x, y in (("origin", 0.0, 0.0), ("south beach", 0.0, -38.0),
                        ("west rocks", -38.0, 0.0), ("offshore", 0.0, -70.0)):
        log(f"height {label} ({x:.1f},{y:.1f})={island_height(x, y):.2f} m")
    return mesh


def build_ocean_grid(material):
    spacing = 2.5
    half = 500.0
    count = int(half * 2.0 / spacing) + 1
    points, uvs, colours, triangles = [], [], [], []
    for iy in range(count):
        y = -half + iy * spacing
        for ix in range(count):
            x = -half + ix * spacing
            points.append((x, y, 0.0))
            uvs.append((ix / (count - 1), iy / (count - 1)))
            colours.append((0.1, 0.3, 0.5))
    for iy in range(count - 1):
        for ix in range(count - 1):
            a = iy * count + ix
            b = a + 1
            c = a + count
            d = c + 1
            triangles.append((a, b, c))
            triangles.append((b, d, c))
    mesh = bake_mesh("SM_SW01_Ocean", points, triangles, colours, uvs, material, False)
    mesh.set_editor_properties(dict(positive_bounds_extension=ue.Vector(0, 0, 80),
                                    negative_bounds_extension=ue.Vector(0, 0, 80)))
    assets.save_loaded_asset(mesh)
    log(f"ocean verts={len(points)} tris={len(triangles)}")
    return mesh


def build_boat(material):
    outline = [(2.35, 0.0), (1.05, 0.72), (-0.55, 0.84), (-1.95, 0.52),
               (-1.95, -0.52), (-0.55, -0.84), (1.05, -0.72)]
    points, colours, uvs, triangles = [], [], [], []

    def add_ring(scale, z, colour):
        start = len(points)
        for x, y in outline:
            points.append((x * scale, y * scale, z))
            colours.append(colour)
            uvs.append((0.5 + 0.2 * x, 0.5 + 0.3 * y))
        return start

    navy = (0.05, 0.12, 0.18)
    timber = (0.55, 0.32, 0.16)
    cream = (0.90, 0.82, 0.62)
    lower = add_ring(0.64, -0.38, navy)
    upper = add_ring(1.00, 0.38, navy)
    deck = add_ring(1.02, 0.48, timber)
    count = len(outline)
    for i in range(count):
        j = (i + 1) % count
        triangles.append((lower + i, lower + j, upper + i))
        triangles.append((lower + j, upper + j, upper + i))
        triangles.append((upper + i, upper + j, deck + i))
        triangles.append((upper + j, deck + j, deck + i))
    centre = len(points)
    points.append((0.0, 0.0, 0.48))
    colours.append(cream)
    uvs.append((0.5, 0.5))
    for i in range(count):
        triangles.append((centre, deck + i, deck + (i + 1) % count))

    def add_box(colour, cx, cy, cz, sx, sy, sz):
        base = len(points)
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        corners = [
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ]
        for p in corners:
            points.append(p)
            colours.append(colour)
            uvs.append((0.5, 0.5))
        faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        for a, b, c, d in faces:
            triangles.append((base + a, base + b, base + c))
            triangles.append((base + a, base + c, base + d))

    add_box(timber, 0.50, 0.0, 2.35, 0.10, 0.10, 3.7)
    # Simple sail card.
    sail = [(0.46, 0.0, 1.15), (0.46, 0.0, 3.95), (-1.55, -0.85, 3.55), (-1.35, -0.70, 1.25)]
    base = len(points)
    for p in sail:
        points.append(p)
        colours.append((0.94, 0.86, 0.62))
        uvs.append((0.5, 0.5))
    triangles.append((base, base + 1, base + 2))
    triangles.append((base, base + 2, base + 3))
    return bake_mesh("SM_SW01_Boat", points, triangles, colours, uvs, material, False)


def build_wake(material):
    points = [
        (0.0, -0.35, 0.0), (0.0, 0.35, 0.0),
        (-3.4, -1.55, 0.0), (-3.4, 1.55, 0.0),
        (-7.2, -2.40, 0.0), (-7.2, 2.40, 0.0),
    ]
    uvs = [(0.0, 0.35), (0.0, 0.65), (0.48, 0.08), (0.48, 0.92), (1.0, 0.0), (1.0, 1.0)]
    colours = [(0.8, 0.9, 0.95)] * 6
    triangles = [(0, 1, 2), (1, 3, 2), (2, 3, 4), (3, 5, 4)]
    return bake_mesh("SM_SW01_Wake", points, triangles, colours, uvs, material, False)


def spawn_mesh(label, mesh, material, point, scale, yaw=0.0):
    actor = spawn(ue.StaticMeshActor, label, point, yaw)
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    component.set_material(0, material)
    actor.set_actor_scale3d(ue.Vector(*scale))
    return actor


def lighting():
    sun = spawn(ue.DirectionalLight, "Afternoon sun", (0, 0, 18), -109, -50)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=7.4, atmosphere_sun_light=True, light_source_angle=2.6))
    light.set_light_color(ue.LinearColor(1.0, 0.93, 0.82, 1))
    spawn(ue.SkyAtmosphere, "Maritime sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Sky fill", (0, 0, 15))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_properties(dict(real_time_capture=True, intensity=3.0))
    fog = spawn(ue.ExponentialHeightFog, "Horizon haze", (0, 0, 0))
    fog_component = fog.get_component_by_class(ue.ExponentialHeightFogComponent)
    fog_component.set_editor_properties(dict(
        fog_density=0.012, fog_height_falloff=0.18, start_distance=18000.0))
    for name in ("fog_inscattering_luminance", "fog_in_scattering_color", "inscattering_color"):
        try:
            fog_component.set_editor_property(name, ue.LinearColor(0.62, 0.76, 0.86, 1.0))
            break
        except Exception:
            continue
    volume = spawn(ue.PostProcessVolume, "Fixed exposure", (0, 0, 12))
    settings = ue.PostProcessSettings()
    for name, value in [("auto_exposure_min_brightness", 0.58),
                        ("auto_exposure_max_brightness", 0.58),
                        ("auto_exposure_bias", 0.05), ("motion_blur_amount", 0.0)]:
        settings.set_editor_property("override_" + name, True)
        settings.set_editor_property(name, value)
    volume.set_editor_properties(dict(unbound=True, settings=settings))


def cameras():
    views = [
        ("BoatLevel", (96.0, -28.0, 1.9), (40.0, 8.0, 0.8), 58.0),
        ("BeachApproach", (4.0, -62.0, 2.5), (-2.0, -26.0, 0.5), 56.0),
        ("Elevated", (22.0, -62.0, 34.0), (0.0, -4.0, 0.0), 60.0),
        ("SurfaceClose", (-10.0, -47.0, 1.15), (4.0, -28.0, 0.15), 50.0),
        ("Wake", (90.0, -18.0, 3.8), (78.0, -4.0, 0.6), 52.0),
        ("Gameplay", (8.0, -54.0, 16.0), (10.0, -10.0, 0.8), 60.0),
        ("Overview", (6.0, -18.0, 68.0), (0.0, 0.0, 0.0), 64.0),
    ]
    for label, point, target, fov in views:
        camera = spawn(ue.CameraActor, label, point)
        look_at(camera, target)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(
            dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
            start = spawn(ue.PlayerStart, "PlayerStart", point)
            look_at(start, target)


def build():
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous([ROOT], True)
    if assets.does_directory_exist(ROOT):
        for asset_path in assets.list_assets(ROOT, recursive=True):
            assets.delete_asset(asset_path)
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new map")

    island_mat = island_material()
    boat_mat = vertex_material("M_SW01_Boat", 0.62)
    rock_mat = solid_material("M_SW01_Rock", (0.38, 0.37, 0.34), 0.80)
    seabed_mat = solid_material("M_SW01_Seabed", (0.58, 0.52, 0.36), 0.90)
    trunk_mat = solid_material("M_SW01_Trunk", (0.36, 0.24, 0.14), 0.78)
    leaf_mat = solid_material("M_SW01_Leaf", (0.27, 0.48, 0.24), 0.70)
    wake_mat = wake_material()
    ocean_mi = ocean_material("M_SW01_Ocean", 1.0)
    far_mi = ocean_material("M_SW01_OceanFar", 0.0)

    island = build_island(island_mat)
    ocean_mesh = build_ocean_grid(ocean_mi)
    boat_mesh = build_boat(boat_mat)
    wake_mesh = build_wake(wake_mat)

    spawn_mesh("Seabed", load(PLANE), seabed_mat, (0.0, 0.0, -8.0), (1800.0, 1800.0, 1.0))
    spawn_mesh("Island", island, island_mat, (0.0, 0.0, 0.0), (1.0, 1.0, 1.0))

    rocks = [
        ("Rock A", SPHERE, (-37.8, -6.0, 0.55), (3.4, 2.6, 2.4), 18.0),
        ("Rock B", CUBE, (-39.6, 1.8, 0.70), (2.8, 2.0, 2.6), 32.0),
        ("Rock C", SPHERE, (-37.2, 8.8, 0.42), (2.4, 2.8, 1.9), -12.0),
        ("Rock D", CUBE, (-40.4, -13.8, 0.28), (2.0, 2.4, 1.8), 50.0),
        ("Rock E", SPHERE, (-39.0, 5.6, 0.26), (1.6, 1.4, 1.3), 8.0),
        ("Rock F", CUBE, (-36.4, -2.2, 0.85), (1.8, 1.5, 1.7), 12.0),
        ("Rock G", SPHERE, (-38.4, 12.4, 0.22), (1.5, 1.8, 1.2), 40.0),
    ]
    for label, path, point, scale, yaw in rocks:
        spawn_mesh(label, load(path), rock_mat, point, scale, yaw)

    trees = [(-6.0, 8.0), (5.5, 11.0), (1.0, 15.5)]
    for index, (x, y) in enumerate(trees):
        z = island_height(x, y)
        spawn_mesh(f"Trunk {index}", load(CYLINDER), trunk_mat, (x, y, z + 1.1), (0.28, 0.28, 2.2))
        spawn_mesh(f"Crown {index}", load(CONE), leaf_mat, (x, y, z + 2.8), (1.8, 1.8, 2.4))

    ocean = spawn(ue.StylisedOcean, "Ocean | Stylised", (0, 0, 0))
    ocean.near_surface.set_static_mesh(ocean_mesh)
    ocean.near_surface.set_material(0, ocean_mi)
    ocean.far_surface.set_static_mesh(load(PLANE))
    ocean.far_surface.set_material(0, far_mi)
    ocean.far_surface.set_world_scale3d(ue.Vector(40000.0, 40000.0, 1.0))
    ocean.far_surface.set_relative_location(ue.Vector(0.0, 0.0, -8.0), False, False)

    boat = spawn(ue.StylisedBoat, "Boat | Placeholder", (78.0, 0.0, 0.0), 90.0)
    boat.set_editor_property("ocean", ocean)
    boat.hull.set_static_mesh(boat_mesh)
    boat.hull.set_material(0, boat_mat)
    boat.wake.set_static_mesh(wake_mesh)
    boat.wake.set_material(0, wake_mat)

    lighting()
    cameras()
    actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "content save")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "map save")
    log("built " + LEVEL)
    REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        build()
    except Exception as exc:
        log("ERROR " + str(exc))
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
        raise
