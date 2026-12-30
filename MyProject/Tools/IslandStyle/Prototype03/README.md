# Island Style Prototype 03

Isolated art-direction study of The Sheltered Isle. Content goes to
`/Game/IslandStyle/Prototype03/`; generated sources, logs and captures go to
`MyProject/Saved/IslandStyle/Prototype03/`.

## Steps

1. `python make_textures.py` writes the surface textures and foliage atlas.
2. `blender --background --python sculpt_assets.py -- rocks` carves the rocks.
   Use `veg` for vegetation or a comma-separated list of mesh names.
3. `python layout_art03.py` writes the heightfield, ground mask and `layout.json`.
4. `.\run_art03.ps1 -Mode Build` rebuilds the content folder and map.
5. `.\run_art03.ps1 -Mode Capture` takes the review shots. Set `ART03_VIEWS`
   to a comma-separated list to capture only some of them.
6. `-Mode Play`, `-Mode Dump` and `-Mode Compare` verify water, list the map
   contents and capture Prototype 02 read-only.
7. `python make_comparisons.py` joins the Prototype 02 and 03 shots.

Steps 1, 3 and 7 need Python with numpy and Pillow. Step 2 was run with Blender 4.5.

## Files

- `rock_carve.py`: signed-distance carving, surface extraction and mask baking.
- `rock_formations.py`: the individually composed rock formations.
- `foliage_build.py`: trees and plants.
- `sculpt_assets.py`: Blender finishing, FBX export and previews.
- `layout_art03.py`: coastline, terrain, placement and cameras.
- `materials_art03.py`: basalt, ground and foliage material families.
- `build_art03.py`: import, assembly and saving in Unreal.
