"""Controlled Sheltered Isle clarity comparison. Does not save the map."""
import json
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "VisualClarity"
TAG = os.environ.get("CLARITY_TAG", "capture")
MAP = "/Game/IslandStyle/Prototype14_4/L_WildlifeLab"
notes = []
G = {}
VIEWS = [
    "Life_05_CloseCrab",
    "Life_01_BeachApproach",
    "Life_03_RockyShore",
    "Life_07_SailingBeach",
    "Look_08_SailingReef",
    "Look_10_GrassSand",
    "Life_04_UnderCoral",
    "Silhouette",
]
VARIANTS = [
    dict(name="Current", cmds=[]),
    dict(name="Native100", cmds=["r.ScreenPercentage 100"]),
    dict(name="TAA100", cmds=["r.ScreenPercentage 100", "r.AntiAliasingMethod 2"]),
    dict(name="Aniso16", cmds=["r.ScreenPercentage 100", "r.MaxAnisotropy 16"]),
    dict(name="Sharpen035", cmds=["r.ScreenPercentage 100", "r.Tonemapper.Sharpen 0.35"]),
]
RESET = [
    "r.ScreenPercentage 0",
    "r.AntiAliasingMethod 4",
    "r.MaxAnisotropy 8",
    "r.Tonemapper.Sharpen -1",
]
MOTION_VARIANTS = ("Current", "Native100", "TAA100")
MOTION_VIEWS = ("Life_05_CloseCrab", "Life_01_BeachApproach", "Look_08_SailingReef")
VIEWPORT_VIEWS = ("Life_05_CloseCrab", "Life_01_BeachApproach")


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("CLARITY " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def cvars():
    names = [
        "r.AntiAliasingMethod", "r.ScreenPercentage", "r.MaxAnisotropy",
        "r.Tonemapper.Sharpen", "r.TemporalAA.Quality", "r.TSR.History.ScreenPercentage",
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


def use_camera(label):
    src = camera_by_label(label)
    G["cam"].set_actor_transform(src.get_actor_transform(), False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(name, folder, viewport=False):
    path = SAVED / "captures" / folder / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    if viewport:
        cmd("Shot filename=" + path.as_posix())
    else:
        cmd("HighResShot 1600x900 filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.6)
    while not (path.exists() and path.stat().st_size > 1000):
        if time.monotonic() > end:
            raise RuntimeError("no screenshot " + name)
        yield


def apply_variant(variant):
    for item in RESET:
        cmd(item)
    for item in variant["cmds"]:
        cmd(item)
    note(variant["name"] + " " + json.dumps(cvars()))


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
    if paused:
        cmd("r.Water.OverrideWavesTime 8.0")
    else:
        cmd("r.Water.OverrideWavesTime -1")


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
    yield from wait(3.5)
    textures = []
    for path in (
        "/Game/IslandStyle/Prototype03/Textures/T_Sand_Albedo.T_Sand_Albedo",
        "/Game/IslandStyle/Prototype03/Textures/T_Foliage_Atlas.T_Foliage_Atlas",
        "/Game/IslandStyle/Prototype03/Textures/T_Grass_Albedo.T_Grass_Albedo",
        "/Game/IslandStyle/Prototype03/Textures/T_Basalt_Albedo.T_Basalt_Albedo",
        "/Game/IslandStyle/Prototype04/Textures/T_Basalt04_Albedo.T_Basalt04_Albedo",
        "/Game/IslandStyle/Prototype06/Textures/T_Turf_Albedo.T_Turf_Albedo",
        "/Game/IslandStyle/Prototype06/Textures/T_Earth_Albedo.T_Earth_Albedo",
        "/Game/IslandStyle/Prototype08/Textures/T_Bark08.T_Bark08",
        "/Game/IslandStyle/Prototype09/Textures/T_Underwater09.T_Underwater09",
    ):
        asset = ue.load_asset(path)
        row = dict(path=path, exists=bool(asset))
        if asset:
            try:
                row["size"] = [int(asset.blueprint_get_size_x()), int(asset.blueprint_get_size_y())]
            except Exception as exc:
                row["size_error"] = str(exc)
        textures.append(row)
    (SAVED / "runtime_textures.json").write_text(json.dumps(textures, indent=1))
    cmd("r.Streaming.FullyLoadUsedTextures 0")
    note("setup cameras=" + str(len(cams)) + " wildlife=" + str(len(actors(ue.LandWildlifeManager))) + " tex=" + json.dumps(textures))


def run_capture():
    yield from setup()
    freeze_scene(True)
    yield from wait(1.2)
    report = dict(views=VIEWS, variants=[], viewport=[])
    for variant in VARIANTS:
        apply_variant(variant)
        freeze_scene(True)
        yield from wait(1.4)
        row = dict(name=variant["name"], cvars=cvars(), shots=[])
        for view in VIEWS:
            use_camera(view)
            yield from wait(0.9)
            yield from shot(variant["name"] + "_" + view, "stills")
            row["shots"].append(view)
            note("still " + variant["name"] + " " + view)
        report["variants"].append(row)
        freeze_scene(True)
        yield from wait(0.4)
    freeze_scene(False)
    yield from wait(0.8)
    for variant in VARIANTS:
        if variant["name"] not in MOTION_VARIANTS:
            continue
        apply_variant(variant)
        yield from wait(1.0)
        for view in MOTION_VIEWS:
            use_camera(view)
            yield from wait(0.8)
            for frame in range(3):
                yield from shot("%s_%s_f%d" % (variant["name"], view, frame), "motion")
                yield from wait(0.35)
                note("motion " + variant["name"] + " " + view + " " + str(frame))
    for item in RESET:
        cmd(item)
    freeze_scene(False)
    (SAVED / "capture_report.json").write_text(json.dumps(report, indent=1))
    note("capture done")


def run_perf():
    yield from setup()
    freeze_scene(False)
    use_camera("Life_07_SailingBeach")
    yield from wait(1.2)
    mgr = actors(ue.LandWildlifeManager)[0]
    rows = {}
    for variant in VARIANTS:
        apply_variant(variant)
        yield from wait(1.6)
        samples = []
        for _ in range(24):
            yield from wait(0.05)
            samples.append(ue.LandWildlifeManager.get_frame_costs())
        rows[variant["name"]] = dict(
            cvars=cvars(),
            game=round(sum(s.x for s in samples) / len(samples), 3),
            render=round(sum(s.y for s in samples) / len(samples), 3),
            gpu=round(sum(s.z for s in samples) / len(samples), 3),
            animals=mgr.get_stats().animals,
        )
        note("perf " + variant["name"] + " " + json.dumps(rows[variant["name"]]))
    for item in RESET:
        cmd(item)
    (SAVED / "perf.json").write_text(json.dumps(rows, indent=1))
    note("perf done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 900:
            raise TimeoutError("clarity timed out")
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
