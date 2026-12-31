"""Capture Prototype 12 water looks. Nothing is saved to the map."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12"
TAG = os.environ.get("UW12_TAG", "capture")
ONLY = [s for s in os.environ.get("UW12_ONLY", "").split(",") if s]
MAP = "/Game/IslandStyle/Prototype12/L_ShelteredIsle_ReefLook"
WATER = "/Game/IslandStyle/Prototype12/Water"
VIEWS = json.loads((SAVED / "views.json").read_text())
LOOKS = ["Original", "AbsorbR40", "AbsorbR4", "AbsorbR22", "AbsorbR28", "AbsorbR32", "AbsorbR34", "AbsorbR34Blue", "AbsorbR34Cyan", "ScatterSoft", "AbsorbR28Scatter", "ReflectSoft", "ClearShallow", "Readable", "Atmosphere"]
V = ue.Vector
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
    ue.log("UW12 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def aim(e, t, fov=60):
    d = t - e
    rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), yaw=math.degrees(math.atan2(d.y, d.x)))
    G["cam"].set_actor_location_and_rotation(e, rot, False, True)
    G["cam"].camera_component.set_field_of_view(fov)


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


def wanted(name):
    return not ONLY or name in ONLY or any(name.startswith(o + "_") for o in ONLY)


def apply(look, underwater="Original"):
    ocean = ue.load_asset(f"{WATER}/MI_Water_Ocean_{look}.MI_Water_Ocean_{look}")
    lod = ue.load_asset(f"{WATER}/MI_Water_Ocean_LOD_{look}.MI_Water_Ocean_LOD_{look}")
    far = ue.load_asset(f"{WATER}/MI_Water_FarMesh_{look}.MI_Water_FarMesh_{look}")
    under = ue.load_asset(f"{WATER}/MI_Underwater_{underwater}.MI_Underwater_{underwater}")
    w = G["body"].get_water_body_component()
    w.set_water_material(ocean)
    w.set_water_static_mesh_material(lod)
    w.set_underwater_post_process_material(under)
    G["zone"].set_far_mesh_material(far)
    note(f"applied {look} / {underwater} -> {w.get_water_material().get_path_name()}")


def capture_views(prefix):
    m = G.get("m")
    if m:
        m.rebuild(1.0)
        m.advance(6.0)
        m.set_paused(True)
    for v in VIEWS:
        name = prefix + v["name"]
        if not wanted(name) and not wanted(prefix.rstrip("_")):
            continue
        aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
        yield from wait(2.4)
        yield from shot(name)
    if m:
        m.set_paused(False)


def measure(sec=2.4):
    yield from wait(1.2)
    ft, gpu = [], []
    end = time.monotonic() + sec
    while time.monotonic() < end:
        ft.append(G["dt"] * 1000)
        c = ue.AquaticLifeManager.get_frame_costs()
        gpu.append(c.z)
        yield
    mid = lambda a: round(sorted(a)[len(a) // 2], 3)
    return dict(frame=mid(ft), gpu=mid(gpu))


def capture():
    looks = [n for n in LOOKS if wanted(n)]
    for look in looks:
        apply(look, "Original")
        yield from wait(1.0)
        yield from capture_views(look + "_")
    if wanted("ReflectOff") or not ONLY:
        apply("Original")
        cmd("r.Water.SingleLayer.Reflection 0")
        yield from wait(1.0)
        yield from capture_views("ReflectOff_")
        cmd("r.Water.SingleLayer.Reflection 1")


def perf():
    cmd("t.MaxFPS 0")
    cmd("r.VSync 0")
    out = []
    v = VIEWS[0]
    for look in ("Original", "Readable"):
        apply(look, "Original")
        aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
        r = yield from measure()
        r["look"] = look
        r["view"] = v["name"]
        out.append(r)
        note(json.dumps(r))
    (SAVED / "perf.json").write_text(json.dumps(out, indent=1))


def main():
    yield from wait(10)
    cmd("r.LandscapeLOD0DistributionScale 3")
    cmd("r.StaticMeshLODDistanceScale 0.35")
    G["body"] = [a for a in actors(ue.WaterBody) if isinstance(a, ue.WaterBodyOcean)][0]
    G["zone"] = actors(ue.WaterZone)[0]
    G["boat"] = [a for a in actors(ue.Actor) if "Rowboat" in a.get_class().get_name()][0]
    note(f"boat z={G['boat'].get_actor_location().z:.1f} buoyancy={bool(G['boat'].get_component_by_class(ue.BuoyancyComponent))}")
    w = G["body"].get_water_body_component()
    note("water=" + w.get_water_material().get_path_name())
    for x, y in ((-1600, 4000), (-1400, 8200), (-2000, 9500)):
        note(f"depth {x},{y} = {w.get_water_surface_info_at_location(V(x, y, 0), True)[3]:.1f}")
    G["cam"] = [a for a in actors(ue.CameraActor) if a.get_actor_label() == "RockDetail"][0]
    G["cam"].root_component.set_mobility(ue.ComponentMobility.MOVABLE)
    ue.GameplayStatics.get_player_controller(world(), 0).set_view_target_with_blend(G["cam"], 0.0)
    pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
    if pawn:
        pawn.set_actor_hidden_in_game(True)
        pawn.set_actor_enable_collision(False)
    life = actors(ue.AquaticLifeManager)
    if life:
        G["m"] = life[0]
        note(str(G["m"].get_stats()))
    yield from dict(capture=capture, perf=perf)[TAG]()


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / f"{TAG}.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("UW12 capture done")
    cmd("quit")


def tick(dt):
    G["dt"] = dt
    try:
        if time.monotonic() - G["t0"] > 1800:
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
