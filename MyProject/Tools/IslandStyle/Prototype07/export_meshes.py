"""Blender 4.5: convert source/*.npz to FBX with the Prototype 03 export settings."""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "Prototype03"))
import sculpt_assets as sa  # noqa: E402

sa.OUT = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype07" / "source"
for f in sorted(sa.OUT.glob("SM_*.npz")):
    d = np.load(f)
    V, T, UV, N, C = (d[k] for k in ("V", "T", "UV", "N", "C"))
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    flip = (fn * N[T].mean(1)).sum(1) < 0
    T = T.copy()
    T[flip] = T[flip][:, ::-1]
    sa.clear_scene()
    ob = sa.mesh_object(f.stem, V, T)
    sa.set_uv(ob.data, UV)
    sa.set_colors(ob.data, np.hstack([np.clip(C, 0, 1), np.ones((len(C), 1))]))
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    ob.data.normals_split_custom_set_from_vertices(N.tolist())
    sa.export_fbx(ob, f.stem)
print("EXPORT DONE")
