"""Prototype 08 tree material. Canopy shading is identical to the Prototype 03
foliage material. Bark uses the same texture, projected continuously over the
fused trunk and roots so junctions have no UV seams.
Grain runs up the trunk and outward along roots and limbs.
"""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
import materials_art03 as m3  # noqa: E402

HEAD = """
float2 cell0 = floor(UV * 4.0);
float3 base = Alb;
float3 Q = (WP - OP) * 0.01;
float3 dx = ddx(Q), dy = ddy(Q);
[branch] if (cell0.x == 2 && cell0.y == 2)
{
    float2 sc = 1.0 / float2(BarkWidth, BarkHeight);
    float3 n = normalize(NW);
    float3 w = pow(abs(n), 10.0);
    w /= (w.x + w.y + w.z);
    float2 flow = Q.xy + 1e-4;
    float run = smoothstep(TrunkReach * 1.3, TrunkReach * 1.9, length(Q.xy) + (0.5 - Q.z) * 0.4);
    float ang = atan2(flow.y, flow.x);
    // Three fixed grain directions; blending them avoids seams and stretching.
    float3 fw = pow(abs(float3(cos(ang), cos(ang - 1.0472), cos(ang - 2.0944))), 8.0);
    fw /= (fw.x + fw.y + fw.z);
    float3 acc = 0;
    // Side projections: vertical grain on the trunk, lengthwise grain on roots.
    [unroll] for (int i = 0; i < 2; i++)
    {
        float2 a = i == 0 ? Q.yz : Q.xz, adx = i == 0 ? dx.yz : dx.xz, ady = i == 0 ? dy.yz : dy.xz;
        float wt = i == 0 ? w.x : w.y;
        float3 up = Texture2DSampleGrad(Bark, GlobalTrilinearWrappedSampler, a * sc, adx * sc, ady * sc).rgb;
        float3 along = Texture2DSampleGrad(Bark, GlobalTrilinearWrappedSampler, a.yx * sc, adx.yx * sc, ady.yx * sc).rgb;
        acc += lerp(up, along, run) * wt;
    }
    [unroll] for (int j = 0; j < 3; j++)
    {
        float t = j * 1.0472;
        float2 d = float2(cos(t), sin(t)), e = float2(-d.y, d.x);
        float2x2 M = float2x2(e * sc.x, d * sc.y);
        acc += Texture2DSampleGrad(Bark, GlobalTrilinearWrappedSampler, mul(M, Q.xy), mul(M, dx.xy), mul(M, dy.xy)).rgb * fw[j] * w.z;
    }
    base = acc;
}
"""

CODE = HEAD + m3.FOLIAGE.replace("Alb * VC", "base * VC")


def tree(folder, atlas, bark):
    g = m3.Graph(folder, "M_Tree08")
    g.mat.set_editor_property("two_sided", True)
    g.mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_MASKED)
    g.mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    g.mat.set_editor_property("opacity_mask_clip_value", 0.4)
    g.common()
    g.add("OP", ue.MaterialExpressionActorPositionWS)
    g.add("VC", ue.MaterialExpressionVertexColor)
    g.add("UV", ue.MaterialExpressionTextureCoordinate)
    s = g.add("Alb", ue.MaterialExpressionTextureSampleParameter2D, "RGB", parameter_name="Atlas", texture=atlas)
    g.tex("Bark", bark)
    g.scalar("BarkWidth", 2.7)
    g.scalar("BarkHeight", 2.0)
    g.scalar("TrunkReach", 1.1)
    g.vec("Tint", (1, 1, 1))
    g.scalar("Transmission", 0.8)
    c = g.custom(CODE, {"SSS": m3.T3, "NormalOut": m3.T3})
    m3._prop(s, "A", ue.MaterialProperty.MP_OPACITY_MASK)
    m3._prop(c, "SSS", ue.MaterialProperty.MP_SUBSURFACE_COLOR)
    m3._prop(c, "NormalOut", ue.MaterialProperty.MP_NORMAL)
    m3._prop(m3._node(g.mat, ue.MaterialExpressionConstant, -400, 300, r=0.7), "", ue.MaterialProperty.MP_ROUGHNESS)
    m3._prop(m3._node(g.mat, ue.MaterialExpressionConstant, -400, 380, r=0.25), "", ue.MaterialProperty.MP_SPECULAR)
    return g.finish()
