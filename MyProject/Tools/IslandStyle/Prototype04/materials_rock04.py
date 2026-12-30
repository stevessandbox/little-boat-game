"""Polished basalt material for Prototype 04.

Vertex colour: R occlusion, G edge wear, B moss. UV0: x per-mass tone, y cavity.
"""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
import materials_art03 as base  # noqa: E402

# Each texture keeps its own sampler so anisotropic filtering applies.
ROCK = """
#define S(T, uv) Texture2DSample(T, T##Sampler, uv)
float3 P = WP * 0.01;
float3 N = normalize(NW);
// A narrow blend band avoids ghosted double projections on diagonal faces.
float3 w = saturate(abs(N) - 0.45);
w = w * w * w + 1e-5;
w /= (w.x + w.y + w.z);
float sc = 1.0 / TileSize;
float2 ux = float2(P.y, -P.z) * sc, uy = float2(P.x, -P.z) * sc + 0.37, uz = P.xy * sc + 0.71;
float3 alb = S(Alb, ux).rgb * w.x + S(Alb, uy).rgb * w.y + S(Alb, uz).rgb * w.z;
float3 msk = S(Msk, ux).rgb * w.x + S(Msk, uy).rgb * w.y + S(Msk, uz).rgb * w.z;
float2 nx = S(Nrm, ux).rg * 2 - 1, ny = S(Nrm, uy).rg * 2 - 1, nz = S(Nrm, uz).rg * 2 - 1;
float3 dn = float3(0, nx.x, -nx.y) * w.x + float3(ny.x, 0, -ny.y) * w.y + float3(nz.x, nz.y, 0) * w.z;

float ao = VC.r, wear = VC.g, moss = VC.b;
float tone = UV.x;
float cav = smoothstep(0.1, 0.85, saturate(1.0 - UV.y));   // FBX import flips V

float3 macro = Texture2DSample(Noise, GlobalTrilinearWrappedSampler, P.xy / 70.0 + P.z / 90.0).rgb;
float3 mid = Texture2DSample(Noise, GlobalTrilinearWrappedSampler, (P.xy + P.z * 0.7) / 23.0).rgb;

float3 col = alb * Tint.rgb * Brightness;
// Per-mass colour: cool charcoal through neutral to a faint iron warmth.
float t = saturate(tone * 0.75 + (macro.r - 0.5) * 1.0 + 0.12);
col *= lerp(float3(0.86, 0.9, 1.04), float3(1.14, 1.05, 0.97), t);

// Irregular strata, offset per mass and faded out in places.
float zs = (P.z + P.x * 0.16 - P.y * 0.06 + (macro.g - 0.5) * 5.0 + tone * 1.5 + (msk.g - 0.5) * 0.25) / 40.0;
float3 st = S(Strata, float2(zs, 0.5)).rgb;
float sw = StrataAmount * saturate((macro.b - 0.35) * 3.0 + (mid.r - 0.5)) * (1 - saturate(N.z * 1.3 - 0.3));
col *= lerp(1.0, lerp(0.86, 1.12, st.r), sw);
col *= lerp(1.0, float3(1.1, 1.0, 0.92), st.g * sw);
col *= 1 - 0.12 * st.b * sw;

// Exposed edges lighten; recessed fractures darken and cool.
col = lerp(col, col * float3(1.6, 1.5, 1.4), saturate(wear) * 0.6);
col *= lerp(float3(0.55, 0.57, 0.66), 1.0, saturate(ao));
col *= lerp(1.0, float3(0.38, 0.39, 0.47), cav * CavityStrength);

float wet = 1 - smoothstep(0.2, 1.4 + mid.g, P.z);
col *= lerp(1.0, 0.62, wet);
float rough = clamp(msk.r + (tone - 0.5) * 0.04 - wear * 0.04 + cav * 0.06, 0.68, 0.95);
rough = lerp(rough, 0.6, wet);

// Moss. The vertex mask already follows tops, ledges and sheltered cracks.
float2 muv = P.xy / 4.0;
float2 muv2 = float2(P.x * 0.8 + P.y * 0.6, -P.z) / 4.0;
float mw = smoothstep(0.45, 0.75, N.z);
float3 mm = lerp(S(MossM, muv2).rgb, S(MossM, muv).rgb, mw);
float brk = S(MossM, (P.xy + P.z * 0.5) / 9.0).b;
float edge = (brk - 0.5) * 0.7 + (mm.b - 0.5) * 0.35 + (0.5 - msk.g) * 0.25;
float cover = moss * smoothstep(0.35, 0.65, N.z) * (1 - 0.6 * smoothstep(0.4, 0.9, cav));
float m = smoothstep(0.38, 0.62, cover + edge * saturate(cover * 4)) * MossAmount;
float fringe = smoothstep(0.15, 0.5, cover + edge) * MossAmount * saturate(cover * 5);
col = lerp(col, col * float3(0.85, 0.95, 0.7), fringe * 0.6);
float3 g = lerp(S(Moss, muv2).rgb, S(Moss, muv).rgb, mw) * MossTint.rgb;
g *= lerp(float3(0.8, 0.92, 0.95), float3(1.1, 1.05, 0.85), saturate((mid.r - 0.35) * 3));
g *= lerp(0.75, 1.0, smoothstep(0.4, 0.9, cover));
col = lerp(col, g * lerp(0.6, 1.0, ao) * lerp(1.0, 0.7, cav), m);

Rough = lerp(rough, 0.92, m);
float2 gn = mm.rg * 2 - 1;
float3 mn = float3(gn, 0);
NormalOut = normalize(N + lerp(dn * NormalStrength * (1 - 0.5 * cav), mn * 0.7, m));
AO = lerp(0.5, 1.0, ao) * lerp(1.0, 0.6, cav * CavityStrength) * lerp(1.0, 0.85, msk.b);
return col;
"""


def rock(folder, T, noise):
    g = base.Graph(folder, "M_Basalt04")
    g.common()
    g.add("VC", ue.MaterialExpressionVertexColor)
    g.add("UV", ue.MaterialExpressionTextureCoordinate)
    g.tex("Alb", T["T_Basalt04_Albedo"])
    g.tex("Nrm", T["T_Basalt04_Normal"], False)
    g.tex("Msk", T["T_Basalt04_Masks"], False)
    g.tex("Strata", T["T_Strata04_Masks"], False)
    g.tex("Moss", T["T_Moss04_Albedo"])
    g.tex("MossM", T["T_Moss04_Masks"], False)
    g.tex("Noise", noise, False)
    g.scalar("TileSize", 8.0)
    g.scalar("Brightness", 1.05)
    g.scalar("MossAmount", 1.0)
    g.scalar("NormalStrength", 0.6)
    g.scalar("CavityStrength", 0.85)
    g.scalar("StrataAmount", 0.8)
    g.vec("Tint", (1, 1, 1))
    g.vec("MossTint", (0.74, 0.8, 0.72))
    c = g.custom(ROCK, {"Rough": base.T1, "NormalOut": base.T3, "AO": base.T1})
    base._prop(c, "Rough", ue.MaterialProperty.MP_ROUGHNESS)
    base._prop(c, "NormalOut", ue.MaterialProperty.MP_NORMAL)
    base._prop(c, "AO", ue.MaterialProperty.MP_AMBIENT_OCCLUSION)
    return g.finish()


instance = base.instance
