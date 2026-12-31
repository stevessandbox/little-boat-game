"""Probe UE 5.9 Python APIs used to build the Prototype 12.3 viewer UI."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_3"
SAVED.mkdir(parents=True, exist_ok=True)

out = {
    "has_umg_subsystem": hasattr(ue, "WidgetBlueprintEditorSubsystem"),
    "has_graph_editor": hasattr(ue, "BlueprintGraphEditor"),
    "has_blueprint_factory": hasattr(ue, "BlueprintFactory"),
    "has_widget_factory": hasattr(ue, "WidgetBlueprintFactory"),
    "umg_methods": [],
    "graph_methods": [],
    "cameras": [],
}

if hasattr(ue, "WidgetBlueprintEditorSubsystem"):
    cls = ue.WidgetBlueprintEditorSubsystem
    out["umg_methods"] = [n for n in dir(cls) if not n.startswith("_")]
if hasattr(ue, "BlueprintGraphEditor"):
    cls = ue.BlueprintGraphEditor
    out["graph_methods"] = [n for n in dir(cls) if not n.startswith("_")]

MAP = "/Game/IslandStyle/Prototype12_2/L_ShelteredIsle_ReefTune"
if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
    raise RuntimeError("load " + MAP)
eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    if isinstance(a, ue.CameraActor):
        loc = a.get_actor_location()
        rot = a.get_actor_rotation()
        out["cameras"].append({
            "label": a.get_actor_label(),
            "folder": str(a.get_folder_path()),
            "loc": [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)],
            "rot": [round(rot.pitch, 2), round(rot.yaw, 2), round(rot.roll, 2)],
            "fov": a.camera_component.field_of_view,
        })

(SAVED / "probe_ui.json").write_text(json.dumps(out, indent=1))
ue.log("UW123 probe " + json.dumps({k: out[k] if k.endswith("methods") or k.startswith("has_") else (len(out[k]) if k == "cameras" else out[k]) for k in out}))
