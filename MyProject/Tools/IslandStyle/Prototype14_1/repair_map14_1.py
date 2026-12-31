"""Restore the stripped Prototype 14 manager and disturbance actor. Does not rebuild assets."""
import json
from pathlib import Path

import unreal as ue

ROOT = "/Game/IslandStyle/Prototype14"
LEVEL = ROOT + "/L_WildlifeLab"
POP = ROOT + "/LandWildlife/Regions/ShelteredIsle/DA_Population_BeachCrabs"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_1"
DISTURB = dict(start=(-3200, 1800, 80), end=(-600, 1800, 80), speed=180)


def repair():
    SAVED.mkdir(parents=True, exist_ok=True)
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    les.load_level(LEVEL)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    managers = [a for a in actors if a.get_class().get_name() == "LandWildlifeManager"]
    disturbances = [a for a in actors if a.get_class().get_name() == "LandDisturbanceActor"]
    cameras = [a.get_actor_label() for a in actors if a.get_actor_label().startswith("Life_0") and "Crab" in a.get_actor_label() or a.get_actor_label() in (
        "Life_01_BeachApproach", "Life_02_WestSand", "Life_03_RockyShore", "Life_04_TideLine",
        "Life_05_CloseCrab", "Life_06_Shelter", "Life_07_SailingBeach")]
    pop = ue.load_asset(POP)
    if not pop:
        raise RuntimeError("missing population asset")
    restored = []
    if not managers:
        mgr = eas.spawn_actor_from_class(ue.LandWildlifeManager, ue.Vector(-1800, 1600, 40))
        mgr.set_actor_label("LandWildlife_ShelteredIsle")
        mgr.set_folder_path("LandWildlife")
        mgr.set_editor_property("population", pop)
        mgr.set_editor_property("draw_debug", True)
        mgr.rebuild(1.0)
        managers = [mgr]
        restored.append("LandWildlife_ShelteredIsle")
    else:
        managers[0].set_editor_property("population", pop)
        managers[0].set_editor_property("draw_debug", True)
        managers[0].rebuild(1.0)
    if not disturbances:
        dist = eas.spawn_actor_from_class(ue.LandDisturbanceActor, ue.Vector(*DISTURB["start"]))
        dist.set_actor_label("DevDisturbance_BeachPass")
        dist.set_folder_path("LandWildlife")
        dist.set_editor_property("start", ue.Vector(*DISTURB["start"]))
        dist.set_editor_property("end", ue.Vector(*DISTURB["end"]))
        dist.set_editor_property("speed", DISTURB["speed"])
        dist.set_editor_property("auto_start", True)
        dist.set_editor_property("auto_start_delay", 6.0)
        dist.set_editor_property("show_marker", True)
        restored.append("DevDisturbance_BeachPass")
    if not ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError("failed to save " + LEVEL)
    st = managers[0].get_stats()
    report = dict(
        restored=restored,
        actors=len(eas.get_all_level_actors()),
        animals=st.animals,
        walkable=st.walkable_cells,
        shelters=st.shelters,
        cameras=cameras,
        manager=managers[0].get_actor_label(),
        disturbance=1 if disturbances or "DevDisturbance_BeachPass" in restored else 0,
    )
    (SAVED / "repair_report.json").write_text(json.dumps(report, indent=1))
    ue.log("LIFE141 repaired " + json.dumps(report))


repair()
