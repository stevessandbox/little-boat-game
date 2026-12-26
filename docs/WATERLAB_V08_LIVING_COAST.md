# WaterLab v08 — Living Coastline Refinement

Date: 2026-12-26.

This is an isolated visual refinement of
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`. The preferred live
water reference remains v07Terrain. v08 is a review prototype, not a
replacement.

Open `/Game/WaterLab_v08LivingCoast/L_WaterLab_v08LivingCoast`.
The original v07Terrain map and its 13 packages were not regenerated
or restyled. SHA-256 hashes after capture, Play and documentation
match the pre-work baseline in
`Saved/WaterLab_v08LivingCoast/v07_hashes_before.txt`.

## Pre-work findings

Documentation and the live project did not fully agree. The live
Content folder after the 2026-12-26 cleanup contains
`WaterLab_v07Terrain` and, after this work, `WaterLab_v08LivingCoast`.
`docs/ENGINEERING_NOTES.md` still lists retired maps such as
`WaterLab_v08Beach` and `WaterLab_v09Swash` in the ownership record.
`docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still points at
`/Game/WaterLab_v08Beach/L_WaterLab_v08Beach`. Those packages are
not in the working tree. The cleanup inventory is
[WaterLab cleanup manifest](WATERLAB_CLEANUP_MANIFEST.md).

Implemented on v07Terrain, confirmed from the live map, generator
and plugin source:

- One analytical Gerstner lagoon, four waves, Single Layer Water.
- Terrain-contact shading on dedicated sand and rock materials.
- Inverse Gerstner sampling at terrain and rock pixels.
- Inlet and lake continuity by clipping one water mesh, not by a
  second water body.
- Boat queries through `SampleWaterSurface` on the published packed
  waves.

Documented but not implemented on v07Terrain: wave attenuation,
refraction, obstacle deflection, inlet constriction, lake shelter,
and a persistent wetness or drying buffer.

## Isolation

v08 owns its own map and assets under
`/Game/WaterLab_v08LivingCoast/`:

- `L_WaterLab_v08LivingCoast`
- `M_Water`, `MI_Lagoon`
- `M_ContactSand`, `MI_ContactSand`
- `M_ContactRock`, `MI_ContactRock`
- `M_Coast`, `SM_Shelf`, `SM_Rock`, `SM_Boat`
- `SM_WaterGrid_25`, `SM_WaterGrid_50`

Shared plugin code changed only where v07 behaviour stays the same
at the default:

- `ALagoonSurface::WaveVariation` defaults to 0, which keeps the
  published v07 profile.
- `ALivingShore` starts `TerrainRun` on both v07Terrain and
  v08LivingCoast when `TerrainRun=` is present.
- Anonymous namespaces in `BeachSwash.cpp` and `WashConnect.cpp`
  were given unique names so the plugin unity build could compile.
  Those files are unused by the v07 and v08 maps.

No new plugin was added. Global rendering settings were not changed.
NativeWaterLab was not reintroduced.

Generator and capture:

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
& "$tools\run_living_coast.ps1" -Mode Build
& "$tools\run_living_coast.ps1" -Mode RebuildMaterial
& "$tools\run_living_coast.ps1" -Mode CaptureBaseline
& "$tools\run_living_coast.ps1" -Mode Capture
& "$tools\run_living_coast.ps1" -Mode MotionBaseline
& "$tools\run_living_coast.ps1" -Mode Motion
& "$tools\run_living_coast.ps1" -Mode Play
```

`Build` refuses a populated `WaterLab_v08LivingCoast` folder.
`RebuildMaterial` rewrites only the v08 contact materials.
Capture does not save the loaded map.

## Baseline appearance

v07Terrain was captured before any v08 material work, then recaptured
with the same extra review cameras used on v08. Matching conditions:

- 1280×720 SceneCapture2D, final colour LDR
- fixed wave times 0.00, 0.50, 1.00, 1.50, 2.00, 2.50 s
- motion times 0.00 to 3.00 s in 0.25 s steps
- same lighting, exposure and camera transforms

Baseline stills: `Saved/WaterLab_v08LivingCoast/baseline/`
Baseline motion: `Saved/WaterLab_v08LivingCoast/baseline_motion/`
Parameters: `Saved/WaterLab_v08LivingCoast/baseline/parameters.json`

v07 contact defaults:

| Parameter | Sand | Rock |
| --- | --- | --- |
| ContactAmount | 1 | 1 |
| WashReachCm | 28 | 28 |
| Irregularity | 0.46 | 0.46 |
| GentleSlope | 0.22 | 0.22 |
| SteepSlope | 0.70 | 0.70 |
| ObstacleMode | 0 | 1 |
| DryRoughness | 0.83 | 0.83 |
| WetRoughness | 0.46 | 0.40 |
| WaveVariation | 0 | 0 |

Wave profile, unchanged as the authored rest values:

| Wave | Amplitude cm | Wavelength m | Period s | Direction deg | Phase deg |
| --- | --- | --- | --- | --- | --- |
| Swell | 19.0 | 10.8 | 2.75 | 14 | 0 |
| Secondary | 10.5 | 7.4 | 2.23 | -18 | 73 |
| CrossWave | 5.5 | 5.4 | 1.86 | 64 | 157 |
| Chop | 2.5 | 3.6 | 1.51 | -54 | 241 |

Horizontal ratio 1.30. Amplitude scale 1.0.

What the baseline actually looks like:

- Sandy beach: a wide grey-blue wash sits on the sand. It reads as a
  coloured overlay rather than thin water over sand. BeachClose t=0.00
  and t=1.00 show the wash covering a large inland band.
- Curved shoreline: the same grey wash follows the curve as a thick
  continuous band.
- Steep and rock contact: SceneCapture leaves cliff water almost
  black, as already noted for v07. RockWaterline t=0.50 already shows
  a pale waterline band on the west beach rock; t=1.50 shows that
  band gone. The rock foam pulse existed on v07.
- Inlet: one Gerstner surface continues through the throat into the
  lake. Banks have a pale contact line.
- Overview: turquoise shallows, darker offshore water, readable
  Gerstner highlights.

## Material changes and parameters

v08 contact defaults:

| Parameter | v07 | v08 |
| --- | --- | --- |
| WashReachCm | 28 | 16 |
| Irregularity | 0.46 | 0.58 |
| WetRoughness sand | 0.46 | 0.54 |
| WetRoughness rock | 0.40 | 0.48 |
| WetTint sand | 0.50, 0.46, 0.38 | 0.58, 0.53, 0.44 |
| WetTint rock | 0.42, 0.46, 0.48 | 0.56, 0.52, 0.44 |
| FoamColour | 0.78, 0.84, 0.82 | 0.86, 0.89, 0.86 |
| WaveVariation | 0 | 0.55 |

`BaseWaterColour` is unused by the v08 sand and rock shaders. The
parameter dump reports 0,0,0 because the rebuilt materials no longer
declare it.

The inverse Gerstner solve is the v07 solve. Wash, wet sand and
splash remain shading on the existing contact materials. The water
mesh and `M_Water` graph are copies of the v07 lagoon.

## Shoreline wash refinement

Implemented by parameter and shader tuning on the existing contact
system.

v07 sand wash mixed dry sand toward `BaseWaterColour * 1.15` at 0.38
and then lerped that colour by `Wash * 0.62`. That is the blue/violet
overlay.

v08 changes:

- Remove the water-colour mix from sand wash.
- Tint wash toward wet sand plus a small pale mix, at `Wash * 0.24`
  with a broken fleck mask.
- Add a thin leading-edge highlight, `Lead * 0.10`, gated to a narrow
  `DepthNow` band and the same fleck mask.
- Shorten inland reach: `WashReachCm` 16, smaller advancing and
  jagged extras, tighter inland and seaward smoothsteps.
- Gate beach wash and wetness with
  `ShoreKeep = 1 - smoothstep(6, 16, TerrainZ)` so secondary
  `DepthNow` contours on the gentle 0.09 slope cannot paint detached
  inland rings.
- Raise irregularity from 0.46 to 0.58 so the leading edge is less
  even.

Wet sand:

- Keep the existing wet-sand path.
- Soften darkening: wet mix 0.58 instead of 0.72, lighter `WetTint`.
- Soften gloss: sand `WetRoughness` 0.54 instead of 0.46.
- Keep a residual wet band near the current waterline, scaled by
  `ShoreKeep`.

What the after stills show:

- BeachClose t=1.00: sand stays sandy. The grey-blue overlay is gone.
  A faint pale line sits on the waterline.
- BeachClose t=0.00 and t=2.00: wash advances and retreats with the
  water. Residual wet sand is a slight darkening, not a painted
  patch.
- CurveShore t=0.00: the thick grey curve band is gone. A thin pale
  contact line remains.
- BeachOverhead: sand colour is readable. Faint concentric contour
  lines can still appear on the dry sand. They are much weaker than
  the v07 overlay, and they are a remaining limitation.

Gradual drying over time is not implemented. Wetness is still an
instantaneous function of current `DepthNow`, wave speed and
`ShoreKeep`. There is no persistent wetness buffer.

## Steep-contact splash

Implemented as a material prototype on the existing contact
classification. No particles, no splash mesh, no fluid simulation,
no extra render target.

On rocks (`ObstacleMode` 1):

- Contact band uses `DepthNow`, incoming speed, receding fade,
  toward-face and noise.
- Pale colour is applied only after `smoothstep(0.10, 0.48, Impact)`,
  with a fleck so the collar is not a uniform stripe.
- Intensity rises with incoming water and falls as the wave recedes.

On steep sand:

- The existing slope split still drives `Impact`.
- Sand splash uses the same pale mix, broken by the wash fleck.

Review:

- RockWaterline t=0.25 and t=0.50: a pale collar is visible at the
  waterline.
- RockWaterline t=1.25 and t=1.50: the collar has faded.
- RockContact t=0.50: a local pale patch appears on the near rock
  face. The rest of the rock stays dry-looking.
- The effect is restrained, but it still reads as a shaded collar on
  the rock rather than a small rising splash. v07 already pulsed a
  paler waterline band; v08 makes that pulse easier to see and ties
  it more tightly to incoming and receding speed.
- SteepContact and CliffFace SceneCaptures still leave the cliff
  water almost black, so steep-bank splash is not readable from
  those cameras. That capture limit is the same as v07.

Every rock is not coated in permanent foam. The collar follows the
current waterline and drops when the wave leaves.

## Wave variation

Implemented in the shared wave model, not as visual-only
displacement.

`ALagoonSurface::Publish` applies `WaveVariation` before packing
`Packed` and `Omega`. `SampleWaterSurface`, `M_Water` and the contact
materials all consume that packed state. Capture uses the same
formula in `capture_living_coast.py`.

At `WaveVariation = 0.55` the authored profile slowly drifts:

- group amplitude about ±5.5%
- per-wave amplitude about ±2.5%
- wavelength about ±1.4%
- direction about ±1.0 deg
- phase about ±3.3 deg

v07 stays at `WaveVariation = 0`. v08 uses 0.55. The dominant swell
character is unchanged. Because the packed amplitudes and phases
change, a v08 still at a fixed clock time is not a pixel-identical
wave pose of the matching v07 still. Shoreline timing still follows
the same published field used by boat queries.

This is slow coherent drift, not a new swell climate. Occasional
stronger groups are the slow amplitude envelope, not authored storm
sets.

## Inlet verification

InletClose and InletOverhead were captured on v07 and v08 at the
same times, including motion sequences.

Observed on v08:

- Water remains continuous through the narrow throat into the lake.
- No second water surface or second wave clock was added.
- Bank contact stays a thin pale line rather than a detached sheet.
- InletOverhead still shows the same connected turquoise channel as
  the baseline.

The wash and splash changes did not introduce a visible gap at the
inlet. SceneCapture still darkens the right-hand inlet wall, as on
v07.

## Performance

Warmed Play CSV, 1920×1080, 720 frames, skip first 60, interactive
editor still open, same session:

| Map | Frame median / p95 ms | GameThread median / max ms | GPU median / p95 ms |
| --- | --- | --- | --- |
| v07Terrain | 5.121 / 6.321 | 1.808 / 3.450 | 4.612 / 5.275 |
| v08LivingCoast | 5.182 / 6.480 | 1.845 / 3.312 | 4.629 / 5.251 |

v08 GPU median is 0.017 ms above the same-session v07 run. That is
within session noise. The extra work is a few more material
instructions on the existing contact shaders plus four waves of
scalar drift in `Publish`. No CPU mask, no Water Info texture, no
extra render target.

CSV files:

- `Saved/WaterLab_v08LivingCoast/play/UserDir/Saved/Profiling/CSV/Profile(20261226_074407).csv`
- `Saved/WaterLab_v07Terrain_review/play_contact/UserDir/Saved/Profiling/CSV/Profile(20261226_074437).csv`

## Screenshots and motion captures

After stills: `Saved/WaterLab_v08LivingCoast/after/`
After motion: `Saved/WaterLab_v08LivingCoast/after_motion/`
After parameters: `Saved/WaterLab_v08LivingCoast/after/parameters.json`

Useful comparison pairs, same camera and time:

1. Sandy beach: `BeachClose_t1.00_contact.png`, baseline versus after.
2. Curved shoreline: `CurveShore_t0.00_contact.png`.
3. Steep rocky shoreline: `RockWaterline_t0.50_contact.png` and
   `RockWaterline_t1.50_contact.png`.
4. Inlet: `InletClose_t0.50_contact.png` and
   `InletOverhead_t0.50_contact.png`.
5. Elevated overview: `Overhead_t0.00_contact.png` and
   `Gameplay_t0.50_contact.png`.
6. Close shoreline: `CloseShore_t0.50_contact.png`.

Motion sequences to scrub:

- Wash advance and retreat: `BeachClose_t*_motion.png` and
  `CloseShore_t*_motion.png`
- Splash timing: `RockWaterline_t*_motion.png`
- Inlet continuity: `InletClose_t*_motion.png`

A still is not enough to judge the wash or the rock collar. The
motion folders are the review set.

Commandlet SceneCapture remains darker than interactive Play,
especially against steep faces. Judge colour in Play as well as in
these PNGs.

## Implemented versus proposed

Implemented in this prototype:

- Isolated v08 map, assets and scripts.
- Softer sand wash without the v07 blue/violet overlay.
- Pale broken leading-edge highlight.
- Softer wet sand.
- Material splash pulse on rocks and steep sand.
- Shared `WaveVariation` on v08 only.
- Matching baseline and after captures, inlet checks, Play CSV.

Not implemented, and not started:

- Persistent wetness and timed drying.
- Particle or mesh splash volumes.
- Wave attenuation, refraction or obstacle deflection.
- Archipelago, production islands, boat factory, crew, streaming.
- Any change to the original v07Terrain map.

## Remaining limitations

- BeachOverhead can still show faint inland contour lines on dry
  sand. They are residual `DepthNow` isolines, not the old overlay.
- The leading edge is thinner and paler than v07, but from BeachClose
  it can still read as a light line along the water.
- Rock splash is a shaded waterline collar. It does not rise as
  geometry.
- Steep cliff splash is hard to judge in SceneCapture because the
  water beside the cliff is almost black.
- Wet sand does not dry over time after the water has left; it
  follows the current contact field.
- Wave variation is slow drift of the existing four waves. It does
  not add a new group climate beyond that envelope.
- Gameplay and contact still share one Gerstner patch that continues
  through land and is clipped by terrain.

Stop for visual review. Do not promote v08 over v07Terrain until
that review decides which refinements to keep.
