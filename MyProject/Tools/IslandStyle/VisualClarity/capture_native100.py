"""Capture project-default native 100% stills. Does not change CVars or save the map."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "VisualClarity" / "Native100"
TAG = os.environ.get("NATIVE100_TAG", "capture")
MAP = "/Game/IslandStyle/Prototype14_4/L_WildlifeLab"
notes = []
G = {}
VIEWS = [
    "Life_05_CloseCrab",
    "Life_01_BeachApproach",
    "Life_03_RockyShore",
    "Life_07_SailingBeach",
    "Look_08_SailingReef",
    "Look_10_GrassSand",
    "Life_04_UnderCoral",
    "Silhouette",
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("NATIVE100 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def cvars():
    names = [
        "r.AntiAliasingMethod", "r.ScreenPercentage", "r.MaxAnisotropy",
        "r.Tonemapper.Sharpen", "sg.AntiAliasingQuality", "sg.ResolutionQuality",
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


def use_camera(label):
    src = camera_by_label(label)
    G["cam"].set_actor_transform(src.get_actor_transform(), False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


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
    if paused:
        cmd("r.Water.OverrideWavesTime 8.0")
    else:
        cmd("r.Water.OverrideWavesTime -1")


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
    cmd("r.Streaming.FullyLoadUsedTextures 1")
    yield from wait(3.5)
    note("setup " + json.dumps(cvars()))


def run_capture():
    yield from setup()
    freeze_scene(True)
    yield from wait(1.2)
    report = dict(cvars=cvars(), shots=[])
    for view in VIEWS:
        use_camera(view)
        yield from wait(0.9)
        yield from shot("Project_" + view, "stills")
        report["shots"].append(view)
        note("still " + view)
    freeze_scene(False)
    yield from wait(0.8)
    for view in ("Life_05_CloseCrab", "Life_01_BeachApproach", "Look_08_SailingReef"):
        use_camera(view)
        yield from wait(0.8)
        for frame in range(3):
            yield from shot("Project_%s_f%d" % (view, frame), "motion")
            yield from wait(0.35)
            note("motion " + view + " " + str(frame))
    freeze_scene(False)
    (SAVED / "capture_report.json").write_text(json.dumps(report, indent=1))
    note("capture done")


def sample_costs(mgr, count=48):
    samples = []
    for _ in range(count):
        yield from wait(0.05)
        samples.append(ue.LandWildlifeManager.get_frame_costs())
    return dict(
        cvars=cvars(),
        game=round(sum(s.x for s in samples) / len(samples), 3),
        render=round(sum(s.y for s in samples) / len(samples), 3),
        gpu=round(sum(s.z for s in samples) / len(samples), 3),
        animals=mgr.get_stats().animals,
        samples=len(samples),
    )


def run_perf():
    yield from setup()
    freeze_scene(False)
    src = camera_by_label("Life_07_SailingBeach")
    G["cam"].set_actor_transform(src.get_actor_transform(), False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)
    cmd("r.DumpRenderTargetPoolMemory")
    yield from wait(3.0)
    mgr = actors(ue.LandWildlifeManager)[0]
    project = yield from sample_costs(mgr)
    note("perf Project100 " + json.dumps(project))
    cmd("r.ScreenPercentage 0")
    yield from wait(2.0)
    automatic = yield from sample_costs(mgr)
    note("perf AutomaticSP " + json.dumps(automatic))
    cmd("r.ScreenPercentage 100")
    yield from wait(1.0)
    restored = cvars()
    rows = dict(Project100=project, AutomaticSP=automatic, restored=restored)
    (SAVED / "perf.json").write_text(json.dumps(rows, indent=1))
    note("perf done " + json.dumps(rows))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 600:
            raise TimeoutError("native100 timed out")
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
