"""Copy Prototype 12.2 and add an isolated Prototype 12.3 water-look viewer.

Only writes under /Game/IslandStyle/Prototype12_3. Prototype 12.2 water and
refined coral instances are referenced, not modified. Organic coral instances
are created here. Runtime switching is Blueprint/UMG so Play does not need Python.
"""
import json
import os
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from looks12_3 import CAMERAS, CORAL_ORGANIC  # noqa: E402

OLD = "/Game/IslandStyle/Prototype12_2/L_ShelteredIsle_ReefTune"
ROOT = "/Game/IslandStyle/Prototype12_3"
LEVEL = ROOT + "/L_WaterLookViewer"
CORAL = ROOT + "/Coral"
UI = ROOT + "/UI"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_3"
EAL = ue.EditorAssetLibrary
MEL = ue.MaterialEditingLibrary
BEL = ue.BlueprintEditorLibrary
SRC_CORAL = "/Game/IslandStyle/Prototype09/Materials/Coral/MI_UW_Coral_"
WATER_12_2 = "/Game/IslandStyle/Prototype12_2/Water"
CORAL_12_2 = "/Game/IslandStyle/Prototype12_2/Coral"
PALETTES = ("Coral", "Rose", "Amber", "Ochre", "Violet", "Teal", "Muted")
LOOKS = ("ClearRead", "NearBalanced", "LayerAlt")

VIEWS = [
    dict(name="01_SailingReef", eye=[-14, 82, 5.5], target=[-22, 62, -1], fov=65),
    dict(name="02_SailingShallow", eye=[-10, 58, 4.2], target=[-16, 50, -0.6], fov=62),
    dict(name="03_SailingDeep", eye=[-18, 92, 5.8], target=[-22, 78, -4], fov=62),
    dict(name="04_AboveReef", eye=[-25, 74, 13], target=[-27, 58, -2.5], fov=58),
    dict(name="05_NearSurface", eye=[-17, 72, 1.8], target=[-19, 66, -2], fov=65),
    dict(name="07_Overhead", eye=[-22, 74, 16], target=[-24, 56, -2.5], fov=55),
]


def check(r, op):
    if not r:
        raise RuntimeError("UW123: " + op)
    return r


def duplicate(src, dest):
    if EAL.does_asset_exist(dest):
        EAL.delete_asset(dest)
    return check(EAL.duplicate_asset(src, dest), "duplicate " + dest)


def apply_coral(mi, spec):
    for k, v in spec.get("scalars", {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in spec.get("vectors", {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, ue.LinearColor(*v))
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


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
    size.set_width_override(168)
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


def build_widget():
    path = UI + "/WBP_WaterLookViewer"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    wbp = check(umg().create_widget_blueprint(UI, "WBP_WaterLookViewer", ue.UserWidget), "create widget")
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
    style_text(title, "Water Look Viewer", 18, ue.LinearColor(0.92, 0.96, 0.98, 1.0))
    status, _ = add_widget(wbp, ue.TextBlock, "Txt_Status", box)
    style_text(status, "ClearRead  |  Original Coral  |  Sailing Reef", 15, ue.LinearColor(0.78, 0.90, 0.86, 1.0))
    umg().toggle_widget_as_variable(wbp, status, True, True)
    for heading, buttons in (
        ("Water", (("Btn_ClearRead", "ClearRead"), ("Btn_NearBalanced", "NearBalanced"), ("Btn_LayerAlt", "LayerAlt"))),
        ("Coral", (("Btn_OriginalCoral", "Original Coral"), ("Btn_RefinedCoral", "Refined Coral"), ("Btn_OrganicCoral", "Organic Coral"))),
        ("Camera", (("Btn_SailingReef", "Sailing Reef"), ("Btn_SailingShallow", "Sailing Shallow"), ("Btn_Overhead", "Overhead"), ("Btn_NearSurface", "Near Surface"))),
    ):
        label, _ = add_widget(wbp, ue.TextBlock, "Head_" + heading, box)
        style_text(label, heading, 12, ue.LinearColor(0.70, 0.78, 0.82, 1.0))
        for name, text in buttons:
            make_button(wbp, box, name, text)
    check(umg().compile_widget_blueprint(wbp), "compile widget tree")
    EAL.save_loaded_asset(wbp)
    return wbp


def pin(node, name, direction="in"):
    if direction == "exec":
        return node.find_execute_pin()
    if direction == "then":
        return node.find_then_pin()
    if direction == "out":
        return node.find_output_pin(name)
    return node.find_input_pin(name)


def connect(a, b, op):
    check(a.try_create_connection(b), op)


def add_var(bp, name, pin_type):
    check(BEL.add_member_variable(bp, name, pin_type), "var " + name)


def wire_widget(wbp):
    obj = lambda cls: BEL.get_object_reference_type(cls)
    add_var(wbp, "ActiveWater", BEL.get_basic_type_by_name("string"))
    add_var(wbp, "ActiveCoral", BEL.get_basic_type_by_name("string"))
    add_var(wbp, "ActiveCamera", BEL.get_basic_type_by_name("string"))
    add_var(wbp, "OceanBody", obj(ue.WaterBodyOcean))
    add_var(wbp, "WaterZone", obj(ue.WaterZone))
    for look in LOOKS:
        add_var(wbp, "Ocean" + look, obj(ue.MaterialInterface))
        add_var(wbp, "Lod" + look, obj(ue.MaterialInterface))
        add_var(wbp, "Far" + look, obj(ue.MaterialInterface))
    for pal in PALETTES:
        add_var(wbp, "Orig" + pal, obj(ue.MaterialInterface))
        add_var(wbp, "Refined" + pal, obj(ue.MaterialInterface))
        add_var(wbp, "Organic" + pal, obj(ue.MaterialInterface))
    for key, _ in CAMERAS:
        add_var(wbp, "Cam" + key, obj(ue.CameraActor))
    add_var(wbp, "CoralComps", BEL.get_array_type(obj(ue.InstancedStaticMeshComponent)))
    add_var(wbp, "CoralSlots", BEL.get_array_type(BEL.get_basic_type_by_name("int")))
    add_var(wbp, "CoralNames", BEL.get_array_type(BEL.get_basic_type_by_name("string")))
    check(umg().compile_widget_blueprint(wbp), "compile widget vars")

    cdo = ue.get_default_object(wbp.generated_class())
    cdo.set_editor_property("ActiveWater", "ClearRead")
    cdo.set_editor_property("ActiveCoral", "Original")
    cdo.set_editor_property("ActiveCamera", "SailingReef")
    for look in LOOKS:
        cdo.set_editor_property("Ocean" + look, ue.load_asset(f"{WATER_12_2}/MI_Water_Ocean_{look}"))
        cdo.set_editor_property("Lod" + look, ue.load_asset(f"{WATER_12_2}/MI_Water_Ocean_LOD_{look}"))
        cdo.set_editor_property("Far" + look, ue.load_asset(f"{WATER_12_2}/MI_Water_FarMesh_{look}"))
    for pal in PALETTES:
        cdo.set_editor_property("Orig" + pal, ue.load_asset(SRC_CORAL + pal))
        cdo.set_editor_property("Refined" + pal, ue.load_asset(f"{CORAL_12_2}/MI_UW_Coral_{pal}_Refined"))
        cdo.set_editor_property("Organic" + pal, ue.load_asset(f"{CORAL}/MI_UW_Coral_{pal}_Organic"))
    EAL.save_loaded_asset(wbp)

    buttons = {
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
    for name in buttons:
        check(umg().bind_to_event_property(wbp, "OnClicked", name, ue.Button), "bind " + name)
    check(umg().compile_widget_blueprint(wbp), "compile widget events")
    return buttons


def build_actor(wbp):
    path = UI + "/BP_WaterLookViewer"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    factory = ue.BlueprintFactory()
    factory.set_editor_property("parent_class", ue.Actor)
    bp = check(ue.AssetToolsHelpers.get_asset_tools().create_asset("BP_WaterLookViewer", UI, ue.Blueprint, factory), "create actor bp")
    add_var(bp, "ViewerWidgetClass", BEL.get_class_reference_type(ue.UserWidget))
    BEL.compile_blueprint(bp)
    cdo = ue.get_default_object(bp.generated_class())
    cdo.set_editor_property("ViewerWidgetClass", wbp.generated_class())
    EAL.save_loaded_asset(bp)
    return bp


def wire_actor(bp):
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
    connect(create.find_output_pin("ReturnValue"), input_mode.find_input_pin("InWidgetToFocus"), "widget->input")
    BEL.compile_blueprint(bp)
    EAL.save_loaded_asset(bp)


def build():
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if EAL.does_directory_exist(ROOT) and EAL.list_assets(ROOT, recursive=True):
        check(os.environ.get("UW123_REBUILD") == "1", "refusing to replace " + ROOT)
        EAL.delete_asset(LEVEL)
        EAL.delete_directory(ROOT)
        for a in EAL.list_assets(ROOT, recursive=True):
            EAL.delete_asset(a)
        check(not EAL.list_assets(ROOT, recursive=True), "clear previous Prototype12_3 assets")

    coral = {}
    for name, spec in CORAL_ORGANIC.items():
        coral[name] = apply_coral(duplicate(SRC_CORAL + name, CORAL + "/MI_UW_Coral_" + name + "_Organic"), spec)

    wbp = build_widget()
    wire_widget(wbp)
    bp = build_actor(wbp)
    wire_actor(bp)

    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(LEVEL, OLD), "copy map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    before = snapshot(eas)

    body = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBodyOcean)][0]
    w = body.get_water_body_component()
    check("MI_Water_Ocean_ClearRead" in w.get_water_material().get_path_name(), "copied map is not ClearRead")

    cams = {a.get_actor_label(): a for a in eas.get_all_level_actors() if isinstance(a, ue.CameraActor)}
    for key, label in CAMERAS:
        check(label in cams, "missing camera " + label)
        tag = "LookCam_" + key
        tags = [str(t) for t in (cams[label].tags or [])]
        if tag not in tags:
            cams[label].tags = list(cams[label].tags or []) + [tag]

    viewer = eas.spawn_actor_from_class(bp.generated_class(), ue.Vector(0, 0, 200))
    viewer.set_actor_label("WaterLookViewer")
    viewer.set_folder_path("Look/Viewer")

    after = snapshot(eas)
    changed = [k for k in before if k in after and before[k][:2] != after[k][:2]]
    check(not changed, "existing actors moved: " + str(changed[:5]))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    (SAVED / "views.json").write_text(json.dumps(VIEWS, indent=1))
    report = dict(
        actors_before=len(before),
        actors_after=len(after),
        organic=list(coral),
        assets=len(EAL.list_assets(ROOT, recursive=True)),
        water=w.get_water_material().get_path_name(),
        viewer=viewer.get_actor_label(),
    )
    (SAVED / "build_report.json").write_text(json.dumps(report, indent=1))
    ue.log("UW123 built " + LEVEL + " " + json.dumps(report))


build()
