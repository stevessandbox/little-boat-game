"""Editor Play (PIE) check of native 100% TSR. Does not save the map."""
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
    "r.TSR.History.ScreenPercentage", "r.MaxAnisotropy", "r.Tonemapper.Sharpen",
    "r.DefaultFeature.DepthOfField", "r.DynamicRes.OperationMode",
    "r.Editor.Viewport.OverridePIEScreenPercentage", "r.Editor.Viewport.ScreenPercentage",
    "r.Editor.Viewport.ScreenPercentageMode.RealTime",
]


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


def game_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def inspect():
    SAVED.mkdir(parents=True, exist_ok=True)
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    les.load_level(MAP)
    yield from wait(2.0)
    les.editor_request_begin_play()
    note("requested PIE")
    end = time.monotonic() + 40
    world = None
    while time.monotonic() < end:
        world = game_world()
        if world:
            break
        yield
    if not world:
        raise RuntimeError("PIE world did not start")
    yield from wait(3.0)
    ue.SystemLibrary.execute_console_command(world, "r.ScreenPercentage")
    ue.SystemLibrary.execute_console_command(world, "r.AntiAliasingMethod")
    ue.SystemLibrary.execute_console_command(world, "r.DumpRenderTargetPoolMemory")
    yield from wait(0.4)
    report = dict(
        map=MAP,
        pie=True,
        world=str(world.get_name()),
        cvars={name: cvar(name) for name in CVARS},
    )
    try:
        size = ue.WidgetLayoutLibrary.get_viewport_size(world)
        report["viewport"] = [size.x, size.y]
    except Exception as exc:
        report["viewport"] = str(exc)
    volumes = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.PostProcessVolume):
        settings = actor.get_editor_property("settings")
        volumes.append(dict(
            label=actor.get_actor_label(),
            motion_blur_amount=float(settings.get_editor_property("motion_blur_amount")),
            dof_focal=float(settings.get_editor_property("depth_of_field_focal_distance")),
        ))
    report["post_process_volumes"] = volumes
    (SAVED / "inspect_pie.json").write_text(json.dumps(report, indent=1, default=str))
    note("pie " + json.dumps(dict(cvars=report["cvars"], viewport=report["viewport"], volumes=volumes)))
    les.editor_request_end_play()
    yield from wait(1.0)


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "inspect_pie.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    try:
        ue.SystemLibrary.quit_editor()
    except Exception:
        pass


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 180:
            raise TimeoutError("PIE inspect timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), inspect()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
