"""Verify Prototype 12.3 runtime look switching. Nothing is saved to the map."""
import json
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_3"
TAG = os.environ.get("UW123_TAG", "verify")
MAP = "/Game/IslandStyle/Prototype12_3/L_WaterLookViewer"
WATER = "/Game/IslandStyle/Prototype12_2/Water"
CORAL_ORIG = "/Game/IslandStyle/Prototype09/Materials/Coral"
CORAL_REF = "/Game/IslandStyle/Prototype12_2/Coral"
CORAL_ORG = "/Game/IslandStyle/Prototype12_3/Coral"
LOOKS = ("ClearRead", "NearBalanced", "LayerAlt")
PALETTES = ("Original", "Refined", "Organic")
CAMERAS = (
    ("SailingReef", "Look_01_SailingReef"),
    ("SailingShallow", "Look_02_SailingShallow"),
    ("Overhead", "Look_07_Overhead"),
    ("NearSurface", "Look_05_NearSurface"),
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
    ue.log("UW123 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def fail(msg):
    raise RuntimeError(msg)


def widget():
    found = []
    for obj in ue.ObjectIterator(ue.UserWidget):
        if obj and obj.get_class().get_name() == "WBP_WaterLookViewer_C" and obj.get_world() == world():
            found.append(obj)
    if not found:
        fail("viewer widget missing; widget libs=" + ",".join(n for n in dir(ue) if "widget" in n.lower()))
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
        names = [n for n in dir(mesh) if "far" in n.lower() or "material" in n.lower()]
        fail("far mesh material unreadable: " + ",".join(names))
    return {
        "ocean": ocean.get_path_name() if ocean else None,
        "lod": lod.get_path_name() if lod else None,
        "far": far.get_path_name() if far else None,
    }


def expect_water(look):
    paths = water_paths()
    wanted = {
        "ocean": f"{WATER}/MI_Water_Ocean_{look}.MI_Water_Ocean_{look}",
        "lod": f"{WATER}/MI_Water_Ocean_LOD_{look}.MI_Water_Ocean_LOD_{look}",
        "far": f"{WATER}/MI_Water_FarMesh_{look}.MI_Water_FarMesh_{look}",
    }
    mixed = [k for k in wanted if paths[k] != wanted[k]]
    if mixed:
        fail(f"water {look} mismatch {paths}")
    note(f"water {look} ok {paths}")
    return paths


def coral_slots():
    slots = []
    for actor in actors(ue.Actor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            for i in range(comp.get_num_materials()):
                mat = comp.get_material(i)
                if mat and "MI_UW_Coral_" in mat.get_path_name():
                    slots.append((comp, i, mat.get_path_name()))
    return slots


def expect_coral(kind):
    slots = coral_slots()
    if len(slots) < 60:
        fail(f"coral slots {len(slots)}")
    bad = []
    for _comp, _i, path in slots:
        name = path.rsplit("/", 1)[-1]
        if kind == "Original":
            ok = CORAL_ORIG in path and "_Refined" not in name and "_Organic" not in name
        elif kind == "Refined":
            ok = CORAL_REF in path and name.endswith("_Refined.MI_UW_Coral_" + name.split("MI_UW_Coral_")[-1])
            ok = CORAL_REF in path and "_Refined" in name
        else:
            ok = CORAL_ORG in path and "_Organic" in name
        if not ok:
            bad.append(path)
    if bad:
        fail(f"coral {kind} stale {bad[:4]}")
    note(f"coral {kind} slots={len(slots)}")
    return len(slots)


def expect_camera(key, label):
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    target = pc.get_view_target()
    if not target or target.get_actor_label() != label:
        fail(f"camera {key} got {target.get_actor_label() if target else None}")
    note(f"camera {key} ok")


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


def verify():
    ui = widget()
    G["ui"] = ui
    note("widget=" + ui.get_name())
    expect_water("ClearRead")
    expect_coral("Original")
    expect_camera("SailingReef", "Look_01_SailingReef")
    yield from shot("default_ClearRead_Original_SailingReef")

    for look in LOOKS:
        ui.apply_water(look)
        yield from wait(0.4)
        expect_water(look)
        ui.apply_coral("Original")
        yield from wait(0.3)
        expect_coral("Original")
        yield from shot(f"water_{look}_Original")

    ui.apply_water("ClearRead")
    for pal in PALETTES:
        ui.apply_coral(pal)
        yield from wait(0.4)
        expect_coral(pal)
        expect_water("ClearRead")
        yield from shot(f"coral_{pal}_ClearRead")

    ui.apply_water("NearBalanced")
    ui.apply_coral("Organic")
    yield from wait(0.4)
    expect_water("NearBalanced")
    expect_coral("Organic")

    for look in reversed(LOOKS):
        ui.apply_water(look)
        yield from wait(0.25)
        expect_water(look)
    for pal in reversed(PALETTES):
        ui.apply_coral(pal)
        yield from wait(0.25)
        expect_coral(pal)

    for key, label in CAMERAS:
        ui.apply_camera(key)
        yield from wait(0.3)
        expect_camera(key, label)
        yield from shot(f"camera_{key}")

    boat = G["boat"]
    z0 = boat.get_actor_location().z
    yield from wait(1.2)
    z1 = boat.get_actor_location().z
    buoyancy = bool(boat.get_component_by_class(ue.BuoyancyComponent))
    if not buoyancy:
        fail("boat buoyancy missing")
    note(f"boat z0={z0:.1f} z1={z1:.1f} buoyancy={buoyancy}")

    life = actors(ue.AquaticLifeManager)
    if not life:
        fail("aquatic life manager missing")
    stats = str(life[0].get_stats())
    note("life " + stats)
    if "0" == stats.strip():
        fail("reef empty")

    ui.apply_water("ClearRead")
    ui.apply_coral("Original")
    ui.apply_camera("SailingReef")
    yield from wait(0.3)
    expect_water("ClearRead")
    expect_coral("Original")
    report = {
        "water_slots": water_paths(),
        "coral_slots": len(coral_slots()),
        "boat_z": [z0, z1],
        "life": stats,
        "ok": True,
    }
    (SAVED / "verify.json").write_text(json.dumps(report, indent=1))
    note("verify ok")


def main():
    yield from wait(10)
    cmd("r.LandscapeLOD0DistributionScale 3")
    cmd("r.StaticMeshLODDistanceScale 0.35")
    G["body"] = [a for a in actors(ue.WaterBody) if isinstance(a, ue.WaterBodyOcean)][0]
    G["zone"] = actors(ue.WaterZone)[0]
    G["boat"] = [a for a in actors(ue.Actor) if "Rowboat" in a.get_class().get_name()][0]
    note(f"boat z={G['boat'].get_actor_location().z:.1f} buoyancy={bool(G['boat'].get_component_by_class(ue.BuoyancyComponent))}")
    w = G["body"].get_water_body_component()
    note("saved water=" + w.get_water_material().get_path_name())
    note(f"coral slots={len(coral_slots())}")
    yield from verify()


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / f"{TAG}.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("UW123 verify done")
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
