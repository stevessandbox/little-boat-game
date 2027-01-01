"""Capture Prototype 17 polish: idle, start/stop, walk, turns, retreat. Runtime only."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
TAG = os.environ.get("LIFE17_TAG", "polish")
MAP = "/Game/IslandStyle/Prototype17/L_WildlifeLab"
notes = []
G = {}
VIEWS = [
    ("Close", "Life_05_CloseCrab", 0.0),
    ("CloseWide", "Life_05_CloseCrab", 150.0),
    ("Mid", "Life_03_RockyShore", 0.0),
    ("Far", "Life_07_SailingBeach", 0.0),
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("LIFE17 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def camera_by_label(label):
    for actor in actors(ue.CameraActor):
        if actor.get_actor_label() == label:
            return actor
    raise RuntimeError("missing camera " + label)


def use_view(label, pull=0.0):
    src = camera_by_label(label)
    loc = src.get_actor_location()
    rot = src.get_actor_rotation()
    if pull:
        yaw = math.radians(rot.yaw)
        pitch = math.radians(rot.pitch)
        forward = ue.Vector(math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch))
        loc = loc - forward * pull
    G["cam"].set_actor_location_and_rotation(loc, rot, False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(name, folder="polish"):
    path = SAVED / "captures" / folder / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    cmd("HighResShot 1600x900 filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.45)
    while not (path.exists() and path.stat().st_size > 1000):
        if time.monotonic() > end:
            raise RuntimeError("no screenshot " + name)
        yield


def freeze_scene(paused):
    mgrs = actors(ue.LandWildlifeManager)
    if mgrs:
        mgrs[0].set_paused(paused)
    for mgr in actors(ue.AquaticLifeManager):
        for key in ("paused", "b_paused"):
            try:
                mgr.set_editor_property(key, paused)
            except Exception:
                pass
    cmd("r.Water.OverrideWavesTime 8.0" if paused else "r.Water.OverrideWavesTime -1")


def manager():
    found = actors(ue.LandWildlifeManager)
    if not found:
        raise RuntimeError("missing LandWildlifeManager")
    return found[0]


def animal_snapshot():
    mgr = manager()
    rows = []
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        rows.append(
            dict(
                i=i,
                state=str(a.state),
                speed=round(a.speed, 2),
                yaw=round(a.yaw, 1),
                fear=round(a.fear, 2),
                shelter=bool(a.sheltering),
                x=round(a.location.x, 1),
                y=round(a.location.y, 1),
            )
        )
    return rows


def setup():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    if not cams:
        raise RuntimeError("no cameras")
    G["cam"] = cams[0]
    pc.set_view_target_with_blend(G["cam"], 0)
    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_editor_property("auto_start", False)
        dist[0].stop_pass()
        dist[0].set_actor_hidden_in_game(True)
    cmd("r.SetRes 1600x900")
    cmd("r.ScreenPercentage 100")
    cmd("r.AntiAliasingMethod 4")
    cmd("r.Streaming.FullyLoadUsedTextures 1")
    yield from wait(3.0)
    note("setup polish")


def capture_views(prefix, frames=1, gap=0.12):
    for name, label, pull in VIEWS:
        use_view(label, pull)
        yield from wait(0.55)
        if frames <= 1:
            yield from shot("%s_%s" % (prefix, name))
        else:
            for frame in range(frames):
                yield from wait(gap)
                yield from shot("%s_%s_f%02d" % (prefix, name, frame))
        note(prefix + " " + name)


def wait_until(pred, timeout, label):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred():
            note("ready " + label)
            return True
        yield
    note("timeout " + label)
    return False


def any_animal(pred):
    return any(pred(row) for row in animal_snapshot())


def run_capture():
    yield from setup()
    report = {"idle": [], "walk": [], "startstop": [], "turns": [], "retreat": []}

    yield from wait_until(lambda: any_animal(lambda r: r["speed"] < 2.0 and "PAUSE" in r["state"]), 12.0, "idle")
    freeze_scene(True)
    yield from wait(0.8)
    yield from capture_views("idle")
    report["idle"] = animal_snapshot()

    freeze_scene(False)
    yield from wait_until(lambda: any_animal(lambda r: 4.0 < r["speed"] < 28.0), 10.0, "start")
    yield from capture_views("start", frames=4, gap=0.10)
    yield from wait_until(lambda: any_animal(lambda r: r["speed"] > 20.0), 8.0, "walk")
    yield from capture_views("walk", frames=4, gap=0.10)
    report["walk"] = animal_snapshot()

    yield from wait_until(lambda: any_animal(lambda r: 0.5 < r["speed"] < 10.0), 12.0, "stop")
    yield from capture_views("stop", frames=4, gap=0.10)
    report["startstop"] = animal_snapshot()

    prev = {row["i"]: row["yaw"] for row in animal_snapshot()}
    yield from wait(0.35)
    now = animal_snapshot()
    gradual = False
    for row in now:
        delta = abs((row["yaw"] - prev.get(row["i"], row["yaw"]) + 180.0) % 360.0 - 180.0)
        if 8.0 <= delta <= 28.0:
            gradual = True
    note("turn sample gradual=%s" % gradual)
    yield from capture_views("turn", frames=5, gap=0.10)
    report["turns"] = now

    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_actor_hidden_in_game(False)
        dist[0].start_pass()
        note("disturbance start")
    yield from wait_until(
        lambda: any_animal(lambda r: r["fear"] > 0.2 or "Retreat" in r["state"] or r["shelter"]),
        12.0,
        "retreat",
    )
    use_view("Life_06_Shelter", 0.0)
    yield from wait(0.35)
    for frame in range(5):
        yield from wait(0.12)
        yield from shot("retreat_Shelter_f%02d" % frame)
    prev = {row["i"]: row["yaw"] for row in animal_snapshot()}
    yield from wait(0.20)
    now = animal_snapshot()
    abrupt = False
    for row in now:
        delta = abs((row["yaw"] - prev.get(row["i"], row["yaw"]) + 180.0) % 360.0 - 180.0)
        if delta >= 20.0:
            abrupt = True
    note("abrupt sample=%s" % abrupt)
    yield from capture_views("abrupt", frames=5, gap=0.08)
    yield from wait_until(lambda: any_animal(lambda r: r["shelter"] or "SHELTER" in r["state"]), 10.0, "shelter")
    use_view("Life_06_Shelter", 0.0)
    yield from wait(0.35)
    for frame in range(3):
        yield from wait(0.12)
        yield from shot("shelter_Shelter_f%02d" % frame)
    yield from capture_views("retreat", frames=3, gap=0.12)
    report["retreat"] = animal_snapshot()

    freeze_scene(False)
    (SAVED / "polish_capture.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("capture done")


def sample_costs(count=40):
    samples = []
    for _ in range(count):
        yield from wait(0.05)
        samples.append(ue.LandWildlifeManager.get_frame_costs())
    mgr = manager()
    return dict(
        game=round(sum(s.x for s in samples) / len(samples), 3),
        render=round(sum(s.y for s in samples) / len(samples), 3),
        gpu=round(sum(s.z for s in samples) / len(samples), 3),
        samples=len(samples),
        animals=mgr.get_animal_count(),
    )


def run_perf():
    yield from setup()
    freeze_scene(False)
    use_view("Life_07_SailingBeach", 0.0)
    yield from wait(3.0)
    row = yield from sample_costs()
    (SAVED / "perf_polish.json").write_text(json.dumps(row, indent=1), encoding="utf-8")
    note("perf " + json.dumps(row))
    note("perf done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 900:
            raise TimeoutError("polish capture timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


def main():
    if TAG == "perf":
        yield from run_perf()
    else:
        yield from run_capture()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
