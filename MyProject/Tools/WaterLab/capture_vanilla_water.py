"""Capture the vanilla Water baseline from named cameras."""
from pathlib import Path
import sys

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
VIEWS = (
    "Gameplay", "Low", "Overhead",
    "HorizonSouth", "HorizonEast", "HorizonNorth", "HorizonWest",
    "HorizonHigh", "DistantHorizon",
    "BeachGentle", "BeachCurved", "RockShore", "SteepCoast",
    "InletClose", "LakeClose",
    "Underwater", "UnderwaterUp",
    "BuoyancyOcean", "BuoyancyLake",
)


def capture_view(world, camera, path):
    location = camera.get_actor_location()
    rotation = camera.get_actor_rotation()
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    capture = actors.spawn_actor_from_class(ue.SceneCapture2D, location, rotation)
    capture.set_actor_location_and_rotation(location, rotation, False, True)
    component = capture.capture_component2d
    component.set_world_location_and_rotation(location, rotation, False, True)
    target = ue.RenderingLibrary.create_render_target2d(
        world, 1600, 900, ue.TextureRenderTargetFormat.RTF_RGBA8)
    component.set_editor_property("texture_target", target)
    component.set_editor_property("fov_angle", camera.camera_component.field_of_view)
    component.set_editor_property("capture_source", ue.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    component.set_editor_property(
        "primitive_render_mode", ue.SceneCapturePrimitiveRenderMode.PRM_RENDER_SCENE_PRIMITIVES)
    for _ in range(8):
        component.capture_scene()
    path.parent.mkdir(parents=True, exist_ok=True)
    ue.RenderingLibrary.export_render_target(world, target, str(path.parent), path.name)
    actors.destroy_actor(capture)


def main():
    output = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "capture"
    output.mkdir(parents=True, exist_ok=True)
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    cameras = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    for view in VIEWS:
        camera = cameras.get(view)
        if camera is None:
            raise RuntimeError("Missing camera " + view)
        path = output / f"{view}.png"
        capture_view(world, camera, path)
        ue.log(f"Wrote {path}")
    ue.log(f"Vanilla water captures written to {output}")


main()
