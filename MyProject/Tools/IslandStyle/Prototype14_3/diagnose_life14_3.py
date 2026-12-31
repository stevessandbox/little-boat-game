"""Runtime pairing and separation diagnosis. Does not save the map."""
import json
import math
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_3"
MAP = "/Game/IslandStyle/Prototype14_3/L_WildlifeLab"
G = {}
notes = []


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def note(s):
    notes.append(str(s))
    ue.log("LIFE143 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "diagnose.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.SystemLibrary.execute_console_command(world(), "quit")


def inspect():
    yield from wait(6.5)
    mgr = ue.GameplayStatics.get_all_actors_of_class(world(), ue.LandWildlifeManager)[0]
    st = mgr.get_stats()
    note("sep_probe " + json.dumps(dict(
        enable=bool(mgr.get_editor_property("enable_separation")),
        separation_ms=float(getattr(st, "separation_ms", -1.0)),
        sim_ms=float(st.simulation_ms),
        footprint_ms=float(getattr(st, "footprint_ms", -1.0)),
        walking=sum(1 for i in range(mgr.get_animal_count()) if mgr.get_animal(i).speed > 10),
    )))
    prints = []
    for c in mgr.get_components_by_class(ue.InstancedStaticMeshComponent):
        mesh = str(c.static_mesh)
        if "CrabPrint" not in mesh and "Print" not in mesh:
            continue
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            if t.scale3d.x < 0.05:
                continue
            prints.append((t.translation.x, t.translation.y, t.rotation.yaw if hasattr(t.rotation, "yaw") else 0.0))
    pair_gaps = []
    unpaired = 0
    used = set()
    for i, p in enumerate(prints):
        if i in used:
            continue
        best = None
        for j, q in enumerate(prints):
            if j <= i or j in used:
                continue
            d = math.hypot(p[0] - q[0], p[1] - q[1])
            if 10.0 <= d <= 28.0 and (best is None or d < best[0]):
                best = (d, j)
        if best:
            used.add(i)
            used.add(best[1])
            pair_gaps.append(round(best[0], 2))
        else:
            unpaired += 1
    animals = []
    min_d = 1e9
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        animals.append(dict(i=i, loc=[round(a.location.x, 1), round(a.location.y, 1)], speed=round(a.speed, 1), state=str(a.state)))
        for j in range(i + 1, mgr.get_animal_count()):
            b = mgr.get_animal(j)
            d = math.hypot(a.location.x - b.location.x, a.location.y - b.location.y)
            min_d = min(min_d, d)
    info = dict(
        prints=mgr.get_footprint_count(),
        live_instances=len(prints),
        paired_groups=len(pair_gaps),
        unpaired=unpaired,
        pair_gap_avg=round(sum(pair_gaps) / len(pair_gaps), 2) if pair_gaps else None,
        pair_gap_min=min(pair_gaps) if pair_gaps else None,
        pair_gap_max=max(pair_gaps) if pair_gaps else None,
        enable=bool(mgr.get_editor_property("enable_footprints")),
        separation=bool(mgr.get_editor_property("enable_separation")),
        pair_stamps=getattr(st, "pair_stamps", 0),
        pair_nudges=getattr(st, "pair_nudges", 0),
        pair_skips=getattr(st, "pair_skips", 0),
        min_distance=round(min_d, 2),
        animals=animals,
    )
    (SAVED / "diagnose.json").write_text(json.dumps(info, indent=1, default=str))
    note(json.dumps(info, default=str))


def tick(_dt):
    try:
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        note(traceback.format_exc())
        finish()


G["run"] = inspect()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
