"""Build isolated Prototype 17 foliage-reaction materials. Does not save maps."""
import unreal as ue

ROOT = "/Game/IslandStyle/Prototype17/Foliage"
MATS = ROOT + "/Materials"
EAL = ue.EditorAssetLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
MEL = ue.MaterialEditingLibrary
MP = ue.MaterialProperty

INTERACT = """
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
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    mpc = check(
        TOOLS.create_asset("MPC_CrabFoliage17", ROOT, ue.MaterialParameterCollection, ue.MaterialParameterCollectionFactoryNew()),
        "mpc",
    )
    vectors = []
    for i in range(12):
        p = ue.CollectionVectorParameter()
        p.set_editor_property("parameter_name", "Crab%d" % i)
        p.set_editor_property("default_value", ue.LinearColor(0, 0, 0, 0))
        vectors.append(p)
    scalars = []
    for name, value in (("Bend", 16.0), ("Radius", 95.0)):
        p = ue.CollectionScalarParameter()
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", value)
        scalars.append(p)
    mpc.set_editor_property("vector_parameters", vectors)
    mpc.set_editor_property("scalar_parameters", scalars)
    EAL.save_loaded_asset(mpc)
    return mpc


def add_interaction(mat, mpc, weight_from_uv):
    MEL.delete_all_material_expressions  # keep existing graph
    wp = node(mat, ue.MaterialExpressionWorldPosition, -1200, 700)
    obj = node(mat, ue.MaterialExpressionObjectPositionWS, -1200, 860)
    uv = node(mat, ue.MaterialExpressionTextureCoordinate, -1200, 540)
    custom = node(mat, ue.MaterialExpressionCustom, -420, 700)
    custom.set_editor_property("code", INTERACT)
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("description", "CrabInteract")
    inputs = []
    for name in ("WP", "Weight", "Bend", "Radius", "Crab0", "Crab1", "Crab2", "Crab3", "Crab4", "Crab5", "Crab6", "Crab7", "Crab8", "Crab9", "Crab10", "Crab11"):
        inp = ue.CustomInput()
        inp.set_editor_property("input_name", name)
        inputs.append(inp)
    custom.set_editor_property("inputs", inputs)

    if weight_from_uv:
        one_minus = node(mat, ue.MaterialExpressionOneMinus, -900, 540)
        MEL.connect_material_expressions(uv, "", one_minus, "")
        # UV.y wind weight: mask G then one-minus
        mask = node(mat, ue.MaterialExpressionComponentMask, -1040, 540)
        mask.set_editor_property("r", False)
        mask.set_editor_property("g", True)
        mask.set_editor_property("b", False)
        mask.set_editor_property("a", False)
        MEL.connect_material_expressions(uv, "", mask, "")
        MEL.connect_material_expressions(mask, "", one_minus, "")
        MEL.connect_material_expressions(one_minus, "", custom, "Weight")
    else:
        sub = node(mat, ue.MaterialExpressionSubtract, -980, 860)
        MEL.connect_material_expressions(wp, "z", sub, "A")
        MEL.connect_material_expressions(obj, "z", sub, "B")
        div = node(mat, ue.MaterialExpressionDivide, -820, 860)
        height = node(mat, ue.MaterialExpressionConstant, -980, 980)
        height.set_editor_property("r", 80.0)
        MEL.connect_material_expressions(sub, "", div, "A")
        MEL.connect_material_expressions(height, "", div, "B")
        sat = node(mat, ue.MaterialExpressionSaturate, -680, 860)
        MEL.connect_material_expressions(div, "", sat, "")
        MEL.connect_material_expressions(sat, "", custom, "Weight")

    MEL.connect_material_expressions(wp, "", custom, "WP")
    for name in ("Bend", "Radius"):
        coll = node(mat, ue.MaterialExpressionCollectionParameter, -900, 700)
        coll.set_editor_property("collection", mpc)
        coll.set_editor_property("parameter_name", name)
        MEL.connect_material_expressions(coll, "", custom, name)
    for i in range(12):
        coll = node(mat, ue.MaterialExpressionCollectionParameter, -900, 200 + i * 40)
        coll.set_editor_property("collection", mpc)
        coll.set_editor_property("parameter_name", "Crab%d" % i)
        MEL.connect_material_expressions(coll, "", custom, "Crab%d" % i)

    old = MEL.get_material_property_input_node(mat, MP.MP_WORLD_POSITION_OFFSET)
    if old:
        add = node(mat, ue.MaterialExpressionAdd, -160, 700)
        MEL.connect_material_expressions(old, "", add, "A")
        MEL.connect_material_expressions(custom, "", add, "B")
        MEL.connect_material_property(add, "", MP.MP_WORLD_POSITION_OFFSET)
    else:
        MEL.connect_material_property(custom, "", MP.MP_WORLD_POSITION_OFFSET)
    mat.set_editor_property("max_world_position_offset_displacement", 28.0)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)
    return mat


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
    # Keep the Prototype 06 / 03 instance look.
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
    grass = dup("/Game/IslandStyle/Prototype06/Materials/M_Grass06", MATS + "/M_Grass17")
    plant = dup("/Game/IslandStyle/Prototype06/Materials/M_GroundPlant06", MATS + "/M_GroundPlant17")
    bush = dup("/Game/IslandStyle/Prototype03/Materials/M_Foliage", MATS + "/M_Foliage17")
    add_interaction(grass, mpc, True)
    add_interaction(plant, mpc, True)
    add_interaction(bush, mpc, False)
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
