# Island Style Prototype 04: Volcanic Rock Polish

Refines the rock surfaces, fractures and basalt material of Prototype 03 in an
isolated copy of its map. Content goes to `/Game/IslandStyle/Prototype04/`;
generated sources, logs and captures go to `MyProject/Saved/IslandStyle/Prototype04/`.
The scripts read the Prototype 03 tools and sources and never write to them.

## Steps

1. `python make_rock_textures.py` writes the basalt, strata and moss textures.
2. `blender --background --python-exit-code 1 --python polish_rocks.py -- all`
   carves and exports the rocks. Pass a comma-separated list to rebuild some.
3. `python make_views.py` writes the shared before/after viewpoints.
4. `.\run_rock04.ps1 -Mode Build` replaces the Prototype 04 folder, imports the
   assets, copies `L_ShelteredIsle_Art03` and swaps the rock meshes.
5. `.\run_rock04.ps1 -Mode Before` and `-Mode After` capture both maps.
   Add `-Views RockDetail,ArchWest` to capture only some views.
6. `python make_comparisons.py` joins each pair side by side.

`diagnose_mesh.py` renders clay views and prints mesh statistics:
`blender --background --python diagnose_mesh.py -- <fbx> <out_prefix> "x,y,z" <distance>`.

## What changed from the Prototype 03 workflow

- `rock_polish.py` reuses the masses, warp and arch cuts from
  `../Prototype03/rock_formations.py`. It keeps the original cell offsets and
  ledges with wider transitions, drops the finest noise, and subtracts
  individual fractures from the distance field.
- Each fracture is a kinked, tapered path projected onto one face. Its profile
  has a worn outer mouth over a steeper inner split, and each lip is chipped
  separately. Width, depth and count are set in `Polish.carve`.
- Fractures stay away from plants that Prototype 03 placed on the rock.
- `polish_rocks.py` uses 13 cm voxels on large formations, a higher triangle
  budget, sharp edges above 55 degrees and area-weighted normals.
- Vertex colour keeps R occlusion, G wear, B moss. UV0 now stores per-mass tone
  in x and cavity depth in y. `M_Basalt04` depends on that layout, so it is not
  interchangeable with the Prototype 03 meshes.
- `make_rock_textures.py` builds 2048 px basalt from overlapping tilted slabs
  and a few drawn fissures. Masks: R roughness, G height, B cavity.
- `materials_rock04.py` adds `CavityStrength`, `StrataAmount` and `MossTint`.

## Manual sculpting in Blender

No hand sculpting was done here. To refine a hero rock by hand, import its FBX
from `source/`, sculpt with Crease, Scrape and Trim brushes while keeping the
`Col` attribute and UVs, then export over the same FBX with the settings in
`../Prototype03/sculpt_assets.py` (`export_fbx`) and rerun the build. Deep new
cuts need their cavity value painted into UV y, or added as a fracture in
`rock_polish.py` so the masks are rebaked. Rerunning `polish_rocks.py`
overwrites manual edits.
