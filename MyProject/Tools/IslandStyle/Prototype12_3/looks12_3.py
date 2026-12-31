"""Prototype 12.3 Organic coral palette. Water looks stay the Prototype 12.2 instances."""

# Isolated Organic instances. Original Prototype 09 and Prototype 12.2 Refined stay unchanged.
# Variation and AccentAmount add within-object and between-instance tonal change.
CORAL_ORGANIC = {
    "Rose": dict(
        scalars={"Saturation": 0.96, "FillAmount": 0.70, "Variation": 0.38, "AccentAmount": 0.74, "UnderwaterFill": 0.42},
        vectors={
            "BaseColor": (0.12, 0.03, 0.04, 1.0),
            "BodyColor": (0.62, 0.18, 0.20, 1.0),
            "TipColor": (0.82, 0.42, 0.40, 1.0),
            "AccentColor": (0.70, 0.28, 0.24, 1.0),
            "Compensation": (2.05, 0.82, 0.84, 1.0),
            "UnderwaterCompensation": (1.15, 0.70, 0.72, 1.0),
        },
    ),
    "Coral": dict(
        scalars={"Saturation": 0.96, "FillAmount": 0.72, "Variation": 0.38, "AccentAmount": 0.74, "UnderwaterFill": 0.42},
        vectors={
            "BaseColor": (0.14, 0.04, 0.02, 1.0),
            "BodyColor": (0.68, 0.22, 0.08, 1.0),
            "TipColor": (0.82, 0.40, 0.16, 1.0),
            "AccentColor": (0.72, 0.28, 0.10, 1.0),
            "Compensation": (2.15, 0.84, 0.84, 1.0),
            "UnderwaterCompensation": (1.15, 0.72, 0.70, 1.0),
        },
    ),
    "Amber": dict(
        scalars={"Saturation": 0.97, "FillAmount": 0.72, "Variation": 0.36, "AccentAmount": 0.72, "UnderwaterFill": 0.42},
        vectors={
            "BaseColor": (0.15, 0.05, 0.02, 1.0),
            "BodyColor": (0.70, 0.36, 0.10, 1.0),
            "TipColor": (0.84, 0.52, 0.22, 1.0),
            "AccentColor": (0.74, 0.34, 0.12, 1.0),
            "Compensation": (2.20, 0.86, 0.86, 1.0),
            "UnderwaterCompensation": (1.16, 0.74, 0.72, 1.0),
        },
    ),
    "Ochre": dict(
        scalars={"Saturation": 0.96, "FillAmount": 0.74, "Variation": 0.36, "AccentAmount": 0.70, "UnderwaterFill": 0.40},
        vectors={
            "BaseColor": (0.11, 0.05, 0.02, 1.0),
            "BodyColor": (0.58, 0.36, 0.10, 1.0),
            "TipColor": (0.78, 0.58, 0.30, 1.0),
            "AccentColor": (0.62, 0.34, 0.12, 1.0),
            "Compensation": (2.30, 0.88, 0.86, 1.0),
            "UnderwaterCompensation": (1.14, 0.78, 0.74, 1.0),
        },
    ),
    "Violet": dict(
        scalars={"Saturation": 1.02, "FillAmount": 0.86, "Variation": 0.34, "AccentAmount": 0.70, "UnderwaterFill": 0.44},
        vectors={
            "BodyColor": (0.34, 0.08, 0.48, 1.0),
            "TipColor": (0.72, 0.40, 0.82, 1.0),
            "AccentColor": (0.46, 0.10, 0.36, 1.0),
            "Compensation": (3.20, 0.72, 0.78, 1.0),
            "UnderwaterCompensation": (1.20, 0.55, 0.70, 1.0),
        },
    ),
    "Teal": dict(
        scalars={"Saturation": 1.02, "FillAmount": 0.36, "Variation": 0.34, "AccentAmount": 0.68},
        vectors={
            "BodyColor": (0.04, 0.40, 0.38, 1.0),
            "TipColor": (0.42, 0.78, 0.62, 1.0),
            "AccentColor": (0.08, 0.34, 0.50, 1.0),
            "Compensation": (1.35, 1.0, 1.0, 1.0),
        },
    ),
    "Muted": dict(
        scalars={"Saturation": 1.02, "Variation": 0.32, "AccentAmount": 0.66},
        vectors={},
    ),
}

WATER_LOOKS = ("ClearRead", "NearBalanced", "LayerAlt")
CORAL_PALETTES = ("Original", "Refined", "Organic")
CAMERAS = (
    ("SailingReef", "Look_01_SailingReef"),
    ("SailingShallow", "Look_02_SailingShallow"),
    ("Overhead", "Look_07_Overhead"),
    ("NearSurface", "Look_05_NearSurface"),
)
