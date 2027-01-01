"""Actor-follower ghosting check. Runtime only. Does not save maps."""
import json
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


def world():
    try:
        game = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world()
        if game:
            return game
    except Exception:
        pass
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


def camera_by_label(label):
    for actor in actors(ue.CameraActor):
        if actor.get_actor_label() == label:
            return actor
    raise RuntimeError("missing camera " + label)


def use_view(label, pull=150.0):
    src = camera_by_label(label)
    loc = src.get_actor_location()
    rot = src.get_actor_rotation()
    import math
    yaw = math.radians(rot.yaw)
    pitch = math.radians(rot.pitch)
    forward = ue.Vector(math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch))
    G["cam"].set_actor_location_and_rotation(loc - forward * pull, rot, False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(name):
    path = SAVED / "captures" / "diagnose" / "actor" / (name + ".png")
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
    cmd("r.Water.OverrideWavesTime 8.0" if paused else "r.Water.OverrideWavesTime -1")


def crab_components():
    found = []
    for actor in actors(ue.Actor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.get_editor_property("static_mesh")
            if mesh and "Crab" in mesh.get_name() and "Print" not in mesh.get_name():
                found.append(comp)
    return found


def hide_ism(hide):
    for comp in crab_components():
        comp.set_visibility(not hide, True)
        comp.set_hidden_in_game(hide, True)
        comp.set_cast_shadow(not hide)


def spawn_followers():
    mesh = ue.load_asset(MESH)
    mat = ue.load_asset(MAT)
    spawned = []
    count = actors(ue.LandWildlifeManager)[0].get_animal_count()
    for _ in range(count):
        actor = world().spawn_actor(ue.StaticMeshActor, ue.Vector(0, 0, 0), ue.Rotator(0, 0, 0))
        if not actor:
            raise RuntimeError("failed to spawn follower crab")
        smc = actor.static_mesh_component
        smc.set_mobility(ue.ComponentMobility.MOVABLE)
        smc.set_static_mesh(mesh)
        smc.set_material(0, mat)
        smc.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        actor.set_actor_enable_collision(False)
        spawned.append(actor)
    G["followers"] = spawned
    G["follow"] = True
    hide_ism(True)
    sync_followers()


def sync_followers():
    followers = G.get("followers") or []
    mgr = actors(ue.LandWildlifeManager)[0]
    xforms = []
    for comp in crab_components():
        for slot in range(comp.get_instance_count()):
            xf = comp.get_instance_transform(slot, True)
            if isinstance(xf, tuple):
                xf = xf[1] if xf[0] else None
            if xf:
                xforms.append(xf)
    for i, actor in enumerate(followers):
        info = mgr.get_animal(i)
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


def burst(tag):
    for frame in range(FRAMES):
        yield from wait(0.10)
        yield from shot("%s_f%02d" % (tag, frame))
        note("frame %s %d" % (tag, frame))


def run():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    G["cam"] = cams[0]
    pc.set_view_target_with_blend(G["cam"], 0)
    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_editor_property("auto_start", False)
        dist[0].stop_pass()
        dist[0].set_actor_hidden_in_game(True)
    cmd("r.SetRes 1600x900")
    cmd("r.ScreenPercentage 100")
    cmd("r.AntiAliasingMethod 4")
    yield from wait(3.0)
    spawn_followers()
    yield from wait(0.8)
    freeze_scene(False)
    use_view("Life_05_CloseCrab", 150.0)
    yield from wait(0.5)
    yield from burst("Actor_TSR_camstill_crabmove_CloseWide")
    cmd("ShowFlag.VisualizeMotionVectors 1")
    yield from wait(0.3)
    yield from burst("Actor_Vel_camstill_crabmove_CloseWide")
    cmd("ShowFlag.VisualizeMotionVectors 0")
    G["follow"] = False
    note("actor diagnose done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "diagnose_actor.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    cmd("quit")


def tick(_dt):
    try:
        if G.get("follow"):
            sync_followers()
        if time.monotonic() - G["t0"] > 300:
            raise TimeoutError("actor diagnose timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), run()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
