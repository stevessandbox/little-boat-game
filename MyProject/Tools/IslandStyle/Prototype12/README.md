# Island Style Prototype 12: underwater visibility and colour

Builds `/Game/IslandStyle/Prototype12/L_ShelteredIsle_ReefLook` from a copy of Prototype 11 and assigns isolated native Water material instances. Open the map and press **Play** or **Simulate**. The saved map uses `MI_Water_Ocean_Original`. Capture scripts swap looks at runtime and do not save the map.

Output goes to `Saved/IslandStyle/Prototype12/`. Prototype 03 water assets and the Prototype 11 map stay untouched.

## Commands

```powershell
.\run_look12.ps1 -Mode Dump
.\run_look12.ps1 -Mode Build            # replaces /Game/IslandStyle/Prototype12
.\run_look12.ps1 -Mode Capture          # add -Only Original,Readable for a subset
.\run_look12.ps1 -Mode Perf
python -B sample_colour12.py
python -B make_review12.py
.\hash_protected12.ps1 -Stage after
```

`Build` regenerates every Prototype 12 asset. Keep hand edits outside this folder or add them to `looks12.py`.

## Looks

`looks12.py` holds the parameter sets. Each look duplicates the Prototype 03 ocean, LOD and far-mesh instances.

| Look | Change from Original | Role |
| --- | --- | --- |
| `Original` | none | Isolated copy of the current water |
| `Readable` | `Absorption.R` 10 → 34 | Best sailing-camera look |
| `Atmosphere` | `Absorption.R` 10 → 32 | Slightly moodier neighbour |
| `ClearShallow` | `Absorption.R` 10 → 38 | Clearer shallows, weaker water colour |

On the native `Water_Material`, `Absorption` is an absorption distance. Raising a channel lets that colour travel farther. Scattering, albedo, roughness, specular and waves stay at the Prototype 03 values on the candidate looks.

Review cameras are in the outliner under `Look/ReviewCameras`.
