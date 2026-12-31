"""Prototype 12.2 water and coral looks. ClearRead is the water baseline."""

CLEARREAD = dict(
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
        "Default Disant Water Speed": 0.75,
        "Refraction": 1.02,
        "Refraction Far": 1.005,
        "Multiply Refraction": 1.0,
        "Foam Opacity": 0.58,
        "Foam Boost": 0.62,
        "FoamContrast": 0.70,
    },
    switches={},
)


def look(scalars=None):
    out = dict(
        vectors=dict(CLEARREAD["vectors"]),
        scalars=dict(CLEARREAD["scalars"]),
        switches=dict(CLEARREAD["switches"]),
    )
    out["scalars"].update(scalars or {})
    return out


WATER_LOOKS = {
    "ClearRead": look(),
    # Alternative 1: balanced near-normal strength, ClearRead refraction kept.
    "NearBalanced": look({"Default Near Normal Strength": 0.14}),
    # Alternative 2: softer near intensity, and a separate tiling probe.
    "NearSoft16": look({"Default Near Normal Strength": 0.16}),
    "NearTile": look({"Default Near Water Scale": 768.0}),
    # Alternative 3: distant layer balance, scale and speed.
    "LayerAlt": look({
        "Default Distant Normal Strength": 0.18,
        "Default Distant Normal StrengthB": 0.11,
        "Default Distant Water Scale": 4200.0,
        "Default Disant Water Speed": 0.55,
    }),
}

# Small isolated coral-instance adjustments. Violet, Teal and Muted stay unchanged.
# Compensation.R 4.0 was authored for Prototype 09 water, which removed most red.
CORAL_REFINED = {
    "Rose": dict(
        scalars={"Saturation": 1.04, "FillAmount": 0.82},
        vectors={
            "BodyColor": (0.78, 0.08, 0.16, 1.0),
            "TipColor": (0.94, 0.38, 0.40, 1.0),
            "AccentColor": (0.78, 0.12, 0.14, 1.0),
            "Compensation": (2.35, 0.72, 0.78, 1.0),
        },
    ),
    "Coral": dict(
        scalars={"Saturation": 1.04, "FillAmount": 0.84},
        vectors={
            "BodyColor": (0.82, 0.12, 0.04, 1.0),
            "TipColor": (0.94, 0.42, 0.16, 1.0),
            "AccentColor": (0.82, 0.18, 0.06, 1.0),
            "Compensation": (2.45, 0.74, 0.78, 1.0),
        },
    ),
    "Amber": dict(
        scalars={"Saturation": 1.04, "FillAmount": 0.84},
        vectors={
            "BodyColor": (0.84, 0.30, 0.05, 1.0),
            "TipColor": (0.94, 0.56, 0.20, 1.0),
            "AccentColor": (0.82, 0.22, 0.06, 1.0),
            "Compensation": (2.55, 0.78, 0.80, 1.0),
        },
    ),
    "Ochre": dict(
        scalars={"Saturation": 1.05, "FillAmount": 0.86},
        vectors={
            "TipColor": (0.86, 0.58, 0.28, 1.0),
            "BodyColor": (0.62, 0.28, 0.06, 1.0),
            "Compensation": (2.70, 0.82, 0.82, 1.0),
        },
    ),
    "Violet": dict(scalars={}, vectors={}),
    "Teal": dict(scalars={}, vectors={}),
    "Muted": dict(scalars={}, vectors={}),
}

CAPTURES = [
    dict(name="ClearRead", water="ClearRead", coral="Original"),
    dict(name="NearBalanced", water="NearBalanced", coral="Original"),
    dict(name="NearSoft16", water="NearSoft16", coral="Original"),
    dict(name="NearTile", water="NearTile", coral="Original"),
    dict(name="LayerAlt", water="LayerAlt", coral="Original"),
    dict(name="Refined", water="ClearRead", coral="Refined"),
    dict(name="BalancedRefined", water="NearBalanced", coral="Refined"),
    dict(name="LayerRefined", water="LayerAlt", coral="Refined"),
]
