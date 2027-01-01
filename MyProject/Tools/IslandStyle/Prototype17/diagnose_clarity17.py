"""Diagnose Prototype 17 crab clarity and temporal ghosting. Runtime only. Does not save maps."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
MAP = "/Game/IslandStyle/Prototype17/L_WildlifeLab"
MESH = "/Game/IslandStyle/Prototype17/LandWildlife/Meshes/SM_Crab_Beach.SM_Crab_Beach"
MAT = "/Game/IslandStyle/Prototype17/LandWildlife/Materials/MI_Crab_Illustrated.MI_Crab_Illustrated"
notes = []
G = {}
FRAMES = 4
VIEWS = [
    ("Close", "Life_05_CloseCrab", 0.0),
    ("CloseWide", "Life_05_CloseCrab", 150.0),
    ("Mid", "Life_03_RockyShore", 0.0),
    ("Far", "Life_07_SailingBeach", 0.0),
]
AA = [
    ("TSR", ["r.AntiAliasingMethod 4"]),
    ("TAA", ["r.AntiAliasingMethod 2"]),
    ("FXAA", ["r.AntiAliasingMethod 1"]),
    ("None", ["r.AntiAliasingMethod 0"]),
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("LIFE17 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def cvars():
    names = [
        "r.AntiAliasingMethod",
        "r.ScreenPercentage",
        "r.MaxAnisotropy",
        "r.Tonemapper.Sharpen",
        "r.TemporalAA.Quality",
        "r.TSR.History.ScreenPercentage",
        "r.VelocityOutputPass",
        "r.Velocity.EnableVertexDeformation",
        "r.Velocity.ForceOutput",
        "r.DefaultFeature.MotionBlur",
        "r.MotionBlurQuality",
    ]
    out = {}
    for name in names:
        try:
            out[name] = ue.SystemLibrary.get_console_variable_float_value(name)
        except Exception as exc:
            out[name] = str(exc)
    return out


def camera_by_label(label):
    for actor in actors(ue.CameraActor):
        if actor.get_actor_label() == label:
            return actor
    raise RuntimeError("missing camera " + label)


def use_view(label, pull=0.0):
    src = camera_by_label(label)
    loc = src.get_actor_location()
    rot = src.get_actor_rotation()
    if pull:
        yaw = math.radians(rot.yaw)
        pitch = math.radians(rot.pitch)
        forward = ue.Vector(math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch))
        loc = loc - forward * pull
    G["cam"].set_actor_location_and_rotation(loc, rot, False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)
    G["base_loc"] = loc
    G["base_rot"] = rot
    G["base_fov"] = src.camera_component.field_of_view


def orbit(step, total, radius=22.0):
    yaw = 12.0 * math.sin(2.0 * math.pi * step / max(total, 1))
    loc = G["base_loc"]
    rot = G["base_rot"]
    rad = math.radians(rot.yaw + yaw)
    base = math.radians(rot.yaw)
    eye = ue.Vector(
        loc.x + math.cos(rad) * radius - math.cos(base) * radius,
        loc.y + math.sin(rad) * radius - math.sin(base) * radius,
        loc.z,
    )
    G["cam"].set_actor_location_and_rotation(eye, ue.Rotator(roll=rot.roll, pitch=rot.pitch, yaw=rot.yaw + yaw), False, True)
    G["cam"].camera_component.set_field_of_view(G["base_fov"])


def shot(name, folder):
    path = SAVED / "captures" / folder / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    cmd("HighResShot 1600x900 filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.45)
    while not (path.exists() and path.stat().st_size > 1000):
        if time.monotonic() > end:
            raise RuntimeError("no screenshot " + name)
        yield


def freeze_scene(paused):
    mgrs = actors(ue.LandWildlifeManager)
    if mgrs:
        mgrs[0].set_paused(paused)
    for mgr in actors(ue.AquaticLifeManager):
        for key in ("paused", "b_paused"):
            try:
                mgr.set_editor_property(key, paused)
            except Exception:
                pass
    cmd("r.Water.OverrideWavesTime 8.0" if paused else "r.Water.OverrideWavesTime -1")


def manager():
    found = actors(ue.LandWildlifeManager)
    if not found:
        raise RuntimeError("missing LandWildlifeManager")
    return found[0]


def crab_components():
    found = []
    for actor in actors(ue.Actor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.get_editor_property("static_mesh")
            if not mesh:
                continue
            name = mesh.get_name()
            if "Print" in name:
                continue
            if "Crab" in name:
                found.append(comp)
    return found


def hide_ism(hide):
    for comp in crab_components():
        comp.set_visibility(not hide, True)
        comp.set_hidden_in_game(hide, True)
        comp.set_cast_shadow(not hide)
    G["hid_ism"] = hide


def ism_report():
    rows = []
    for comp in crab_components():
        row = {
            "name": comp.get_name(),
            "count": int(comp.get_instance_count()),
        }
        for key in (
            "num_custom_data_floats",
            "mobility",
            "per_instance_prev_transform",
            "per_instance_sm_data",
            "b_has_previous_transforms",
        ):
            try:
                value = comp.get_editor_property(key)
                row[key] = len(value) if hasattr(value, "__len__") and not isinstance(value, str) else str(value)
            except Exception as exc:
                row[key] = str(exc)
        try:
            row["custom_len"] = len(comp.get_editor_property("per_instance_sm_custom_data"))
        except Exception as exc:
            row["custom_len"] = str(exc)
        rows.append(row)
    return rows


def spawn_followers():
    clear_followers()
    mesh = ue.load_asset(MESH)
    mat = ue.load_asset(MAT)
    if not mesh or not mat:
        raise RuntimeError("missing crab mesh or material")
    spawned = []
    for _ in range(manager().get_animal_count()):
        actor = world().spawn_actor(ue.StaticMeshActor, ue.Vector(0, 0, 0), ue.Rotator(0, 0, 0))
        if not actor:
            raise RuntimeError("failed to spawn follower crab")
        smc = actor.static_mesh_component
        smc.set_mobility(ue.ComponentMobility.MOVABLE)
        smc.set_static_mesh(mesh)
        smc.set_material(0, mat)
        smc.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        smc.set_cast_shadow(True)
        actor.set_actor_enable_collision(False)
        spawned.append(actor)
    G["followers"] = spawned
    G["follow"] = True
    hide_ism(True)
    sync_followers()


def clear_followers():
    for actor in G.get("followers", []):
        if actor:
            actor.destroy_actor()
    G["followers"] = []
    G["follow"] = False
    hide_ism(False)


def sync_followers():
    followers = G.get("followers") or []
    if not followers:
        return
    comps = crab_components()
    xforms = []
    for comp in comps:
        for slot in range(comp.get_instance_count()):
            xf = comp.get_instance_transform(slot, True)
            if isinstance(xf, tuple):
                xf = xf[1] if xf[0] else None
            if xf:
                xforms.append(xf)
    mgr = manager()
    for i, actor in enumerate(followers):
        if i >= mgr.get_animal_count():
            actor.set_actor_hidden_in_game(True)
            continue
        info = mgr.get_animal(i)
        actor.set_actor_hidden_in_game(False)
        chosen = None
        best = 1e12
        for xf in xforms:
            d = (xf.translation - info.location).length()
            if d < best:
                best = d
                chosen = xf
        if chosen is None:
            actor.set_actor_location_and_rotation(info.location, ue.Rotator(0, info.yaw, 0), False, True)
            actor.set_actor_scale3d(ue.Vector(2, 2, 2))
        else:
            actor.set_actor_transform(chosen, False, True)


def setup():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    if not cams:
        raise RuntimeError("no cameras")
    G["cam"] = cams[0]
    pc.set_view_target_with_blend(G["cam"], 0)
    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_editor_property("auto_start", False)
        dist[0].stop_pass()
        dist[0].set_actor_hidden_in_game(True)
    cmd("r.SetRes 1600x900")
    cmd("r.ScreenPercentage 100")
    cmd("r.Streaming.FullyLoadUsedTextures 1")
    yield from wait(3.0)
    note("setup " + json.dumps(cvars()))
    note("ism " + json.dumps(ism_report()))


def apply_aa(name, cmds):
    cmd("r.AntiAliasingMethod 4")
    cmd("r.Velocity.ForceOutput 0")
    cmd("ShowFlag.VisualizeMotionVectors 0")
    for item in cmds:
        cmd(item)
    note(name + " " + json.dumps(cvars()))


def capture_still(tag, view, paused):
    freeze_scene(paused)
    yield from wait(0.7)
    use_view(view[1], view[2])
    yield from wait(0.45)
    yield from shot(tag, "diagnose/clarity")
    note("still " + tag)


def capture_burst(tag, paused, moving_cam):
    freeze_scene(paused)
    yield from wait(0.55)
    for frame in range(FRAMES):
        if moving_cam:
            orbit(frame, FRAMES)
        yield from wait(0.10)
        yield from shot("%s_f%02d" % (tag, frame), "diagnose/ghost")
        note("frame %s %d" % (tag, frame))


def run_diagnose():
    yield from setup()
    report = dict(cvars=cvars(), ism=ism_report(), shots=[])

    apply_aa("TSR", ["r.AntiAliasingMethod 4"])
    for view in VIEWS:
        yield from capture_still("TSR_still_%s" % view[0], view, True)
        yield from capture_still("TSR_walkstillcam_%s" % view[0], view, False)
        report["shots"].append("clarity/" + view[0])

    for aa_name, aa_cmds in AA:
        apply_aa(aa_name, aa_cmds)
        yield from wait(0.6)
        for view in (VIEWS[1], VIEWS[2]):
            use_view(view[1], view[2])
            yield from wait(0.35)
            yield from capture_burst("%s_camstill_crabmove_%s" % (aa_name, view[0]), False, False)
            use_view(view[1], view[2])
            yield from wait(0.35)
            yield from capture_burst("%s_cammove_crabstill_%s" % (aa_name, view[0]), True, True)
            report["shots"].append("%s/%s" % (aa_name, view[0]))

    apply_aa("TSR", ["r.AntiAliasingMethod 4"])
    cmd("ShowFlag.VisualizeMotionVectors 1")
    use_view("Life_05_CloseCrab", 150.0)
    yield from capture_burst("Vel_camstill_crabmove_CloseWide", False, False)
    use_view("Life_05_CloseCrab", 150.0)
    yield from capture_burst("Vel_cammove_crabstill_CloseWide", True, True)
    cmd("ShowFlag.VisualizeMotionVectors 0")

    cmd("r.Velocity.ForceOutput 1")
    yield from wait(0.5)
    use_view("Life_05_CloseCrab", 150.0)
    yield from capture_burst("ForceVel_camstill_crabmove_CloseWide", False, False)
    cmd("r.Velocity.ForceOutput 0")

    spawn_followers()
    yield from wait(0.8)
    use_view("Life_05_CloseCrab", 150.0)
    yield from capture_burst("Actor_TSR_camstill_crabmove_CloseWide", False, False)
    use_view("Life_03_RockyShore", 0.0)
    yield from capture_burst("Actor_TSR_camstill_crabmove_Mid", False, False)
    cmd("ShowFlag.VisualizeMotionVectors 1")
    use_view("Life_05_CloseCrab", 150.0)
    yield from capture_burst("Actor_Vel_camstill_crabmove_CloseWide", False, False)
    cmd("ShowFlag.VisualizeMotionVectors 0")
    clear_followers()

    apply_aa("TSR", ["r.AntiAliasingMethod 4"])
    freeze_scene(False)
    (SAVED / "diagnose_clarity.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("diagnose done")


def finish():
    try:
        clear_followers()
    except Exception:
        pass
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "diagnose.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 diagnose done")
    cmd("quit")


def tick(_dt):
    try:
        if G.get("follow"):
            sync_followers()
        if time.monotonic() - G["t0"] > 1500:
            raise TimeoutError("prototype 17 diagnose timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), run_diagnose()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
