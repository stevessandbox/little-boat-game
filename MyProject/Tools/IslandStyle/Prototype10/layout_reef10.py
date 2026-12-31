"""Recomposed underwater growth around the Sheltered Isle.

Writes reef.json and views.json. Reuses the Prototype 09 kit, seabed and
bubble emitters. Layout space, metres.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "Prototype09")]
import common09 as c9  # noqa: E402
from common09 import KIT, ROCKS, T, seg_dist  # noqa: E402
from reef_growth import Patch, Reef, blur, ss  # noqa: E402

SAVED = c9.SAVED.parent / "Prototype10"
OLD = json.loads((c9.SAVED / "underwater.json").read_text())
OLD_VIEWS = {v["name"]: v for v in json.loads((c9.SAVED / "views.json").read_text())}

B = Reef(T, KIT, dict(np.load(c9.SRC / "samples.npz")), seed=10)
cache = np.load(c9.SAVED / "rock_height.npz")
B.rock, B.owner = cache["rock"], cache["owner"]
B.prepare()
rng = B.rng
C = lambda *n: ["SM_Coral_" + s for s in n]
W = lambda *n: ["SM_Weed_" + s for s in n]
D = lambda *n: ["SM_Bed_" + s for s in n]

TALL = C("BranchA", "BranchB", "Tubes")
MID = C("Fingers", "Dome", "Cushion", "Tubes")
LOW = C("CrustA", "CrustB", "Shelves", "Cushion")
GRAND = C("GrandTable", "GrandFan", "GrandTree")
SHORT = W("Seagrass", "Lettuce", "Paddle")
BUSH = W("Branching", "Feather")
KELP = W("Kelp", "Kelp", "KelpBroad", "Ribbon")
SHELLS = D("Scallop", "Spiral", "Cowrie", "ShellMix")
SMALL = D("Tufts", "Sprouts")

POOLS = [(38, -34, 9.5, 7.5), (55, -20, 6.5, 5.5), (-60, 2, 7.5, 6.5), (14, 10, 9.0, 6.5)]
LANE = [(-17, -30), (-15, -45), (-17, -60), (-20, -80), (-20, -110)]   # unchanged from Prototype 09
BOAT = (-12, -50)
# Broad stretches kept clear: x, y, radius.
OPEN = [(-42, -56, 6.0), (-8.5, -55, 3.5), (-10, -36, 3.0), (3, -75, 5.0)]


def in_pool(x, y):
    return any(math.hypot((x - cx) / rx, (y - cy) / ry) < 1.3 for cx, cy, rx, ry in POOLS)


def limit(x, y):
    if in_pool(x, y):
        return -0.3
    return -(0.4 + 0.5 * float(ss(1.5, 4, -float(T(x, y)))))


def is_open(x, y):
    wob = 1 + 0.5 * float(B.field(0, x, y))
    return any(math.hypot(x - a, y - b) < r * wob for a, b, r in OPEN)


def allowed(x, y):
    # The lane edge wanders outward only, so the cleared width never shrinks.
    edge = 3.5 + 1.6 * max(0.0, float(B.field(0, x, y)) + 0.3)
    return float(seg_dist(LANE, x, y)) > edge and math.hypot(x - BOAT[0], y - BOAT[1]) > 4.5 and not is_open(x, y)


B.limit, B.allowed = limit, allowed


def colours(main, *others, share=0.6, stray=0.06):
    """Dominant colour with companions. Companions gather in zones, and a few
    strays come from outside the scheme."""
    off = rng.uniform(-50, 50, 2)
    wild = ["Coral", "Rose", "Amber", "Violet", "Teal", "Ochre"]

    def f(m, x, y):
        if "Coral" not in m:
            return None
        u = rng.random()
        if u < stray:
            return B.pick(wild)
        if not others or rng.random() < share:
            return main
        z = float(B.field(0, x + off[0], y + off[1]))
        return others[int((z + 1) * 3.1) % len(others)]
    return f


def weed_colour(main, other=None, share=0.8):
    return lambda m, x, y: main if other is None or rng.random() < share else other


stats = dict(gardens=[], groves=[], rocks={})


def record(group, name, start, **kw):
    stats[group].append(dict(name=name, count=len(B.placed) - start, **kw))


# ------------------------------------------------------------------ recipes
def hero(mesh, x, y, s, pal, reach=3.0, **kw):
    for k in range(250):
        a, d = rng.uniform(0, 6.28), (0 if k == 0 else reach * math.sqrt(rng.random()))
        rec = B.place(mesh, x + math.cos(a) * d, y + math.sin(a) * d, s, pal, **kw)
        if rec:
            return rec


def bommie(name, P, pal, heroes, budget=1.0, scale=1.0):
    """A few large formations, each ringed unevenly by smaller coral."""
    start = len(B.placed)
    spots = [P.c] + [p[:2] for p in P.sample(12, 0.6)]
    anchors = []
    for m in heroes:
        for x, y in spots:
            if any(math.dist((x, y), a) < 3.2 for a in anchors):
                continue
            rec = hero(m, x, y, rng.uniform(1.0, 1.45) * scale, pal(m, x, y), 2.0, space=0.6, lean=B.tilt(0.08))
            if rec:
                anchors.append(rec["p"][:2])
                break
    for x, y in anchors:
        side = rng.uniform(0, math.tau)
        for _ in range(rng.integers(4, 8)):
            a = side + rng.normal(0, 1.1)
            d = rng.uniform(1.0, 2.6)
            m = B.pick(TALL + MID + MID)
            B.knot(m, x + math.cos(a) * d, y + math.sin(a) * d, int(rng.integers(2, 7)), 0.55, (0.7 * scale, 1.9 * scale),
                   pal(m, x, y), space=(0.4, 0.75), lean=0.18 if m in TALL else 0.06, stretch=(0.85, 1.2))
    # Packed core around the formations.
    for x, y, d in P.sample(int(P.area() * 0.3 * budget), 0.7):
        m = B.pick(TALL + MID + MID + LOW)
        c = pal(m, x, y)
        B.knot(m, x, y, int(B.size(2, 6)), 0.55, (0.8 * scale, 2.0 * scale), c, space=(0.4, 0.65),
               lean=0.18 if m in TALL else 0.05, stretch=(0.85, 1.2))
    fill(P, pal, budget * 0.7, scale)
    record("gardens", name, start, kind="large formations", at=[round(v, 1) for v in P.c], area=round(P.area()))


def fill(P, pal, budget=1.0, scale=1.0, mixes=None, n=(2, 9), srange=(0.6, 1.7)):
    """Layered colonies inside a patch, then stragglers outside it."""
    mixes = mixes or (TALL + MID + MID + LOW)
    area = P.area()
    for x, y, d in P.sample(max(2, int(area * 0.24 * budget)), 0.25):
        m = B.pick(mixes)
        mix = [m, m, m, B.pick(mixes)]
        k = int(B.size(*n, 1.8) * (0.5 + d))
        c = pal(m, x, y)
        B.knot(mix, x, y, max(1, k), 0.6, (srange[0] * scale, srange[1] * scale * (0.7 + 0.4 * d)),
               lambda mm, a, b: c if rng.random() < 0.8 else pal(mm, a, b), space=(0.4, 0.9),
               lean=0.2 if m in TALL else 0.05, stretch=(0.85, 1.2))
    for x, y, d in P.sample(max(1, int(area * 0.05 * budget)), 0.1, 0.7):
        B.knot(B.pick(SHORT + BUSH[:1]), x, y, int(rng.integers(2, 6)), 0.45, (0.7, 1.5), space=(0.35, 0.7), lean=0.15, stretch=(0.8, 1.4))
    fringe(P, pal, int(area * 0.2 * budget) + 3, scale)


def fringe(P, pal, n, scale=1.0, mixes=None):
    mixes = mixes or (MID + LOW + LOW + SMALL + D("Pebbles", "ShellMix"))
    for x, y, d in P.sample(n, 0.0, 0.3, weighted=False):
        if math.dist((x, y), min(P.nodes, key=lambda q: math.dist(q[:2], (x, y)))[:2]) > P.width * 2.2:
            continue
        m = B.pick(mixes)
        B.knot(m, x, y, int(B.size(1, 4, 2.2)), 0.5, (0.55 * scale, 1.2 * scale), pal, space=(0.6, 1.2))


def carpet(name, P, pal, budget=1.0, scale=1.0):
    """Dense bed of small specimens."""
    start = len(B.placed)
    mix = C("Fingers", "Cushion", "Cushion", "Dome", "Tubes", "CrustB", "BranchA")
    fill(P, pal, 1.5 * budget, 0.8 * scale, mix, (4, 14), (0.6, 1.5))
    record("gardens", name, start, kind="dense small coral", at=[round(v, 1) for v in P.c], area=round(P.area()))


def thicket(name, P, pal, species, budget=1.0, scale=1.0):
    """Stand dominated by one or two branching species."""
    start = len(B.placed)
    fill(P, pal, budget, scale, species * 3 + C("Cushion", "Dome"), (3, 10), (0.8, 2.0))
    record("gardens", name, start, kind="branching thicket", at=[round(v, 1) for v in P.c], area=round(P.area()))


def grove(name, P, kelp=8, budget=1.0, tone=("Green", "Olive")):
    """Kelp core, medium seaweed around it, seagrass spreading outward."""
    start = len(B.placed)
    drift = 0.6 + rng.normal(0, 0.4)
    area = P.area()
    left = kelp
    for x, y, d in P.sample(kelp * 2, 0.55):
        if left <= 0:
            break
        m = B.pick(KELP)
        got = B.knot([m, m, B.pick(KELP)], x, y, min(left, int(rng.integers(2, 6))), 0.8, (0.6, 1.25), space=(0.35, 0.7),
                     lean=0.14, drift=drift, stretch=(0.75, 1.3), pad=0.3, shrink=0.6)
        left -= len(got)
    for x, y, d in P.sample(max(2, int(area * 0.12 * budget)), 0.3):
        m = B.pick(BUSH + BUSH + W("Ribbon"))
        c = weed_colour(KIT[m]["palette"] if rng.random() < 0.5 else tone[1], tone[0])
        B.knot(m, x, y, int(B.size(2, 7)), 0.6, (0.65, 1.6), c, space=(0.35, 0.8), lean=0.2, drift=drift, stretch=(0.75, 1.4))
    for x, y, d in P.sample(max(3, int(area * 0.22 * budget)), 0.08):
        m = B.pick(SHORT + W("Seagrass", "Seagrass"))
        B.knot([m, m, B.pick(SHORT)], x, y, int(B.size(3, 12)), 0.4, (0.8, 1.9), weed_colour(*tone), space=(0.35, 0.8),
               lean=0.2, drift=drift, stretch=(0.7, 1.6))
    for x, y, d in P.sample(int(area * 0.15 * budget) + 2, 0.0, 0.25, weighted=False):
        m = B.pick(SHORT + BUSH + (W("Ribbon") if kelp else []))
        B.place(m, x, y, B.size(0.7, 1.5), tone[0] if m in SHORT else None, lean=B.tilt(0.2, drift), stretch=rng.uniform(0.8, 1.4))
    record("groves", name, start, at=[round(v, 1) for v in P.c], area=round(area))


def meadow(name, P, budget=1.0, tone=("Green", "Olive")):
    grove(name, P, 0, budget, tone)


LEVELS = {"bare": (0, 0, 0), "light": (1, 2, 1), "medium": (2, 4, 3), "rich": (5, 12, 10)}


def anchor(label, level, pal, side=None, weed=0.4):
    """Growth gathered on one flank of a rock and in its crevices."""
    i = next(k for k, r in enumerate(ROCKS) if r["label"] == label)
    S = B.rock_sites(i)
    stats["rocks"][label] = dict(level=level, count=0, on_rock=0)
    if S is None or level == "bare" or not len(S["base"]):
        return
    start = len(B.placed)
    flanks, crev, tops = LEVELS[level]
    base = S["base"]
    a0 = rng.uniform(0, math.tau) if side is None else side
    for f in range(flanks):
        a = a0 + f * rng.uniform(0.5, 1.3) * (1 if f % 2 else -1) * (1 + f // 2)
        diff = np.abs((base[:, 2] - a + math.pi) % math.tau - math.pi)
        cand = base[diff < 0.45]
        if not len(cand):
            cand = base
        for _ in range(rng.integers(3, 6) if level == "rich" else rng.integers(2, 5)):
            x, y, out, _n = cand[rng.integers(len(cand))]
            if rng.random() < weed:
                m = B.pick(SHORT + BUSH + W("Ribbon"))
                B.knot(m, x, y, int(B.size(2, 7)), 0.5, (0.7, 1.6), space=(0.35, 0.8), lean=0.25, drift=out, stretch=(0.8, 1.4))
            else:
                m = B.pick(TALL + MID + MID + LOW)
                B.knot(m, x, y, int(B.size(2, 7)), 0.55, (0.7, 1.8), pal(m, x, y), space=(0.4, 0.8), lean=0.25 if m in TALL else 0.0, drift=out)
    on = 0
    for pts, want, mix in ((S["hollow"], crev, W("Seagrass", "Paddle", "Lettuce") + C("Cushion", "Fingers", "Tubes")),
                           (S["top"], tops, C("CrustA", "CrustB", "Cushion", "Dome", "Fingers"))):
        if not len(pts):
            continue
        # Prefer one sector so growth on top is also lopsided.
        ang = np.arctan2(pts[:, 1] - S["centre"][1], pts[:, 0] - S["centre"][0])
        w = 0.15 + np.maximum(0, np.cos(ang - a0)) ** 2
        got = 0
        for k in rng.choice(len(pts), min(len(pts), 300), replace=False, p=w / w.sum()):
            if got >= want:
                break
            m = B.pick(mix)
            x, y = pts[k]
            got += bool(B.place(m, x, y, B.size(0.6, 1.3), pal(m, x, y), on_rock=True, space=0.5))
        on += got
    stats["rocks"][label].update(count=len(B.placed) - start, on_rock=on)


# ------------------------------------------------------------------ cameras
def ground(x, y):
    return float(B.surface(x, y))


def clear_view(eye, target):
    for t in np.linspace(0, 0.85, 20):
        p = np.array(eye) + (np.array(target) - eye) * t
        if ground(p[0], p[1]) > p[2] - 0.15:
            return False
    return True


def orbit(target, dist, lift, prefer=(-0.57, -0.82), cap=-0.6):
    a0 = math.atan2(prefer[1], prefer[0])
    for k in range(24):
        a = a0 + (k + 1) // 2 * (0.26 if k % 2 else -0.26)
        x, y = target[0] + math.cos(a) * dist, target[1] + math.sin(a) * dist
        eye = (x, y, min(cap, max(ground(x, y) + 0.6, target[2] + lift)))
        if eye[2] > ground(x, y) + 0.4 and clear_view(eye, target):
            return eye
    raise RuntimeError(f"no clear view of {target}")


def keep_clear(eye, target, width=0.8, upto=0.6):
    n = int(math.dist(eye[:2], target[:2]) / 0.5)
    for t in np.linspace(-0.1, upto, max(n, 2)):
        B.block(eye[0] + (target[0] - eye[0]) * t, eye[1] + (target[1] - eye[1]) * t, width)


views = []


def view(name, eye, target, fov=60):
    views.append(dict(name=name, eye=[eye[0], -eye[1], eye[2]], target=[target[0], -target[1], target[2]], fov=fov))


def reuse(name, old):
    v = OLD_VIEWS[old]
    views.append(dict(v, name=name))
    return tuple((v[k][0], -v[k][1], v[k][2]) for k in ("eye", "target"))


def under(name, x, y, h, dist, lift, prefer, fov=68, width=0.8):
    tgt = (x, y, ground(x, y) + h)
    eye = orbit(tgt, dist, lift, prefer)
    keep_clear(eye, tgt, width)
    view(name, eye, tgt, fov)
    return eye, tgt


for e in OLD["emitters"]:
    B.block(e["p"][0] / 100, -e["p"][1] / 100, 0.5)

reuse("01_Aerial", "01_Aerial")
reuse("02_SailingApproach", "02_SailingApproach")
reuse("03_ShallowBeach", "03_ShallowBeach")
view("04_CoralGardenAbove", (-25, -74, 13), (-27, -58, -2.5), 58)
under("05_CoralGardenClose", -25.5, -62.5, 0.6, 6.0, 0.9, (0.2, -1), 70, 1.0)
view("06_OpenSeabedAbove", (-36, -68, 12), (-41, -54, -1.5), 58)
under("07_OpenSeabedBelow", -36, -57, 0.5, 10.0, 0.4, (-1, -0.1), 70)
view("08_SeaweedGroveAbove", (-8, -90, 13), (-11, -76, -4), 58)
under("09_SeaweedGroveClose", -11, -76.5, 1.3, 8.5, 0.2, (-0.8, -0.6), 70, 1.2)
keep_clear(*reuse("10_SubmergedRocks", "06_SubmergedRocks"), 0.8)
under("11_RichRock", -7, -67, 0.0, 11.0, 1.6, (0.3, -1), 68)
reuse("12_TidePool", "10_TidePool")
reuse("13_OverheadReef", "09_OverheadReef")
view("14_BayOverview", (-18, -100, 75), (-18, -60, -3), 62)
keep_clear(*reuse("15_Bubbles", "07_Bubbles"), 1.0)

# ------------------------------------------------------------------ bay gardens
bommie("West reef", Patch(B, -25.5, -62.5, 14, 4.6, 2.6, 2, 0.8), colours("Coral", "Amber", "Rose", share=0.5),
       C("GrandTable", "GrandTree", "GrandFan"), 1.2)
carpet("Beach carpet", Patch(B, -24, -41.5, 11, 2.6, 0.5, 2), colours("Rose", "Amber", "Coral", share=0.55), 1.1)
thicket("East thicket", Patch(B, -5, -46.5, 13, 3.2, -1.2, 2), colours("Amber", "Coral", "Ochre", share=0.7), C("BranchA", "Tubes"), 1.5)
bommie("Headland reef", Patch(B, 5, -63, 10, 3.0, -1.9, 1), colours("Violet", "Rose", "Teal", "Amber", share=0.45), C("GrandFan", "GrandTable"), 1.0)
carpet("Stack foot", Patch(B, -37, -49.5, 7, 2.0, 0.2, 1), colours("Ochre", "Coral", share=0.75), 0.9)
thicket("Outer knoll", Patch(B, -38, -68, 6, 2.2, None, 1), colours("Teal", "Violet", share=0.8), C("BranchB"), 1.0)
bommie("East cove", Patch(B, 24, -62, 12, 3.0, 0.4, 2), colours("Amber", "Violet", share=0.6), C("GrandTree", "GrandFan"), 1.4)
# Small outlying knots.
for name, x, y, L, pal, kind in (("Lane islet", -11.5, -43, 3, colours("Coral"), "c"), ("West islet", -33, -58, 3.5, colours("Violet", "Amber"), "t"),
                                 ("Far islet", 0, -68, 3, colours("Rose", "Amber"), "c"), ("Cove islet", 31, -66, 4, colours("Coral", "Ochre"), "t")):
    P = Patch(B, x, y, L, 1.4, None, 0)
    carpet(name, P, pal, 1.0) if kind == "c" else thicket(name, P, pal, [B.pick(TALL)], 1.2)

# ------------------------------------------------------------------ bay seaweed
grove("Main kelp forest", Patch(B, -11, -76.5, 18, 4.2, 0.3, 2), 22, 1.3)
grove("West kelp", Patch(B, -30, -77, 11, 3.2, 2.6, 1), 9, 1.2, ("Olive", "Green"))
grove("Far west kelp", Patch(B, -53, -59, 8, 2.6, 0.6, 1), 6, 0.8)
grove("Cove kelp", Patch(B, 17, -70, 7, 2.4, 0.2, 1), 5, 0.8, ("Olive", "Golden"))
meadow("Shore meadow", Patch(B, -22.5, -36.5, 7, 1.6, 0.1, 1), 1.0)
meadow("Inner meadow", Patch(B, -23, -50, 8, 2.2, 1.2, 1), 1.3, ("Olive", "Green"))
meadow("East meadow", Patch(B, -6, -40, 5, 1.5, -0.6, 0), 1.0)

# ------------------------------------------------------------------ rocks
muted = colours("Muted", "Ochre", "Teal", share=0.6, stray=0)
ROCK_PLAN = {
    "SubmergedA_002": ("rich", colours("Coral", "Amber", "Violet", share=0.5), -1.3, 0.35),
    "SubmergedA_001": ("medium", colours("Rose", "Ochre"), 0.3, 0.4),
    "SubmergedB_005": ("light", colours("Violet", "Teal"), 0.4, 0.3),
    "BoulderB_006": ("bare", muted, None, 0),
    "ShoreRockA_003": ("medium", colours("Amber", "Coral"), -1.0, 0.5),
    "ShoreRockB_003": ("bare", muted, None, 0),
    "ShoreRockA_004": ("bare", muted, None, 0),
    "SubmergedA_005": ("medium", colours("Ochre", "Coral", "Teal"), 2.8, 0.5),
    "CliffB_003": ("light", colours("Rose", "Amber"), -1.6, 0.4),
    "SubmergedB_007": ("rich", colours("Ochre", "Teal", "Coral", share=0.5), 0.0, 0.6),
    "SubmergedB_006": ("medium", muted, None, 0.6),
    "SubmergedB_009": ("rich", colours("Teal", "Muted", "Rose", share=0.5), None, 0.6),
    "SubmergedB_008": ("light", muted, None, 0.6),
    "ShoreRockB_005": ("light", muted, None, 0.7),
    "SubmergedA_006": ("medium", muted, None, 0.7),
}
for r in ROCKS:
    if r["folder"].endswith("Pools"):
        continue
    if r["label"] in ROCK_PLAN:
        anchor(r["label"], *ROCK_PLAN[r["label"]])
    elif r["folder"].endswith("Underwater") or (r["name"].startswith("SM_Shore") and B.rock_sites(ROCKS.index(r)) is not None
                                               and -float(T(*r["p"][:2])) > 1.0):
        anchor(r["label"], "bare", muted)

# ------------------------------------------------------------------ formations and strays
for m, x, y in (("SM_Bed_Hoop", -3, -72), ("SM_Bed_Spires", -33, -51), ("SM_Bed_Vents", -1, -51)):
    rec = hero(m, x, y, 1.0, None, 4)
    if rec:
        B.knot(D("Pebbles", "Stones") + SMALL, *rec["p"][:2], 4, 1.3, (0.8, 1.4))
for x, y in ((-20.5, -34), (-12, -34.5), (-3, -42)):
    B.knot(SHELLS, x, y, 4, 0.6, (1.1, 1.8))
for x, y, m in ((-24, -70, "SM_Coral_Dome"), (-13, -62, "SM_Coral_BranchB"), (-30, -48.5, "SM_Coral_GrandTable"), (-9, -61, "SM_Weed_Branching"),
                (8, -66, "SM_Coral_Tubes"), (-36, -75, "SM_Weed_Kelp")):
    hero(m, x, y, rng.uniform(1.1, 1.6) if "Grand" not in m else 1.0, B.pick(["Coral", "Rose", "Amber", "Violet"]) if "Coral" in m else None, 3)

# ------------------------------------------------------------------ tide pools
pool_plans = [
    [(-0.35, 0.1, 8, colours("Rose", "Amber", "Coral", share=0.5), 1.3), (0.4, -0.45, 3, colours("Violet", "Teal"), 1.0)],
    [(0.3, 0.3, 5, colours("Amber", "Ochre", share=0.7), 1.0)],
    [(-0.2, -0.4, 6, colours("Coral", "Violet", share=0.6), 1.0)],
    [(0.35, 0.0, 6, colours("Teal", "Rose", share=0.55), 1.1), (-0.5, 0.3, 2.5, colours("Ochre"), 1.0)],
]
for (cx, cy, rx, ry), plan in zip(POOLS, pool_plans):
    for u, v, L, pal, bud in plan:
        P = Patch(B, cx + u * rx, cy + v * ry, L, 1.3 + L * 0.12, None, 1)
        carpet(f"Pool {cx},{cy}", P, pal, bud, 0.85)
    meadow(f"Pool {cx},{cy}", Patch(B, cx - 0.1 * rx, cy + 0.55 * ry, 4, 1.2, None, 0), 0.6)
anchor("SubmergedB_001", "light", colours("Rose", "Amber"), 3.0, 0.3)
for l in ("SubmergedB_002", "SubmergedB_003", "SubmergedB_004"):
    anchor(l, "bare", muted)

# ------------------------------------------------------------------ wider coast
# A handful of distant communities separated by long bare stretches.
made, tries = [], 0
while len(made) < 7 and tries < 6000:
    tries += 1
    x, y = map(float, rng.uniform(-115, 115, 2))
    d = -float(T(x, y))
    if not 2.0 < d < 9 or in_pool(x, y) or (-62 < x < 45 and y < -20) or B.rock_at(x, y) > -d:
        continue
    if any(math.dist((x, y), c) < 28 for c in made):
        continue
    made.append((x, y))
    L = B.size(4, 13, 1.3)
    P = Patch(B, x, y, L, 1.5 + L * 0.15)
    roll = rng.random()
    if d > 6.5:
        for px, py, _ in P.sample(6):
            B.knot(B.pick(D("Stones") + W("Ribbon") + C("Tubes", "Dome")), px, py, 2, 0.8, (0.8, 1.5), muted)
    elif roll < 0.5 and d > 3:
        grove("Coast", P, int(L * 0.6), 0.7)
    elif roll < 0.8:
        thicket("Coast", P, colours(B.pick(["Muted", "Ochre", "Teal"]), "Muted", B.pick(["Coral", "Rose"]), share=0.6, stray=0), [B.pick(TALL)], 0.7)
    else:
        meadow("Coast", P, 0.8)

# A few more coastal communities on the far side.
for x, y, kind in ((-58, 62, "g"), (30, 66, "m"), (78, -2, "t"), (-74, 30, "g")):
    for _ in range(200):
        px, py = x + rng.normal(0, 6), y + rng.normal(0, 6)
        d = -float(T(px, py))
        if 2.5 < d < 6 and B.rock_at(px, py) < -d and not in_pool(px, py):
            P = Patch(B, px, py, 9, 2.8)
            if kind == "g":
                grove("Coast", P, 5, 0.7)
            elif kind == "m":
                meadow("Coast", P, 0.8)
            else:
                thicket("Coast", P, colours("Ochre", "Muted", "Rose", stray=0), C("BranchB"), 0.7)
            break

# Shells and pebbles drift along the edges of existing growth.
grown = [p["p"][:2] for p in B.placed if not p["rock"]]
for k in rng.choice(len(grown), 70, replace=False):
    a, d = rng.uniform(0, math.tau), rng.uniform(1.2, 3.0)
    x, y = grown[k][0] + math.cos(a) * d, grown[k][1] + math.sin(a) * d
    B.knot(SHELLS if rng.random() < 0.6 else D("Pebbles", "Pebbles", "Stones"), x, y, int(B.size(1, 5)), 0.6, (0.9, 1.7), space=(0.6, 1.1))

# ------------------------------------------------------------------ output
# Lowered after layout so the eye sits clear of the wave troughs.
next(v for v in views if v["name"] == "11_RichRock")["eye"][2] = -1.3
views.sort(key=lambda v: v["name"])
inst = B.instances()
out = dict(instances=inst, rejected=B.rejected, on_rock=sum(p["rock"] for p in B.placed),
           min_clearance=round(min(-p["top"] for p in B.placed), 2), stats=stats)
(SAVED / "reef.json").write_text(json.dumps(out))
(SAVED / "views.json").write_text(json.dumps(views, indent=1))
print(len(B.placed), "instances,", len(inst), "types,", out["on_rock"], "on rock", B.rejected)
for k in ("gardens", "groves"):
    for g in stats[k]:
        print(" ", g)
for k, v in stats["rocks"].items():
    print(" ", k, v)

PAL = dict(Coral=(255, 90, 50), Rose=(255, 90, 160), Amber=(255, 170, 30), Ochre=(210, 170, 90), Violet=(170, 80, 255), Teal=(60, 230, 220), Muted=(150, 130, 130))


def draw(data, box, k):
    x0, x1, y0, y1 = box
    X, Y = np.meshgrid(np.arange(x0, x1, 1 / k), np.arange(y1, y0, -1 / k))
    H, S = B.at(B.ground, X, Y), B.at(B.solid, X, Y)
    img = np.stack([np.clip(1 + H / 10, 0, 1) * 0.5, np.clip(1 + H / 12, 0, 1) * 0.7, np.full(H.shape, 0.6)], -1)
    img[H > 0] = (0.4, 0.5, 0.3)
    img[S] = (0.22, 0.2, 0.2)
    im = Image.fromarray((img * 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    f = lambda x, y: ((x - x0) * k, (y1 - y) * k)
    for key, rows in data.items():
        m, p = key.split("|")
        col = PAL.get(p, (70, 200, 60) if KIT[m]["family"] == "Seaweed" else (235, 235, 225))
        for r in rows:
            u, v = f(r[0] / 100, -r[1] / 100)
            q = max(1.5, KIT[m]["radius"] * r[9] * k * 0.8)
            dr.ellipse((u - q, v - q, u + q, v + q), fill=col)
    for e in OLD["emitters"]:
        u, v = f(e["p"][0] / 100, -e["p"][1] / 100)
        dr.ellipse((u - 5, v - 5, u + 5, v + 5), outline=(255, 255, 0), width=2)
    return im


for name, box, k in (("placement_bay", (-62, 42, -92, -28), 8), ("placement_island", (-120, 120, -120, 120), 4)):
    a, b = draw(OLD["instances"], box, k), draw(inst, box, k)
    im = Image.new("RGB", (a.width * 2 + 10, a.height))
    im.paste(a, (0, 0))
    im.paste(b, (a.width + 10, 0))
    im.save(SAVED / "previews" / f"{name}.png")
