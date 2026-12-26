# Tern wooden rowboat · UE 5.9

Open **Content → BoatFactory → Tern → L_FloatTest** and press **Play**
to watch the drop. For reuse, drag **BP_Rowboat** into a level at scale
1. The mesh alone has no oars or buoyancy. Native Water is required by
the Blueprint; Python and Geometry Script are only needed for authoring.
No WaterLab map or material is required.

## Change the proportions

From the repository root in PowerShell:

```powershell
$tool = '.\MyProject\Tools\BoatFactory\run_rowboat.ps1'
& $tool -Mode Inspect
```

Inspect opens the hull in a separate editor and shows a transient bake
dialog. Its inputs are a **new** preset name and nominal centimetres:
length 400 (340–460), beam 164 (145–185), depth 68 (60–80). Reference
assets show the source assembly. **Cancel** leaves it unchanged. **OK**
bakes the new preset, not a live preview or an edit to the original.
The rail, stem and fittings extend beyond the nominal hull dimensions.

Equivalent non-interactive workflow, using a fresh folder name:

```powershell
& $tool -Mode Build -Name MyDinghy -Length 385 -Beam 158 -Depth 66
& $tool -Mode Tank -Name MyDinghy
& $tool -Mode Review -Name MyDinghy
& $tool -Mode Simulate -Name MyDinghy
```

`Build` refuses populated folders. `Tank` is optional and refuses an
existing level. Use `-Editor` to override the UE 5.9 executable path.
The launcher enables the necessary editor plugins for that process.
Close any other editor tabs holding those packages before regenerating.
The scripts create blank worlds and run simulation; use the launcher,
not the Python console in a working level.

`Refresh` is a developer operation: it **overwrites both meshes,
collision and Blueprint body defaults** for a matching `TernRecipe`.
Supply the same name and dimensions as the original bake. It does not
regenerate the material, attachment transforms or pontoon layout.
Use a new `Build` for changes to those or to proportions. Saves are
per package, not transactional.

## Asset boundaries

- `rowboat.py` defines the section curves, closed plank lofts, fitted
  benches, floor, rails, fittings, oar, collision envelope and mounting
  points. +X is bow, +Y starboard, Z=0 nominal waterline.
- `build_rowboat.py` converts facets to transient Dynamic Meshes, then
  uses Geometry Script to save conventional Static Meshes. `SM_Rowboat`
  combines fixed parts (10,404 source triangles). Both independent
  non-colliding oar components use `SM_Oar` (412 triangles) pivoted at
  the locks. `M_PaintedTimber` uses vertex colour and a roughness
  parameter; the UVs are for tangents, not a texture atlas.
- `BP_Rowboat` is a StaticMeshActor with a movable, physics-simulating
  hull root and native `UBuoyancyComponent`. Baking keeps geometry out
  of runtime code and Construction Scripts. The simplified convex hull
  is for external contacts; it spans the open cockpit. Boarding would
  need separate collision for the sides and floor.
- `review_rowboat.py` sets up the transient studio, asset inspection,
  and the isolated lake. `Review` reloads the assembly, checks six
  simple-collision hits plus an outboard miss, and writes three views
  to `MyProject/Saved/BoatFactory/<Name>/`. `Simulate` writes `float.csv`
  there. `python -B MyProject/Tools/BoatFactory/test_rowboat.py` checks
  triangle areas and paired edges per solid at the default and eight
  dimension corners. It does not detect intersections between solids.

## Buoyancy limits

The isolated lake uses the engine's Water Body and waves. A submerged
cube with a Water Terrain component supplies depth to Water Info. The drop
starts 250 cm above the surface, clear of the overlap volume. A player
start keeps the default pawn out of its path. The initial trial
capsized. Tern now uses a 110 kg override, −22 cm centre-of-mass offset
in Z, linear/angular damping 2.4/4.5 and eight radius-34 cm pontoons.
The 16-second check verifies mass and entry, then requires water
overlap and immersion in over 95% of samples after second six. Pitch
and roll must stay within 30° and the origin within 1 m of lake level
throughout that interval.

This checks unloaded flotation, not seaworthiness. Other dimensions
are geometry-tested only. Mass, damping and pontoon radii are fixed;
retest each preset. Larger vessels need new sections, layout and
attachment rules, appropriate collision, load-dependent trim and
separate parts where animation or damage requires them. No rowing,
steering, wakes, weapons, sails or crew logic is included.
