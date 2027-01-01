"""Inspect Custom Depth, crab meshes and outline assets. Does not save the map."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "CrabOutline"
MAP = "/Game/IslandStyle/Prototype14_4/L_WildlifeLab"


def world():
    loaded = ue.EditorLevelLibrary.get_editor_world() if hasattr(ue, "EditorLevelLibrary") else None
    if loaded:
        return loaded
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def cvar(name):
    try:
        return ue.SystemLibrary.get_console_variable_float_value(name)
    except Exception as exc:
        return str(exc)


def mesh_rows():
    rows = []
    for actor in actors(ue.Actor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.get_editor_property("static_mesh")
            rows.append(dict(
                actor=actor.get_actor_label(),
                component=comp.get_name(),
                mesh=mesh.get_name() if mesh else None,
                instances=comp.get_instance_count(),
                custom_depth=bool(comp.get_editor_property("render_custom_depth")),
                stencil=int(comp.get_editor_property("custom_depth_stencil_value")),
            ))
    return rows


def main():
    SAVED.mkdir(parents=True, exist_ok=True)
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    les.load_level(MAP)
    cams = [a.get_actor_label() for a in actors(ue.CameraActor)]
    volumes = []
    for volume in actors(ue.PostProcessVolume):
        volumes.append(dict(
            label=volume.get_actor_label(),
            unbound=bool(volume.get_editor_property("unbound")),
            enabled=bool(volume.get_editor_property("enabled")),
        ))
    report = dict(
        map=MAP,
        custom_depth=cvar("r.CustomDepth"),
        outline_mode=cvar("crab.Outline.Mode"),
        screen_percentage=cvar("r.ScreenPercentage"),
        aa=cvar("r.AntiAliasingMethod"),
        material_exists=ue.EditorAssetLibrary.does_asset_exist("/Game/IslandStyle/CrabOutline/M_CrabOutline"),
        cameras=cams,
        volumes=volumes,
        meshes=mesh_rows(),
        wildlife=[a.get_actor_label() for a in actors(ue.LandWildlifeManager)],
    )
    (SAVED / "inspect.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    ue.log("CRABOUTLINE inspect " + json.dumps(report))


main()
