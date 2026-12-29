# Archipelago Prototype 01

Isolated environment prototype. Open
**Content → Archipelago → Prototype01 → L_Archipelago_01**.

The generator writes only `/Game/Archipelago/Prototype01/`. It refuses a
populated destination and does not save protected maps.

```powershell
$tool = '.\MyProject\Tools\Archipelago\run_archipelago.ps1'
& $tool -Mode Build
& $tool -Mode Capture
& $tool -Mode Play
```

Capture runs in `-game` and writes HighResShot frames. SceneCapture2D
does not draw this landscape reliably, so it is not used for review.

Build needs a closed editor. Native Water, stock ocean materials and
stock ocean waves stay assigned. Landscape brushes are off so the
authored underwater shelf is preserved. The ocean spline is a tiny
off-map Water Info hole; island shores come from landscape clipping.

Findings are in `MyProject/Saved/Archipelago/Prototype01/REPORT.md`.
The prototype is isolated and has not been promoted.
