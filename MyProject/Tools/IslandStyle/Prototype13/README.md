# Island Style Prototype 13: ground and shore coherence

Builds `/Game/IslandStyle/Prototype13/L_GroundLab` from a copy of Prototype 12.4. The saved map uses isolated Ground07-equivalent Control, NearBalanced water and Organic coral. Capture scripts and the Play panel change ground scalars at runtime and do not save those assignments.

Output goes to `Saved/IslandStyle/Prototype13/`. Original `M_Ground07`, `MI_Ground07_Island`, Prototype 03 sand, Prototype 06/07 floor textures, production water, coral, fish, Tern, Prototypes 12.3 and 12.4, and B_Rot30 stay untouched.

This prototype investigates repeating ground and seabed tiling. It does not choose a production winner.

## Commands

```powershell
.\run_ground13.ps1 -Mode Inspect
.\run_ground13.ps1 -Mode Build
.\run_ground13.ps1 -Mode CaptureOriginal
.\run_ground13.ps1 -Mode Capture
.\run_ground13.ps1 -Mode MultiPrep
.\run_ground13.ps1 -Mode CaptureMulti
.\run_ground13.ps1 -Mode Perf
.\run_ground13.ps1 -Mode ReviewVerify
python -B make_review13.py
.\hash_protected13.ps1 -Stage after
```

`Build` regenerates every Prototype 13 asset, then installs the review panel. `ReviewBuild` adds or rebuilds only the panel on the existing lab map. `CaptureOriginal` photographs Prototype 12.4 with `MI_Ground07_Island`. Keep hand edits outside this folder or add them to `looks13.py` and the build scripts.

`-Only` accepts look names, view names, or both. Example: `.\run_ground13.ps1 -Mode Capture -Only 05_ShallowSand`.

## Looks

All looks reuse the existing Prototype 03 sand and rock textures and the Prototype 06/07 floor textures. No production texture was rewritten.

| Look | Map | Change |
| --- | --- | --- |
| `Original` | Prototype 12.4 | Saved `MI_Ground07_Island` |
| `Control` | `L_GroundLab` | Isolated Ground07 tiling on `M_Ground13` |
| `Scale` | `L_GroundLab` | Larger floor, sand and rock tiles |
| `Macro` | `L_GroundLab` | Broader world-space colour only |
| `Warp` | `L_GroundLab` | Low-frequency UV warp only |
| `Combined` | `L_GroundLab` | Scale, warp, macro colour, softer edges, seabed sediment |
| `Multi` | `L_GroundLab_Multi` | Combined-like settings plus a third rotated floor/sand sample |

Review cameras: `01_BeachApproach`, `02_SoilPath`, `03_ForestFloor`, `04_BeachSand`, `05_ShallowSand`, `06_DeepSeabed`, `07_LagoonEdge`, `08_SailingReef`, `09_NearRocks`.

## Review

Open `/Game/IslandStyle/Prototype13/L_GroundLab` and press **Play**. The saved ground is `MI_Ground13_Control`. The top-left panel switches four isolated looks at runtime and does not save those assignments.

| Button | Result |
| --- | --- |
| Control — Ground07 | Restores Ground07 tiling |
| Scale — larger tiles | Applies the larger-tile look |
| Warp — broken stamps | Applies the UV-warp look |
| Combined — shore look | Applies the combined shore look |

The status line shows the active look. Play starts on Control — Ground07. Macro and Multi stay capture-only. Multi lives on `/Game/IslandStyle/Prototype13/L_GroundLab_Multi`.

The boat camera and normal sailing movement stay available. The panel does not jump to the review cameras. Comparison sheets remain in `Saved/IslandStyle/Prototype13/comparisons/`.
