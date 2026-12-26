"""Dump v08.7 boat and water-body setup, then record a short Simulate."""
from pathlib import Path
import time

import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview"
DUMP = OUT_DIR / "native_buoyancy_diag.txt"
CSV = OUT_DIR / "native_buoyancy_diag.csv"
HANDLE = None
STARTED = None
DEADLINE = None
ROWS = [
    "time,label,x,y,z,pitch,roll,vz,simulate,overlap,in_water,bodies,mass,p0_water,p0_imm,p0_force,coeff,pontoons"
]
SETUP = []


def game_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def boats(world):
    found = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.Actor):
        if actor.get_actor_label().startswith("Boat |") or "NativeTestBoat" in actor.get_class().get_name():
            found.append(actor)
    return found


def water_bodies(world):
    found = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.Actor):
        if "WaterBody" in actor.get_class().get_name():
            found.append(actor)
    return found


def prop(obj, name, default="?"):
    try:
        return obj.get_editor_property(name)
    except Exception:
        return default


def dump_setup(world, title):
    SETUP.append(title)
    for body in water_bodies(world):
        SETUP.append(f"BODY {body.get_actor_label()} class={body.get_class().get_name()}")
        try:
            comp = body.get_water_body_component()
        except Exception:
            comp = None
        if comp is None:
            SETUP.append("  no water body component")
            continue
        for name in (
            "collision_extents",
            "ocean_extents",
            "collision_height_offset",
            "shape_dilation",
            "affects_landscape",
            "target_wave_mask_depth",
        ):
            SETUP.append(f"  {name}={prop(comp, name)}")
        try:
            SETUP.append(f"  collision_enabled={comp.get_collision_enabled()}")
            SETUP.append(f"  generate_overlap={prop(comp, 'generate_overlap_events')}")
            SETUP.append(f"  collision_profile={comp.get_collision_profile_name()}")
        except Exception as exc:
            SETUP.append(f"  collision dump failed: {exc}")
        try:
            children = body.get_components_by_class(ue.PrimitiveComponent)
            SETUP.append(f"  primitive_count={len(children)}")
            for child in children:
                origin, extent = child.get_local_bounds()
                world_loc = child.get_world_location()
                SETUP.append(
                    "  prim {0} enabled={1} overlap={2} profile={3} loc=({4:.1f},{5:.1f},{6:.1f}) extent=({7:.1f},{8:.1f},{9:.1f})".format(
                        child.get_name(),
                        child.get_collision_enabled(),
                        prop(child, "generate_overlap_events"),
                        child.get_collision_profile_name(),
                        world_loc.x, world_loc.y, world_loc.z,
                        extent.x, extent.y, extent.z,
                    )
                )
        except Exception as exc:
            SETUP.append(f"  primitives=<{exc}>")
    for actor in boats(world):
        loc = actor.get_actor_location()
        scale = actor.get_actor_scale3d()
        mesh = actor.static_mesh_component
        buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
        SETUP.append(
            f"BOAT {actor.get_actor_label()} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) scale=({scale.x:.2f},{scale.y:.2f},{scale.z:.2f})"
        )
        if mesh:
            SETUP.append(
                "  mesh simulate={0} profile={1} object={2} overlap={3} enabled={4} mass={5}".format(
                    mesh.is_simulating_physics(),
                    mesh.get_collision_profile_name(),
                    mesh.get_collision_object_type(),
                    prop(mesh, "generate_overlap_events"),
                    mesh.get_collision_enabled(),
                    mesh.get_mass(),
                )
            )
        if buoyancy:
            data = prop(buoyancy, "buoyancy_data")
            pontoons = prop(data, "pontoons", [])
            SETUP.append(
                "  buoyancy pontoons={0} coeff={1} damp={2} max_force={3} overlapping={4} in_water={5}".format(
                    len(pontoons) if pontoons != "?" else "?",
                    prop(data, "buoyancy_coefficient"),
                    prop(data, "buoyancy_damp"),
                    prop(data, "max_buoyant_force"),
                    buoyancy.is_overlapping_water_body(),
                    buoyancy.is_in_water_body(),
                )
            )
            if pontoons and pontoons != "?":
                for index, pontoon in enumerate(pontoons):
                    SETUP.append(
                        "  pontoon{0} loc={1} radius={2} enabled={3} water={4} imm={5} force={6}".format(
                            index,
                            prop(pontoon, "relative_location"),
                            prop(pontoon, "radius"),
                            prop(pontoon, "enabled"),
                            prop(pontoon, "water_height"),
                            prop(pontoon, "immersion_depth"),
                            prop(pontoon, "local_force"),
                        )
                    )


def pontoon0(buoyancy):
    try:
        data = buoyancy.get_editor_property("buoyancy_data")
        pontoons = data.get_editor_property("pontoons")
        p0 = pontoons[0]
        force = p0.get_editor_property("local_force")
        return (
            f"{p0.get_editor_property('water_height'):.1f}",
            f"{p0.get_editor_property('immersion_depth'):.1f}",
            f"{force.z:.1f}",
            f"{data.get_editor_property('buoyancy_coefficient'):.3f}",
            str(len(pontoons)),
        )
    except Exception:
        return "?", "?", "?", "?", "?"


def tick(_delta):
    global STARTED
    try:
        now = time.monotonic()
        if now > DEADLINE:
            raise TimeoutError("Buoyancy diagnosis timed out")
        world = game_world()
        if world is None:
            return
        if STARTED is None:
            STARTED = now
            dump_setup(world, "SIMULATE START")
        elapsed = now - STARTED
        for actor in boats(world):
            loc = actor.get_actor_location()
            rot = actor.get_actor_rotation()
            mesh = actor.static_mesh_component
            vel = mesh.get_physics_linear_velocity() if mesh else ue.Vector(0, 0, 0)
            buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
            water, imm, force, coeff, count = pontoon0(buoyancy) if buoyancy else ("?", "?", "?", "?", "?")
            ROWS.append(
                "{0:.2f},{1},{2:.1f},{3:.1f},{4:.1f},{5:.1f},{6:.1f},{7:.1f},{8},{9},{10},{11},{12:.1f},{13},{14},{15},{16},{17}".format(
                    elapsed,
                    actor.get_actor_label(),
                    loc.x, loc.y, loc.z,
                    rot.pitch, rot.roll,
                    vel.z,
                    mesh.is_simulating_physics() if mesh else False,
                    buoyancy.is_overlapping_water_body() if buoyancy else False,
                    buoyancy.is_in_water_body() if buoyancy else False,
                    len(buoyancy.get_current_water_body_components()) if buoyancy else 0,
                    mesh.get_mass() if mesh else 0.0,
                    water, imm, force, coeff, count,
                )
            )
        if elapsed >= 8.0:
            finish()
    except Exception as exc:
        ROWS.append("ERROR," + str(exc))
        finish()


def finish():
    world = game_world()
    if world is not None:
        dump_setup(world, "SIMULATE END")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DUMP.write_text("\n".join(SETUP) + "\n", encoding="utf-8")
    CSV.write_text("\n".join(ROWS) + "\n", encoding="utf-8")
    ue.log("Native buoyancy diagnosis written")
    if HANDLE is not None:
        ue.unregister_slate_post_tick_callback(HANDLE)
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.SystemLibrary.quit_editor()


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

editor_world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
dump_setup(editor_world, "EDITOR WORLD")

subsystem = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
if hasattr(subsystem, "editor_play_simulate"):
    subsystem.editor_play_simulate()
else:
    raise RuntimeError("No editor simulate entry point")

DEADLINE = time.monotonic() + 90.0
ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
