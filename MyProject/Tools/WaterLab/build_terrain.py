"""Generate the isolated terrain-contact prototype. Never load protected maps."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
import coast
import terrain_lab
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v07Terrain"
LEVEL = ROOT + "/L_WaterLab_v07Terrain"

# Inverse Gerstner sample matching SampleWaterSurface. Terrain height is the
# mesh Z. Slope comes from the vertex normal. This classifies contact; it does
# not change Gerstner displacement.
CONTACT = """
float3 World = WorldPos;
float TerrainZ = World.z;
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
float2 Drift = 0;
bool Solved = false;
for (int Iter = 0; Iter < 6; ++Iter)
{
    float4 Angle = U.x*Kx + U.y*Ky + PhaseNow;
    float4 S = sin(Angle), C = cos(Angle);
    float4 Dz = Amp * C * (1 + 4*WaveShape.y*S);
    Height = dot(Amp, S + WaveShape.y*(2*S*S - 1));
    Grad = float2(dot(Kx, Dz), dot(Ky, Dz));
    Speed = -dot(WaveOmega, Dz);
    float2 Offset = 0;
    Drift = 0;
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
if (ObstacleMode > 0.5)
{
    float Near = smoothstep(-10.0, -1.5, DepthNow) * (1.0 - smoothstep(8.0, 18.0, DepthNow));
    float Face = lerp(0.45, 1.0, Toward);
    Obstacle = Near * Face * lerp(0.35, 1.0, Incoming) * Amount;
    Wash = smoothstep(-6.0, 1.0, DepthNow) * (1.0 - smoothstep(10.0, 22.0, DepthNow)) * 0.35 * Amount;
}
else
{
    float Reach = max(WashReachCm, 4.0) * (1.0 + 0.22 * Advancing) + 5.5 * Jagged;
    float Inland = smoothstep(-(Reach + 8.0), -(0.18 * Reach), DepthNow);
    float Seaward = 1.0 - smoothstep(2.0, 10.0 + 4.0 * Jagged, DepthNow);
    Wash = Inland * Seaward * Gentle * Amount;
    float Band = smoothstep(-5.5, -0.4, DepthNow) * (1.0 - smoothstep(3.5, 11.0, DepthNow));
    Impact = Band * Steep * lerp(0.25, 1.0, Incoming) * lerp(0.55, 1.0, Toward) * Amount;
    Impact *= 0.72 + 0.28 * saturate(0.5 + 0.5 * NoiseB);
}
float Wet = saturate(max(Wash, max(Impact, Obstacle) * 0.65));
Wet = max(Wet, smoothstep(-3.0, 2.0, DepthNow) * 0.22 * Amount);
return float4(Wash, Wet, saturate(Impact + Obstacle), DepthNow);
"""

SAND = """
float3 Colour = Dry;
float3 WashColour = lerp(Dry * WetTint, BaseWaterColour.rgb * 1.15, 0.38);
Colour = lerp(Colour, Dry * WetTint, Wet * 0.72);
Colour = lerp(Colour, WashColour, Wash * 0.62);
float Foam = saturate(Impact);
float Fleck = 0.55 + 0.45 * saturate(Wash);
Colour = lerp(Colour, FoamColour, Foam * 0.70);
Colour = lerp(Colour, FoamColour, Wash * 0.16 * Fleck);
return Colour;
"""

ROCK = """
float3 Colour = lerp(Dry, Dry * WetTint, Wet);
Colour = lerp(Colour, FoamColour, Impact * 0.70);
return Colour;
"""

ROUGH = """
return lerp(DryRough, WetRough, Wet);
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


def wave_inputs(mat, obstacle=False):
    inputs = {
        "WorldPos": node(mat, ue.MaterialExpressionWorldPosition, -2100, -80),
        "VertexNormal": node(mat, ue.MaterialExpressionVertexNormalWS, -2100, 40),
        "WaterOrigin": rgba_param(mat, "WaterOrigin", -2900, -80),
        "WaveShape": rgba_param(mat, "WaveShape", -2900, 80),
        "WaveOmega": rgba_param(mat, "WaveOmega", -2900, 240),
        "ContactAmount": scalar(mat, "ContactAmount", 1.0, -2500, 400),
        "WashReachCm": scalar(mat, "WashReachCm", 28.0, -2500, 480),
        "Irregularity": scalar(mat, "Irregularity", 0.46, -2500, 560),
        "GentleSlope": scalar(mat, "GentleSlope", 0.22, -2500, 640),
        "SteepSlope": scalar(mat, "SteepSlope", 0.70, -2500, 720),
        "ObstacleMode": scalar(mat, "ObstacleMode", 1.0 if obstacle else 0.0, -2500, 800),
        "DebugForce": scalar(mat, "DebugForce", 0.0, -2500, 880),
        "ShoreBandCm": scalar(mat, "ShoreBandCm", 100.0, -2500, 960),
    }
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        inputs[f"W{i}"] = rgba_param(mat, name, -3300, -80 + i * 160)
    return inputs


def contact_material(name, rock=False):
    mat = lab.new_asset(name, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("two_sided", True)
    state = custom(mat, "Terrain contact classification", CONTACT, 4, -1500, 80,
                   **wave_inputs(mat, obstacle=rock))
    wash = node(mat, ue.MaterialExpressionComponentMask, -1100, 20, r=True, g=False, b=False, a=False)
    wet = node(mat, ue.MaterialExpressionComponentMask, -1100, 100, r=False, g=True, b=False, a=False)
    impact = node(mat, ue.MaterialExpressionComponentMask, -1100, 180, r=False, g=False, b=True, a=False)
    connect(state, wash, "")
    connect(state, wet, "")
    connect(state, impact, "")
    dry = node(mat, ue.MaterialExpressionVertexColor, -1100, -160)
    colour = custom(mat, "Contact colour", ROCK if rock else SAND, 3, -700, -40,
                    Dry=dry, Wet=wet, Wash=wash, Impact=impact,
                    WetTint=vector(mat, "WetTint",
                                   (0.42, 0.46, 0.48, 1) if rock else (0.50, 0.46, 0.38, 1),
                                   -1100, 300),
                    FoamColour=vector(mat, "FoamColour", (0.78, 0.84, 0.82, 1), -1100, 460),
                    BaseWaterColour=vector(mat, "BaseWaterColour", (0.031, 0.30, 0.75, 1), -1100, 560))
    rough = custom(mat, "Wet roughness", ROUGH, 1, -700, 220,
                   Wet=wet,
                   DryRough=scalar(mat, "DryRoughness", 0.83, -1100, 680),
                   WetRough=scalar(mat, "WetRoughness", 0.40 if rock else 0.46, -1100, 760))
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), name)
    return lab.finish(mat, colour, ue.MaterialProperty.MP_BASE_COLOR)


def instance(name, parent):
    result = lab.new_asset(name, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    materials.set_material_instance_parent(result, parent)
    materials.update_material_instance(result)
    return result


def apply_defaults(mi, rock=False):
    values = {
        "ContactAmount": 1.0,
        "WashReachCm": 28.0,
        "Irregularity": 0.46,
        "GentleSlope": 0.22,
        "SteepSlope": 0.70,
        "ObstacleMode": 1.0 if rock else 0.0,
        "DebugForce": 0.0,
    }
    for name, value in values.items():
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, name, value)


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new terrain contact")
    sand = instance("MI_ContactSand", contact_material("M_ContactSand"))
    rock = instance("MI_ContactRock", contact_material("M_ContactRock", rock=True))
    apply_defaults(sand, False)
    apply_defaults(rock, True)
    water_mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    blue.water_graph(water_mat)
    water = instance("MI_Lagoon", water_mat)

    shelf = lab.bake("Shelf", terrain_lab.shelf(), sand)
    actor = spawn(ue.StaticMeshActor, "Sand shelf", (0, 0, 0))
    actor.static_mesh_component.set_static_mesh(shelf)

    rock_mesh = lab.bake("Rock", coast.rock(), rock)
    for label, point, yaw, scale in terrain_lab.rock_placements():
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
    lagoon = spawn(ue.LagoonSurface, "Water | Blue lagoon", (0, 0, 0))
    lagoon.set_editor_properties(dict(fine_grid=fine, coarse_grid=coarse, profile=profile,
                                      horizontal_ratio=blue.RATIO))
    lagoon.get_component_by_class(ue.StaticMeshComponent).set_static_mesh(fine)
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
    boat.get_editor_property("buoyancy").set_editor_property("water", lagoon)
    check(lab.actors.destroy_actor(proxy), "remove static presentation")

    shore = spawn(ue.LivingShore, "Contact | Terrain shoreline", (0, 0, 0))
    shore.set_editor_properties(dict(water=lagoon, shore_material=sand, rock_material=rock))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "terrain contact content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "terrain contact map")
    ue.log(f"Terrain contact built: {LEVEL}")


def rebuild_material():
    lab.ROOT = ROOT
    sand_mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_ContactSand"), "load M_ContactSand")
    materials.delete_all_material_expressions(sand_mat)
    contact_material_rebuild(sand_mat, False)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_ContactSand", False), "save M_ContactSand")
    rock_mat = check(ue.EditorAssetLibrary.load_asset(ROOT + "/M_ContactRock"), "load M_ContactRock")
    materials.delete_all_material_expressions(rock_mat)
    contact_material_rebuild(rock_mat, True)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/M_ContactRock", False), "save M_ContactRock")
    sand = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_ContactSand"), "load MI_ContactSand")
    rock = check(ue.EditorAssetLibrary.load_asset(ROOT + "/MI_ContactRock"), "load MI_ContactRock")
    materials.set_material_instance_parent(sand, sand_mat)
    materials.set_material_instance_parent(rock, rock_mat)
    materials.update_material_instance(sand)
    materials.update_material_instance(rock)
    apply_defaults(sand, False)
    apply_defaults(rock, True)
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_ContactSand", False), "save MI_ContactSand")
    check(ue.EditorAssetLibrary.save_asset(ROOT + "/MI_ContactRock", False), "save MI_ContactRock")
    ue.log("Terrain contact materials rebuilt in place: /Game/WaterLab_v07Terrain")


def contact_material_rebuild(mat, rock=False):
    mat.set_editor_property("two_sided", True)
    state = custom(mat, "Terrain contact classification", CONTACT, 4, -1500, 80,
                   **wave_inputs(mat, obstacle=rock))
    wash = node(mat, ue.MaterialExpressionComponentMask, -1100, 20, r=True, g=False, b=False, a=False)
    wet = node(mat, ue.MaterialExpressionComponentMask, -1100, 100, r=False, g=True, b=False, a=False)
    impact = node(mat, ue.MaterialExpressionComponentMask, -1100, 180, r=False, g=False, b=True, a=False)
    connect(state, wash, "")
    connect(state, wet, "")
    connect(state, impact, "")
    dry = node(mat, ue.MaterialExpressionVertexColor, -1100, -160)
    colour = custom(mat, "Contact colour", ROCK if rock else SAND, 3, -700, -40,
                    Dry=dry, Wet=wet, Wash=wash, Impact=impact,
                    WetTint=vector(mat, "WetTint",
                                   (0.42, 0.46, 0.48, 1) if rock else (0.50, 0.46, 0.38, 1),
                                   -1100, 300),
                    FoamColour=vector(mat, "FoamColour", (0.78, 0.84, 0.82, 1), -1100, 560),
                    BaseWaterColour=vector(mat, "BaseWaterColour", (0.031, 0.30, 0.75, 1), -1100, 560))
    rough = custom(mat, "Wet roughness", ROUGH, 1, -700, 220,
                   Wet=wet,
                   DryRough=scalar(mat, "DryRoughness", 0.83, -1100, 680),
                   WetRough=scalar(mat, "WetRoughness", 0.40 if rock else 0.46, -1100, 760))
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), mat.get_name())
    return lab.finish(mat, colour, ue.MaterialProperty.MP_BASE_COLOR)


if __name__ == "__main__":
    if "-TerrainRebuildMaterial" in sys.argv or ue.SystemLibrary.get_command_line().find("TerrainRebuildMaterial") >= 0:
        rebuild_material()
    else:
        build()
