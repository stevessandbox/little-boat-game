# Island Style Prototype 01

Isolated island art-style study. Open
**Content → IslandStyle → Prototype01 → L_IslandStyle_01**.

This generator writes only `/Game/IslandStyle/Prototype01/`.
Archipelago Prototype 01 and Prototype 02 stay unchanged.

```powershell
$tool = '.\MyProject\Tools\IslandStyle\Prototype01\run_island_style_01.ps1'
& $tool -Mode Build
& $tool -Mode Capture
& $tool -Mode Compare
& $tool -Mode Play
```

Build needs a closed editor. Native Water, Gerstner ocean waves, queries
and buoyancy stay in place. Landscape brushes are off. Ocean colour uses
duplicated Island Style material instances; stock Water plugin materials
are not modified.

Findings are in `MyProject/Saved/IslandStyle/Prototype01/REPORT.md`.
The prototype is isolated and has not been promoted.
