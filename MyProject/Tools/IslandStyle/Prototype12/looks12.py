"""Prototype 12 water looks. Distances follow the native Water material instances.

Water Albedo, Scattering and Absorption are the exposed colour controls.
Water_Material divides by Absorption, so the instance values behave as
absorption distances: raising a channel lets that colour travel farther.
Scattering RGB is the in-scattered water colour.
"""

# Prototype 03 / 11 baseline, copied from MI_Water_Ocean.
ORIGINAL = dict(
    vectors={
        "Water Albedo": (0.42, 0.62, 0.80, 0.40),
        "Scattering": (0.12, 0.44, 0.88, 0.52),
        "Absorption": (10.0, 92.0, 380.0, 7.0),
    },
    scalars={
        "Water Roughness": 0.046,
        "Water Specular": 0.17,
        "Water Fresnel Roughness": 0.11,
        "Water Fresnel Specular": 0.17,
        "Default Near Normal Strength": 0.20,
        "Default Distant Normal Strength": 0.23,
        "Default Distant Normal StrengthB": 0.17,
        "Refraction": 1.10,
        "Foam Opacity": 0.58,
        "Foam Boost": 0.62,
        "FoamContrast": 0.70,
    },
)


def look(vectors=None, scalars=None):
    out = dict(vectors=dict(ORIGINAL["vectors"]), scalars=dict(ORIGINAL["scalars"]))
    out["vectors"].update(vectors or {})
    out["scalars"].update(scalars or {})
    return out


# Named experimental instances. Original is the isolated copy of the current look.
LOOKS = {
    "Original": look(),
    # Probe: only red absorption. Identifies which direction preserves coral reds.
    "AbsorbR40": look(vectors={"Absorption": (40.0, 92.0, 380.0, 7.0)}),
    "AbsorbR4": look(vectors={"Absorption": (4.0, 92.0, 380.0, 7.0)}),
    # Intermediate red-distance probes after the first captures.
    "AbsorbR22": look(vectors={"Absorption": (22.0, 92.0, 380.0, 7.0)}),
    "AbsorbR28": look(vectors={"Absorption": (28.0, 92.0, 380.0, 7.0)}),
    "AbsorbR34": look(vectors={"Absorption": (34.0, 92.0, 380.0, 7.0)}),
    # Probe: weaker scattering, same absorption.
    "ScatterSoft": look(vectors={"Scattering": (0.10, 0.28, 0.48, 0.40)}),
    "AbsorbR28Scatter": look(
        vectors={"Absorption": (28.0, 92.0, 380.0, 7.0), "Scattering": (0.10, 0.28, 0.48, 0.40)},
    ),
    "AbsorbR32": look(vectors={"Absorption": (32.0, 92.0, 380.0, 7.0)}),
    # Keep red distance, restore turquoise with stronger blue scattering.
    "AbsorbR34Blue": look(
        vectors={"Absorption": (34.0, 92.0, 380.0, 7.0), "Scattering": (0.14, 0.55, 1.05, 0.62)},
    ),
    "AbsorbR34Cyan": look(
        vectors={
            "Water Albedo": (0.32, 0.64, 0.88, 0.42),
            "Absorption": (34.0, 92.0, 380.0, 7.0),
            "Scattering": (0.12, 0.50, 0.98, 0.56),
        },
    ),
    # Probe: slightly less mirror-like surface, reflections still on.
    "ReflectSoft": look(scalars={"Water Specular": 0.11, "Water Fresnel Specular": 0.11, "Water Roughness": 0.07}),
}

# Candidate looks after the absorption, scattering and reflection probes.
# Only red absorption distance changes. Extra scattering hid deep coral,
# and reflections stay on.
LOOKS.update({
    "ClearShallow": look(vectors={"Absorption": (38.0, 92.0, 380.0, 7.0)}),
    "Readable": look(vectors={"Absorption": (34.0, 92.0, 380.0, 7.0)}),
    "Atmosphere": look(vectors={"Absorption": (32.0, 92.0, 380.0, 7.0)}),
})

UNDERWATER = {
    "Original": dict(vectors={}, scalars={}),
    # Stock underwater Absorption is (25, 5, 2). Lower red absorption keeps warmth below the surface.
    "Readable": dict(vectors={"Absorption": (14.0, 4.5, 2.0, 7500.0), "Fog Scatter Color": (0.42, 0.78, 0.72, 2.2)}, scalars={"Fog": 0.00014}),
}
