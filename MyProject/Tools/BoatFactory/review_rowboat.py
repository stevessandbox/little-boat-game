"""Studio inspection and standalone native Water test. Run only in a dedicated editor."""
import csv
from math import cos, sin, pi
import os
from pathlib import Path
import sys
import time

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
from build_rowboat import asset_root, check, build, Rowboat

ROOT = asset_root(os.environ["TERN_NAME"])
MODE = os.environ["TERN_MODE"]
LEVEL = ROOT + "/L_FloatTest"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "BoatFactory" / ROOT.split("/")[-1]
OUT.mkdir(parents=True, exist_ok=True)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
EDITOR = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
BP = check(ue.load_asset(ROOT + "/BP_Rowboat"), "Missing rowboat")
HULL = check(ue.load_asset(ROOT + "/SM_Rowboat"), "Missing hull")
OAR = check(ue.load_asset(ROOT + "/SM_Oar"), "Missing oar")


def spawn(cls, xyz, rotation=None):
    return check(ACTORS.spawn_actor_from_class(cls, ue.Vector(*xyz), rotation or ue.Rotator()), str(cls))


def lights():
    sun = spawn(ue.DirectionalLight, (0, 0, 900), ue.Rotator(roll=0, pitch=-48, yaw=112))
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_properties(dict(intensity=7.5, atmosphere_sun_light=True, light_source_angle=5))
    light.set_light_color(ue.LinearColor(1, .91, .79, 1))
    spawn(ue.SkyAtmosphere, (0, 0, 0))
    sky = spawn(ue.SkyLight, (0, 0, 500)).get_component_by_class(ue.SkyLightComponent)
    sky.set_mobility(ue.ComponentMobility.MOVABLE)
    sky.set_editor_properties(dict(real_time_capture=True, intensity=3.2))
    pp = spawn(ue.PostProcessVolume, (0, 0, 300))
    settings = ue.PostProcessSettings()
    for key, value in (("auto_exposure_min_brightness", .55), ("auto_exposure_max_brightness", .55),
                       ("auto_exposure_bias", 0), ("motion_blur_amount", 0)):
        settings.set_editor_property("override_"+key, True)
        settings.set_editor_property(key, value)
    pp.set_editor_properties(dict(unbound=True, settings=settings))


def boat(z):
    actor = spawn(BP.generated_class(), (0, 0, z))
    actor.set_actor_label("Tern")
    body = actor.static_mesh_component
    blades = [c for c in actor.get_components_by_class(ue.StaticMeshComponent) if c.static_mesh == OAR]
    buoy = actor.get_component_by_class(ue.BuoyancyComponent)
    count = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).get_convex_collision_count(HULL)
    n = len(buoy.get_editor_property("buoyancy_data").get_editor_property("pontoons"))
    ue.log(f"TERN assembly: {body.static_mesh}, oars={len(blades)}, convex={count}, pontoons={n}")
    check(body.static_mesh == HULL and count == 1 and n == 8 and len(blades) == 2, "Incomplete assembly")
    for blade in blades:
        ue.log(f"TERN {blade.get_name()} {blade.get_world_location()} / {blade.get_world_rotation()}")
        check(blade.get_attach_parent() == body, "Oar not parented to hull")
    return actor


def aim(eye, target):
    return ue.MathLibrary.find_look_at_rotation(ue.Vector(*eye), ue.Vector(*target))


def lakebed():
    # Otherwise Play spawns the default pawn directly in the drop path.
    spawn(ue.PlayerStart, (3000, -3000, 350))
    bed = spawn(ue.StaticMeshActor, (0, 0, -550))
    bed.set_actor_label("Lake bed")
    bed.static_mesh_component.set_static_mesh(ue.load_asset("/Engine/BasicShapes/Cube"))
    bed.set_actor_scale3d(ue.Vector(180, 180, 1))
    # Supply ground depth to Water Info without importing a Landscape.
    system = ue.get_engine_subsystem(ue.SubobjectDataSubsystem)
    parent = system.k2_gather_subobject_data_for_instance(bed)[0]
    params = ue.AddNewSubobjectParams()
    params.set_editor_properties(dict(parent_handle=parent, new_class=ue.WaterTerrainComponent.static_class()))
    _, error = system.add_new_subobject(params)
    check(bed.get_component_by_class(ue.WaterTerrainComponent), f"Water terrain: {error}")


def tank():
    check(not ue.EditorAssetLibrary.does_asset_exist(LEVEL), "Test level already exists")
    world = check(ue.EditorLoadingAndSavingUtils.new_blank_map(False), "new tank")
    lights()
    zone = spawn(ue.WaterZone, (0, 0, 0))
    zone.set_editor_property("render_target_resolution", ue.IntPoint(1024, 1024))
    lake = spawn(ue.WaterBodyLake, (0, 0, 0))
    comp = lake.get_water_body_component()
    comp.set_water_info_material(check(ue.load_asset("/Water/Materials/WaterInfo/DrawWaterInfo"), "Water Info"))
    comp.set_editor_properties(dict(collision_height_offset=180., affects_landscape=False,
                                    max_wave_height_offset=100.))
    spline = comp.get_water_spline()
    spline.set_spline_points([ue.Vector(6000*cos(i*pi/8), 5100*sin(i*pi/8), 0) for i in range(16)],
                             ue.SplineCoordinateSpace.LOCAL, True)
    spline.k2_synchronize_and_broadcast_data_change()
    check(comp.get_water_material() and comp.get_water_waves(), "Missing native lake defaults")
    lakebed()
    boat(250)
    eye = (545, -838, 425)
    camera = spawn(ue.CameraActor, eye, aim(eye, (0, 0, 20)))
    camera.camera_component.set_editor_properties(dict(field_of_view=40, constrain_aspect_ratio=False))
    camera.set_editor_property("auto_activate_for_player", ue.AutoReceiveInput.PLAYER0)
    ACTORS.select_nothing()
    EDITOR.set_level_viewport_camera_info(ue.Vector(580, -830, 580), aim((580, -830, 580), (0, 0, 200)))
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "test level")
    ue.log("TERN OK: " + LEVEL)


def capture(name, eye, target, fov):
    world = EDITOR.get_editor_world()
    camera = spawn(ue.SceneCapture2D, eye, aim(eye, target))
    image = ue.RenderingLibrary.create_render_target2d(world, 1920, 1080, ue.TextureRenderTargetFormat.RTF_RGBA8)
    image.set_editor_property("target_gamma", 2.2)
    component = camera.capture_component2d
    component.set_editor_properties(dict(texture_target=image, fov_angle=fov,
                                         capture_source=ue.SceneCaptureSource.SCS_FINAL_COLOR_LDR,
                                         capture_every_frame=False))
    for _ in range(4):
        component.capture_scene()
    ue.RenderingLibrary.export_render_target(world, image, str(OUT), name+".png")
    ACTORS.destroy_actor(camera)


def studio():
    ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    lights()
    for pitch, yaw, intensity in ((-30, -55, 2.6), (18, 68, 2.3), (-22, 176, 1.5)):
        fill = spawn(ue.DirectionalLight, (0, 0, 400), ue.Rotator(pitch=pitch, yaw=yaw))
        lamp = fill.get_component_by_class(ue.DirectionalLightComponent)
        lamp.set_mobility(ue.ComponentMobility.MOVABLE)
        lamp.set_editor_properties(dict(intensity=intensity, cast_shadows=False, atmosphere_sun_light=False))
        lamp.set_light_color(ue.LinearColor(.74, .9, 1, 1))
    actor = boat(0)
    body = actor.static_mesh_component
    body.set_simulate_physics(False)
    for axis in (ue.Vector(300, 0, 0), ue.Vector(0, 300, 0), ue.Vector(0, 0, 300)):
        for sign in (-1, 1):
            hit = body.line_trace_component(axis*sign, ue.Vector(), False, False, False)
            check(hit, f"Simple collision missed {axis*sign}")
            ue.log(f"TERN collision at {hit[0]}")
    check(not body.line_trace_component(ue.Vector(0, 110, 100), ue.Vector(0, 110, -100),
                                        False, False, False), "Collision outside beam")
    floor = spawn(ue.StaticMeshActor, (0, 0, HULL.get_bounding_box().min.z-.2))
    floor.static_mesh_component.set_static_mesh(ue.load_asset("/Engine/BasicShapes/Plane"))
    floor.set_actor_scale3d(ue.Vector(300, 300, 1))
    mat = floor.static_mesh_component.create_dynamic_material_instance(
        0, ue.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    mat.set_vector_parameter_value("Color", ue.LinearColor(.12, .22, .31, 1))
    ACTORS.select_nothing()
    EDITOR.set_level_viewport_camera_info(ue.Vector(420, -620, 350), aim((420, -620, 350), (0, 0, 10)))


def inspect():
    # A transient editor-only recipe. No Python class is serialized into Content.
    @ue.uclass()
    class TernSettings(ue.Object):
        preset = ue.uproperty(str, meta=dict(Category="Bake to a new folder"))
        length_cm = ue.uproperty(float, meta=dict(Category="Hull", ClampMin="340", ClampMax="460"))
        beam_cm = ue.uproperty(float, meta=dict(Category="Hull", ClampMin="145", ClampMax="185"))
        depth_cm = ue.uproperty(float, meta=dict(Category="Hull", ClampMin="60", ClampMax="80"))
        assembly = ue.uproperty(ue.Blueprint, meta=dict(Category="Reference assets", EditCondition="false"))
        hull_and_interior = ue.uproperty(ue.StaticMesh, meta=dict(Category="Reference assets", EditCondition="false"))
        paired_oars = ue.uproperty(ue.StaticMesh, meta=dict(Category="Reference assets", EditCondition="false"))
        finish = ue.uproperty(ue.MaterialInterface, meta=dict(Category="Reference assets", EditCondition="false"))

    settings = TernSettings()
    settings.preset = os.environ["TERN_NAME"] + "_Custom"
    settings.length_cm, settings.beam_cm, settings.depth_cm = (
        float(os.environ["TERN_"+k]) for k in ("LENGTH", "BEAM", "DEPTH"))
    settings.assembly, settings.hull_and_interior, settings.paired_oars = BP, HULL, OAR
    settings.finish = HULL.get_material(0)
    opts = ue.EditorDialogLibraryObjectDetailsViewOptions()
    opts.set_editor_properties(dict(show_object_name=False, allow_search=False, min_width=650, min_height=590))
    if ue.EditorDialog.show_object_details_view("Tern | Bake a new rowboat", settings, opts):
        build(asset_root(settings.preset), Rowboat(settings.length_cm, settings.beam_cm, settings.depth_cm))


samples = []
start = time.monotonic()
closing = False


def tick(_dt):
    global closing
    try:
        elapsed = time.monotonic()-start
        if MODE == "Inspect" and closing:
            return
        if MODE != "Inspect" and elapsed > 90:
            raise TimeoutError("Test timed out")
        if MODE == "Simulate":
            world = EDITOR.get_game_world()
            if not world:
                return
            actors = ue.GameplayStatics.get_all_actors_of_class(world, BP.generated_class())
            if not actors:
                return
            obj = actors[0]
            t = ue.GameplayStatics.get_time_seconds(world)
            if samples and t <= samples[-1][0]:
                return
            if not samples:
                body = obj.static_mesh_component
                ue.log(f"TERN mass {body.get_mass()} kg, COM {body.get_center_of_mass()}")
                check(body.is_simulating_physics() and abs(body.get_mass()-110) < 1, "Unexpected hull physics")
            rot = obj.get_actor_rotation()
            buoy = obj.get_component_by_class(ue.BuoyancyComponent)
            samples.append((t, obj.get_actor_location().z, rot.pitch, rot.roll,
                            buoy.is_overlapping_water_body(), buoy.is_in_water_body()))
            if t < 16:
                return
            with (OUT/"float.csv").open("w", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(("seconds", "z_cm", "pitch_deg", "roll_deg", "overlap", "in_water"))
                writer.writerows(samples)
            settled = [s for s in samples if s[0] >= 6]
            for col, label in enumerate(("height cm", "pitch deg", "roll deg"), 1):
                values = [s[col] for s in settled]
                ue.log(f"TERN {label}: {min(values):.2f} .. {max(values):.2f}")
            wet = sum(s[4] and s[5] for s in settled)
            ue.log(f"TERN samples in water {wet}/{len(settled)}")
            check(samples[0][1] > 200 and settled[0][0] < 7, "Missed entry or settling interval")
            check(wet > .95*len(settled) and all(abs(s[1]) < 100 and max(abs(s[2]), abs(s[3])) < 30
                                                for s in settled), "Buoyancy test failed")
        elif elapsed < 6:
            return
        elif MODE == "Review":
            capture("ThreeQuarter", (570, -740, 516), (-15, 0, 14), 31)
            capture("Side", (0, -1040, 176), (0, 0, 17), 28)
            capture("Interior", (0, -245, 1120), (0, 0, 12), 42)
        elif MODE == "Inspect":
            # Modal Slate windows can pump nested ticks. Close the mesh toolkit
            # while editor services are still alive, before process teardown.
            closing = True
            try:
                inspect()
            finally:
                tools.close_all_editors_for_asset(HULL)
        ue.log(f"TERN OK: {MODE} {OUT}")
    except Exception:
        import traceback
        ue.log_error(traceback.format_exc())
    ue.unregister_slate_post_tick_callback(handle)
    if MODE == "Inspect":
        deadline = time.monotonic()+1

        def finish(_dt):
            if time.monotonic() >= deadline:
                ue.unregister_slate_post_tick_callback(pending)
                ue.EditorPythonScripting.set_keep_python_script_alive(False)

        pending = ue.register_slate_post_tick_callback(finish)
    else:
        ue.EditorPythonScripting.set_keep_python_script_alive(False)


if MODE == "Tank":
    tank()
else:
    if MODE == "Simulate":
        check(ue.EditorLoadingAndSavingUtils.load_map(LEVEL), "Load tank")
        ue.get_editor_subsystem(ue.LevelEditorSubsystem).editor_play_simulate()
    else:
        studio()
        if MODE == "Inspect":
            tools = ue.get_editor_subsystem(ue.AssetEditorSubsystem)
            check(tools.open_editor_for_assets([HULL]), "Open SM_Rowboat in Static Mesh Editor")
    ue.EditorPythonScripting.set_keep_python_script_alive(True)
    handle = ue.register_slate_post_tick_callback(tick)
