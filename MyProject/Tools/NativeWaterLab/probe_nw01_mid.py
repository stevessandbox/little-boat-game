"""Dump NW01 water MID WaterVelocityAndHeight binding."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "probe_nw01_mid.txt"

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

LINES = []
WARMUP = 90
DEADLINE = time.monotonic() + 120


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def dump():
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    ocean = next(a for a in actors if isinstance(a, ue.WaterBodyOcean))
    body = ocean.get_water_body_component()
    try:
        log(f"get_water_zone={body.get_water_zone()}")
    except Exception as exc:
        log(f"get_water_zone failed: {exc}")
    log(f"owning_water_zone={body.get_editor_property('owning_water_zone')}")
    mid = body.get_water_material_instance()
    log(f"mid={mid}")
    for pname in ("WaterVelocityAndHeight", "WaterBodyIndex", "WaterZoneIndex", "GlobalOceanHeight"):
        try:
            log(f"tex.{pname}={mid.get_texture_parameter_value(pname)}")
        except Exception as exc:
            log(f"tex.{pname} failed: {exc}")
        try:
            log(f"scalar.{pname}={mid.get_scalar_parameter_value(pname)}")
        except Exception as exc:
            log(f"scalar.{pname} failed: {exc}")
    OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    ue.log("Wrote " + str(OUT))


def tick(_delta):
    global WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("mid probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        dump()
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()
    except Exception as exc:
        ue.log_error(str(exc))
        OUT.write_text("\n".join(LINES + [str(exc)]) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
