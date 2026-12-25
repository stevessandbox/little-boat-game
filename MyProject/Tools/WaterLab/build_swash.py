"""Generate the isolated straight-beach swash prototype. Never load protected maps."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
import coast
import terrain_swash
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v09Swash"
LEVEL = ROOT + "/L_WaterLab_v09Swash"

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

SHEET = """
float2 UV = (WorldPos.xy - SwashRect.xy) * SwashRect.zw;
float4 State = SwashState.SampleLevel(SwashStateSampler, saturate(UV), 0);
float FrontX = State.r;
float LineX = State.g;
float Inland = smoothstep(LineX - JoinCm, LineX + 10.0, WorldPos.x);
float Leading = 1.0 - smoothstep(FrontX - LeadCm, FrontX + 3.0, WorldPos.x);
float Open = step(LineX + 4.0, FrontX);
float Cover = saturate(Inland * Leading * Open * SheetAmount);
float Width = max(FrontX - LineX, 12.0);
float Thin = saturate((FrontX - WorldPos.x) / Width);
float Opacity = Cover * lerp(MinOpacity, MaxOpacity, Thin);
if (DebugForce > 0.5)
{
    return float4(Cover, FrontX, LineX, Thin);
}
return float4(Opacity, Thin, Cover, FrontX);
"""

COLOUR = """
float3 WaterColour = BaseWaterColour.rgb * lerp(0.92, 1.12, saturate(Thin));
float3 Scene = SceneColour;
float Path = saturate(Cover);
float3 Tint = lerp(Scene, WaterColour, 0.28 + 0.22 * Path * Thin);
Tint = lerp(Tint, WaterColour, 0.10 * Path * Thin);
return Tint;
"""

SAND = """
float2 UV = (WorldPos.xy - SwashRect.xy) * SwashRect.zw;
float Wet = 0.0;
if (UV.x >= 0.0 && UV.x <= 1.0 && UV.y >= 0.0 && UV.y <= 1.0)
{
    Wet = SwashState.SampleLevel(SwashStateSampler, UV, 0).b;
}
Wet = saturate(Wet * WetAmount);
float3 Dry = VertexColour;
float3 Colour = lerp(Dry, Dry * WetTint.rgb, Wet);
float Rough = lerp(DryRoughness, WetRoughness, Wet);
return float4(Colour, Rough);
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


def swash_texture(mat, x, y):
    tex = node(mat, ue.MaterialExpressionTextureObjectParameter, x, y,
               parameter_name="SwashState")
    white = ue.EditorAssetLibrary.load_asset("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture")
    if white:
        tex.set_editor_property("texture", white)
    try:
        tex.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    except Exception:
        pass
    return tex


def sheet_inputs(mat):
    inputs = {
        "WorldPos": node(mat, ue.MaterialExpressionWorldPosition, -2100, -80),
        "WaterOrigin": rgba_param(mat, "WaterOrigin", -2900, -80),
        "WaveShape": rgba_param(mat, "WaveShape", -2900, 80),
        "WaveOmega": rgba_param(mat, "WaveOmega", -2900, 240),
        "SwashRect": rgba_param(mat, "SwashRect", -2900, 400),
        "SwashState": swash_texture(mat, -2500, 1660),
        "SheetAmount": scalar(mat, "SheetAmount", 1.0, -2500, 480),
        "LiftCm": scalar(mat, "LiftCm", terrain_swash.LIFT_M * 100.0, -2500, 560),
        "DrapeCm": scalar(mat, "DrapeCm", 10.0, -2500, 640),
        "JoinCm": scalar(mat, "JoinCm", 18.0, -2500, 720),
        "LeadCm": scalar(mat, "LeadCm", 22.0, -2500, 800),
        "MinOpacity": scalar(mat, "MinOpacity", 0.08, -2500, 880),
        "MaxOpacity": scalar(mat, "MaxOpacity", 0.36, -2500, 960),
        "DebugForce": scalar(mat, "DebugForce", 0.0, -2500, 1040),
        "SceneColour": node(mat, ue.MaterialExpressionSceneColor, -2100, 200),
    }
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        inputs[f"W{i}"] = rgba_param(mat, name, -3300, -80 + i * 160)
    return inputs


def sheet_material(existing=None):
    if existing is None:
        mat = lab.new_asset("M_SwashSheet", ue.Material, ue.MaterialFactoryNew())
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
    wpo = custom(mat, "Swash sheet lagoon-to-terrain drape", WPO, 3, -1500, -220, **vertex_inputs)
    check(materials.connect_material_property(wpo, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "swash sheet drape")
    pixel_inputs = {
        "WorldPos": rest_pixel,
        "SwashRect": inputs["SwashRect"],
        "SwashState": inputs["SwashState"],
        "SheetAmount": inputs["SheetAmount"],
        "JoinCm": inputs["JoinCm"],
        "LeadCm": inputs["LeadCm"],
        "MinOpacity": inputs["MinOpacity"],
        "MaxOpacity": inputs["MaxOpacity"],
        "DebugForce": inputs["DebugForce"],
    }
    state = custom(mat, "Swash sheet coverage from moving front", SHEET, 4, -1500, 80, **pixel_inputs)
    opacity = node(mat, ue.MaterialExpressionComponentMask, -1100, 40, r=True, g=False, b=False, a=False)
    thin = node(mat, ue.MaterialExpressionComponentMask, -1100, 140, r=False, g=True, b=False, a=False)
    cover = node(mat, ue.MaterialExpressionComponentMask, -1100, 240, r=False, g=False, b=True, a=False)
    connect(state, opacity, "")
    connect(state, thin, "")
    connect(state, cover, "")
    colour = custom(mat, "Swash sheet composite", COLOUR, 3, -700, -40,
                    Thin=thin, Cover=cover, SceneColour=scene_rgb,
                    BaseWaterColour=vector(mat, "BaseWaterColour", (0.038, 0.32, 0.68, 1), -1100, 360))
    check(materials.connect_material_property(opacity, "", ue.MaterialProperty.MP_OPACITY), "swash sheet opacity")
    return lab.finish(mat, colour, ue.MaterialProperty.MP_EMISSIVE_COLOR)


def sand_material(existing=None):
    if existing is None:
        mat = lab.new_asset("M_SwashSand", ue.Material, ue.MaterialFactoryNew())
    else:
        mat = existing
        materials.delete_all_material_expressions(mat)
    mat.set_editor_property("two_sided", True)
    vertex = node(mat, ue.MaterialExpressionVertexColor, -1600, 80)
    vertex_rgb = node(mat, ue.MaterialExpressionComponentMask, -1400, 80, r=True, g=True, b=True, a=False)
    connect(vertex, vertex_rgb, "")
    inputs = {
        "WorldPos": node(mat, ue.MaterialExpressionWorldPosition, -1600, -40),
        "VertexColour": vertex_rgb,
        "SwashRect": rgba_param(mat, "SwashRect", -2200, -40),
        "SwashState": swash_texture(mat, -2200, 160),
        "WetAmount": scalar(mat, "WetAmount", 1.0, -2200, 320),
        "WetTint": vector(mat, "WetTint", (0.52, 0.48, 0.40, 1), -2200, 420),
        "DryRoughness": scalar(mat, "DryRoughness", 0.84, -2200, 540),
        "WetRoughness": scalar(mat, "WetRoughness", 0.48, -2200, 620),
    }
    state = custom(mat, "Independent wet-sand response", SAND, 4, -1100, 40, **inputs)
    colour = node(mat, ue.MaterialExpressionComponentMask, -700, 0, r=True, g=True, b=True, a=False)
    rough = node(mat, ue.MaterialExpressionComponentMask, -700, 120, r=False, g=False, b=False, a=True)
    connect(state, colour, "")
    connect(state, rough, "")
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), "wet sand roughness")
    return lab.finish(mat, colour, ue.MaterialProperty.MP_BASE_COLOR)


def instance(name, parent):
    result = lab.new_asset(name, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    materials.set_material_instance_parent(result, parent)
    materials.update_material_instance(result)
    return result


def apply_sheet_defaults(mi):
    values = {
        "SheetAmount": 1.0,
        "LiftCm": terrain_swash.LIFT_M * 100.0,
        "DrapeCm": 10.0,
        "JoinCm": 18.0,
        "LeadCm": 22.0,
        "MinOpacity": 0.08,
        "MaxOpacity": 0.36,
        "DebugForce": 0.0,
    }
    for name, value in values.items():
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, name, value)


def apply_sand_defaults(mi):
    values = {
        "WetAmount": 1.0,
        "DryRoughness": 0.84,
        "WetRoughness": 0.48,
    }
    for name, value in values.items():
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, name, value)
    ue.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
        mi, "WetTint", ue.LinearColor(0.52, 0.48, 0.40, 1.0))


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new swash beach")
    sand = instance("MI_SwashSand", sand_material())
    apply_sand_defaults(sand)
    sheet = instance("MI_SwashSheet", sheet_material())
    apply_sheet_defaults(sheet)
    water_mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    blue.water_graph(water_mat)
    water = instance("MI_Lagoon", water_mat)

    shelf_mesh = terrain_swash.shelf()
    shelf = lab.bake("Shelf", shelf_mesh, sand)
    actor = spawn(ue.StaticMeshActor, "Sand shelf", (0, 0, 0))
    actor.static_mesh_component.set_static_mesh(shelf)

    sheet_asset = lab.bake("SwashSheet", terrain_swash.sheet_band(shelf_mesh), sheet)
    sheet_actor = spawn(ue.StaticMeshActor, "Swash sheet", (0, 0, 0))
    sheet_actor.static_mesh_component.set_static_mesh(sheet_asset)
    sheet_actor.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    sheet_actor.static_mesh_component.set_cast_shadow(False)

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
        ("Gameplay", (-16.5, -28.0, 5.4), -16, 8, 56),
        ("Overhead", (-4.0, -28.0, 28.0), -90, 90, 62),
        ("BeachClose", (-8.6, -32.4, 1.72), -11, 58, 52),
        ("BeachOverhead", (-4.8, -28.0, 11.2), -90, 90, 46),
        ("Shore", (-8.6, -32.4, 1.72), -11, 58, 52),
        ("Low", (-13.4, -26.8, 2.8), -12, 10, 50),
    ]
    for label, point, pitch, yaw, fov in cameras:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    swash = spawn(ue.BeachSwash, "Swash | Straight beach", (0, 0, 0))
    swash.set_editor_properties(dict(water=lagoon_actor, sheet_material=sheet, sand_material=sand,
                                     sheet_amount=1.0, wet_amount=1.0))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "swash content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "swash map")
    ue.log(f"Beach swash built: {LEVEL}")


def rebuild_material():
    lab.ROOT = ROOT
    sheet_mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_SwashSheet"), "load M_SwashSheet")
    sheet_material(sheet_mat)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_SwashSheet", False), "save M_SwashSheet")
    sheet = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_SwashSheet"), "load MI_SwashSheet")
    materials.set_material_instance_parent(sheet, sheet_mat)
    materials.update_material_instance(sheet)
    apply_sheet_defaults(sheet)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_SwashSheet", False), "save MI_SwashSheet")
    sand_mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_SwashSand"), "load M_SwashSand")
    sand_material(sand_mat)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_SwashSand", False), "save M_SwashSand")
    sand = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_SwashSand"), "load MI_SwashSand")
    materials.set_material_instance_parent(sand, sand_mat)
    materials.update_material_instance(sand)
    apply_sand_defaults(sand)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_SwashSand", False), "save MI_SwashSand")
    ue.log("Beach swash materials rebuilt in place: /Game/WaterLab_v09Swash")


def rebuild_mesh():
    lab.ROOT = ROOT
    if not ue.EditorLoadingAndSavingUtils.load_map(LEVEL):
        raise RuntimeError("Could not load " + LEVEL)
    sheet = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_SwashSheet"), "load MI_SwashSheet")
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    sheet_actor = next((actor for actor in actors.get_all_level_actors()
                        if actor.get_actor_label() == "Swash sheet"), None)
    if sheet_actor is None:
        raise RuntimeError("Missing Swash sheet actor")
    if ue.EditorAssetLibrary.does_asset_exist(ROOT + "/SM_SwashSheet"):
        check(ue.EditorAssetLibrary.delete_asset(ROOT + "/SM_SwashSheet"), "delete SM_SwashSheet")
    shelf_mesh = terrain_swash.shelf()
    sheet_asset = lab.bake("SwashSheet", terrain_swash.sheet_band(shelf_mesh), sheet)
    sheet_actor.static_mesh_component.set_static_mesh(sheet_asset)
    sheet_actor.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    sheet_actor.static_mesh_component.set_cast_shadow(False)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/SM_SwashSheet", False), "save SM_SwashSheet")
    check(ue.EditorLoadingAndSavingUtils.save_map(
        ue.EditorLevelLibrary.get_editor_world(), LEVEL), "save swash map")
    ue.log("Beach swash sheet mesh rebuilt in place: /Game/WaterLab_v09Swash/SM_SwashSheet")


if __name__ == "__main__":
    command = ue.SystemLibrary.get_command_line()
    if "-SwashRebuildMaterial" in sys.argv or command.find("SwashRebuildMaterial") >= 0:
        rebuild_material()
    elif "-SwashRebuildMesh" in sys.argv or command.find("SwashRebuildMesh") >= 0:
        rebuild_mesh()
    else:
        build()
