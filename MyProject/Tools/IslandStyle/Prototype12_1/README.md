# Island Style Prototype 12.1: underwater distortion and surface clarity

Builds `/Game/IslandStyle/Prototype12_1/L_ShelteredIsle_ReefClear` from a copy of Prototype 12 and assigns isolated native Water material instances. Open the map and press **Play** or **Simulate**. The saved map uses `MI_Water_Ocean_Readable`. Capture scripts swap looks at runtime and do not save the map.

Output goes to `Saved/IslandStyle/Prototype12_1/`. Prototype 03 water, Prototype 11, Prototype 12 and production `MI_Water_Ocean` stay untouched.

## Commands

```powershell
.\run_look12_1.ps1 -Mode Dump
.\run_look12_1.ps1 -Mode DumpInstances
.\run_look12_1.ps1 -Mode Build            # replaces /Game/IslandStyle/Prototype12_1
.\run_look12_1.ps1 -Mode Capture          # add -Only Original,Readable,ClearRead for a subset
.\run_look12_1.ps1 -Mode Perf
python -B sample_colour12_1.py
python -B analyse_look12_1.py
python -B make_review12_1.py
.\hash_protected12_1.ps1 -Stage after
```

`Build` regenerates every Prototype 12.1 asset. Keep hand edits outside this folder or add them to `looks12_1.py`.

## Looks

`looks12_1.py` holds the parameter sets. Each look duplicates the Prototype 03 ocean, LOD and far-mesh instances. Readable absorption `(34, 92, 380)` is the colour baseline.

| Look | Change from Readable | Role |
| --- | --- | --- |
| `Original` | `Absorption.R` 34 → 10 | Isolated Prototype 11 colour |
| `Readable` | none | Prototype 12 colour baseline |
| `ClearRead` | `Refraction` 1.10 → 1.02 | Leading clarity look |
| `Balanced` | `Refraction` 1.03, near normals 0.14 | Softer surface neighbour |
| `RefractOff` | `Refraction` 1.00 | Zero Pixel Normal Offset probe |
| `NearOnly` / `DistantOnly` / `DistantAOnly` / `DistantBOnly` | normal-layer probes | Cross-pattern isolation |
| `WavesOff` | `Enable Waves` off | Geometry probe |
| `ReflectSoft` | lower specular | Surface-sheen probe |

On the native `Water_Material`, refraction uses Pixel Normal Offset. `Refraction = 1.0` is no scene-colour distortion. Waves, queries, buoyancy, coral, fish and seaweed stay native.

Review cameras are in the outliner under `Look/ReviewCameras`.
