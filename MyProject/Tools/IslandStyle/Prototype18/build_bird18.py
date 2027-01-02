"""Blender 4.5: stylised shore bird for Prototype 18.

Authored about 0.22 m tall, beak toward +X, feet on Z = 0.
ShoreBird Size 22 draws the mesh at about 22 cm.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype18"
SOURCE = SAVED / "source"
PREVIEW = SAVED / "previews"
SOURCE.mkdir(parents=True, exist_ok=True)
PREVIEW.mkdir(parents=True, exist_ok=True)

FPS = 24
IDLE_FRAMES = 48
HOP_FRAMES = 16
FLY_FRAMES = 12
TAKEOFF_FRAMES = 12
LAND_FRAMES = 12


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.armatures, bpy.data.actions, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            block.remove(item)


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def add_uv_sphere(name, loc, scale, segments=12, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def add_cone(name, loc, scale, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=1.0, radius2=0.12, depth=2.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return obj


def add_cylinder(name, loc, scale, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.0, depth=2.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return obj


def paint_mesh(obj):
    mesh = obj.data
    if "Col" not in mesh.color_attributes:
        mesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="POINT")
    col = mesh.color_attributes["Col"]
    for i, v in enumerate(mesh.vertices):
        p = v.co
        # Body cream-sand, wings slate, head warmer, beak dark, legs ochre.
        if p.x > 0.085 and p.z > 0.145:
            c = (0.18, 0.14, 0.10, 1.0)
        elif p.z > 0.155:
            c = (0.78, 0.62, 0.42, 1.0)
        elif abs(p.y) > 0.035 and p.z > 0.08:
            c = (0.42, 0.48, 0.52, 1.0)
        elif p.z < 0.055:
            c = (0.62, 0.42, 0.22, 1.0)
        elif p.x < -0.05:
            c = (0.50, 0.46, 0.40, 1.0)
        else:
            c = (0.86, 0.78, 0.62, 1.0)
        shade = 0.92 + 0.08 * math.sin(p.x * 40.0 + p.z * 18.0)
        col.data[i].color = (c[0] * shade, c[1] * shade, c[2] * shade, 1.0)


def join_bird():
    parts = []
    parts.append(add_uv_sphere("body", (0.00, 0.00, 0.098), (0.078, 0.040, 0.046)))
    parts.append(add_uv_sphere("breast", (0.034, 0.00, 0.090), (0.042, 0.034, 0.036)))
    parts.append(add_uv_sphere("neck", (0.048, 0.00, 0.132), (0.022, 0.018, 0.028)))
    parts.append(add_uv_sphere("head", (0.068, 0.00, 0.162), (0.030, 0.025, 0.027)))
    parts.append(add_cone("beak", (0.104, 0.00, 0.158), (0.009, 0.007, 0.020), (0.0, math.radians(90), 0.0)))
    parts.append(add_uv_sphere("eye_l", (0.076, -0.018, 0.168), (0.006, 0.005, 0.006), 8, 6))
    parts.append(add_uv_sphere("eye_r", (0.076, 0.018, 0.168), (0.006, 0.005, 0.006), 8, 6))
    parts.append(add_uv_sphere("wing_l", (-0.006, -0.038, 0.104), (0.062, 0.014, 0.026)))
    parts.append(add_uv_sphere("wing_r", (-0.006, 0.038, 0.104), (0.062, 0.014, 0.026)))
    parts.append(add_uv_sphere("tail", (-0.086, 0.00, 0.104), (0.040, 0.016, 0.012)))
    parts.append(add_cylinder("leg_l", (0.008, -0.014, 0.040), (0.005, 0.005, 0.030)))
    parts.append(add_cylinder("leg_r", (0.008, 0.014, 0.040), (0.005, 0.005, 0.030)))
    parts.append(add_uv_sphere("foot_l", (0.018, -0.014, 0.008), (0.018, 0.008, 0.005), 8, 6))
    parts.append(add_uv_sphere("foot_r", (0.018, 0.014, 0.008), (0.018, 0.008, 0.005), 8, 6))

    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    bird = bpy.context.active_object
    bird.name = "SK_ShoreBird"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Sit feet on Z = 0 and keep the illustrated bird about 22 cm tall.
    min_z = min(v.co.z for v in bird.data.vertices)
    for v in bird.data.vertices:
        v.co.z -= min_z
    max_z = max(v.co.z for v in bird.data.vertices)
    scale = 0.22 / max(max_z, 0.01)
    for v in bird.data.vertices:
        v.co *= scale
    bird.data.update()

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=66.0, island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    paint_mesh(bird)
    mat = bpy.data.materials.new("BirdPreview")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Col"
    links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bird.data.materials.append(mat)
    return bird


def add_bone(arm, name, head, tail, parent=None):
    bone = arm.edit_bones.new(name)
    bone.head = Vector(head)
    bone.tail = Vector(tail)
    bone.use_connect = False
    if parent:
        bone.parent = arm.edit_bones[parent]
    return bone


def build_armature():
    arm_data = bpy.data.armatures.new("SKEL_ShoreBird")
    arm_obj = bpy.data.objects.new("SKEL_ShoreBird", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    add_bone(arm_data, "root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.03))
    add_bone(arm_data, "body", (0.00, 0.0, 0.07), (0.03, 0.0, 0.11), "root")
    add_bone(arm_data, "neck", (0.04, 0.0, 0.12), (0.055, 0.0, 0.150), "body")
    add_bone(arm_data, "head", (0.055, 0.0, 0.155), (0.082, 0.0, 0.168), "neck")
    add_bone(arm_data, "beak", (0.082, 0.0, 0.160), (0.112, 0.0, 0.156), "head")
    add_bone(arm_data, "tail", (-0.04, 0.0, 0.10), (-0.10, 0.0, 0.102), "body")
    add_bone(arm_data, "wing_l", (0.00, -0.02, 0.105), (-0.01, -0.07, 0.105), "body")
    add_bone(arm_data, "wing_l_tip", (-0.01, -0.07, 0.105), (-0.02, -0.11, 0.100), "wing_l")
    add_bone(arm_data, "wing_r", (0.00, 0.02, 0.105), (-0.01, 0.07, 0.105), "body")
    add_bone(arm_data, "wing_r_tip", (-0.01, 0.07, 0.105), (-0.02, 0.11, 0.100), "wing_r")
    add_bone(arm_data, "thigh_l", (0.005, -0.014, 0.055), (0.006, -0.014, 0.032), "body")
    add_bone(arm_data, "shin_l", (0.006, -0.014, 0.032), (0.010, -0.014, 0.012), "thigh_l")
    add_bone(arm_data, "foot_l", (0.010, -0.014, 0.012), (0.028, -0.014, 0.006), "shin_l")
    add_bone(arm_data, "thigh_r", (0.005, 0.014, 0.055), (0.006, 0.014, 0.032), "body")
    add_bone(arm_data, "shin_r", (0.006, 0.014, 0.032), (0.010, 0.014, 0.012), "thigh_r")
    add_bone(arm_data, "foot_r", (0.010, 0.014, 0.012), (0.028, 0.014, 0.006), "shin_r")
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def weight_mesh(mesh_obj, arm_obj):
    mesh_obj.vertex_groups.clear()
    bones = [b.name for b in arm_obj.data.bones]
    for name in bones:
        mesh_obj.vertex_groups.new(name=name)
    heads = {b.name: arm_obj.matrix_world @ b.head_local for b in arm_obj.data.bones}
    tails = {b.name: arm_obj.matrix_world @ b.tail_local for b in arm_obj.data.bones}

    def dist_to_bone(p, name):
        a, b = heads[name], tails[name]
        ab = b - a
        t = 0.0 if ab.length_squared < 1e-8 else max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        return (p - (a + ab * t)).length

    for i, v in enumerate(mesh_obj.data.vertices):
        p = mesh_obj.matrix_world @ v.co
        ranked = sorted(((dist_to_bone(p, name), name) for name in bones), key=lambda x: x[0])[:3]
        total = 0.0
        weights = []
        for d, name in ranked:
            w = 1.0 / max(d, 0.004) ** 2
            weights.append((name, w))
            total += w
        for name, w in weights:
            mesh_obj.vertex_groups[name].add([i], w / total, "REPLACE")

    select_only(mesh_obj)
    mesh_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type="ARMATURE_NAME")
    mod = mesh_obj.modifiers.get("Armature") or mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True


def reset_pose(arm_obj):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
    bpy.ops.object.mode_set(mode="OBJECT")


def key_pose(arm_obj, frame):
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)
        pb.keyframe_insert(data_path="location", frame=frame)


def set_rot(arm_obj, name, xyz):
    pb = arm_obj.pose.bones[name]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = xyz


def pose_idle(arm_obj, t):
    reset_pose(arm_obj)
    bob = math.sin(t * math.tau) * 0.04
    look = math.sin(t * math.tau * 0.5) * 0.18
    set_rot(arm_obj, "body", (bob, 0.0, 0.0))
    set_rot(arm_obj, "neck", (0.04 + bob, 0.0, look * 0.4))
    set_rot(arm_obj, "head", (0.02, 0.0, look))
    set_rot(arm_obj, "tail", (0.05 * math.sin(t * math.tau + 0.6), 0.0, 0.0))
    set_rot(arm_obj, "wing_l", (0.04, 0.0, 0.08))
    set_rot(arm_obj, "wing_r", (0.04, 0.0, -0.08))


def pose_hop(arm_obj, t):
    reset_pose(arm_obj)
    swing = math.sin(t * math.tau)
    lift = abs(math.sin(t * math.tau))
    set_rot(arm_obj, "body", (-0.08 + lift * 0.10, 0.0, 0.0))
    set_rot(arm_obj, "thigh_l", (swing * 0.45, 0.0, 0.0))
    set_rot(arm_obj, "thigh_r", (-swing * 0.45, 0.0, 0.0))
    set_rot(arm_obj, "shin_l", (-abs(swing) * 0.35, 0.0, 0.0))
    set_rot(arm_obj, "shin_r", (-abs(swing) * 0.35, 0.0, 0.0))
    set_rot(arm_obj, "head", (0.06, 0.0, 0.0))
    set_rot(arm_obj, "wing_l", (0.10, 0.0, 0.12))
    set_rot(arm_obj, "wing_r", (0.10, 0.0, -0.12))


def pose_fly(arm_obj, t):
    reset_pose(arm_obj)
    flap = math.sin(t * math.tau)
    set_rot(arm_obj, "body", (-0.18, 0.0, 0.0))
    set_rot(arm_obj, "wing_l", (0.0, flap * 0.85, 0.55 + flap * 0.25))
    set_rot(arm_obj, "wing_r", (0.0, -flap * 0.85, -0.55 - flap * 0.25))
    set_rot(arm_obj, "wing_l_tip", (0.0, flap * 0.35, 0.20))
    set_rot(arm_obj, "wing_r_tip", (0.0, -flap * 0.35, -0.20))
    set_rot(arm_obj, "thigh_l", (0.7, 0.0, 0.0))
    set_rot(arm_obj, "thigh_r", (0.7, 0.0, 0.0))
    set_rot(arm_obj, "tail", (0.12, 0.0, math.sin(t * math.tau) * 0.08))
    set_rot(arm_obj, "head", (0.08, 0.0, 0.0))


def pose_takeoff(arm_obj, t):
    reset_pose(arm_obj)
    crouch = 1.0 - t
    flap = math.sin(t * math.pi)
    set_rot(arm_obj, "body", (-0.05 - t * 0.16, 0.0, 0.0))
    set_rot(arm_obj, "thigh_l", (crouch * 0.4, 0.0, 0.0))
    set_rot(arm_obj, "thigh_r", (crouch * 0.4, 0.0, 0.0))
    set_rot(arm_obj, "wing_l", (0.0, flap * 0.9, 0.2 + t * 0.5))
    set_rot(arm_obj, "wing_r", (0.0, -flap * 0.9, -0.2 - t * 0.5))
    set_rot(arm_obj, "head", (0.1, 0.0, 0.0))


def pose_land(arm_obj, t):
    reset_pose(arm_obj)
    brake = 1.0 - t
    set_rot(arm_obj, "body", (0.12 * brake - 0.04, 0.0, 0.0))
    set_rot(arm_obj, "wing_l", (0.0, 0.2 * brake, 0.7 * brake + 0.08))
    set_rot(arm_obj, "wing_r", (0.0, -0.2 * brake, -0.7 * brake - 0.08))
    set_rot(arm_obj, "thigh_l", (-0.15 * brake, 0.0, 0.0))
    set_rot(arm_obj, "thigh_r", (-0.15 * brake, 0.0, 0.0))
    set_rot(arm_obj, "head", (-0.04, 0.0, 0.0))


def make_action(arm_obj, name, frames, poser, loop=True):
    action = bpy.data.actions.new(name)
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = action
    for f in range(frames + 1):
        t = f / float(frames)
        poser(arm_obj, t if loop else min(t, 1.0))
        key_pose(arm_obj, f)
    action.use_fake_user = True
    return action


def export_fbx(mesh_obj, arm_obj, path):
    bpy.ops.object.mode_set(mode="OBJECT")
    reset_pose(arm_obj)
    bpy.context.scene.frame_set(0)
    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="OFF",
        use_tspace=False,
        bake_space_transform=False,
        add_leaf_bones=False,
        use_armature_deform_only=True,
        colors_type="LINEAR",
        prioritize_active_color=True,
        bake_anim=True,
        bake_anim_use_all_actions=True,
        bake_anim_use_nla_strips=False,
        bake_anim_step=1.0,
        bake_anim_simplify_factor=0.0,
        armature_nodetype="NULL",
    )


def write_textures():
    # Simple illustrated albedo and roughness. The mesh also keeps vertex colour.
    w = h = 1024
    albedo = bpy.data.images.new("T_Bird_Albedo", w, h)
    rough = bpy.data.images.new("T_Bird_Rough", w, h)
    pix_a = [0.0] * (w * h * 4)
    pix_r = [0.0] * (w * h * 4)
    for y in range(h):
        for x in range(w):
            i = (y * w + x) * 4
            n = 0.5 + 0.5 * math.sin(x * 0.07) * math.cos(y * 0.05)
            pix_a[i:i + 4] = (0.78 + 0.08 * n, 0.70 + 0.06 * n, 0.56 + 0.04 * n, 1.0)
            r = 0.62 + 0.08 * n
            pix_r[i:i + 4] = (r, r, r, 1.0)
    albedo.pixels = pix_a
    rough.pixels = pix_r
    albedo.filepath_raw = str(SOURCE / "T_Bird_Albedo.png")
    rough.filepath_raw = str(SOURCE / "T_Bird_Rough.png")
    albedo.file_format = "PNG"
    rough.file_format = "PNG"
    albedo.save()
    rough.save()


def preview(mesh_obj):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 600
    scene.render.filepath = str(PREVIEW / "bird_side.png")
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0.38, -0.34, 0.18)
    cam.rotation_euler = (math.radians(74), 0.0, math.radians(50))
    scene.camera = cam
    light_data = bpy.data.lights.new("Key", "SUN")
    light = bpy.data.objects.new("Key", light_data)
    scene.collection.objects.link(light)
    light.rotation_euler = (math.radians(50), 0.0, math.radians(30))
    bpy.ops.render.render(write_still=True)


def main():
    clear_scene()
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = 0
    scene.frame_end = IDLE_FRAMES
    bird = join_bird()
    arm = build_armature()
    weight_mesh(bird, arm)
    idle = make_action(arm, "A_Bird_Idle", IDLE_FRAMES, pose_idle, True)
    hop = make_action(arm, "A_Bird_Hop", HOP_FRAMES, pose_hop, True)
    fly = make_action(arm, "A_Bird_Fly", FLY_FRAMES, pose_fly, True)
    takeoff = make_action(arm, "A_Bird_Takeoff", TAKEOFF_FRAMES, pose_takeoff, False)
    land = make_action(arm, "A_Bird_Land", LAND_FRAMES, pose_land, False)
    arm.animation_data.action = idle
    write_textures()
    export_fbx(bird, arm, SOURCE / "SK_ShoreBird.fbx")
    preview(bird)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / "ShoreBird18.blend"))
    report = {
        "bones": [b.name for b in arm.data.bones],
        "verts": len(bird.data.vertices),
        "height_m": max(v.co.z for v in bird.data.vertices),
        "actions": [idle.name, hop.name, fly.name, takeoff.name, land.name],
        "fps": FPS,
    }
    (SOURCE / "bird_manifest.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("BIRD18", json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
