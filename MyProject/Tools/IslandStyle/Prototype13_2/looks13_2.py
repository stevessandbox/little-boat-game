"""Prototype 13.2 hybrid ground looks.

Combined matches Prototype 13 Combined. Hybrid keeps Combined seabed and
tile scales, then applies Refined detail per surface.
"""

COMBINED = dict(
    FloorTile=4.6, SandTile=5.8, SandTile2=14.0, RockTile=9.5,
    WarpAmount=0.16, MacroAmount=0.78, SoftAmount=0.62, BedAmount=0.78,
    SandMix=0.48, NearTurf=0.75, FloorNormal=0.80,
    SoilDetail=0.0, TurfDetail=0.0, SandDetail=0.0,
    SwapAmount=0.0, EdgeAmount=0.0, SoilNormal=0.80, TurfNormal=0.80,
)

LOOKS = [
    dict(name="Combined", label="Combined — Prototype 13", scalars=dict(COMBINED)),
    dict(
        name="Hybrid",
        label="Hybrid — selected surfaces",
        scalars=dict(
            COMBINED,
            SoilDetail=0.68, TurfDetail=0.34, SandDetail=0.40,
            SwapAmount=0.52, EdgeAmount=0.55, SoftAmount=0.68,
            SoilNormal=0.92, TurfNormal=0.84,
        ),
    ),
    dict(
        name="Forest",
        label="Forest — light turf detail",
        scalars=dict(COMBINED, TurfDetail=0.34, SwapAmount=0.40, TurfNormal=0.84),
    ),
    dict(
        name="Refined",
        label="Refined — 13.1 global",
        scalars=dict(
            COMBINED,
            SoilDetail=0.68, TurfDetail=0.68, SandDetail=0.68,
            SwapAmount=0.78, EdgeAmount=0.55, SoftAmount=0.70,
            SandMix=0.42, BedAmount=0.74, FloorNormal=0.96,
            SoilNormal=0.96, TurfNormal=0.96,
        ),
    ),
]

PANEL = ("Combined", "Hybrid", "Forest", "Refined")

PROTO13_COMBINED = dict(
    FloorTile=4.6, SandTile=5.8, SandTile2=14.0, RockTile=9.5,
    WarpAmount=0.16, MacroAmount=0.78, SoftAmount=0.62, BedAmount=0.78,
    SandMix=0.48, NearTurf=0.75,
)

VIEWS = [
    dict(name="01_BeachApproach", eye=[-16.0, 76.0, 5.0], target=[-16.0, 24.0, 3.5], fov=62),
    dict(name="02_SoilPath", eye=[-19.0, 8.46, 3.26], target=[-17.0, 5.0, 2.87], fov=60),
    dict(name="03_ForestFloor", eye=[-15.65, 2.13, 5.33], target=[-15.0, 1.0, 4.62], fov=55),
    dict(name="04_BeachSand", eye=[-25.0, 16.0, 2.81], target=[-25.0, 9.0, 2.08], fov=65),
    dict(name="05_ShallowSand", eye=[-17.0, 72.0, 1.8], target=[-19.0, 66.0, -2.0], fov=65),
    dict(name="06_DeepSeabed", eye=[-22.0, 74.0, 16.0], target=[-24.0, 56.0, -2.5], fov=55),
    dict(name="08_SailingReef", eye=[-14.0, 82.0, 5.5], target=[-22.0, 62.0, -1.0], fov=65),
    dict(name="10_GrassSand", eye=[-22.0, 20.5, 3.15], target=[-22.0, 13.5, 2.15], fov=62),
]

RESTRAINED_HIDE = ("SubmergedA_002", "BoulderB_006", "ShoreRockA_004")
BUBBLE_HIDE = ("Bubbles_01_SubmergedA_002",)

GAMEPLAY = [
    dict(name="01_BeachApproach", loc=[-16.0, 78.0, 1.4], yaw=180.0),
    dict(name="08_SailingReef", loc=[-14.0, 84.0, 1.4], yaw=200.0),
]
