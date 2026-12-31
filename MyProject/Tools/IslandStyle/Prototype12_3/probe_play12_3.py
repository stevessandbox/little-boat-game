"""Check whether the Prototype 12.3 viewer widget is visible in Play."""
import json
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_3"
MAP = "/Game/IslandStyle/Prototype12_3/L_WaterLookViewer"
G = {}
notes = []


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def note(s):
    notes.append(str(s))
    ue.log("UW123 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def find_widget():
    found = []
    for obj in ue.ObjectIterator(ue.UserWidget):
        if obj and obj.get_class().get_name() == "WBP_WaterLookViewer_C" and "Default__" not in obj.get_name():
            found.append(obj)
    return found


def probe():
    yield from wait(8)
    widgets = find_widget()
    note("widgets=" + str(len(widgets)))
    info = []
    for ui in widgets:
        row = {"name": ui.get_name(), "in_viewport": bool(ui.is_in_viewport()), "visible": bool(ui.is_visible())}
        try:
            geo = ui.get_cached_geometry()
            row["geo"] = str(geo)
        except Exception as exc:
            row["geo"] = str(exc)
        try:
            row["root"] = str(ui.get_root_widget())
        except Exception as exc:
            row["root"] = str(exc)
        info.append(row)
        note(json.dumps(row))
    folder = SAVED / "captures" / "probe_play"
    folder.mkdir(parents=True, exist_ok=True)
    for p in folder.glob("*.png"):
        p.unlink()
    ue.SystemLibrary.execute_console_command(world(), "shot showui filename=" + (folder / "ui_showui").as_posix())
    yield from wait(1.8)
    shots = sorted(folder.glob("*.png"))
    note("shots=" + str([p.name + ":" + str(p.stat().st_size) for p in shots]))
    (SAVED / "probe_play.json").write_text(json.dumps({"widgets": info, "shots": [p.name for p in shots]}, indent=1))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "probe_play.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.SystemLibrary.execute_console_command(world(), "quit")


def tick(dt):
    try:
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["run"] = probe()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
