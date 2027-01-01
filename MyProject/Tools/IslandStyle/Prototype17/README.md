# Island Style Prototype 17: 3D illustrated beach crab

Isolated visual prototype. Copies the Prototype 15 lab and uses the approved 3D crab based on the hostile beach-crab character sheet. Prototypes 15 and 16 stay in place for comparison.

The playable map is `/Game/IslandStyle/Prototype17/L_WildlifeLab`. Restart Unreal Editor before opening that map. Do not save Prototype 15 or Prototype 16 from this experiment.

Ordinary Play draws the animated stride crabs. The `CrabStride` plugin hides the static instanced crabs and follows LandWildlife with skeletal walkers. Idle and walk blend without restarting clips. Walk play rate follows movement speed. The displayed body catches up to LandWildlife Face without changing AI, terrain following or collision. Disable `CrabStride` to review the original static mesh.

```powershell
.\hash_protected17.ps1 -Stage before
.\run_life17.ps1 -Mode Export
.\run_life17.ps1 -Mode Build
.\run_life17.ps1 -Mode Inspect
.\run_life17.ps1 -Mode Diagnose
.\run_life17.ps1 -Mode ImportStride
.\run_life17.ps1 -Mode CaptureStatic
.\run_life17.ps1 -Mode CaptureStride
python .\make_stride_compare17.py
.\run_life17.ps1 -Mode PerfStatic
.\run_life17.ps1 -Mode PerfStride
.\run_life17.ps1 -Mode CapturePolish
python .\make_polish_compare17.py
.\run_life17.ps1 -Mode PerfPolish
.\run_life17.ps1 -Mode DiagnoseGround
.\run_life17.ps1 -Mode DiagnoseGroundRegions
.\run_life17.ps1 -Mode DiagnoseGroundFollow
python .\analyze_ground17.py
.\run_life17.ps1 -Mode BuildFoliage
.\run_life17.ps1 -Mode DiagnoseFoliage
.\run_life17.ps1 -Mode DiagnoseFoliageScan
.\run_life17.ps1 -Mode CaptureFoliage
$env:LIFE17_PHASE = 'after'
.\run_life17.ps1 -Mode CaptureFoliageRefine
$env:LIFE17_PHASE = 'before'
.\run_life17.ps1 -Mode DiagnoseGrassBury
.\run_life17.ps1 -Mode AdjustGrassBury
$env:LIFE17_PHASE = 'after'
.\run_life17.ps1 -Mode DiagnoseGrassBury
$env:LIFE17_PHASE = 'before'
.\run_life17.ps1 -Mode DiagnoseForestGrass
.\hash_protected17.ps1 -Stage after
```

The mesh is authored about 32 cm wide. Species size is 64 cm, so LandWildlife draws the crabs at about 64 cm. The approved vertices and paint stay in place. The stride path adds a simple rig, a looping sideways scuttle and a quiet idle. LandWildlife still moves the animals and keeps terrain following, collision and AI. Population is 9 crabs.

Static captures and static performance disable `CrabStride`. Production anti-aliasing stays on TSR. Temporary TAA, FXAA and AA-off captures exist only in the diagnostic pass.

The ground diagnostic records LandWildlife Z, baked GroundZ, live sand traces and CrabStride follower Z. LandWildlife `GroundZ` bilinearly interpolates the four neighbouring baked cell-centre heights. The 50 cm bake, walkability and AI stay in place. CrabStride still copies LandWildlife Z. See `MyProject/Saved/IslandStyle/Prototype17/GROUND_REPORT.md`.

Habitat bake traces ignore soft vegetation and sample the ground underneath, so ferns and bushes are not walking surfaces. Vegetation collision stays on. The isolated `CrabFoliage` plugin swaps Prototype 17 reaction materials at runtime and restores the originals when Play ends. Grass keeps the original 16 cm bend. Ground plants lean a few centimetres while a crab is moving. Ferns, bushes and hibiscus keep their silhouette and only shift outer leaves. See `MyProject/Saved/IslandStyle/Prototype17/FOLIAGE_REPORT.md`.

Grass origins that sat below the live landscape were seated on that sand height. Mesh pivots, scale, density, landscape and CrabFoliage stay in place. See `MyProject/Saved/IslandStyle/Prototype17/GRASS_BURY_REPORT.md`.

Forest grass uses that same seated scatter. Origins sit on the live landscape. Remaining forest tuft height comes from authored blade-base depth, instance scale and litter cover. See `MyProject/Saved/IslandStyle/Prototype17/FOREST_GRASS_REPORT.md`.
