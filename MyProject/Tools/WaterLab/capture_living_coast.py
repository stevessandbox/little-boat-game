"""Capture a WaterLab coastline map. Commandlets skip lagoon OnConstruction publish.

Does not save the loaded map. Extra review cameras are spawned only for the
capture session when the map does not already contain them.
"""
from math import cos, fmod, pi, radians, sin
from pathlib import Path
import json
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))

PROFILE = [
    ("Swell", (19, 10.8, 2.75, 14, 0)),
    ("Secondary", (10.5, 7.4, 2.23, -18, 73)),
    ("CrossWave", (5.5, 5.4, 1.86, 64, 157)),
    ("Chop", (2.5, 3.6, 1.51, -54, 241)),
]
RATIO = 1.30
STILL_TIMES = (0.00, 0.50, 1.00, 1.50, 2.00, 2.50)
MOTION_TIMES = tuple(round(i * 0.25, 2) for i in range(13))
STILL_VIEWS = (
    "Overhead", "Gameplay", "Low",
    "BeachClose", "BeachOverhead",
    "SteepClose", "SteepOverhead",
    "RockClose",
    "InletClose", "InletOverhead",
    "LakeClose", "LakeOverhead",
    "CurveShore", "SteepContact", "CloseShore", "RockContact", "CliffFace",
    "RockWaterline",
)
MOTION_VIEWS = (
    "BeachClose", "SteepContact", "InletClose", "RockClose", "CloseShore",
    "RockContact", "RockWaterline",
)
EXTRA_CAMERAS = (
    ("CurveShore", (-10.5, -24.0, 4.8), -18, 12, 52),
    ("SteepContact", (-3.4, 21.6, 1.85), -8, 78, 48),
    ("CloseShore", (-11.8, -27.4, 1.55), -10, 8, 46),
    ("RockContact", (-14.2, -26.4, 2.05), -12, 0, 44),
    ("CliffFace", (-1.6, 20.2, 2.35), -10, 90, 48),
    ("RockWaterline", (-9.8, -20.4, 2.65), -22, -90, 46),
)


def command_value(name, default=""):
    command = ue.SystemLibrary.get_command_line()
    token = name + "="
    start = command.find(token)
    if start < 0:
        return default
    start += len(token)
    if start < len(command) and command[start] == '"':
        end = command.find('"', start + 1)
        return command[start + 1:end] if end >= 0 else command[start + 1:]
    end = command.find(" ", start)
    return command[start:] if end < 0 else command[start:end]


def command_flag(name):
    return ue.SystemLibrary.get_command_line().find(name) >= 0


def vary_wave(index, amp, wavelength, period, direction, phase, seconds, variation):
    if variation <= 0.0:
        return amp, wavelength, period, direction, phase
    v = max(0.0, min(1.0, variation))
    group = 1.0 + v * (0.065 * sin(seconds * 0.29) + 0.035 * sin(seconds * 0.13 + 1.1))
    local = 1.0 + v * 0.045 * sin(seconds * (0.21 + 0.04 * index) + 0.7 * index)
    amp = amp * group * local
    wavelength = wavelength * (1.0 + v * 0.025 * sin(seconds * 0.11 + 1.3 * index))
    direction = direction + v * 1.8 * sin(seconds * 0.08 + 0.9 * index)
    phase = phase + v * 6.0 * sin(seconds * 0.17 + 1.4 * index)
    return amp, wavelength, period, direction, phase


def pack_waves(seconds, variation=0.0):
    packed = []
    omega = []
    total = 0.0
    steepness = 0.0
    for index, (_, (amp, wavelength, period, direction, phase)) in enumerate(PROFILE):
        amp, wavelength, period, direction, phase = vary_wave(
            index, amp, wavelength, period, direction, phase, seconds, variation)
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


def material_parent_name(material):
    if material is None:
        return ""
    if hasattr(material, "get_material"):
        parent = material.get_material()
        if parent:
            return parent.get_name()
    return material.get_name()


def is_contact(material):
    if material is None:
        return False
    names = material.get_name() + " " + material_parent_name(material)
    return "ContactSand" in names or "ContactRock" in names


def publish(world_actors, seconds, contact_amount, variation):
    lagoon = next(a for a in world_actors if isinstance(a, ue.LagoonSurface))
    packed, omega, ratio = pack_waves(seconds, variation)
    origin = lagoon.get_actor_location()
    yaw = lagoon.get_actor_rotation().yaw
    lagoon.set_editor_property("freeze", True)
    lagoon.set_editor_property("simulation_seconds", float(seconds))
    water = lagoon.get_component_by_class(ue.StaticMeshComponent)
    set_waves(ensure_mid(water), packed, omega, ratio, origin, yaw, seconds)
    for actor in world_actors:
        if not isinstance(actor, ue.StaticMeshActor):
            continue
        component = actor.static_mesh_component
        material = component.get_material(0)
        if not is_contact(material):
            continue
        mid = ensure_mid(component)
        set_waves(mid, packed, omega, ratio, origin, yaw, seconds)
        mid.set_scalar_parameter_value("ContactAmount", float(contact_amount))
    return packed, omega, ratio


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


def ensure_extra_cameras(actors_api, cameras):
    spawned = []
    for label, point, pitch, yaw, fov in EXTRA_CAMERAS:
        if label in cameras:
            continue
        location = ue.Vector(*(v * 100.0 for v in point))
        rotation = ue.Rotator(roll=0.0, pitch=pitch, yaw=yaw)
        camera = actors_api.spawn_actor_from_class(ue.CameraActor, location, rotation)
        camera.set_actor_label(label)
        camera.camera_component.set_editor_properties(
            dict(field_of_view=fov, constrain_aspect_ratio=False))
        cameras[label] = camera
        spawned.append(camera)
    return spawned


def scalar_or_none(material, name):
    try:
        return float(ue.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(material, name))
    except Exception:
        return None


def vector_or_none(material, name):
    try:
        colour = ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(material, name)
        return [colour.r, colour.g, colour.b, colour.a]
    except Exception:
        return None


def dump_baseline(world_actors, path, variation):
    lagoon = next(a for a in world_actors if isinstance(a, ue.LagoonSurface))
    profile = lagoon.get_editor_property("profile")
    waves = {}
    for slot in ("swell", "secondary", "cross_wave", "chop"):
        wave = profile.get_editor_property(slot)
        waves[slot] = {
            "amplitude_cm": float(wave.get_editor_property("amplitude_cm")),
            "wavelength_m": float(wave.get_editor_property("wavelength_m")),
            "period_seconds": float(wave.get_editor_property("period_seconds")),
            "direction_degrees": float(wave.get_editor_property("direction_degrees")),
            "phase_degrees": float(wave.get_editor_property("phase_degrees")),
        }
    materials = {}
    for actor in world_actors:
        if not isinstance(actor, ue.StaticMeshActor):
            continue
        material = actor.static_mesh_component.get_material(0)
        if material is None:
            continue
        name = material.get_name()
        if name in materials or not is_contact(material):
            continue
        materials[name] = {
            "parent": material_parent_name(material),
            "ContactAmount": scalar_or_none(material, "ContactAmount"),
            "WashReachCm": scalar_or_none(material, "WashReachCm"),
            "Irregularity": scalar_or_none(material, "Irregularity"),
            "GentleSlope": scalar_or_none(material, "GentleSlope"),
            "SteepSlope": scalar_or_none(material, "SteepSlope"),
            "ObstacleMode": scalar_or_none(material, "ObstacleMode"),
            "DryRoughness": scalar_or_none(material, "DryRoughness"),
            "WetRoughness": scalar_or_none(material, "WetRoughness"),
            "WetTint": vector_or_none(material, "WetTint"),
            "FoamColour": vector_or_none(material, "FoamColour"),
            "BaseWaterColour": vector_or_none(material, "BaseWaterColour"),
        }
    payload = {
        "map": command_value("LivingCoastMap", "/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain"),
        "horizontal_ratio": float(lagoon.get_editor_property("horizontal_ratio")),
        "amplitude_scale": float(lagoon.get_editor_property("amplitude_scale")),
        "wave_variation": variation,
        "profile": waves,
        "contact_materials": materials,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    ue.log(f"Wrote {path}")


def lagoon_variation(world_actors):
    lagoon = next(a for a in world_actors if isinstance(a, ue.LagoonSurface))
    try:
        return float(lagoon.get_editor_property("wave_variation"))
    except Exception:
        return 0.0


def main():
    map_path = command_value("LivingCoastMap", "/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain")
    folder_name = command_value("LivingCoastOut", "WaterLab_v08LivingCoast/baseline")
    motion = command_flag("LivingCoastMotion")
    output = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / folder_name
    output.mkdir(parents=True, exist_ok=True)
    if not ue.EditorLoadingAndSavingUtils.load_map(map_path):
        raise RuntimeError("Could not load " + map_path)
    actors_api = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = list(actors_api.get_all_level_actors())
    cameras = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
    spawned = ensure_extra_cameras(actors_api, cameras)
    world = ue.EditorLevelLibrary.get_editor_world()
    variation = lagoon_variation(actors)
    dump_baseline(actors, output / "parameters.json", variation)
    times = MOTION_TIMES if motion else STILL_TIMES
    views = MOTION_VIEWS if motion else STILL_VIEWS
    suffix = "motion" if motion else "contact"
    for seconds in times:
        publish(actors, seconds, 1.0, variation)
        for view in views:
            camera = cameras.get(view)
            if camera is None:
                raise RuntimeError("Missing camera " + view)
            path = output / f"{view}_t{seconds:.2f}_{suffix}.png"
            capture_view(world, camera, path)
            ue.log(f"Wrote {path}")
    for camera in spawned:
        actors_api.destroy_actor(camera)
    ue.log(f"Living coast captures written to {output}")


if __name__ == "__main__":
    main()
