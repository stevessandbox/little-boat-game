# WaterLab v08.2 — Residual Beach Movement Diagnostics

Date: 2026-12-26.

This is an investigation of remaining beach colour change and inland
movement on `/Game/WaterLab_v081SimpleBeach/L_WaterLab_v081SimpleBeach`.
It does not implement a fix, add a shoreline system, or change wave
parameters, shoreline materials or terrain geometry.

The preferred live water reference remains
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`.
v08 remains the comparison baseline. v08.1 remains the simplified
beach prototype under review.

## Confirmed source

The remaining moving patches and advancing waterline are the existing
Gerstner water surface covering and uncovering the gentle sand shelf.

`ALagoonSurface` publishes four packed waves. `M_Water` displaces the
100 m, 25 cm water grid in XYZ, including under land. Opaque terrain
clips fragments whose displaced water Z sits below the shelf. Single
Layer Water then colours the remaining optical path, so newly covered
sand reads as a pale turquoise or olive band. That band travels with
the intersection because the water itself has moved onto sand that
was dry a moment earlier.

On the y = -28 m beach transect, with `WaveVariation = 0.55`, the
inverse-mapped waterline moves from x ≈ -5.55 m at t = 0.25 s to
x ≈ -1.11 m at t = 2.50 s. That is 4.44 m of run-up on a slope of
about 0.09. Rest shore is x ≈ -3.86 m. At x = -2.0 m the terrain is
+16.7 cm: dry at t = 0.00 s (depth -2.3 cm) and covered at t = 2.50 s
(depth +3.2 cm).

Actual water geometry does move over previously dry terrain.
The effect is coverage plus shallow-water shading. Dry sand inland of
the current coverage edge stays the same colour.

v08.1 already removed the custom sand wash. Live inspection found no
`M_ContactSand`, no `BeachSwash` actor, no `ShallowWash` actor, and no
sand wetness field. Those systems are not producing the remaining
motion.

## Protection

v07Terrain, v08LivingCoast and v08.1SimpleBeach were hashed before
diagnostics and rechecked afterwards. All three folders still match
the baselines in
`Saved/WaterLab_v082BeachDiagnostics/v07_hashes_before.txt`,
`v08_hashes_before.txt` and `v081_hashes_before.txt`.

Diagnostic captures loaded the v08.1 map, published packed waves in
memory, and wrote only under `Saved/WaterLab_v082BeachDiagnostics/`.
The map was never saved. Isolation used reversible runtime controls:
freeze, amplitude scale 0, horizontal ratio 0, ripple strengths 0,
`ShallowLight` 0, `SurfaceSeconds` held at 0, and water visibility off.
Each control was restored after its sequence.

## Pre-work review

Read:

- `docs/ENGINEERING_NOTES.md`
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md`
- `MyProject/Tools/WaterLab/README.md`
- `docs/WATER_EXPERIMENT_HISTORY.md`
- `docs/WATERLAB_V08_LIVING_COAST.md`
- `docs/WATERLAB_V081_SIMPLE_BEACH.md`

Then inspected the live v08.1 map, materials, meshes and plugin
runtime.

### Documentation and code discrepancies

These were recorded before the isolation tests:

- `docs/ENGINEERING_NOTES.md` still lists retired maps
  `WaterLab_v08Beach` and `WaterLab_v09Swash` in the historical
  ownership record. Those packages are not in the working tree.
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still points at
  `/Game/WaterLab_v08Beach/L_WaterLab_v08Beach` and
  `/Game/WaterLab_v09Swash/L_WaterLab_v09Swash`.
- `docs/WATERLAB_V08_LIVING_COAST.md` correctly records that v08
  never implemented persistent wetness or timed drying. Wetness on
  v08 follows the current `DepthNow` field only.
- `docs/WATERLAB_V081_SIMPLE_BEACH.md` correctly records that the
  sand wash was removed and that the waterline is the Gerstner /
  terrain intersection. It also says v08.1 sand stays dry above the
  current waterline and that coverage changes only where the
  displaced surface crosses the shelf. That remains true of the
  terrain material. The same notes understate how far that
  intersection travels on the 0.09 beach, and they treat the pale
  shallow band as ordinary water colour. In motion, that band reads
  as beach colour changing and moving inland.
- `MyProject/Tools/WaterLab/README.md` still describes v07Terrain
  contact scalars as the operational shoreline controls. On v08.1,
  `Shore Material` is unset and the sand uses `M_Coast`.
- Commandlet inspect of `MI_Lagoon` before wave publish reports
  packed `Swell` / `WaveShape` as zero. That is a capture-path
  limitation: commandlets skip lagoon OnConstruction. Play and the
  diagnostic publisher fill those vectors.

Implemented on live v08.1, confirmed from the map, assets and source:

- Isolated folder `Content/WaterLab_v081SimpleBeach/` with
  `L_WaterLab_v081SimpleBeach`, `M_Water`, `MI_Lagoon`, `M_Coast`,
  `M_ContactRock`, `MI_ContactRock`, `SM_Shelf`, `SM_Rock`,
  `SM_Boat`, `SM_WaterGrid_25` and `SM_WaterGrid_50`.
- One analytical Gerstner lagoon, `WaveVariation = 0.55`,
  horizontal ratio 1.30, amplitude scale 1.0, mesh `SM_WaterGrid_25`.
- Sand shelf material `M_Coast`: VertexColor base colour and
  roughness constant 0.83.
- Rock contact on `MI_ContactRock`, published by `ALivingShore`.
  `ShoreMaterial` is unset.
- Actors: sand shelf, six rocks, lagoon, lights, review cameras,
  floating boat, LivingShore. No BeachSwash. No ShallowWash.

Present in the plugin, unused by this map:

- `ABeachSwash`, `AShallowWash`, wash connect / wash run helpers.
- Sand contact graph used by v07 and v08, including `DepthNow`,
  wash, wetness and leading-edge terms.

## Trace of remaining animated sources

### Water surface

`build_blue.water_graph` writes Gerstner XYZ world-position offset
from `build_lagoon.DISPLACEMENT`. Horizontal displacement uses
`WaveShape.x`, live value 1.30. The water mesh is an axis-aligned
100 m patch (`coast.water_grid`) drawn across land as well as water.
The visible shoreline is the depth-tested intersection of that
displaced mesh with the shelf, softened by Single Layer Water.

`terrain_lab.height` gives the southern beach slope
`0.090 * (x - shore)`. The same wave height therefore travels
several metres inland.

Live `M_Water` expressions, dumped from the parent material:

- packed waves `Swell`, `Secondary`, `CrossWave`, `Chop`, `WaveShape`
- custom `Lagoon XYZ offset (cm)` into world-position offset
- custom slope, elevation and convergence
- `SurfaceSeconds`, ripple strengths and speed
- custom filtered ripples, shallow transmitted light, crest masks
- Single Layer Water BSDF with `WaterExtinction` and `PhaseG`
- `CrestFoamIntensity` live value 0.0

### Water material

Time-dependent water inputs that remain live:

- Gerstner displacement, driven by packed waves and simulation time
- `SurfaceSeconds` driving ripples and `ShallowLight`
- Single Layer Water depth colour from the optical path to terrain

`ShallowLight` default on `MI_Lagoon` is 0.14. RippleStrength is
0.055. FineRippleStrength is 0.62. These animate the water surface
and the caustic pattern. Isolation shows they do not create the
inland-moving sand boundary.

The leading shallow film is only a few RGB levels from dry sand.
A 25-pixel band just seaward of the coverage edge differs from
water-hidden sand by a median of about 7 to 8 levels. Deeper water
in the same frames differs by about 20 to 28 levels. That is why
the beach can appear to change colour: very shallow water still
shows the sand, with a pale turquoise or olive cast.

### Terrain material

Live `M_Coast` contains only VertexColor and a roughness constant.
It has no world-position water sample, no `DepthNow`, no contact
amount, no time node and no wetness. Water-hidden BeachOverhead
sand is uniform. Per-row inland of the coverage edge, normal frames
match water-hidden sand to a maximum of 5 RGB levels.

The boat proxy also uses `M_Coast`. Rocks use `MI_ContactRock`.

### Runtime systems

`ALagoonSurface` owns the wave clock and publishes packed waves,
`WaveShape` and `SurfaceSeconds` to the water MID.
`ALivingShore` on v08.1 binds only rock materials and copies the
same published state. Capture publishes those waves because the
commandlet skips OnConstruction.

Rock contact remains animated: `ContactAmount = 1`,
`WashReachCm = 16`, `Irregularity = 0.58`. Water-hidden overhead
frames still change on the beach-west rock highlight
(2309 pixels, 0.25 percent). That is the kept rock collar, not sand
wash. BeachClose water-hidden t = 0.00 versus t = 2.50 differs by
one pixel.

## Isolation tests

All tests used the same BeachClose and BeachOverhead cameras,
lighting and exposure. Times were 0.00, 0.50, 1.00, 1.50, 2.00 and
2.50 s unless noted. One variable changed per test.

Captures:
`Saved/WaterLab_v082BeachDiagnostics/`

| Test | Folder | Variable changed | Overhead t=0 vs t=2.50 changed pixels |
| --- | --- | --- | --- |
| 1. Normal v08.1 | `01_normal` | none | 21.25% |
| 2. Frozen wave time | `02_frozen` | simulation time held at 1.00 s; three recaptures | 0% |
| 3. Displacement off | `03_displacement_off` | amplitude scale 0 | 1.60% |
| 4a. Horizontal off | `04_horizontal_off` | horizontal ratio 0 | 21.79% |
| 4b. Ripples off | `05_ripples_off` | RippleStrength and FineRippleStrength 0 | 21.25% |
| 4c. ShallowLight off | `06_shallow_light_off` | ShallowLight 0 | 20.33% |
| 4d. SurfaceSeconds frozen | `07_surface_seconds_frozen` | SurfaceSeconds held at 0 while wave time advanced | 20.02% |
| 5. Water hidden | `08_water_hidden` | water mesh hidden; terrain and rocks remain | BeachClose ~0%; overhead 0.25% on the rock |

Pixel diffs: `Saved/WaterLab_v082BeachDiagnostics/pixel_diffs.json`.

### 1. Normal v08.1

BeachClose sequence, `01_normal/BeachClose_t*_normal.png` and
`debug/beachclose_sequence.png`:

- t = 0.00: sand fills most of the frame; a thin water strip sits
  at the bottom.
- t = 0.50 to t = 1.50: water and the pale shallow band advance up
  the sand.
- t = 1.50: this camera’s water coverage peaks, about 38 percent of
  the frame versus water-hidden sand.
- t = 2.00 and t = 2.50: coverage remains well inland of t = 0.00,
  then starts to recede in this view.

BeachOverhead t = 0.00 versus t = 2.50 shows the water and the pale
band further inland, and the west beach rock more surrounded.
The colour-difference coverage edge on that camera moves by about
180 pixels between its most seaward and most inland samples in
this set. Alongshore phase is not uniform: in BeachOverhead and
BeachClose the most inland coverage in 0.00 to 2.50 s is near
t = 1.50 to 2.00 s, while the y = -28 m analytical transect is
furthest inland at t = 2.50 s.

### 2. Frozen wave time

Three recaptures at t = 1.00 s are pixel-identical, close and
overhead. Remaining motion is time-driven.

### 3. Water displacement disabled

Amplitude scale 0 flattens the Gerstner offset. BeachOverhead
t = 0.00 and t = 2.50 keep the same waterline. Coverage-edge
travel falls to 2.5 pixels. The remaining 1.6 percent overhead
change is caustic and shading motion on the water, because
`SurfaceSeconds` still advanced. BeachClose water fraction stays
near 0.301 at every sampled time.

This is the isolation that stops inland travel.

### 4. Animated material inputs disabled individually

Horizontal ratio 0: waterline travel remains, span about 183
overhead pixels. Analytical span without horizontal displacement
is about 4.58 m, similar to the 4.44 m live span. Horizontal
motion is a small contributor, on the order of 0.1 to 0.3 m at
this transect, not the multi-metre run-up.

Ripples off: coverage-edge travel matches the normal sequence.
Surface normals change; the inland boundary does not stop.

`ShallowLight` off: caustics disappear, the shallow band is
plainer, and the waterline still advances. Overhead travel remains
about 177 pixels.

`SurfaceSeconds` frozen at 0 while packed wave time advanced:
ripples and transmitted-light animation stop, and the waterline
still advances. Overhead travel remains about 179 pixels.

### 5. Terrain material animation

`M_Coast` has no animated input to disable. The equivalent test
hid the water and recaptured t = 0.00 and t = 2.50. Sand stayed
uniform. BeachClose frames matched. Overhead residual change was
the rock highlight. Terrain material animation is absent.

## Visual investigation

Close-beach sequence:
`Saved/WaterLab_v082BeachDiagnostics/debug/beachclose_sequence.png`

The apparent moving boundary corresponds to the displaced
waterline and the shallow Single Layer Water band attached to it.
It is not a terrain-material transition. It is not an independent
wash, foam sheet or wet-sand actor.

Water-hidden sand:
`08_water_hidden/BeachOverhead_t0.00_nowater.png`
`08_water_hidden/BeachClose_t0.00_nowater.png`

Normal minus water-hidden:
the coverage mask follows the visible water. Inland of that mask,
sand matches the dry capture.

Displacement-off pair:
`debug/isolation_overhead_pairs.png`
shows a static rest waterline while caustics still move on the
water.

Height debug, y = -28 m transect:
`Saved/WaterLab_v082BeachDiagnostics/debug/beach_height_transect.png`

Tan is terrain elevation. Cyan is inverse-mapped water height at
t = 0.00 s. Green is t = 2.50 s. Grey is rest z = 0. Where water
sits above terrain, the shelf is covered. The crossing moves
inland as the wave rises.

Scene depth, BeachOverhead t = 0.00 and t = 2.50:
`09_depth/*.hdr`, previewed in `debug/BeachOverhead_t*_depth.png`
and `debug/BeachOverhead_depth_delta.png`.

Overhead depth values sit near 1504 to 1632, consistent with the
camera height of 16 m. Median depth change is 0. Maximum change is
40. The delta image is quiet on the inland sand and active on the
water and near the moving intersection. SceneCapture depth is a
relative debug view, not a calibrated `WaterZ - TerrainZ` field.

Diff images:

- `diff/normal_overhead_t0_vs_t250.png`: broad inland band plus
  caustic change on the water
- `diff/flat_overhead_t0_vs_t250.png`: change confined to the water
- `diff/nowater_overhead_t0_vs_t250.png`: rock highlight only

## Geometry versus appearance

Confirmed:

- Water geometry moves over dry terrain on this beach.
- The visible colour change is Single Layer Water shading of sand
  that the water currently covers.
- Dry sand inland of the current coverage edge does not animate.
- The pale leading film is close in colour to dry sand, so the
  high-contrast colour edge can sit slightly seaward of the
  faintest coverage.

The remaining motion is therefore both geometric and visual.
The geometry is the displaced water/terrain intersection. The
visual part is shallow-water colour and transparency on that
covered sand. Terrain shading is not a separate moving system.

## Relevant names

Runtime:

- `ALagoonSurface::Publish` / `ApplyPublishedParameters`
- `ALivingShore::Publish` on rocks only
- packed `Swell`, `Secondary`, `CrossWave`, `Chop`, `WaveShape`
- `SurfaceSeconds`, `WaveVariation`, `HorizontalRatio`,
  `AmplitudeScale`

Water material `M_Water` / `MI_Lagoon`:

- custom `Lagoon XYZ offset (cm)`
- `RippleStrength`, `FineRippleStrength`, `RippleSpeed`
- `ShallowLight` / `Shallow transmitted light`
- Single Layer Water BSDF, `WaterExtinction`, `BaseWaterColour`
- `CrestFoamIntensity` currently 0

Terrain:

- `M_Coast` VertexColor and roughness 0.83
- `SM_Shelf`
- `SM_WaterGrid_25`

Kept rock contact, independent of the sand:

- `M_ContactRock` / `MI_ContactRock`
- `ContactAmount`, `WashReachCm`, `Irregularity`

## Recommended simplest solution

Keep the v08.1 arrangement: let the Gerstner surface meet the
shelf, and leave the sand material static.

The remaining movement is the water covering a gentle beach.
A second shoreline system would hide that coverage rather than
explain it.

If later review wants less inland travel, that is a wave-height
or beach-slope question. If later review wants a quieter shallow
band, that is a water-colour or extinction question. Neither
change was made here.

## Remaining uncertainties

- The analytical inverse waterline is the continuous intersection.
  The rendered edge is the tessellated 25 cm mesh after depth
  clipping. Those can differ by a fraction of a metre.
- Colour-difference coverage edges depend on threshold because the
  leading film is close to dry-sand colour. Geometry travel is
  taken from the inverse solve; image travel is supporting
  evidence.
- SceneCapture remains darker than interactive Play. Judge colour
  in Play as well as in these PNGs.
- The exact centimetre width of Single Layer Water transparency
  beyond `DepthNow = 0` was not measured as an independent fade
  distance.
- Depth HDR confirms that inland sand depth is stable and that
  water-side depth changes. It is not a world-space overlay of
  water height on terrain.
- Alongshore phase varies. BeachClose and BeachOverhead peak
  earlier in 0.00 to 2.50 s than the y = -28 m transect.
- Rock contact still pulses. That motion is confined to the rocks.

## Diagnostic files

Tools, maps unsaved:

- `MyProject/Tools/WaterLab/diag_simple_beach.py`
- `MyProject/Tools/WaterLab/run_beach_diagnostics.ps1`
- `MyProject/Tools/WaterLab/inspect_water_material.py`

Outputs:
`MyProject/Saved/WaterLab_v082BeachDiagnostics/`

- `inspect.json`
- `material_expressions.json`
- `offline_waterline.json`
- `pixel_diffs.json`
- isolation folders `01_normal` through `09_depth`
- `debug/beach_height_transect.png`
- `debug/beachclose_sequence.png`
- `debug/isolation_overhead_pairs.png`

Stop for review. Do not add another shoreline system from this
investigation. Do not change v07Terrain, v08LivingCoast or
v08.1SimpleBeach until that review decides how the remaining
Gerstner run-up should be treated.
