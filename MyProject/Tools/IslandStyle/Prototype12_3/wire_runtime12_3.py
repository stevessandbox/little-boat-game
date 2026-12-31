"""Wire Prototype 12.3 widget Construct and button events to runtime look switching."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_3"
WBP_PATH = "/Game/IslandStyle/Prototype12_3/UI/WBP_WaterLookViewer"
LEVEL = "/Game/IslandStyle/Prototype12_3/L_WaterLookViewer"
BEL = ue.BlueprintEditorLibrary
LOOKS = ("ClearRead", "NearBalanced", "LayerAlt")
PALETTES = ("Coral", "Rose", "Amber", "Ochre", "Violet", "Teal", "Muted")
CAMERAS = (
    ("SailingReef", "Look_01_SailingReef", "LookCam_SailingReef"),
    ("SailingShallow", "Look_02_SailingShallow", "LookCam_SailingShallow"),
    ("Overhead", "Look_07_Overhead", "LookCam_Overhead"),
    ("NearSurface", "Look_05_NearSurface", "LookCam_NearSurface"),
)
BUTTONS = {
    "Btn_ClearRead": ("ApplyWater", "ClearRead"),
    "Btn_NearBalanced": ("ApplyWater", "NearBalanced"),
    "Btn_LayerAlt": ("ApplyWater", "LayerAlt"),
    "Btn_OriginalCoral": ("ApplyCoral", "Original"),
    "Btn_RefinedCoral": ("ApplyCoral", "Refined"),
    "Btn_OrganicCoral": ("ApplyCoral", "Organic"),
    "Btn_SailingReef": ("ApplyCamera", "SailingReef"),
    "Btn_SailingShallow": ("ApplyCamera", "SailingShallow"),
    "Btn_Overhead": ("ApplyCamera", "Overhead"),
    "Btn_NearSurface": ("ApplyCamera", "NearSurface"),
}
FUNCS = ("ProbeFn", "RefreshStatus", "ApplyWater", "ApplyCoral", "ApplyCamera")


def check(r, op):
    if not r:
        raise RuntimeError("UW123: " + op)
    return r


def connect(a, b, op):
    check(a and b and a.is_valid() and b.is_valid() and a.try_create_connection(b), op)


def call(graph, path):
    return check(graph.add_call_function_node(path), "call " + path)


def getv(graph, name):
    return check(graph.add_get_member_variable_node(name), "get " + name)


def setv(graph, name):
    return check(graph.add_set_member_variable_node(name), "set " + name)


def exec_in(node):
    pin = node.find_execute_pin()
    if pin and pin.is_valid():
        return pin
    pin = node.find_input_pin("Exec")
    check(pin and pin.is_valid(), "exec pin " + str(node.get_name()))
    return pin


def then_out(node):
    pin = node.find_then_pin()
    if pin and pin.is_valid():
        return pin
    pin = node.find_output_pin("then")
    check(pin and pin.is_valid(), "then pin " + str(node.get_name()))
    return pin


def make_fn(wbp, name, inputs):
    try:
        BEL.remove_function_graph(wbp, name)
    except Exception:
        pass
    graph = check(ue.BlueprintGraphEditor.create_and_edit_function_graph(wbp, name), "create " + name)
    pins = {}
    for input_name, pin_type in inputs:
        pins[input_name] = graph.add_graph_input_parameter(input_name, pin_type)
    graph.set_function_is_public()
    return graph, pins


def compile_widget(wbp, op):
    umg = ue.get_editor_subsystem(ue.WidgetBlueprintEditorSubsystem)
    ok = umg.compile_widget_blueprint(wbp)
    if not ok:
        errors = []
        for name in FUNCS + ("EventGraph",):
            graph = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, name)
            if not graph:
                continue
            for node in graph.list_nodes_with_errors() or []:
                errors.append(name + ":" + str(node.get_node_title()) + ":" + str(getattr(node, "error_msg", "")))
        raise RuntimeError("UW123: compile " + op + " " + json.dumps(errors))
    return True


def wire_refresh(wbp):
    g, _ = make_fn(wbp, "RefreshStatus", [])
    water = getv(g, "ActiveWater")
    coral = getv(g, "ActiveCoral")
    camera = getv(g, "ActiveCamera")
    cat1 = call(g, "/Script/Engine.KismetStringLibrary.Concat_StrStr")
    cat2 = call(g, "/Script/Engine.KismetStringLibrary.Concat_StrStr")
    cat3 = call(g, "/Script/Engine.KismetStringLibrary.Concat_StrStr")
    cat4 = call(g, "/Script/Engine.KismetStringLibrary.Concat_StrStr")
    to_text = call(g, "/Script/Engine.KismetTextLibrary.Conv_StringToText")
    status = getv(g, "Txt_Status")
    set_text = call(g, "/Script/UMG.TextBlock.SetText")
    connect(g.find_graph_entry_pin(), set_text.find_execute_pin(), "refresh exec")
    connect(water.find_output_pin("ActiveWater"), cat1.find_input_pin("A"), "water A")
    cat1.find_input_pin("B").set_pin_value("  |  ")
    connect(cat1.find_output_pin("ReturnValue"), cat2.find_input_pin("A"), "cat2 A")
    connect(coral.find_output_pin("ActiveCoral"), cat2.find_input_pin("B"), "coral B")
    connect(cat2.find_output_pin("ReturnValue"), cat3.find_input_pin("A"), "cat3 A")
    cat3.find_input_pin("B").set_pin_value(" Coral  |  ")
    connect(cat3.find_output_pin("ReturnValue"), cat4.find_input_pin("A"), "cat4 A")
    connect(camera.find_output_pin("ActiveCamera"), cat4.find_input_pin("B"), "camera B")
    connect(cat4.find_output_pin("ReturnValue"), to_text.find_input_pin("InString"), "to text")
    connect(status.find_output_pin("Txt_Status"), set_text.find_input_pin("self"), "status self")
    connect(to_text.find_output_pin("ReturnValue"), set_text.find_input_pin("InText"), "status text")


def wire_apply_water(wbp):
    g, pins = make_fn(wbp, "ApplyWater", [("Look", BEL.get_basic_type_by_name("string"))])
    set_active = setv(g, "ActiveWater")
    connect(g.find_graph_entry_pin(), set_active.find_execute_pin(), "water set active")
    connect(pins["Look"], set_active.find_input_pin("ActiveWater"), "water look in")

    get_bodies = call(g, "/Script/Engine.GameplayStatics.GetAllActorsOfClass")
    get_zones = call(g, "/Script/Engine.GameplayStatics.GetAllActorsOfClass")
    get_bodies.find_input_pin("ActorClass").set_pin_value("/Script/Water.WaterBodyOcean")
    get_zones.find_input_pin("ActorClass").set_pin_value("/Script/Water.WaterZone")
    body_get = call(g, "/Script/Engine.KismetArrayLibrary.Array_Get")
    zone_get = call(g, "/Script/Engine.KismetArrayLibrary.Array_Get")
    connect(then_out(set_active), get_bodies.find_execute_pin(), "water get bodies")
    connect(then_out(get_bodies), get_zones.find_execute_pin(), "water get zones")
    connect(get_bodies.find_output_pin("OutActors"), body_get.find_input_pin("TargetArray"), "bodies array")
    connect(get_zones.find_output_pin("OutActors"), zone_get.find_input_pin("TargetArray"), "zones array")
    body_get.find_input_pin("Index").set_pin_value("0")
    zone_get.find_input_pin("Index").set_pin_value("0")

    cast_body = check(g.create_node_from_name("Utilities|Casting|CastToWaterBodyOcean", ue.Vector2D(400, 0), []), "cast ocean")
    cast_zone = check(g.create_node_from_name("Utilities|Casting|CastToWaterZone", ue.Vector2D(400, 160), []), "cast zone")
    connect(then_out(get_zones), cast_body.find_execute_pin(), "cast body exec")
    connect(body_get.find_output_pin("Item"), cast_body.find_input_pin("Object"), "cast body obj")
    connect(then_out(cast_body), cast_zone.find_execute_pin(), "cast zone exec")
    connect(zone_get.find_output_pin("Item"), cast_zone.find_input_pin("Object"), "cast zone obj")

    get_comp = call(g, "/Script/Water.WaterBody.GetWaterBodyComponent")
    connect(cast_body.find_output_pin("AsWater Body Ocean"), get_comp.find_input_pin("self"), "comp self")

    prev = then_out(cast_zone)
    for look in LOOKS:
        eq = call(g, "/Script/Engine.KismetStringLibrary.EqualEqual_StrStr")
        branch = g.add_branch_node()
        eq.find_input_pin("B").set_pin_value(look)
        connect(pins["Look"], eq.find_input_pin("A"), look + " eq A")
        connect(prev, branch.find_execute_pin(), look + " branch")
        connect(eq.find_output_pin("ReturnValue"), branch.find_input_pin("Condition"), look + " cond")
        set_ocean = call(g, "/Script/Water.WaterBodyComponent.SetWaterMaterial")
        set_lod = call(g, "/Script/Water.WaterBodyComponent.SetWaterStaticMeshMaterial")
        set_far = call(g, "/Script/Water.WaterZone.SetFarMeshMaterial")
        ocean = getv(g, "Ocean" + look)
        lod = getv(g, "Lod" + look)
        far = getv(g, "Far" + look)
        connect(branch.find_output_pin("then"), set_ocean.find_execute_pin(), look + " ocean exec")
        connect(get_comp.find_output_pin("ReturnValue"), set_ocean.find_input_pin("self"), look + " ocean self")
        connect(ocean.find_output_pin("Ocean" + look), set_ocean.find_input_pin("InMaterial"), look + " ocean mat")
        connect(then_out(set_ocean), set_lod.find_execute_pin(), look + " lod exec")
        connect(get_comp.find_output_pin("ReturnValue"), set_lod.find_input_pin("self"), look + " lod self")
        connect(lod.find_output_pin("Lod" + look), set_lod.find_input_pin("InMaterial"), look + " lod mat")
        connect(then_out(set_lod), set_far.find_execute_pin(), look + " far exec")
        connect(cast_zone.find_output_pin("AsWater Zone"), set_far.find_input_pin("self"), look + " far self")
        connect(far.find_output_pin("Far" + look), set_far.find_input_pin("InFarMaterial"), look + " far mat")
        refresh = call(g, WBP_PATH + ".WBP_WaterLookViewer_C.RefreshStatus")
        connect(then_out(set_far), refresh.find_execute_pin(), look + " refresh")
        prev = branch.find_output_pin("else")


def wire_apply_camera(wbp):
    g, pins = make_fn(wbp, "ApplyCamera", [("View", BEL.get_basic_type_by_name("string"))])
    set_active = setv(g, "ActiveCamera")
    connect(g.find_graph_entry_pin(), set_active.find_execute_pin(), "cam set active")
    connect(pins["View"], set_active.find_input_pin("ActiveCamera"), "cam view in")
    get_pc = call(g, "/Script/Engine.GameplayStatics.GetPlayerController")
    get_pc.find_input_pin("PlayerIndex").set_pin_value("0")
    prev = then_out(set_active)
    for key, _label, tag in CAMERAS:
        eq = call(g, "/Script/Engine.KismetStringLibrary.EqualEqual_StrStr")
        eq.find_input_pin("B").set_pin_value(key)
        connect(pins["View"], eq.find_input_pin("A"), key + " view eq")
        branch = g.add_branch_node()
        connect(prev, branch.find_execute_pin(), key + " cam branch")
        connect(eq.find_output_pin("ReturnValue"), branch.find_input_pin("Condition"), key + " cam cond")
        get_cams = call(g, "/Script/Engine.GameplayStatics.GetAllActorsOfClassWithTag")
        get_cams.find_input_pin("ActorClass").set_pin_value("/Script/Engine.CameraActor")
        get_cams.find_input_pin("Tag").set_pin_value(tag)
        cam_get = call(g, "/Script/Engine.KismetArrayLibrary.Array_Get")
        cam_get.find_input_pin("Index").set_pin_value("0")
        cast_cam = check(g.create_node_from_name("Utilities|Casting|CastToCameraActor", ue.Vector2D(500, 80), []), "cast camera")
        set_view = call(g, "/Script/Engine.PlayerController.SetViewTargetWithBlend")
        refresh = call(g, WBP_PATH + ".WBP_WaterLookViewer_C.RefreshStatus")
        connect(branch.find_output_pin("then"), get_cams.find_execute_pin(), key + " get cams")
        connect(get_cams.find_output_pin("OutActors"), cam_get.find_input_pin("TargetArray"), key + " cam array")
        connect(then_out(get_cams), cast_cam.find_execute_pin(), key + " cast cam")
        connect(cam_get.find_output_pin("Item"), cast_cam.find_input_pin("Object"), key + " cam obj")
        connect(then_out(cast_cam), set_view.find_execute_pin(), key + " set view")
        connect(get_pc.find_output_pin("ReturnValue"), set_view.find_input_pin("self"), key + " pc")
        connect(cast_cam.find_output_pin("AsCamera Actor"), set_view.find_input_pin("NewViewTarget"), key + " target")
        connect(then_out(set_view), refresh.find_execute_pin(), key + " cam refresh")
        prev = branch.find_output_pin("else")


def select_material(g, palette_pin, prefix):
    last = None
    for i, pal in enumerate(PALETTES):
        eq = call(g, "/Script/Engine.KismetStringLibrary.EqualEqual_StrStr")
        eq.find_input_pin("B").set_pin_value(pal)
        connect(palette_pin, eq.find_input_pin("A"), prefix + pal + " pal eq")
        mat = getv(g, prefix + pal)
        sel = check(g.create_node_from_name("Utilities|Select", ue.Vector2D(900, 40 * i), []), "select " + prefix + pal)
        connect(eq.find_output_pin("ReturnValue"), sel.find_input_pin("Index"), prefix + pal + " sel idx")
        if last:
            connect(last, sel.find_input_pin("Option 0"), prefix + pal + " prev")
        connect(mat.find_output_pin(prefix + pal), sel.find_input_pin("Option 1"), prefix + pal + " mat")
        last = sel.find_output_pin("ReturnValue")
    return last


def wire_apply_coral(wbp):
    g, pins = make_fn(wbp, "ApplyCoral", [("Palette", BEL.get_basic_type_by_name("string"))])
    set_active = setv(g, "ActiveCoral")
    connect(g.find_graph_entry_pin(), set_active.find_execute_pin(), "coral set active")
    connect(pins["Palette"], set_active.find_input_pin("ActiveCoral"), "coral pal in")
    get_actors = call(g, "/Script/Engine.GameplayStatics.GetAllActorsOfClass")
    get_actors.find_input_pin("ActorClass").set_pin_value("/Script/Engine.Actor")
    connect(then_out(set_active), get_actors.find_execute_pin(), "coral actors")
    foreach_a = check(g.add_macro_node("/Engine/EditorBlueprintResources/StandardMacros.StandardMacros:ForEachLoop"), "foreach actors")
    connect(then_out(get_actors), exec_in(foreach_a), "foreach actors exec")
    connect(get_actors.find_output_pin("OutActors"), foreach_a.find_input_pin("Array"), "foreach actors array")
    get_comps = call(g, "/Script/Engine.Actor.K2_GetComponentsByClass")
    get_comps.find_input_pin("ComponentClass").set_pin_value("/Script/Engine.InstancedStaticMeshComponent")
    connect(foreach_a.find_output_pin("Array Element"), get_comps.find_input_pin("self"), "comps self")
    foreach_c = check(g.add_macro_node("/Engine/EditorBlueprintResources/StandardMacros.StandardMacros:ForEachLoop"), "foreach comps")
    connect(foreach_a.find_output_pin("LoopBody"), exec_in(foreach_c), "foreach comps exec")
    connect(get_comps.find_output_pin("ReturnValue"), foreach_c.find_input_pin("Array"), "foreach comps array")
    cast_ism = check(g.create_node_from_name("Utilities|Casting|CastToInstancedStaticMeshComponent", ue.Vector2D(520, 200), []), "cast ism")
    connect(foreach_c.find_output_pin("LoopBody"), cast_ism.find_execute_pin(), "cast ism exec")
    connect(foreach_c.find_output_pin("Array Element"), cast_ism.find_input_pin("Object"), "cast ism obj")
    num = call(g, "/Script/Engine.PrimitiveComponent.GetNumMaterials")
    connect(cast_ism.find_output_pin("AsInstanced Static Mesh Component"), num.find_input_pin("self"), "num self")
    forloop = check(g.add_macro_node("/Engine/EditorBlueprintResources/StandardMacros.StandardMacros:ForLoop"), "for slots")
    connect(then_out(cast_ism), forloop.find_execute_pin(), "for slots exec")
    forloop.find_input_pin("FirstIndex").set_pin_value("0")
    last = call(g, "/Script/Engine.KismetMathLibrary.Add_IntInt")
    last.find_input_pin("B").set_pin_value("-1")
    connect(num.find_output_pin("ReturnValue"), last.find_input_pin("A"), "last index")
    connect(last.find_output_pin("ReturnValue"), forloop.find_input_pin("LastIndex"), "for last")
    get_mat = call(g, "/Script/Engine.PrimitiveComponent.GetMaterial")
    connect(cast_ism.find_output_pin("AsInstanced Static Mesh Component"), get_mat.find_input_pin("self"), "get mat self")
    connect(forloop.find_output_pin("Index"), get_mat.find_input_pin("ElementIndex"), "get mat idx")
    obj_name = call(g, "/Script/Engine.KismetSystemLibrary.GetObjectName")
    connect(get_mat.find_output_pin("ReturnValue"), obj_name.find_input_pin("Object"), "mat name")
    contains = call(g, "/Script/Engine.KismetStringLibrary.Contains")
    contains.find_input_pin("Substring").set_pin_value("MI_UW_Coral_")
    connect(obj_name.find_output_pin("ReturnValue"), contains.find_input_pin("SearchIn"), "contains coral")
    branch = g.add_branch_node()
    connect(forloop.find_output_pin("LoopBody"), branch.find_execute_pin(), "coral branch")
    connect(contains.find_output_pin("ReturnValue"), branch.find_input_pin("Condition"), "coral cond")
    strip1 = call(g, "/Script/Engine.KismetStringLibrary.Replace")
    strip1.find_input_pin("From").set_pin_value("MI_UW_Coral_")
    strip1.find_input_pin("To").set_pin_value("")
    connect(obj_name.find_output_pin("ReturnValue"), strip1.find_input_pin("SourceString"), "strip1")
    strip2 = call(g, "/Script/Engine.KismetStringLibrary.Replace")
    strip2.find_input_pin("From").set_pin_value("_Refined")
    strip2.find_input_pin("To").set_pin_value("")
    connect(strip1.find_output_pin("ReturnValue"), strip2.find_input_pin("SourceString"), "strip2")
    strip3 = call(g, "/Script/Engine.KismetStringLibrary.Replace")
    strip3.find_input_pin("From").set_pin_value("_Organic")
    strip3.find_input_pin("To").set_pin_value("")
    connect(strip2.find_output_pin("ReturnValue"), strip3.find_input_pin("SourceString"), "strip3")

    prev = branch.find_output_pin("then")
    for pal_name, prefix in (("Original", "Orig"), ("Refined", "Refined"), ("Organic", "Organic")):
        eq = call(g, "/Script/Engine.KismetStringLibrary.EqualEqual_StrStr")
        eq.find_input_pin("B").set_pin_value(pal_name)
        connect(pins["Palette"], eq.find_input_pin("A"), pal_name + " coral eq")
        pbranch = g.add_branch_node()
        connect(prev, pbranch.find_execute_pin(), pal_name + " coral branch")
        connect(eq.find_output_pin("ReturnValue"), pbranch.find_input_pin("Condition"), pal_name + " coral cond")
        chosen = select_material(g, strip3.find_output_pin("ReturnValue"), prefix)
        set_mat = call(g, "/Script/Engine.PrimitiveComponent.SetMaterial")
        connect(pbranch.find_output_pin("then"), set_mat.find_execute_pin(), pal_name + " set mat")
        connect(cast_ism.find_output_pin("AsInstanced Static Mesh Component"), set_mat.find_input_pin("self"), pal_name + " set self")
        connect(forloop.find_output_pin("Index"), set_mat.find_input_pin("ElementIndex"), pal_name + " set idx")
        connect(chosen, set_mat.find_input_pin("Material"), pal_name + " set mat pin")
        prev = pbranch.find_output_pin("else")
    refresh = call(g, WBP_PATH + ".WBP_WaterLookViewer_C.RefreshStatus")
    connect(foreach_a.find_output_pin("Completed"), refresh.find_execute_pin(), "coral refresh")


def find_event(graph, title_part):
    for node in graph.list_all_nodes() or []:
        title = str(node.get_node_title())
        if title_part.lower() in title.lower():
            return node
    return None


def wire_construct(wbp):
    g = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, "EventGraph")
    event = find_event(g, "Event Construct")
    check(event, "Construct event")
    water = call(g, WBP_PATH + ".WBP_WaterLookViewer_C.ApplyWater")
    coral = call(g, WBP_PATH + ".WBP_WaterLookViewer_C.ApplyCoral")
    camera = call(g, WBP_PATH + ".WBP_WaterLookViewer_C.ApplyCamera")
    water.find_input_pin("Look").set_pin_value("ClearRead")
    coral.find_input_pin("Palette").set_pin_value("Original")
    camera.find_input_pin("View").set_pin_value("SailingReef")
    connect(then_out(event), water.find_execute_pin(), "construct water")
    connect(then_out(water), coral.find_execute_pin(), "construct coral")
    connect(then_out(coral), camera.find_execute_pin(), "construct camera")


def wire_buttons(wbp):
    umg = ue.get_editor_subsystem(ue.WidgetBlueprintEditorSubsystem)
    g = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, "EventGraph")
    for btn, (fn, value) in BUTTONS.items():
        event = find_event(g, "On Clicked (" + btn + ")")
        if not event:
            try:
                umg.bind_to_event_property(wbp, "OnClicked", btn, ue.Button)
            except Exception:
                pass
            g = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, "EventGraph")
            event = find_event(g, "On Clicked (" + btn + ")")
        check(event, "button event " + btn)
        apply = call(g, WBP_PATH + ".WBP_WaterLookViewer_C." + fn)
        pin_name = "Look" if fn == "ApplyWater" else ("Palette" if fn == "ApplyCoral" else "View")
        apply.find_input_pin(pin_name).set_pin_value(value)
        connect(then_out(event), apply.find_execute_pin(), btn + " click")


def tag_cameras():
    check(ue.EditorLoadingAndSavingUtils.load_map(LEVEL), "load viewer map")
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    cams = {a.get_actor_label(): a for a in eas.get_all_level_actors() if isinstance(a, ue.CameraActor)}
    tagged = []
    for _key, label, tag in CAMERAS:
        cam = check(cams.get(label), "camera " + label)
        tags = [str(t) for t in (cam.tags or [])]
        if tag not in tags:
            cam.tags = list(cam.tags or []) + [tag]
        tagged.append({"label": label, "tag": tag, "loc": [cam.get_actor_location().x, cam.get_actor_location().y, cam.get_actor_location().z]})
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save tagged cameras")
    return tagged


def wire():
    wbp = check(ue.load_asset(WBP_PATH), "load widget")
    for name in FUNCS:
        try:
            BEL.remove_function_graph(wbp, name)
        except Exception:
            pass
    wire_refresh(wbp)
    compile_widget(wbp, "refresh")
    wire_apply_water(wbp)
    compile_widget(wbp, "water")
    wire_apply_camera(wbp)
    compile_widget(wbp, "camera")
    wire_apply_coral(wbp)
    compile_widget(wbp, "coral")
    wire_construct(wbp)
    wire_buttons(wbp)
    compile_widget(wbp, "widget final")
    ue.EditorAssetLibrary.save_loaded_asset(wbp)
    tagged = tag_cameras()
    (SAVED / "wire_report.json").write_text(json.dumps({"cameras": tagged}, indent=1))
    ue.log("UW123 wired runtime UI")


wire()
