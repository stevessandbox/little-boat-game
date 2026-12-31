"""Build isolated Prototype 12.4 map and water-pattern experiment materials.

Only writes under /Game/IslandStyle/Prototype12_4. Production water, stock
Water functions, Prototypes 09-12.3, original coral, BoatFactory and Tern stay
untouched.
"""
import json
import math
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from looks12_4 import LOOKS, VIEWS  # noqa: E402

OLD = "/Game/IslandStyle/Prototype12_3/L_WaterLookViewer"
ROOT = "/Game/IslandStyle/Prototype12_4"
LEVEL = ROOT + "/L_WaterPatternLab"
WATER = ROOT + "/Water"
FN = ROOT + "/Functions"
MAT = ROOT + "/Materials"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_4"
EAL = ue.EditorAssetLibrary
MEL = ue.MaterialEditingLibrary

SRC_OCEAN = "/Game/IslandStyle/Prototype12_2/Water/MI_Water_Ocean_NearBalanced"
SRC_LOD = "/Game/IslandStyle/Prototype12_2/Water/MI_Water_Ocean_LOD_NearBalanced"
SRC_FAR = "/Game/IslandStyle/Prototype12_2/Water/MI_Water_FarMesh_NearBalanced"
SRC_WAVES = "/Water/Materials/Functions/WaterTextureWaves"
SRC_SURFACE = "/Water/Materials/Functions/WaterTextureSurface"
SRC_MATERIAL = "/Water/Materials/WaterSurface/Water_Material"
SRC_INST = "/Water/Materials/WaterSurface/Water_Material_Inst"
SRC_OCEAN_PARENT = "/Water/Materials/WaterSurface/Water_Material_Ocean"
ORGANIC = "/Game/IslandStyle/Prototype12_3/Coral/MI_UW_Coral_"
NOISE = "/Engine/Functions/Engine_MaterialFunctions02/ExampleContent/Textures/LowResBlurredNoise.LowResBlurredNoise"
PALETTES = ("Coral", "Rose", "Amber", "Ochre", "Violet", "Teal", "Muted")


def check(r, op):
    if not r:
        raise RuntimeError("UW124: " + op)
    return r


def duplicate(src, dest):
    if EAL.does_asset_exist(dest):
        EAL.delete_asset(dest)
    return check(EAL.duplicate_asset(src, dest), "duplicate " + dest)


def exprs_fn(asset):
    return {e.get_name(): e for e in (MEL.get_material_function_expressions(asset) or [])}


def connect(src, src_pin, dst, dst_pin):
    check(MEL.connect_material_expressions(src, src_pin, dst, dst_pin), "connect " + dst_pin)


def make_fn(fn, cls, x, y):
    return check(MEL.create_material_expression_in_function(fn, cls, x, y), "create " + cls.__name__)


def edit_waves(fn, edit):
    nodes = exprs_fn(fn)
    if edit in ("scale135", "scale065"):
        factor = 1.35 if edit == "scale135" else 0.65
        for i, panner_name in enumerate(("MaterialExpressionPanner_2", "MaterialExpressionPanner_3")):
            panner = nodes[panner_name]
            src = MEL.get_inputs_for_material_function_expression(fn, panner)[0]
            mul = make_fn(fn, ue.MaterialExpressionMultiply, -400, 200 + i * 120)
            mul.set_editor_property("const_b", float(factor))
            connect(src, "", mul, "A")
            connect(mul, "", panner, "Coordinate")
    elif edit == "equal":
        for name in ("MaterialExpressionDivide_0", "MaterialExpressionDivide_1", "MaterialExpressionDivide_2"):
            nodes[name].set_editor_property("const_b", 1.0)
    elif edit and edit.startswith("rot"):
        degrees = float(edit.replace("rot", ""))
        panner = nodes["MaterialExpressionPanner_2"]
        src = MEL.get_inputs_for_material_function_expression(fn, panner)[0]
        custom = make_fn(fn, ue.MaterialExpressionCustom, -420, 80)
        custom.set_editor_property("description", "RotateUV")
        custom.set_editor_property("code",
            "float a = %.8f;\nfloat s = sin(a);\nfloat c = cos(a);\nreturn float2(UV.x * c - UV.y * s, UV.x * s + UV.y * c);"
            % (degrees * math.pi / 180.0))
        custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT2)
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", "UV")
        custom.set_editor_property("inputs", [pin])
        connect(src, "", custom, "UV")
        connect(custom, "", panner, "Coordinate")
    elif edit == "distort":
        noise_tex = ue.load_asset(NOISE)
        check(noise_tex, "load noise texture")
        coords = nodes["MaterialExpressionFunctionInput_1"]
        uv = make_fn(fn, ue.MaterialExpressionMultiply, -900, 520)
        uv.set_editor_property("const_b", 0.07)
        connect(coords, "", uv, "A")
        panner = make_fn(fn, ue.MaterialExpressionPanner, -700, 520)
        panner.set_editor_property("speed_x", 0.015)
        panner.set_editor_property("speed_y", 0.011)
        connect(uv, "", panner, "Coordinate")
        sample = make_fn(fn, ue.MaterialExpressionTextureSample, -500, 520)
        sample.set_editor_property("texture", noise_tex)
        sample.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
        connect(panner, "", sample, "UVs")
        centred = make_fn(fn, ue.MaterialExpressionSubtract, -280, 520)
        centred.set_editor_property("const_b", 0.5)
        connect(sample, "R", centred, "A")
        amp = make_fn(fn, ue.MaterialExpressionMultiply, -80, 520)
        amp.set_editor_property("const_b", 0.035)
        connect(centred, "", amp, "A")
        offset = make_fn(fn, ue.MaterialExpressionAppendVector, 80, 520)
        connect(amp, "", offset, "A")
        connect(amp, "", offset, "B")
        for panner_name in (
            "MaterialExpressionPanner_0", "MaterialExpressionPanner_1",
            "MaterialExpressionPanner_2", "MaterialExpressionPanner_3",
        ):
            pan = nodes[panner_name]
            src = MEL.get_inputs_for_material_function_expression(fn, pan)[0]
            add = make_fn(fn, ue.MaterialExpressionAdd, -200, 40)
            connect(src, "", add, "A")
            connect(offset, "", add, "B")
            connect(add, "", pan, "Coordinate")
    MEL.update_material_function(fn)
    EAL.save_loaded_asset(fn)
    return fn


def retarget_calls(asset, old_substr, new_fn, is_fn):
    expressions = (
        MEL.get_material_function_expressions(asset) if is_fn else MEL.get_material_expressions(asset)
    ) or []
    n = 0
    for expr in expressions:
        if expr.get_class().get_name() != "MaterialExpressionMaterialFunctionCall":
            continue
        current = expr.get_editor_property("material_function")
        if not (current and old_substr in current.get_path_name()):
            continue
        names = [str(x) for x in (MEL.get_material_expression_input_names(expr) or [])]
        sources = list(
            (MEL.get_inputs_for_material_function_expression(asset, expr) if is_fn
             else MEL.get_inputs_for_material_expression(asset, expr)) or []
        )
        outs = [str(x) for x in (MEL.get_input_node_output_names_for_material_expression(expr) or [])]
        expr.set_editor_property("material_function", new_fn)
        try:
            expr.set_material_function(new_fn)
        except Exception:
            pass
        new_names = [str(x) for x in (MEL.get_material_expression_input_names(expr) or [])]
        for i, src in enumerate(sources):
            if not src:
                continue
            pin = names[i] if i < len(names) else ""
            if pin not in new_names and i < len(new_names):
                pin = new_names[i]
            out = outs[i] if i < len(outs) else ""
            check(MEL.connect_material_expressions(src, out, expr, pin), "reconnect " + pin)
        n += 1
    check(n > 0, "retarget " + old_substr + " in " + asset.get_path_name())
    return n


def stats(mat):
    try:
        s = MEL.get_statistics(mat)
        return {
            "instructions": int(s.get_editor_property("num_pixel_shader_instructions")),
            "samplers": int(s.get_editor_property("num_samplers")),
            "vertex": int(s.get_editor_property("num_vertex_shader_instructions")),
        }
    except Exception as err:
        return {"error": str(err)}


def apply_scalars(mi, scalars):
    for k, v in scalars.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def make_instance_look(name, scalars):
    ocean = apply_scalars(duplicate(SRC_OCEAN, WATER + "/MI_Water_Ocean_" + name), scalars)
    lod = apply_scalars(duplicate(SRC_LOD, WATER + "/MI_Water_Ocean_LOD_" + name), scalars)
    far = apply_scalars(duplicate(SRC_FAR, WATER + "/MI_Water_FarMesh_" + name), scalars)
    return dict(ocean=ocean, lod=lod, far=far, stats=stats(ocean), graph=False)


def make_graph_look(name, edit):
    waves = duplicate(SRC_WAVES, FN + "/WaterTextureWaves_" + name)
    edit_waves(waves, edit)
    surface = duplicate(SRC_SURFACE, FN + "/WaterTextureSurface_" + name)
    retarget_calls(surface, "WaterTextureWaves", waves, True)
    MEL.update_material_function(surface)
    EAL.save_loaded_asset(surface)
    material = duplicate(SRC_MATERIAL, MAT + "/Water_Material_" + name)
    retarget_calls(material, "WaterTextureSurface", surface, False)
    errors = MEL.recompile_material(material)
    check(not errors, "compile " + name + " " + str(errors))
    EAL.save_loaded_asset(material)
    inst = duplicate(SRC_INST, MAT + "/Water_Material_Inst_" + name)
    MEL.set_material_instance_parent(inst, material)
    MEL.update_material_instance(inst)
    EAL.save_loaded_asset(inst)
    ocean_parent = duplicate(SRC_OCEAN_PARENT, MAT + "/Water_Material_Ocean_" + name)
    MEL.set_material_instance_parent(ocean_parent, inst)
    MEL.update_material_instance(ocean_parent)
    EAL.save_loaded_asset(ocean_parent)
    ocean = duplicate(SRC_OCEAN, WATER + "/MI_Water_Ocean_" + name)
    lod = duplicate(SRC_LOD, WATER + "/MI_Water_Ocean_LOD_" + name)
    far = duplicate(SRC_FAR, WATER + "/MI_Water_FarMesh_" + name)
    MEL.set_material_instance_parent(ocean, inst)
    MEL.set_material_instance_parent(lod, ocean_parent)
    MEL.set_material_instance_parent(far, material)
    for mi in (ocean, lod, far):
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
    return dict(ocean=ocean, lod=lod, far=far, stats=stats(ocean), graph=True, edit=edit)


def snapshot(eas):
    out = {}
    for a in eas.get_all_level_actors():
        l, r, s = a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
        row = [a.get_class().get_name(), [round(v, 2) for v in (l.x, l.y, l.z, r.pitch, r.yaw, r.roll, s.x, s.y, s.z)]]
        if isinstance(a, ue.WaterBody):
            w = a.get_water_body_component()
            row += [w.get_editor_property(k).get_path_name() for k in ("water_material", "underwater_post_process_material")]
        out[a.get_actor_label() + "|" + a.get_name()] = row
    return out


def coral_slots(eas):
    slots = []
    for actor in eas.get_all_level_actors():
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            for i in range(comp.get_num_materials()):
                mat = comp.get_material(i)
                if mat and "MI_UW_Coral_" in mat.get_path_name():
                    slots.append((comp, i, mat))
    return slots


def apply_organic(eas):
    n = 0
    for comp, i, original in coral_slots(eas):
        name = original.get_name().replace("MI_UW_Coral_", "").replace("_Organic", "").replace("_Refined", "")
        organic = ue.load_asset(ORGANIC + name + "_Organic." + "MI_UW_Coral_" + name + "_Organic")
        check(organic, "organic " + name)
        comp.set_material(i, organic)
        n += 1
    return n


def build():
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("UW124_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_asset(LEVEL)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype12_4 assets")

    built = {}
    for spec in LOOKS:
        if spec["kind"] == "graph":
            built[spec["name"]] = make_graph_look(spec["name"], spec["edit"])
        else:
            built[spec["name"]] = make_instance_look(spec["name"], spec["scalars"])

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)

    for actor in list(eas.get_all_level_actors()):
        if actor.get_actor_label() == "WaterLookViewer":
            eas.destroy_actor(actor)

    organic_slots = apply_organic(eas)
    body = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBodyOcean)][0]
    w = body.get_water_body_component()
    control = built["Control"]
    w.set_water_material(control["ocean"])
    w.set_water_static_mesh_material(control["lod"])
    zone = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterZone)][0]
    zone.set_far_mesh_material(control["far"])

    close = next(v for v in VIEWS if v["name"] == "08_CloseWater")
    eye = ue.Vector(*[c * 100 for c in close["eye"]])
    target = ue.Vector(*[c * 100 for c in close["target"]])
    delta = target - eye
    rot = ue.Rotator(
        roll=0.0,
        pitch=math.degrees(math.atan2(delta.z, math.hypot(delta.x, delta.y))),
        yaw=math.degrees(math.atan2(delta.y, delta.x)),
    )
    cam = eas.spawn_actor_from_class(ue.CameraActor, eye, rot)
    cam.set_actor_label("Look_08_CloseWater")
    cam.set_folder_path("Look/ReviewCameras")
    cam.camera_component.set_field_of_view(close["fov"])

    after = snapshot(eas)
    moved = []
    for key, row in before.items():
        if key not in after:
            if "WaterLookViewer" in key:
                continue
            moved.append("missing " + key)
        elif before[key][:2] != after[key][:2] and "WaterBody" not in row[0]:
            # Water body material assignment is expected. Transforms must hold.
            if before[key][1] != after[key][1]:
                moved.append(key)
    check(not moved, "existing actors moved: " + str(moved[:5]))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    (SAVED / "views.json").write_text(json.dumps(VIEWS, indent=1))
    report = dict(
        actors_before=len(before),
        actors_after=len(after),
        organic_slots=organic_slots,
        looks={name: {"graph": info["graph"], "stats": info["stats"], "ocean": info["ocean"].get_path_name()} for name, info in built.items()},
        assets=len(EAL.list_assets(ROOT, recursive=True)),
        water=w.get_water_material().get_path_name(),
        close_camera=cam.get_actor_label(),
    )
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1, default=str))
    ue.log("UW124 built " + LEVEL + " " + json.dumps({k: report[k] for k in ("actors_before", "actors_after", "organic_slots", "assets", "water")}))


build()
