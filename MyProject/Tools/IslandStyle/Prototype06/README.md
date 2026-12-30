# Island Style Prototype 06: ground and vegetation polish

Builds `/Game/IslandStyle/Prototype06/L_ShelteredIsle_GroundPolish`, a copy of the Prototype 05 map with modelled 3D grass, clustered ground cover and a forest-floor material. Output goes to `Saved/IslandStyle/Prototype06/`.

## Rebuild

Run from this folder with system Python (numpy, Pillow) and Blender 4.5.

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
& $blender --background --python export_kit.py -- all   # 'kit' alone if rock_points.npz exists
python -B make_ground_textures.py
python -B layout_ground06.py
python -B make_views.py
.\run_ground06.ps1 -Mode Build      # replaces /Game/IslandStyle/Prototype06
.\run_ground06.ps1 -Mode Before
.\run_ground06.ps1 -Mode After      # optional: -Views 03_DenseGrass,05_CloseBlades
python -B make_comparisons.py
```

The tools import helpers from `../Prototype03` and read saved sources from Prototypes 03 to 05.

## Files

| File | Role | Reusable |
| --- | --- | --- |
| `ground_kit.py` | Mesh builders and the `KIT` registry | Yes |
| `export_kit.py` | FBX export, manifest, preview sheet, rock sampling | Kit export yes |
| `make_ground_textures.py` | Tileable turf, earth and litter layers | Yes |
| `ground_scatter.py` | `Field` layers, exclusion, clustering, export | Yes |
| `materials_ground06.py` | Master materials | Yes |
| `layout_ground06.py` | Composition for this island | Island-specific |
| `build_ground06.py` | Import, foliage types, map assembly | Partly |
| `make_views.py`, `capture_ground06.py`, `make_comparisons.py` | Review captures | Partly |

## Assets

Everything lives in `/Game/IslandStyle/Prototype06/`:

- `Meshes/{Grass,Plants,Debris}/SM_*`
- `FoliageTypes/{Grass,Plants,Debris}/FT_*`, one per mesh
- `Materials/M_Ground06`, `M_Grass06`, `M_GroundPlant06`, `M_GroundDebris06` and their `MI_*` instances
- `Textures/`

## Vertex data

| Family | Vertex colour | UV |
| --- | --- | --- |
| Grass | R per-blade variation, G position along blade, B dryness | X across blade, Y wind weight |
| Plants, Debris | Linear base colour | X across leaf, Y wind weight |

Rigid parts use UV (0.5, 0). FBX import flips V, so the wind shader reads `1 - UV.y`.

`T_Floor06_Masks` covers a square of half-size `FloorHalf` metres around the origin: R turf, G moisture, B litter, A rock proximity. Layer albedo alpha stores height for blending.

## Reusing the kit

1. **Paint by hand.** Add the `FT_*` assets to Foliage Mode in any level. They carry scale ranges, spacing, culling and wind settings.
2. **Recolour.** Create a child of `M_Grass06` and set `RootColor`, `ColorA`, `ColorB`, `TipColor`, `DryColor`, `Dryness` and `WindStrength`. `MI_Grass06_Wetland` and `SM_Grass_Sedge` are a starting point for riverbanks and wetlands.
3. **Add a variant.** Add an entry to `KIT` in `ground_kit.py`, for example `tuft(...)` or `flowers(...)` with new parameters.
4. **Compose a new area.** Copy `layout_ground06.py`. Create a `Field` with the new height function, fill `blocked`, `clearance`, `grass` and the mask layers, then call `emit` and `cluster`. `build_ground06.py` shows how to feed the result to `InstancedFoliageActor.add_instances_and_wait`.
5. **Reuse the floor.** Point a child of `M_Ground06` at a new `Floor` mask. The beach and seabed still come from the Prototype 03 mask and assume sea level at Z = 0, so override `Mask` for other terrain.
