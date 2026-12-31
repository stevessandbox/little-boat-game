"""Prototype 12.4 isolated water-pattern experiments. NearBalanced is the control."""

NEAR = {
    "Default Near Normal Strength": 0.14,
}

LOOKS = [
    dict(name="Control", kind="instance", scalars={}),
    dict(name="GraphControl", kind="graph", edit=None),
    dict(name="A_Scale135", kind="graph", edit="scale135"),
    dict(name="A_Scale065", kind="graph", edit="scale065"),
    dict(name="A_EqualScale", kind="graph", edit="equal"),
    dict(name="B_Rot15", kind="graph", edit="rot15"),
    dict(name="B_Rot30", kind="graph", edit="rot30"),
    dict(name="B_Rot45", kind="graph", edit="rot45"),
    dict(name="C_Distort", kind="graph", edit="distort"),
    dict(name="D_Near10", kind="instance", scalars={"Default Near Normal Strength": 0.10}),
    dict(name="D_Near12", kind="instance", scalars={"Default Near Normal Strength": 0.12}),
    dict(name="D_Near16", kind="instance", scalars={"Default Near Normal Strength": 0.16}),
]

VIEWS = [
    dict(name="01_SailingReef", eye=[-14, 82, 5.5], target=[-22, 62, -1], fov=65),
    dict(name="05_NearSurface", eye=[-17, 72, 1.8], target=[-19, 66, -2], fov=65),
    dict(name="07_Overhead", eye=[-22, 74, 16], target=[-24, 56, -2.5], fov=55),
    dict(name="08_CloseWater", eye=[-16.2, 70.4, 0.85], target=[-19.4, 65.2, 0.15], fov=48),
]

MOTION_LOOKS = ("Control", "A_Scale135", "B_Rot30", "C_Distort", "D_Near10")
MOTION_VIEWS = ("01_SailingReef", "08_CloseWater")
AA_METHODS = (
    dict(name="TSR", method=4),
    dict(name="TAA", method=2),
    dict(name="FXAA", method=1),
    dict(name="Off", method=0),
)
LIGHT_PROBES = (
    dict(name="Default", cmds=[]),
    dict(name="ReflectOff", cmds=["r.Water.SingleLayer.Reflection 0"]),
    dict(name="ShadowOff", cmds=["r.ShadowQuality 0"]),
)
