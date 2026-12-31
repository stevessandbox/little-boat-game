# Island Style Prototype 09: underwater life

Builds `/Game/IslandStyle/Prototype09/L_ShelteredIsle_UnderwaterLife` from a copy of Prototype 08 and adds a reusable kit of coral, seaweed, seabed dressing and bubbles. Output goes to `Saved/IslandStyle/Prototype09/`. The tools read helpers and saved sources from Prototypes 03 to 07.

## Rebuild

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
.\run_underwater09.ps1 -Mode Inspect    # records rock transforms and water settings
& $blender --background --python sample_rocks09.py
& $blender --background --python export_underwater09.py   # add -- SM_A,SM_B for a subset
python -B make_texture09.py
python -B layout_underwater09.py
.\run_underwater09.ps1 -Mode Build      # replaces /Game/IslandStyle/Prototype09
.\run_underwater09.ps1 -Mode Before
.\run_underwater09.ps1 -Mode After      # add -Views 04_CoralCloseup,07_Bubbles for a subset
python -B make_comparisons09.py
```

`.\run_underwater09.ps1 -Mode Diagnose` reruns the water investigation from `diagnose.json`. Delete `rock_height.npz` if the rocks change.

Review cameras are in the outliner under `Underwater/ReviewCameras` and bubble emitters under `Underwater/Bubbles`.

## Reuse guide

### Assets

Everything is under `/Game/IslandStyle/Prototype09/`. Each family (`Coral`, `Seaweed`, `Dressing`) has its own subfolder in `Meshes/`, `Materials/` and `FoliageTypes/`. The only shared asset is the greyscale detail texture `T_Underwater09`.

- `SM_Coral_*`: branching (`BranchA`, `BranchB`), clustered (`Fingers`, `Dome`, `Tubes`, `Cushion`), low-growing (`CrustA`, `CrustB`, `Shelves`) and large (`GrandTable`, `GrandFan`, `GrandTree`).
- `SM_Weed_*`: short (`Seagrass`, `Lettuce`, `Paddle`), medium (`Branching`, `Feather`) and tall (`Kelp`, `KelpBroad`, `Ribbon`).
- `SM_Bed_*`: shells, pebbles, stones and three formations. `SM_Bed_Tufts` and `SM_Bed_Sprouts` belong to the Seaweed family so that they sway.

The origin of every mesh is at seabed level, and each extends slightly below it. Meshes use Nanite and have no collision.

### Recolouring for another island or a swamp

Meshes store no colour, so one mesh serves every environment.

1. Duplicate a material instance such as `MI_UW_Coral_Rose`, or add an entry to `palettes09.py` and rebuild. `MI_UW_Seaweed_Swamp` and `MI_UW_Dressing_SwampMud` are examples.
2. Set `BaseColor`, `BodyColor`, `TipColor` and `AccentColor`. `GradientShift` moves the blend, `AccentAmount` controls per-part variation and `Variation` varies brightness between instances.
3. Duplicate the foliage type and put the new instance in its Override Materials. Paint with Foliage Mode, or assign the instance to any placed mesh.

All three master materials share the same vertex data, so a mesh also accepts another family's material:

| Channel | Meaning |
| --- | --- |
| Vertex R | Gradient, 0 at the base and 1 at tips and rims |
| Vertex G | Openness, 0 in crevices and 1 when exposed |
| Vertex B | Accent amount per part |
| UV X | Position across a leaf |
| UV Y | Sway weight (stored inverted after import) |

### Matching different water

The defaults offset the strong red absorption of this island's water.

- `Compensation` tints assets seen from above and reaches full strength at `CompensationDepth` (cm). `FillAmount` adds soft self-light.
- `UnderwaterCompensation` and `UnderwaterFill` apply when the camera is below `WaterLevel` (world Z in cm).
- For neutral water or dry display, set both compensations to (1, 1, 1) and both fills to 0.

`SwayStrength` (cm, keep under about 25) and `SwaySpeed` control seaweed motion. Sway stops beyond 50 m.

### Bubbles

Drag `NS_Bubbles_Sparse`, `NS_Bubbles_Steady` or `NS_Bubbles_Lively` from `Effects/` into a level. Each placed actor is independent:

- Choose its preset in the Niagara System Asset slot.
- Scale the actor uniformly to change bubble size. Rise speed is unaffected.
- Rotate it around Z only, because bubbles rise along the actor's up axis.
- Deactivate or move any single emitter without affecting the others.

`MI_UW_Bubble` holds `WaterLevel`, `SurfaceFade`, `CoreColor`, `RimColor`, `Brightness` and `Wobble`. Bubbles shrink away as they reach `WaterLevel`. For a different water height, duplicate the instance and a preset and assign one to the other.

Bubbles rise 55 to 80 cm/s for up to 8.5 s, which suits depths up to about 4.5 m. Emitters sleep beyond 50 m. To add a preset, edit `PRESETS` in `bubbles09.py`. Lightweight Niagara emitters simulate at most 8 spawn groups at once, so keep the lifetime shorter than the loop and use no more than six bursts.

### Generating new shapes

`underwater_kit.py` builds meshes from parameters and a seed. For example, `branching(seed, ...)` and `kelp(seed, stems, H, ...)` produce variants. Add an entry to `KIT` and rerun the exporter. `frond` supports lance, strap, round, ruffle and paddle leaves.

### Placing on other terrain

`seabed_scatter.py` works with any terrain, in metres with Z up.

```python
B = Seabed(terrain, kit, samples, half=128, water=0.0, seed=1)
B.add_rock(world_triangles, owner=0)   # (n, 3, 3) array per rock
B.close()
B.limit = lambda x, y: -0.5            # highest allowed top
B.allowed = lambda x, y: True          # return False to keep an area clear
B.group(["SM_Coral_BranchA"], x, y, 8, 3.0, (0.9, 1.4), "Rose")
B.place("SM_Coral_CrustA", x, y, 1.0, on_rock=True)
spot = B.crevice(0)                    # notch suited to a bubble emitter
instances = B.instances()              # Unreal-space transforms per mesh|palette
```

`kit` and `samples` come from `manifest.json` and `samples.npz`. `place` lowers each instance until its base is seated and rejects sites that are steep, uneven, crowded, too shallow or that intersect rock. `layout_underwater09.py` is the composition for this island only.
