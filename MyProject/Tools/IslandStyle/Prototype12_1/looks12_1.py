"""Prototype 12.1 water looks. Readable absorption is the colour baseline.

Water_Material uses Pixel Normal Offset refraction. The exposed Refraction
scalar maps 1.0 to no scene-colour distortion. Surface normals still drive
that offset, so lowering Refraction reduces underwater wobble while leaving
wave displacement and most of the surface shading in place.
"""

READABLE = dict(
    vectors={
        "Water Albedo": (0.42, 0.62, 0.80, 0.40),
        "Scattering": (0.12, 0.44, 0.88, 0.52),
        "Absorption": (34.0, 92.0, 380.0, 7.0),
    },
    scalars={
        "Water Roughness": 0.046,
        "Water Specular": 0.17,
        "Water Fresnel Roughness": 0.11,
        "Water Fresnel Specular": 0.17,
        "Default Near Normal Strength": 0.20,
        "Default Distant Normal Strength": 0.23,
        "Default Distant Normal StrengthB": 0.17,
        "Default Near Water Scale": 512.0,
        "Default Distant Water Scale": 3500.0,
        "Refraction": 1.10,
        "Refraction Far": 1.02,
        "Multiply Refraction": 1.0,
        "Foam Opacity": 0.58,
        "Foam Boost": 0.62,
        "FoamContrast": 0.70,
    },
    switches={},
)

ORIGINAL_VECTORS = {
    "Absorption": (10.0, 92.0, 380.0, 7.0),
}


def look(vectors=None, scalars=None, switches=None):
    out = dict(
        vectors=dict(READABLE["vectors"]),
        scalars=dict(READABLE["scalars"]),
        switches=dict(READABLE["switches"]),
    )
    out["vectors"].update(vectors or {})
    out["scalars"].update(scalars or {})
    out["switches"].update(switches or {})
    return out


LOOKS = {
    "Original": look(vectors=ORIGINAL_VECTORS),
    "Readable": look(),
    # Pixel Normal Offset probes. 1.0 is no refraction.
    "Refract106": look(scalars={"Refraction": 1.06, "Refraction Far": 1.015}),
    "Refract103": look(scalars={"Refraction": 1.03, "Refraction Far": 1.01}),
    "Refract102": look(scalars={"Refraction": 1.02, "Refraction Far": 1.005}),
    "RefractOff": look(scalars={"Refraction": 1.00, "Refraction Far": 1.00, "Multiply Refraction": 0.0}),
    "MultiplySoft": look(scalars={"Multiply Refraction": 0.40}),
    # Normal-layer probes. These also change surface shading.
    "NearSoft": look(scalars={"Default Near Normal Strength": 0.10}),
    "DistantSoft": look(scalars={"Default Distant Normal Strength": 0.10, "Default Distant Normal StrengthB": 0.08}),
    # Strength 0 blew the surface white. 0.02 keeps the distant layers alive.
    "NearOnly": look(scalars={"Default Distant Normal Strength": 0.02, "Default Distant Normal StrengthB": 0.02}),
    "DistantOnly": look(scalars={"Default Near Normal Strength": 0.0}),
    "DistantAOnly": look(scalars={"Default Near Normal Strength": 0.0, "Default Distant Normal StrengthB": 0.0}),
    "DistantBOnly": look(scalars={"Default Near Normal Strength": 0.0, "Default Distant Normal Strength": 0.0}),
    "WavesOff": look(switches={"Enable Waves": False}),
    # Surface sheen probes. Reflections stay enabled.
    "ReflectSoft": look(scalars={"Water Specular": 0.12, "Water Fresnel Specular": 0.12, "Water Roughness": 0.07}),
}

# Filled after the first diagnostic captures.
LOOKS.update({
    "ClearRead": look(scalars={"Refraction": 1.02, "Refraction Far": 1.005}),
    "Balanced": look(scalars={"Refraction": 1.03, "Refraction Far": 1.01, "Default Near Normal Strength": 0.14}),
})
