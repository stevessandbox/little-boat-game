"""Capture the beach-sheet map. Commandlets skip lagoon OnConstruction publish."""
from math import cos, fmod, pi, radians, sin
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
MAP_PATH = "/Game/WaterLab_v08Beach/L_WaterLab_v08Beach"
PROFILE = [
    ("Swell", (19, 10.8, 2.75, 14, 0)),
    ("Secondary", (10.5, 7.4, 2.23, -18, 73)),
    ("CrossWave", (5.5, 5.4, 1.86, 64, 157)),
    ("Chop", (2.5, 3.6, 1.51, -54, 241)),
]
RATIO = 1.30
TIMES = (0.00, 0.40, 0.80, 1.20, 1.60, 2.00, 2.40, 2.80)
VIEWS = (
    "Overhead", "Gameplay",
    "BeachClose", "BeachOverhead",
    "SteepOverhead",
    "OpenInletClose", "OpenInletOverhead",
    "SillClose", "SillOverhead", "BasinClose",
    "LakeOverhead",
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


def publish(world_actors, seconds, amount):
    lagoon = next(a for a in world_actors if isinstance(a, ue.LagoonSurface))
    packed, omega, ratio = pack_waves(seconds)
    origin = lagoon.get_actor_location()
    yaw = lagoon.get_actor_rotation().yaw
    lagoon.set_editor_property("freeze", True)
    lagoon.set_editor_property("simulation_seconds", float(seconds))
    water = lagoon.get_component_by_class(ue.StaticMeshComponent)
    set_waves(ensure_mid(water), packed, omega, ratio, origin, yaw, seconds)
    for actor in world_actors:
        if isinstance(actor, ue.ShallowWash):
            component = actor.wash_mesh
            mid = ensure_mid(component)
            set_waves(mid, packed, omega, ratio, origin, yaw, seconds)
            mid.set_scalar_parameter_value("SheetAmount", float(amount))
            continue
        if not isinstance(actor, ue.StaticMeshActor):
            continue
        component = actor.static_mesh_component
        material = component.get_material(0)
        if material is None:
            continue
        name = material.get_name()
        parent = material.get_material().get_name() if hasattr(material, "get_material") else ""
        if "ContactSand" not in name and "ContactRock" not in name and "ContactSand" not in parent and "ContactRock" not in parent:
            continue
        mid = ensure_mid(component)
        set_waves(mid, packed, omega, ratio, origin, yaw, seconds)
        mid.set_scalar_parameter_value("ContactAmount", float(amount))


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


def main():
    hide = command_flag("BeachHide")
    folder_name = "WaterLab_v08Beach_hide" if hide else "WaterLab_v08Beach_review"
    output = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / folder_name
    output.mkdir(parents=True, exist_ok=True)
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    cameras = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
    world = ue.EditorLevelLibrary.get_editor_world()
    amount = 0.0 if hide else 1.0
    suffix = "hide" if hide else "sheet"
    for seconds in TIMES:
        publish(actors, seconds, amount)
        for view in VIEWS:
            camera = cameras.get(view)
            if camera is None:
                raise RuntimeError("Missing camera " + view)
            path = output / f"{view}_t{seconds:.2f}_{suffix}.png"
            capture_view(world, camera, path)
            ue.log(f"Wrote {path}")
    ue.log(f"Beach sheet captures written to {output}")


main()
