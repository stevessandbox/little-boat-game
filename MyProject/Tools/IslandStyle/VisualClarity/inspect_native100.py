"""Runtime check of native 100% TSR. Does not save the map or change CVars."""
import json
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "VisualClarity" / "Native100"
MAP = "/Game/IslandStyle/Prototype14_4/L_WildlifeLab"
G = {}
notes = []
CVARS = [
    "r.AntiAliasingMethod", "r.ScreenPercentage", "r.ScreenPercentage.Default",
    "r.ScreenPercentage.Default.Desktop.Mode", "sg.ResolutionQuality", "sg.AntiAliasingQuality",
    "r.TSR.History.ScreenPercentage", "r.TSR.History.UpdateQuality", "r.TemporalAA.Quality",
    "r.MaxAnisotropy", "r.Tonemapper.Sharpen", "r.MotionBlurQuality", "r.DefaultFeature.MotionBlur",
    "r.DepthOfFieldQuality", "r.DefaultFeature.DepthOfField", "r.DynamicRes.OperationMode",
    "r.Editor.Viewport.OverridePIEScreenPercentage", "r.Editor.Viewport.ScreenPercentage",
    "r.Editor.Viewport.ScreenPercentageMode.RealTime", "sg.TextureQuality", "sg.PostProcessQuality",
    "r.Streaming.PoolSize", "r.Streaming.MipBias", "r.BloomQuality", "r.DefaultFeature.Bloom",
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def note(s):
    notes.append(str(s))
    ue.log("NATIVE100 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def cvar(name):
    try:
        return ue.SystemLibrary.get_console_variable_float_value(name)
    except Exception:
        try:
            return ue.SystemLibrary.get_console_variable_int_value(name)
        except Exception as exc:
            return str(exc)


def inspect():
    yield from wait(3.0)
    w = world()
    cmd = lambda c: ue.SystemLibrary.execute_console_command(w, c)
    report = dict(map=MAP, cvars={name: cvar(name) for name in CVARS})
    try:
        size = ue.WidgetLayoutLibrary.get_viewport_size(w)
        report["viewport"] = [size.x, size.y]
    except Exception as exc:
        report["viewport"] = str(exc)
    volumes = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(w, ue.PostProcessVolume):
        settings = actor.get_editor_property("settings")
        volumes.append(dict(
            label=actor.get_actor_label(),
            motion_blur_override=bool(settings.get_editor_property("override_motion_blur_amount")),
            motion_blur_amount=float(settings.get_editor_property("motion_blur_amount")),
            dof_focal=float(settings.get_editor_property("depth_of_field_focal_distance")),
            sharpen=float(settings.get_editor_property("sharpen")),
        ))
    report["post_process_volumes"] = volumes
    cmd("r.ScreenPercentage")
    cmd("r.AntiAliasingMethod")
    cmd("r.DumpRenderTargetPoolMemory")
    cmd("stat engine")
    yield from wait(0.8)
    folder = SAVED / "captures"
    folder.mkdir(parents=True, exist_ok=True)
    highres = folder / "stat_engine_highres.png"
    viewport = folder / "stat_engine.png"
    for path in (highres, viewport):
        if path.exists():
            path.unlink()
    cmd("HighResShot 1600x900 filename=" + highres.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.6)
    while not (highres.exists() and highres.stat().st_size > 1000):
        if time.monotonic() > end:
            break
        yield
    cmd("Shot filename=" + viewport.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.6)
    while not (viewport.exists() and viewport.stat().st_size > 1000):
        if time.monotonic() > end:
            break
        yield
    shots = []
    for candidate in list(folder.glob("*.png")) + list((Path(ue.Paths.project_saved_dir()) / "Screenshots").rglob("*.png")):
        shots.append(str(candidate))
    report["stat_shot"] = dict(highres=highres.exists(), viewport=viewport.exists(), found=shots)
    cmd("stat none")
    (SAVED / "inspect_game.json").write_text(json.dumps(report, indent=1, default=str))
    note("inspect " + json.dumps(dict(cvars=report["cvars"], viewport=report["viewport"], volumes=volumes)))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "inspect_game.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.SystemLibrary.execute_console_command(world(), "quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 180:
            raise TimeoutError("inspect timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


SAVED.mkdir(parents=True, exist_ok=True)
G["t0"], G["run"] = time.monotonic(), inspect()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
