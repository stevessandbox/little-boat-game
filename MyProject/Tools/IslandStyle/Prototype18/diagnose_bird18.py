"""Record Prototype 18 bake, contact and state samples. Runtime only."""
import json
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype18"
MAP = "/Game/IslandStyle/Prototype18/L_WildlifeLab"
notes = []
G = {}


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("LIFE18 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "diagnose.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.SystemLibrary.execute_console_command(world(), "quit")


def run():
    yield from wait(3.0)
    mgrs = actors(ue.ShoreBirdManager)
    if not mgrs:
        raise RuntimeError("missing ShoreBirdManager")
    mgr = mgrs[0]
    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_editor_property("auto_start", False)
        dist[0].stop_pass()
    st = mgr.get_stats()
    perches = []
    for i in range(mgr.get_perch_count()):
        p = mgr.get_perch(i)
        perches.append(dict(i=i, label=str(p.label), x=p.location.x, y=p.location.y, z=p.location.z, score=p.score))
    samples = []
    t0 = time.monotonic()
    while time.monotonic() - t0 < 8.0:
        rows = []
        for i in range(mgr.get_bird_count()):
            b = mgr.get_bird(i)
            ground = mgr.get_ground_height(b.location)
            perch_z = None
            if b.perch >= 0:
                perch_z = mgr.get_perch(b.perch).location.z
            rows.append(dict(
                i=i, state=str(b.state), z=b.location.z, ground=ground,
                perch=b.perch, perch_z=perch_z, airborne=bool(b.airborne),
                walkable=bool(mgr.is_walkable(b.location)),
            ))
        samples.append(dict(t=round(time.monotonic() - t0, 2), rows=rows, stats=str(mgr.get_stats())))
        yield from wait(0.4)
    if dist:
        dist[0].start_pass()
    react = []
    t1 = time.monotonic()
    while time.monotonic() - t1 < 10.0:
        rows = [dict(i=i, state=str(mgr.get_bird(i).state), airborne=bool(mgr.get_bird(i).airborne)) for i in range(mgr.get_bird_count())]
        react.append(dict(t=round(time.monotonic() - t1, 2), rows=rows))
        yield from wait(0.25)
    report = dict(
        birds=mgr.get_bird_count(),
        perches=perches,
        walkable=st.walkable_cells,
        water=st.water_level,
        idle_samples=samples,
        disturbance=react,
        rigs=len([a for a in actors(ue.Actor) if "ShoreBirdRig" in a.get_class().get_name()]),
    )
    (SAVED / "diagnose_bird.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("diagnose " + json.dumps(dict(birds=report["birds"], perches=len(perches), walkable=report["walkable"], rigs=report["rigs"])))


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 180:
            raise TimeoutError("diagnose timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), run()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
