"""Viewport captures for the terrain-contact map. Run in a full editor process."""
from math import cos, fmod, pi, radians, sin
from pathlib import Path
import time
import unreal as ue

MAP_PATH = "/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain"
PROFILE = [
    (19, 10.8, 2.75, 14, 0),
    (10.5, 7.4, 2.23, -18, 73),
    (5.5, 5.4, 1.86, 64, 157),
    (2.5, 3.6, 1.51, -54, 241),
]
RATIO = 1.30
TIMES = (0.00, 0.50, 1.00, 1.50, 2.00, 2.50)
VIEWS = (
    "Overhead", "Gameplay",
    "BeachClose", "BeachOverhead",
    "SteepClose", "SteepOverhead",
    "RockClose",
    "InletClose", "InletOverhead",
    "LakeClose", "LakeOverhead",
)
HIDE = ue.SystemLibrary.get_command_line().find("TerrainHide") >= 0
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / (
    "WaterLab_v07Terrain_hide" if HIDE else "WaterLab_v07Terrain_game")
OUTPUT.mkdir(parents=True, exist_ok=True)
SUFFIX = "hide" if HIDE else "contact"


def pack_waves(seconds):
    packed, omega = [], []
    total = steepness = 0.0
    for amp, wavelength, period, direction, phase in PROFILE:
        k = 2.0 * pi / (100.0 * max(1.0, wavelength))
        d = radians(direction)
        w = 2.0 * pi / max(0.2, period)
        packed.append([k * cos(d), k * sin(d), max(amp, 0.0), fmod(radians(phase) - w * seconds, 2.0 * pi)])
        omega.append(w)
        total += max(amp, 0.0)
        steepness += max(amp, 0.0) * k
    scale = min(1.0, 55.0 / max(0.001, total))
    limit = min(55.0 / max(0.001, total * scale), 0.4 / max(0.0001, steepness * scale))
    ratio = max(0.0, min(RATIO, min(3.0, limit)))
    for item in packed:
        item[2] *= scale
    return packed, omega, ratio


def set_waves(mid, packed, omega, ratio, origin, yaw, seconds):
    for name, values in zip(("Swell", "Secondary", "CrossWave", "Chop"), packed):
        mid.set_vector_parameter_value(name, ue.LinearColor(*values))
    mid.set_vector_parameter_value("WaveShape", ue.LinearColor(ratio, 0.0, 0.0, 0.0))
    mid.set_vector_parameter_value("WaveOmega", ue.LinearColor(*omega))
    mid.set_vector_parameter_value("WaterOrigin", ue.LinearColor(origin.x, origin.y, origin.z, yaw))
    mid.set_scalar_parameter_value("SurfaceSeconds", float(seconds))


def ensure_mid(component):
    current = component.get_material(0)
    if isinstance(current, ue.MaterialInstanceDynamic):
        return current
    return component.create_dynamic_material_instance(0, current)


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

ACTORS = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
CAMERAS = {actor.get_actor_label(): actor for actor in ACTORS if isinstance(actor, ue.CameraActor)}
LAGOON = next(actor for actor in ACTORS if isinstance(actor, ue.LagoonSurface))
SHOTS = [(view, seconds) for seconds in TIMES for view in VIEWS]
TASK = None
WARMUP = 45
SETTLE = 0
DEADLINE = time.monotonic() + 420
HANDLE = None


def publish(seconds):
    packed, omega, ratio = pack_waves(seconds)
    origin = LAGOON.get_actor_location()
    yaw = LAGOON.get_actor_rotation().yaw
    LAGOON.set_editor_property("freeze", True)
    LAGOON.set_editor_property("simulation_seconds", float(seconds))
    set_waves(ensure_mid(LAGOON.get_component_by_class(ue.StaticMeshComponent)),
              packed, omega, ratio, origin, yaw, seconds)
    amount = 0.0 if HIDE else 1.0
    for actor in ACTORS:
        if not isinstance(actor, ue.StaticMeshActor):
            continue
        component = actor.static_mesh_component
        material = component.get_material(0)
        if material is None:
            continue
        name = material.get_name()
        if "ContactSand" not in name and "ContactRock" not in name:
            continue
        mid = ensure_mid(component)
        set_waves(mid, packed, omega, ratio, origin, yaw, seconds)
        mid.set_scalar_parameter_value("ContactAmount", amount)


def tick(_delta):
    global TASK, WARMUP, SETTLE, SHOTS
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("Terrain editor capture timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            ue.log("Terrain editor captures written to " + str(OUTPUT))
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        view, seconds = SHOTS.pop(0)
        camera = CAMERAS.get(view)
        if camera is None:
            raise RuntimeError("Missing camera " + view)
        publish(seconds)
        path = OUTPUT / f"{view}_t{seconds:.2f}_{SUFFIX}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=camera, delay=0.35)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError(f"Could not schedule {path}")
        SETTLE = 8
        ue.log(f"Scheduled {path}")
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
