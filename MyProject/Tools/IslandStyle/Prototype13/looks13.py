"""Prototype 13 isolated ground and shore looks.

Control matches the current Ground07 tiling. Other looks change only
runtime scalar parameters on the duplicated Prototype 13 material.
"""

LOOKS = [
    dict(
        name="Control",
        label="Control — Ground07",
        scalars=dict(
            FloorTile=3.0, SandTile=4.0, SandTile2=11.0, RockTile=8.0,
            WarpAmount=0.0, MacroAmount=0.0, SoftAmount=0.0, BedAmount=0.0,
            SandMix=0.35, NearTurf=0.75,
        ),
    ),
    dict(
        name="Scale",
        label="Scale — larger tiles",
        scalars=dict(
            FloorTile=5.4, SandTile=6.4, SandTile2=15.0, RockTile=10.0,
            WarpAmount=0.0, MacroAmount=0.0, SoftAmount=0.0, BedAmount=0.0,
            SandMix=0.35, NearTurf=0.75,
        ),
    ),
    dict(
        name="Macro",
        label="Macro — broader colour",
        scalars=dict(
            FloorTile=3.0, SandTile=4.0, SandTile2=11.0, RockTile=8.0,
            WarpAmount=0.0, MacroAmount=1.0, SoftAmount=0.0, BedAmount=0.0,
            SandMix=0.35, NearTurf=0.75,
        ),
    ),
    dict(
        name="Warp",
        label="Warp — broken stamps",
        scalars=dict(
            FloorTile=3.0, SandTile=4.0, SandTile2=11.0, RockTile=8.0,
            WarpAmount=0.18, MacroAmount=0.0, SoftAmount=0.0, BedAmount=0.0,
            SandMix=0.35, NearTurf=0.75,
        ),
    ),
    dict(
        name="Combined",
        label="Combined — shore look",
        scalars=dict(
            FloorTile=4.6, SandTile=5.8, SandTile2=14.0, RockTile=9.5,
            WarpAmount=0.16, MacroAmount=0.78, SoftAmount=0.62, BedAmount=0.78,
            SandMix=0.48, NearTurf=0.75,
        ),
    ),
]

MULTI = dict(
    name="Multi",
    label="Multi — three samples",
    scalars=dict(
        FloorTile=4.8, SandTile=5.6, SandTile2=13.5, RockTile=9.2,
        WarpAmount=0.12, MacroAmount=0.62, SoftAmount=0.48, BedAmount=0.62,
        SandMix=0.46, NearTurf=0.75, MultiAmount=1.0,
    ),
)

PANEL = ("Control", "Scale", "Warp", "Combined")

VIEWS = [
    dict(name="01_BeachApproach", eye=[-16.0, 76.0, 5.0], target=[-16.0, 24.0, 3.5], fov=62),
    dict(name="02_SoilPath", eye=[-19.0, 8.46, 3.26], target=[-17.0, 5.0, 2.87], fov=60),
    dict(name="03_ForestFloor", eye=[-15.65, 2.13, 5.33], target=[-15.0, 1.0, 4.62], fov=55),
    dict(name="04_BeachSand", eye=[-25.0, 16.0, 2.81], target=[-25.0, 9.0, 2.08], fov=65),
    dict(name="05_ShallowSand", eye=[-17.0, 72.0, 1.8], target=[-19.0, 66.0, -2.0], fov=65),
    dict(name="06_DeepSeabed", eye=[-22.0, 74.0, 16.0], target=[-24.0, 56.0, -2.5], fov=55),
    dict(name="07_LagoonEdge", eye=[8.99, 2.91, 7.59], target=[13.23, -1.33, 2.29], fov=65),
    dict(name="08_SailingReef", eye=[-14.0, 82.0, 5.5], target=[-22.0, 62.0, -1.0], fov=65),
    dict(name="09_NearRocks", eye=[-12.29, -7.17, 7.89], target=[-11.0, -12.0, 7.64], fov=65),
]
