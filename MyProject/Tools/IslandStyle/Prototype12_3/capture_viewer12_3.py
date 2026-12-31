"""Capture Prototype 12.3 water and coral comparisons through the viewer widget."""
import json
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_3"
TAG = os.environ.get("UW123_TAG", "capture")
ONLY = [s for s in os.environ.get("UW123_ONLY", "").split(",") if s]
MAP = "/Game/IslandStyle/Prototype12_3/L_WaterLookViewer"
VIEWS = json.loads((SAVED / "views.json").read_text())
LOOKS = ("ClearRead", "NearBalanced", "LayerAlt")
PALETTES = ("Original", "Refined", "Organic")
CAM_KEYS = {
    "01_SailingReef": "SailingReef",
    "02_SailingShallow": "SailingShallow",
    "05_NearSurface": "NearSurface",
    "07_Overhead": "Overhead",
}
notes = []
G = {}


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("UW123 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def widget():
    found = []
    for obj in ue.ObjectIterator(ue.UserWidget):
        if obj and obj.get_class().get_name() == "WBP_WaterLookViewer_C" and obj.get_world() == world():
            found.append(obj)
    if not found:
        raise RuntimeError("viewer widget missing")
    return found[0]


def wanted(name):
    return not ONLY or name in ONLY or any(name.startswith(o + "_") or o in name for o in ONLY)


def shot(name):
    path = SAVED / "captures" / TAG / (name + ".png")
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


def shot_ui(name):
    folder = SAVED / "captures" / TAG
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(name + "*.png"):
        old.unlink()
    cmd("shot showui filename=" + (folder / name).as_posix())
    end = time.monotonic() + 20
    yield from wait(0.8)
    while not list(folder.glob(name + "*.png")):
        if time.monotonic() > end:
            raise RuntimeError("no ui screenshot " + name)
        yield


def capture_views(prefix):
    ui = G["ui"]
    for v in VIEWS:
        key = CAM_KEYS.get(v["name"])
        if not key:
            continue
        name = prefix + v["name"]
        if not wanted(name) and not wanted(prefix.rstrip("_")):
            continue
        ui.apply_camera(key)
        yield from wait(1.6)
        yield from shot(name)


def capture():
    ui = G["ui"]
    for look in LOOKS:
        if not wanted(look) and not any(wanted(look + "_" + p) for p in PALETTES):
            if ONLY and not any(look in o or o in PALETTES for o in ONLY):
                continue
        ui.apply_water(look)
        for pal in PALETTES:
            spec = f"{look}_{pal}"
            if ONLY and not wanted(spec) and look not in ONLY and pal not in ONLY:
                continue
            ui.apply_coral(pal)
            yield from wait(0.8)
            note(f"capture {spec}")
            yield from capture_views(spec + "_")
    ui.apply_water("NearBalanced")
    ui.apply_coral("Organic")
    ui.apply_camera("SailingReef")
    yield from wait(0.6)
    yield from shot_ui("ui_NearBalanced_Organic_SailingReef")
    ui.apply_water("ClearRead")
    ui.apply_coral("Original")
    ui.apply_camera("SailingReef")
    yield from wait(0.4)
    yield from shot_ui("ui_ClearRead_Original_SailingReef")


def main():
    yield from wait(10)
    cmd("r.LandscapeLOD0DistributionScale 3")
    cmd("r.StaticMeshLODDistanceScale 0.35")
    cmd("r.Water.FreezeWaves 0")
    G["ui"] = widget()
    note("widget=" + G["ui"].get_name())
    life = actors(ue.AquaticLifeManager)
    if life:
        note(str(life[0].get_stats()))
    yield from capture()


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / f"{TAG}.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("UW123 capture done")
    cmd("quit")


def tick(dt):
    G["dt"] = dt
    try:
        if time.monotonic() - G["t0"] > 2400:
            raise TimeoutError("capture timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
