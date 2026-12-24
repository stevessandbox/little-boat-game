"""Capture the sailor inspection cameras to Saved/SailorPrototype."""

import os
import unreal

MAP_PATH = "/Game/SailorPrototype/L_SailorPrototype"
OUT = os.path.join(unreal.Paths.project_saved_dir(), "SailorPrototype")
VIEWS = ("Front", "Side", "ThreeQuarter", "Back", "Face")


def main():
    os.makedirs(OUT, exist_ok=True)
    if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)

    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cameras = {actor.get_actor_label(): actor for actor in actor_sub.get_all_level_actors()
               if isinstance(actor, unreal.CameraActor)}
    world = unreal.EditorLevelLibrary.get_editor_world()

    for view in VIEWS:
        camera = cameras.get(view)
        if camera is None:
            raise RuntimeError("Missing camera " + view)
        location = camera.get_actor_location()
        rotation = camera.get_actor_rotation()
        capture = actor_sub.spawn_actor_from_class(unreal.SceneCapture2D, location, rotation)
        capture.set_actor_location_and_rotation(location, rotation, False, True)
        component = capture.capture_component2d
        component.set_world_location_and_rotation(location, rotation, False, True)
        target = unreal.RenderingLibrary.create_render_target2d(world, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8)
        component.set_editor_property("texture_target", target)
        component.set_editor_property("fov_angle", camera.camera_component.field_of_view)
        component.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        component.set_editor_property("primitive_render_mode", unreal.SceneCapturePrimitiveRenderMode.PRM_RENDER_SCENE_PRIMITIVES)
        component.capture_scene()
        component.capture_scene()
        component.capture_scene()
        path = os.path.join(OUT, view + ".png")
        unreal.RenderingLibrary.export_render_target(world, target, OUT, view + ".png")
        actor_sub.destroy_actor(capture)
        unreal.log("Wrote %s loc=%s rot=%s" % (path, location, rotation))

    unreal.log("Sailor captures written to " + OUT)


main()
