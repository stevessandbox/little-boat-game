"""Underwater material families. Each family has its own master material and
shares only the detail texture. Colour comes entirely from parameters.

VC = (gradient, openness, accent). UV = (across leaf, 1 - sway) after import.
"""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import SAMP, T1, T3, Graph, _link, _node, _prop, instance  # noqa: E402,F401

MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

HEAD = SAMP + """
float3 P = WP * 0.01;
float3 N = normalize(NW);
float g = saturate(VC.r + GradientShift);
float3 body = lerp(BodyColor.rgb, AccentColor.rgb, saturate(VC.b * AccentAmount * 1.6));
float3 col = lerp(BaseColor.rgb, body, smoothstep(0.0, 0.5, g));
col = lerp(col, TipColor.rgb, smoothstep(0.7, 1.0, g) * 0.8);
float macro = sin(P.x * 0.31 + sin(P.y * 0.27) * 2.0) * cos(P.y * 0.23 - P.x * 0.11);
col *= (1 + (Rand - 0.5) * Variation) * (1 + macro * 0.08);
"""
TAIL = """
col *= Tint.rgb;
float grey = dot(col, float3(0.3, 0.59, 0.11));
col = max(lerp(grey.xxx, col, Saturation), 0);
col *= lerp(0.5, 1.0, VC.g);
AO = lerp(0.4, 1.0, VC.g);
// Compensation offsets the colour cast of one water setup, so palettes stay
// neutral. Set both to (1, 1, 1) to turn it off. Above-water compensation
// grows with depth; gain beyond the base colour range is emitted.
float depthK = saturate((WaterLevel - WP.z) / max(CompensationDepth, 1));
float below = saturate((WaterLevel - CAM.z) / 20.0);
float3 comp = col * lerp(lerp(1, Compensation.rgb, depthK), UnderwaterCompensation.rgb, below);
float shade = lerp(0.45, 1.0, saturate(N.z * 0.5 + 0.5)) * lerp(0.6, 1.0, g);
Fill = (comp * lerp(FillAmount, UnderwaterFill, below) + max(comp - 1, 0) * 0.5) * shade;
return saturate(comp);
"""
TRI = """
float3 w = pow(abs(N), 4.0);
w /= (w.x + w.y + w.z);
float3 q = P / DetailScale + Rand;
float4 d = S(Detail, q.yz) * w.x + S(Detail, q.xz) * w.y + S(Detail, q.xy) * w.z;
"""
CORAL = HEAD + TRI + """
col *= 1 + (d.g - 0.5) * 0.5 * DetailAmount;
col = lerp(col, col * 0.72, d.r * DetailAmount);
col = lerp(col, TipColor.rgb, d.a * 0.12 * DetailAmount);
float3 bump = (float3(d.r, d.a, d.b) - 0.4) * 0.5 * DetailAmount;
NormalOut = normalize(N + bump - N * dot(bump, N));
Rough = Roughness;
""" + TAIL
WEED = HEAD + """
float across = abs(UV.x - 0.5) * 2.0;
float rib = 1 - smoothstep(0.0, 0.14, across);
float4 d = S(Detail, (P.xy + P.z * 0.7) / DetailScale);
col *= lerp(1.08, 0.82, across) + rib * 0.2;
col *= 1 + (d.g - 0.5) * 0.6 * DetailAmount;
SSS = col * Transmission * smoothstep(0.05, 0.6, g);
NormalOut = normalize(N + float3(0, 0, 0.35));
Rough = Roughness;
""" + TAIL
BED = HEAD + TRI + """
col *= 1 + ((d.g - 0.5) * 0.7 + (d.b - 0.5) * 0.5) * DetailAmount;
col *= 1 - d.a * 0.25 * DetailAmount;
float3 bump = (float3(d.g, d.b, d.a) - 0.45) * 0.8 * DetailAmount;
NormalOut = normalize(N + bump - N * dot(bump, N));
Rough = Roughness;
""" + TAIL

SWAY = """
float w = 1 - UV.y;
float2 p = WP.xy * 0.01;
float t = Time * SwaySpeed;
float surge = sin(dot(p, float2(0.8, -0.6)) * 0.25 - t * 0.9);
float ph = dot(p, float2(1.3, 0.9)) + Rand * 6.28 - WP.z * 0.012;
float2 o = float2(0.8, -0.6) * (surge * 0.7 + sin(t * 1.4 + ph) * 0.4) + float2(0.6, 0.8) * sin(t * 1.1 + ph * 1.3) * 0.35;
return float3(o * w * SwayStrength, 0);
"""

# Masked, so bubbles are drawn before the water surface and are refracted by it.
BUBBLE = """
float2 c = UV * 2 - 1;
float depth = WaterLevel - PP.z;
float grow = saturate((depth - 2.0) / SurfaceFade);
float2 q = c / max(grow, 0.001);
float r = length(q);
Mask = r < 0.95 ? 1.0 : 0.0;
float rim = smoothstep(0.5, 0.9, r) * (0.75 + 0.25 * q.y);
float glint = 1 - smoothstep(0.14, 0.26, length(q - float2(-0.36, -0.38)));
return lerp(CoreColor.rgb, RimColor.rgb, saturate(rim + glint)) * Brightness;
"""
WOBBLE = """
float ph = Seed * 60.0;
float a = Wobble * (0.5 + frac(Seed * 7.3));
return float3(sin(Time * 3.1 + ph) * a, cos(Time * 2.3 + ph * 1.7) * a, 0);
"""


def sway(g, strength):
    c = _node(g.mat, ue.MaterialExpressionCustom, -400, 500, code=SWAY, output_type=T3, description="Sway")
    ins = dict(UV=g.inputs["UV"][0], WP=g.inputs["WP"][0], Rand=g.inputs["Rand"][0],
               Time=_node(g.mat, ue.MaterialExpressionTime, -900, -200),
               SwayStrength=_node(g.mat, ue.MaterialExpressionScalarParameter, -900, -300, parameter_name="SwayStrength", default_value=strength),
               SwaySpeed=_node(g.mat, ue.MaterialExpressionScalarParameter, -900, -400, parameter_name="SwaySpeed", default_value=1.0))
    for k, n in ins.items():
        MEL.add_custom_input(c, k)
        _link(n, "", c, k)
    _prop(c, "", MP.MP_WORLD_POSITION_OFFSET)
    g.mat.set_editor_property("max_world_position_offset_displacement", 40.0)


def master(folder, family, tex, pal):
    g = Graph(folder, "M_UW_" + family)
    g.mat.set_editor_property("used_with_instanced_static_meshes", True)
    g.common()
    g.add("VC", ue.MaterialExpressionVertexColor)
    g.add("Rand", ue.MaterialExpressionPerInstanceRandom)
    g.tex("Detail", tex, False)
    for k, v in zip(("BaseColor", "BodyColor", "TipColor", "AccentColor"), pal):
        g.vec(k, v)
    g.vec("Tint", (1, 1, 1))
    g.add("CAM", ue.MaterialExpressionCameraPositionWS)
    code, scale, amount, rough, fill, ufill, comp, ucomp = {
        "Coral": (CORAL, 0.6, 0.5, 0.55, 1.0, 0.5, (4.0, 0.6, 0.7), (1.3, 0.4, 0.6)),
        "Seaweed": (WEED, 1.5, 0.8, 0.6, 0.4, 0.25, (2.0, 0.9, 0.9), (1.2, 0.85, 0.9)),
        "Dressing": (BED, 0.8, 0.8, 0.7, 0.4, 0.25, (2.0, 0.9, 0.9), (1.2, 0.8, 0.85))}[family]
    g.vec("Compensation", comp)
    g.vec("UnderwaterCompensation", ucomp)
    for k, v in dict(GradientShift=0.0, AccentAmount=0.6, Variation=0.25, DetailScale=scale, DetailAmount=amount,
                     Roughness=rough, Saturation=1.1, FillAmount=fill, UnderwaterFill=ufill, WaterLevel=0.0, CompensationDepth=250.0).items():
        g.scalar(k, v)
    outs = {"Rough": T1, "NormalOut": T3, "AO": T1, "Fill": T3}
    if family == "Seaweed":
        g.add("UV", ue.MaterialExpressionTextureCoordinate)
        g.scalar("Transmission", 0.6)
        outs["SSS"] = T3
        g.mat.set_editor_property("two_sided", True)
        g.mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    c = g.custom(code, outs)
    _prop(c, "Rough", MP.MP_ROUGHNESS)
    _prop(c, "NormalOut", MP.MP_NORMAL)
    _prop(c, "AO", MP.MP_AMBIENT_OCCLUSION)
    _prop(c, "Fill", MP.MP_EMISSIVE_COLOR)
    _prop(_node(g.mat, ue.MaterialExpressionConstant, -400, 300, r=0.3), "", MP.MP_SPECULAR)
    if family == "Seaweed":
        _prop(c, "SSS", MP.MP_SUBSURFACE_COLOR)
        sway(g, 10.0)
    return g.finish()


def bubble(folder):
    g = Graph(folder, "M_UW_Bubble")
    g.mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_MASKED)
    g.mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    g.mat.set_editor_property("used_with_niagara_sprites", True)
    g.add("UV", ue.MaterialExpressionTextureCoordinate)
    g.add("PP", ue.MaterialExpressionParticlePositionWS)
    g.vec("CoreColor", (0.12, 0.3, 0.34))
    g.vec("RimColor", (1.0, 1.0, 1.0))
    g.scalar("Brightness", 2.2)
    g.scalar("WaterLevel", 0.0)
    g.scalar("SurfaceFade", 30.0)
    c = _node(g.mat, ue.MaterialExpressionCustom, -400, 0, code=BUBBLE, output_type=T3, description="Bubble")
    for k, (n, out) in g.inputs.items():
        MEL.add_custom_input(c, k)
        _link(n, out, c, k)
    MEL.add_custom_output(c, "Mask", T1)
    _prop(c, "", MP.MP_EMISSIVE_COLOR)
    _prop(c, "Mask", MP.MP_OPACITY_MASK)
    w = _node(g.mat, ue.MaterialExpressionCustom, -400, 500, code=WOBBLE, output_type=T3, description="Wobble")
    ins = dict(Seed=_node(g.mat, ue.MaterialExpressionParticleRandom, -900, -200),
               Time=_node(g.mat, ue.MaterialExpressionTime, -900, -300),
               Wobble=_node(g.mat, ue.MaterialExpressionScalarParameter, -900, -400, parameter_name="Wobble", default_value=3.0))
    for k, n in ins.items():
        MEL.add_custom_input(w, k)
        _link(n, "", w, k)
    _prop(w, "", MP.MP_WORLD_POSITION_OFFSET)
    errs = MEL.recompile_material(g.mat)
    if errs:
        raise RuntimeError("bubble: " + "\n".join(errs))
    ue.EditorAssetLibrary.save_asset(g.mat.get_path_name())
    return g.mat
