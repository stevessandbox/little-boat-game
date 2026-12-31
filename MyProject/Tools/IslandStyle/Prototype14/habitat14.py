"""Reusable Sheltered Isle beach habitat for Prototype 14. Distances in cm."""

PLACEMENTS = [
    dict(label="WestSand", center=(-2600, 1400, 70), radius=620, count=4, variant=0),
    dict(label="MidSand", center=(-1800, 1600, 55), radius=640, count=4, variant=1),
    dict(label="EastSand", center=(-1000, 1800, 50), radius=560, count=3, variant=0),
    dict(label="RockyShore", center=(-3000, 1900, 40), radius=520, count=3, variant=2),
    dict(label="TideLine", center=(-2000, 2200, 30), radius=540, count=3, variant=1),
]

VIEWS = [
    dict(name="01_BeachApproach", eye=[-16.0, 28.0, 3.4], target=[-18.0, 16.0, 0.7], fov=58),
    dict(name="02_WestSand", eye=[-26.5, 17.5, 1.7], target=[-26.0, 14.0, 0.7], fov=52),
    dict(name="03_RockyShore", eye=[-31.5, 22.5, 1.8], target=[-29.5, 18.5, 0.55], fov=52),
    dict(name="04_TideLine", eye=[-20.5, 25.0, 1.6], target=[-20.0, 21.5, 0.35], fov=54),
    dict(name="05_CloseCrab", eye=[-18.6, 17.2, 1.15], target=[-18.0, 16.0, 0.55], fov=46),
    dict(name="06_Shelter", eye=[-28.2, 20.8, 1.7], target=[-27.0, 18.0, 0.5], fov=50),
    dict(name="07_SailingBeach", eye=[-16.0, 36.0, 4.2], target=[-18.0, 18.0, 0.8], fov=60),
]

DISTURB = dict(start=[-3200, 1800, 80], end=[-600, 1800, 80], speed=180)
