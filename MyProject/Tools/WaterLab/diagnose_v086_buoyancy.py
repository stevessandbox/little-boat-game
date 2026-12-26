"""Diagnose v08.6 native buoyancy without saving the protected map."""
from pathlib import Path
import time

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview"
DUMP = OUT_DIR / "v086_buoyancy_diag.txt"
CSV = OUT_DIR / "v086_buoyancy_diag.csv"
HANDLE = None
STARTED = None
DEADLINE = None
ROWS = [
    "time,label,x,y,z,vz,simulate,overlap,in_water,bodies,mass,pontoon0_in,pontoon0_water,pontoon0_immersion,query_z"
]
SETUP = []


def game_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def floats(world):
    found = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.Actor):
        label = actor.get_actor_label()
        if "Float" in label or "VanillaFloat" in actor.get_class().get_name():
            found.append(actor)
    return found


def water_bodies(world):
    found = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.Actor):
        name = actor.get_class().get_name()
        if "WaterBody" in name:
            found.append(actor)
    return found


def dump_setup(world, title):
    SETUP.append(title)
    for body in water_bodies(world):
        comp = body.get_water_body_component() if hasattr(body, "get_water_body_component") else None
        SETUP.append(f"BODY {body.get_actor_label()} class={body.get_class().get_name()}")
        if comp is None:
            SETUP.append("  no water body component")
            continue
        for prop in (
            "collision_extents",
            "ocean_extents",
            "target_wave_mask_depth",
            "collision_height_offset",
            "shape_dilation",
        ):
            try:
                SETUP.append(f"  {prop}={comp.get_editor_property(prop)}")
            except Exception as exc:
                SETUP.append(f"  {prop}=<{exc}>")
        try:
            SETUP.append(f"  collision_enabled={comp.get_collision_enabled()}")
            SETUP.append(f"  generate_overlap={comp.get_editor_property('generate_overlap_events')}")
            SETUP.append(f"  collision_profile={comp.get_collision_profile_name()}")
            SETUP.append(f"  object_type={comp.get_collision_object_type()}")
        except Exception as exc:
            SETUP.append(f"  collision dump failed: {exc}")
        try:
            children = body.get_components_by_class(ue.PrimitiveComponent)
            SETUP.append(f"  primitive_count={len(children)}")
            for child in children:
                SETUP.append(
                    "  prim {0} enabled={1} overlap={2} profile={3}".format(
                        child.get_name(),
                        child.get_collision_enabled(),
                        child.get_editor_property("generate_overlap_events"),
                        child.get_collision_profile_name(),
                    )
                )
        except Exception as exc:
            SETUP.append(f"  primitive dump failed: {exc}")
    for actor in floats(world):
        mesh = actor.static_mesh_component if hasattr(actor, "static_mesh_component") else None
        buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
        SETUP.append(f"FLOAT {actor.get_actor_label()} loc={actor.get_actor_location()}")
        if mesh:
            SETUP.append(
                "  mesh simulate={0} overlap={1} enabled={2} profile={3} object={4} mass={5}".format(
                    mesh.is_simulating_physics(),
                    mesh.get_editor_property("generate_overlap_events"),
                    mesh.get_collision_enabled(),
                    mesh.get_collision_profile_name(),
                    mesh.get_collision_object_type(),
                    mesh.get_mass(),
                )
            )
        if buoyancy:
            data = buoyancy.get_editor_property("buoyancy_data")
            SETUP.append(
                "  buoyancy pontoons={0} coeff={1} damp={2} overlapping={3} in_water={4} bodies={5}".format(
                    len(data.get_editor_property("pontoons")),
                    data.get_editor_property("buoyancy_coefficient"),
                    data.get_editor_property("buoyancy_damp"),
                    buoyancy.is_overlapping_water_body(),
                    buoyancy.is_in_water_body(),
                    len(buoyancy.get_current_water_body_components()),
                )
            )
            try:
                SETUP.append(f"  async={buoyancy.is_using_async_path()}")
            except Exception as exc:
                SETUP.append(f"  async=<{exc}>")
        else:
            SETUP.append("  buoyancy=None")


def query_water_z(world, location):
    for body in water_bodies(world):
        if "Ocean" not in body.get_class().get_name() and "Ocean" not in body.get_actor_label():
            continue
        try:
            result = body.get_water_body_component().get_water_surface_info_at_location(location)
            # Python may return a tuple or a struct.
            if isinstance(result, tuple):
                for item in result:
                    if hasattr(item, "z"):
                        return item.z
            if hasattr(result, "water_surface_location"):
                return result.water_surface_location.z
        except Exception:
            pass
    return None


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
        for actor in floats(world):
            loc = actor.get_actor_location()
            mesh = actor.static_mesh_component
            vel = mesh.get_physics_linear_velocity() if mesh else ue.Vector(0, 0, 0)
            buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
            overlap = buoyancy.is_overlapping_water_body() if buoyancy else False
            in_water = buoyancy.is_in_water_body() if buoyancy else False
            bodies = len(buoyancy.get_current_water_body_components()) if buoyancy else 0
            pontoon_in = ""
            pontoon_water = ""
            pontoon_imm = ""
            if buoyancy:
                data = buoyancy.get_editor_property("buoyancy_data")
                pontoons = data.get_editor_property("pontoons")
                if pontoons:
                    p0 = pontoons[0]
                    pontoon_in = p0.get_editor_property("is_in_water") if hasattr(p0, "get_editor_property") else ""
                    try:
                        pontoon_in = p0.get_editor_property("b_is_in_water")
                    except Exception:
                        try:
                            pontoon_in = p0.get_editor_property("is_in_water")
                        except Exception:
                            pontoon_in = "?"
                    try:
                        pontoon_water = f"{p0.get_editor_property('water_height'):.1f}"
                    except Exception:
                        pontoon_water = "?"
                    try:
                        pontoon_imm = f"{p0.get_editor_property('immersion_depth'):.1f}"
                    except Exception:
                        pontoon_imm = "?"
            query_z = query_water_z(world, loc)
            query_s = "" if query_z is None else f"{query_z:.1f}"
            mass = mesh.get_mass() if mesh else 0.0
            simulating = mesh.is_simulating_physics() if mesh else False
            ROWS.append(
                f"{elapsed:.2f},{actor.get_actor_label()},{loc.x:.1f},{loc.y:.1f},{loc.z:.1f},{vel.z:.1f},{simulating},{overlap},{in_water},{bodies},{mass:.2f},{pontoon_in},{pontoon_water},{pontoon_imm},{query_s}"
            )
        if elapsed >= 8.0:
            dump_setup(world, "SIMULATE END")
            finish()
    except Exception as exc:
        SETUP.append("ERROR " + str(exc))
        finish()


def finish():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DUMP.write_text("\n".join(SETUP) + "\n", encoding="utf-8")
    CSV.write_text("\n".join(ROWS) + "\n", encoding="utf-8")
    ue.log("v08.6 buoyancy diagnosis written")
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
elif hasattr(subsystem, "editor_request_begin_play"):
    subsystem.editor_request_begin_play()
else:
    raise RuntimeError("No editor simulate entry point")

DEADLINE = time.monotonic() + 90.0
ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)
