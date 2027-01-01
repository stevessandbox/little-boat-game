"""Build isolated Prototype 17 foliage-reaction materials. Does not save maps."""
import os
import unreal as ue

ROOT = "/Game/IslandStyle/Prototype17/Foliage"
MATS = ROOT + "/Materials"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

# Grass keeps the original 16 cm bend, 95 cm radius and summed recovery.
INTERACT_GRASS = """
float3 o = 0;
float w = Weight;
float r = max(Radius, 1.0);
float4 crabs[12] = { Crab0, Crab1, Crab2, Crab3, Crab4, Crab5, Crab6, Crab7, Crab8, Crab9, Crab10, Crab11 };
for (int i = 0; i < 12; ++i)
{
    float2 d = WP.xy - crabs[i].xy;
    float dist = length(d);
    float fall = saturate(1.0 - dist / r) * crabs[i].w;
    float2 dir = dist > 0.1 ? d / dist : float2(1, 0);
    o.xy += dir * Bend * fall * w;
    o.z -= 0.22 * Bend * fall * w;
}
return o;
"""

# Small plants lean a few centimetres and only while a crab is moving.
INTERACT_PLANT = """
float3 o = 0;
float w = Weight;
float r = max(Radius, 1.0);
float4 crabs[12] = { Crab0, Crab1, Crab2, Crab3, Crab4, Crab5, Crab6, Crab7, Crab8, Crab9, Crab10, Crab11 };
float moves[12] = { Move0, Move1, Move2, Move3, Move4, Move5, Move6, Move7, Move8, Move9, Move10, Move11 };
for (int i = 0; i < 12; ++i)
{
    float2 d = WP.xy - crabs[i].xy;
    float dist = length(d);
    float move = saturate(moves[i] / 42.0);
    float fall = saturate(1.0 - dist / r) * crabs[i].w * move;
    float2 dir = dist > 0.1 ? d / dist : float2(1, 0);
    o.xy += dir * 5.4 * fall * w;
    o.z -= 0.35 * fall * w;
}
float mag = length(o);
if (mag > 6.2)
{
    o *= 6.2 / mag;
}
return o;
"""

# Bushes keep the core still. Outer leaves take a small shift and a light flutter.
INTERACT_BUSH = """
float3 o = 0;
float r = max(Radius, 1.0);
float2 radial = WP.xy - Obj.xy;
float outer = saturate((length(radial) - 16.0) / 58.0);
float height = saturate((WP.z - Obj.z - 18.0) / 96.0);
float w = saturate(outer * 0.78 + height * 0.22) * outer;
float4 crabs[12] = { Crab0, Crab1, Crab2, Crab3, Crab4, Crab5, Crab6, Crab7, Crab8, Crab9, Crab10, Crab11 };
float moves[12] = { Move0, Move1, Move2, Move3, Move4, Move5, Move6, Move7, Move8, Move9, Move10, Move11 };
float contact = 0;
for (int i = 0; i < 12; ++i)
{
    float2 d = WP.xy - crabs[i].xy;
    float dist = length(d);
    float move = saturate(moves[i] / 42.0);
    float fall = saturate(1.0 - dist / r) * crabs[i].w * move;
    float2 dir = dist > 0.1 ? d / dist : float2(1, 0);
    o.xy += dir * 3.1 * fall * w;
    o.z += 0.45 * fall * w;
    contact = max(contact, fall);
}
float flutter = sin(Time * 7.2 + WP.x * 0.09 + WP.y * 0.07) * 1.05 * contact * w;
o.x += flutter;
o.y += flutter * 0.42;
float mag = length(o);
if (mag > 4.4)
{
    o *= 4.4 / mag;
}
return o;
"""


def check(v, op):
    if not v:
        raise RuntimeError("FOLIAGE17: " + op)
    return v


def ensure_dir(path):
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def dup(src, dst):
    if EAL.does_asset_exist(dst):
        EAL.delete_asset(dst)
    return check(EAL.duplicate_asset(src, dst), "duplicate " + dst)


def node(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def collection_asset():
    path = ROOT + "/MPC_CrabFoliage17"
    created = False
    if EAL.does_asset_exist(path):
        mpc = check(ue.load_asset(path), "load mpc")
    else:
        mpc = check(
            TOOLS.create_asset("MPC_CrabFoliage17", ROOT, ue.MaterialParameterCollection, ue.MaterialParameterCollectionFactoryNew()),
            "mpc",
        )
        created = True
    vectors = list(mpc.get_editor_property("vector_parameters") or [])
    scalars = list(mpc.get_editor_property("scalar_parameters") or [])
    vector_names = {str(p.get_editor_property("parameter_name")) for p in vectors}
    scalar_names = {str(p.get_editor_property("parameter_name")) for p in scalars}
    if created or not vector_names:
        vectors = []
        for i in range(12):
            p = ue.CollectionVectorParameter()
            p.set_editor_property("parameter_name", "Crab%d" % i)
            p.set_editor_property("default_value", ue.LinearColor(0, 0, 0, 0))
            vectors.append(p)
    if created or "Bend" not in scalar_names or "Radius" not in scalar_names:
        kept = [p for p in scalars if str(p.get_editor_property("parameter_name")) not in ("Bend", "Radius")]
        scalars = kept
        for name, value in (("Bend", 16.0), ("Radius", 95.0)):
            p = ue.CollectionScalarParameter()
            p.set_editor_property("parameter_name", name)
            p.set_editor_property("default_value", value)
            scalars.append(p)
        scalar_names = {str(p.get_editor_property("parameter_name")) for p in scalars}
    for i in range(12):
        name = "CrabMove%d" % i
        if name in scalar_names:
            continue
        p = ue.CollectionScalarParameter()
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", 0.0)
        scalars.append(p)
    mpc.set_editor_property("vector_parameters", vectors)
    mpc.set_editor_property("scalar_parameters", scalars)
    EAL.save_loaded_asset(mpc)
    return mpc


def connect_collection(mat, mpc, custom, names, x, y0, inputs=None):
    for i, name in enumerate(names):
        coll = node(mat, ue.MaterialExpressionCollectionParameter, x, y0 + i * 36)
        coll.set_editor_property("collection", mpc)
        coll.set_editor_property("parameter_name", name)
        dest = name if inputs is None else inputs[i]
        MEL.connect_material_expressions(coll, "", custom, dest)


def finish_wpo(mat, custom, max_disp):
    old = MEL.get_material_property_input_node(mat, MP.MP_WORLD_POSITION_OFFSET)
    if old:
        add = node(mat, ue.MaterialExpressionAdd, -160, 700)
        MEL.connect_material_expressions(old, "", add, "A")
        MEL.connect_material_expressions(custom, "", add, "B")
        MEL.connect_material_property(add, "", MP.MP_WORLD_POSITION_OFFSET)
    else:
        MEL.connect_material_property(custom, "", MP.MP_WORLD_POSITION_OFFSET)
    mat.set_editor_property("max_world_position_offset_displacement", max_disp)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    return mat


def add_grass_interaction(mat, mpc):
    wp = node(mat, ue.MaterialExpressionWorldPosition, -1200, 700)
    uv = node(mat, ue.MaterialExpressionTextureCoordinate, -1200, 540)
    custom = node(mat, ue.MaterialExpressionCustom, -420, 700)
    custom.set_editor_property("code", INTERACT_GRASS)
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("description", "CrabInteractGrass")
    inputs = []
    for name in ("WP", "Weight", "Bend", "Radius", "Crab0", "Crab1", "Crab2", "Crab3", "Crab4", "Crab5", "Crab6", "Crab7", "Crab8", "Crab9", "Crab10", "Crab11"):
        inp = ue.CustomInput()
        inp.set_editor_property("input_name", name)
        inputs.append(inp)
    custom.set_editor_property("inputs", inputs)

    mask = node(mat, ue.MaterialExpressionComponentMask, -1040, 540)
    mask.set_editor_property("r", False)
    mask.set_editor_property("g", True)
    mask.set_editor_property("b", False)
    mask.set_editor_property("a", False)
    one_minus = node(mat, ue.MaterialExpressionOneMinus, -900, 540)
    MEL.connect_material_expressions(uv, "", mask, "")
    MEL.connect_material_expressions(mask, "", one_minus, "")
    MEL.connect_material_expressions(one_minus, "", custom, "Weight")
    MEL.connect_material_expressions(wp, "", custom, "WP")
    connect_collection(mat, mpc, custom, ("Bend", "Radius"), -900, 700)
    connect_collection(mat, mpc, custom, ["Crab%d" % i for i in range(12)], -900, 200)
    return finish_wpo(mat, custom, 28.0)


def add_plant_interaction(mat, mpc):
    wp = node(mat, ue.MaterialExpressionWorldPosition, -1200, 700)
    uv = node(mat, ue.MaterialExpressionTextureCoordinate, -1200, 540)
    custom = node(mat, ue.MaterialExpressionCustom, -420, 700)
    custom.set_editor_property("code", INTERACT_PLANT)
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("description", "CrabInteractPlant")
    inputs = []
    for name in (
        "WP",
        "Weight",
        "Radius",
        "Crab0",
        "Crab1",
        "Crab2",
        "Crab3",
        "Crab4",
        "Crab5",
        "Crab6",
        "Crab7",
        "Crab8",
        "Crab9",
        "Crab10",
        "Crab11",
        "Move0",
        "Move1",
        "Move2",
        "Move3",
        "Move4",
        "Move5",
        "Move6",
        "Move7",
        "Move8",
        "Move9",
        "Move10",
        "Move11",
    ):
        inp = ue.CustomInput()
        inp.set_editor_property("input_name", name)
        inputs.append(inp)
    custom.set_editor_property("inputs", inputs)

    mask = node(mat, ue.MaterialExpressionComponentMask, -1040, 540)
    mask.set_editor_property("r", False)
    mask.set_editor_property("g", True)
    mask.set_editor_property("b", False)
    mask.set_editor_property("a", False)
    one_minus = node(mat, ue.MaterialExpressionOneMinus, -900, 540)
    MEL.connect_material_expressions(uv, "", mask, "")
    MEL.connect_material_expressions(mask, "", one_minus, "")
    MEL.connect_material_expressions(one_minus, "", custom, "Weight")
    MEL.connect_material_expressions(wp, "", custom, "WP")
    connect_collection(mat, mpc, custom, ("Radius",), -900, 700)
    connect_collection(mat, mpc, custom, ["Crab%d" % i for i in range(12)], -900, 200)
    connect_collection(
        mat,
        mpc,
        custom,
        ["CrabMove%d" % i for i in range(12)],
        -900,
        760,
        ["Move%d" % i for i in range(12)],
    )
    return finish_wpo(mat, custom, 10.0)


def add_bush_interaction(mat, mpc):
    wp = node(mat, ue.MaterialExpressionWorldPosition, -1200, 700)
    obj = node(mat, ue.MaterialExpressionObjectPositionWS, -1200, 860)
    time_node = node(mat, ue.MaterialExpressionTime, -1200, 980)
    custom = node(mat, ue.MaterialExpressionCustom, -420, 700)
    custom.set_editor_property("code", INTERACT_BUSH)
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("description", "CrabInteractBush")
    inputs = []
    for name in (
        "WP",
        "Obj",
        "Radius",
        "Time",
        "Crab0",
        "Crab1",
        "Crab2",
        "Crab3",
        "Crab4",
        "Crab5",
        "Crab6",
        "Crab7",
        "Crab8",
        "Crab9",
        "Crab10",
        "Crab11",
        "Move0",
        "Move1",
        "Move2",
        "Move3",
        "Move4",
        "Move5",
        "Move6",
        "Move7",
        "Move8",
        "Move9",
        "Move10",
        "Move11",
    ):
        inp = ue.CustomInput()
        inp.set_editor_property("input_name", name)
        inputs.append(inp)
    custom.set_editor_property("inputs", inputs)
    MEL.connect_material_expressions(wp, "", custom, "WP")
    MEL.connect_material_expressions(obj, "", custom, "Obj")
    MEL.connect_material_expressions(time_node, "", custom, "Time")
    connect_collection(mat, mpc, custom, ("Radius",), -900, 700)
    connect_collection(mat, mpc, custom, ["Crab%d" % i for i in range(12)], -900, 200)
    connect_collection(
        mat,
        mpc,
        custom,
        ["CrabMove%d" % i for i in range(12)],
        -900,
        760,
        ["Move%d" % i for i in range(12)],
    )
    return finish_wpo(mat, custom, 8.0)


def instance(name, parent):
    path = MATS + "/" + name
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    mi = check(TOOLS.create_asset(name, MATS, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew()), name)
    MEL.set_material_instance_parent(mi, parent)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def copy_mi(src_path, dst_name, parent):
    src = check(ue.load_asset(src_path), src_path)
    mi = instance(dst_name, parent)
    for scalar in ("WindStrength", "Dryness", "Transmission", "Detail", "Leaf"):
        try:
            MEL.set_material_instance_scalar_parameter_value(mi, scalar, MEL.get_material_instance_scalar_parameter_value(src, scalar))
        except Exception:
            pass
    EAL.save_loaded_asset(mi)
    return mi


def build():
    ensure_dir(ROOT)
    ensure_dir(MATS)
    mpc = collection_asset()
    grass_path = MATS + "/M_Grass17"
    grass = dup("/Game/IslandStyle/Prototype06/Materials/M_Grass06", grass_path)
    add_grass_interaction(grass, mpc)
    ue.log("LIFE17 rebuilt grass interaction with the original bend")
    plant = dup("/Game/IslandStyle/Prototype06/Materials/M_GroundPlant06", MATS + "/M_GroundPlant17")
    bush = dup("/Game/IslandStyle/Prototype03/Materials/M_Foliage", MATS + "/M_Foliage17")
    if os.environ.get("LIFE17_LEGACY") == "1":
        add_grass_interaction(plant, mpc)
        add_grass_interaction(bush, mpc)
        ue.log("LIFE17 rebuilt legacy shared 16 cm interaction for comparison captures")
    else:
        add_plant_interaction(plant, mpc)
        add_bush_interaction(bush, mpc)
    copies = [
        ("/Game/IslandStyle/Prototype06/Materials/MI_Grass06_Meadow", "MI_Grass17_Meadow", grass),
        ("/Game/IslandStyle/Prototype06/Materials/MI_Grass06_Tall", "MI_Grass17_Tall", grass),
        ("/Game/IslandStyle/Prototype06/Materials/MI_Grass06_Shade", "MI_Grass17_Shade", grass),
        ("/Game/IslandStyle/Prototype06/Materials/MI_Grass06_Dune", "MI_Grass17_Dune", grass),
        ("/Game/IslandStyle/Prototype06/Materials/MI_Grass06_Wetland", "MI_Grass17_Wetland", grass),
        ("/Game/IslandStyle/Prototype06/Materials/MI_GroundPlant06", "MI_GroundPlant17", plant),
        ("/Game/IslandStyle/Prototype03/Materials/MI_Foliage", "MI_Foliage17", bush),
    ]
    for src, name, parent in copies:
        copy_mi(src, name, parent)
    ue.log("LIFE17 foliage materials ready")


build()
