"""Runtime diagnosis of Sheltered Isle rendering. Does not save the map."""
import json
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "VisualClarity"
MAP = "/Game/IslandStyle/Prototype14_4/L_WildlifeLab"
G = {}
notes = []

CVARS = [
    "r.AntiAliasingMethod", "r.ScreenPercentage", "r.ScreenPercentage.Default",
    "r.ScreenPercentage.Default.Desktop.Mode", "r.TemporalAA.Quality", "r.TemporalAA.Upsampling",
    "r.TemporalAA.Algorithm", "r.TSR.History.ScreenPercentage", "r.TSR.History.UpdateQuality",
    "r.TSR.ShadingRejection.Flickering", "r.TSR.RejectionAntiAliasingQuality",
    "r.FXAA.Quality", "r.Tonemapper.Sharpen", "r.Tonemapper.Quality",
    "r.MotionBlurQuality", "r.DefaultFeature.MotionBlur", "r.MotionBlur.Amount",
    "r.DepthOfFieldQuality", "r.DefaultFeature.DepthOfField",
    "r.MaxAnisotropy", "r.VT.MaxAnisotropy", "r.Streaming.PoolSize", "r.Streaming.MipBias",
    "r.Streaming.LimitPoolSizeToVRAM", "r.Streaming.FullyLoadUsedTextures",
    "r.MipMapLODBias", "r.Upscale.Quality", "r.BloomQuality", "r.Bloom.ScreenPercentage",
    "r.SceneColorFringeQuality", "r.DefaultFeature.Bloom", "r.DefaultFeature.AutoExposure",
    "r.PostProcessAAQuality", "sg.ResolutionQuality", "sg.AntiAliasingQuality",
    "sg.TextureQuality", "sg.PostProcessQuality", "sg.ShadowQuality",
    "r.DynamicRes.OperationMode", "r.SecondaryScreenPercentage.GameViewport",
    "r.TemporalAA.HistoryScreenPercentage", "r.TSR.History.R11G11B10",
    "r.ScreenPercentage.Auto.PixelCountMultiplier",
    "r.ScreenPercentage.MinResolution", "r.ScreenPercentage.MaxResolution",
    "r.ViewTextureMipBias.Min", "r.ViewTextureMipBias.Offset",
    "r.Streaming.FullyLoadUsedTextures", "r.Streaming.UseFixedPoolSize",
    "r.DefaultFeature.MotionBlur", "r.TonemapperGamma",
    "r.SceneColorFringe.Max", "r.DepthOfFieldQuality",
    "r.Lumen.ScreenProbeGather.ScreenTraces", "r.Shadow.Virtual.Enable",
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def note(s):
    notes.append(str(s))
    ue.log("CLARITY " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def cvar(name):
    try:
        return ue.SystemLibrary.get_console_variable_float_value(name)
    except Exception:
        try:
            return ue.SystemLibrary.get_console_variable_int_value(name)
        except Exception as exc:
            return str(exc)


def dump_pp(actor):
    row = dict(label=actor.get_actor_label(), cls=actor.get_class().get_name())
    try:
        row["unbound"] = bool(actor.get_editor_property("unbound"))
    except Exception:
        pass
    try:
        settings = actor.get_editor_property("settings")
    except Exception:
        settings = None
    if settings is None:
        return row
    keys = [
        "override_motion_blur_amount", "motion_blur_amount",
        "override_depth_of_field_focal_distance", "depth_of_field_focal_distance",
        "override_depth_of_field_fstop", "depth_of_field_fstop",
        "override_depth_of_field_depth_blur_amount", "depth_of_field_depth_blur_amount",
        "override_bloom_intensity", "bloom_intensity",
        "override_auto_exposure_bias", "auto_exposure_bias",
        "override_auto_exposure_method", "auto_exposure_method",
        "override_sharpen", "sharpen",
        "override_scene_fringe_intensity", "scene_fringe_intensity",
        "override_vignette_intensity", "vignette_intensity",
        "override_film_grain_intensity", "film_grain_intensity",
    ]
    vals = {}
    for key in keys:
        try:
            vals[key] = settings.get_editor_property(key)
        except Exception:
            try:
                vals[key] = getattr(settings, key)
            except Exception:
                pass
    row["settings"] = {k: (str(v) if not isinstance(v, (int, float, bool)) else v) for k, v in vals.items()}
    return row


def dump_cam(actor):
    cam = actor.camera_component
    row = dict(
        label=actor.get_actor_label(),
        loc=[actor.get_actor_location().x, actor.get_actor_location().y, actor.get_actor_location().z],
        fov=cam.field_of_view,
    )
    for key in (
        "post_process_blend_weight", "constrain_aspect_ratio",
        "override_depth_of_field_focal_distance",
    ):
        try:
            row[key] = cam.get_editor_property(key)
        except Exception:
            pass
    try:
        pps = cam.get_editor_property("post_process_settings")
        row["pp_blend"] = cam.get_editor_property("post_process_blend_weight")
        row["motion_blur"] = getattr(pps, "motion_blur_amount", None)
        row["dof_focal"] = getattr(pps, "depth_of_field_focal_distance", None)
        row["sharpen"] = getattr(pps, "sharpen", None)
    except Exception as exc:
        row["pp_error"] = str(exc)
    return row


def tex_info(path):
    asset = ue.load_asset(path)
    if not asset:
        return dict(path=path, exists=False)
    row = dict(path=path, exists=True, cls=asset.get_class().get_name())
    for key in ("blueprint_get_size_x",):
        pass
    try:
        row["size"] = [int(asset.blueprint_get_size_x()), int(asset.blueprint_get_size_y())]
    except Exception:
        try:
            row["size"] = [int(asset.get_editor_property("imported_size").x), int(asset.get_editor_property("imported_size").y)]
        except Exception as exc:
            row["size_error"] = str(exc)
    for key in ("lod_bias", "filter", "mip_gen_settings", "srgb", "compression_settings", "lod_group"):
        try:
            row[key] = str(asset.get_editor_property(key))
        except Exception:
            pass
    return row


def inspect():
    yield from wait(3.0)
    w = world()
    report = dict(map=MAP, cvars={name: cvar(name) for name in CVARS})
    try:
        size = ue.WidgetLayoutLibrary.get_viewport_size(w)
        report["viewport"] = [size.x, size.y]
        pixels = float(size.x) * float(size.y)
        def pix(h):
            return h * abs(h) * (1920.0 / 1080.0)
        min_d, mid_d = pix(720), pix(2160)
        min_r, mid_r = pix(720), pix(1080)
        if pixels < min_d:
            lerped = pixels * min_r / min_d
        elif pixels > pix(4320):
            lerped = pixels * pix(1440) / pix(4320)
        else:
            t = max(0.0, min(1.0, (pixels - min_d) / (mid_d - min_d)))
            lerped = min_r + (mid_r - min_r) * t
        report["auto_screen_percentage_estimate"] = round(100.0 * (lerped / pixels) ** 0.5, 2)
    except Exception as exc:
        report["viewport"] = str(exc)
    volumes = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(w, ue.PostProcessVolume):
        volumes.append(dump_pp(actor))
    report["post_process_volumes"] = volumes
    cams = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(w, ue.CameraActor):
        cams.append(dump_cam(actor))
    report["cameras"] = cams
    textures = []
    for path in (
        "/Game/IslandStyle/Prototype03/Textures/T_Sand_D.T_Sand_D",
        "/Game/IslandStyle/Prototype06/Textures/T_Turf_D.T_Turf_D",
        "/Game/IslandStyle/Prototype07/Textures/T_Floor_D.T_Floor_D",
        "/Game/IslandStyle/Prototype14_4/LandWildlife/Meshes/SM_Crab_Beach.SM_Crab_Beach",
    ):
        textures.append(tex_info(path))
    # Broader texture sample from known Island Style folders.
    extra = []
    for folder in (
        "/Game/IslandStyle/Prototype03",
        "/Game/IslandStyle/Prototype06",
        "/Game/IslandStyle/Prototype07",
        "/Game/IslandStyle/Prototype13_2",
        "/Game/IslandStyle/Prototype12_4",
    ):
        try:
            assets = ue.EditorAssetLibrary.list_assets(folder, recursive=True, include_folder=False)
        except Exception:
            assets = []
        for asset_path in assets:
            if "/T_" not in asset_path and "Texture" not in asset_path:
                continue
            extra.append(tex_info(asset_path.split(".")[0] + "." + asset_path.rsplit("/", 1)[-1] if "." not in asset_path else asset_path))
            if len(extra) >= 24:
                break
        if len(extra) >= 24:
            break
    report["textures"] = textures
    report["texture_sample"] = extra
    (SAVED / "inspect.json").write_text(json.dumps(report, indent=1, default=str))
    note("inspect " + json.dumps(dict(cvars=report["cvars"], viewport=report["viewport"], volumes=len(volumes), cameras=len(cams))))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "inspect.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.SystemLibrary.execute_console_command(world(), "quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 180:
            raise TimeoutError("inspect timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), inspect()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)
