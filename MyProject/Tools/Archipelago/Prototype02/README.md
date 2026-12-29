# Archipelago Prototype 02

Isolated visual iteration. Open
**Content → Archipelago → Prototype02 → L_Archipelago_02**.

Prototype 01 stays in `/Game/Archipelago/Prototype01/`. This generator
writes only `/Game/Archipelago/Prototype02/`.

```powershell
$tool = '.\MyProject\Tools\Archipelago\Prototype02\run_archipelago_02.ps1'
& $tool -Mode Build
& $tool -Mode Capture
& $tool -Mode Compare
& $tool -Mode Play
```

Build needs a closed editor. Native Water, Gerstner ocean waves, queries
and buoyancy stay in place. Landscape brushes are off. Ocean colour uses
duplicated Prototype 02 material instances; stock Water plugin materials
are not modified.

Findings are in `MyProject/Saved/Archipelago/Prototype02/REPORT.md`.
The prototype is isolated and has not been promoted.
