"""Generate only the independent v0.3.1 packages in a fresh UE Python commandlet."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_lab as lab
from build_lab import check, connect, materials, node, spawn

ROOT = "/Game/WaterLab_v031"
LEVEL = ROOT + "/L_WaterLab_v031"

# Both vertex outputs use identical packed float4 inputs, in rest-space centimetres.
PHASE = """
float4 kx = float4(W0.x,W1.x,W2.x,W3.x);
float4 ky = float4(W0.y,W1.y,W2.y,W3.y);
float4 a = float4(W0.z,W1.z,W2.z,W3.z);
float4 angle = GridPosition.x*kx + GridPosition.y*ky + float4(W0.w,W1.w,W2.w,W3.w);
float4 s = sin(angle), c = cos(angle);
float4 b = Shape.x*a*rsqrt(max(kx*kx + ky*ky, 1e-20));
float2 offset = float2(dot(kx,b*c),dot(ky,b*c));
"""

DISPLACEMENT = PHASE + """
return float3(offset, dot(a, s + Shape.y*(2*s*s - 1)));
"""

GRADIENT = PHASE + """
float4 dz = a*c*(1 + 4*Shape.y*s);
float2 g = float2(dot(kx,dz),dot(ky,dz));
float xx = 1-dot(b*s,kx*kx), xy = -dot(b*s,kx*ky), yy = 1-dot(b*s,ky*ky);
float2 slope = float2(yy*g.x - xy*g.y, xx*g.y - xy*g.x)/(xx*yy - xy*xy);
// Keep the detail field sampled at the same physical XY as the crest moves through it.
return float4(slope, (GridPosition.xy + offset)*0.01 + 50);
"""

# Independent phase bends and finite patches of energy prevent a coherent crosshatch.
# Filter by each fine wave's screen-space phase, not a global roughness change.
RIPPLES = """
float2 p = Field.zw;
float t = Seconds * Speed;
float4 bend = sin(p.x*float4(.53,-.84,.28,1.14) + p.y*float4(.78,.42,-1.17,.34)
                  - t*float4(.53,.62,.73,.47));
float4 eddy = sin(p.x*float4(-1.32,.62,1.83,-.75) + p.y*float4(.86,1.64,.67,-1.91)
                  + bend.ywzx + t*float4(.72,-.63,.82,-.94));
float4 packet = sin(p.x*float4(.37,-.48,.63,.29) + p.y*float4(-.72,.29,.37,.83)
                    + bend.zwxy - t*float4(.35,.46,.39,.61));
float4 shear = sin(p.x*float4(1.65,2.63,-1.92,2.24) + p.y*float4(-2.21,.72,2.08,1.26)
                   + 1.35*eddy.zwxy + bend - t*float4(.74,1.32,.97,1.07));
float4 phase = p.x*float4(2.64,-2.15,1.62,6.31) + p.y*float4(1.08,3.83,5.56,-2.56)
             + 2.15*bend + 1.15*eddy + .89*shear - t*float4(1.19,1.54,1.87,2.13);
float4 broad = sin(phase)*(.67 + .32*packet);
float2 slope = float2(dot(broad,float4(.87,-.40,.20,.57)), dot(broad,float4(.36,.72,.69,-.23)));
// Complementary crests travel across the gaps rather than sharing one distorted grid.
float4 fan = sin(p.x*float4(3.77,4.87,-3.29,2.81) + p.y*float4(-.76,2.36,2.57,6.23)
               + 1.74*packet.wzyx + 1.31*shear.yzwx + .88*eddy.xwzy
               - t*float4(1.67,1.93,1.51,2.35)) * (.66 - .32*packet);
slope += float2(dot(fan,float4(.89,.69,-.53,.25)),dot(fan,float4(-.18,.33,.41,.55)));
float2 q = p + .047*slope;
float4 finePhase = q.x*float4(-9.46,12.37,5.69,21.14) + q.y*float4(6.03,7.84,18.22,-13.38)
                 + 2.6*eddy.wxyz + 3.1*bend.yzwx - t*float4(2.95,3.37,4.13,4.79);
float4 fine = sin(finePhase)*(.97 + .29*packet.wzxy)*(1-smoothstep(.85,2.7,fwidth(finePhase)));
float2 chop = float2(dot(fine,float4(-.62,.54,.17,.39)),dot(fine,float4(.40,.34,.54,-.25)));
float gust = 1 + .21*packet.y + .13*broad.z;
return normalize(float3(Strength*(slope + gust*chop) - Field.xy, 1));
"""

TRANSMISSION = """
float2 p = Field.zw;
float t = Seconds * Speed;
float2 bend = sin(p.yx * float2(2.31, 1.97) + p * float2(1.45, -0.88)
                  - t * float2(0.76, 0.53));
float2 q = p + 0.28 * bend;
float focus = sin(dot(q, float2(4.6, 2.4)) - t * 1.19)
            + 0.83 * sin(dot(q, float2(-3.3, 5.7)) - t * 1.54)
            + 0.56 * cos(dot(q, float2(1.4, 8.1)) - t * 1.87);
float fleck = 1.0 - smoothstep(0.0, 0.53, abs(focus));
return 1.0 + Amount * ((0.70 + 0.30 * bend.x) * fleck - 0.08);
"""


def water_graph(mat):
    mat.set_editor_property("max_world_position_offset_displacement", 60.0)

    def custom(name, code, size, x, y, **pins):
        expr = node(mat, ue.MaterialExpressionCustom, x, y, description=name, code=code,
                    output_type=getattr(ue.CustomMaterialOutputType, f"CMOT_FLOAT{size}"))
        for pin, source in pins.items():
            materials.add_custom_input(expr, pin)
            connect(source, expr, pin)
        return expr

    def scalar(name, value, x, y):
        return node(mat, ue.MaterialExpressionScalarParameter, x, y,
                    parameter_name=name, default_value=value)

    def vector(name, color, x, y):
        return node(mat, ue.MaterialExpressionVectorParameter, x, y,
                    parameter_name=name, default_value=ue.LinearColor(*color))

    inputs = dict(GridPosition=node(mat, ue.MaterialExpressionPreSkinnedPosition, -2950, -1290))
    for i, name in enumerate(("Swell", "Secondary", "CrossWave", "Chop")):
        parameter = vector(name, (0, 0, 0, 0), -3300, -1100 + i*225)
        rgba = node(mat, ue.MaterialExpressionAppendVector, -2940, -1100 + i*225)
        connect(parameter, rgba, "A")
        check(materials.connect_material_expressions(parameter, "A", rgba, "B"), name)
        inputs[f"W{i}"] = rgba
    inputs["Shape"] = vector("WaveShape", (0, 0, 0, 0), -2970, -180)
    offset = custom("Lagoon XYZ offset (cm)", DISPLACEMENT, 3, -2390, -1040, **inputs)
    check(materials.connect_material_property(offset, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET),
          "lagoon displacement")
    gradient = custom("Inverse Jacobian slopes and displaced XY", GRADIENT, 4, -2390, -510, **inputs)
    field = node(mat, ue.MaterialExpressionVertexInterpolator, -1920, -400)
    connect(gradient, field, materials.get_material_expression_input_names(field)[0])
    common = dict(Field=field, Seconds=scalar("SurfaceSeconds", 0, -1920, -180),
                  Speed=scalar("RippleSpeed", .7, -1920, 30))
    ripple = custom("Independent ripple packets", RIPPLES, 3, -1440, -350,
                    Strength=scalar("RippleStrength", .068, -1920, 220), **common)
    light = custom("Transmitted light breakup", TRANSMISSION, 1, -1420, 410,
                   Amount=scalar("ShallowLight", .16, -1920, 480), **common)

    water = node(mat, ue.MaterialExpressionSubstrateSingleLayerWaterBSDF, -400, -260)
    connect(ripple, water, "Normal")
    connect(light, water, "ColorScaleBehindWater")
    connect(scalar("Specular", .26, -900, -340), water, "Specular")
    connect(scalar("Roughness", .09, -900, -160), water, "Roughness")
    albedo = vector("WaterAlbedo", (.045, .405, .78, 1), -1090, 80)
    extinction = vector("WaterExtinction", (.0058, .00235, .0018, 1), -1090, 310)
    phase = scalar("PhaseG", 0, -1090, 550)
    connect(albedo, water, "WaterAlbedo")
    connect(extinction, water, "WaterExtinction")
    connect(phase, water, "WaterPhaseG")
    # UE 5.9 SM6 ray tracing also needs the legacy single-layer water pins.
    legacy = node(mat, ue.MaterialExpressionSingleLayerWaterMaterialOutput, -270, 890)
    scatter = node(mat, ue.MaterialExpressionMultiply, -870, 790)
    absorb = node(mat, ue.MaterialExpressionSubtract, -630, 970)
    connect(albedo, scatter, "A")
    connect(extinction, scatter, "B")
    connect(extinction, absorb, "A")
    connect(scatter, absorb, "B")
    for source, pin in zip((scatter, absorb, phase, light),
                           materials.get_material_expression_input_names(legacy)):
        connect(source, legacy, pin)
    lab.finish(mat, water, ue.MaterialProperty.MP_FRONT_MATERIAL)


def build():
    if lab.assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    # Reuse the original asset factories and geometry only in this generator process.
    lab.ROOT = ROOT
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new lagoon")
    land = lab.coast_material()
    mat = lab.new_asset("M_Water", ue.Material, ue.MaterialFactoryNew())
    water_graph(mat)
    water = lab.new_asset("MI_Lagoon", ue.MaterialInstanceConstant,
                          ue.MaterialInstanceConstantFactoryNew())
    materials.set_material_instance_parent(water, mat)
    materials.update_material_instance(water)
    for name, shape, placements in lab.coast.scene():
        mesh = lab.bake(name, shape, land)
        for label, point, yaw, scale in placements:
            actor = spawn(ue.StaticMeshActor, label, point, yaw)
            component = actor.static_mesh_component
            if name == "Boat":
                component.set_mobility(ue.ComponentMobility.MOVABLE)
            component.set_static_mesh(mesh)
            actor.set_actor_scale3d(ue.Vector(*scale))

    def grid(cm):
        mesh = lab.bake(f"WaterGrid_{cm}", lab.coast.water_grid(cm), water)
        pad = ue.Vector(60, 60, 60)
        mesh.set_editor_properties(dict(positive_bounds_extension=pad, negative_bounds_extension=pad))
        return mesh

    fine, coarse = grid(25), grid(50)
    actor = spawn(ue.LagoonSurface, "Water | Lagoon comparison", (0, 0, 0))
    actor.set_editor_properties(dict(fine_grid=fine, coarse_grid=coarse))
    actor.get_component_by_class(ue.StaticMeshComponent).set_static_mesh(fine)
    lab.lighting()
    for label, point, pitch, yaw, fov in [
        ("Gameplay", (0, -21, 25), -46, 90, 60),
        ("Overhead", (0, 4, 43), -90, 90, 68),
        ("Low", (-6, -13, 6.3), -23.2, 65, 54),
        ("Crest", (-11, -9, 1.28), -9, 38, 48),
    ]:
        camera = spawn(ue.CameraActor, label, point, yaw, pitch)
        camera.set_editor_property("tags", [label])
        camera.camera_component.set_editor_properties(dict(field_of_view=fov, constrain_aspect_ratio=False))
        if label == "Gameplay":
            camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
    lab.actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_dirty_packages(False, True), "lagoon content")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "lagoon map")
    ue.log(f"Lagoon built: {LEVEL}")


if __name__ == "__main__":
    build()
