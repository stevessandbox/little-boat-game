"""Diagnose outline flicker. Runtime CVars only. Does not save the map."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "CrabOutline"
TAG = os.environ.get("CRABOUTLINE_TAG", "diagnose")
MAP = "/Game/IslandStyle/Prototype14_4/L_WildlifeLab"
notes = []
G = {}
FRAMES = 8


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("CRABOUTLINE " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def cvars():
    names = [
        "r.CustomDepth", "r.CustomDepthTemporalAAJitter", "r.AntiAliasingMethod",
        "r.ScreenPercentage", "crab.Outline.Mode", "crab.Outline.Thickness",
        "crab.Outline.DepthBias", "crab.Outline.Debug", "crab.Outline.StabilizeCustomDepth",
    ]
    out = {}
    for name in names:
        try:
            out[name] = ue.SystemLibrary.get_console_variable_float_value(name)
        except Exception as exc:
            out[name] = str(exc)
    return out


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
    G["base_loc"] = src.get_actor_location()
    G["base_rot"] = src.get_actor_rotation()
    G["base_fov"] = src.camera_component.field_of_view


def shot(name, folder):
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
    cmd("crab.Outline.Thickness 1.5")
    cmd("crab.Outline.DepthBias 8")
    cmd("crab.Outline.Debug 0")
    cmd("crab.Outline.Mode 1")
    yield from wait(3.0)
    note("setup " + json.dumps(cvars()))


def orbit(step, total, radius=18.0):
    yaw = 10.0 * math.sin(2.0 * math.pi * step / max(total, 1))
    loc = G["base_loc"]
    rot = G["base_rot"]
    rad = math.radians(rot.yaw + yaw)
    eye = ue.Vector(loc.x + math.cos(rad) * radius - math.cos(math.radians(rot.yaw)) * radius,
                    loc.y + math.sin(rad) * radius - math.sin(math.radians(rot.yaw)) * radius,
                    loc.z)
    new_rot = ue.Rotator(roll=rot.roll, pitch=rot.pitch, yaw=rot.yaw + yaw)
    G["cam"].set_actor_location_and_rotation(eye, new_rot, False, True)
    G["cam"].camera_component.set_field_of_view(G["base_fov"])


def capture_sequence(name, paused, moving, debug=0, jitter=None):
    freeze_scene(paused)
    cmd("crab.Outline.Debug %d" % debug)
    if jitter is None:
        cmd("crab.Outline.StabilizeCustomDepth 1")
    else:
        cmd("crab.Outline.StabilizeCustomDepth 0")
        cmd("r.CustomDepthTemporalAAJitter %d" % jitter)
    yield from wait(0.8)
    use_camera_actor(camera_by_label("Life_05_CloseCrab"))
    yield from wait(0.5)
    for frame in range(FRAMES):
        if moving:
            orbit(frame, FRAMES)
        else:
            use_camera_actor(camera_by_label("Life_05_CloseCrab"))
        yield from wait(0.12)
        yield from shot("%s_f%02d" % (name, frame), "diagnose/" + name)
        note("frame %s %d" % (name, frame))


def run_diagnose():
    yield from setup()
    report = dict(cvars=cvars(), sequences=[])
    cases = [
        ("still_paused", True, False, 0, None),
        ("still_walking", False, False, 0, None),
        ("move_paused", True, True, 0, None),
        ("move_walking", False, True, 0, None),
        ("still_paused_stencil", True, False, 1, None),
        ("move_paused_stencil", True, True, 1, None),
        ("still_paused_forcejitter", True, False, 0, 1),
        ("move_paused_forcejitter", True, True, 0, 1),
        ("still_paused_vis", True, False, 2, None),
        ("move_paused_vis", True, True, 2, None),
    ]
    for name, paused, moving, debug, jitter in cases:
        yield from capture_sequence(name, paused, moving, debug, jitter)
        report["sequences"].append(dict(name=name, paused=paused, moving=moving, debug=debug, jitter=jitter))
    cmd("crab.Outline.Debug 0")
    cmd("crab.Outline.StabilizeCustomDepth 1")
    cmd("crab.Outline.Mode 0")
    cmd("r.CustomDepthTemporalAAJitter 1")
    freeze_scene(False)
    (SAVED / "diagnose_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("diagnose done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("CRABOUTLINE diagnose done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 1200:
            raise TimeoutError("flicker diagnose timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), run_diagnose()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
