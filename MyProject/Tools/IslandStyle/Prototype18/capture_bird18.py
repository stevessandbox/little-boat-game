"""Review Prototype 18 shore birds. Runtime only. Does not save maps."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype18"
TAG = os.environ.get("LIFE18_TAG", "capture")
MAP = "/Game/IslandStyle/Prototype18/L_WildlifeLab"
notes = []
G = {}
VIEWS = [
    ("Close", "Bird_01_Close"),
    ("Mid", "Bird_02_Mid"),
    ("Far", "Bird_03_Far"),
    ("Rocky", "Life_03_RockyShore"),
    ("Beach", "Life_07_SailingBeach"),
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("LIFE18 " + str(s))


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


def look_at_bird(index=0, distance=140.0, height=36.0):
    mgr = bird_manager()
    bird = mgr.get_bird(index)
    loc = bird.location
    yaw = math.radians(bird.yaw + 140.0)
    cam_loc = ue.Vector(loc.x + math.cos(yaw) * distance, loc.y + math.sin(yaw) * distance, loc.z + height)
    G["cam"].set_actor_location(cam_loc, False, True)
    direction = loc + ue.Vector(0, 0, 10) - cam_loc
    G["cam"].set_actor_rotation(direction.rotator(), False)
    G["cam"].camera_component.set_field_of_view(48.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(name, folder):
    path = SAVED / "captures" / folder / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    cmd("HighResShot 1600x900 filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.5)
    while not (path.exists() and path.stat().st_size > 1000):
        if time.monotonic() > end:
            raise RuntimeError("no screenshot " + name)
        yield


def bird_manager():
    found = actors(ue.ShoreBirdManager)
    if not found:
        raise RuntimeError("missing ShoreBirdManager")
    return found[0]


def bird_rows(mgr):
    rows = []
    for i in range(mgr.get_bird_count()):
        b = mgr.get_bird(i)
        ground = mgr.get_ground_height(b.location)
        rows.append(dict(
            i=i, placement=str(b.placement), state=str(b.state),
            x=round(b.location.x, 1), y=round(b.location.y, 1), z=round(b.location.z, 1),
            ground=round(ground, 1), dz=round(b.location.z - ground, 1),
            yaw=round(b.yaw, 1), speed=round(b.speed, 1), perch=b.perch,
            airborne=bool(b.airborne), nerve=round(b.nerve, 3),
        ))
    return rows


def freeze_scene(paused):
    mgrs = actors(ue.LandWildlifeManager)
    if mgrs:
        mgrs[0].set_paused(paused)
    birds = actors(ue.ShoreBirdManager)
    if birds:
        birds[0].set_paused(paused)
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
    cmd("r.Streaming.FullyLoadUsedTextures 1")
    yield from wait(3.0)
    note("setup")


def run_capture():
    yield from setup()
    mgr = bird_manager()
    freeze_scene(False)
    yield from wait(2.4)
    report = dict(map=MAP, birds=mgr.get_bird_count(), stats=str(mgr.get_stats()), shots=[], samples=[])
    report["samples"].append(dict(t="idle", rows=bird_rows(mgr)))

    look_at_bird(0, 130.0, 32.0)
    yield from wait(0.6)
    yield from shot("p18_CloseFollow", "review")
    report["shots"].append("p18_CloseFollow")

    for name, label in VIEWS:
        try:
            use_camera_actor(camera_by_label(label))
        except RuntimeError:
            note("missing camera " + label)
            continue
        yield from wait(0.7)
        shot_name = "p18_" + name
        yield from shot(shot_name, "review")
        report["shots"].append(shot_name)
        note("still " + shot_name)

    # Let hopping and idle continue, then record a second close frame for ghosting.
    look_at_bird(0, 130.0, 32.0)
    yield from wait(0.35)
    yield from shot("p18_CloseFollow_b", "review")
    report["shots"].append("p18_CloseFollow_b")
    report["samples"].append(dict(t="after_idle", rows=bird_rows(mgr)))

    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_actor_hidden_in_game(False)
        dist[0].set_editor_property("auto_start", False)
        dist[0].start_pass()
        note("disturbance start")
    use_camera_actor(camera_by_label("Bird_02_Mid"))
    seen = set()
    t0 = time.monotonic()
    while time.monotonic() - t0 < 14.0:
        rows = bird_rows(mgr)
        states = tuple(r["state"] for r in rows)
        report["samples"].append(dict(t=round(time.monotonic() - t0, 2), rows=rows))
        for key, token in (("Alert", "alert"), ("Takeoff", "takeoff"), ("Fly", "fly"), ("Land", "land"), ("Settle", "settle"), ("Hop", "hop"), ("Perch", "perch")):
            if key not in seen and any(token in r["state"].lower() for r in rows):
                seen.add(key)
                yield from shot("p18_" + key, "sequence")
                report["shots"].append("p18_" + key)
                note("sequence " + key + " " + str(states))
        if {"Takeoff", "Fly", "Land", "Settle"} <= seen:
            break
        yield from wait(0.18)

    look_at_bird(0, 150.0, 40.0)
    yield from wait(0.4)
    yield from shot("p18_CloseAfter", "sequence")
    report["shots"].append("p18_CloseAfter")
    report["seen"] = sorted(seen)
    report["final"] = bird_rows(mgr)
    report["stats_final"] = str(mgr.get_stats())
    (SAVED / "capture_p18.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("capture done " + json.dumps(sorted(seen)))


def sample_costs(count=40):
    samples = []
    for _ in range(count):
        yield from wait(0.05)
        samples.append(ue.ShoreBirdManager.get_frame_costs())
    mgr = bird_manager()
    st = mgr.get_stats()
    return dict(
        game=round(sum(s.x for s in samples) / len(samples), 3),
        render=round(sum(s.y for s in samples) / len(samples), 3),
        gpu=round(sum(s.z for s in samples) / len(samples), 3),
        samples=len(samples),
        birds=mgr.get_bird_count(),
        simulation_ms=round(st.simulation_ms, 4),
        perches=st.perches,
        flights=st.flights,
    )


def run_perf():
    yield from setup()
    freeze_scene(False)
    rows = {}
    for label in ("Bird_03_Far", "Life_07_SailingBeach"):
        try:
            use_camera_actor(camera_by_label(label))
        except RuntimeError:
            note("missing camera " + label)
            continue
        yield from wait(3.0)
        row = yield from sample_costs()
        row["camera"] = label
        rows[label] = row
        note("perf " + json.dumps(row))
    (SAVED / "perf_p18.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    note("perf done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE18 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 700:
            raise TimeoutError("prototype 18 capture timed out")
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
