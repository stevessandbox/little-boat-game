"""Prototype 07 forest floor. Reuses the Prototype 06 shader and textures and
replaces only the turf/soil blending. The mask's red channel is now the
measured coverage of the placed grass.
"""
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype06"))
import materials_ground06 as m6  # noqa: E402

OLD = m6.FLOOR[m6.FLOOR.index("float turfW"):m6.FLOOR.index("float3 col = lerp(soilC, turfC, turfW);")]

NEW = """
float moist = saturate(F.g + brk * 0.4) * MoistAmount;
float dist = length(WP - Cam) * 0.01;
float far = smoothstep(25.0, 110.0, dist);

// Multi-scale breakup of the coverage mask.
float3 grit = S(Noise, P.xy / 0.83 + 0.31).rgb;
float breakup = (mid.g - 0.5) * 0.9 + (fine.b - 0.5) * 1.1 + (grit.g - 0.5) * 1.3 + (turf.a - earth.a) * 0.45;
float cover = F.r;
// Up close, soil shows between blades; at range the turf closes up to stand in for culled grass.
float amount = lerp(cover * NearTurf, saturate(cover * 1.8), far);
float turfW = smoothstep(0.0, 1.0, saturate((amount - 0.5 + breakup * lerp(1.0, 0.5, far) * saturate(cover * 4.0)) * lerp(2.4, 2.2, far) + 0.5));

float3 earthC = earth.rgb * EarthTint.rgb * (0.9 + 0.2 * saturate((mid.b - 0.3) * 2.5));
earthC *= lerp(float3(0.88, 0.86, 0.86), float3(1.1, 1.06, 1.0), saturate((fine.g - 0.35) * 3.0 + (grit.b - 0.5)));
earthC = lerp(earthC, earthC * float3(0.75, 0.78, 0.85), F.a * 0.6);
float3 soilC = lerp(earthC, lit.rgb * LitterTint.rgb, litW);
// Thatch: darker, olive-tinged soil under grass.
float thatch = saturate(cover * 1.3 + breakup * 0.3) * saturate(cover * 5.0);
soilC = lerp(soilC, lerp(soilC, lit.rgb * LitterTint.rgb, 0.5) * float3(0.82, 0.9, 0.75), thatch * 0.8);
soilC *= lerp(1.0, float3(0.62, 0.6, 0.62), moist);

float3 turfC = turf.rgb * TurfTint.rgb;
turfC *= lerp(float3(1.12, 1.06, 0.88), float3(0.78, 0.9, 0.9), saturate(moist * 0.8 + (macro.r - 0.5) * 1.5));
turfC *= 0.85 + 0.3 * saturate((mid.b - 0.3) * 2.5);
turfC = lerp(lerp(soilC, turfC * float3(0.8, 0.8, 0.8), 0.6), turfC, far);
turfC = lerp(lerp(soilC, turfC, 0.55), turfC, saturate(cover * 1.5));
"""


def floor(folder, old, new, half):
    keep = m6.FLOOR
    m6.FLOOR = keep.replace(OLD, NEW)
    orig = m6.Graph

    class G(orig):
        def __init__(self, f, _name):
            super().__init__(f, "M_Ground07")
            self.add("Cam", ue.MaterialExpressionCameraPositionWS)
            self.scalar("NearTurf", 0.75)
    m6.Graph = G
    try:
        return m6.floor(folder, old, new, half)
    finally:
        m6.FLOOR, m6.Graph = keep, orig
