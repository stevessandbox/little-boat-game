"""Render walk and idle frames from the Prototype 17 rig. Does not remodel."""
from pathlib import Path

import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype17"
BLEND = SAVED / "source" / "BeachCrab17_Rig.blend"
OUT = SAVED / "previews" / "rig"
OUT.mkdir(parents=True, exist_ok=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    arm = bpy.data.objects.get("SKEL_Crab")
    mesh = bpy.data.objects.get("SM_Crab_Beach")
    if not arm or not mesh:
        raise RuntimeError("rig blend is missing mesh or armature")

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.view_settings.view_transform = "Standard"

    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 0.64
    cam.location = Vector((0.85, -0.75, 0.42)).normalized() * 1.55
    cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = Euler((0.7, 0.15, -0.5))
    scene.collection.objects.link(sun)

    shots = (
        ("walk", "A_Crab_Walk", (0, 6, 12, 18)),
        ("idle", "A_Crab_Idle", (0, 12, 24, 36)),
    )
    arm.animation_data_create()
    for prefix, action_name, frames in shots:
        action = bpy.data.actions.get(action_name)
        if not action:
            print("ACTIONS", [a.name for a in bpy.data.actions], flush=True)
            raise RuntimeError("missing action " + action_name)
        arm.animation_data.action = action
        for frame in frames:
            scene.frame_set(frame)
            scene.render.filepath = str(OUT / f"{prefix}_{frame:02d}.png")
            bpy.ops.render.render(write_still=True)
            print("PREVIEW", prefix, frame, flush=True)


if __name__ == "__main__":
    main()
