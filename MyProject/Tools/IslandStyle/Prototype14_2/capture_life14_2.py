"""Runtime review of Prototype 14.2. Nothing is saved to the map."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_2"
TAG = os.environ.get("LIFE142_TAG", "capture")
MAP = "/Game/IslandStyle/Prototype14_2/L_WildlifeLab"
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
    ue.log("LIFE142 " + str(s))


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


def animal(mgr, i):
    return mgr.get_animal(i)


def moving_index(mgr, prefer=None):
    best, score = 0, -1.0
    for i in range(mgr.get_animal_count()):
        a = animal(mgr, i)
        s = a.speed
        if prefer is not None:
            s -= 0.002 * math.hypot(a.location.x - prefer.x, a.location.y - prefer.y)
        if s > score:
            best, score = i, s
    return best


def follow(mgr, i, back=210.0, height=95.0, fov=42.0):
    a = animal(mgr, i)
    yaw = math.radians(a.yaw)
    eye = a.location + V(-math.cos(yaw) * back + math.sin(yaw) * 90.0,
                         -math.sin(yaw) * back - math.cos(yaw) * 90.0, height + 55.0)
    aim(eye, a.location + V(-math.cos(yaw) * 55.0, -math.sin(yaw) * 55.0, 4), fov)
    return a


def setup():
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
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
    try:
        mgr.set_draw_debug(False)
        mgr.set_debug_meshes(False)
    except Exception:
        pass
    return mgr, dist


def stats_row(mgr):
    st = mgr.get_stats()
    return dict(
        animals=st.animals, batches=st.batches, footprints=mgr.get_footprint_count(),
        cap=getattr(st, "footprint_cap", 0), print_batches=getattr(st, "footprint_batches", 0),
        sim_ms=round(st.simulation_ms, 3), upload_ms=round(st.upload_ms, 3),
        footprint_ms=round(getattr(st, "footprint_ms", 0.0), 3),
        retreating=st.retreating, sheltering=st.sheltering, foraging=st.foraging,
        draw_debug=bool(mgr.get_editor_property("draw_debug")),
    )


def run_capture():
    yield from wait(2.0)
    mgr, dist = setup()
    note("stats " + json.dumps(stats_row(mgr)))
    yield from wait(1.2)

    idx = moving_index(mgr, V(-1800, 1600, 50))
    follow(mgr, idx, back=170.0, height=78.0, fov=42.0)
    yield from wait(0.5)
    yield from shot("01_WalkingCleanSand", "review")
    yield from wait(3.2)
    start = animal(mgr, idx).location
    yaw0 = animal(mgr, idx).yaw

    curved = False
    for _ in range(28):
        yield from wait(0.35)
        a = follow(mgr, idx, back=230.0, height=95.0, fov=44.0)
        if abs(((a.yaw - yaw0 + 180) % 360) - 180) > 28 and mgr.get_footprint_count() >= 6:
            curved = True
            break
        if a.speed < 8 and _ > 8:
            idx = moving_index(mgr)
    yield from shot("02_VisibleTrail", "review")
    if not curved:
        for _ in range(16):
            yield from wait(0.3)
            a = follow(mgr, idx, back=240.0, height=100.0)
            if abs(((a.yaw - yaw0 + 180) % 360) - 180) > 22:
                curved = True
                break
    yield from shot("03_CurvedTrail", "review")
    note("curve " + json.dumps(dict(found=curved, prints=mgr.get_footprint_count(), start=[start.x, start.y])))

    pause_i = None
    for _ in range(40):
        for i in range(mgr.get_animal_count()):
            a = animal(mgr, i)
            if a.speed < 2.5 and ("PAUSE" in str(a.state).upper() or "FORAGE" in str(a.state).upper()):
                pause_i = i
                break
        if pause_i is not None:
            break
        yield from wait(0.2)
    if pause_i is None:
        pause_i = idx
    hold = animal(mgr, pause_i).location
    follow(mgr, pause_i, back=160.0, height=78.0, fov=40.0)
    yield from shot("04_PauseStart", "review")
    stayed = True
    for _ in range(6):
        yield from wait(0.2)
        now = animal(mgr, pause_i)
        if now.speed > 4 or math.hypot(now.location.x - hold.x, now.location.y - hold.y) > 3:
            stayed = False
            break
    now = animal(mgr, pause_i)
    follow(mgr, pause_i, back=160.0, height=78.0, fov=40.0)
    yield from shot("04_PauseHold", "review")
    note("pause " + json.dumps(dict(
        index=pause_i, stayed=stayed, state=str(now.state),
        moved=round(math.hypot(now.location.x - hold.x, now.location.y - hold.y), 2),
        speed=round(now.speed, 2), prints=mgr.get_footprint_count())))

    cams = {a.get_actor_label(): a for a in actors(ue.CameraActor)}
    if "Life_03_RockyShore" in cams:
        c = cams["Life_03_RockyShore"]
        G["cam"].set_actor_location_and_rotation(c.get_actor_location(), c.get_actor_rotation(), False, True)
        G["cam"].camera_component.set_field_of_view(c.camera_component.field_of_view)
    yield from wait(0.4)
    yield from shot("06_SeveralCrabs", "review")

    for label, name in (("Life_01_BeachApproach", "07_BeachApproach"), ("Life_07_SailingBeach", "07_SailingDistance")):
        if label not in cams:
            continue
        c = cams[label]
        G["cam"].set_actor_location_and_rotation(c.get_actor_location(), c.get_actor_rotation(), False, True)
        G["cam"].camera_component.set_field_of_view(c.camera_component.field_of_view)
        yield from wait(0.4)
        yield from shot(name, "review")

    (SAVED / "review_states.json").write_text(json.dumps(dict(stats=stats_row(mgr), curve=curved), indent=1))


def run_disturb():
    yield from wait(2.0)
    mgr, dist = setup()
    if dist:
        dist.set_actor_hidden_in_game(False)
        dist.set_editor_property("show_marker", True)
    cams = [a for a in actors(ue.CameraActor) if a.get_actor_label() == "Life_03_RockyShore"]
    if cams:
        G["cam"].set_actor_location_and_rotation(cams[0].get_actor_location(), cams[0].get_actor_rotation(), False, True)
    yield from wait(1.2)
    if dist:
        dist.start_pass()
    captured = False
    for step in range(36):
        yield from wait(0.4)
        st = mgr.get_stats()
        note("t=%.1f retreat=%s shelter=%s prints=%s" % (step * 0.4, st.retreating, st.sheltering, mgr.get_footprint_count()))
        if st.retreating >= 2 and not captured:
            idx = moving_index(mgr)
            follow(mgr, idx, back=240.0, height=100.0, fov=44.0)
            yield from wait(0.5)
            yield from shot("05_RetreatTrail", "review")
            captured = True
        if captured and st.sheltering >= 1:
            break
    if not captured:
        yield from shot("05_RetreatTrail", "review")
    (SAVED / "disturb_report.json").write_text(json.dumps(dict(captured=captured, stats=stats_row(mgr)), indent=1))


def run_diagnose():
    yield from wait(2.0)
    mgr, dist = setup()
    mgr.set_draw_debug(True)
    yield from wait(2.8)
    idx = moving_index(mgr, V(-1800, 1600, 50))
    follow(mgr, idx, back=260.0, height=130.0, fov=46.0)
    yield from wait(0.5)
    yield from shot("08_Diagnostic", "review")
    note("diagnose " + json.dumps(stats_row(mgr)))
    mgr.set_draw_debug(False)


def run_perf():
    yield from wait(2.0)
    mgr, dist = setup()
    cmd("r.SetRes 1600x900")
    yield from wait(1.0)
    rows = {}
    for scale, name in ((1.0, "normal"), (3.0, "stress48")):
        mgr.set_paused(False)
        if scale != 1.0 or name != "normal":
            mgr.rebuild(scale)
            mgr.advance(4.0)
        yield from wait(6.0)
        note("live prints %s states %s" % (mgr.get_footprint_count(), [(str(animal(mgr, i).state), round(animal(mgr, i).speed, 1)) for i in range(min(6, mgr.get_animal_count()))]))
        samples = []
        for _ in range(20):
            yield from wait(0.05)
            samples.append(ue.LandWildlifeManager.get_frame_costs())
        row = stats_row(mgr)
        row.update(
            game=round(sum(s.x for s in samples) / len(samples), 3),
            render=round(sum(s.y for s in samples) / len(samples), 3),
            gpu=round(sum(s.z for s in samples) / len(samples), 3),
        )
        rows[name] = row
        note("perf " + name + " " + json.dumps(row))
    mgr.rebuild(1.0)
    (SAVED / "perf.json").write_text(json.dumps(rows, indent=1))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE142 capture done")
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
    elif TAG == "diagnose":
        yield from run_diagnose()
    else:
        yield from run_capture()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
