# Island Style Prototype 13.1: Combined ground refinement and foreground rock review

Builds `/Game/IslandStyle/Prototype13_1/L_GroundLab` from a copy of Prototype 13. The saved map uses isolated Combined ground, NearBalanced water and Organic coral. Capture scripts and the Play panel change ground scalars at runtime and do not save those assignments.

Output goes to `Saved/IslandStyle/Prototype13_1/`. Prototype 13, original `M_Ground07`, `MI_Ground07_Island`, Prototype 03 sand, Prototype 06/07 floor textures, production water, coral, fish, Tern, Prototypes 12.3 and 12.4, and B_Rot30 stay untouched.

This prototype refines the Prototype 13 Combined look. It does not choose a production winner.

## Commands

```powershell
.\run_ground13_1.ps1 -Mode Inspect
.\run_ground13_1.ps1 -Mode Build
.\run_ground13_1.ps1 -Mode CaptureCombined
.\run_ground13_1.ps1 -Mode Capture
.\run_ground13_1.ps1 -Mode CaptureRocks
.\run_ground13_1.ps1 -Mode Perf
.\run_ground13_1.ps1 -Mode ReviewVerify
python -B make_review13_1.py
.\hash_protected13_1.ps1 -Stage after
```

`Build` regenerates every Prototype 13.1 asset, then installs the review panel. `ReviewBuild` adds or rebuilds only the panel on the existing lab map. `CaptureCombined` photographs Prototype 13 Combined. `CaptureRocks` photographs the restrained rock map. Keep hand edits outside this folder or add them to `looks13_1.py` and the build scripts.

`-Only` accepts look names, view names, or both. Example: `.\run_ground13_1.ps1 -Mode Capture -Only 03_ForestFloor`.

## Looks

All looks reuse the existing Prototype 03 sand and rock textures and the Prototype 06/07 floor textures. Combined tile scales stay at the Prototype 13 Combined values.

| Look | Map | Change |
| --- | --- | --- |
| `Combined` | `L_GroundLab` | Prototype 13 Combined scalars on `M_Ground13_1` |
| `Detail` | `L_GroundLab` | Recovered grain only |
| `Edge` | `L_GroundLab` | Irregular blend edges only |
| `Refined` | `L_GroundLab` | Combined plus grain, sharper dual-sample swap and edge breakup |
| `RestrainedRocks` | `L_GroundLab_Rocks` | Refined ground; three mid-water rocks hidden |

Review cameras: `01_BeachApproach`, `02_SoilPath`, `03_ForestFloor`, `04_BeachSand`, `05_ShallowSand`, `06_DeepSeabed`, `08_SailingReef`, `10_GrassSand`.

## Review

Open `/Game/IslandStyle/Prototype13_1/L_GroundLab` and press **Play**. The saved ground is `MI_Ground13_1_Combined`. The top-left panel switches four isolated looks at runtime and does not save those assignments.

| Button | Result |
| --- | --- |
| Combined — Prototype 13 | Restores Prototype 13 Combined scalars |
| Detail — recover grain | Applies the grain-only look |
| Edge — irregular blends | Applies the edge-only look |
| Refined — Combined detail | Applies the refined Combined look |

The status line shows the active look. Play starts on Combined. The restrained rock arrangement lives on `/Game/IslandStyle/Prototype13_1/L_GroundLab_Rocks`.

The boat camera and normal sailing movement stay available. The panel does not jump to the review cameras. Comparison sheets remain in `Saved/IslandStyle/Prototype13_1/comparisons/`.
