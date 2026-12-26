"""Generate the isolated v08.3 shallow-wave investigation map. Never write reference maps."""
from pathlib import Path
import struct
import sys
import zlib

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
import build_lagoon as lagoon
import build_living_coast as living
import coast
import terrain_lab
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v083ShallowWaves"
LEVEL = ROOT + "/L_WaterLab_v083ShallowWaves"
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v08LivingCoast",
    "/Game/WaterLab_v081SimpleBeach",
)
HEIGHT_N = 401
HEIGHT_MIN_CM = -800.0
HEIGHT_MAX_CM = 400.0

SHOAL = """
float Depth = max(-TerrainZ, 0.0);
float T = saturate(Depth / max(ShoalDepthCm, 1.0));
float Smooth = T*T*(3.0-2.0*T);
float Vert = lerp(1.0, Smooth, saturate(VerticalShoal));
float Horiz = lerp(1.0, Smooth, saturate(HorizontalShoal));
a *= Vert;
b *= Vert * Horiz;
offset = float2(dot(kx, b*c), dot(ky, b*c));
"""

DISPLACEMENT = lagoon.PHASE + SHOAL + """
return float3(offset, dot(a, s + Shape.y*(2*s*s - 1)));
"""

GRADIENT = lagoon.PHASE + SHOAL + """
float4 dz = a*c*(1 + 4*Shape.y*s);
float2 g = float2(dot(kx,dz),dot(ky,dz));
float xx = 1-dot(b*s,kx*kx), xy = -dot(b*s,kx*ky), yy = 1-dot(b*s,ky*ky);
float2 slope = float2(yy*g.x - xy*g.y, xx*g.y - xy*g.x)/(xx*yy - xy*xy);
return float4(slope, (GridPosition.xy + offset)*0.01 + 50);
"""

ACTIVITY = lagoon.PHASE + SHOAL + """
float height = dot(a, s + Shape.y*(2*s*s - 1));
float4 ka = a*sqrt(kx*kx + ky*ky);
float convergence = dot(ka, s);
float xx = 1-dot(b*s,kx*kx), xy = -dot(b*s,kx*ky), yy = 1-dot(b*s,ky*ky);
float compression = 1 - (xx*yy - xy*xy);
return float3(height, convergence, compression);
"""

TRANSMISSION = lagoon.TRANSMISSION.replace(
    "return 1.0 + Amount * ((0.70 + 0.30 * bend.x) * fleck - 0.08);",
    """
float lit = 1.0 + Amount * ((0.70 + 0.30 * bend.x) * fleck - 0.08);
float shallow = 1.0 - smoothstep(0.0, 45.0, max(-TerrainZ, 0.0));
return lit * (1.0 + saturate(RunupVisual) * 0.18 * shallow);
""",
)

CONTACT = """
float3 World = WorldPos;
float TerrainZ = World.z;
float2 Delta = World.xy - WaterOrigin.xy;
float Yaw = radians(WaterOrigin.w);
float Cy = cos(-Yaw), Sy = sin(-Yaw);
float2 Target = float2(Delta.x*Cy - Delta.y*Sy, Delta.x*Sy + Delta.y*Cy);
float4 Kx = float4(W0.x, W1.x, W2.x, W3.x);
float4 Ky = float4(W0.y, W1.y, W2.y, W3.y);
float4 Amp0 = float4(W0.z, W1.z, W2.z, W3.z);
float4 PhaseNow = float4(W0.w, W1.w, W2.w, W3.w);
float2 U = Target;
float Height = 0;
float Speed = 0;
float2 Grad = 0;
float2 Drift = 0;
bool Solved = false;
for (int Iter = 0; Iter < 8; ++Iter)
{
    float2 UV = U / 10000.0 + 0.5;
    float RestZ = RestHeight.SampleLevel(RestHeightSampler, UV, 0).r * 1200.0 - 800.0;
    float Depth = max(-RestZ, 0.0);
    float T = saturate(Depth / max(ShoalDepthCm, 1.0));
    float Smooth = T*T*(3.0-2.0*T);
    float Vert = lerp(1.0, Smooth, saturate(VerticalShoal));
    float Horiz = lerp(1.0, Smooth, saturate(HorizontalShoal));
    float4 Amp = Amp0 * Vert;
    float Ratio = WaveShape.x * Horiz;
    float4 Angle = U.x*Kx + U.y*Ky + PhaseNow;
    float4 S = sin(Angle), C = cos(Angle);
    float4 Dz = Amp * C * (1 + 4*WaveShape.y*S);
    Height = dot(Amp, S + WaveShape.y*(2*S*S - 1));
    Grad = float2(dot(Kx, Dz), dot(Ky, Dz));
    Speed = -dot(WaveOmega, Dz);
    float2 Offset = 0;
    Drift = 0;
    float XX = 1, XY = 0, YY = 1;
    if (Ratio > 0)
    {
        float4 B = Ratio * Amp * rsqrt(max(Kx*Kx + Ky*Ky, 1e-20));
        Offset = float2(dot(Kx, B*C), dot(Ky, B*C));
        Drift = float2(dot(Kx, B*WaveOmega*S), dot(Ky, B*WaveOmega*S));
        XX = 1 - dot(B*S, Kx*Kx);
        XY = -dot(B*S, Kx*Ky);
        YY = 1 - dot(B*S, Ky*Ky);
    }
    float2 Residual = U + Offset - Target;
    if (dot(Residual, Residual) <= 1e-8)
    {
        float Det = max(XX*YY - XY*XY, 1e-8);
        float2 G = float2(YY*Grad.x - XY*Grad.y, XX*Grad.y - XY*Grad.x) / Det;
        Grad = G;
        Speed = Speed - dot(G, Drift);
        Solved = true;
        break;
    }
    float Det = max(XX*YY - XY*XY, 1e-8);
    U -= float2(YY*Residual.x - XY*Residual.y, XX*Residual.y - XY*Residual.x) / Det;
}
float WaterZ = WaterOrigin.z + Height;
float DepthNow = WaterZ - TerrainZ;
float3 N = normalize(VertexNormal);
float Slope = length(N.xy) / max(N.z, 0.08);
float Gentle = 1.0 - smoothstep(GentleSlope, SteepSlope, Slope);
float Steep = smoothstep(GentleSlope, SteepSlope, Slope);
float2 P = World.xy * 0.01;
float Noise = 0.58*sin(P.x*2.15 + P.y*1.37) + 0.42*sin(P.x*5.11 - P.y*3.62 + W0.w);
float NoiseB = 0.55*sin(P.x*1.21 - P.y*1.83 + W1.w) + 0.45*sin(P.x*3.07 + P.y*2.44);
float Jagged = Irregularity * (0.62*Noise + 0.38*NoiseB);
float Advancing = saturate(Speed / 18.0);
float Incoming = saturate(Speed / 14.0);
float Receding = saturate(-Speed / 16.0);
float Toward = 0.0;
float2 HorizN = N.xy;
if (dot(HorizN, HorizN) > 1e-5)
{
    Toward = saturate(dot(normalize(-Drift - 0.15*Grad), normalize(-HorizN)));
}
float Amount = saturate(ContactAmount);
if (DebugForce > 1.5)
{
    return float4(Steep, Gentle, saturate(Slope / 2.0), DepthNow);
}
if (DebugForce > 0.5)
{
    return float4(saturate(0.5 + DepthNow / 40.0), Advancing, Toward, Slope);
}
float Wash = 0;
float Impact = 0;
float Obstacle = 0;
float ShoreKeep = lerp(1.0 - smoothstep(6.0, 16.0, TerrainZ), 1.0, step(0.5, ObstacleMode));
if (ObstacleMode > 0.5)
{
    float Near = smoothstep(-42.0, -6.0, DepthNow) * (1.0 - smoothstep(8.0, 22.0, DepthNow));
    float Face = lerp(0.78, 1.0, Toward);
    float Pulse = lerp(0.28, 1.0, Incoming) * (1.0 - 0.78 * Receding);
    Obstacle = Near * Face * Pulse * Amount;
    Obstacle *= 0.40 + 0.60 * saturate(0.5 + 0.5 * NoiseB);
    Wash = smoothstep(-4.0, 0.6, DepthNow) * (1.0 - smoothstep(7.0, 16.0, DepthNow)) * 0.14 * Amount;
}
else
{
    float Reach = max(WashReachCm, 4.0) * (1.0 + 0.16 * Advancing) + 4.2 * Jagged;
    float Inland = smoothstep(-(Reach + 2.2), -(0.52 * Reach), DepthNow);
    float Seaward = 1.0 - smoothstep(1.2, 6.4 + 2.6 * Jagged, DepthNow);
    Wash = Inland * Seaward * Gentle * Amount;
    Wash *= 0.58 + 0.42 * saturate(0.5 + 0.5 * Noise);
    Wash *= ShoreKeep;
    float Near = smoothstep(-22.0, -1.5, DepthNow) * (1.0 - smoothstep(3.0, 12.0, DepthNow));
    float Pulse = lerp(0.34, 1.0, Incoming) * (1.0 - 0.68 * Receding);
    Impact = Near * Steep * Pulse * lerp(0.70, 1.0, Toward) * Amount;
    Impact *= 0.42 + 0.58 * saturate(0.5 + 0.5 * NoiseB);
}
float Wet = max(Wash, Obstacle);
return float4(Wash, Wet, saturate(Impact + Obstacle), DepthNow);
"""


def write_height_png(path):
    rows = []
    heights = []
    span = HEIGHT_MAX_CM - HEIGHT_MIN_CM
    for j in range(HEIGHT_N):
        y = -50.0 + j * 0.25
        raw = bytearray()
        for i in range(HEIGHT_N):
            x = -50.0 + i * 0.25
            z_cm = terrain_lab.height(x, y) * 100.0
            heights.append(z_cm)
            encoded = int(round(max(0.0, min(1.0, (z_cm - HEIGHT_MIN_CM) / span)) * 65535.0))
            raw += struct.pack(">H", encoded)
        rows.append(b"\x00" + raw)
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", HEIGHT_N, HEIGHT_N, 16, 0, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)
    return heights


def import_height_texture(png_path):
    task = ue.AssetImportTask()
    task.filename = str(png_path)
    task.destination_path = ROOT
    task.destination_name = "T_ShelfHeight"
    task.automated = True
    task.save = True
    task.replace_existing = False
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = ue.EditorAssetLibrary.load_asset(ROOT + "/T_ShelfHeight")
    check(texture, "import T_ShelfHeight")
    texture.set_editor_property("srgb", False)
    texture.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_GRAYSCALE)
    texture.set_editor_property("mip_gen_settings", ue.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    texture.set_editor_property("filter", ue.TextureFilter.TF_BILINEAR)
    texture.set_editor_property("never_stream", True)
    ue.EditorAssetLibrary.save_asset(ROOT + "/T_ShelfHeight")
    return texture


def water_graph(mat, texture=None):
    mat.set_editor_property("max_world_position_offset_displacement", 60.0)

    def custom(name, code, size, x, y, **pins):
        expr = node(mat, ue.MaterialExpressionCustom, x, y, description=name, code=code,
                    output_type=getattr(ue.CustomMaterialOutputType, f"CMOT_FLOAT{size}"))
        for pin, source in pins.items():
            materials.add_custom_input(expr, pin)
            connect(source, expr, pin)
        return expr

    def scalar(name, value, x, y):
        return node(mat, ue.MaterialExpressionScalarParameter, x, y,
                    parameter_name=name, default_value=value)

    def vector(name, color, x, y):
        return node(mat, ue.MaterialExpressionVectorParameter, x, y,
                    parameter_name=name, default_value=ue.LinearColor(*color))

    def interpolate(source, y):
        output = node(mat, ue.MaterialExpressionVertexInterpolator, -2850, y)
        connect(source, output, materials.get_material_expression_input_names(output)[0])
        return output

    grid = node(mat, ue.MaterialExpressionPreSkinnedPosition, -3970, -1430)
    # Single Layer Water WPO did not consume the rest-height texture in commandlet
    # captures. Isolated water meshes store 16-bit rest height in vertex RG.
    vcol = node(mat, ue.MaterialExpressionVertexColor, -3600, -1680)
    decode = custom("Decode rest height cm", """
float Encoded = (VertexRG.r * 255.0 * 256.0 + VertexRG.g * 255.0) / 65535.0;
return Encoded * 1200.0 - 800.0;
""", 1, -3300, -1680, VertexRG=vcol)
    terrain_ps = interpolate(decode, -1680)

    inputs = dict(GridPosition=grid, TerrainZ=decode,
                  VerticalShoal=scalar("VerticalShoal", 0.0, -4380, -1680),
                  HorizontalShoal=scalar("HorizontalShoal", 0.0, -4380, -1760),
                  ShoalDepthCm=scalar("ShoalDepthCm", 100.0, -4380, -1840))
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        param = vector(name, (0, 0, 0, 0), -4380, -1140 + i * 225)
        rgba = node(mat, ue.MaterialExpressionAppendVector, -3970, -1140 + i * 225)
        connect(param, rgba, "A")
        check(materials.connect_material_expressions(param, "A", rgba, "B"), name)
        inputs[f"W{i}"] = rgba
    inputs["Shape"] = vector("WaveShape", (0, 0, 0, 0), -3980, -140)
    offset = custom("Lagoon XYZ offset (cm)", DISPLACEMENT, 3, -3500, -1430, **inputs)
    check(materials.connect_material_property(offset, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "shoal lagoon displacement")
    field = interpolate(custom("Physical slope and XY", GRADIENT, 4, -3500, -940, **inputs), -870)
    activity = interpolate(custom("Elevation and convergence", ACTIVITY, 3, -3500, -450, **inputs), -360)
    seconds = scalar("SurfaceSeconds", 0, -2860, -1150)
    eye = node(mat, ue.MaterialExpressionCameraVectorWS, -2880, -1690)
    common = dict(Field=field, Seconds=seconds, Speed=scalar("RippleSpeed", .7, -2890, -1330))
    ripple = custom("Filtered broad and fine ripples", blue.ripple_code(), 3, -2150, -1470,
                    Strength=scalar("RippleStrength", .055, -2890, -1900),
                    FineStrength=scalar("FineRippleStrength", .62, -2890, -2110),
                    ToEye=eye, **common)
    transmission = custom("Shallow transmitted light", TRANSMISSION, 1, -1920, 720,
                          Amount=scalar("ShallowLight", .14, -2420, 770),
                          RunupVisual=scalar("RunupVisual", 0.0, -2420, 860),
                          TerrainZ=terrain_ps,
                          **common)
    masks = custom("Crest | energetic crest | broken foam coverage", blue.MASKS, 3, -2220, -520,
                   Activity=activity, Field=field, Seconds=seconds,
                   Threshold=scalar("CrestFoamThreshold", .78, -2810, -70))
    albedo = custom("Blue face and crest scattering", blue.BLUE, 3, -1430, 60,
                    Colour=vector("BaseWaterColour", (.031, .30, .75, 1), -2070, 70),
                    Tone=scalar("FaceTone", .19, -2050, 300),
                    Highlight=scalar("CrestHighlight", .27, -2050, 490),
                    Masks=masks, Field=field, Activity=activity)
    foam = custom("Optional foam coverage", "return saturate(Intensity)*Masks.z;", 1, -1430, -460,
                  Intensity=scalar("CrestFoamIntensity", 0, -1960, -750), Masks=masks)
    specular = custom("Ordinary surface reflectance", """
float angle = smoothstep(.1,.70,abs(ToEye.z));
return saturate(Intensity)*lerp(.64,1.,angle)*(1.-.75*Foam);
""", 1, -950, -960, Intensity=scalar("Specular", .19, -1480, -1000), ToEye=eye, Foam=foam)
    roughness = custom("Foam roughness only", "return lerp(saturate(Surface),.52,Foam);",
                       1, -950, -710, Surface=scalar("Roughness", .09, -1480, -750), Foam=foam)
    tint = node(mat, ue.MaterialExpressionConstant3Vector, -960, -440,
                constant=ue.LinearColor(.78, .9, .94, 1))
    water = node(mat, ue.MaterialExpressionSubstrateSingleLayerWaterBSDF, -410, -950)
    extinction = vector("WaterExtinction", (.006, .0026, .00175, 1), -1440, 470)
    phase = scalar("PhaseG", 0, -1430, 740)
    for source, pin in ((ripple, "Normal"), (transmission, "ColorScaleBehindWater"),
                        (specular, "Specular"), (roughness, "Roughness"), (tint, "BaseColor"),
                        (foam, "TopMaterialOpacity"), (albedo, "WaterAlbedo"),
                        (extinction, "WaterExtinction"), (phase, "WaterPhaseG")):
        connect(source, water, pin)
    legacy = node(mat, ue.MaterialExpressionSingleLayerWaterMaterialOutput, -270, 760)
    scatter = node(mat, ue.MaterialExpressionMultiply, -960, 310)
    absorb = node(mat, ue.MaterialExpressionSubtract, -720, 530)
    connect(albedo, scatter, "A")
    connect(extinction, scatter, "B")
    connect(extinction, absorb, "A")
    connect(scatter, absorb, "B")
    for source, pin in zip((scatter, absorb, phase, transmission),
                           materials.get_material_expression_input_names(legacy)):
        connect(source, legacy, pin)
    lab.finish(mat, water, ue.MaterialProperty.MP_FRONT_MATERIAL)


def rock_material(texture):
    mat = lab.new_asset("M_ContactRock", ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("two_sided", True)
    inputs = living.wave_inputs(mat, obstacle=True)
    inputs["VerticalShoal"] = living.scalar(mat, "VerticalShoal", 0.0, -2500, 1040)
    inputs["HorizontalShoal"] = living.scalar(mat, "HorizontalShoal", 0.0, -2500, 1120)
    inputs["ShoalDepthCm"] = living.scalar(mat, "ShoalDepthCm", 100.0, -2500, 1200)
    tex = node(mat, ue.MaterialExpressionTextureObjectParameter, -2500, 1280,
               parameter_name="RestHeight", texture=texture,
               sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    inputs["RestHeight"] = tex
    state = living.custom(mat, "Terrain contact classification", CONTACT, 4, -1500, 80, **inputs)
    wash = node(mat, ue.MaterialExpressionComponentMask, -1100, 20, r=True, g=False, b=False, a=False)
    wet = node(mat, ue.MaterialExpressionComponentMask, -1100, 100, r=False, g=True, b=False, a=False)
    impact = node(mat, ue.MaterialExpressionComponentMask, -1100, 180, r=False, g=False, b=True, a=False)
    connect(state, wash, "")
    connect(state, wet, "")
    connect(state, impact, "")
    dry = node(mat, ue.MaterialExpressionVertexColor, -1100, -160)
    colour = living.custom(mat, "Contact colour", living.ROCK, 3, -700, -40,
                           Dry=dry, Wet=wet, Impact=impact,
                           WetTint=living.vector(mat, "WetTint", (0.56, 0.52, 0.44, 1), -1100, 300),
                           FoamColour=living.vector(mat, "FoamColour", (0.86, 0.89, 0.86, 1), -1100, 460))
    rough = living.custom(mat, "Wet roughness", living.ROUGH, 1, -700, 220,
                          Wet=wet,
                          DryRough=living.scalar(mat, "DryRoughness", 0.83, -1100, 680),
                          WetRough=living.scalar(mat, "WetRoughness", 0.48, -1100, 760))
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "rock roughness")
    return lab.finish(mat, colour, ue.MaterialProperty.MP_BASE_COLOR)


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    saved = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v083ShallowWaves"
    saved.mkdir(parents=True, exist_ok=True)
    png = saved / "T_ShelfHeight.png"
    heights = write_height_png(png)
    texture = import_height_texture(png)

    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new shallow waves")
    sand = lab.coast_material()
    rock = living.instance("MI_ContactRock", rock_material(texture))
    living.apply_defaults(rock, True)
    water_mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    water_graph(water_mat, texture)
    water = living.instance("MI_Lagoon", water_mat)
    materials.set_material_instance_texture_parameter_value(water, "RestHeight", texture)
    materials.set_material_instance_texture_parameter_value(rock, "RestHeight", texture)

    shelf = lab.bake("Shelf", terrain_lab.shelf(), sand)
    actor = spawn(ue.StaticMeshActor, "Sand shelf", (0, 0, 0))
    actor.static_mesh_component.set_static_mesh(shelf)

    rock_mesh = lab.bake("Rock", coast.rock(), rock)
    for label, point, yaw, scale in terrain_lab.rock_placements():
        placed = spawn(ue.StaticMeshActor, label, point, yaw)
        placed.static_mesh_component.set_static_mesh(rock_mesh)
        placed.static_mesh_component.set_render_custom_depth(True)
        placed.set_actor_scale3d(ue.Vector(*scale))

    boat_mesh = lab.bake("Boat", coast.boat(), sand)
    proxy = spawn(ue.StaticMeshActor, "Boat proxy", (-28, -10, 0), 150)
    proxy.static_mesh_component.set_mobility(ue.ComponentMobility.MOVABLE)
    proxy.static_mesh_component.set_static_mesh(boat_mesh)

    def grid(cm):
        shape = coast.water_grid(cm)
        span = HEIGHT_MAX_CM - HEIGHT_MIN_CM
        packed = []
        for x, y, _z in shape.points:
            z_cm = terrain_lab.height(x, y) * 100.0
            encoded = int(round(max(0.0, min(1.0, (z_cm - HEIGHT_MIN_CM) / span)) * 65535.0))
            packed.append(((encoded >> 8) / 255.0, (encoded & 255) / 255.0, 0.0))
        shape.colors = packed
        mesh = lab.bake(f"WaterGrid_{cm}", shape, water)
        pad = ue.Vector(60, 60, 60)
        mesh.set_editor_properties(dict(positive_bounds_extension=pad, negative_bounds_extension=pad))
        return mesh

    profile = ue.LabWaveProfile()
    for slot, (a, length, period, direction, phase) in blue.PROFILE.items():
        wave = ue.LabWave()
        wave.set_editor_properties(dict(amplitude_cm=a, wavelength_m=length, period_seconds=period,
                                        direction_degrees=direction, phase_degrees=phase))
        profile.set_editor_property(slot, wave)
    fine, coarse = grid(25), grid(50)
    lagoon_actor = spawn(ue.LagoonSurface, "Water | Blue lagoon", (0, 0, 0))
    lagoon_actor.set_editor_properties(dict(
        fine_grid=fine, coarse_grid=coarse, profile=profile,
        horizontal_ratio=blue.RATIO, wave_variation=0.55,
        vertical_shoal=0.0, horizontal_shoal=0.0, shoal_depth_cm=100.0,
        rest_height_n=HEIGHT_N, rest_height_cm=heights))
    lagoon_actor.get_component_by_class(ue.StaticMeshComponent).set_static_mesh(fine)
    lab.lighting()
    cameras = [
        ("Gameplay", (-24, -20, 16), -32, 42, 62),
        ("Overhead", (1, 0, 62), -90, 90, 68),
        ("BeachClose", (-13.5, -28.0, 3.1), -14, 0, 50),
        ("BeachOverhead", (-4.0, -28.0, 16.0), -90, 90, 58),
        ("SteepClose", (-7.2, 24.8, 4.2), -10, 28, 50),
        ("SteepOverhead", (0.0, 28.0, 16.0), -90, 90, 58),
        ("RockClose", (-13.8, -26.4, 2.7), -16, 0, 48),
        ("InletClose", (-20.5, 0.15, 3.3), -12, 0, 52),
        ("InletOverhead", (-4.0, 0.15, 16.0), -90, 90, 58),
        ("LakeClose", (7.2, 0.4, 3.3), -14, 0, 52),
        ("LakeOverhead", (16.2, 0.4, 16.0), -90, 90, 58),
        ("Shore", (-13.5, -28.0, 3.1), -14, 0, 50),
        ("Low", (-16.0, -18.0, 4.0), -16, 28, 54),
        ("CurveShore", (-10.5, -24.0, 4.8), -18, 12, 52),
        ("SteepContact", (-3.4, 21.6, 1.85), -8, 78, 48),
        ("CloseShore", (-11.8, -27.4, 1.55), -10, 8, 46),
        ("RockContact", (-14.2, -26.4, 2.05), -12, 0, 44),
        ("CliffFace", (-1.6, 20.2, 2.35), -10, 90, 48),
        ("RockWaterline", (-9.8, -20.4, 2.65), -22, -90, 46),
    ]
    for label, point, pitch, yaw, fov in cameras:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    boat = check(lab.actors.spawn_actor_from_class(
        ue.FloatingBoat, proxy.get_actor_location(), proxy.get_actor_rotation()), "floating boat")
    boat.set_actor_label("Boat | Moored sailboat")
    boat.get_editor_property("visual").set_static_mesh(boat_mesh)
    boat.get_editor_property("visual").set_render_custom_depth(True)
    boat.get_editor_property("buoyancy").set_editor_property("water", lagoon_actor)
    check(lab.actors.destroy_actor(proxy), "remove static presentation")

    shore = spawn(ue.LivingShore, "Contact | Terrain shoreline", (0, 0, 0))
    shore.set_editor_properties(dict(water=lagoon_actor, rock_material=rock))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "shallow wave content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "shallow wave map")
    ue.log(f"Shallow wave investigation built: {LEVEL}")


def rebuild_water_material():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    lab.ROOT = ROOT
    water_mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_Water"), "load M_Water")
    materials.delete_all_material_expressions(water_mat)
    water_graph(water_mat)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_Water", False), "save M_Water")
    water = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_Lagoon"), "load MI_Lagoon")
    materials.set_material_instance_parent(water, water_mat)
    materials.update_material_instance(water)
    texture = ue.EditorAssetLibrary.load_asset(ROOT + "/T_ShelfHeight")
    if texture:
        materials.set_material_instance_texture_parameter_value(water, "RestHeight", texture)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_Lagoon", False), "save MI_Lagoon")
    ue.log("Shallow wave water material rebuilt in place: /Game/WaterLab_v083ShallowWaves")


if __name__ == "__main__":
    if "-ShallowRebuildMaterial" in sys.argv or ue.SystemLibrary.get_command_line().find("ShallowRebuildMaterial") >= 0:
        rebuild_water_material()
    else:
        build()
