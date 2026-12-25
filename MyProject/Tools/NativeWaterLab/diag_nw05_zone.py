"""Diagnose whether a larger Water Zone actually expands the rendered ocean."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW05_Horizon"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW05" / "diag_zone"
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / "diag_zone.txt"
LINES = []

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
ZONE = next(actor for actor in actors if isinstance(actor, ue.WaterZone))
OCEAN = next(actor for actor in actors if isinstance(actor, ue.WaterBodyOcean))
BODY = OCEAN.get_water_body_component()
MESH = ZONE.get_editor_property("WaterMesh")
CAM = next(actor for actor in actors if actor.get_actor_label() == "HorizonElevated")

TASK = None
WARMUP = 60
SETTLE = 0
PHASE = "before"
DEADLINE = time.monotonic() + 180


def log(text):
    LINES.append(str(text))
    ue.log(str(text))
    LOG.write_text("\n".join(LINES) + "\n", encoding="utf-8")


def world():
    return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()


def dump(tag):
    origin, extent = ZONE.get_actor_bounds(False)
    o_origin, o_extent = OCEAN.get_actor_bounds(False)
    log(f"{tag} zone_extent={ZONE.get_editor_property('zone_extent')}")
    log(f"{tag} zone_actor_bounds origin={origin} extent={extent}")
    log(f"{tag} ocean_extents={BODY.get_editor_property('ocean_extents')}")
    log(f"{tag} ocean_actor_bounds origin={o_origin} extent={o_extent}")
    log(f"{tag} mesh.tile={MESH.get_editor_property('tile_size')} far={MESH.get_editor_property('far_distance_mesh_extent')}")


def apply_zone():
    value = ue.Vector2D(204800.0, 204800.0)
    ZONE.set_editor_property("zone_extent", value)
    BODY.set_editor_property("ocean_extents", value)
    BODY.call_method("FillWaterZoneWithOcean")
    try:
        ZONE.call_method("ForceUpdateWaterInfoTexture")
    except Exception as exc:
        log(f"ForceUpdateWaterInfoTexture failed: {exc}")
    ue.SystemLibrary.execute_console_command(world(), "r.Water.WaterMesh.ForceRebuildMeshPerFrame 1")
    ue.SystemLibrary.execute_console_command(world(), "r.Water.WaterMesh.ShowTileBounds 2")
    ue.SystemLibrary.execute_console_command(world(), "r.Water.WaterMesh.ShowTileBounds.DrawForeground 1")
    dump("after")


def tick(_delta):
    global TASK, WARMUP, SETTLE, PHASE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("zone diag timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if PHASE == "before":
            dump("before")
            path = OUT / "before_elevated.png"
            TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(path), camera=CAM, delay=0.45)
            SETTLE = 10
            PHASE = "apply"
            return
        if PHASE == "apply":
            apply_zone()
            WARMUP = 90
            PHASE = "after"
            return
        if PHASE == "after":
            path = OUT / "after_elevated.png"
            TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(path), camera=CAM, delay=0.45)
            SETTLE = 10
            PHASE = "done"
            return
        log("ZONE DIAG COMPLETE")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()
    except Exception as exc:
        log("ERROR " + str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.SystemLibrary.execute_console_command(world(), "r.Water.OverrideWavesTime 0.0")
ue.SystemLibrary.execute_console_command(world(), "r.Water.WaterMesh.ShowTileBounds 2")
HANDLE = ue.register_slate_post_tick_callback(tick)
ue.EditorPythonScripting.set_keep_python_script_alive(True)
