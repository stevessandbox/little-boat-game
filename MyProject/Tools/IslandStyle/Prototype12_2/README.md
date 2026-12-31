# Island Style Prototype 12.2: surface pattern and coral colour

Builds `/Game/IslandStyle/Prototype12_2/L_ShelteredIsle_ReefTune` from a copy of Prototype 12.1 and assigns isolated native Water material instances plus isolated coral material instances. Open the map and press **Play** or **Simulate**. The saved map uses `MI_Water_Ocean_ClearRead` and the original Prototype 09 coral materials. Capture scripts swap looks at runtime and do not save the map.

Output goes to `Saved/IslandStyle/Prototype12_2/`. Prototype 03 water, Prototypes 09–12.1, production `MI_Water_Ocean` and original coral, fish and seaweed materials stay untouched.

## Commands

```powershell
.\run_look12_2.ps1 -Mode Dump
.\run_look12_2.ps1 -Mode Build            # replaces /Game/IslandStyle/Prototype12_2
.\run_look12_2.ps1 -Mode Capture          # add -Only ClearRead,Refined for a subset
.\run_look12_2.ps1 -Mode Perf
python -B sample_colour12_2.py
python -B analyse_look12_2.py
python -B make_review12_2.py
.\hash_protected12_2.ps1 -Stage after
```

`Build` regenerates every Prototype 12.2 asset. Keep hand edits outside this folder or add them to `looks12_2.py`.

## Looks

`looks12_2.py` holds the parameter sets. Each water look duplicates the Prototype 03 ocean, LOD and far-mesh instances. ClearRead absorption `(34, 92, 380)` and refraction `1.02` stay the water baseline.

| Look | Change from ClearRead | Role |
| --- | --- | --- |
| `ClearRead` | none | Control surface and original coral |
| `NearBalanced` | Near normals 0.14 | Alternative 1 |
| `NearSoft16` | Near normals 0.16 | Alternative 2, softer intensity |
| `NearTile` | Near scale 512 → 768 | Alternative 2, adjusted tiling |
| `LayerAlt` | Distant A/B 0.18 / 0.11, scale 4200, speed 0.55 | Alternative 3 |
| `Refined` | ClearRead water, refined coral instances | Coral palette |
| `BalancedRefined` | Near 0.14 + refined coral | Combined candidate |
| `LayerRefined` | Distant layers + refined coral | Combined neighbour |

Coral instances live under `/Game/IslandStyle/Prototype12_2/Coral/`. Rose, Coral, Amber and Ochre receive small palette, fill and compensation changes. Violet, Teal and Muted are duplicated unchanged. Fish and seaweed materials are not swapped.

Review cameras are in the outliner under `Look/ReviewCameras`.
