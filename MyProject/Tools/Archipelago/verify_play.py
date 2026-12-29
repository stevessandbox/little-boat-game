"""Play verification for native water queries and Tern buoyancy. Does not save."""
import time
import traceback
from pathlib import Path

import unreal as ue

MAP = "/Game/Archipelago/Prototype01/L_Archipelago_01"
ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "Archipelago" / "Prototype01"
OUT = ROOT / "captures"
LOG = ROOT / "play_verify.txt"
WORLD = None
state = {"handle": None, "start": time.monotonic(), "done": False, "notes": [], "phase": 0, "wait_until": 0.0}


def log(msg):
    ue.log("ARCH " + str(msg))
    state["notes"].append(str(msg))


def world():
    return WORLD or ue.find_object(None, MAP + ".L_Archipelago_01")


def boat():
    for actor in ue.GameplayStatics.get_all_actors_of_class(world(), ue.Actor):
        if actor.get_actor_label() == "Tern scale reference" or "Rowboat" in actor.get_class().get_name():
            return actor
    raise RuntimeError("missing Tern")


def ocean_actor():
    for candidate in ue.GameplayStatics.get_all_actors_of_class(world(), ue.Actor):
        if candidate.get_actor_label() == "Water | Ocean":
            return candidate
    raise RuntimeError("missing ocean")


def water_dump():
    samples = (
        ("origin", ue.Vector(0.0, -7000.0, 0.0)),
        ("passage", ue.Vector(4000.0, -2800.0, 0.0)),
        ("shelf", ue.Vector(1000.0, -4000.0, 0.0)),
        ("inner", ue.Vector(-2000.0, -8000.0, 0.0)),
        ("slope", ue.Vector(1000.0, -18800.0, 0.0)),
        ("deep", ue.Vector(-2000.0, -31000.0, 0.0)),
        ("boat", boat().get_actor_location()),
        ("harbour", ue.Vector(1200.0, -6200.0, 0.0)),
        ("sail_approach", ue.Vector(-4000.0, -21000.0, 420.0)),
    )
    actor = boat()
    loc = actor.get_actor_location()
    rot = actor.get_actor_rotation()
    log("boat loc=({0:.1f},{1:.1f},{2:.1f}) pitch={3:.1f} roll={4:.1f}".format(
        loc.x, loc.y, loc.z, rot.pitch, rot.roll))
    buoyancy = actor.get_component_by_class(ue.BuoyancyComponent) if hasattr(ue, "BuoyancyComponent") else None
    log("buoyancy=" + str(bool(buoyancy)))
    ocean = ocean_actor()
    component = ocean.get_water_body_component()
    waves = component.get_water_waves()
    log("ocean=" + ocean.get_class().get_name())
    log("waves=" + str(waves))
    log("material=" + str(component.get_water_material()))
    log("affects_landscape=" + str(component.get_editor_property("affects_landscape")))
    try:
        wave_asset = waves.get_editor_property("water_waves_asset") if waves else None
        log("wave_asset=" + str(wave_asset))
        if wave_asset:
            source = wave_asset.get_editor_property("water_waves")
            log("max_wave_height=" + str(source.get_editor_property("max_wave_height")))
    except Exception as exc:
        log("wave_asset_err=" + str(exc))
    zone = None
    for candidate in ue.GameplayStatics.get_all_actors_of_class(world(), ue.Actor):
        if candidate.get_actor_label() == "Water | Zone":
            zone = candidate
            break
    if zone:
        log("zone_extent=" + str(zone.get_editor_property("zone_extent")))
        try:
            log("auto_include_landscapes=" + str(zone.get_editor_property("auto_include_landscapes_as_terrain")))
        except Exception as exc:
            log("auto_include_err=" + str(exc))
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cam_loc = pc.player_camera_manager.get_camera_location() if pc and pc.player_camera_manager else None
    if cam_loc:
        log("camera loc=({0:.1f},{1:.1f},{2:.1f})".format(cam_loc.x, cam_loc.y, cam_loc.z))
        try:
            info = component.get_water_surface_info_at_location(cam_loc, True)
            log("camera_surface=" + str(info))
        except Exception as exc:
            log("camera_surface_err=" + str(exc))
    for name, sample in samples:
        try:
            info = component.get_water_surface_info_at_location(sample, True)
            log("query {0}={1}".format(name, info))
        except Exception as exc:
            log("query_err {0}={1}".format(name, exc))


def camera():
    cams = [actor for actor in ue.GameplayStatics.get_all_actors_of_class(world(), ue.CameraActor)
            if actor.get_actor_label() == "SailApproach"]
    if not cams:
        raise RuntimeError("missing SailApproach")
    return cams[0]


def shot(name):
    path = (OUT / name).as_posix()
    ue.SystemLibrary.execute_console_command(world(), "HighResShot 1600x900 filename=" + path)
    log("shot " + path)


def finish():
    if state["done"]:
        return
    state["done"] = True
    if state["handle"] is not None:
        ue.unregister_slate_post_tick_callback(state["handle"])
    LOG.write_text("\n".join(state["notes"]) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    log("ARCH PLAY DONE")
    ue.SystemLibrary.execute_console_command(world(), "quit")


def tick(_dt):
    try:
        now = time.monotonic()
        if now - state["start"] > 90:
            raise TimeoutError("play verify timed out")
        if state["wait_until"] and now < state["wait_until"]:
            return
        if state["phase"] == 0:
            if now - state["start"] < 8.0:
                return
            pc = ue.GameplayStatics.get_player_controller(world(), 0)
            pc.set_view_target_with_blend(camera(), 0.0)
            pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
            if pawn:
                pawn.set_actor_hidden_in_game(True)
            state["phase"] = 1
            state["wait_until"] = now + 1.5
            return
        if state["phase"] == 1:
            water_dump()
            shot("Play_SailApproach.png")
            state["phase"] = 2
            state["wait_until"] = now + 0.8
            return
        if state["phase"] == 2:
            water_dump()
            finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        log("ERROR " + traceback.format_exc())
        finish()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
state["handle"] = ue.register_slate_post_tick_callback(tick)
log("ARCH PLAY START")
