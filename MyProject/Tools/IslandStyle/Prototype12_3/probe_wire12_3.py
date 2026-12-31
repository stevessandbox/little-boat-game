"""Dump remaining Blueprint pin and widget-event details for Prototype 12.3."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_3"
WBP = "/Game/IslandStyle/Prototype12_3/UI/WBP_WaterLookViewer"
BEL = ue.BlueprintEditorLibrary


def pin_names(node):
    def names(pins):
        out = []
        for pin in pins or []:
            out.append({
                "name": str(pin.get_pin_name()),
                "dir": str(pin.get_pin_direction()),
                "type": str(pin.get_pin_type_display_string()),
            })
        return out
    return {
        "in": names(node.list_input_pins()),
        "out": names(node.list_output_pins()),
        "exec": bool(node.find_execute_pin() and node.find_execute_pin().is_valid()),
        "then": bool(node.find_then_pin() and node.find_then_pin().is_valid()),
    }


def main():
    wbp = ue.load_asset(WBP)
    umg = ue.get_editor_subsystem(ue.WidgetBlueprintEditorSubsystem)
    bind_ok = {}
    for name in ("Btn_ClearRead", "Btn_NearBalanced"):
        try:
            bind_ok[name] = bool(umg.bind_to_event_property(wbp, "OnClicked", name, ue.Button))
        except Exception as exc:
            bind_ok[name] = str(exc)
    try:
        BEL.remove_function_graph(wbp, "ProbeFn")
    except Exception:
        pass
    g = ue.BlueprintGraphEditor.create_and_edit_function_graph(wbp, "ProbeFn")
    foreach = g.add_macro_node("/Engine/EditorBlueprintResources/StandardMacros.StandardMacros:ForEachLoop")
    forloop = g.add_macro_node("/Engine/EditorBlueprintResources/StandardMacros.StandardMacros:ForLoop")
    vec = g.add_call_function_node("/Script/Engine.KismetMathLibrary.EqualEqual_VectorVector")
    vec_set = {}
    for value in ("-1400.0,8200.0,550.0", "-1400, 8200, 550", "X=-1400 Y=8200 Z=550"):
        vec_set[value] = bool(vec.find_input_pin("B").set_pin_value(value))
    event = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, "EventGraph")
    event_nodes = []
    for node in event.list_all_nodes():
        event_nodes.append({
            "name": str(node.get_name()),
            "class": node.get_class().get_name(),
            "title": str(node.get_node_title()),
            "creation": event.get_creation_name_for_node(node),
        })
    bindings = []
    try:
        for b in wbp.get_editor_property("bindings"):
            bindings.append(str(b))
    except Exception as exc:
        bindings = [str(exc)]
    out = {
        "bind_ok": bind_ok,
        "foreach": pin_names(foreach),
        "forloop": pin_names(forloop),
        "vec_set": vec_set,
        "event_nodes": event_nodes,
        "bindings": bindings,
        "umg_bind": [n for n in dir(umg) if "bind" in n.lower() or "event" in n.lower()],
    }
    (SAVED / "probe_wire2.json").write_text(json.dumps(out, indent=1, default=str))
    ue.log("UW123 probe wire2 " + json.dumps({"events": len(event_nodes), "bind": bind_ok}))


main()
