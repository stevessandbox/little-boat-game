"""Capture Prototype 12.4 stills, motion, AA, lighting and perf. Map is not saved."""
import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from looks12_4 import AA_METHODS, LIGHT_PROBES, LOOKS, MOTION_LOOKS, MOTION_VIEWS  # noqa: E402

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_4"
TAG = os.environ.get("UW124_TAG", "capture")
ONLY = [s for s in os.environ.get("UW124_ONLY", "").split(",") if s]
MAP = "/Game/IslandStyle/Prototype12_4/L_WaterPatternLab"
WATER = "/Game/IslandStyle/Prototype12_4/Water"
VIEWS = json.loads((SAVED / "views.json").read_text())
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
    ue.log("UW124 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def aim(e, t, fov=60):
    d = t - e
    rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), yaw=math.degrees(math.atan2(d.y, d.x)))
    G["cam"].set_actor_location_and_rotation(e, rot, False, True)
    G["cam"].camera_component.set_field_of_view(fov)


def shot(name, folder="capture"):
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


def wanted(name):
    return not ONLY or name in ONLY or any(name.startswith(o + "_") or name.startswith(o) for o in ONLY)


def apply_water(look):
    ocean = ue.load_asset(f"{WATER}/MI_Water_Ocean_{look}.MI_Water_Ocean_{look}")
    lod = ue.load_asset(f"{WATER}/MI_Water_Ocean_LOD_{look}.MI_Water_Ocean_LOD_{look}")
    far = ue.load_asset(f"{WATER}/MI_Water_FarMesh_{look}.MI_Water_FarMesh_{look}")
    w = G["body"].get_water_body_component()
    w.set_water_material(ocean)
    w.set_water_static_mesh_material(lod)
    G["zone"].set_far_mesh_material(far)
    note(f"water {look} -> {w.get_water_material().get_path_name()}")


def reset_cmds():
    cmd("r.Water.FreezeWaves 0")
    cmd("r.Water.SingleLayer.Reflection 1")
    cmd("r.Water.WaterMesh.ShowWireframe 0")
    cmd("r.Water.OverrideWavesTime 8.0")
    cmd("r.AntiAliasingMethod 4")
    cmd("r.ShadowQuality 5")


def view_by_name(name):
    return next(v for v in VIEWS if v["name"] == name)


def capture_views(prefix, folder="capture"):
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
        yield from wait(2.0)
        yield from shot(name, folder)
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
    reset_cmds()
    for spec in LOOKS:
        if not wanted(spec["name"]):
            continue
        apply_water(spec["name"])
        yield from wait(1.0)
        yield from capture_views(spec["name"] + "_")
    reset_cmds()


def motion():
    reset_cmds()
    cmd("r.Water.OverrideWavesTime -1")
    m = G.get("m")
    if m:
        m.set_paused(False)
    for look in MOTION_LOOKS:
        if ONLY and look not in ONLY:
            continue
        apply_water(look)
        yield from wait(1.0)
        for view_name in MOTION_VIEWS:
            v = view_by_name(view_name)
            aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
            yield from wait(1.5)
            for i in range(6):
                yield from shot(f"{look}_{view_name}_f{i:02d}", "motion")
                yield from wait(0.35)
    reset_cmds()


def aa():
    reset_cmds()
    apply_water("Control")
    for spec in AA_METHODS:
        cmd(f"r.AntiAliasingMethod {spec['method']}")
        note("aa " + spec["name"])
        yield from wait(2.5)
        for view_name in ("01_SailingReef", "08_CloseWater", "07_Overhead"):
            v = view_by_name(view_name)
            aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
            yield from wait(2.2)
            yield from shot(f"{spec['name']}_{view_name}", "aa")
        cmd("r.Water.OverrideWavesTime -1")
        v = view_by_name("08_CloseWater")
        aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
        yield from wait(1.2)
        for i in range(4):
            yield from shot(f"{spec['name']}_08_CloseWater_f{i:02d}", "aa_motion")
            yield from wait(0.35)
        cmd("r.Water.OverrideWavesTime 8.0")
    reset_cmds()


def lighting():
    reset_cmds()
    apply_water("Control")
    for spec in LIGHT_PROBES:
        reset_cmds()
        for c in spec["cmds"]:
            cmd(c)
        note("light " + spec["name"])
        yield from wait(1.5)
        for view_name in ("01_SailingReef", "08_CloseWater"):
            v = view_by_name(view_name)
            aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
            yield from wait(2.0)
            yield from shot(f"{spec['name']}_{view_name}", "lighting")
    reset_cmds()


def perf():
    cmd("t.MaxFPS 0")
    cmd("r.VSync 0")
    reset_cmds()
    out = []
    v = view_by_name("01_SailingReef")
    for spec in LOOKS:
        apply_water(spec["name"])
        aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
        r = yield from measure()
        r["look"] = spec["name"]
        r["view"] = v["name"]
        out.append(r)
        note(json.dumps(r))
    (SAVED / "perf.json").write_text(json.dumps(out, indent=1))


def main():
    yield from wait(10)
    cmd("r.LandscapeLOD0DistributionScale 3")
    cmd("r.StaticMeshLODDistanceScale 0.35")
    reset_cmds()
    G["body"] = [a for a in actors(ue.WaterBody) if isinstance(a, ue.WaterBodyOcean)][0]
    G["zone"] = actors(ue.WaterZone)[0]
    G["boat"] = [a for a in actors(ue.Actor) if "Rowboat" in a.get_class().get_name()][0]
    note(f"boat z={G['boat'].get_actor_location().z:.1f} buoyancy={bool(G['boat'].get_component_by_class(ue.BuoyancyComponent))}")
    w = G["body"].get_water_body_component()
    note("water=" + w.get_water_material().get_path_name())
    for x, y in ((-1600, 4000), (-1400, 8200), (-2000, 9500)):
        note(f"depth {x},{y} = {w.get_water_surface_info_at_location(V(x, y, 0), True)[3]:.1f}")
    cams = [a for a in actors(ue.CameraActor) if a.get_actor_label() == "Look_01_SailingReef"]
    G["cam"] = cams[0]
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
    mode = {"capture": capture, "motion": motion, "aa": aa, "lighting": lighting, "perf": perf}[TAG]
    yield from mode()


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / f"{TAG}.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("UW124 capture done")
    cmd("quit")


def tick(dt):
    G["dt"] = dt
    try:
        if time.monotonic() - G["t0"] > 3600:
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
