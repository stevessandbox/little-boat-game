"""Generate the isolated v08.4 terrain-boundary prototype. Never write reference maps."""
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

ROOT = "/Game/WaterLab_v084TerrainBoundary"
LEVEL = ROOT + "/L_WaterLab_v084TerrainBoundary"
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v08LivingCoast",
    "/Game/WaterLab_v081SimpleBeach",
    "/Game/WaterLab_v083ShallowWaves",
)
HEIGHT_N = 401
HEIGHT_MIN_CM = -800.0
HEIGHT_MAX_CM = 400.0

# Pixel-shader clip. WorldPos is Absolute World Position after WPO, so the
# height sample uses the displaced Gerstner XY rather than the rest grid XY.
# SLW water did not consume T_ShelfHeight, so TerrainZ comes from the same
# procedural shelf function that baked SM_Shelf.
SHELF_HEIGHT = """
float2 P = WorldPos.xy * 0.01;
float x = P.x;
float y = P.y;
float z = -3.55 - 0.015 * max(-x - 28.0, 0.0);

float beach_w;
{
    float low = -15.5, high = -20.5, value = y;
    float f = saturate((value - low) / (high - low));
    beach_w = f * f * (3.0 - 2.0 * f);
}
if (beach_w > 0.0)
{
    float shore = -5.2 + 1.5 * sin(0.19 * y) + 0.55 * sin(0.47 * y + 0.8);
    float beach_z = 0.090 * (x - shore);
    beach_z = max(-3.4, min(2.05, beach_z));
    z = lerp(z, beach_z, beach_w);
}

float cliff_w;
{
    float f = saturate((y - 12.5) / (17.0 - 12.5));
    cliff_w = f * f * (3.0 - 2.0 * f);
}
if (cliff_w > 0.0)
{
    float face = 0.4 + 0.55 * sin(0.16 * y) + 0.25 * sin(0.41 * y + 1.1);
    float t = saturate((x - (face - 1.15)) / 1.70);
    float cliff_z = lerp(-2.55, 2.85, t * t * (3.0 - 2.0 * t));
    if (x > face + 0.55) cliff_z = 2.85 + 0.035 * (x - face - 0.55);
    if (x < face - 1.15) cliff_z = -2.55 - 0.04 * (face - 1.15 - x);
    z = lerp(z, cliff_z, cliff_w);
}

float mid_w = (1.0 - beach_w) * (1.0 - cliff_w);
if (mid_w > 0.0)
{
    float west_shore = -8.4 + 0.45 * sin(0.27 * y);
    float bank_t = saturate((x - (west_shore - 2.4)) / 4.0);
    float bank = bank_t * bank_t * (3.0 - 2.0 * bank_t);
    float island_z = lerp(-3.35, 1.12 + 0.05 * sin(0.31 * x + 0.18 * y), bank);
    if (x > 10.0) island_z = max(island_z, 1.18);
    z = lerp(z, island_z, mid_w);
}

if (x >= -16.5 && x <= 10.2)
{
    float inlet_t = saturate((x - (-4.0)) / 11.5);
    float inletHalf = 1.85 - 0.35 * (inlet_t * inlet_t * (3.0 - 2.0 * inlet_t));
    float across = abs(y - 0.15);
    float ch_t = saturate((across - inletHalf) / 1.05);
    float channel = 1.0 - ch_t * ch_t * (3.0 - 2.0 * ch_t);
    float b0 = saturate((across - (inletHalf + 0.15)) / 1.20);
    float b1 = saturate((across - (inletHalf + 2.6)) / 1.20);
    float bank = (b0 * b0 * (3.0 - 2.0 * b0)) * (1.0 - b1 * b1 * (3.0 - 2.0 * b1));
    if (bank > 0.0) z = lerp(z, max(z, 0.92), bank * max(mid_w, 0.35));
    if (channel > 0.0)
    {
        float floorz = -1.16 + 0.05 * sin(0.55 * x);
        z = lerp(z, floorz, channel);
    }
}

float radius = sqrt((x - 16.2) * (x - 16.2) + (y - 0.4) * (y - 0.4));
if (radius < 8.4)
{
    float basin_t = saturate((radius - 6.15) / 2.00);
    float basin = 1.0 - basin_t * basin_t * (3.0 - 2.0 * basin_t);
    float floorz = -1.38 + 0.06 * sin(0.7 * x - 0.4 * y);
    z = lerp(z, floorz, basin);
    float r0 = saturate((radius - 6.15) / 0.90);
    float r1 = saturate((radius - 7.55) / 0.80);
    float rim = (r0 * r0 * (3.0 - 2.0 * r0)) * (1.0 - r1 * r1 * (3.0 - 2.0 * r1));
    float mouth_x = min(x, 9.4);
    float mouth_t = saturate((mouth_x - (-4.0)) / 11.5);
    float mouth_half = 1.85 - 0.35 * (mouth_t * mouth_t * (3.0 - 2.0 * mouth_t));
    float mouth = (x < 12.4 && abs(y - 0.15) < mouth_half + 0.35) ? 1.0 : 0.0;
    z = lerp(z, max(z, 1.22), rim * (1.0 - mouth));
}

return max(-8.0, min(3.6, z)) * 100.0;
"""

CLIP = """
if (DebugForce > 2.5) return TerrainZ < 0.0 ? 1.0 : 0.0;
if (DebugForce > 1.5) return 0.0;
if (DebugForce > 0.5) return WorldPos.z >= 0.0 ? 1.0 : 0.0;
float Above = WorldPos.z + BiasCm - TerrainZ;
float Mask = Above >= 0.0 ? 1.0 : 0.0;
return lerp(1.0, Mask, saturate(TerrainClip));
"""


def write_height_png(path):
    rows = []
    span = HEIGHT_MAX_CM - HEIGHT_MIN_CM
    for j in range(HEIGHT_N):
        y = -50.0 + j * 0.25
        raw = bytearray()
        for i in range(HEIGHT_N):
            x = -50.0 + i * 0.25
            z_cm = terrain_lab.height(x, y) * 100.0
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


def water_graph_clip(mat, texture):
    """v08.1 Gerstner water plus a displaced-XY terrain opacity mask."""
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_MASKED)
    mat.set_editor_property("opacity_mask_clip_value", 0.333)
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

    inputs = dict(GridPosition=node(mat, ue.MaterialExpressionPreSkinnedPosition, -3970, -1430))
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        param = vector(name, (0, 0, 0, 0), -4380, -1140 + i * 225)
        rgba = node(mat, ue.MaterialExpressionAppendVector, -3970, -1140 + i * 225)
        connect(param, rgba, "A")
        check(materials.connect_material_expressions(param, "A", rgba, "B"), name)
        inputs[f"W{i}"] = rgba
    inputs["Shape"] = vector("WaveShape", (0, 0, 0, 0), -3980, -140)
    offset = custom("Lagoon XYZ offset (cm)", lagoon.DISPLACEMENT, 3, -3500, -1430, **inputs)
    check(materials.connect_material_property(offset, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "blue lagoon displacement")
    field = interpolate(custom("Physical slope and XY", lagoon.GRADIENT, 4, -3500, -940, **inputs), -870)
    activity = interpolate(custom("Elevation and convergence", blue.ACTIVITY, 3, -3500, -450, **inputs), -360)
    seconds = scalar("SurfaceSeconds", 0, -2860, -1150)
    eye = node(mat, ue.MaterialExpressionCameraVectorWS, -2880, -1690)
    common = dict(Field=field, Seconds=seconds, Speed=scalar("RippleSpeed", .7, -2890, -1330))
    ripple = custom("Filtered broad and fine ripples", blue.ripple_code(), 3, -2150, -1470,
                    Strength=scalar("RippleStrength", .055, -2890, -1900),
                    FineStrength=scalar("FineRippleStrength", .62, -2890, -2110),
                    ToEye=eye, **common)
    transmission = custom("Shallow transmitted light", lagoon.TRANSMISSION, 1, -1920, 720,
                          Amount=scalar("ShallowLight", .14, -2420, 770), **common)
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

    world = node(mat, ue.MaterialExpressionWorldPosition, -2200, 980)
    terrain_z = custom("Displaced shelf height cm", SHELF_HEIGHT, 1, -1640, 980, WorldPos=world)
    clip = custom("Displaced terrain clip", CLIP, 1, -900, 1040,
                  WorldPos=world, TerrainZ=terrain_z,
                  TerrainClip=scalar("TerrainClip", 1.0, -1920, 1220),
                  BiasCm=scalar("ClipBiasCm", 0.0, -1920, 1300),
                  DebugForce=scalar("DebugForce", 0.0, -1920, 1380))
    check(materials.connect_material_property(clip, "", ue.MaterialProperty.MP_OPACITY_MASK),
          "terrain opacity mask")
    lab.finish(mat, water, ue.MaterialProperty.MP_FRONT_MATERIAL)


def cameras():
    return [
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
        ("GrazingWaterline", (-12.2, -28.0, 0.72), -6, 4, 48),
    ]


def build():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    saved = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v084TerrainBoundary"
    saved.mkdir(parents=True, exist_ok=True)
    png = saved / "T_ShelfHeight.png"
    write_height_png(png)
    texture = import_height_texture(png)

    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new terrain boundary")
    sand = lab.coast_material()
    rock = living.instance("MI_ContactRock", living.contact_material("M_ContactRock", rock=True))
    living.apply_defaults(rock, True)

    # Baseline capture uses the unchanged v08.1 opaque water graph.
    water_mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    blue.water_graph(water_mat)
    water = living.instance("MI_Lagoon", water_mat)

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
        mesh = lab.bake(f"WaterGrid_{cm}", coast.water_grid(cm), water)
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
    lagoon_actor.set_editor_properties(dict(fine_grid=fine, coarse_grid=coarse, profile=profile,
                                            horizontal_ratio=blue.RATIO, wave_variation=0.55))
    lagoon_actor.get_component_by_class(ue.StaticMeshComponent).set_static_mesh(fine)
    lab.lighting()
    for label, point, pitch, yaw, fov in cameras():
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
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "terrain boundary content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "terrain boundary map")
    ue.log(f"Terrain boundary built: {LEVEL}")
    ue.log("Height texture ready: " + texture.get_path_name())


def rebuild_water_material():
    for path in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(path):
            raise RuntimeError("Missing protected folder " + path)
    lab.ROOT = ROOT
    texture = check(ue.EditorAssetLibrary.load_asset(ROOT + "/T_ShelfHeight"), "load T_ShelfHeight")
    water_mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_Water"), "load M_Water")
    materials.delete_all_material_expressions(water_mat)
    water_graph_clip(water_mat, texture)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_Water", False), "save M_Water")
    water = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_Lagoon"), "load MI_Lagoon")
    materials.set_material_instance_parent(water, water_mat)
    materials.set_material_instance_scalar_parameter_value(water, "TerrainClip", 1.0)
    materials.set_material_instance_scalar_parameter_value(water, "ClipBiasCm", 0.0)
    materials.update_material_instance(water)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_Lagoon", False), "save MI_Lagoon")
    ue.log("Terrain boundary water material rebuilt")


if __name__ == "__main__":
    command = ue.SystemLibrary.get_command_line()
    if "-BoundaryRebuildMaterial" in command:
        rebuild_water_material()
    else:
        build()
