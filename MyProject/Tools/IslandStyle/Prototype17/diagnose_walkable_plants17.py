"""Find walkable Prototype 17 ground plants. Runtime only. Does not save maps."""
import json
import math
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
MAP = "/Game/IslandStyle/Prototype17/L_WildlifeLab"
PLACEMENTS = [
    ("WestSand", -2600.0, 1400.0, 620.0),
    ("MidSand", -1800.0, 1600.0, 640.0),
    ("EastSand", -1000.0, 1800.0, 560.0),
    ("RockyShore", -3000.0, 1900.0, 520.0),
    ("TideLine", -2000.0, 2200.0, 540.0),
]


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def in_habitat(x, y, pad=80.0):
    for name, hx, hy, radius in PLACEMENTS:
        dist = math.hypot(x - hx, y - hy)
        if dist <= radius + pad:
            return name, dist
    return None, None


def main():
    mgr = actors(ue.LandWildlifeManager)[0]
    rows = []
    for actor in actors(ue.InstancedFoliageActor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.static_mesh.get_name() if comp.static_mesh else ""
            if not any(k in mesh for k in ("Plant", "Flower", "FernSmall")):
                continue
            for i in range(int(comp.get_instance_count())):
                loc = comp.get_instance_transform(i, True).translation
                home, home_dist = in_habitat(loc.x, loc.y)
                if not home:
                    continue
                probes = []
                walkable = False
                for dx, dy in ((0, 0), (40, 0), (-40, 0), (0, 40), (0, -40), (70, 0), (-70, 0), (0, 70), (0, -70)):
                    pos = ue.Vector(float(loc.x) + dx, float(loc.y) + dy, 0.0)
                    ok = bool(mgr.is_walkable(pos))
                    probes.append({"dx": dx, "dy": dy, "ok": ok})
                    walkable = walkable or ok
                if not walkable:
                    continue
                rows.append(
                    {
                        "mesh": mesh,
                        "x": round(float(loc.x), 2),
                        "y": round(float(loc.y), 2),
                        "z": round(float(loc.z), 2),
                        "home": home,
                        "home_dist": round(home_dist, 1),
                        "center_walkable": probes[0]["ok"],
                        "probes": probes,
                    }
                )
    rows.sort(key=lambda r: (0 if r["center_walkable"] else 1, r["home_dist"]))
    out = {"count": len(rows), "plants": rows[:40]}
    (SAVED / "walkable_plants.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    ue.log("LIFE17 walkable plants %d" % len(rows))
    for row in rows[:12]:
        ue.log("LIFE17 plant %s" % row)


main()
