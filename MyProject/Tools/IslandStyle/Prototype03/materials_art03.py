"""Material families for Prototype 03: basalt, ground and foliage.

Each family is one master material driven by a single Custom node. Variants
are material instances that override tint and scalar parameters.
"""
import unreal as ue

MEL = ue.MaterialEditingLibrary
T1, T2, T3, T4 = (ue.CustomMaterialOutputType.CMOT_FLOAT1, ue.CustomMaterialOutputType.CMOT_FLOAT2,
                  ue.CustomMaterialOutputType.CMOT_FLOAT3, ue.CustomMaterialOutputType.CMOT_FLOAT4)

# Shared wrap sampler keeps the texture count independent of the sampler limit.
SAMP = "#define S(T, uv) Texture2DSample(T, GlobalTrilinearWrappedSampler, uv)\n"

ROCK = SAMP + """
float3 P = WP * 0.01;
float3 N = normalize(NW);
float3 w = pow(abs(N), 4.0);
w /= (w.x + w.y + w.z);
float sc = 1.0 / TileSize;
float2 ux = float2(P.y, -P.z) * sc, uy = float2(P.x, -P.z) * sc, uz = P.xy * sc;
float3 alb = S(Alb, ux).rgb * w.x + S(Alb, uy).rgb * w.y + S(Alb, uz).rgb * w.z;
float3 msk = S(Msk, ux).rgb * w.x + S(Msk, uy).rgb * w.y + S(Msk, uz).rgb * w.z;
float2 nx = S(Nrm, ux).rg * 2 - 1, ny = S(Nrm, uy).rg * 2 - 1, nz = S(Nrm, uz).rg * 2 - 1;
float3 dn = float3(0, nx.x, -nx.y) * w.x + float3(ny.x, 0, -ny.y) * w.y + float3(nz.x, nz.y, 0) * w.z;
float3 macro = S(Noise, P.xy / 70.0 + P.z / 90.0).rgb;
float3 mid = S(Noise, (P.xy + P.z * 0.7) / 17.0).rgb;

float ao = VC.r, wear = VC.g, moss = VC.b;
float tone = UV.x;
float3 col = alb * Tint.rgb * Brightness;
col *= lerp(float3(0.9, 0.92, 1.02), float3(1.1, 1.03, 0.98), saturate(tone * 0.7 + (macro.r - 0.5) * 1.2 + 0.15));
// broad strata
float band = sin((P.z + P.x * 0.18 + macro.g * 6.0) * 1.7) * 0.5 + 0.5;
col *= lerp(0.9, 1.08, smoothstep(0.3, 0.8, band) * saturate(macro.b * 2.0 - 0.4));
col = lerp(col, col * float3(1.7, 1.55, 1.4), saturate(wear) * 0.6);
col *= lerp(float3(0.5, 0.52, 0.62), 1.0, saturate(ao));

float wet = 1 - smoothstep(0.2, 1.4 + mid.g, P.z);
col *= lerp(1.0, 0.62, wet);
float rough = lerp(msk.r, 0.6, wet);

float3 fineN = S(Noise, (P.xy + P.z) / 3.5).rgb;
float up = smoothstep(0.55, 0.85, N.z);
float m = saturate((moss * up - 0.55) * 3.0 + 0.5 + (mid.b - 0.5) * 2.0 + (fineN.g - 0.5) * 2.0 + (msk.g - 0.5) * 1.5) * MossAmount * step(0.02, moss);
float3 g = S(Grass, P.xy / 3.0).rgb;
g = lerp(g * float3(0.55, 0.68, 0.62), g * float3(0.9, 0.88, 0.62), saturate((mid.r - 0.35) * 3));
col = lerp(col, g * lerp(0.6, 1.0, ao), m);
Rough = lerp(rough, 0.9, m);
float2 gn = S(GrassN, P.xy / 5.0).rg * 2 - 1;
NormalOut = normalize(N + lerp(dn * NormalStrength, float3(gn, 0) * 0.6, m));
AO = lerp(0.5, 1.0, ao);
return col;
"""

LAND = SAMP + """
float3 P = WP * 0.01;
float3 N = normalize(NW);
float2 muv = P.xy / (2.0 * MaskHalf) + 0.5;
float4 M = Mask.SampleLevel(GlobalBilinearClampedSampler, muv, 0);
float3 macro = S(Noise, P.xy / 90.0).rgb;
float3 mid = S(Noise, P.xy / 19.0).rgb;
float3 fine = S(Noise, P.xy / 4.3).rgb;
float2 uv = P.xy / 4.0;
float2 uv2 = float2(P.x * 0.8 - P.y * 0.6, P.x * 0.6 + P.y * 0.8) / 11.0;

float3 grass = lerp(S(Grass, uv).rgb, S(Grass, uv2).rgb, 0.4);
grass *= 0.8 + 0.4 * saturate((mid.b - 0.3) * 2.5 + (fine.r - 0.5));
grass *= lerp(float3(1.08, 1.05, 0.85), float3(0.7, 0.85, 0.8), saturate(M.b + (macro.r - 0.5) * 1.5));
grass *= GrassTint.rgb;
float3 sand = lerp(S(Sand, uv).rgb, S(Sand, uv2).rgb, 0.35) * SandTint.rgb;
float3 soil = lerp(S(Soil, uv).rgb, S(Soil, uv2).rgb, 0.4) * float3(1.15, 1.15, 1.1);
float brk = (mid.g - 0.5) * 1.1 + (fine.b - 0.5) * 0.9;

float soilW = saturate((M.g - 0.5 + brk * 0.9) * 2.5);
float sandW = saturate((M.r - 0.5 + brk * 0.7) * 3.5 + 0.5);
float slope = 1 - N.z;
float rockW = saturate((slope - 0.32 + brk * 0.2) * 6.0);
float3 rock = S(Rock, (abs(N.x) > abs(N.y) ? P.yz : P.xz) / 8.0).rgb;
rock = lerp(rock, S(Rock, P.xy / 8.0).rgb, saturate(N.z * 2 - 1));

float3 col = lerp(grass, soil, soilW);
col = lerp(col, rock * 1.1, rockW * (1 - sandW));
col = lerp(col, sand, sandW);
float wet = 1 - smoothstep(0.05, 0.55 + brk * 0.2, P.z);
col *= lerp(1.0, float3(0.72, 0.68, 0.64), wet * sandW);

// seabed: sandy patches and darker reef
float under = 1 - smoothstep(-0.6, 0.0, P.z);
float patch = saturate((macro.g - 0.48) * 4 + (mid.r - 0.5) * 2);
float3 bed = lerp(sand * 0.85, rock * 1.6, patch * (1 - sandW * 0.7));
bed = lerp(bed, bed * 0.35, saturate((-P.z - 6) / 12));
col = lerp(col, bed, under);

float2 nG = S(GrassN, uv).rg * 2 - 1, nS = S(SandN, uv).rg * 2 - 1, nO = S(SoilN, uv).rg * 2 - 1;
float2 n = lerp(lerp(nG, nO, soilW), nS, sandW);
NormalOut = normalize(N + float3(n * 0.8, 0));
Rough = lerp(0.88, 0.5, wet * sandW * (1 - under));
return col;
"""

FOLIAGE = """
float3 P = WP * 0.01;
float v = sin(P.x * 0.21 + sin(P.y * 0.17) * 2.0) * cos(P.y * 0.13 - P.x * 0.07);
float3 col = Alb * VC * Tint.rgb;
col *= lerp(float3(0.9, 0.97, 1.02), float3(1.1, 1.04, 0.9), v * 0.5 + 0.5);
// Opaque atlas cells (bark, solid) get no transmission.
float2 cell = floor(UV * 4.0);
float woody = ((cell.x == 2 && cell.y >= 2) || (cell.x == 3 && cell.y == 3)) ? 1.0 : 0.0;
SSS = col * float3(1.0, 1.05, 0.6) * Transmission * (1 - woody);
// Keep the authored clump normal on both faces.
NormalOut = normalize(normalize(NW) + float3(0, 0, 0.45 * (1 - woody)));
return col;
"""


def _node(mat, cls, x, y, **props):
    n = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def _link(a, out, b, inp):
    if not MEL.connect_material_expressions(a, out, b, inp):
        raise RuntimeError("link " + inp)


def _prop(a, out, prop):
    if not MEL.connect_material_property(a, out, prop):
        raise RuntimeError("prop " + str(prop))


class Graph:
    def __init__(self, folder, name):
        self.mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, ue.Material, ue.MaterialFactoryNew())
        self.inputs = {}
        self.y = 0

    def add(self, name, cls, out="", **props):
        self.y += 120
        self.inputs[name] = (_node(self.mat, cls, -900, self.y, **props), out)
        return self.inputs[name][0]

    def tex(self, name, tex, srgb=True):
        st = ue.MaterialSamplerType.SAMPLERTYPE_COLOR if srgb else ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
        self.add(name, ue.MaterialExpressionTextureObjectParameter, parameter_name=name, texture=tex, sampler_type=st)

    def scalar(self, name, v):
        self.add(name, ue.MaterialExpressionScalarParameter, parameter_name=name, default_value=v)

    def vec(self, name, v):
        self.add(name, ue.MaterialExpressionVectorParameter, parameter_name=name, default_value=ue.LinearColor(*v, 1.0))

    def common(self):
        self.add("WP", ue.MaterialExpressionWorldPosition)
        self.add("NW", ue.MaterialExpressionVertexNormalWS)

    def custom(self, code, outputs):
        c = _node(self.mat, ue.MaterialExpressionCustom, -400, 0, code=code, output_type=T3, description=self.mat.get_name())
        for k, (n, out) in self.inputs.items():
            MEL.add_custom_input(c, k)
            _link(n, out, c, k)
        for k, t in outputs.items():
            MEL.add_custom_output(c, k, t)
        _prop(c, "", ue.MaterialProperty.MP_BASE_COLOR)
        return c

    def finish(self):
        self.mat.set_editor_property("tangent_space_normal", False)
        self.mat.set_editor_property("used_with_nanite", True)
        errs = MEL.recompile_material(self.mat)
        if errs:
            raise RuntimeError(self.mat.get_name() + ": " + "\n".join(errs))
        ue.EditorAssetLibrary.save_asset(self.mat.get_path_name())
        return self.mat


def rock(folder, T):
    g = Graph(folder, "M_Basalt")
    g.common()
    g.add("VC", ue.MaterialExpressionVertexColor)
    g.add("UV", ue.MaterialExpressionTextureCoordinate)
    g.tex("Alb", T["T_Basalt_Albedo"])
    g.tex("Nrm", T["T_Basalt_Normal"], False)
    g.tex("Msk", T["T_Basalt_Masks"], False)
    g.tex("Noise", T["T_Noise"], False)
    g.tex("Grass", T["T_Grass_Albedo"])
    g.tex("GrassN", T["T_Grass_Normal"], False)
    g.scalar("TileSize", 9.0)
    g.scalar("Brightness", 1.0)
    g.scalar("MossAmount", 1.0)
    g.scalar("NormalStrength", 0.8)
    g.vec("Tint", (1, 1, 1))
    c = g.custom(ROCK, {"Rough": T1, "NormalOut": T3, "AO": T1})
    _prop(c, "Rough", ue.MaterialProperty.MP_ROUGHNESS)
    _prop(c, "NormalOut", ue.MaterialProperty.MP_NORMAL)
    _prop(c, "AO", ue.MaterialProperty.MP_AMBIENT_OCCLUSION)
    return g.finish()


def land(folder, T, mask_half):
    g = Graph(folder, "M_Ground")
    g.common()
    g.tex("Mask", T["T_GroundMask"], False)
    g.tex("Noise", T["T_Noise"], False)
    for k in ("Grass", "Sand", "Soil"):
        g.tex(k, T[f"T_{k}_Albedo"])
        g.tex(k + "N", T[f"T_{k}_Normal"], False)
    g.tex("Rock", T["T_Basalt_Albedo"])
    g.scalar("MaskHalf", mask_half)
    g.vec("GrassTint", (1, 1, 1))
    g.vec("SandTint", (1, 1, 1))
    c = g.custom(LAND, {"Rough": T1, "NormalOut": T3})
    _prop(c, "Rough", ue.MaterialProperty.MP_ROUGHNESS)
    _prop(c, "NormalOut", ue.MaterialProperty.MP_NORMAL)
    return g.finish()


def foliage(folder, T):
    g = Graph(folder, "M_Foliage")
    g.mat.set_editor_property("two_sided", True)
    g.mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_MASKED)
    g.mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    g.mat.set_editor_property("opacity_mask_clip_value", 0.4)
    g.common()
    g.add("VC", ue.MaterialExpressionVertexColor)
    g.add("UV", ue.MaterialExpressionTextureCoordinate)
    s = g.add("Alb", ue.MaterialExpressionTextureSampleParameter2D, "RGB", parameter_name="Atlas", texture=T["T_Foliage_Atlas"])
    g.vec("Tint", (1, 1, 1))
    g.scalar("Transmission", 0.8)
    c = g.custom(FOLIAGE, {"SSS": T3, "NormalOut": T3})
    _prop(s, "A", ue.MaterialProperty.MP_OPACITY_MASK)
    _prop(c, "SSS", ue.MaterialProperty.MP_SUBSURFACE_COLOR)
    _prop(c, "NormalOut", ue.MaterialProperty.MP_NORMAL)
    _prop(_node(g.mat, ue.MaterialExpressionConstant, -400, 300, r=0.7), "", ue.MaterialProperty.MP_ROUGHNESS)
    _prop(_node(g.mat, ue.MaterialExpressionConstant, -400, 380, r=0.25), "", ue.MaterialProperty.MP_SPECULAR)
    return g.finish()


def instance(folder, name, parent, scalars=None, vectors=None):
    mi = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        name, folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    for k, v in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    for k, v in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, ue.LinearColor(*v, 1.0))
    MEL.update_material_instance(mi)
    ue.EditorAssetLibrary.save_asset(mi.get_path_name())
    return mi
