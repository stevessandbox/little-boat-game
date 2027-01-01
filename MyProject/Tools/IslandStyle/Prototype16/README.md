# Island Style Prototype 16: pose-sprite beach crabs

Isolated visual prototype. Copies the Prototype 15 lab and draws complete pose sprites from the hostile beach-crab character sheet. Prototype 15 stays in place for comparison.

The playable map is `/Game/IslandStyle/Prototype16/L_WildlifeLab`. Enable the `CrabCutout` plugin, then restart Unreal Editor before opening that map. Do not save Prototype 14.4 or Prototype 15 from this experiment.

```powershell
.\hash_protected16.ps1 -Stage before
.\run_life16.ps1 -Mode Art
.\run_life16.ps1 -Mode Compile
.\run_life16.ps1 -Mode CaptureOld
.\run_life16.ps1 -Mode Build
.\run_life16.ps1 -Mode CaptureNew
.\run_life16.ps1 -Mode PerfOld
.\run_life16.ps1 -Mode PerfNew
python .\make_compare16.py
.\hash_protected16.ps1 -Stage after
```

`Art` extracts idle, scuttle A, alert, threat and retreat from the concept sheet, then builds scuttle B from scuttle A. LandWildlife still simulates nine 64 cm crabs. The 3D crab instances stay in the lab for collision, footprints and AI, and are hidden at runtime. Each crab is one complete sprite that switches pose. Outlines are not enabled.
