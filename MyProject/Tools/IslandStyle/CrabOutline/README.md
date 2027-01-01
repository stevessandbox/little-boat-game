# Crab outline experiment

Isolated Custom Depth / Custom Stencil outline prototype on `/Game/IslandStyle/Prototype14_4/L_WildlifeLab`.

The `CrabOutline` plugin is disabled by default. Capture enables it at runtime. Mode `0` leaves Play unchanged. Nothing is promoted.

```powershell
.\hash_protected_outline.ps1 -Stage before
.\run_outline.ps1 -Mode Compile
.\run_outline.ps1 -Mode BuildMaterial
.\run_outline.ps1 -Mode Inspect
.\run_outline.ps1 -Mode Diagnose
.\run_outline.ps1 -Mode Capture
.\run_outline.ps1 -Mode Perf
python .\analyze_flicker.py
python .\make_motion_review.py
.\hash_protected_outline.ps1 -Stage after
```

Runtime CVars:

- `crab.Outline.Mode 0` off
- `crab.Outline.Mode 1` visible dark outlines
- `crab.Outline.Mode 2` visible dark outlines and white occluded outlines
- `crab.Outline.Thickness` default `1.5`
- `crab.Outline.DepthBias` default `8`
- `crab.Outline.StabilizeCustomDepth` default `1`

While outlines are active the plugin keeps Custom Depth unjittered so the thin outline stays aligned with TSR-resolved scene colour. Mode `0` restores the previous `r.CustomDepthTemporalAAJitter` value.

Do not save the 14.4 map from this experiment.
