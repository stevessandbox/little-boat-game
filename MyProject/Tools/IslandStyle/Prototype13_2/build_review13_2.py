"""Add an isolated Prototype 13.2 runtime ground review panel.

Only writes under /Game/IslandStyle/Prototype13_2. Switching looks sets
landscape scalar parameters and does not save the map.
"""
import json
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from looks13_2 import LOOKS, PANEL  # noqa: E402

ROOT = "/Game/IslandStyle/Prototype13_2"
LEVEL = ROOT + "/L_GroundLab"
UI = ROOT + "/UI"
WBP_PATH = UI + "/WBP_GroundReview"
BP_PATH = UI + "/BP_GroundReview"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype13_2"
EAL = ue.EditorAssetLibrary
BEL = ue.BlueprintEditorLibrary
PANEL_LOOKS = [spec for spec in LOOKS if spec["name"] in PANEL]
BUTTONS = {"Btn_" + spec["name"]: spec["name"] for spec in PANEL_LOOKS}
FUNCS = ("RefreshStatus", "ApplyLook")
SCALARS = (
    "FloorTile", "SandTile", "SandTile2", "RockTile",
    "WarpAmount", "MacroAmount", "SoftAmount", "BedAmount", "SandMix", "NearTurf",
    "FloorNormal", "SoilDetail", "TurfDetail", "SandDetail",
    "SwapAmount", "EdgeAmount", "SoilNormal", "TurfNormal",
)


def check(r, op):
    if not r:
        raise RuntimeError("GROUND13_2R: " + op)
    return r


def umg():
    return ue.get_editor_subsystem(ue.WidgetBlueprintEditorSubsystem)


def add_widget(wbp, cls, name, parent=None):
    info = umg().create_and_add_widget(wbp, cls, name, parent, -1)
    widget = info.get_editor_property("widget")
    check(widget, "add widget " + name)
    return widget, info.get_editor_property("slot")


def style_text(block, text, size, color=None):
    block.set_text(text)
    font = block.get_editor_property("font")
    font.size = size
    block.set_editor_property("font", font)
    if color:
        block.set_color_and_opacity(ue.SlateColor(specified_color=color))


def make_button(wbp, parent, name, label):
    size, slot = add_widget(wbp, ue.SizeBox, "Size_" + name, parent)
    size.set_width_override(240)
    size.set_height_override(36)
    slot.set_padding(ue.Margin(0, 3, 0, 3))
    btn, _ = add_widget(wbp, ue.Button, name, size)
    btn.set_background_color(ue.LinearColor(0.10, 0.16, 0.20, 0.92))
    txt, tslot = add_widget(wbp, ue.TextBlock, "Txt_" + name, btn)
    style_text(txt, label, 14, ue.LinearColor(0.95, 0.97, 0.98, 1.0))
    tslot.set_horizontal_alignment(ue.HorizontalAlignment.H_ALIGN_CENTER)
    tslot.set_vertical_alignment(ue.VerticalAlignment.V_ALIGN_CENTER)
    umg().toggle_widget_as_variable(wbp, btn, True, True)
    return btn


def connect(a, b, op):
    check(a and b and a.is_valid() and b.is_valid() and a.try_create_connection(b), op)


def call(graph, path):
    return check(graph.add_call_function_node(path), "call " + path)


def getv(graph, name):
    return check(graph.add_get_member_variable_node(name), "get " + name)


def setv(graph, name):
    return check(graph.add_set_member_variable_node(name), "set " + name)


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
    ok = umg().compile_widget_blueprint(wbp)
    if not ok:
        errors = []
        for name in FUNCS + ("EventGraph",):
            graph = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, name)
            if not graph:
                continue
            for node in graph.list_nodes_with_errors() or []:
                errors.append(name + ":" + str(node.get_node_title()) + ":" + str(getattr(node, "error_msg", "")))
        raise RuntimeError("GROUND13_2R: compile " + op + " " + json.dumps(errors))
    return True


def find_event(graph, title_part):
    for node in graph.list_all_nodes() or []:
        title = str(node.get_node_title())
        if title_part.lower() in title.lower():
            return node
    return None


def build_widget():
    if EAL.does_asset_exist(WBP_PATH):
        EAL.delete_asset(WBP_PATH)
    wbp = check(umg().create_widget_blueprint(UI, "WBP_GroundReview", ue.UserWidget), "create widget")
    canvas, _ = add_widget(wbp, ue.CanvasPanel, "RootCanvas")
    panel, pslot = add_widget(wbp, ue.Border, "Panel", canvas)
    panel.set_brush_color(ue.LinearColor(0.03, 0.06, 0.08, 0.82))
    panel.set_padding(ue.Margin(12, 10, 12, 10))
    pslot.set_anchors(ue.Anchors(minimum=ue.Vector2D(0, 0), maximum=ue.Vector2D(0, 0)))
    pslot.set_alignment(ue.Vector2D(0, 0))
    pslot.set_position(ue.Vector2D(16, 16))
    pslot.set_auto_size(True)
    box, _ = add_widget(wbp, ue.VerticalBox, "MenuBox", panel)
    title, _ = add_widget(wbp, ue.TextBlock, "Title", box)
    style_text(title, "Ground Review", 18, ue.LinearColor(0.92, 0.96, 0.98, 1.0))
    status, _ = add_widget(wbp, ue.TextBlock, "Txt_Status", box)
    style_text(status, "Active look: Combined — Prototype 13", 15, ue.LinearColor(0.78, 0.90, 0.86, 1.0))
    umg().toggle_widget_as_variable(wbp, status, True, True)
    hint, _ = add_widget(wbp, ue.TextBlock, "Hint", box)
    style_text(hint, "Sail and look as usual. Click a look to switch.", 12, ue.LinearColor(0.70, 0.78, 0.82, 1.0))
    for spec in PANEL_LOOKS:
        make_button(wbp, box, "Btn_" + spec["name"], spec["label"])
    check(umg().compile_widget_blueprint(wbp), "compile widget tree")
    EAL.save_loaded_asset(wbp)
    return wbp


def add_vars(wbp):
    BEL.add_member_variable(wbp, "ActiveLook", BEL.get_basic_type_by_name("string"))
    BEL.add_member_variable(wbp, "ActiveLabel", BEL.get_basic_type_by_name("string"))
    check(umg().compile_widget_blueprint(wbp), "compile widget vars")
    cdo = ue.get_default_object(wbp.generated_class())
    cdo.set_editor_property("ActiveLook", "Combined")
    cdo.set_editor_property("ActiveLabel", "Combined — Prototype 13")
    EAL.save_loaded_asset(wbp)
    for name in BUTTONS:
        check(umg().bind_to_event_property(wbp, "OnClicked", name, ue.Button), "bind " + name)
    check(umg().compile_widget_blueprint(wbp), "compile widget events")


def wire_refresh(wbp):
    g, _ = make_fn(wbp, "RefreshStatus", [])
    label = getv(g, "ActiveLabel")
    cat = call(g, "/Script/Engine.KismetStringLibrary.Concat_StrStr")
    to_text = call(g, "/Script/Engine.KismetTextLibrary.Conv_StringToText")
    status = getv(g, "Txt_Status")
    set_text = call(g, "/Script/UMG.TextBlock.SetText")
    connect(g.find_graph_entry_pin(), set_text.find_execute_pin(), "refresh exec")
    cat.find_input_pin("A").set_pin_value("Active look: ")
    connect(label.find_output_pin("ActiveLabel"), cat.find_input_pin("B"), "label B")
    connect(cat.find_output_pin("ReturnValue"), to_text.find_input_pin("InString"), "to text")
    connect(status.find_output_pin("Txt_Status"), set_text.find_input_pin("self"), "status self")
    connect(to_text.find_output_pin("ReturnValue"), set_text.find_input_pin("InText"), "status text")


def wire_apply_look(wbp):
    g, pins = make_fn(wbp, "ApplyLook", [("Look", BEL.get_basic_type_by_name("string"))])
    set_active = setv(g, "ActiveLook")
    connect(g.find_graph_entry_pin(), set_active.find_execute_pin(), "set active")
    connect(pins["Look"], set_active.find_input_pin("ActiveLook"), "look in")

    get_lands = call(g, "/Script/Engine.GameplayStatics.GetAllActorsOfClass")
    get_lands.find_input_pin("ActorClass").set_pin_value("/Script/Landscape.Landscape")
    land_get = call(g, "/Script/Engine.KismetArrayLibrary.Array_Get")
    connect(then_out(set_active), get_lands.find_execute_pin(), "get lands")
    connect(get_lands.find_output_pin("OutActors"), land_get.find_input_pin("TargetArray"), "lands array")
    land_get.find_input_pin("Index").set_pin_value("0")
    cast_land = check(g.create_node_from_name("Utilities|Casting|CastToLandscape", ue.Vector2D(400, 0), []), "cast landscape")
    connect(then_out(get_lands), cast_land.find_execute_pin(), "cast land exec")
    connect(land_get.find_output_pin("Item"), cast_land.find_input_pin("Object"), "cast land obj")

    prev = then_out(cast_land)
    labels = {spec["name"]: spec["label"] for spec in PANEL_LOOKS}
    scalars = {spec["name"]: spec["scalars"] for spec in PANEL_LOOKS}
    for spec in PANEL_LOOKS:
        key = spec["name"]
        eq = call(g, "/Script/Engine.KismetStringLibrary.EqualEqual_StrStr")
        branch = g.add_branch_node()
        eq.find_input_pin("B").set_pin_value(key)
        connect(pins["Look"], eq.find_input_pin("A"), key + " eq A")
        connect(prev, branch.find_execute_pin(), key + " branch")
        connect(eq.find_output_pin("ReturnValue"), branch.find_input_pin("Condition"), key + " cond")
        set_label = setv(g, "ActiveLabel")
        set_label.find_input_pin("ActiveLabel").set_pin_value(labels[key])
        connect(branch.find_output_pin("then"), set_label.find_execute_pin(), key + " label exec")
        last = then_out(set_label)
        for scalar in SCALARS:
            setter = call(g, "/Script/Landscape.LandscapeProxy.SetLandscapeMaterialScalarParameterValue")
            setter.find_input_pin("ParameterName").set_pin_value(scalar)
            setter.find_input_pin("Value").set_pin_value(str(float(scalars[key][scalar])))
            connect(last, setter.find_execute_pin(), key + " " + scalar + " exec")
            connect(cast_land.find_output_pin("AsLandscape"), setter.find_input_pin("self"), key + " " + scalar + " self")
            last = then_out(setter)
        refresh = call(g, WBP_PATH + ".WBP_GroundReview_C.RefreshStatus")
        connect(last, refresh.find_execute_pin(), key + " refresh")
        prev = branch.find_output_pin("else")


def wire_construct(wbp):
    g = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, "EventGraph")
    event = find_event(g, "Event Construct")
    check(event, "Construct event")
    apply = call(g, WBP_PATH + ".WBP_GroundReview_C.ApplyLook")
    apply.find_input_pin("Look").set_pin_value("Combined")
    connect(then_out(event), apply.find_execute_pin(), "construct look")


def wire_buttons(wbp):
    g = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, "EventGraph")
    for btn, look in BUTTONS.items():
        event = find_event(g, "On Clicked (" + btn + ")")
        if not event:
            try:
                umg().bind_to_event_property(wbp, "OnClicked", btn, ue.Button)
            except Exception:
                pass
            g = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, "EventGraph")
            event = find_event(g, "On Clicked (" + btn + ")")
        check(event, "button event " + btn)
        apply = call(g, WBP_PATH + ".WBP_GroundReview_C.ApplyLook")
        apply.find_input_pin("Look").set_pin_value(look)
        connect(then_out(event), apply.find_execute_pin(), btn + " click")


def build_actor(wbp):
    if EAL.does_asset_exist(BP_PATH):
        EAL.delete_asset(BP_PATH)
    factory = ue.BlueprintFactory()
    factory.set_editor_property("parent_class", ue.Actor)
    bp = check(ue.AssetToolsHelpers.get_asset_tools().create_asset("BP_GroundReview", UI, ue.Blueprint, factory), "create actor bp")
    BEL.add_member_variable(bp, "ViewerWidgetClass", BEL.get_class_reference_type(ue.UserWidget))
    BEL.compile_blueprint(bp)
    cdo = ue.get_default_object(bp.generated_class())
    cdo.set_editor_property("ViewerWidgetClass", wbp.generated_class())
    EAL.save_loaded_asset(bp)

    graph = ue.BlueprintGraphEditor.get_graph_editor_by_name(bp, "EventGraph")
    begin = graph.find_event_node("ReceiveBeginPlay")
    if not begin:
        begin = graph.create_node_from_name("Add Event|Event BeginPlay", ue.Vector2D(0, 0), [])
    check(begin, "BeginPlay node")
    create = check(graph.add_call_function_node("/Script/UMG.WidgetBlueprintLibrary.Create"), "Create widget node")
    add_vp = check(graph.add_call_function_node("/Script/UMG.UserWidget.AddToViewport"), "AddToViewport node")
    get_pc = check(graph.add_call_function_node("/Script/Engine.GameplayStatics.GetPlayerController"), "GetPlayerController node")
    show = check(graph.add_set_member_variable_node("bShowMouseCursor", "/Script/Engine.PlayerController"), "ShowMouseCursor node")
    input_mode = check(graph.add_call_function_node("/Script/UMG.WidgetBlueprintLibrary.SetInputMode_GameAndUIEx"), "InputMode node")
    get_class = graph.add_get_member_variable_node("ViewerWidgetClass")
    connect(begin.find_then_pin(), create.find_execute_pin(), "begin->create")
    connect(get_class.find_output_pin("ViewerWidgetClass"), create.find_input_pin("WidgetType"), "class->create")
    connect(get_pc.find_output_pin("ReturnValue"), create.find_input_pin("OwningPlayer"), "pc->create")
    connect(create.find_then_pin(), add_vp.find_execute_pin(), "create->viewport")
    connect(create.find_output_pin("ReturnValue"), add_vp.find_input_pin("self"), "widget->viewport")
    connect(add_vp.find_then_pin(), show.find_execute_pin(), "viewport->cursor")
    connect(get_pc.find_output_pin("ReturnValue"), show.find_input_pin("self"), "pc->cursor")
    show.find_input_pin("bShowMouseCursor").set_pin_value("true")
    connect(show.find_then_pin(), input_mode.find_execute_pin(), "cursor->input")
    connect(get_pc.find_output_pin("ReturnValue"), input_mode.find_input_pin("PlayerController"), "pc->input")
    hide = input_mode.find_input_pin("bHideCursorDuringCapture")
    if hide and hide.is_valid():
        hide.set_pin_value("false")
    BEL.compile_blueprint(bp)
    EAL.save_loaded_asset(bp)
    return bp


def snapshot(eas):
    out = {}
    for a in eas.get_all_level_actors():
        l, r, s = a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
        row = [a.get_class().get_name(), [round(v, 2) for v in (l.x, l.y, l.z, r.pitch, r.yaw, r.roll, s.x, s.y, s.z)]]
        out[a.get_actor_label() + "|" + a.get_name()] = row
    return out


def install(bp):
    check(ue.EditorLoadingAndSavingUtils.load_map(LEVEL), "load lab map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)
    for actor in list(eas.get_all_level_actors()):
        if actor.get_actor_label() == "GroundReview":
            eas.destroy_actor(actor)
    viewer = eas.spawn_actor_from_class(bp.generated_class(), ue.Vector(0, 0, 200))
    viewer.set_actor_label("GroundReview")
    viewer.set_folder_path("Look/Viewer")
    after = snapshot(eas)
    moved = []
    for key, row in before.items():
        if "GroundReview" in key:
            continue
        if key not in after:
            moved.append("missing " + key)
        elif before[key][:2] != after[key][:2]:
            moved.append(key)
    check(not moved, "existing actors moved: " + str(moved[:5]))
    land = [a for a in eas.get_all_level_actors() if isinstance(a, ue.LandscapeProxy)][0]
    ground = land.get_editor_property("landscape_material").get_path_name()
    check("MI_Ground13_2_Combined" in ground, "saved ground is not Combined: " + ground)
    check(bool(land.get_editor_property("use_dynamic_material_instance")), "dynamic landscape instances are off")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    return dict(ground=ground, viewer=viewer.get_actor_label(), actors=len(after))


def build():
    SAVED.mkdir(parents=True, exist_ok=True)
    wbp = build_widget()
    add_vars(wbp)
    wire_refresh(wbp)
    compile_widget(wbp, "refresh")
    wire_apply_look(wbp)
    compile_widget(wbp, "look")
    wire_construct(wbp)
    wire_buttons(wbp)
    compile_widget(wbp, "widget final")
    EAL.save_loaded_asset(wbp)
    bp = build_actor(wbp)
    report = install(bp)
    report["looks"] = [spec["name"] for spec in PANEL_LOOKS]
    (SAVED / "review_build.json").write_text(json.dumps(report, indent=1))
    ue.log("GROUND13_2R built review UI " + json.dumps(report))


build()
