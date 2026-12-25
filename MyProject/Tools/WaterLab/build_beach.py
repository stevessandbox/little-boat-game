"""Generate the isolated beach-sheet and overtopping prototype. Never load protected maps."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
import build_lagoon as lagoon
import build_terrain as terrain_build
import coast
import terrain_beach
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v08Beach"
LEVEL = ROOT + "/L_WaterLab_v08Beach"

# Sink the Gerstner mesh behind the raised crest. The wave solve is unchanged.
# This only stops the height field leaking into the isolated basin.
BASIN_DISPLACEMENT = lagoon.PHASE + """
float3 Disp = float3(offset, dot(a, s + Shape.y*(2*s*s - 1)));
float2 P = GridPosition.xy * 0.01;
float Landward = step(0.95, P.x) * (1.0 - smoothstep(1.35, 1.90, abs(P.y - 8.0)));
float Basin = 1.0 - smoothstep(3.20, 3.75, length(P - float2(5.8, 8.0)));
Disp.z -= max(Landward, Basin) * 500.0;
return Disp;
"""

SOLVE = """
float3 World = WorldPos;
float TerrainZ = World.z - LiftCm;
float2 Delta = World.xy - WaterOrigin.xy;
float Yaw = radians(WaterOrigin.w);
float Cy = cos(-Yaw), Sy = sin(-Yaw);
float2 Target = float2(Delta.x*Cy - Delta.y*Sy, Delta.x*Sy + Delta.y*Cy);
float4 Kx = float4(W0.x, W1.x, W2.x, W3.x);
float4 Ky = float4(W0.y, W1.y, W2.y, W3.y);
float4 Amp = float4(W0.z, W1.z, W2.z, W3.z);
float4 PhaseNow = float4(W0.w, W1.w, W2.w, W3.w);
float2 U = Target;
float Height = 0;
float Speed = 0;
float2 Grad = 0;
for (int Iter = 0; Iter < 6; ++Iter)
{
    float4 Angle = U.x*Kx + U.y*Ky + PhaseNow;
    float4 S = sin(Angle), C = cos(Angle);
    float4 Dz = Amp * C * (1 + 4*WaveShape.y*S);
    Height = dot(Amp, S + WaveShape.y*(2*S*S - 1));
    Grad = float2(dot(Kx, Dz), dot(Ky, Dz));
    Speed = -dot(WaveOmega, Dz);
    float2 Offset = 0;
    float2 Drift = 0;
    float XX = 1, XY = 0, YY = 1;
    if (WaveShape.x > 0)
    {
        float4 B = WaveShape.x * Amp * rsqrt(max(Kx*Kx + Ky*Ky, 1e-20));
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
        break;
    }
    float Det = max(XX*YY - XY*XY, 1e-8);
    U -= float2(YY*Residual.x - XY*Residual.y, XX*Residual.y - XY*Residual.x) / Det;
}
float WaterZ = WaterOrigin.z + Height;
float DepthNow = WaterZ - TerrainZ;
"""

WPO = SOLVE + """
float SurfaceBlend = smoothstep(-DrapeCm, 0.0, DepthNow);
float BeachZ = TerrainZ + LiftCm;
float TargetZ = lerp(BeachZ, WaterZ, SurfaceBlend);
return float3(0, 0, TargetZ - World.z);
"""

SHEET = SOLVE + """
float3 N = normalize(VertexNormal);
float Slope = length(N.xy) / max(N.z, 0.08);
float Gentle = 1.0 - smoothstep(GentleSlope, SteepSlope, Slope);
float2 Metres = World.xy * 0.01;
float SillBand = 1.0 - smoothstep(1.55, 2.35, abs(Metres.y - 8.0));
float OnSill = SillBand * step(-8.4, Metres.x) * step(Metres.x, 9.4);
float InBasin = 1.0 - smoothstep(3.15, 3.70, length(Metres - float2(5.8, 8.0)));
OnSill = max(OnSill, InBasin);

// Keep a beach pixel only if the seaward path stays wet. An early
// accept on local depth treated a detached DepthNow > 8 cm pocket as
// lagoon water and left the inland puddle visible.
float Connected = 1.0;
float2 Seaward = N.xy;
if (dot(Seaward, Seaward) > 1e-5)
{
    Seaward = normalize(Seaward);
    [unroll]
    for (int Step = 1; Step <= 12; ++Step)
    {
        float DistCm = 22.0 * Step;
        float2 SampleXY = World.xy + Seaward * DistCm;
        float TerrainSample = TerrainZ - DistCm * Slope;
        float2 SampleDelta = SampleXY - WaterOrigin.xy;
        float2 SampleTarget = float2(SampleDelta.x*Cy - SampleDelta.y*Sy,
                                     SampleDelta.x*Sy + SampleDelta.y*Cy);
        float2 SampleU = SampleTarget;
        float SampleHeight = 0;
        for (int SampleIter = 0; SampleIter < 4; ++SampleIter)
        {
            float4 SampleAngle = SampleU.x*Kx + SampleU.y*Ky + PhaseNow;
            float4 SampleS = sin(SampleAngle), SampleC = cos(SampleAngle);
            SampleHeight = dot(Amp, SampleS + WaveShape.y*(2*SampleS*SampleS - 1));
            float2 SampleOffset = 0;
            float SampleXX = 1, SampleXY = 0, SampleYY = 1;
            if (WaveShape.x > 0)
            {
                float4 SampleB = WaveShape.x * Amp * rsqrt(max(Kx*Kx + Ky*Ky, 1e-20));
                SampleOffset = float2(dot(Kx, SampleB*SampleC), dot(Ky, SampleB*SampleC));
                SampleXX = 1 - dot(SampleB*SampleS, Kx*Kx);
                SampleXY = -dot(SampleB*SampleS, Kx*Ky);
                SampleYY = 1 - dot(SampleB*SampleS, Ky*Ky);
            }
            float2 SampleResidual = SampleU + SampleOffset - SampleTarget;
            if (dot(SampleResidual, SampleResidual) <= 1e-6)
            {
                break;
            }
            float SampleDet = max(SampleXX*SampleYY - SampleXY*SampleXY, 1e-8);
            SampleU -= float2(SampleYY*SampleResidual.x - SampleXY*SampleResidual.y,
                              SampleXX*SampleResidual.y - SampleXY*SampleResidual.x) / SampleDet;
        }
        float SampleDepth = WaterOrigin.z + SampleHeight - TerrainSample;
        if (SampleDepth < 0.0)
        {
            Connected = 0.0;
            break;
        }
    }
}

float Film = max(FilmCm, 3.0);
float Inland = smoothstep(-Film, -1.2, DepthNow);
float SeawardCover = 1.0 - smoothstep(5.0, 16.0, DepthNow);
float Leading = saturate((DepthNow + Film) / Film);
float BeachCover = Inland * SeawardCover * Leading * Connected * Gentle * (1.0 - OnSill);

float2 Approach = float2(-400.0, 800.0);
float2 ApproachU = Approach;
float ApproachHeight = 0;
for (int ApproachIter = 0; ApproachIter < 6; ++ApproachIter)
{
    float4 ApproachAngle = ApproachU.x*Kx + ApproachU.y*Ky + PhaseNow;
    float4 ApproachS = sin(ApproachAngle), ApproachC = cos(ApproachAngle);
    ApproachHeight = dot(Amp, ApproachS + WaveShape.y*(2*ApproachS*ApproachS - 1));
    float2 ApproachOffset = 0;
    float ApproachXX = 1, ApproachXY = 0, ApproachYY = 1;
    if (WaveShape.x > 0)
    {
        float4 ApproachB = WaveShape.x * Amp * rsqrt(max(Kx*Kx + Ky*Ky, 1e-20));
        ApproachOffset = float2(dot(Kx, ApproachB*ApproachC), dot(Ky, ApproachB*ApproachC));
        ApproachXX = 1 - dot(ApproachB*ApproachS, Kx*Kx);
        ApproachXY = -dot(ApproachB*ApproachS, Kx*Ky);
        ApproachYY = 1 - dot(ApproachB*ApproachS, Ky*Ky);
    }
    float2 ApproachResidual = ApproachU + ApproachOffset - Approach;
    if (dot(ApproachResidual, ApproachResidual) <= 1e-8)
    {
        break;
    }
    float ApproachDet = max(ApproachXX*ApproachYY - ApproachXY*ApproachXY, 1e-8);
    ApproachU -= float2(ApproachYY*ApproachResidual.x - ApproachXY*ApproachResidual.y,
                        ApproachXX*ApproachResidual.y - ApproachXY*ApproachResidual.x) / ApproachDet;
}
float Head = WaterOrigin.z + ApproachHeight - CrestZCm;
float Climb = smoothstep(0.0, 7.0, Head);
float FrontX = lerp(0.35, 7.4, saturate(Head / 22.0));
float BehindFront = 1.0 - smoothstep(FrontX, FrontX + 0.40, Metres.x);
float SpillThin = saturate(Head / 12.0) * lerp(0.55, 1.0, saturate((FrontX - Metres.x) / 1.6));
float SillCover = OnSill * Climb * BehindFront * SpillThin;

float Cover = saturate(max(BeachCover, SillCover)) * saturate(SheetAmount);
float Opacity = Cover * lerp(MinOpacity, MaxOpacity, saturate(0.35 + 0.65 * Leading));
if (OnSill > 0.5)
{
    Opacity = Cover * lerp(MinOpacity, MaxOpacity, saturate(0.40 + 0.60 * SpillThin));
}
if (DebugForce > 0.5)
{
    return float4(Cover, DepthNow, Head, Connected);
}
return float4(Opacity, DepthNow, Cover, Head);
"""

COLOUR = """
float3 WaterColour = BaseWaterColour.rgb * lerp(0.85, 1.18, saturate(0.45 + DepthNow / 24.0));
float3 Scene = SceneColour;
float Path = saturate(Cover);
float3 Tint = lerp(Scene, WaterColour, 0.55 + 0.30 * Path);
Tint = lerp(Tint, WaterColour, 0.28 * Path);
return Tint;
"""


def custom(mat, name, code, size, x, y, **pins):
    expr = node(mat, ue.MaterialExpressionCustom, x, y, description=name, code=code,
                output_type=getattr(ue.CustomMaterialOutputType, f"CMOT_FLOAT{size}"))
    for pin, source in pins.items():
        materials.add_custom_input(expr, pin)
        connect(source, expr, pin)
    return expr


def scalar(mat, name, value, x, y):
    return node(mat, ue.MaterialExpressionScalarParameter, x, y,
                parameter_name=name, default_value=value)


def vector(mat, name, color, x, y):
    return node(mat, ue.MaterialExpressionVectorParameter, x, y,
                parameter_name=name, default_value=ue.LinearColor(*color))


def rgba_param(mat, name, x, y):
    param = vector(mat, name, (0, 0, 0, 0), x, y)
    rgba = node(mat, ue.MaterialExpressionAppendVector, x + 400, y)
    connect(param, rgba, "A")
    check(materials.connect_material_expressions(param, "A", rgba, "B"), name)
    return rgba


def sheet_inputs(mat):
    inputs = {
        "WorldPos": node(mat, ue.MaterialExpressionWorldPosition, -2100, -80),
        "VertexNormal": node(mat, ue.MaterialExpressionVertexNormalWS, -2100, 40),
        "WaterOrigin": rgba_param(mat, "WaterOrigin", -2900, -80),
        "WaveShape": rgba_param(mat, "WaveShape", -2900, 80),
        "WaveOmega": rgba_param(mat, "WaveOmega", -2900, 240),
        "SheetAmount": scalar(mat, "SheetAmount", 1.0, -2500, 400),
        "FilmCm": scalar(mat, "FilmCm", 8.0, -2500, 480),
        "LiftCm": scalar(mat, "LiftCm", terrain_beach.LIFT_M * 100.0, -2500, 560),
        "DrapeCm": scalar(mat, "DrapeCm", 10.0, -2500, 640),
        "GentleSlope": scalar(mat, "GentleSlope", 0.22, -2500, 720),
        "SteepSlope": scalar(mat, "SteepSlope", 0.70, -2500, 800),
        "CrestZCm": scalar(mat, "CrestZCm", terrain_beach.CREST_Z * 100.0, -2500, 880),
        "MinOpacity": scalar(mat, "MinOpacity", 0.28, -2500, 960),
        "MaxOpacity": scalar(mat, "MaxOpacity", 0.74, -2500, 1040),
        "DebugForce": scalar(mat, "DebugForce", 0.0, -2500, 1120),
        "SceneColour": node(mat, ue.MaterialExpressionSceneColor, -2100, 200),
    }
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        inputs[f"W{i}"] = rgba_param(mat, name, -3300, -80 + i * 160)
    return inputs


def sheet_material(existing=None):
    if existing is None:
        mat = lab.new_asset("M_BeachSheet", ue.Material, ue.MaterialFactoryNew())
    else:
        mat = existing
        materials.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("disable_depth_test", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("translucency_lighting_mode",
                            ue.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    mat.set_editor_property("max_world_position_offset_displacement", 80.0)
    inputs = sheet_inputs(mat)
    scene_rgb = node(mat, ue.MaterialExpressionComponentMask, -1700, 220, r=True, g=True, b=True, a=False)
    connect(inputs["SceneColour"], scene_rgb, "")
    rest = node(mat, ue.MaterialExpressionPreSkinnedPosition, -2100, -280)
    rest_pixel = node(mat, ue.MaterialExpressionVertexInterpolator, -1700, -280)
    connect(rest, rest_pixel, materials.get_material_expression_input_names(rest_pixel)[0])
    vertex_inputs = {key: inputs[key] for key in (
        "WaterOrigin", "WaveShape", "WaveOmega", "LiftCm", "DrapeCm",
        "W0", "W1", "W2", "W3")}
    vertex_inputs["WorldPos"] = rest
    wpo = custom(mat, "Beach sheet lagoon-to-terrain drape", WPO, 3, -1500, -220, **vertex_inputs)
    check(materials.connect_material_property(wpo, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "beach sheet drape")
    pixel_inputs = dict(inputs)
    pixel_inputs["WorldPos"] = rest_pixel
    state = custom(mat, "Beach sheet and overtopping coverage", SHEET, 4, -1500, 80,
                   **{key: pixel_inputs[key] for key in pixel_inputs if key != "SceneColour"})
    opacity = node(mat, ue.MaterialExpressionComponentMask, -1100, 40, r=True, g=False, b=False, a=False)
    depth = node(mat, ue.MaterialExpressionComponentMask, -1100, 140, r=False, g=True, b=False, a=False)
    cover = node(mat, ue.MaterialExpressionComponentMask, -1100, 240, r=False, g=False, b=True, a=False)
    connect(state, opacity, "")
    connect(state, depth, "")
    connect(state, cover, "")
    colour = custom(mat, "Beach sheet composite", COLOUR, 3, -700, -40,
                    DepthNow=depth, Cover=cover, SceneColour=scene_rgb,
                    BaseWaterColour=vector(mat, "BaseWaterColour", (0.031, 0.30, 0.75, 1), -1100, 360))
    check(materials.connect_material_property(opacity, "", ue.MaterialProperty.MP_OPACITY), "beach sheet opacity")
    return lab.finish(mat, colour, ue.MaterialProperty.MP_EMISSIVE_COLOR)


def water_graph(mat):
    original = lagoon.DISPLACEMENT
    lagoon.DISPLACEMENT = BASIN_DISPLACEMENT
    try:
        blue.water_graph(mat)
    finally:
        lagoon.DISPLACEMENT = original


def instance(name, parent):
    result = lab.new_asset(name, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    materials.set_material_instance_parent(result, parent)
    materials.update_material_instance(result)
    return result


def apply_sheet_defaults(mi):
    values = {
        "SheetAmount": 1.0,
        "FilmCm": 8.0,
        "LiftCm": terrain_beach.LIFT_M * 100.0,
        "DrapeCm": 10.0,
        "GentleSlope": 0.22,
        "SteepSlope": 0.70,
        "CrestZCm": terrain_beach.CREST_Z * 100.0,
        "MinOpacity": 0.28,
        "MaxOpacity": 0.74,
        "DebugForce": 0.0,
    }
    for name, value in values.items():
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, name, value)


def contact_without_beach_wash():
    # Keep steep and rock contact. The beach sheet replaces the grey wash.
    original = terrain_build.CONTACT
    terrain_build.CONTACT = original.replace(
        "    Wash = Inland * Seaward * Gentle * Amount;",
        "    Wash = 0.0;")
    try:
        sand = instance("MI_ContactSand", terrain_build.contact_material("M_ContactSand"))
        rock = instance("MI_ContactRock", terrain_build.contact_material("M_ContactRock", rock=True))
    finally:
        terrain_build.CONTACT = original
    terrain_build.apply_defaults(sand, False)
    terrain_build.apply_defaults(rock, True)
    return sand, rock


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    terrain_build.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new beach sheet")
    sand, rock = contact_without_beach_wash()
    sheet = instance("MI_BeachSheet", sheet_material())
    apply_sheet_defaults(sheet)
    water_mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    water_graph(water_mat)
    water = instance("MI_Lagoon", water_mat)

    shelf_mesh = terrain_beach.shelf()
    shelf = lab.bake("Shelf", shelf_mesh, sand)
    actor = spawn(ue.StaticMeshActor, "Sand shelf", (0, 0, 0))
    actor.static_mesh_component.set_static_mesh(shelf)

    sheet_asset = lab.bake("BeachSheet", terrain_beach.sheet_band(shelf_mesh), sheet)
    rock_mesh = lab.bake("Rock", coast.rock(), rock)
    for label, point, yaw, scale in terrain_beach.rock_placements():
        placed = spawn(ue.StaticMeshActor, label, point, yaw)
        placed.static_mesh_component.set_static_mesh(rock_mesh)
        placed.static_mesh_component.set_render_custom_depth(True)
        placed.set_actor_scale3d(ue.Vector(*scale))

    boat_mesh = lab.bake("Boat", coast.boat(), lab.coast_material())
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
                                            horizontal_ratio=blue.RATIO))
    lagoon_actor.get_component_by_class(ue.StaticMeshComponent).set_static_mesh(fine)
    lab.lighting()
    cameras = [
        ("Gameplay", (-24, -20, 16), -32, 42, 62),
        ("Overhead", (1, 0, 62), -90, 90, 68),
        ("BeachClose", (-13.5, -28.0, 3.1), -14, 0, 50),
        ("BeachOverhead", (-4.0, -28.0, 16.0), -90, 90, 58),
        ("SteepClose", (-7.2, 24.8, 4.2), -10, 28, 50),
        ("SteepOverhead", (0.0, 28.0, 16.0), -90, 90, 58),
        ("OpenInletClose", (-18.8, 0.15, 4.0), -16, 0, 54),
        ("OpenInletOverhead", (-4.0, 0.15, 16.0), -90, 90, 58),
        ("SillClose", (-9.2, 8.0, 5.4), -26, 0, 54),
        ("SillOverhead", (0.6, 8.0, 18.0), -90, 90, 48),
        ("BasinClose", (5.8, 8.0, 11.0), -90, 90, 50),
        ("LakeOverhead", (16.2, 0.4, 16.0), -90, 90, 58),
        ("Shore", (-13.5, -28.0, 3.1), -14, 0, 50),
        ("Low", (-16.0, -18.0, 4.0), -16, 28, 54),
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
    shore.set_editor_properties(dict(water=lagoon_actor, shore_material=sand, rock_material=rock))
    wash = spawn(ue.ShallowWash, "Sheet | Beach and sill", (0, 0, 0))
    wash.wash_mesh.set_static_mesh(sheet_asset)
    wash.wash_mesh.set_material(0, sheet)
    wash.set_editor_properties(dict(water=lagoon_actor, wash_material=sheet, enable_connect=False))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "beach sheet content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "beach sheet map")
    ue.log(f"Beach sheet built: {LEVEL}")


def rebuild_material():
    lab.ROOT = ROOT
    terrain_build.ROOT = ROOT
    sheet_mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_BeachSheet"), "load M_BeachSheet")
    sheet_material(sheet_mat)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_BeachSheet", False), "save M_BeachSheet")
    sheet = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_BeachSheet"), "load MI_BeachSheet")
    materials.set_material_instance_parent(sheet, sheet_mat)
    materials.update_material_instance(sheet)
    apply_sheet_defaults(sheet)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_BeachSheet", False), "save MI_BeachSheet")
    ue.log("Beach sheet material rebuilt in place: /Game/WaterLab_v08Beach")


if __name__ == "__main__":
    if "-BeachRebuildMaterial" in sys.argv or ue.SystemLibrary.get_command_line().find("BeachRebuildMaterial") >= 0:
        rebuild_material()
    else:
        build()
