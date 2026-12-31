"""Blender 4.5: extract the triangles of the rock meshes used by the map."""
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle"
files = {f.stem: f for p in ("Prototype03", "Prototype04", "Prototype05") for f in (ROOT / p / "source").glob("SM_*.fbx")}
out = {}
for name, f in files.items():
    if not name.startswith(("SM_Arch", "SM_Boulder", "SM_Cliff", "SM_Coast", "SM_Mesa", "SM_Shore", "SM_Submerged")):
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(f))
    ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    me = ob.data
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    M = np.array(ob.matrix_world)
    V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    out[name] = V[T.reshape(-1, 3)].astype(np.float32)
    print("ROCK", name, f.parts[-3], V.min(0).round(2), V.max(0).round(2), flush=True)
np.savez(ROOT / "Prototype09" / "rock_tris.npz", **out)
