# Island Style Prototype 17: 3D illustrated beach crab

Isolated visual prototype. Copies the Prototype 15 lab and replaces the crab with a static 3D model based on the hostile beach-crab character sheet. Prototypes 15 and 16 stay in place for comparison.

The playable map is `/Game/IslandStyle/Prototype17/L_WildlifeLab`. Restart Unreal Editor before opening that map. Do not save Prototype 15 or Prototype 16 from this experiment.

```powershell
.\hash_protected17.ps1 -Stage before
.\run_life17.ps1 -Mode Export
.\run_life17.ps1 -Mode Build
.\run_life17.ps1 -Mode Capture15
.\run_life17.ps1 -Mode Capture16
.\run_life17.ps1 -Mode Capture17
.\run_life17.ps1 -Mode Perf15
.\run_life17.ps1 -Mode Perf16
.\run_life17.ps1 -Mode Perf17
python .\make_compare17.py
.\hash_protected17.ps1 -Stage after
```

The mesh is authored about 32 cm wide. Species size is 64 cm, so LandWildlife draws the crabs at about 64 cm. The model is static: no rig or animation clips. LandWildlife still moves the instances and keeps the existing walk material contract. Population is 9 crabs.
