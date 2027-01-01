"""Read-only editor inspection of Sheltered Isle post-process, cameras and textures."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "VisualClarity"
MAP = "/Game/IslandStyle/Prototype14_4/L_WildlifeLab"
PP_KEYS = [
    "override_motion_blur_amount", "motion_blur_amount",
    "override_depth_of_field_focal_distance", "depth_of_field_focal_distance",
    "override_depth_of_field_fstop", "depth_of_field_fstop",
    "override_depth_of_field_sensor_width", "depth_of_field_sensor_width",
    "override_bloom_intensity", "bloom_intensity",
    "override_auto_exposure_bias", "auto_exposure_bias",
    "override_auto_exposure_method", "auto_exposure_method",
    "override_auto_exposure_min_brightness", "auto_exposure_min_brightness",
    "override_auto_exposure_max_brightness", "auto_exposure_max_brightness",
    "override_sharpen", "sharpen",
    "override_scene_fringe_intensity", "scene_fringe_intensity",
    "override_vignette_intensity", "vignette_intensity",
    "override_film_grain_intensity", "film_grain_intensity",
    "override_local_exposure_highlight_contrast_scale", "local_exposure_highlight_contrast_scale",
    "override_local_exposure_shadow_contrast_scale", "local_exposure_shadow_contrast_scale",
    "override_ambient_occlusion_intensity", "ambient_occlusion_intensity",
]


def prop(obj, key):
    try:
        value = obj.get_editor_property(key)
    except Exception as exc:
        return str(exc)
    if isinstance(value, (int, float, bool, str)) or value is None:
        return value
    return str(value)


def dump_settings(settings):
    return {key: prop(settings, key) for key in PP_KEYS}


def dump_pp(actor):
    row = dict(label=actor.get_actor_label(), cls=actor.get_class().get_name())
    for key in ("unbound", "priority", "blend_radius", "blend_weight", "enabled"):
        row[key] = prop(actor, key)
    try:
        row["settings"] = dump_settings(actor.get_editor_property("settings"))
    except Exception as exc:
        row["settings"] = str(exc)
    return row


def dump_cam(actor):
    cam = actor.camera_component
    row = dict(
        label=actor.get_actor_label(),
        loc=[actor.get_actor_location().x, actor.get_actor_location().y, actor.get_actor_location().z],
        rot=[actor.get_actor_rotation().pitch, actor.get_actor_rotation().yaw, actor.get_actor_rotation().roll],
        fov=cam.field_of_view,
        blend=prop(cam, "post_process_blend_weight"),
        constrain=prop(cam, "constrain_aspect_ratio"),
    )
    try:
        row["pp"] = dump_settings(cam.get_editor_property("post_process_settings"))
    except Exception as exc:
        row["pp"] = str(exc)
    return row


def tex_info(path):
    asset = ue.load_asset(path)
    if not asset:
        return dict(path=path, exists=False)
    row = dict(path=path, exists=True, cls=asset.get_class().get_name())
    try:
        row["resident"] = [int(asset.blueprint_get_size_x()), int(asset.blueprint_get_size_y())]
    except Exception as exc:
        row["resident_error"] = str(exc)
    try:
        imported = asset.get_editor_property("imported_size")
        row["imported"] = [int(imported.x), int(imported.y)]
    except Exception as exc:
        row["imported_error"] = str(exc)
    try:
        source = asset.get_editor_property("source")
        row["source"] = [int(source.get_size_x()), int(source.get_size_y())]
    except Exception as exc:
        row["source_error"] = str(exc)
    for key in (
        "lod_bias", "filter", "mip_gen_settings", "srgb", "compression_settings",
        "lod_group", "never_stream", "virtual_texture_streaming", "max_texture_size",
        "power_of_two_mode",
    ):
        row[key] = prop(asset, key)
    return row


def main():
    SAVED.mkdir(parents=True, exist_ok=True)
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    les.load_level(MAP)
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    volumes = [dump_pp(a) for a in actors if a.get_class().get_name() == "PostProcessVolume"]
    cameras = [dump_cam(a) for a in actors if isinstance(a, ue.CameraActor)]
    cine = [dump_cam(a) for a in actors if a.get_class().get_name() in ("CineCameraActor", "CameraActor")]
    textures = []
    for folder in (
        "/Game/IslandStyle/Prototype03/Textures",
        "/Game/IslandStyle/Prototype04/Textures",
        "/Game/IslandStyle/Prototype06/Textures",
        "/Game/IslandStyle/Prototype07/Textures",
        "/Game/IslandStyle/Prototype08/Textures",
        "/Game/IslandStyle/Prototype09/Textures",
    ):
        if not ue.EditorAssetLibrary.does_directory_exist(folder):
            continue
        for asset_path in ue.EditorAssetLibrary.list_assets(folder, recursive=True, include_folder=False):
            textures.append(tex_info(asset_path))
    world = ue.EditorLevelLibrary.get_editor_world()
    ws = world.get_world_settings() if world else None
    world_pp = None
    if ws:
        world_pp = dict(
            force_no_precomputed=prop(ws, "force_no_precomputed_lighting"),
        )
        try:
            world_pp["default_game_mode"] = str(ws.get_editor_property("default_game_mode"))
        except Exception:
            pass
    report = dict(
        map=MAP,
        actors=len(actors),
        post_process_volumes=volumes,
        cameras=cameras,
        cine_or_camera=len(cine),
        textures=textures,
        world=world_pp,
        labels=sorted({a.get_actor_label() for a in actors if a.get_actor_label().startswith(("Life_", "Look_", "Post"))}),
    )
    (SAVED / "inspect_map.json").write_text(json.dumps(report, indent=1, default=str))
    ue.log("CLARITY map inspect volumes=%s cameras=%s textures=%s" % (len(volumes), len(cameras), len(textures)))


main()
