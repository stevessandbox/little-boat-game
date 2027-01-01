"""Prototype 16 refinement stills. Runtime only. Does not save maps."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

MAP = "/Game/IslandStyle/Prototype16/L_WildlifeLab"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype16"
MODE = os.environ.get("LIFE16_REFINE", "proposed")
SCALE = os.environ.get("LIFE16_SCALE", "")
notes = []
G = {}
VIEWS = [
    ("Close", "Life_05_CloseCrab"),
    ("Mid", "Life_03_RockyShore"),
    ("Far", "Life_07_SailingBeach"),
    ("Shelter", "Life_06_Shelter"),
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("LIFE16 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def camera_by_label(label):
    for actor in actors(ue.CameraActor):
        if actor.get_actor_label() == label:
            return actor
    raise RuntimeError("missing camera " + label)


def use_camera_actor(src):
    G["cam"].set_actor_transform(src.get_actor_transform(), False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def pull_back(src, distance=150.0):
    loc = src.get_actor_location()
    rot = src.get_actor_rotation()
    yaw = math.radians(rot.yaw)
    pitch = math.radians(rot.pitch)
    forward = ue.Vector(math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch))
    G["cam"].set_actor_location_and_rotation(loc - forward * distance, rot, False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(folder, name):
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


def freeze(paused):
    manager().set_paused(paused)
    cmd("r.Water.OverrideWavesTime 8.0" if paused else "r.Water.OverrideWavesTime -1")


def setup():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    G["cam"] = cams[0]
    pc.set_view_target_with_blend(G["cam"], 0)
    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_editor_property("auto_start", False)
        dist[0].stop_pass()
        dist[0].set_actor_hidden_in_game(True)
    cmd("r.SetRes 1600x900")
    cmd("r.Streaming.FullyLoadUsedTextures 1")
    if SCALE:
        cmd("crab.Cutout.PresentScale " + SCALE)
        note("scale " + SCALE)
    yield from wait(3.0)


def run_size():
    yield from setup()
    freeze(True)
    yield from wait(1.0)
    tag = "s" + (SCALE or "default").replace(".", "p")
    for name, label in (("Close", "Life_05_CloseCrab"), ("Mid", "Life_03_RockyShore"), ("Far", "Life_07_SailingBeach")):
        use_camera_actor(camera_by_label(label))
        yield from wait(0.8)
        yield from shot("size", tag + "_" + name)
        note("size " + tag + " " + name)
    pull_back(camera_by_label("Life_05_CloseCrab"), 150.0)
    yield from wait(0.8)
    yield from shot("size", tag + "_CloseWide")
    note("size " + tag + " CloseWide")
    freeze(False)


def run_proposed():
    yield from setup()
    freeze(True)
    yield from wait(1.0)
    for name, label in VIEWS:
        use_camera_actor(camera_by_label(label))
        yield from wait(0.8)
        yield from shot("refine", "still_" + name)
        note("still " + name)
    pull_back(camera_by_label("Life_05_CloseCrab"), 150.0)
    yield from wait(0.8)
    yield from shot("refine", "still_CloseWide")
    note("still CloseWide")

    freeze(False)
    use_camera_actor(camera_by_label("Life_05_CloseCrab"))
    pull_back(camera_by_label("Life_05_CloseCrab"), 150.0)
    yield from wait(1.2)
    for index in range(4):
        yield from wait(0.55)
        yield from shot("refine", "walk_%d" % index)
        note("walk %d" % index)

    freeze(True)
    yield from wait(0.6)
    animal = manager().get_animal(0)
    target = animal.location
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    for yaw_deg in (0, 90, 180, 270):
        yaw = math.radians(yaw_deg)
        eye = ue.Vector(target.x + math.cos(yaw) * 220.0, target.y + math.sin(yaw) * 220.0, target.z + 90.0)
        dx, dy, dz = target.x - eye.x, target.y - eye.y, (target.z + 18.0) - eye.z
        look = ue.Rotator(0.0, 0.0, 0.0)
        look.yaw = math.degrees(math.atan2(dy, dx))
        look.pitch = math.degrees(math.atan2(dz, math.sqrt(dx * dx + dy * dy)))
        G["cam"].set_actor_location_and_rotation(eye, look, False, True)
        G["cam"].camera_component.set_field_of_view(50.0)
        pc.set_view_target_with_blend(G["cam"], 0)
        yield from wait(0.7)
        yield from shot("refine", "orbit_%d" % yaw_deg)
        note("orbit %d" % yaw_deg)
    freeze(False)
    note("refine done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / ("refine_%s.txt" % MODE)).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE16 refine done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 360:
            raise TimeoutError("refine capture timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), run_size() if MODE == "size" else run_proposed()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
