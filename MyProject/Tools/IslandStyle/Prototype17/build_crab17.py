"""Blender 4.5: illustrated 3D beach crab for Prototype 17.

Authored about 0.32 m wide, eyes toward +X, feet on Z = 0.
LandWildlife Size 64 draws the mesh at about 64 cm.
Static mesh only. Vertex colour keeps the existing walk contract:
R leg, G phase, B claw.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype17"
SOURCE = SAVED / "source"
PREVIEW = SAVED / "previews"
SOURCE.mkdir(parents=True, exist_ok=True)
PREVIEW.mkdir(parents=True, exist_ok=True)

TEX = 2048
REGIONS = ("shell", "belly", "claw", "tip", "eye", "stalk", "leg")


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            block.remove(item)


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def new_mesh(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def paint_group(obj, group, color):
    vg = obj.vertex_groups.new(name=group)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    attr = obj.data.color_attributes.get("Col")
    if attr is None:
        attr = obj.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i in range(len(obj.data.vertices)):
        attr.data[i].color = (*color, 1.0)
    return obj


def shade(obj, smooth=True):
    obj.data.polygons.foreach_set("use_smooth", [smooth] * len(obj.data.polygons))
    obj.data.update()
    return obj


def apply_mesh(obj):
    select_only(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def ellipsoid(name, loc, radii, segs=16, rings=10, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = radii
    obj.rotation_euler = rot
    obj.location = loc
    return apply_mesh(obj)


def tube(name, a, b, r0, r1, n=7):
    a, b = Vector(a), Vector(b)
    direction = b - a
    length = max(direction.length, 1e-5)
    bm = bmesh.new()
    rings = []
    for t, radius in ((0.0, r0), (1.0, r1)):
        ring = []
        for i in range(n):
            ang = i / n * math.tau
            ring.append(bm.verts.new((math.cos(ang) * radius, math.sin(ang) * radius, t * length)))
        rings.append(ring)
    bm.verts.ensure_lookup_table()
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[1])
    obj = new_mesh(name, bm)
    quat = direction.normalized().to_track_quat("Z", "Y")
    obj.matrix_world = Matrix.Translation(a) @ quat.to_matrix().to_4x4()
    bpy.context.view_layer.update()
    return apply_mesh(obj)


def jagged_shell():
    bm = bmesh.new()
    segs = 36
    rings_spec = [
        (0.100, 0.018, 0.016, 0.00),
        (0.094, 0.050, 0.046, 0.03),
        (0.084, 0.080, 0.076, 0.06),
        (0.070, 0.100, 0.098, 0.10),
        (0.056, 0.114, 0.114, 0.16),
        (0.046, 0.120, 0.122, 0.24),
        (0.036, 0.108, 0.110, 0.12),
        (0.028, 0.082, 0.080, 0.02),
    ]
    rings = []
    for z, rx, ry, jag in rings_spec:
        ring = []
        for i in range(segs):
            ang = i / segs * math.tau
            spike = 0.42 + 0.58 * max(0.0, math.cos(9.0 * ang)) ** 1.35
            front = 0.90 + 0.10 * math.cos(ang)
            x = math.cos(ang) * rx * front * (1.0 + jag * spike)
            y = math.sin(ang) * ry * (1.0 + jag * spike)
            zz = z + 0.010 * jag * spike
            ring.append(bm.verts.new((x, y, zz)))
        rings.append(ring)
    top = bm.verts.new((0.0, 0.0, 0.106))
    bot = bm.verts.new((0.0, 0.0, 0.024))
    bm.verts.ensure_lookup_table()
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((top, rings[0][i], rings[0][j]))
        bm.faces.new((bot, rings[-1][j], rings[-1][i]))
    for r in range(len(rings) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((rings[r][i], rings[r + 1][i], rings[r + 1][j], rings[r][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return shade(paint_group(new_mesh("Shell", bm), "shell", (0.0, 0.0, 0.0)))


def shell_bumps():
    bumps = [
        ((-0.036, 0.000, 0.102), (0.017, 0.016, 0.012)),
        ((-0.010, 0.040, 0.098), (0.014, 0.013, 0.010)),
        ((-0.010, -0.040, 0.098), (0.014, 0.013, 0.010)),
        ((0.024, 0.030, 0.096), (0.013, 0.012, 0.009)),
        ((0.024, -0.030, 0.096), (0.013, 0.012, 0.009)),
        ((0.048, 0.000, 0.092), (0.012, 0.012, 0.009)),
        ((-0.058, 0.032, 0.090), (0.012, 0.011, 0.008)),
        ((-0.058, -0.032, 0.090), (0.012, 0.011, 0.008)),
        ((-0.026, 0.060, 0.080), (0.011, 0.010, 0.008)),
        ((-0.026, -0.060, 0.080), (0.011, 0.010, 0.008)),
        ((0.006, 0.000, 0.108), (0.011, 0.010, 0.008)),
        ((0.034, 0.052, 0.078), (0.010, 0.009, 0.007)),
        ((0.034, -0.052, 0.078), (0.010, 0.009, 0.007)),
    ]
    objs = []
    for i, (loc, rad) in enumerate(bumps):
        objs.append(shade(paint_group(ellipsoid(f"Bump{i}", loc, rad, 10, 7), "shell", (0.0, 0.0, 0.0))))
    return objs


def underside():
    objs = []
    belly = ellipsoid("Belly", (0.010, 0.0, 0.028), (0.086, 0.078, 0.024), 16, 8)
    objs.append(shade(paint_group(belly, "belly", (0.0, 0.0, 0.0))))
    plates = [
        ((0.028, 0.0, 0.022), (0.068, 0.060, 0.010)),
        ((0.006, 0.0, 0.016), (0.058, 0.054, 0.008)),
        ((-0.014, 0.0, 0.012), (0.048, 0.046, 0.007)),
    ]
    for i, (loc, rad) in enumerate(plates):
        objs.append(shade(paint_group(ellipsoid(f"Plate{i}", loc, rad, 14, 6), "belly", (0.0, 0.0, 0.0))))
    return objs


def make_claw(side, scale=1.0, lift=0.0):
    objs = []
    s = float(side)
    shoulder = (0.048, 0.082 * s, 0.050 + lift)
    wrist = (0.112 * scale, 0.136 * s, 0.056 + lift)
    palm_c = (0.156 * scale, 0.150 * s, 0.054 + lift)
    arm = tube(f"Arm{side}", shoulder, wrist, 0.028 * scale, 0.024 * scale, 8)
    objs.append(shade(paint_group(arm, "claw", (0.12, 0.18, 1.0))))
    palm = ellipsoid(
        f"Palm{side}",
        palm_c,
        (0.058 * scale, 0.040 * scale, 0.034 * scale),
        14,
        9,
        rot=(0.0, 0.0, math.radians(20.0 * s)),
    )
    objs.append(shade(paint_group(palm, "claw", (0.08, 0.16, 1.0))))
    upper = ellipsoid(
        f"Upper{side}",
        (0.210 * scale, 0.132 * s, 0.078 + lift),
        (0.052 * scale, 0.017 * scale, 0.016 * scale),
        12,
        8,
        rot=(math.radians(-10.0 * s), math.radians(-26.0), math.radians(-18.0 * s)),
    )
    objs.append(shade(paint_group(upper, "tip", (0.05, 0.12, 1.0))))
    lower = ellipsoid(
        f"Lower{side}",
        (0.206 * scale, 0.168 * s, 0.036 + lift),
        (0.050 * scale, 0.016 * scale, 0.015 * scale),
        12,
        8,
        rot=(math.radians(12.0 * s), math.radians(22.0), math.radians(16.0 * s)),
    )
    objs.append(shade(paint_group(lower, "tip", (0.05, 0.12, 1.0))))
    return objs


def make_leg(side, index, x):
    objs = []
    s = float(side)
    phase = (index * 0.25 + (0.5 if side > 0 else 0.0)) % 1.0
    color = (1.0, phase, 0.0)
    root = (x, 0.090 * s, 0.036)
    knee = (x + 0.008, 0.146 * s, 0.056)
    ankle = (x + 0.014, 0.168 * s, 0.022)
    foot = (x + 0.016, 0.180 * s, 0.002)
    segs = (
        (root, knee, 0.017, 0.014, 6),
        (knee, ankle, 0.014, 0.011, 6),
        (ankle, foot, 0.011, 0.004, 5),
    )
    for n, (a, b, r0, r1, sides) in enumerate(segs):
        objs.append(shade(paint_group(tube(f"Leg{side}_{index}_{n}", a, b, r0, r1, sides), "leg", color), False))
    return objs


def make_eyes(side):
    objs = []
    s = float(side)
    stalk = tube(
        f"Stalk{side}",
        (0.052, 0.022 * s, 0.094),
        (0.074, 0.032 * s, 0.178),
        0.013,
        0.011,
        8,
    )
    objs.append(shade(paint_group(stalk, "stalk", (0.0, 0.0, 0.0))))
    eye = ellipsoid(f"Eye{side}", (0.080, 0.034 * s, 0.194), (0.023, 0.023, 0.025), 12, 10)
    objs.append(shade(paint_group(eye, "eye", (0.0, 0.0, 0.0))))
    return objs


def join_all(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    crab = bpy.context.active_object
    crab.name = "SM_Crab_Beach"
    select_only(crab)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    min_z = min(v.co.z for v in crab.data.vertices)
    if min_z < 0.0:
        for v in crab.data.vertices:
            v.co.z -= min_z
        crab.data.update()
    return crab


def region_of(obj, vert_index):
    best, weight = "shell", 0.0
    for item in obj.data.vertices[vert_index].groups:
        name = obj.vertex_groups[item.group].name
        if item.weight > weight:
            best, weight = name, item.weight
    return best if best in REGIONS else "shell"


def hash_noise(x, y, seed):
    n = math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453
    return n - math.floor(n)


def paint_pixel(region, pos, nrm):
    x, y, z = pos
    mottling = (
        0.55 * hash_noise(x * 38.0, y * 38.0, 1.2)
        + 0.30 * hash_noise(x * 91.0, z * 77.0, 2.4)
        + 0.15 * hash_noise(y * 64.0, z * 51.0, 3.1)
    )
    speck = hash_noise(x * 140.0, y * 140.0, 4.8)
    cavity = max(0.0, 1.0 - nrm[2]) * 0.18
    if region == "eye":
        col = np.array([0.06, 0.035, 0.03])
        rough = 0.16
    elif region == "stalk":
        col = np.array([0.72, 0.38, 0.22]) * (0.88 + 0.18 * mottling)
        rough = 0.48
    elif region == "tip":
        cream = np.array([0.93, 0.82, 0.62])
        warm = np.array([0.86, 0.58, 0.36])
        t = min(1.0, max(0.0, (x - 0.16) / 0.07))
        col = warm * (1.0 - t) + cream * t
        col *= 0.92 + 0.10 * mottling
        rough = 0.40
    elif region == "claw":
        col = np.array([0.86, 0.30, 0.12]) * (0.78 + 0.34 * mottling)
        col = col * (1.0 - cavity) + np.array([0.42, 0.12, 0.06]) * cavity
        rough = 0.46
    elif region == "belly":
        band = 0.5 + 0.5 * math.sin(x * 90.0)
        col = np.array([0.90, 0.74, 0.52]) * (0.88 + 0.14 * mottling)
        col *= 0.92 + 0.08 * band
        rough = 0.58
    elif region == "leg":
        col = np.array([0.70, 0.22, 0.10]) * (0.80 + 0.28 * mottling)
        rough = 0.52
    else:
        deep = np.array([0.62, 0.16, 0.08])
        mid = np.array([0.86, 0.28, 0.11])
        hot = np.array([0.96, 0.46, 0.16])
        col = deep * (1.0 - mottling) + mid * mottling
        if speck > 0.78:
            col = col * 0.55 + hot * 0.45
        rim = max(0.0, math.sqrt(x * x + y * y) - 0.08) / 0.05
        col = col * (1.0 - 0.28 * min(rim, 1.0))
        col = col * (1.0 - cavity) + deep * cavity
        rough = 0.54
    return np.clip(col, 0.0, 1.0), rough


def dilate(pixels, mask, steps=28):
    out = pixels.copy()
    filled = mask.copy()
    for _ in range(steps):
        nxt = filled.copy()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            shifted = np.roll(np.roll(out, dy, axis=0), dx, axis=1)
            src = np.roll(np.roll(filled, dy, axis=0), dx, axis=1)
            take = (~filled) & src
            out[take] = shifted[take]
            nxt[take] = True
        filled = nxt
    return out


def rasterize(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    uv_layer = mesh.uv_layers.active.data
    albedo = np.zeros((TEX, TEX, 4), np.float32)
    rough = np.zeros((TEX, TEX, 4), np.float32)
    mask = np.zeros((TEX, TEX), bool)
    albedo[..., 3] = 1.0
    rough[..., 3] = 1.0
    regions = [region_of(obj, i) for i in range(len(mesh.vertices))]
    for tri in mesh.loop_triangles:
        uvs = [uv_layer[li].uv for li in tri.loops]
        pts = [mesh.vertices[vi].co.copy() for vi in tri.vertices]
        nrms = [mesh.vertices[vi].normal.copy() for vi in tri.vertices]
        regs = [regions[vi] for vi in tri.vertices]
        xs = [uv.x * (TEX - 1) for uv in uvs]
        ys = [(1.0 - uv.y) * (TEX - 1) for uv in uvs]
        minx, maxx = max(int(min(xs)) - 1, 0), min(int(max(xs)) + 1, TEX - 1)
        miny, maxy = max(int(min(ys)) - 1, 0), min(int(max(ys)) + 1, TEX - 1)
        ax, ay = xs[0], ys[0]
        bx, by = xs[1], ys[1]
        cx, cy = xs[2], ys[2]
        denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(denom) < 1e-8:
            continue
        for py in range(miny, maxy + 1):
            for px in range(minx, maxx + 1):
                w0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / denom
                w1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / denom
                w2 = 1.0 - w0 - w1
                if w0 < -0.01 or w1 < -0.01 or w2 < -0.01:
                    continue
                pos = pts[0] * w0 + pts[1] * w1 + pts[2] * w2
                nrm = (nrms[0] * w0 + nrms[1] * w1 + nrms[2] * w2).normalized()
                region = regs[0] if w0 >= w1 and w0 >= w2 else (regs[1] if w1 >= w2 else regs[2])
                col, r = paint_pixel(region, pos, nrm)
                albedo[py, px, :3] = col
                rough[py, px, :3] = r
                mask[py, px] = True
    albedo = dilate(albedo, mask)
    rough = dilate(rough, mask)
    empty = albedo[..., :3].sum(axis=2) < 0.02
    albedo[empty, :3] = (0.78, 0.24, 0.10)
    rough[empty, :3] = 0.54
    return albedo, rough


def save_image(name, pixels):
    path = SOURCE / name
    img = bpy.data.images.new(name, TEX, TEX, alpha=True)
    img.pixels = np.flipud(pixels).reshape(-1).tolist()
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    return path


def assign_preview_material(obj, albedo_path):
    mat = bpy.data.materials.new("M_CrabPreview")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(albedo_path))
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.5
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def setup_preview():
    sc = bpy.context.scene
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 0.64
    sc.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.rotation_euler = Euler((0.7, 0.15, -0.5))
    link(sun)
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    fill.data.energy = 0.8
    fill.rotation_euler = Euler((0.4, -0.4, 2.4))
    link(fill)
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.50, 0.58, 1)
    sc.world = world
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = 720
    sc.render.resolution_y = 720
    return cam


def render_views(cam):
    views = {
        "front": (1.0, -0.12, 0.28),
        "side": (0.18, -1.0, 0.32),
        "threequarter": (0.85, -0.75, 0.42),
        "top": (0.15, -0.25, 1.0),
        "back": (-1.0, -0.18, 0.30),
    }
    for name, direction in views.items():
        cam.location = Vector(direction).normalized() * 1.55
        cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.render.filepath = str(PREVIEW / f"crab_{name}.png")
        bpy.ops.render.render(write_still=True)


def export_fbx(obj):
    select_only(obj)
    bpy.ops.export_scene.fbx(
        filepath=str(SOURCE / "SM_Crab_Beach.fbx"),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="OFF",
        use_tspace=False,
        bake_space_transform=True,
        add_leaf_bones=False,
        colors_type="LINEAR",
        prioritize_active_color=True,
    )


def bounds(obj):
    coords = [v.co for v in obj.data.vertices]
    xs, ys, zs = zip(*[(c.x, c.y, c.z) for c in coords])
    return {
        "min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
        "max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
        "verts": len(obj.data.vertices),
        "tris": sum(len(p.vertices) - 2 for p in obj.data.polygons),
    }


def main():
    clear_scene()
    parts = [jagged_shell()]
    parts += shell_bumps()
    parts += underside()
    parts += make_claw(-1, 1.00, 0.000)
    parts += make_claw(1, 1.10, 0.008)
    for side in (-1, 1):
        parts += make_eyes(side)
        for i, x in enumerate((-0.058, -0.020, 0.020, 0.058)):
            parts += make_leg(side, i, x)
    crab = join_all(parts)
    albedo, rough = rasterize(crab)
    albedo_path = save_image("T_Crab_Albedo.png", albedo)
    save_image("T_Crab_Rough.png", rough)
    assign_preview_material(crab, albedo_path)
    cam = setup_preview()
    render_views(cam)
    export_fbx(crab)
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE / "BeachCrab17.blend"))
    report = bounds(crab)
    report["textures"] = {"albedo": "T_Crab_Albedo.png", "rough": "T_Crab_Rough.png", "size": TEX}
    report["authored_width_cm"] = 32
    (SOURCE / "manifest.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("CRAB17", json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
