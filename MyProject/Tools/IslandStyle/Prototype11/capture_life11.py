"""Runtime review of Prototype 11. Nothing is saved to the map.

before / after : matching fixed views, plus staged stills in `after`.
motion         : image sequences at a fixed time step.
test           : long accelerated simulation with checks.
perf           : frame costs for several population sizes.
"""
import json
import math
import os
import shutil
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype11"
TAG = os.environ.get("UW11_TAG", "after")
ONLY = [s for s in os.environ.get("UW11_ONLY", "").split(",") if s]
MAP = "/Game/IslandStyle/Prototype10/L_ShelteredIsle_ReefComposition" if TAG == "before" else "/Game/IslandStyle/Prototype11/L_ShelteredIsle_ReefLife"
VIEWS = json.loads((SAVED / "views.json").read_text())
V = ue.Vector
notes = []
G = {}
S = ue.AquaticState


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("UW11 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def frames(n):
    for _ in range(n):
        yield


def aim(e, t, fov=60):
    d = t - e
    rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), yaw=math.degrees(math.atan2(d.y, d.x)))
    G["cam"].set_actor_location_and_rotation(e, rot, False, True)
    G["cam"].camera_component.set_field_of_view(fov)


def under(e, margin=40):
    lo = G["m"].get_floor_height(e) + margin
    return V(e.x, e.y, min(-70, max(lo, e.z)))


def fwd(yaw, d=1.0):
    a = math.radians(yaw)
    return V(math.cos(a) * d, math.sin(a) * d, 0)


def shot(name, folder=None):
    path = (folder or SAVED / "captures" / TAG) / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    cmd("HighResShot 1600x900 filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.6)
    while not (path.exists() and path.stat().st_size > 1000):
        if time.monotonic() > end:
            raise RuntimeError("no screenshot " + name)
        yield


def wanted(name):
    return not ONLY or any(o in name for o in ONLY)


def find(label, n=0):
    m = G["m"]
    return [i for i in range(m.get_fish_count()) if str(m.get_fish(i).placement) == label][n]


def P(x, y, z=0):
    """Layout metres to Unreal."""
    return V(x * 100, -y * 100, z * 100)


def reset(settle=4.0):
    m = G["m"]
    m.release_actor()
    m.rebuild(1.0)
    m.advance(settle)


# Open water used for staged scenes.
A, B = P(-52, -70), P(-40, -71)


def stage(label, a=A, b=B, n=0):
    i = find(label, n)
    if not G["m"].stage_fish(i, a, b):
        raise RuntimeError("cannot stage " + label)
    return i


def side(i, dist, lift=0.15, ahead=0.5, fov=50):
    f = G["m"].get_fish(i)
    c = f.location
    aim(under(c + fwd(f.yaw - 90, dist) + fwd(f.yaw, dist * ahead) + V(0, 0, dist * lift), 25), c, fov)


def follow(target, offset, fov=60, k=0.08):
    G["look"] = target if G.get("look") is None else G["look"] + (target - G["look"]) * k
    e = G["look"] + offset
    aim(e if offset.z > 300 else under(e), G["look"], fov)


# ------------------------------------------------------------------ scenes
# Each scene sets up the world and returns (update(t), still_time, length).

def scene_close(label, k=2.3):
    def make():
        reset()
        i = stage(label)
        L = G["m"].get_fish(i).length
        G["m"].advance(0.5)
        return (lambda t: side(i, max(130, L * k))), 1.0, 5
    return make


def scene_school(offset, dist=520):
    def make():
        reset()
        i = stage("School_WestOpen", P(-54, -70), P(-40, -72))
        sc = G["m"].get_fish(i).school
        G["m"].advance(1.5)
        G["look"] = None
        return (lambda t: follow(G["m"].get_school_center(sc), offset * dist)), 1.0, 6
    return make


def scene_split():
    reset()
    m = G["m"]
    i = stage("School_WestOpen", P(-50, -60), P(-40, -56))
    sc = m.get_fish(i).school
    m.advance(1.0)
    G["look"], G["split"] = None, False

    def up(t):
        if t > 1 and not G["split"]:
            G["split"] = True
            m.split_school(sc, 5.0)
        follow(m.get_school_center(sc), V(0, 300, 1400), 60)
    return up, 4.5, 12


def scene_boat(school, below=False):
    want = S.FLEE if school else S.HIDE

    def make():
        # Reactions are random. Find a run that shows the intended one, then replay it.
        for n in range(8):
            setup(4.0 + n)
            for _ in range(150):
                G["m"].advance(1 / 30 - 1e-4)
            if any(G["m"].get_fish(i).state == want for i in G["ids"]):
                break
        return setup(4.0 + n)

    def setup(settle):
        G["m"].set_paused(True)
        reset(settle)
        m = G["m"]
        c = P(-48, -72) if below else P(-17, -59)
        if school:
            ids = [stage("School_WestOpen" if below else "School_Channel", c + V(150, 60, 0), c + V(-900, 60, 0))]
        else:
            ids = [stage(lab, c + V(dx, dy, 0), c + V(dx - 900, dy, 0), k)
                   for lab, k, dx, dy in (("KelpForest", 0, 0, -130), ("KelpForest", 1, 220, 140),
                                          ("WestReef_Small", 0, 100, 60), ("WestReef_Small", 1, -80, 180))]
        m.advance(0.3)
        m.drive_actor(G["boat"], c + V(-1700 if below else -1900, 0, 0), c + V(1300, 0, 0), 320)
        if below:
            G["look"] = None
            sc = m.get_fish(ids[0]).school
        else:
            aim(c + V(-100, 400, 1500), c + V(-100, 0, -150), 68)
        G["seen"], G["ids"] = set(), ids

        def up(t):
            if below:
                mid = m.get_school_center(sc) * 0.65 + G["boat"].get_actor_location() * 0.35
                mid = V(mid.x, mid.y, -170)
                G["look"] = mid if G["look"] is None else G["look"] + (mid - G["look"]) * 0.1
                aim(under(G["look"] + V(250, 750, -150)), G["look"], 85)
            for i in ids:
                st = m.get_fish(i).state
                if st in (S.FLEE, S.HIDE) and i not in G["seen"]:
                    G["seen"].add(i)
                    note(f"fish {i} {st.name} at {t:.1f}s")
        return up, 3.2 if below else 3.8, 11
    return make


def scene_hunt():
    reset()
    m = G["m"]
    prey = stage("WestReef_Small", P(-51, -72), P(-38, -73))
    hunter = stage("Hunter_West", P(-58, -72), P(-38, -73))
    m.advance(0.2)
    if m.force_hunt(hunter, prey, True) < 0:
        raise RuntimeError("hunt refused")
    G["look"], G["fed"], G["dist"] = None, None, 600.0

    def up(t):
        h, p = m.get_fish(hunter), m.get_fish(prey)
        if h.state == S.FEED and G["fed"] is None:
            G["fed"] = t
            note(f"caught at {t:.2f}s")
        chasing = h.state == S.HUNT
        mid = (h.location + p.location) * 0.5 if chasing else h.location
        want = max(380.0, (h.location - p.location).length() * 1.05 + 220) if chasing else 360.0
        G["dist"] += (want - G["dist"]) * (1.0 if G["look"] is None else 0.06)
        follow(mid, V(0, G["dist"], 50), 55, 0.2)
    return up, 1.5, 9


def scene_variants():
    reset()
    m = G["m"]
    c = P(-52, -70)
    row = [("InnerMeadow", 0), ("EastThicket", 0), ("RichRock", 0), ("WestReef_Pair", 0), ("KelpForest", 0), ("WestRock", 0)]
    for n, (lab, k) in enumerate(row):
        a = c + V(-320 + n * 120, 0, 0)
        stage(lab, a, a + V(900, 250, 0), k)
    m.advance(0.3)
    aim(c + V(0, 700, -220), c + V(0, 0, -240), 72)
    return (lambda t: None), 0.5, 3


SCENES = {
    "09_Variants": scene_variants,
    "10_Close_Buttonfish": scene_close("InnerMeadow"),
    "11_Close_Sailfin": scene_close("WestReef_Pair", 2.8),
    "12_Close_Snapjaw": scene_close("Hunter_West"),
    "13_School_Side": scene_school(V(0.2, 1, 0.1)),
    "14_School_Front": scene_school(V(1, 0.4, 0.15)),
    "15_School_Above": scene_school(V(0, 0.3, 1.6), 520),
    "16_School_Split": scene_split,
    "17_Boat_Individuals": scene_boat(False),
    "18_Boat_School": scene_boat(True),
    "18_Boat_School_Under": scene_boat(True, True),
    "19_Hunt": scene_hunt,
}


# ------------------------------------------------------------------ modes

def weed(q):
    if "weed" not in G:
        G["weed"] = json.loads((SAVED / "environment.json").read_text())
    w = G["weed"]
    i, j = round((q.x - w["origin"][0]) / w["cell"]), round((q.y - w["origin"][1]) / w["cell"])
    return w["weed"][j * w["nx"] + i] / 255


def in_view(e, t, fov):
    """Score how well the current moment shows fish from this camera."""
    m, f = G["m"], (t - e).normal()
    lim = math.cos(math.radians(fov * 0.28))
    score = 0.0
    for i in range(m.get_fish_count()):
        a = m.get_fish(i)
        d = a.location - e
        L = d.length()
        if L < 250 + a.length * 1.5:
            return -1
        if L < 2200 and d.normal().dot(f) > lim:
            if e.z < 0 and any(m.get_floor_height(e + d * k) > (e + d * k).z for k in (0.3, 0.5, 0.7, 0.9)):
                continue
            clear = 1 / (1 + sum(weed(e + d * k) for k in (0.4, 0.55, 0.7, 0.85, 1.0))) if e.z < 0 else 1
            score += (0.15 if a.school >= 0 else 1.0) * min(1.5, 900 / L) * clear
    return min(score, 8)


def fixed_views():
    m = G.get("m")
    for v in VIEWS:
        if not wanted(v["name"]):
            continue
        e, t = V(*v["eye"]) * 100, V(*v["target"]) * 100
        if m:
            # The simulation is deterministic: find a good moment, then replay to it.
            reset(6.0)
            m.set_paused(True)
            best, at = -2, 0
            for n in range(90):
                sc = in_view(e, t, v["fov"])
                if sc > best:
                    best, at = sc, n
                if best >= 5:
                    break
                m.advance(1.0)
            reset(6.0)
            for _ in range(at):
                m.advance(1.0)
            note(f"{v['name']} at {at + 6}s score {best:.1f}")
        aim(e, t, v["fov"])
        yield from wait(3.0)
        yield from shot(v["name"])
    if m:
        m.set_paused(False)


def stills():
    yield from fixed_views()
    if TAG == "before":
        return
    m = G["m"]
    for name, make in SCENES.items():
        if not wanted(name):
            continue
        up, at, _ = make()
        m.set_paused(True)
        t = 0.0
        while t < at:
            m.advance(1 / 30 - 1e-4)
            t += 1 / 30
            up(t)
        yield from wait(2.0)
        yield from shot(name)
        if name == "19_Hunt":
            h = find("Hunter_West")
            q = find("WestReef_Small")
            while m.get_fish(h).state == S.HUNT and (m.get_fish(h).location - m.get_fish(q).location).length() > 190 and t < 8:
                m.advance(1 / 30 - 1e-4)
                t += 1 / 30
                up(t)
            f = m.get_fish(h)
            aim(under(f.location + fwd(f.yaw + 80, 420) + fwd(f.yaw, 140) + V(0, 0, 40)), f.location + fwd(f.yaw, 110), 55)
            yield from wait(1.5)
            yield from shot("20_Feed_Strike")
            for k, extra in enumerate((0.0, 0.5, 0.45)):
                while G["fed"] is None and t < 10:
                    m.advance(1 / 30 - 1e-4)
                    t += 1 / 30
                    up(t)
                m.advance(extra or 0.04)
                f = m.get_fish(h)
                aim(under(f.location + fwd(f.yaw + 80, 300) + fwd(f.yaw, 80) + V(0, 0, 40)), f.location + fwd(f.yaw, 30), 55)
                yield from wait(1.0)
                yield from shot(f"21_Feed_{k + 1}")
        m.release_actor()
        m.set_paused(False)


def motion():
    fps = 30   # matches Advance, so replays follow the same course as stills
    ue.AquaticLifeManager.set_fixed_step(fps)
    for name, make in SCENES.items():
        if not wanted(name) or name == "09_Variants":
            continue
        out = SAVED / "motion" / name
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        G["m"].set_paused(True)
        up, _, length = make()
        up(0)
        yield from frames(25)
        G["m"].set_paused(False)
        for n in range(int(length * fps)):
            up(n / fps)
            ue.AquaticLifeManager.capture_frame((out / f"{n:04d}.jpg").as_posix())
            yield
            if name == "19_Hunt" and G["fed"] is not None and n / fps > G["fed"] + 2.5:
                break
        yield from frames(3)
        G["m"].release_actor()
        note(f"recorded {name}")
    ue.AquaticLifeManager.set_fixed_step(0)


def test():
    res = G["m"].run_self_test(600.0)
    (SAVED / "selftest.json").write_text(json.dumps(json.loads(res), indent=1))
    note(res)
    res = G["m"].run_fallback_test(120.0)
    (SAVED / "selftest_fallback.json").write_text(json.dumps(json.loads(res), indent=1))
    note("fallback " + res)
    yield


def measure(sec=3.0):
    yield from wait(1.5)
    ft, cost = [], []
    end = time.monotonic() + sec
    while time.monotonic() < end:
        ft.append(G["dt"] * 1000)
        c = ue.AquaticLifeManager.get_frame_costs()
        cost.append((c.x, c.y, c.z))
        yield
    med = lambda a: round(sorted(a)[len(a) // 2], 3)
    return dict(frame=med(ft), game=med([c[0] for c in cost]), render=med([c[1] for c in cost]), gpu=med([c[2] for c in cost]))


def perf():
    m = G["m"]
    cmd("t.MaxFPS 0")
    cmd("r.VSync 0")
    out = []
    cases = [("hidden", 1, False, True), ("normal", 1, True, True), ("normal_noanim", 1, True, False),
             ("x5", 5, True, True), ("x20", 20, True, True), ("x20_noanim", 20, True, False), ("x20_hidden", 20, False, True)]
    for rnd in range(2):
        for name, scale, vis, anim in (cases if rnd == 0 else cases[::-1]):
            m.rebuild(float(scale))
            m.advance(3.0)
            m.set_fish_visible(vis)
            m.set_animation_enabled(anim)
            if name == "hidden":
                m.set_paused(True)
            for v in VIEWS:
                if v["name"] not in ("01_AboveReef", "02_SailingHeight", "04_UnderCoral"):
                    continue
                aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
                r = yield from measure()
                s = m.get_stats()
                r.update(case=name, view=v["name"], individuals=s.individuals, school_fish=s.school_fish, brains=s.active_brains,
                         decisions=s.decisions_per_second, sim=round(s.simulation_ms, 4), upload=round(s.upload_ms, 4), batches=s.batches)
                out.append(r)
            m.set_paused(False)
    (SAVED / "perf.json").write_text(json.dumps(out, indent=1))
    m.rebuild(20.0)
    m.advance(5.0)
    v = VIEWS[0]
    aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
    yield from wait(2.0)
    yield from shot("stress_x20", SAVED / "captures" / "perf")


def main():
    yield from wait(10)
    cmd("r.LandscapeLOD0DistributionScale 3")
    cmd("r.StaticMeshLODDistanceScale 0.35")
    comps = [c for a in actors(ue.InstancedFoliageActor) for c in a.get_components_by_class(ue.InstancedStaticMeshComponent)]
    note(f"foliage components={len(comps)} instances={sum(c.get_instance_count() for c in comps)}")
    fx = actors(ue.NiagaraActor)
    note(f"niagara actors={len(fx)} active={sum(a.niagara_component.is_active() for a in fx)}")
    G["boat"] = [a for a in actors(ue.Actor) if "Rowboat" in a.get_class().get_name()][0]
    note(f"boat z={G['boat'].get_actor_location().z:.1f} buoyancy={bool(G['boat'].get_component_by_class(ue.BuoyancyComponent))}")
    w = actors(ue.WaterBody)[0].get_water_body_component()
    for x, y in ((-1600, 4000), (-6200, -4400), (0, 15000)):
        note(f"depth {x},{y} = {w.get_water_surface_info_at_location(V(x, y, 0), True)[3]:.1f}")
    G["cam"] = [a for a in actors(ue.CameraActor) if a.get_actor_label() == "RockDetail"][0]
    G["cam"].root_component.set_mobility(ue.ComponentMobility.MOVABLE)
    ue.GameplayStatics.get_player_controller(world(), 0).set_view_target_with_blend(G["cam"], 0.0)
    pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
    if pawn:
        pawn.set_actor_hidden_in_game(True)
        pawn.set_actor_enable_collision(False)
    if TAG != "before":
        G["m"] = actors(ue.AquaticLifeManager)[0]
        note(G["m"].get_stats())
    yield from dict(before=stills, after=stills, motion=motion, test=test, perf=perf)[TAG]()


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (f"{TAG}_partial.txt" if ONLY else f"{TAG}.txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("UW11 capture done")
    cmd("quit")


def tick(dt):
    G["dt"] = dt
    try:
        if time.monotonic() - G["t0"] > 1500:
            raise TimeoutError("capture timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
