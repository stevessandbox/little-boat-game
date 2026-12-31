# Island Style Prototype 13.2: hybrid ground selection and rock composition

Builds `/Game/IslandStyle/Prototype13_2/L_GroundLab` from a copy of Prototype 13. The saved map uses isolated Combined ground rebuilt from Prototype 13 Combined, NearBalanced water and Organic coral. Capture scripts and the Play panel change ground scalars at runtime and do not save those assignments.

Output goes to `Saved/IslandStyle/Prototype13_2/`. Prototype 13, Prototype 13.1, original `M_Ground07`, `MI_Ground07_Island`, Prototype 03 sand, Prototype 06/07 floor textures, production water, coral, fish, Tern, Prototypes 12.3 and 12.4, and B_Rot30 stay untouched.

This prototype selects a hybrid of Prototype 13 Combined and Prototype 13.1 Refined. It does not choose a production winner.

## Commands

```powershell
.\run_ground13_2.ps1 -Mode Inspect
.\run_ground13_2.ps1 -Mode Build
.\run_ground13_2.ps1 -Mode CaptureCombined
.\run_ground13_2.ps1 -Mode Capture
.\run_ground13_2.ps1 -Mode CaptureOriginalRocks
.\run_ground13_2.ps1 -Mode CaptureRocks
.\run_ground13_2.ps1 -Mode CaptureNoBubble
.\run_ground13_2.ps1 -Mode CaptureGameplay
.\run_ground13_2.ps1 -Mode Perf
.\run_ground13_2.ps1 -Mode ReviewVerify
python -B make_review13_2.py
.\hash_protected13_2.ps1 -Stage after
```

`Build` regenerates every Prototype 13.2 asset, then installs the review panel. `ReviewBuild` adds or rebuilds only the panel on the existing lab map. `CaptureCombined` photographs Prototype 13 Combined. Keep hand edits outside this folder or add them to `looks13_2.py` and the build scripts.

`-Only` accepts look names, view names, or both. Example: `.\run_ground13_2.ps1 -Mode Capture -Only 03_ForestFloor`.

## Looks

All looks reuse the existing Prototype 03 sand and rock textures and the Prototype 06/07 floor textures. Combined tile scales stay at the Prototype 13 Combined values.

| Look | Map | Change |
| --- | --- | --- |
| `Combined` | `L_GroundLab` | Prototype 13 Combined scalars on `M_Ground13_2` |
| `Hybrid` | `L_GroundLab` | Combined seabed plus per-surface soil, turf, sand and edge settings |
| `Forest` | `L_GroundLab` | Combined with light turf detail only |
| `Refined` | `L_GroundLab` | Prototype 13.1 global Refined settings |
| Original rocks | `L_GroundLab` | Hybrid ground, original rocks and bubbles |
| Reduced rocks | `L_GroundLab_Rocks` | Hybrid ground; three mid-water rocks hidden |
| Reduced, no bubbles | `L_GroundLab_RocksNoBubble` | Reduced rocks plus `Bubbles_01_SubmergedA_002` hidden |

Review cameras: `01_BeachApproach`, `02_SoilPath`, `03_ForestFloor`, `04_BeachSand`, `05_ShallowSand`, `06_DeepSeabed`, `08_SailingReef`, `10_GrassSand`.

## Review

Open `/Game/IslandStyle/Prototype13_2/L_GroundLab` and press **Play**. The saved ground is `MI_Ground13_2_Combined`. The top-left panel switches four isolated looks at runtime and does not save those assignments.

| Button | Result |
| --- | --- |
| Combined — Prototype 13 | Restores Prototype 13 Combined scalars |
| Hybrid — selected surfaces | Applies the hybrid look |
| Forest — light turf detail | Applies the forest-only test |
| Refined — 13.1 global | Applies the 13.1 global Refined look |

The status line shows the active look. Play starts on Combined — Prototype 13. Rock comparisons live on the two extra maps.

The boat camera and normal sailing movement stay available. The panel does not jump to the review cameras. Comparison sheets remain in `Saved/IslandStyle/Prototype13_2/comparisons/`.
