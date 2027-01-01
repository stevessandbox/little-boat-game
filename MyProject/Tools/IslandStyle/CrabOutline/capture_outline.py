"""Capture crab outline comparison stills. Runtime CVars only. Does not save the map."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "CrabOutline"
TAG = os.environ.get("CRABOUTLINE_TAG", "capture")
MAP = "/Game/IslandStyle/Prototype14_4/L_WildlifeLab"
notes = []
G = {}
VIEWS = [
    ("Close", "Life_05_CloseCrab"),
    ("Mid", "Life_03_RockyShore"),
    ("Far", "Life_07_SailingBeach"),
    ("Shore", "Life_01_BeachApproach"),
    ("Shelter", "Life_06_Shelter"),
]
MODES = [
    (0, "Off"),
    (1, "Black"),
    (2, "BlackWhite"),
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("CRABOUTLINE " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def cvars():
    names = [
        "r.CustomDepth", "r.CustomDepthTemporalAAJitter", "r.AntiAliasingMethod",
        "r.ScreenPercentage", "crab.Outline.Mode", "crab.Outline.Thickness",
        "crab.Outline.DepthBias", "crab.Outline.Debug", "crab.Outline.StabilizeCustomDepth",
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
    return None


def use_camera_actor(src):
    G["cam"].set_actor_transform(src.get_actor_transform(), False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def aim(eye, target, fov=50.0):
    delta = target - eye
    rot = ue.Rotator(
        roll=0.0,
        pitch=math.degrees(math.atan2(delta.z, math.hypot(delta.x, delta.y))),
        yaw=math.degrees(math.atan2(delta.y, delta.x)),
    )
    G["cam"].set_actor_location_and_rotation(eye, rot, False, True)
    G["cam"].camera_component.set_field_of_view(fov)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(name, folder):
    path = SAVED / "captures" / folder / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    cmd("HighResShot 1600x900 filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.6)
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


def crab_mesh_rows():
    rows = []
    for actor in actors(ue.Actor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.get_editor_property("static_mesh")
            name = mesh.get_name() if mesh else ""
            if "Crab" not in name:
                continue
            rows.append(dict(
                mesh=name,
                instances=comp.get_instance_count(),
                custom_depth=bool(comp.get_editor_property("render_custom_depth")),
                stencil=int(comp.get_editor_property("custom_depth_stencil_value")),
            ))
    return rows


def manager():
    found = actors(ue.LandWildlifeManager)
    if not found:
        raise RuntimeError("missing LandWildlifeManager")
    return found[0]


def animal_loc(mgr, i):
    return mgr.get_animal(i).location


def line_blocked(start, end):
    hit = ue.SystemLibrary.line_trace_single(
        world(), start, end, ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [],
        ue.DrawDebugTrace.NONE, True)
    if not hit:
        return False, None
    blocking = getattr(hit, "blocking_hit", None)
    if blocking is None:
        try:
            blocking = hit.to_tuple()[0]
        except Exception:
            blocking = False
    return bool(blocking), hit


def hit_location(hit):
    try:
        return hit.location
    except Exception:
        try:
            return hit.to_tuple()[4]
        except Exception:
            return None


def camera_inside_geometry(eye, target):
    direction = target - eye
    length = math.sqrt(direction.x ** 2 + direction.y ** 2 + direction.z ** 2)
    if length < 1.0:
        return True
    near = eye + ue.Vector(direction.x, direction.y, direction.z) * (36.0 / length)
    blocked, hit = line_blocked(eye, near)
    if not blocked:
        return False
    hit_loc = hit_location(hit)
    if hit_loc is None:
        return True
    hit_dist = math.sqrt((hit_loc.x - eye.x) ** 2 + (hit_loc.y - eye.y) ** 2 + (hit_loc.z - eye.z) ** 2)
    return hit_dist < 30.0


def find_occlusion_camera(mgr):
    best = None
    count = mgr.get_animal_count()
    for i in range(count):
        loc = animal_loc(mgr, i)
        target = loc + ue.Vector(0, 0, 8)
        for yaw_deg in range(0, 360, 20):
            yaw = math.radians(yaw_deg)
            for dist, height in ((260.0, 95.0), (340.0, 120.0), (200.0, 80.0), (420.0, 140.0)):
                eye = loc + ue.Vector(-math.cos(yaw) * dist, -math.sin(yaw) * dist, height)
                if camera_inside_geometry(eye, target):
                    continue
                blocked, hit = line_blocked(eye, target)
                if not blocked:
                    continue
                hit_loc = hit_location(hit)
                if hit_loc is None:
                    continue
                hit_dist = math.sqrt(
                    (hit_loc.x - eye.x) ** 2 + (hit_loc.y - eye.y) ** 2 + (hit_loc.z - eye.z) ** 2)
                crab_dist = math.sqrt(
                    (loc.x - eye.x) ** 2 + (loc.y - eye.y) ** 2 + (loc.z - eye.z) ** 2)
                if hit_dist < 50.0 or hit_dist + 24.0 >= crab_dist:
                    continue
                score = (crab_dist - hit_dist) + 0.15 * hit_dist
                if best is None or score > best["score"]:
                    best = dict(index=i, eye=[eye.x, eye.y, eye.z], target=[target.x, target.y, target.z],
                                score=score, hit_dist=hit_dist, crab_dist=crab_dist)
    return best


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
    cmd("r.Streaming.FullyLoadUsedTextures 1")
    cmd("crab.Outline.Thickness 1.5")
    cmd("crab.Outline.DepthBias 8")
    cmd("crab.Outline.Debug 0")
    cmd("crab.Outline.Mode 0")
    yield from wait(3.5)
    note("setup " + json.dumps(cvars()))


def orbit(step, total, radius=18.0):
    loc = G["base_loc"]
    rot = G["base_rot"]
    yaw = 10.0 * math.sin(2.0 * math.pi * step / max(total, 1))
    rad = math.radians(rot.yaw + yaw)
    base_rad = math.radians(rot.yaw)
    eye = ue.Vector(
        loc.x + math.cos(rad) * radius - math.cos(base_rad) * radius,
        loc.y + math.sin(rad) * radius - math.sin(base_rad) * radius,
        loc.z,
    )
    G["cam"].set_actor_location_and_rotation(
        eye, ue.Rotator(roll=rot.roll, pitch=rot.pitch, yaw=rot.yaw + yaw), False, True)
    G["cam"].camera_component.set_field_of_view(G["base_fov"])


def remember_camera():
    G["base_loc"] = G["cam"].get_actor_location()
    G["base_rot"] = G["cam"].get_actor_rotation()
    G["base_fov"] = G["cam"].camera_component.field_of_view


def capture_motion(mode_name, label, paused, moving, frames=8):
    freeze_scene(paused)
    src = camera_by_label(label)
    use_camera_actor(src)
    remember_camera()
    yield from wait(0.7)
    view = "Close" if label == "Life_05_CloseCrab" else label.replace("Life_", "")
    folder = "motion/%s_%s_%s_%s" % (
        mode_name, view, "still" if not moving else "move", "paused" if paused else "walking")
    for frame in range(frames):
        if moving:
            orbit(frame, frames)
        else:
            use_camera_actor(src)
            remember_camera()
        yield from wait(0.12)
        yield from shot("f%02d" % frame, folder)
        note("motion %s %d" % (folder, frame))


def apply_view(name, label, occlusion):
    if name == "Occluded" and occlusion:
        eye = ue.Vector(*occlusion["eye"])
        target = ue.Vector(*occlusion["target"])
        aim(eye, target, 42.0)
        return dict(kind="traced", **occlusion)
    src = camera_by_label(label) if label else None
    if src is None:
        raise RuntimeError("missing camera " + str(label))
    use_camera_actor(src)
    return dict(kind="authored", camera=label)


def run_capture():
    yield from setup()
    freeze_scene(True)
    yield from wait(1.2)
    mgr = manager()
    occlusion = find_occlusion_camera(mgr)
    note("occlusion " + json.dumps(occlusion))
    report = dict(cvars=cvars(), meshes=crab_mesh_rows(), occlusion=occlusion, shots=[])

    views = list(VIEWS)
    if occlusion:
        views.append(("Occluded", None))
    else:
        views.append(("Occluded", "Life_06_Shelter"))

    for mode, mode_name in MODES:
        cmd("crab.Outline.Debug 0")
        cmd("crab.Outline.Mode %d" % mode)
        yield from wait(1.0)
        note("mode %s %s" % (mode_name, json.dumps(dict(cvars=cvars(), meshes=crab_mesh_rows()))))
        for view_name, label in views:
            info = apply_view(view_name, label, occlusion)
            yield from wait(0.8)
            shot_name = "%s_%s" % (mode_name, view_name)
            yield from shot(shot_name, "stills")
            report["shots"].append(dict(name=shot_name, mode=mode, view=view_name, camera=info))
            note("still " + shot_name)

    for mode, mode_name in MODES:
        cmd("crab.Outline.Debug 0")
        cmd("crab.Outline.Mode %d" % mode)
        yield from wait(0.8)
        yield from capture_motion(mode_name, "Life_05_CloseCrab", True, False)
        yield from capture_motion(mode_name, "Life_05_CloseCrab", False, False)
        yield from capture_motion(mode_name, "Life_05_CloseCrab", True, True)
        yield from capture_motion(mode_name, "Life_05_CloseCrab", False, True)
        if mode == 2:
            yield from capture_motion(mode_name, "Life_06_Shelter", True, True)

    cmd("crab.Outline.Mode 2")
    cmd("crab.Outline.Debug 1")
    yield from wait(0.8)
    apply_view("Close", "Life_05_CloseCrab", occlusion)
    yield from wait(0.6)
    yield from shot("DebugStencil_Close", "debug")
    cmd("crab.Outline.Debug 2")
    yield from wait(0.6)
    yield from shot("DebugVisible_Close", "debug")
    if occlusion:
        apply_view("Occluded", None, occlusion)
        yield from wait(0.6)
        yield from shot("DebugVisible_Occluded", "debug")
        cmd("crab.Outline.Debug 1")
        yield from wait(0.5)
        yield from shot("DebugStencil_Occluded", "debug")
    shelter = camera_by_label("Life_06_Shelter")
    if shelter:
        use_camera_actor(shelter)
        cmd("crab.Outline.Debug 2")
        yield from wait(0.6)
        yield from shot("DebugVisible_Shelter", "debug")

    cmd("crab.Outline.Debug 0")
    cmd("crab.Outline.Mode 0")
    freeze_scene(False)
    (SAVED / "capture_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("capture done")


def sample_costs(count=40):
    samples = []
    for _ in range(count):
        yield from wait(0.05)
        samples.append(ue.LandWildlifeManager.get_frame_costs())
    return dict(
        game=round(sum(s.x for s in samples) / len(samples), 3),
        render=round(sum(s.y for s in samples) / len(samples), 3),
        gpu=round(sum(s.z for s in samples) / len(samples), 3),
        samples=len(samples),
        cvars=cvars(),
        meshes=crab_mesh_rows(),
    )


def run_perf():
    yield from setup()
    freeze_scene(False)
    src = camera_by_label("Life_07_SailingBeach")
    if src is None:
        raise RuntimeError("missing Life_07_SailingBeach")
    use_camera_actor(src)
    yield from wait(3.0)
    rows = {}
    for mode, name in MODES:
        cmd("crab.Outline.Mode %d" % mode)
        yield from wait(2.5)
        row = yield from sample_costs()
        rows[name] = row
        note("perf " + name + " " + json.dumps(row))
    cmd("crab.Outline.Mode 0")
    (SAVED / "perf.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    note("perf done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("CRABOUTLINE capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 1800:
            raise TimeoutError("outline capture timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


def main():
    if TAG == "perf":
        yield from run_perf()
    else:
        yield from run_capture()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
