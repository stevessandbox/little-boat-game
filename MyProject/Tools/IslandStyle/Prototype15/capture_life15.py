"""Compare Prototype 14.4 and Prototype 15 crabs. Runtime only. Does not save maps."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype15"
TAG = os.environ.get("LIFE15_TAG", "capture")
MAP = os.environ.get("LIFE15_MAP", "/Game/IslandStyle/Prototype15/L_WildlifeLab")
LABEL = os.environ.get("LIFE15_LABEL", "new")
notes = []
G = {}
VIEWS = [
    ("Close", "Life_05_CloseCrab"),
    ("Mid", "Life_03_RockyShore"),
    ("Far", "Life_07_SailingBeach"),
    ("Shelter", "Life_06_Shelter"),
    ("Shore", "Life_01_BeachApproach"),
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("LIFE15 " + str(s))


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


def pull_back(src, distance=140.0):
    loc = src.get_actor_location()
    rot = src.get_actor_rotation()
    yaw = math.radians(rot.yaw)
    pitch = math.radians(rot.pitch)
    forward = ue.Vector(math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch))
    eye = loc - forward * distance
    G["cam"].set_actor_location_and_rotation(eye, rot, False, True)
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
    cmd("r.Water.OverrideWavesTime 8.0" if paused else "r.Water.OverrideWavesTime -1")


def manager():
    found = actors(ue.LandWildlifeManager)
    if not found:
        raise RuntimeError("missing LandWildlifeManager")
    return found[0]


def animal_rows(mgr):
    rows = []
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        rows.append(dict(i=i, x=round(a.location.x, 1), y=round(a.location.y, 1), z=round(a.location.z, 1),
                         size=round(float(getattr(a, "size", 0.0) or 0.0), 2)))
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
    cmd("r.Streaming.FullyLoadUsedTextures 1")
    yield from wait(3.0)
    note("setup " + LABEL)


def run_capture():
    yield from setup()
    freeze_scene(True)
    yield from wait(1.2)
    mgr = manager()
    report = dict(label=LABEL, map=MAP, animals=mgr.get_animal_count(), rows=animal_rows(mgr), shots=[])
    for name, label in VIEWS:
        use_camera_actor(camera_by_label(label))
        yield from wait(0.8)
        shot_name = "%s_%s" % (LABEL, name)
        yield from shot(shot_name, "compare")
        report["shots"].append(shot_name)
        note("still " + shot_name)
    pull_back(camera_by_label("Life_05_CloseCrab"), 150.0)
    yield from wait(0.8)
    shot_name = "%s_CloseWide" % LABEL
    yield from shot(shot_name, "compare")
    report["shots"].append(shot_name)
    note("still " + shot_name)
    freeze_scene(False)
    (SAVED / ("capture_%s.json" % LABEL)).write_text(json.dumps(report, indent=1), encoding="utf-8")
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
        prints=int(mgr.get_editor_property("max_footprints") and 0),
    )


def run_perf():
    yield from setup()
    freeze_scene(False)
    use_camera_actor(camera_by_label("Life_07_SailingBeach"))
    yield from wait(3.0)
    row = yield from sample_costs()
    try:
        row["prints"] = int(manager().get_footprint_count())
    except Exception:
        pass
    (SAVED / ("perf_%s.json" % LABEL)).write_text(json.dumps(row, indent=1), encoding="utf-8")
    note("perf " + json.dumps(row))
    note("perf done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE15 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 600:
            raise TimeoutError("prototype 15 capture timed out")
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
