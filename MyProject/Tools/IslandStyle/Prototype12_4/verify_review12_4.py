"""Verify Prototype 12.4 runtime look switching. Nothing is saved to the map."""
import json
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_4"
TAG = os.environ.get("UW124_TAG", "review")
MAP = "/Game/IslandStyle/Prototype12_4/L_WaterPatternLab"
WATER = "/Game/IslandStyle/Prototype12_4/Water"
LOOKS = (
    ("Control", "Control — NearBalanced", 0.14),
    ("B_Rot30", "B_Rot30", 0.14),
    ("C_Distort", "C_Distort", 0.14),
    ("D_Near12", "D_Near12", 0.12),
)
notes = []
G = {}
V = ue.Vector


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("UW124R " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def fail(msg):
    raise RuntimeError(msg)


def widget():
    found = []
    for obj in ue.ObjectIterator(ue.UserWidget):
        if obj and obj.get_class().get_name() == "WBP_PatternReview_C" and obj.get_world() == world():
            found.append(obj)
    if not found:
        fail("review widget missing")
    return found[0]


def water_paths():
    body = G["body"].get_water_body_component()
    ocean = body.get_water_material()
    lod = body.get_editor_property("water_static_mesh_material")
    mesh = G["zone"].get_component_by_class(ue.WaterMeshComponent)
    far = None
    for key in ("far_distance_material", "FarDistanceMaterial"):
        try:
            far = mesh.get_editor_property(key)
            break
        except Exception:
            pass
    if far is None:
        fail("far mesh material unreadable")
    near = ocean.get_scalar_parameter_value("Default Near Normal Strength")
    return {
        "ocean": ocean.get_path_name() if ocean else None,
        "lod": lod.get_path_name() if lod else None,
        "far": far.get_path_name() if far else None,
        "near": round(float(near), 3),
    }


def expect_water(look, near):
    paths = water_paths()
    wanted = {
        "ocean": f"{WATER}/MI_Water_Ocean_{look}.MI_Water_Ocean_{look}",
        "lod": f"{WATER}/MI_Water_Ocean_LOD_{look}.MI_Water_Ocean_LOD_{look}",
        "far": f"{WATER}/MI_Water_FarMesh_{look}.MI_Water_FarMesh_{look}",
    }
    mixed = [k for k in wanted if paths[k] != wanted[k]]
    if mixed:
        fail(f"water {look} mismatch {paths}")
    if abs(paths["near"] - near) > 0.001:
        fail(f"water {look} near {paths['near']} expected {near}")
    note(f"water {look} ok {paths}")
    return paths


def expect_label(ui, label):
    active = str(ui.get_editor_property("ActiveLabel"))
    if active != label:
        fail(f"label {active!r} expected {label!r}")
    note("label " + active)


def camera_snapshot():
    cams = {}
    for actor in actors(ue.CameraActor):
        loc = actor.get_actor_location()
        rot = actor.get_actor_rotation()
        cams[actor.get_actor_label()] = [round(v, 2) for v in (loc.x, loc.y, loc.z, rot.pitch, rot.yaw, rot.roll)]
    return cams


def expect_free_camera():
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    target = pc.get_view_target()
    pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
    label = target.get_actor_label() if target else None
    if target and str(label).startswith("Look_"):
        fail("view target locked to review camera " + str(label))
    note(f"view target={label} pawn={pawn.get_name() if pawn else None} mouse={pc.get_editor_property('bShowMouseCursor')}")
    return label


def shot_ready(path):
    if path.exists() and path.stat().st_size > 1000:
        return path
    numbered = path.with_name(path.stem + "00000.png")
    if numbered.exists() and numbered.stat().st_size > 1000:
        numbered.replace(path)
        return path
    return None


def shot(name, ui=False):
    path = SAVED / "captures" / "review" / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    numbered = path.with_name(path.stem + "00000.png")
    if numbered.exists():
        numbered.unlink()
    cmd(("shot showui " if ui else "HighResShot 1600x900 ") + "filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.6)
    while not shot_ready(path):
        if time.monotonic() > end:
            raise RuntimeError("no screenshot " + name)
        yield


def verify():
    ui = widget()
    G["ui"] = ui
    note("widget=" + ui.get_name())
    cams0 = camera_snapshot()
    expect_water("Control", 0.14)
    expect_label(ui, "Control — NearBalanced")
    expect_free_camera()
    yield from shot("ui_default", ui=True)

    for look, label, near in LOOKS:
        ui.apply_water(look)
        yield from wait(0.4)
        expect_water(look, near)
        expect_label(ui, label)
        expect_free_camera()
        yield from shot("look_" + look)

    ui.apply_water("D_Near12")
    yield from wait(0.3)
    expect_water("D_Near12", 0.12)
    ui.apply_water("Control")
    yield from wait(0.4)
    restored = expect_water("Control", 0.14)
    expect_label(ui, "Control — NearBalanced")

    cams1 = camera_snapshot()
    if cams0 != cams1:
        fail("review cameras moved")
    note("cameras unchanged " + json.dumps(sorted(cams0)))

    boat = G["boat"]
    z0 = boat.get_actor_location().z
    yield from wait(1.0)
    z1 = boat.get_actor_location().z
    buoyancy = bool(boat.get_component_by_class(ue.BuoyancyComponent))
    if not buoyancy:
        fail("boat buoyancy missing")
    note(f"boat z0={z0:.1f} z1={z1:.1f} buoyancy={buoyancy}")

    report = {
        "water_slots": restored,
        "cameras": cams1,
        "boat_z": [z0, z1],
        "ok": True,
    }
    (SAVED / "review_verify.json").write_text(json.dumps(report, indent=1))
    note("verify ok")


def main():
    yield from wait(10)
    cmd("r.LandscapeLOD0DistributionScale 3")
    cmd("r.StaticMeshLODDistanceScale 0.35")
    G["body"] = [a for a in actors(ue.WaterBody) if isinstance(a, ue.WaterBodyOcean)][0]
    G["zone"] = actors(ue.WaterZone)[0]
    G["boat"] = [a for a in actors(ue.Actor) if "Rowboat" in a.get_class().get_name()][0]
    note(f"boat z={G['boat'].get_actor_location().z:.1f} buoyancy={bool(G['boat'].get_component_by_class(ue.BuoyancyComponent))}")
    yield from verify()


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / f"{TAG}.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("UW124R verify done")
    cmd("quit")


def tick(dt):
    G["dt"] = dt
    try:
        if time.monotonic() - G["t0"] > 900:
            raise TimeoutError("verify timed out")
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
