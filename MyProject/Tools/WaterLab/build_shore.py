"""Generate WaterLab v0.5 living shoreline. Never load or edit a reference map."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
import build_lab as lab
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v05"
LEVEL = ROOT + "/L_WaterLab_v05"

# Inverse Gerstner sample matching ALagoonSurface::SampleWaterSurface.
# History ages rewind the published phase; they do not invent a second clock.
SHORE = """
float3 World = WorldPos;
float2 Delta = World.xy - WaterOrigin.xy;
float Yaw = radians(WaterOrigin.w);
float Cy = cos(-Yaw), Sy = sin(-Yaw);
float2 Target = float2(Delta.x*Cy - Delta.y*Sy, Delta.x*Sy + Delta.y*Cy);
if (World.z > WaterOrigin.z + ShoreBandCm)
{
    return float4(-ShoreBandCm, 0, 0, 0);
}
if (World.z < WaterOrigin.z - ShoreBandCm)
{
    return float4(ShoreBandCm, 1, 0, 0);
}
float Ages[4] = {0, Age1, Age2, Age3};
float Depths[4] = {0, 0, 0, 0};
float SpeedNow = 0;
float4 Kx = float4(W0.x, W1.x, W2.x, W3.x);
float4 Ky = float4(W0.y, W1.y, W2.y, W3.y);
float4 Amp = float4(W0.z, W1.z, W2.z, W3.z);
float4 PhaseNow = float4(W0.w, W1.w, W2.w, W3.w);
for (int H = 0; H < 4; ++H)
{
    float2 U = Target;
    float Height = 0;
    float Speed = 0;
    float2 Drift = 0;
    float2 Grad = 0;
    float XX = 1, XY = 0, YY = 1;
    bool Solved = false;
    for (int Iter = 0; Iter < 6; ++Iter)
    {
        float4 Phase = PhaseNow + WaveOmega * Ages[H];
        float4 Angle = U.x*Kx + U.y*Ky + Phase;
        float4 S = sin(Angle), C = cos(Angle);
        float4 Dz = Amp * C * (1 + 4*WaveShape.y*S);
        Height = dot(Amp, S + WaveShape.y*(2*S*S - 1));
        Grad = float2(dot(Kx, Dz), dot(Ky, Dz));
        Speed = -dot(WaveOmega, Dz);
        float2 Offset = 0;
        Drift = 0;
        XX = 1; XY = 0; YY = 1;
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
            Speed = Speed - dot(G, Drift);
            Solved = true;
            break;
        }
        float Det = max(XX*YY - XY*XY, 1e-8);
        U -= float2(YY*Residual.x - XY*Residual.y, XX*Residual.y - XY*Residual.x) / Det;
    }
    if (!Solved)
    {
        Height = 0;
        Speed = 0;
    }
    Depths[H] = WaterOrigin.z + Height - World.z;
    if (H == 0)
    {
        SpeedNow = Speed;
    }
}
float Wet = smoothstep(-2.5, 2.0, Depths[0]);
Wet = max(Wet, smoothstep(-2.5, 2.0, Depths[1]) * exp(-Ages[1] / max(Tau, 0.2)));
Wet = max(Wet, smoothstep(-2.5, 2.0, Depths[2]) * exp(-Ages[2] / max(Tau, 0.2)));
Wet = max(Wet, smoothstep(-2.5, 2.0, Depths[3]) * exp(-Ages[3] / max(Tau, 0.2)));
float Depth = Depths[0];
float Advancing = saturate(SpeedNow / 18.0);
// Lip sits on the exposed waterline; the 3-8 cm band is the shallow wash.
float Lip = smoothstep(-2.2, 0.3, Depth) * (1 - smoothstep(2.4, 5.2, Depth));
float Band = smoothstep(FoamMinCm - 1.0, FoamMinCm, Depth) * (1 - smoothstep(FoamMaxCm, FoamMaxCm + 2.5, Depth));
float Edge = max(Lip, Band);
float2 P = World.xy * 0.01;
float Breaks = 0.50 + 0.25*sin(2.8*P.y + P.x) + 0.25*sin(6.3*P.x - P.y);
Breaks *= 0.72 + 0.28*sin(P.x*11.3 + P.y*7.1);
float Foam = Edge * smoothstep(0.22, 0.74, Breaks) * lerp(0.28, 1.0, Advancing) * FoamIntensity;
return float4(Depth, saturate(Wet), saturate(Foam), Advancing);
"""

SAND = """
float3 WetColour = Dry * WetTint;
float3 Colour = lerp(Dry, WetColour, Wet);
Colour = lerp(Colour, FoamColour, Foam);
return Colour;
"""

ROCK = """
float3 WetColour = Dry * WetTint;
float3 Colour = lerp(Dry, WetColour, Wet);
Colour = lerp(Colour, FoamColour, Foam * 0.72);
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
    # Vector parameters expose RGB by default; phase, yaw and omega.w live in A.
    param = vector(mat, name, (0, 0, 0, 0), x, y)
    rgba = node(mat, ue.MaterialExpressionAppendVector, x + 400, y)
    connect(param, rgba, "A")
    check(materials.connect_material_expressions(param, "A", rgba, "B"), name)
    return rgba


def wave_inputs(mat):
    inputs = {
        "WorldPos": node(mat, ue.MaterialExpressionWorldPosition, -2100, -80),
        "WaterOrigin": rgba_param(mat, "WaterOrigin", -2900, -80),
        "WaveShape": rgba_param(mat, "WaveShape", -2900, 80),
        "WaveOmega": rgba_param(mat, "WaveOmega", -2900, 240),
        "Age1": scalar(mat, "HistoryAge1", 0.5, -2500, 400),
        "Age2": scalar(mat, "HistoryAge2", 1.5, -2500, 520),
        "Age3": scalar(mat, "HistoryAge3", 3.0, -2500, 640),
        "Tau": scalar(mat, "HistoryTau", 2.4, -2500, 760),
        "FoamMinCm": scalar(mat, "FoamMinCm", 3.0, -2500, 880),
        "FoamMaxCm": scalar(mat, "FoamMaxCm", 8.0, -2500, 1000),
        "FoamIntensity": scalar(mat, "FoamIntensity", 0.58, -2500, 1120),
        "ShoreBandCm": scalar(mat, "ShoreBandCm", 100.0, -2500, 1240),
    }
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        inputs[f"W{i}"] = rgba_param(mat, name, -3300, -80 + i * 160)
    return inputs


def shore_material(name, rock=False):
    mat = lab.new_asset(name, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("two_sided", True)
    state = custom(mat, "Wave intersection, wetness and foam", SHORE, 4, -1500, 80, **wave_inputs(mat))
    wet = node(mat, ue.MaterialExpressionComponentMask, -1100, 40, r=False, g=True, b=False, a=False)
    foam = node(mat, ue.MaterialExpressionComponentMask, -1100, 160, r=False, g=False, b=True, a=False)
    connect(state, wet, "")
    connect(state, foam, "")
    dry = node(mat, ue.MaterialExpressionVertexColor, -1100, -160)
    colour = custom(mat, "Wet sand or rock", ROCK if rock else SAND, 3, -700, -40,
                    Dry=dry, Wet=wet, Foam=foam,
                    WetTint=vector(mat, "WetTint",
                                   (0.42, 0.46, 0.48, 1) if rock else (0.46, 0.42, 0.36, 1),
                                   -1100, 300),
                    FoamColour=vector(mat, "FoamColour", (0.88, 0.91, 0.89, 1), -1100, 460))
    rough = custom(mat, "Wet roughness", ROUGH, 1, -700, 220,
                   Wet=wet,
                   DryRough=scalar(mat, "DryRoughness", 0.83, -1100, 620),
                   WetRough=scalar(mat, "WetRoughness", 0.38 if rock else 0.42, -1100, 740))
    check(materials.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS), name)
    return lab.finish(mat, colour, ue.MaterialProperty.MP_BASE_COLOR)


def instance(name, parent):
    result = lab.new_asset(name, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    materials.set_material_instance_parent(result, parent)
    materials.update_material_instance(result)
    return result


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new living shore")
    land = lab.coast_material()
    sand = instance("MI_Shore", shore_material("M_Shore"))
    rock = instance("MI_ShoreRock", shore_material("M_ShoreRock", rock=True))
    water_mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    blue.water_graph(water_mat)
    water = instance("MI_Lagoon", water_mat)
    for name, shape, placements in lab.coast.scene(living=True):
        material = sand if name == "Shelf" else rock if name == "Rock" else land
        mesh = lab.bake(name, shape, material)
        for label, point, yaw, scale in placements:
            actor = spawn(ue.StaticMeshActor, label, point, yaw)
            component = actor.static_mesh_component
            if name == "Boat":
                component.set_mobility(ue.ComponentMobility.MOVABLE)
            component.set_static_mesh(mesh)
            actor.set_actor_scale3d(ue.Vector(*scale))

    def grid(cm):
        mesh = lab.bake(f"WaterGrid_{cm}", lab.coast.water_grid(cm), water)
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
    for label, point, pitch, yaw, fov in [
        ("Gameplay", (0, -21, 25), -46, 90, 60),
        ("Overhead", (0, 4, 43), -90, 90, 68),
        ("Low", (-6, -13, 6.3), -23.2, 65, 54),
        ("Crest", (-11, -9, 1.28), -9, 38, 48),
        ("Shore", (-1.8, -10.6, 2.9), -17, 46, 46),
    ]:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)

    placed = lab.actors.get_all_level_actors()
    proxy, = [a for a in placed if a.get_actor_label() == "Boat proxy"]
    mesh = proxy.static_mesh_component.get_editor_property("static_mesh")
    check(mesh.get_path_name().startswith(ROOT + "/SM_Boat."), "independent boat mesh")
    boat = check(lab.actors.spawn_actor_from_class(
        ue.FloatingBoat, proxy.get_actor_location(), proxy.get_actor_rotation()), "floating boat")
    boat.set_actor_label("Boat | Moored sailboat")
    boat.set_actor_scale3d(proxy.get_actor_scale3d())
    boat.get_editor_property("visual").set_static_mesh(mesh)
    boat.get_editor_property("buoyancy").set_editor_property("water", lagoon)
    check(lab.actors.destroy_actor(proxy), "remove static presentation")

    shore = spawn(ue.LivingShore, "Shore | Living shoreline", (0, 0, 0))
    shore.set_editor_properties(dict(water=lagoon, shore_material=sand, rock_material=rock))
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "living shore content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "living shore map")
    ue.log(f"Living shore built: {LEVEL}")


if __name__ == "__main__":
    build()
