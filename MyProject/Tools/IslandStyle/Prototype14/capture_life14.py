"""Runtime review of Prototype 14. Nothing is saved to the map."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14"
TAG = os.environ.get("LIFE14_TAG", "capture")
ONLY = [s for s in os.environ.get("LIFE14_ONLY", "").split(",") if s]
MAP = "/Game/IslandStyle/Prototype14/L_WildlifeLab"
VIEWS = json.loads((SAVED / "views.json").read_text())
notes = []
G = {}
V = ue.Vector


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("LIFE14 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def aim(e, t, fov=60):
    d = t - e
    rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), yaw=math.degrees(math.atan2(d.y, d.x)))
    G["cam"].set_actor_location_and_rotation(e, rot, False, True)
    G["cam"].camera_component.set_field_of_view(fov)


def shot(name, folder=None):
    folder = folder or TAG
    path = SAVED / "captures" / folder / (name + ".png")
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


def manager():
    found = actors(ue.LandWildlifeManager)
    if not found:
        raise RuntimeError("missing LandWildlifeManager")
    return found[0]


def disturbance():
    found = actors(ue.LandDisturbanceActor)
    return found[0] if found else None


def snapshot_states(mgr):
    rows = []
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        rows.append(dict(i=a.index, place=str(a.placement), state=str(a.state),
                         loc=[round(a.location.x, 1), round(a.location.y, 1), round(a.location.z, 1)],
                         fear=round(a.fear, 2), shelter=bool(a.sheltering)))
    return rows


def run_capture():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pawn = pc.get_controlled_pawn() if pc else None
    cams = actors(ue.CameraActor)
    G["cam"] = cams[0] if cams else None
    if G["cam"] is None:
        G["cam"] = world().spawn_actor(ue.CameraActor, V(0, 0, 200), ue.Rotator())
    pc.set_view_target_with_blend(G["cam"], 0)
    mgr = manager()
    dist = disturbance()
    if dist:
        dist.set_editor_property("auto_start", False)
        dist.stop_pass()
        dist.set_actor_location(V(-3200, 1800, 80), False, True)
        dist.set_actor_hidden_in_game(True)
    note("stats " + str(mgr.get_stats()))
    note("aquatic " + str([a.get_actor_label() for a in actors(ue.AquaticLifeManager)]))
    yield from wait(3.4)
    for v in VIEWS:
        if ONLY and v["name"] not in ONLY:
            continue
        eye = V(*[c * 100 for c in v["eye"]])
        target = V(*[c * 100 for c in v["target"]])
        if v["name"] in ("02_WestSand", "05_CloseCrab") and mgr.get_animal_count():
            want = V(-2600, 1400, 70) if v["name"] == "02_WestSand" else V(-1800, 1600, 50)
            crab = mgr.get_animal(0).location
            best = 1e12
            for i in range(mgr.get_animal_count()):
                loc = mgr.get_animal(i).location
                d = math.hypot(loc.x - want.x, loc.y - want.y)
                if d < best:
                    best, crab = d, loc
            target = crab + V(0, 0, 8)
            if v["name"] == "05_CloseCrab":
                eye = crab + V(-180, 220, 140)
            else:
                eye = V(crab.x + 40, crab.y - 320, crab.z + 170)
        aim(eye, target, v["fov"])
        yield from wait(0.8)
        yield from shot(v["name"], "habitat")
    (SAVED / "habitat_states.json").write_text(json.dumps(snapshot_states(mgr), indent=1))


def run_disturb():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = [a for a in actors(ue.CameraActor) if a.get_actor_label() == "Life_03_RockyShore"]
    G["cam"] = cams[0] if cams else actors(ue.CameraActor)[0]
    pc.set_view_target_with_blend(G["cam"], 0)
    mgr = manager()
    dist = disturbance()
    if dist:
        dist.set_editor_property("auto_start", False)
        dist.stop_pass()
        dist.set_actor_hidden_in_game(False)
        dist.set_actor_location(V(-3200, 1800, 80), False, True)
    yield from wait(3.4)
    yield from shot("01_Before", "disturb")
    before = snapshot_states(mgr)
    if dist:
        dist.start_pass()
    reacted = []
    sheltered = []
    for step in range(40):
        yield from wait(0.45)
        st = mgr.get_stats()
        note("t=%.1f retreat=%s shelter=%s disturb=%s" % (step * 0.45, st.retreating, st.sheltering, st.disturbances))
        if st.retreating >= 2 and "02_Retreat" not in reacted:
            yield from shot("02_Retreat", "disturb")
            reacted.append("02_Retreat")
        if st.sheltering >= 2 and "03_Shelter" not in sheltered:
            yield from shot("03_Shelter", "disturb")
            sheltered.append("03_Shelter")
        if dist and not dist.is_moving() and step > 8:
            break
    yield from wait(5.5)
    yield from shot("04_After", "disturb")
    after = snapshot_states(mgr)
    report = dict(before=before, after=after, stats=dict(
        animals=mgr.get_stats().animals, retreating=mgr.get_stats().retreating,
        sheltering=mgr.get_stats().sheltering, foraging=mgr.get_stats().foraging),
        captured_retreat=bool(reacted), captured_shelter=bool(sheltered))
    (SAVED / "disturb_report.json").write_text(json.dumps(report, indent=1, default=str))
    note("disturb " + json.dumps({k: report[k] for k in ("captured_retreat", "captured_shelter", "stats")}))


def run_perf():
    yield from wait(2.0)
    mgr = manager()
    cmd("r.SetRes 1600x900")
    yield from wait(1.0)
    rows = {}
    for scale, name in ((1.0, "normal"), (3.0, "x3"), (0.0, "hidden")):
        if name == "hidden":
            mgr.set_paused(True)
        else:
            mgr.set_paused(False)
            mgr.rebuild(scale if scale else 1.0)
        yield from wait(1.2)
        samples = []
        for _ in range(20):
            yield from wait(0.05)
            samples.append(ue.LandWildlifeManager.get_frame_costs())
        st = mgr.get_stats()
        rows[name] = dict(
            animals=st.animals, sim_ms=round(st.simulation_ms, 3), upload_ms=round(st.upload_ms, 3),
            decisions=round(st.decisions_per_second, 1),
            game=round(sum(s.x for s in samples) / len(samples), 3),
            render=round(sum(s.y for s in samples) / len(samples), 3),
            gpu=round(sum(s.z for s in samples) / len(samples), 3),
        )
        note("perf " + name + " " + json.dumps(rows[name]))
    mgr.rebuild(1.0)
    mgr.set_paused(False)
    (SAVED / "perf.json").write_text(json.dumps(rows, indent=1))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE14 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 900:
            raise TimeoutError("capture timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


def main():
    if TAG == "disturb":
        yield from run_disturb()
    elif TAG == "perf":
        yield from run_perf()
    else:
        yield from run_capture()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
