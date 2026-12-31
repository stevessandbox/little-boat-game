"""Capture authored cameras and a verified crab view. Does not save the map."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_1"
TAG = os.environ.get("LIFE141_TAG", "captureauthored")
MAP = "/Game/IslandStyle/Prototype14/L_WildlifeLab"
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
    ue.log("LIFE141 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def aim(e, t, fov=60):
    d = t - e
    rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), yaw=math.degrees(math.atan2(d.y, d.x)))
    G["cam"].set_actor_location_and_rotation(e, rot, False, True)
    G["cam"].camera_component.set_field_of_view(fov)


def shot(name, folder):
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


def nearest_animal(mgr, loc):
    best = None
    pick = None
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        d = (a.location - loc).size() if hasattr(a.location - loc, "size") else math.sqrt(
            (a.location.x - loc.x) ** 2 + (a.location.y - loc.y) ** 2 + (a.location.z - loc.z) ** 2)
        if best is None or d < best:
            best, pick = d, a
    return pick, best


def draw_debug(mgr):
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        ue.SystemLibrary.draw_debug_sphere(world(), a.location + V(0, 0, 18), 22, 10, ue.LinearColor(1, 0.1, 0.05, 1), 8.0, 2.0)
        ue.SystemLibrary.draw_debug_string(world(), a.location + V(0, 0, 42), str(i), None, ue.LinearColor(1, 1, 0.2, 1), 8.0)
    st = mgr.get_stats()
    text = "LandWildlife animals=%s batches=%s walkable=%s shelters=%s retreat=%s shelter=%s" % (
        st.animals, st.batches, st.walkable_cells, st.shelters, st.retreating, st.sheltering)
    ue.SystemLibrary.print_string(world(), text, True, True, ue.LinearColor(0.2, 1, 0.3, 1), 8.0)
    note(text)


def spawn_debug_meshes(mgr):
    mgr.set_debug_meshes(True)
    note("debug meshes enabled animals=%s" % mgr.get_animal_count())


def run_authored():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pawn = pc.get_controlled_pawn() if pc else None
    mgr = manager()
    dist = disturbance()
    if dist:
        dist.set_editor_property("auto_start", False)
        dist.stop_pass()
    note("player %s loc=%s view=%s" % (
        pawn.get_class().get_name() if pawn else None,
        pawn.get_actor_location() if pawn else None,
        pc.get_view_target().get_actor_label() if pc.get_view_target() else None))
    yield from wait(1.0)
    yield from shot("00_DefaultPlay", "authored")
    cams = {a.get_actor_label(): a for a in actors(ue.CameraActor)}
    for name in ("Life_05_CloseCrab", "Life_06_Shelter", "Life_01_BeachApproach", "Life_02_WestSand", "Life_03_RockyShore"):
        cam = cams.get(name)
        if not cam:
            note("missing " + name)
            continue
        pc.set_view_target_with_blend(cam, 0)
        animal, dist_cm = nearest_animal(mgr, cam.get_actor_location())
        note("%s nearest=%s dist=%.1f cam=%s crab=%s" % (
            name, animal.index if animal else None, dist_cm or -1, cam.get_actor_location(), animal.location if animal else None))
        yield from wait(0.5)
        yield from shot(name, "authored")
    (SAVED / "authored_states.json").write_text(json.dumps([
        {"i": mgr.get_animal(i).index, "place": str(mgr.get_animal(i).placement), "loc": [
            round(mgr.get_animal(i).location.x, 1), round(mgr.get_animal(i).location.y, 1), round(mgr.get_animal(i).location.z, 1)
        ]} for i in range(mgr.get_animal_count())
    ], indent=1))


def run_debug():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    G["cam"] = cams[0] if cams else world().spawn_actor(ue.CameraActor, V(0, 0, 200), ue.Rotator())
    pc.set_view_target_with_blend(G["cam"], 0)
    mgr = manager()
    dist = disturbance()
    if dist:
        dist.set_editor_property("auto_start", False)
        dist.stop_pass()
        dist.set_actor_hidden_in_game(True)
    yield from wait(1.0)
    draw_debug(mgr)
    animal = mgr.get_animal(0)
    # Prefer a MidSand crab if present, otherwise the first verified instance.
    for i in range(mgr.get_animal_count()):
        if str(mgr.get_animal(i).placement) == "MidSand":
            animal = mgr.get_animal(i)
            break
    crab = animal.location
    aim(crab + V(-180, 220, 140), crab + V(0, 0, 8), 46)
    yield from wait(0.4)
    yield from shot("01_VerifiedCrab", "debug")
    yield from wait(0.8)
    yield from shot("01b_VerifiedCrab_Later", "debug")
    spawn_debug_meshes(mgr)
    yield from wait(0.5)
    animal = mgr.get_animal(0)
    for i in range(mgr.get_animal_count()):
        if str(mgr.get_animal(i).placement) == "MidSand":
            animal = mgr.get_animal(i)
            break
    crab = animal.location
    aim(crab + V(-180, 220, 140), crab + V(0, 0, 8), 46)
    yield from shot("02_DebugMeshes", "debug")
    mgr.set_debug_meshes(False)
    yield from wait(0.4)
    # Wider beach view aimed at the same verified crab cluster.
    aim(crab + V(-40, -420, 220), crab + V(0, 0, 10), 54)
    yield from wait(0.4)
    yield from shot("03_VerifiedCluster", "debug")
    # Authored close camera plus debug markers, to show the miss.
    authored = [a for a in actors(ue.CameraActor) if a.get_actor_label() == "Life_05_CloseCrab"]
    if authored:
        pc.set_view_target_with_blend(authored[0], 0)
        draw_debug(mgr)
        yield from wait(0.4)
        yield from shot("04_AuthoredClose_Debug", "debug")
    note("verified crab %s at %s" % (animal.index, crab))


def run_disturb():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    G["cam"] = cams[0] if cams else world().spawn_actor(ue.CameraActor, V(0, 0, 200), ue.Rotator())
    mgr = manager()
    dist = disturbance()
    if dist:
        dist.set_editor_property("auto_start", False)
        dist.stop_pass()
        dist.set_actor_hidden_in_game(False)
        dist.set_actor_location(V(-3200, 1800, 80), False, True)
    cams = [a for a in actors(ue.CameraActor) if a.get_actor_label() == "Life_03_RockyShore"]
    if cams:
        G["cam"] = cams[0]
    pc.set_view_target_with_blend(G["cam"], 0)
    yield from wait(1.0)
    yield from shot("01_Before", "disturb")
    if dist:
        dist.start_pass()
    reacted = []
    sheltered = []
    for step in range(36):
        yield from wait(0.45)
        st = mgr.get_stats()
        note("t=%.1f retreat=%s shelter=%s" % (step * 0.45, st.retreating, st.sheltering))
        if st.retreating >= 2 and "02_Retreat" not in reacted:
            yield from shot("02_Retreat", "disturb")
            reacted.append("02_Retreat")
        if st.sheltering >= 2 and "03_Shelter" not in sheltered:
            yield from shot("03_Shelter", "disturb")
            sheltered.append("03_Shelter")
        if dist and not dist.is_moving() and step > 8:
            break
    yield from wait(5.0)
    yield from shot("04_After", "disturb")
    report = {
        "captured_retreat": bool(reacted),
        "captured_shelter": bool(sheltered),
        "stats": {
            "animals": mgr.get_stats().animals,
            "retreating": mgr.get_stats().retreating,
            "sheltering": mgr.get_stats().sheltering,
            "foraging": mgr.get_stats().foraging,
        },
    }
    (SAVED / "disturb_report.json").write_text(json.dumps(report, indent=1))
    note("disturb " + json.dumps(report))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE141 capture done")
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
    if TAG == "capturedebug":
        yield from run_debug()
    elif TAG == "disturb":
        yield from run_disturb()
    else:
        yield from run_authored()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
