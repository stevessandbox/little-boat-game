"""Capture the straight-beach swash cycle. Commandlets skip lagoon OnConstruction publish."""
from math import cos, fmod, pi, radians, sin
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
MAP_PATH = "/Game/WaterLab_v09Swash/L_WaterLab_v09Swash"
PROFILE = [
    ("Swell", (19, 10.8, 2.75, 14, 0)),
    ("Secondary", (10.5, 7.4, 2.23, -18, 73)),
    ("CrossWave", (5.5, 5.4, 1.86, 64, 157)),
    ("Chop", (2.5, 3.6, 1.51, -54, 241)),
]
RATIO = 1.30
DT = 1.0 / 60.0
WARM = -2.75
TIMES = tuple(round(i * 0.20, 2) for i in range(0, 15))
VIEWS = ("BeachClose", "BeachOverhead", "Gameplay", "Overhead")
MODES = (
    ("both", 1.0, 1.0),
    ("sheet_hidden", 0.0, 1.0),
    ("wetness_hidden", 1.0, 0.0),
)


def command_flag(name):
    return ue.SystemLibrary.get_command_line().find(name) >= 0


def pack_waves(seconds):
    packed = []
    omega = []
    total = 0.0
    steepness = 0.0
    for _, (amp, wavelength, period, direction, phase) in PROFILE:
        k = 2.0 * pi / (100.0 * max(1.0, wavelength))
        d = radians(direction)
        w = 2.0 * pi / max(0.2, period)
        angle = radians(phase) - w * seconds
        packed.append([k * cos(d), k * sin(d), max(amp, 0.0), fmod(angle, 2.0 * pi)])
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
    names = ("Swell", "Secondary", "CrossWave", "Chop")
    for name, values in zip(names, packed):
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


def publish_water(lagoon, seconds):
    packed, omega, ratio = pack_waves(seconds)
    origin = lagoon.get_actor_location()
    yaw = lagoon.get_actor_rotation().yaw
    lagoon.set_editor_property("freeze", True)
    lagoon.set_editor_property("simulation_seconds", float(seconds))
    water = lagoon.get_component_by_class(ue.StaticMeshComponent)
    set_waves(ensure_mid(water), packed, omega, ratio, origin, yaw, seconds)


def capture_view(world, camera, path):
    location = camera.get_actor_location()
    rotation = camera.get_actor_rotation()
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    capture = actors.spawn_actor_from_class(ue.SceneCapture2D, location, rotation)
    capture.set_actor_location_and_rotation(location, rotation, False, True)
    component = capture.capture_component2d
    component.set_world_location_and_rotation(location, rotation, False, True)
    target = ue.RenderingLibrary.create_render_target2d(
        world, 1280, 720, ue.TextureRenderTargetFormat.RTF_RGBA8)
    component.set_editor_property("texture_target", target)
    component.set_editor_property("fov_angle", camera.camera_component.field_of_view)
    component.set_editor_property("capture_source", ue.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    component.set_editor_property(
        "primitive_render_mode", ue.SceneCapturePrimitiveRenderMode.PRM_RENDER_SCENE_PRIMITIVES)
    for _ in range(4):
        component.capture_scene()
    path.parent.mkdir(parents=True, exist_ok=True)
    ue.RenderingLibrary.export_render_target(world, target, str(path.parent), path.name)
    actors.destroy_actor(capture)


def integrate_to(lagoon, swash, seconds, current):
    t = current
    while t + 1e-6 < seconds:
        step = min(DT, seconds - t)
        t += step
        publish_water(lagoon, t)
        swash.step_swash(step)
    publish_water(lagoon, seconds)
    swash.step_swash(0.0)
    return seconds


def main():
    hide_sheet = command_flag("SwashHideSheet")
    hide_wet = command_flag("SwashHideWet")
    output = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v09Swash_review"
    output.mkdir(parents=True, exist_ok=True)
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    cameras = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
    lagoon = next(a for a in actors if isinstance(a, ue.LagoonSurface))
    swash = next(a for a in actors if isinstance(a, ue.BeachSwash))
    world = ue.EditorLevelLibrary.get_editor_world()
    for label in VIEWS:
        camera = cameras.get(label)
        if camera is None:
            raise RuntimeError("Missing camera " + label)
        loc = camera.get_actor_location()
        if abs(loc.y) < 100.0:
            raise RuntimeError(f"{label} is not in centimetres: ({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
        ue.log(f"Camera {label} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
    modes = MODES
    if hide_sheet or hide_wet:
        modes = (("custom", 0.0 if hide_sheet else 1.0, 0.0 if hide_wet else 1.0),)
    for mode, sheet_amount, wet_amount in modes:
        swash.set_editor_property("sheet_amount", float(sheet_amount))
        swash.set_editor_property("wet_amount", float(wet_amount))
        publish_water(lagoon, WARM)
        swash.reset_swash()
        current = WARM
        current = integrate_to(lagoon, swash, 0.0, current)
        for seconds in TIMES:
            current = integrate_to(lagoon, swash, seconds, current)
            views = VIEWS if mode == "both" else ("BeachClose", "BeachOverhead")
            for view in views:
                camera = cameras.get(view)
                if camera is None:
                    raise RuntimeError("Missing camera " + view)
                path = output / f"{view}_t{seconds:.2f}_{mode}.png"
                capture_view(world, camera, path)
                ue.log(f"Wrote {path}")
    ue.log(f"Beach swash captures written to {output}")


if __name__ == "__main__":
    main()

