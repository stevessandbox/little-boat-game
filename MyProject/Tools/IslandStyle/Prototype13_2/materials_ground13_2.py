"""Prototype 13.2 ground materials.

Rebuilds the Prototype 13 Combined shader as an isolated master with
per-surface detail scalars. Original Prototype 03/06/07/13 assets are
only referenced, never edited.
"""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from materials_art03 import SAMP, T1, T3, Graph, _prop, instance  # noqa: E402,F401

MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

CODE = SAMP + """
float3 P = WP * 0.01;
float3 N = normalize(NW);
float2 muv = P.xy / (2.0 * MaskHalf) + 0.5;
float4 M = Mask.SampleLevel(GlobalBilinearClampedSampler, muv, 0);
float3 macro = S(Noise, P.xy / 90.0).rgb;
float3 mid = S(Noise, P.xy / 19.0).rgb;
float3 fine = S(Noise, P.xy / 4.3).rgb;
float3 grit = S(Noise, P.xy / 0.83 + 0.31).rgb;
float2 warp = ((mid.rg - 0.5) + (macro.gb - 0.5) * 0.40) * WarpAmount;
float sandTile = max(SandTile, 0.5);
float sandTile2 = max(SandTile2, 0.5);
float2 uv = P.xy / sandTile + warp;
float2 uv2 = float2(P.x * 0.8 - P.y * 0.6, P.x * 0.6 + P.y * 0.8) / sandTile2 + warp * 0.6;
float3 sand = lerp(S(Sand, uv).rgb, S(Sand, uv2).rgb, SandMix) * SandTint.rgb;
sand *= lerp(1.0, lerp(0.86, 1.12, saturate(macro.g * 0.55 + mid.r * 0.45)), MacroAmount);
sand *= lerp(1.0, 0.90 + 0.18 * grit.b + 0.06 * fine.g, SandDetail * 0.85);
float brk = (mid.g - 0.5) * 1.1 + (fine.b - 0.5) * 0.9;
brk += ((fine.r - 0.5) * 0.55 + (grit.r - 0.5) * 0.35) * EdgeAmount;

float sandW = saturate((M.r - 0.5 + brk * lerp(0.7, 1.15, SoftAmount)) * lerp(3.5, 2.3, SoftAmount) + 0.5);
float slope = 1 - N.z;
float rockW = saturate((slope - lerp(0.32, 0.26, SoftAmount) + brk * lerp(0.2, 0.38, SoftAmount)) * lerp(6.0, 4.2, SoftAmount));
float rockTile = max(RockTile, 0.5);
float3 rock = S(Rock, (abs(N.x) > abs(N.y) ? P.yz : P.xz) / rockTile).rgb;
rock = lerp(rock, S(Rock, P.xy / rockTile).rgb, saturate(N.z * 2 - 1));

float4 F = Floor.SampleLevel(GlobalBilinearClampedSampler, P.xy / (2.0 * FloorHalf) + 0.5, 0);
float floorTile = max(FloorTile, 0.5);
float2 fuv = P.xy / floorTile + warp;
float2 fuv2 = float2(P.x * 0.6 + P.y * 0.8, -P.x * 0.8 + P.y * 0.6) / (floorTile * 1.7) + warp * 0.7;
float swap = smoothstep(lerp(0.42, 0.492, SwapAmount), lerp(0.58, 0.508, SwapAmount), mid.r);
float4 turf = lerp(S(Turf, fuv), S(Turf, fuv2), swap);
float4 earth = lerp(S(Earth, fuv), S(Earth, fuv2), swap);
float4 lit = lerp(S(Litter, fuv), S(Litter, fuv2), swap);
float2 nT = lerp(S(TurfN, fuv).rg, S(TurfN, fuv2).rg, swap) * 2 - 1;
float2 nE = lerp(S(EarthN, fuv).rg, S(EarthN, fuv2).rg, swap) * 2 - 1;
float2 nL = lerp(S(LitterN, fuv).rg, S(LitterN, fuv2).rg, swap) * 2 - 1;
"""

TAIL = """
float litW = saturate((F.b - 0.45 + brk * 0.6 + (lit.a - earth.a) * 0.4) * 3.0 + 0.5) * LitterAmount;
float moist = saturate(F.g + brk * 0.4) * MoistAmount;
float dist = length(WP - Cam) * 0.01;
float far = smoothstep(25.0, 110.0, dist);

float breakup = (mid.g - 0.5) * 0.9 + (fine.b - 0.5) * 1.1 + (grit.g - 0.5) * 1.3 + (turf.a - earth.a) * 0.45;
breakup += (grit.r - 0.5) * 0.45 * EdgeAmount;
float cover = F.r;
float amount = lerp(cover * NearTurf, saturate(cover * 1.8), far);
float turfW = smoothstep(0.0, 1.0, saturate((amount - 0.5 + breakup * lerp(1.0, 0.5, far) * saturate(cover * 4.0)) * lerp(2.4, 2.2, far) + 0.5));

float3 earthC = earth.rgb * EarthTint.rgb * (0.9 + 0.2 * saturate((mid.b - 0.3) * 2.5));
earthC *= lerp(float3(0.88, 0.86, 0.86), float3(1.1, 1.06, 1.0), saturate((fine.g - 0.35) * 3.0 + (grit.b - 0.5)));
earthC = lerp(earthC, earthC * float3(0.75, 0.78, 0.85), F.a * 0.6);
earthC *= lerp(1.0, lerp(0.80, 1.16, saturate(macro.r * 0.55 + mid.b * 0.45)), MacroAmount);
earthC *= lerp(1.0, 0.84 + 0.24 * grit.r + 0.08 * fine.g + 0.06 * grit.b, SoilDetail);
earthC = lerp(earthC, saturate((earthC - 0.46) * 1.16 + 0.46), SoilDetail * 0.50);
float3 soilC = lerp(earthC, lit.rgb * LitterTint.rgb, litW);
float thatch = saturate(cover * 1.3 + breakup * 0.3) * saturate(cover * 5.0);
soilC = lerp(soilC, lerp(soilC, lit.rgb * LitterTint.rgb, 0.5) * float3(0.82, 0.9, 0.75), thatch * 0.8);
soilC *= lerp(1.0, float3(0.62, 0.6, 0.62), moist);

float3 turfC = turf.rgb * TurfTint.rgb;
turfC *= lerp(float3(1.12, 1.06, 0.88), float3(0.78, 0.9, 0.9), saturate(moist * 0.8 + (macro.r - 0.5) * 1.5));
turfC *= 0.85 + 0.3 * saturate((mid.b - 0.3) * 2.5);
turfC *= lerp(1.0, lerp(0.90, 1.10, saturate(macro.b * 0.6 + mid.g * 0.4)), MacroAmount * 0.75);
turfC *= lerp(1.0, 0.88 + 0.18 * grit.g + 0.08 * fine.b, TurfDetail);
turfC = lerp(lerp(soilC, turfC * float3(0.8, 0.8, 0.8), 0.6), turfC, far);
turfC = lerp(lerp(soilC, turfC, 0.55), turfC, saturate(cover * 1.5));
float3 col = lerp(soilC, turfC, turfW);
float floorNAmt = lerp(SoilNormal, TurfNormal, turfW);
float2 floorN = lerp(lerp(nE, nL, litW), nT, turfW) * floorNAmt;
float floorR = lerp(lerp(0.9, 0.72, moist), 0.88, turfW);

col = lerp(col, rock * 1.1, rockW * (1 - sandW));
col = lerp(col, sand, sandW);
float wet = 1 - smoothstep(0.05, 0.55 + brk * 0.2, P.z);
col *= lerp(1.0, float3(0.72, 0.68, 0.64), wet * sandW);

float under = 1 - smoothstep(-0.6, 0.0, P.z);
float patch = saturate((macro.g - 0.48) * 4 + (mid.r - 0.5) * 2);
float3 bed0 = lerp(sand * 0.85, rock * 1.6, patch * (1 - sandW * 0.7));
bed0 = lerp(bed0, bed0 * 0.35, saturate((-P.z - 6) / 12));
float3 shallow = sand * lerp(float3(1, 1, 1), float3(1.02, 0.96, 0.82), BedAmount);
float3 silt = lerp(sand * 0.68, rock * 1.35, saturate(patch + (mid.g - 0.5) * 1.4 * BedAmount + (fine.r - 0.5) * BedAmount));
float depth = saturate((-P.z - 1.2) / 9.0);
float3 bed1 = lerp(shallow, silt, depth);
bed1 *= lerp(1.0, 0.86 + 0.28 * mid.b + 0.08 * fine.g, BedAmount);
bed1 = lerp(bed1, bed1 * 0.35, saturate((-P.z - 6) / 12));
float3 bed = lerp(bed0, bed1, BedAmount);
col = lerp(col, bed, under);

float2 nS = S(SandN, uv).rg * 2 - 1;
float2 n = lerp(floorN, nS, sandW);
NormalOut = normalize(N + float3(n * 0.8, 0));
Rough = lerp(lerp(floorR, 0.88, sandW), 0.5, wet * sandW * (1 - under));
return col;
"""


def shader():
    return CODE + TAIL


def stats(mat):
    try:
        s = MEL.get_statistics(mat)
        return {
            "instructions": int(s.get_editor_property("num_pixel_shader_instructions")),
            "samplers": int(s.get_editor_property("num_samplers")),
            "vertex": int(s.get_editor_property("num_vertex_shader_instructions")),
        }
    except Exception as err:
        return {"error": str(err)}


def ground(folder, name, textures):
    g = Graph(folder, name)
    g.common()
    g.add("Cam", ue.MaterialExpressionCameraPositionWS)
    g.tex("Mask", textures["T_GroundMask"], False)
    g.tex("Noise", textures["T_Noise"], False)
    g.tex("Sand", textures["T_Sand_Albedo"])
    g.tex("SandN", textures["T_Sand_Normal"], False)
    g.tex("Rock", textures["T_Basalt_Albedo"])
    g.scalar("MaskHalf", 128.0)
    g.vec("SandTint", (1, 1, 1))
    g.tex("Floor", textures["T_Floor07_Masks"], False)
    for k in ("Turf", "Earth", "Litter"):
        g.tex(k, textures[f"T_{k}_Albedo"])
        g.tex(k + "N", textures[f"T_{k}_Normal"], False)
        g.vec(k + "Tint", (1, 1, 1))
    g.scalar("FloorHalf", 80.0)
    g.scalar("FloorTile", 3.0)
    g.scalar("FloorNormal", 0.8)
    g.scalar("LitterAmount", 1.0)
    g.scalar("MoistAmount", 1.0)
    g.scalar("NearTurf", 0.75)
    g.scalar("SandTile", 4.0)
    g.scalar("SandTile2", 11.0)
    g.scalar("RockTile", 8.0)
    g.scalar("WarpAmount", 0.0)
    g.scalar("MacroAmount", 0.0)
    g.scalar("SoftAmount", 0.0)
    g.scalar("BedAmount", 0.0)
    g.scalar("SandMix", 0.35)
    g.scalar("SoilDetail", 0.0)
    g.scalar("TurfDetail", 0.0)
    g.scalar("SandDetail", 0.0)
    g.scalar("SwapAmount", 0.0)
    g.scalar("EdgeAmount", 0.0)
    g.scalar("SoilNormal", 0.8)
    g.scalar("TurfNormal", 0.8)
    c = g.custom(shader(), {"Rough": T1, "NormalOut": T3})
    _prop(c, "Rough", MP.MP_ROUGHNESS)
    _prop(c, "NormalOut", MP.MP_NORMAL)
    return g.finish()
