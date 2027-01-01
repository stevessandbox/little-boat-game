"""Rig the approved Prototype 17 crab. Does not remodel the mesh.

Adds a simple armature, weights the existing vertices, and authors a
looping sideways scuttle plus a quiet idle. Vertex colour and UVs stay.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype17"
SOURCE = SAVED / "source"
BLEND = SOURCE / "BeachCrab17.blend"
FPS = 24
WALK_FRAMES = 24
IDLE_FRAMES = 48

LEG_X = (-0.058, -0.020, 0.020, 0.058)


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def vertex_color(mesh, index):
    attr = mesh.color_attributes.get("Col")
    if attr is None:
        return (0.0, 0.0, 0.0, 1.0)
    if attr.domain == "POINT":
        return tuple(attr.data[index].color)
    # Corner colours: average the loops that use this vertex.
    acc = [0.0, 0.0, 0.0, 0.0]
    count = 0
    for poly in mesh.polygons:
        for li, vi in zip(poly.loop_indices, poly.vertices):
            if vi == index:
                col = attr.data[li].color
                acc[0] += col[0]
                acc[1] += col[1]
                acc[2] += col[2]
                acc[3] += col[3]
                count += 1
    if count:
        return tuple(c / count for c in acc)
    return (0.0, 0.0, 0.0, 1.0)


def add_bone(arm, name, head, tail, parent=None):
    bone = arm.edit_bones.new(name)
    bone.head = Vector(head)
    bone.tail = Vector(tail)
    bone.use_connect = False
    if parent:
        bone.parent = arm.edit_bones[parent]
    return bone


def build_armature():
    arm_data = bpy.data.armatures.new("SKEL_Crab")
    arm_obj = bpy.data.objects.new("SKEL_Crab", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    add_bone(arm_data, "root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.04))
    add_bone(arm_data, "body", (0.0, 0.0, 0.04), (0.0, 0.0, 0.10), "root")

    for side, tag in ((-1, "L"), (1, "R")):
        s = float(side)
        scale = 1.10 if side > 0 else 1.00
        lift = 0.008 if side > 0 else 0.0
        shoulder = (0.048, 0.082 * s, 0.050 + lift)
        wrist = (0.112 * scale, 0.136 * s, 0.056 + lift)
        palm = (0.156 * scale, 0.150 * s, 0.054 + lift)
        tip = (0.210 * scale, 0.150 * s, 0.056 + lift)
        add_bone(arm_data, f"claw_{tag}_arm", shoulder, wrist, "body")
        add_bone(arm_data, f"claw_{tag}_palm", wrist, palm, f"claw_{tag}_arm")
        add_bone(arm_data, f"claw_{tag}_tip", palm, tip, f"claw_{tag}_palm")
        add_bone(
            arm_data,
            f"stalk_{tag}",
            (0.052, 0.022 * s, 0.094),
            (0.074, 0.032 * s, 0.178),
            "body",
        )
        add_bone(
            arm_data,
            f"eye_{tag}",
            (0.074, 0.032 * s, 0.178),
            (0.080, 0.034 * s, 0.210),
            f"stalk_{tag}",
        )
        for i, x in enumerate(LEG_X):
            root = (x, 0.090 * s, 0.036)
            knee = (x + 0.008, 0.146 * s, 0.056)
            ankle = (x + 0.014, 0.168 * s, 0.022)
            foot = (x + 0.016, 0.180 * s, 0.002)
            add_bone(arm_data, f"leg_{tag}_{i}_a", root, knee, "body")
            add_bone(arm_data, f"leg_{tag}_{i}_b", knee, ankle, f"leg_{tag}_{i}_a")
            add_bone(arm_data, f"leg_{tag}_{i}_c", ankle, foot, f"leg_{tag}_{i}_b")

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def bone_segments(arm_obj):
    segs = []
    for bone in arm_obj.data.bones:
        segs.append((bone.name, bone.head_local.copy(), bone.tail_local.copy()))
    return segs


def dist_to_segment(p, a, b):
    ab = b - a
    denom = ab.length_squared
    if denom < 1e-10:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / denom))
    return (p - (a + ab * t)).length


def classify(co, color):
    r, g, b = color[0], color[1], color[2]
    if r > 0.45:
        side = "L" if co.y < 0.0 else "R"
        nearest = min(range(4), key=lambda i: abs(co.x - LEG_X[i]))
        return f"leg_{side}_{nearest}"
    if b > 0.45:
        return "claw_L" if co.y < 0.0 else "claw_R"
    if co.z > 0.11 and abs(co.y) > 0.012:
        return "stalk_L" if co.y < 0.0 else "stalk_R"
    return "body"


def weight_mesh(mesh_obj, arm_obj):
    mesh = mesh_obj.data
    segs = bone_segments(arm_obj)
    groups = {name: mesh_obj.vertex_groups.new(name=name) for name, _, _ in segs}

    for i, vert in enumerate(mesh.vertices):
        co = vert.co
        kind = classify(co, vertex_color(mesh, i))
        candidates = []
        for name, head, tail in segs:
            if kind == "body" and name in ("root", "body"):
                candidates.append((name, dist_to_segment(co, head, tail)))
            elif kind.startswith("leg_") and name.startswith(kind):
                candidates.append((name, dist_to_segment(co, head, tail)))
            elif kind.startswith("claw_") and name.startswith(kind):
                candidates.append((name, dist_to_segment(co, head, tail)))
            elif kind.startswith("stalk_") and (name.startswith(kind) or name.startswith(kind.replace("stalk", "eye"))):
                candidates.append((name, dist_to_segment(co, head, tail)))
        if not candidates:
            candidates = [("body", 0.0)]
        candidates.sort(key=lambda item: item[1])
        primary = candidates[0]
        secondary = candidates[1] if len(candidates) > 1 else None
        if secondary and secondary[1] < primary[1] + 0.018:
            w1 = 0.72
            groups[primary[0]].add([i], w1, "REPLACE")
            groups[secondary[0]].add([i], 1.0 - w1, "REPLACE")
        else:
            groups[primary[0]].add([i], 1.0, "REPLACE")

    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True


def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def key_all(arm_obj, frame):
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert("rotation_euler", frame=frame)
        pb.keyframe_insert("location", frame=frame)


def make_action(arm_obj, name, frames, poser):
    action = bpy.data.actions.new(name)
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = action
    reset_pose(arm_obj)
    for frame in range(frames + 1):
        bpy.context.scene.frame_set(frame)
        reset_pose(arm_obj)
        poser(arm_obj, frame / float(frames))
        key_all(arm_obj, frame)
    for fcurve in action.fcurves:
        for kp in fcurve.keyframe_points:
            kp.interpolation = "LINEAR"
    return action


def pose_walk(arm_obj, t):
    phase = t * math.tau
    body = arm_obj.pose.bones["body"]
    body.location.z = 0.006 * abs(math.sin(phase * 2.0))
    body.rotation_euler.x = 0.03 * math.sin(phase * 2.0)

    for side, tag, side_phase in ((-1, "L", 0.0), (1, "R", 0.5)):
        for i in range(4):
            local = phase + (i * 0.25 + side_phase) * math.tau
            swing = math.sin(local)
            lift = max(0.0, math.sin(local))
            a = arm_obj.pose.bones[f"leg_{tag}_{i}_a"]
            b = arm_obj.pose.bones[f"leg_{tag}_{i}_b"]
            c = arm_obj.pose.bones[f"leg_{tag}_{i}_c"]
            # Sideways scuttle: swing along Y, lift in Z. Keep the cycle readable.
            a.rotation_euler.x = 0.55 * swing
            a.rotation_euler.z = side * (0.42 * swing)
            a.rotation_euler.y = side * (0.62 * lift)
            b.rotation_euler.y = side * (-0.70 * lift + 0.12)
            c.rotation_euler.y = side * (0.32 * lift)

        claw_wave = math.sin(phase + (0.0 if tag == "L" else 1.2))
        arm_obj.pose.bones[f"claw_{tag}_arm"].rotation_euler.z = side * (0.06 * claw_wave)
        arm_obj.pose.bones[f"claw_{tag}_palm"].rotation_euler.y = 0.05 * claw_wave
        arm_obj.pose.bones[f"stalk_{tag}"].rotation_euler.x = 0.05 * math.sin(phase * 0.5 + side)
        arm_obj.pose.bones[f"stalk_{tag}"].rotation_euler.z = 0.04 * math.sin(phase + side)


def pose_idle(arm_obj, t):
    phase = t * math.tau
    body = arm_obj.pose.bones["body"]
    body.location.z = 0.002 * math.sin(phase)
    for side, tag in ((-1, "L"), (1, "R")):
        arm_obj.pose.bones[f"stalk_{tag}"].rotation_euler.x = 0.04 * math.sin(phase + side * 0.4)
        arm_obj.pose.bones[f"stalk_{tag}"].rotation_euler.z = 0.03 * math.sin(phase * 0.5 + side)
        arm_obj.pose.bones[f"claw_{tag}_arm"].rotation_euler.z = side * (0.025 * math.sin(phase + side))
        arm_obj.pose.bones[f"claw_{tag}_palm"].rotation_euler.y = 0.02 * math.sin(phase * 0.5)


def prepare_bind_pose(mesh_obj, arm_obj):
    """Keep the approved rest pose as the bind pose. Do not remodel."""
    bpy.ops.object.mode_set(mode="OBJECT")
    reset_pose(arm_obj)
    mesh_obj.location = (0.0, 0.0, 0.0)
    mesh_obj.rotation_euler = (0.0, 0.0, 0.0)
    mesh_obj.scale = (1.0, 1.0, 1.0)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)
    arm_obj.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    select_only(arm_obj)
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    reset_pose(arm_obj)


def export_fbx(mesh_obj, arm_obj, path, bake):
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
        bake_anim=bake,
        bake_anim_use_all_actions=bake,
        bake_anim_use_nla_strips=False,
        bake_anim_step=1.0,
        bake_anim_simplify_factor=0.0,
        armature_nodetype="NULL",
    )


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    mesh_obj = bpy.data.objects.get("SM_Crab_Beach")
    if mesh_obj is None:
        meshes = [o for o in bpy.data.objects if o.type == "MESH"]
        if not meshes:
            raise RuntimeError("approved crab mesh is missing")
        mesh_obj = meshes[0]
        mesh_obj.name = "SM_Crab_Beach"

    for obj in list(bpy.data.objects):
        if obj.type == "ARMATURE":
            bpy.data.objects.remove(obj, do_unlink=True)

    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = 0
    scene.frame_end = IDLE_FRAMES

    arm_obj = build_armature()
    select_only(mesh_obj)
    weight_mesh(mesh_obj, arm_obj)
    prepare_bind_pose(mesh_obj, arm_obj)

    walk = make_action(arm_obj, "A_Crab_Walk", WALK_FRAMES, pose_walk)
    idle = make_action(arm_obj, "A_Crab_Idle", IDLE_FRAMES, pose_idle)
    walk.use_fake_user = True
    idle.use_fake_user = True
    arm_obj.animation_data.action = idle
    bpy.context.scene.frame_set(0)

    export_fbx(mesh_obj, arm_obj, SOURCE / "SK_Crab_Beach.fbx", True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / "BeachCrab17_Rig.blend"))

    report = {
        "bones": [b.name for b in arm_obj.data.bones],
        "bone_count": len(arm_obj.data.bones),
        "verts": len(mesh_obj.data.vertices),
        "groups": [g.name for g in mesh_obj.vertex_groups],
        "actions": [walk.name, idle.name],
        "walk_frames": WALK_FRAMES,
        "idle_frames": IDLE_FRAMES,
        "fps": FPS,
    }
    (SOURCE / "rig_manifest.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("CRAB17RIG", json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
