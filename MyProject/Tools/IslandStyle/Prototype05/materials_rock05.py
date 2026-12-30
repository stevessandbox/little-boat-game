"""Prototype 05 basalt: the Prototype 04 shader with geometry-driven cavity
shading and sparse fine fractures. Everything else is inherited unchanged."""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype04"))
import materials_rock04 as prev  # noqa: E402

base = prev.base

CHANGES = [
    ("float cav = smoothstep(0.1, 0.85, saturate(1.0 - UV.y));   // FBX import flips V",
     "float cav = saturate(1.0 - UV.y);   // FBX import flips V"),
    ("col *= lerp(1.0, float3(0.38, 0.39, 0.47), cav * CavityStrength);",
     """// Shading follows recess depth and varies with the surface texture.
float deep = pow(cav, 0.85);
deep *= lerp(0.8, 1.1, saturate(msk.g));
col *= lerp(1.0, float3(0.44, 0.44, 0.51), saturate(deep * CavityStrength));

// Sparse hairline cracks and spalls, limited to some regions.
float fs = 1.0 / (TileSize * 1.3);
float3 fine = S(Fine, float2(P.y, -P.z) * fs + 0.13).rgb * w.x + S(Fine, float2(P.x, -P.z) * fs + 0.61).rgb * w.y
            + S(Fine, P.xy * fs + 0.29).rgb * w.z;
float fw = FineAmount * saturate((mid.b - 0.48) * 5.0 + (tone - 0.5) * 0.6) * (1 - cav);
float2 fn = (fine.rg * 2 - 1) * fw;
dn += (float3(0, fn.x, -fn.y) * w.x + float3(fn.x, 0, -fn.y) * w.y + float3(fn.x, fn.y, 0) * w.z) * 1.0;
col *= 1 - 0.18 * fine.b * fw;"""),
    ("lerp(1.0, 0.6, cav * CavityStrength)", "lerp(1.0, 0.65, deep * CavityStrength)"),
]
ROCK = prev.ROCK
for a, b in CHANGES:
    if a not in ROCK:
        raise RuntimeError("shader text not found: " + a)
    ROCK = ROCK.replace(a, b)


def rock(folder, T):
    g = base.Graph(folder, "M_Basalt05")
    g.common()
    g.add("VC", ue.MaterialExpressionVertexColor)
    g.add("UV", ue.MaterialExpressionTextureCoordinate)
    g.tex("Alb", T("T_Basalt04_Albedo"))
    g.tex("Nrm", T("T_Basalt04_Normal"), False)
    g.tex("Msk", T("T_Basalt04_Masks"), False)
    g.tex("Strata", T("T_Strata04_Masks"), False)
    g.tex("Moss", T("T_Moss04_Albedo"))
    g.tex("MossM", T("T_Moss04_Masks"), False)
    g.tex("Noise", T("T_Noise"), False)
    g.tex("Fine", T("T_FineFracture05_Masks"), False)
    g.scalar("TileSize", 8.0)
    g.scalar("Brightness", 1.05)
    g.scalar("MossAmount", 1.0)
    g.scalar("NormalStrength", 0.6)
    g.scalar("CavityStrength", 0.9)
    g.scalar("StrataAmount", 0.8)
    g.scalar("FineAmount", 1.0)
    g.vec("Tint", (1, 1, 1))
    g.vec("MossTint", (0.74, 0.8, 0.72))
    c = g.custom(ROCK, {"Rough": base.T1, "NormalOut": base.T3, "AO": base.T1})
    base._prop(c, "Rough", ue.MaterialProperty.MP_ROUGHNESS)
    base._prop(c, "NormalOut", ue.MaterialProperty.MP_NORMAL)
    base._prop(c, "AO", ue.MaterialProperty.MP_AMBIENT_OCCLUSION)
    return g.finish()


instance = base.instance
