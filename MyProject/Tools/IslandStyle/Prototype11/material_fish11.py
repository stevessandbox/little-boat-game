"""Shared fish material. Colour and markings are parameters; swimming,
bending and feeding are vertex animation driven by per-instance data.

Per-instance data: 0 phase, 1 swing, 2 bend, 3 gape, 4 gulp.
"""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import T1, T3, Graph, _link, _node, _prop, instance  # noqa: E402,F401

MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

SHADE = """
float u = UV.x, v = UV.y;
float3 col = lerp(BellyColor.rgb, BodyColor.rgb, smoothstep(0.12, 0.42, v));
col = lerp(col, BackColor.rgb, smoothstep(0.6, 0.92, v));
float range = smoothstep(MarkStart, MarkStart + 0.04, u) * (1 - smoothstep(MarkEnd - 0.04, MarkEnd, u));
float band = 0;
if (BandCount > 0)
{
    float w = (v - 0.5);
    float b = abs(frac((u + w * BandSlant * 0.3 + w * w * 0.12) * BandCount) - 0.5) * 2;
    float width = BandWidth * lerp(0.55, 1.0, smoothstep(0.0, 0.6, v));
    band = 1 - smoothstep(width - 0.08, width + 0.08, b);
}
float stripe = StripeWidth > 0 ? 1 - smoothstep(StripeWidth * 0.8, StripeWidth, abs(v - 0.58)) : 0;
float2 g = float2(u * 16, v * 9);
g.x += 0.5 * fmod(floor(g.y), 2);
float2 id = floor(g);
float h = frac(sin(dot(id, float2(12.9898, 78.233))) * 43758.5453);
float spot = (1 - smoothstep(0.2, 0.3, length(frac(g) - 0.5))) * step(h, SpotAmount);
col = lerp(col, MarkColor.rgb, saturate(max(max(band, stripe), spot) * range));
// Faint scales.
float2 sc = float2(u * 40, v * 22);
sc.x += 0.5 * fmod(floor(sc.y), 2);
col *= 0.94 + 0.08 * smoothstep(0.1, 0.6, length(frac(sc) - 0.5));

float isFin = step(0.12, VC.r);
float rays = 0.9 + 0.1 * sin(u * 60);
float3 fin = lerp(FinColor.rgb, FinTipColor.rgb, smoothstep(0.55, 0.85, v)) * rays;
col = lerp(col, fin, isFin);
float isEye = step(0.25, VC.g);
col = lerp(col, lerp(float3(0.9, 0.9, 0.85), float3(0.01, 0.01, 0.015), smoothstep(0.66, 0.72, VC.g)), isEye);
col = lerp(col, float3(0.16, 0.03, 0.04), smoothstep(0.3, 0.7, VC.b));

float grey = dot(col, float3(0.3, 0.59, 0.11));
col = max(lerp(grey.xxx, col, Saturation), 0) * Tint.rgb;
Rough = lerp(Roughness, 0.15, isEye);
// Same water compensation scheme as the Prototype 09 kit.
float depthK = saturate((WaterLevel - WP.z) / max(CompensationDepth, 1));
float below = saturate((WaterLevel - CAM.z) / 20.0);
float3 comp = col * lerp(lerp(1, Compensation.rgb, depthK), UnderwaterCompensation.rgb, below);
float shade = lerp(0.55, 1.0, saturate(normalize(NW).z * 0.5 + 0.5));
Fill = (comp * lerp(FillAmount, UnderwaterFill, below) + max(comp - 1, 0) * 0.5) * shade;
return saturate(comp);
"""

SWIM = """
float3 p = LP;
float t = saturate(0.5 - p.x / 100.0);   // 0 nose, 1 tail
// Lower jaw hinges down.
float a = -Gape * Anim.x * 0.6;
float2 hinge = float2(32, -4);
float2 j = p.xz - hinge;
p.xz = hinge + float2(j.x * cos(a) - j.y * sin(a), j.x * sin(a) + j.y * cos(a));
p.z += Gape * (1 - Anim.x) * saturate(1 - t * 5) * 5;
// Swallowed lump travels toward the tail.
float lump = Gulp > 0 ? exp(-pow((t - lerp(0.15, 0.6, Gulp)) * 5.5, 2)) * sin(Gulp * 3.1416) : 0;
p.yz *= 1 + lump * 0.3;
// Pectoral fins paddle.
p.y += sign(p.y) * Anim.y * sin(Phase * 0.75) * 5;
// Body wave grows toward the tail; the head counters slightly.
float env = 0.12 + t * t * 1.3;
float wave = sin(Phase - t * 5.0) * env * Swing * WaveSize;
float bend = Bend * (t - 0.3) * (t - 0.3) * 45;
p.y += wave + bend;
p.x += abs(wave + bend) * 0.25 * t;
return p - LP;
"""


def master(folder, name, look):
    g = Graph(folder, name)
    m = g.mat
    m.set_editor_property("used_with_instanced_static_meshes", True)
    m.set_editor_property("two_sided", True)
    g.common()
    g.add("VC", ue.MaterialExpressionVertexColor)
    g.add("UV", ue.MaterialExpressionTextureCoordinate)
    anim = g.add("Anim", ue.MaterialExpressionTextureCoordinate, coordinate_index=1)
    g.add("CAM", ue.MaterialExpressionCameraPositionWS)
    for k, v in look["vectors"].items():
        g.vec(k, v)
    for k, v in look["scalars"].items():
        g.scalar(k, v)
    g.vec("Tint", (1, 1, 1))
    g.vec("Compensation", (3.0, 0.8, 0.8))
    g.vec("UnderwaterCompensation", (1.4, 0.6, 0.75))
    for k, v in dict(Roughness=0.4, Saturation=1.15, FillAmount=1.8, UnderwaterFill=0.6, WaterLevel=0.0, CompensationDepth=250.0).items():
        g.scalar(k, v)
    c = g.custom(SHADE, {"Rough": T1, "Fill": T3})
    _prop(c, "Rough", MP.MP_ROUGHNESS)
    _prop(c, "Fill", MP.MP_EMISSIVE_COLOR)

    w = _node(m, ue.MaterialExpressionCustom, -500, 2400, code=SWIM, output_type=T3, description="Swim")
    ins = dict(LP=_node(m, ue.MaterialExpressionLocalPosition, -900, 2300), Anim=anim,
               WaveSize=_node(m, ue.MaterialExpressionScalarParameter, -900, 2400, parameter_name="WaveSize", default_value=9.0))
    for i, (k, d) in enumerate((("Phase", 0.0), ("Swing", 1.0), ("Bend", 0.0), ("Gape", 0.0), ("Gulp", 0.0))):
        ins[k] = _node(m, ue.MaterialExpressionPerInstanceCustomData, -900, 2500 + 90 * i, data_index=i, const_default_value=d)
    for k, n in ins.items():
        MEL.add_custom_input(w, k)
        _link(n, "", w, k)
    tr = _node(m, ue.MaterialExpressionTransform, -250, 2400,
               transform_source_type=ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,
               transform_type=ue.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    _link(w, "", tr, "")
    _prop(tr, "", MP.MP_WORLD_POSITION_OFFSET)
    errs = MEL.recompile_material(m)
    if errs:
        raise RuntimeError(name + ": " + "\n".join(errs))
    ue.EditorAssetLibrary.save_asset(m.get_path_name())
    return m
