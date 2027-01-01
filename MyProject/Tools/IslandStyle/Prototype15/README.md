# Island Style Prototype 15: Direction C beach crabs

Isolated visual prototype. Copies the Prototype 14.4 lab and replaces only the crab mesh, materials, size and population. Prototype 14.4 stays in place for comparison.

The playable map is `/Game/IslandStyle/Prototype15/L_WildlifeLab`. Restart Unreal Editor before opening that map. Do not save Prototype 14.4 from this experiment.

```powershell
.\hash_protected15.ps1 -Stage before
.\run_life15.ps1 -Mode Export
.\run_life15.ps1 -Mode CaptureOld
.\run_life15.ps1 -Mode Build
.\run_life15.ps1 -Mode CaptureNew
.\run_life15.ps1 -Mode PerfOld
.\run_life15.ps1 -Mode PerfNew
python .\make_compare15.py
.\hash_protected15.ps1 -Stage after
```

The mesh is still authored 32 cm wide. Species size is 64 cm, so LandWildlife draws the crabs at twice the 14.4 scale. Population is 9 crabs. AI, shelter and footprints are unchanged. The outline experiment is not enabled.
