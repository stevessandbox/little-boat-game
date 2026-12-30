"""Prototype 06 materials: forest floor, grass and ground cover.

The floor shader keeps the Prototype 03 beach, wet sand, slope rock and seabed
unchanged and replaces only the interior soil and turf.
"""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import LAND, SAMP, T1, T3, Graph, _link, _node, _prop, instance  # noqa: E402,F401

MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

FLOOR = """
// Forest floor. Floor mask: R turf, G moisture, B leaf litter, A rock proximity.
float4 F = Floor.SampleLevel(GlobalBilinearClampedSampler, P.xy / (2.0 * FloorHalf) + 0.5, 0);
float2 fuv = P.xy / FloorTile;
float2 fuv2 = float2(P.x * 0.6 + P.y * 0.8, -P.x * 0.8 + P.y * 0.6) / (FloorTile * 1.7);
float swap = smoothstep(0.42, 0.58, mid.r);
float4 turf = lerp(S(Turf, fuv), S(Turf, fuv2), swap);
float4 earth = lerp(S(Earth, fuv), S(Earth, fuv2), swap);
float4 lit = lerp(S(Litter, fuv), S(Litter, fuv2), swap);
float2 nT = lerp(S(TurfN, fuv).rg, S(TurfN, fuv2).rg, swap) * 2 - 1;
float2 nE = lerp(S(EarthN, fuv).rg, S(EarthN, fuv2).rg, swap) * 2 - 1;
float2 nL = lerp(S(LitterN, fuv).rg, S(LitterN, fuv2).rg, swap) * 2 - 1;

float litW = saturate((F.b - 0.45 + brk * 0.6 + (lit.a - earth.a) * 0.4) * 3.0 + 0.5) * LitterAmount;
float turfW = smoothstep(0.0, 1.0, saturate((F.r - 0.45 + brk * 0.45 + (turf.a - earth.a) * 0.3) * 2.2 + 0.5));
float moist = saturate(F.g + brk * 0.4) * MoistAmount;

float3 turfC = turf.rgb * TurfTint.rgb;
turfC *= lerp(float3(1.12, 1.06, 0.88), float3(0.78, 0.9, 0.9), saturate(moist * 0.8 + (macro.r - 0.5) * 1.5));
turfC *= 0.85 + 0.3 * saturate((mid.b - 0.3) * 2.5);
turfC = lerp(lerp(earth.rgb * EarthTint.rgb, turfC, 0.6), turfC, saturate(F.r * 1.6 - 0.3));
float3 earthC = earth.rgb * EarthTint.rgb * (0.9 + 0.2 * saturate((mid.b - 0.3) * 2.5));
earthC = lerp(earthC, earthC * float3(0.75, 0.78, 0.85), F.a * 0.6);
float3 soilC = lerp(earthC, lit.rgb * LitterTint.rgb, litW);
soilC *= lerp(1.0, float3(0.62, 0.6, 0.62), moist);
float3 col = lerp(soilC, turfC, turfW);
float2 floorN = lerp(lerp(nE, nL, litW), nT, turfW) * FloorNormal;
float floorR = lerp(lerp(0.9, 0.72, moist), 0.88, turfW);
"""


def floor_code():
    a = LAND.index("float3 col = lerp(grass, soil, soilW);")
    b = LAND.index("col = lerp(col, rock * 1.1")
    code = LAND[:a] + FLOOR + LAND[b:]
    code = code.replace("float2 n = lerp(lerp(nG, nO, soilW), nS, sandW);", "float2 n = lerp(floorN, nS, sandW);")
    code = code.replace("float2 nG = S(GrassN, uv).rg * 2 - 1, nS = S(SandN, uv).rg * 2 - 1, nO = S(SoilN, uv).rg * 2 - 1;",
                        "float2 nS = S(SandN, uv).rg * 2 - 1;")
    code = code.replace("Rough = lerp(0.88, 0.5,", "Rough = lerp(lerp(floorR, 0.88, sandW), 0.5,")
    # Drop the superseded Prototype 03 grass and soil sampling.
    return "\n".join(l for l in code.split("\n") if not l.startswith(("float3 grass", "grass *", "float3 soil =", "float soilW")))


GRASS = """
float3 P = WP * 0.01;
float v = sin(P.x * 0.23 + sin(P.y * 0.19) * 2.0) * cos(P.y * 0.15 - P.x * 0.09) * 0.5 + 0.5;
float v2 = sin(P.x * 1.1 + P.y * 0.7 + sin(P.y * 1.3) * 1.5) * 0.5 + 0.5;
float t = VC.g;
float3 mid = lerp(ColorA.rgb, ColorB.rgb, saturate(VC.r * 0.7 + (v - 0.5) * 0.8 + (Rand - 0.5) * 0.6 + 0.15));
float3 col = lerp(RootColor.rgb, mid, smoothstep(0.0, 0.55, t));
col = lerp(col, TipColor.rgb, smoothstep(0.55, 1.0, t) * (0.2 + 0.6 * v2 * VC.r));
float dry = saturate(VC.b * smoothstep(0.1, 0.7, t) + Dryness * smoothstep(0.3, 1.0, t) * (0.4 + 0.8 * VC.r));
col = lerp(col, DryColor.rgb * lerp(0.6, 1.0, t), dry);
float across = abs(UV.x - 0.5) * 2.0;
col *= lerp(1.12, 0.9, across) * lerp(0.85, 1.12, Rand) * lerp(0.8, 1.15, frac(VC.r * 7.31));
SSS = col * float3(1.0, 1.05, 0.55) * Transmission * smoothstep(0.1, 0.8, t);
NormalOut = normalize(normalize(NW) + float3(0, 0, NormalLift));
AO = lerp(0.45, 1.0, smoothstep(0.0, 0.6, t));
return col;
"""

COVER = SAMP + """
float3 P = WP * 0.01;
float across = abs(UV.x - 0.5) * 2.0;
float rib = 1 - smoothstep(0.0, 0.12, across);
float3 n = S(Noise, (P.xy + P.z * 0.8) / 1.3).rgb;
float3 col = VC * Tint.rgb * lerp(0.9, 1.1, Rand);
col *= lerp(1.0, (1.05 - 0.2 * across) + rib * 0.35, Leaf);
col *= lerp(1.0, 0.55 + 0.9 * n.b + (n.g - 0.5), Detail);
SSS = col * float3(1.0, 1.05, 0.6) * Transmission;
NormalOut = normalize(normalize(NW) + float3(0, 0, 0.35 * Leaf) + (n - 0.5) * Detail * 1.5);
return col;
"""

# UV.y is flipped by FBX import, so wind weight is 1 - UV.y.
WIND = """
float w = 1 - UV.y;
float2 p = WP.xy * 0.01;
float gust = sin(dot(p, float2(0.8, -0.6)) * 0.35 - Time * 1.3) * 0.5 + 0.5;
float ph = dot(p, float2(3.1, 2.3)) + Rand * 6.28;
float sway = sin(Time * 2.1 + ph) * 0.6 + sin(Time * 3.7 + ph * 1.7) * 0.25;
float a = w * WindStrength * (0.4 + 0.6 * gust);
return float3(float2(0.8, -0.6) * (sway + gust) * a + float2(0.6, 0.8) * sin(Time * 2.9 + ph) * 0.3 * a, -abs(sway) * 0.2 * a);
"""


def add_wind(g, strength):
    c = _node(g.mat, ue.MaterialExpressionCustom, -400, 500, code=WIND, output_type=T3, description="Wind")
    ins = dict(UV=g.inputs["UV"][0], WP=g.inputs["WP"][0], Rand=g.inputs["Rand"][0],
               Time=_node(g.mat, ue.MaterialExpressionTime, -900, -200),
               WindStrength=_node(g.mat, ue.MaterialExpressionScalarParameter, -900, -300, parameter_name="WindStrength", default_value=strength))
    for k, n in ins.items():
        MEL.add_custom_input(c, k)
        _link(n, "", c, k)
    _prop(c, "", MP.MP_WORLD_POSITION_OFFSET)
    g.mat.set_editor_property("max_world_position_offset_displacement", 20.0)


def base(folder, name):
    g = Graph(folder, name)
    g.mat.set_editor_property("used_with_instanced_static_meshes", True)
    g.common()
    g.add("VC", ue.MaterialExpressionVertexColor)
    g.add("UV", ue.MaterialExpressionTextureCoordinate)
    g.add("Rand", ue.MaterialExpressionPerInstanceRandom)
    return g


def const(g, v, prop):
    _prop(_node(g.mat, ue.MaterialExpressionConstant, -400, 300, r=v), "", prop)


def grass(folder):
    g = base(folder, "M_Grass06")
    g.mat.set_editor_property("two_sided", True)
    g.mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    g.vec("RootColor", (0.018, 0.035, 0.012))
    g.vec("ColorA", (0.04, 0.12, 0.03))
    g.vec("ColorB", (0.10, 0.19, 0.035))
    g.vec("TipColor", (0.19, 0.29, 0.06))
    g.vec("DryColor", (0.30, 0.25, 0.11))
    g.scalar("Dryness", 0.0)
    g.scalar("Transmission", 0.55)
    g.scalar("NormalLift", 0.35)
    c = g.custom(GRASS, {"SSS": T3, "NormalOut": T3, "AO": T1})
    _prop(c, "SSS", MP.MP_SUBSURFACE_COLOR)
    _prop(c, "NormalOut", MP.MP_NORMAL)
    _prop(c, "AO", MP.MP_AMBIENT_OCCLUSION)
    const(g, 0.65, MP.MP_ROUGHNESS)
    const(g, 0.25, MP.MP_SPECULAR)
    add_wind(g, 4.0)
    return g.finish()


def cover(folder, name, noise, leafy):
    g = base(folder, name)
    g.tex("Noise", noise, False)
    g.vec("Tint", (1, 1, 1))
    g.scalar("Leaf", 1.0 if leafy else 0.0)
    g.scalar("Detail", 0.0 if leafy else 0.6)
    g.scalar("Transmission", 0.7 if leafy else 0.0)
    c = g.custom(COVER, {"SSS": T3, "NormalOut": T3})
    _prop(c, "NormalOut", MP.MP_NORMAL)
    if leafy:
        g.mat.set_editor_property("two_sided", True)
        g.mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
        _prop(c, "SSS", MP.MP_SUBSURFACE_COLOR)
        add_wind(g, 2.5)
    else:
        g.mat.set_editor_property("two_sided", True)
    const(g, 0.65 if leafy else 0.85, MP.MP_ROUGHNESS)
    const(g, 0.25, MP.MP_SPECULAR)
    return g.finish()


def floor(folder, old, new, floor_half):
    g = Graph(folder, "M_Ground06")
    g.common()
    g.tex("Mask", old("T_GroundMask"), False)
    g.tex("Noise", old("T_Noise"), False)
    g.tex("Sand", old("T_Sand_Albedo"))
    g.tex("SandN", old("T_Sand_Normal"), False)
    g.tex("Rock", old("T_Basalt_Albedo"))
    g.scalar("MaskHalf", 128.0)
    g.vec("SandTint", (1, 1, 1))
    g.tex("Floor", new["T_Floor06_Masks"], False)
    for k in ("Turf", "Earth", "Litter"):
        g.tex(k, new[f"T_{k}_Albedo"])
        g.tex(k + "N", new[f"T_{k}_Normal"], False)
        g.vec(k + "Tint", (1, 1, 1))
    g.scalar("FloorHalf", floor_half)
    g.scalar("FloorTile", 3.0)
    g.scalar("FloorNormal", 0.8)
    g.scalar("LitterAmount", 1.0)
    g.scalar("MoistAmount", 1.0)
    c = g.custom(floor_code(), {"Rough": T1, "NormalOut": T3})
    _prop(c, "Rough", MP.MP_ROUGHNESS)
    _prop(c, "NormalOut", MP.MP_NORMAL)
    return g.finish()
