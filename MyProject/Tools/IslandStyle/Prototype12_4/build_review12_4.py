"""Add an isolated Prototype 12.4 runtime review panel to the existing lab map.

Only writes under /Game/IslandStyle/Prototype12_4. Water materials, capture
results, Prototype 12.3 and earlier prototypes stay untouched.
"""
import json
from pathlib import Path

import unreal as ue

ROOT = "/Game/IslandStyle/Prototype12_4"
LEVEL = ROOT + "/L_WaterPatternLab"
UI = ROOT + "/UI"
WATER = ROOT + "/Water"
WBP_PATH = UI + "/WBP_PatternReview"
BP_PATH = UI + "/BP_PatternReview"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_4"
EAL = ue.EditorAssetLibrary
BEL = ue.BlueprintEditorLibrary
LOOKS = (
    ("Control", "Control — NearBalanced"),
    ("B_Rot30", "B_Rot30"),
    ("C_Distort", "C_Distort"),
    ("D_Near12", "D_Near12"),
)
BUTTONS = {
    "Btn_Control": "Control",
    "Btn_B_Rot30": "B_Rot30",
    "Btn_C_Distort": "C_Distort",
    "Btn_D_Near12": "D_Near12",
}
FUNCS = ("RefreshStatus", "ApplyWater")


def check(r, op):
    if not r:
        raise RuntimeError("UW124R: " + op)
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
    size.set_width_override(220)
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
        raise RuntimeError("UW124R: compile " + op + " " + json.dumps(errors))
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
    wbp = check(umg().create_widget_blueprint(UI, "WBP_PatternReview", ue.UserWidget), "create widget")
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
    style_text(title, "Water Pattern Review", 18, ue.LinearColor(0.92, 0.96, 0.98, 1.0))
    status, _ = add_widget(wbp, ue.TextBlock, "Txt_Status", box)
    style_text(status, "Active look: Control — NearBalanced", 15, ue.LinearColor(0.78, 0.90, 0.86, 1.0))
    umg().toggle_widget_as_variable(wbp, status, True, True)
    hint, _ = add_widget(wbp, ue.TextBlock, "Hint", box)
    style_text(hint, "Sail and look as usual. Click a look to switch.", 12, ue.LinearColor(0.70, 0.78, 0.82, 1.0))
    for key, label in LOOKS:
        make_button(wbp, box, "Btn_" + key, label)
    check(umg().compile_widget_blueprint(wbp), "compile widget tree")
    EAL.save_loaded_asset(wbp)
    return wbp


def add_vars(wbp):
    obj = lambda cls: BEL.get_object_reference_type(cls)
    BEL.add_member_variable(wbp, "ActiveLook", BEL.get_basic_type_by_name("string"))
    BEL.add_member_variable(wbp, "ActiveLabel", BEL.get_basic_type_by_name("string"))
    for key, _label in LOOKS:
        BEL.add_member_variable(wbp, "Ocean" + key, obj(ue.MaterialInterface))
        BEL.add_member_variable(wbp, "Lod" + key, obj(ue.MaterialInterface))
        BEL.add_member_variable(wbp, "Far" + key, obj(ue.MaterialInterface))
    check(umg().compile_widget_blueprint(wbp), "compile widget vars")
    cdo = ue.get_default_object(wbp.generated_class())
    cdo.set_editor_property("ActiveLook", "Control")
    cdo.set_editor_property("ActiveLabel", "Control — NearBalanced")
    for key, _label in LOOKS:
        ocean = check(ue.load_asset(f"{WATER}/MI_Water_Ocean_{key}"), "ocean " + key)
        lod = check(ue.load_asset(f"{WATER}/MI_Water_Ocean_LOD_{key}"), "lod " + key)
        far = check(ue.load_asset(f"{WATER}/MI_Water_FarMesh_{key}"), "far " + key)
        cdo.set_editor_property("Ocean" + key, ocean)
        cdo.set_editor_property("Lod" + key, lod)
        cdo.set_editor_property("Far" + key, far)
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


def wire_apply_water(wbp):
    g, pins = make_fn(wbp, "ApplyWater", [("Look", BEL.get_basic_type_by_name("string"))])
    set_active = setv(g, "ActiveLook")
    connect(g.find_graph_entry_pin(), set_active.find_execute_pin(), "water set active")
    connect(pins["Look"], set_active.find_input_pin("ActiveLook"), "water look in")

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
    labels = dict(LOOKS)
    for key, _label in LOOKS:
        eq = call(g, "/Script/Engine.KismetStringLibrary.EqualEqual_StrStr")
        branch = g.add_branch_node()
        eq.find_input_pin("B").set_pin_value(key)
        connect(pins["Look"], eq.find_input_pin("A"), key + " eq A")
        connect(prev, branch.find_execute_pin(), key + " branch")
        connect(eq.find_output_pin("ReturnValue"), branch.find_input_pin("Condition"), key + " cond")
        set_label = setv(g, "ActiveLabel")
        set_label.find_input_pin("ActiveLabel").set_pin_value(labels[key])
        set_ocean = call(g, "/Script/Water.WaterBodyComponent.SetWaterMaterial")
        set_lod = call(g, "/Script/Water.WaterBodyComponent.SetWaterStaticMeshMaterial")
        set_far = call(g, "/Script/Water.WaterZone.SetFarMeshMaterial")
        ocean = getv(g, "Ocean" + key)
        lod = getv(g, "Lod" + key)
        far = getv(g, "Far" + key)
        connect(branch.find_output_pin("then"), set_label.find_execute_pin(), key + " label exec")
        connect(then_out(set_label), set_ocean.find_execute_pin(), key + " ocean exec")
        connect(get_comp.find_output_pin("ReturnValue"), set_ocean.find_input_pin("self"), key + " ocean self")
        connect(ocean.find_output_pin("Ocean" + key), set_ocean.find_input_pin("InMaterial"), key + " ocean mat")
        connect(then_out(set_ocean), set_lod.find_execute_pin(), key + " lod exec")
        connect(get_comp.find_output_pin("ReturnValue"), set_lod.find_input_pin("self"), key + " lod self")
        connect(lod.find_output_pin("Lod" + key), set_lod.find_input_pin("InMaterial"), key + " lod mat")
        connect(then_out(set_lod), set_far.find_execute_pin(), key + " far exec")
        connect(cast_zone.find_output_pin("AsWater Zone"), set_far.find_input_pin("self"), key + " far self")
        connect(far.find_output_pin("Far" + key), set_far.find_input_pin("InFarMaterial"), key + " far mat")
        refresh = call(g, WBP_PATH + ".WBP_PatternReview_C.RefreshStatus")
        connect(then_out(set_far), refresh.find_execute_pin(), key + " refresh")
        prev = branch.find_output_pin("else")


def wire_construct(wbp):
    g = ue.BlueprintGraphEditor.get_graph_editor_by_name(wbp, "EventGraph")
    event = find_event(g, "Event Construct")
    check(event, "Construct event")
    water = call(g, WBP_PATH + ".WBP_PatternReview_C.ApplyWater")
    water.find_input_pin("Look").set_pin_value("Control")
    connect(then_out(event), water.find_execute_pin(), "construct water")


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
        apply = call(g, WBP_PATH + ".WBP_PatternReview_C.ApplyWater")
        apply.find_input_pin("Look").set_pin_value(look)
        connect(then_out(event), apply.find_execute_pin(), btn + " click")


def build_actor(wbp):
    if EAL.does_asset_exist(BP_PATH):
        EAL.delete_asset(BP_PATH)
    factory = ue.BlueprintFactory()
    factory.set_editor_property("parent_class", ue.Actor)
    bp = check(ue.AssetToolsHelpers.get_asset_tools().create_asset("BP_PatternReview", UI, ue.Blueprint, factory), "create actor bp")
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
        if isinstance(a, ue.WaterBody):
            w = a.get_water_body_component()
            row += [w.get_editor_property(k).get_path_name() for k in ("water_material", "underwater_post_process_material")]
        out[a.get_actor_label() + "|" + a.get_name()] = row
    return out


def install(bp):
    check(ue.EditorLoadingAndSavingUtils.load_map(LEVEL), "load lab map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)
    cameras = {
        a.get_actor_label(): [round(v, 2) for v in (
            a.get_actor_location().x, a.get_actor_location().y, a.get_actor_location().z,
            a.get_actor_rotation().pitch, a.get_actor_rotation().yaw, a.get_actor_rotation().roll,
        )]
        for a in eas.get_all_level_actors() if isinstance(a, ue.CameraActor)
    }
    for actor in list(eas.get_all_level_actors()):
        if actor.get_actor_label() == "PatternReview":
            eas.destroy_actor(actor)
    viewer = eas.spawn_actor_from_class(bp.generated_class(), ue.Vector(0, 0, 200))
    viewer.set_actor_label("PatternReview")
    viewer.set_folder_path("Look/Viewer")
    after = snapshot(eas)
    moved = []
    for key, row in before.items():
        if "PatternReview" in key:
            continue
        if key not in after:
            moved.append("missing " + key)
        elif before[key][:2] != after[key][:2]:
            moved.append(key)
    check(not moved, "existing actors moved: " + str(moved[:5]))
    body = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBodyOcean)][0]
    water = body.get_water_body_component().get_water_material().get_path_name()
    check("MI_Water_Ocean_Control" in water, "saved water is not Control: " + water)
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    return dict(cameras=cameras, water=water, viewer=viewer.get_actor_label(), actors=len(after))


def build():
    SAVED.mkdir(parents=True, exist_ok=True)
    wbp = build_widget()
    add_vars(wbp)
    wire_refresh(wbp)
    compile_widget(wbp, "refresh")
    wire_apply_water(wbp)
    compile_widget(wbp, "water")
    wire_construct(wbp)
    wire_buttons(wbp)
    compile_widget(wbp, "widget final")
    EAL.save_loaded_asset(wbp)
    bp = build_actor(wbp)
    report = install(bp)
    report["looks"] = [key for key, _label in LOOKS]
    (SAVED / "review_build.json").write_text(json.dumps(report, indent=1))
    ue.log("UW124R built review UI " + json.dumps(report))


build()
