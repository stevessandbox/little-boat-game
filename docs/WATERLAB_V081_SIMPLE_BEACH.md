# WaterLab v08.1 — Simplified Natural Beach

Date: 2026-12-26.

This is an isolated follow-up to
`/Game/WaterLab_v08LivingCoast/L_WaterLab_v08LivingCoast`.
It removes the custom beach wash so the water can meet the sand
through the existing water surface and terrain. The preferred live
water reference remains v07Terrain. v08 remains the comparison
baseline. v08.1 is a review prototype, not a replacement.

Open `/Game/WaterLab_v081SimpleBeach/L_WaterLab_v081SimpleBeach`.

Artistic principle: let the water meet the beach. Do not
unnecessarily simulate the beach.

`L_WaterLab_v07Terrain` and `L_WaterLab_v08LivingCoast` were not
modified. SHA-256 hashes after build, capture, Play and
documentation match the pre-work baselines in
`Saved/WaterLab_v081SimpleBeach/v07_hashes_before.txt` and
`Saved/WaterLab_v081SimpleBeach/v08_hashes_before.txt`.

## Pre-work findings

Documentation and the live project did not fully agree. After the
2026-12-26 cleanup the working tree contains `WaterLab_v07Terrain`
and `WaterLab_v08LivingCoast`. `docs/ENGINEERING_NOTES.md` still
lists retired maps such as `WaterLab_v08Beach` and
`WaterLab_v09Swash` in the ownership record.
`docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still points at
`/Game/WaterLab_v08Beach/L_WaterLab_v08Beach`. Those packages are
not in the working tree. `docs/WATER_EXPERIMENT_HISTORY.md` still
names v07 as the preferred reference and does not record v08.

Implemented on live v08, confirmed from the map, generator and
plugin source:

- One analytical Gerstner lagoon, four waves, Single Layer Water.
- `WaveVariation = 0.55` on the v08 lagoon. Rendering and
  `SampleWaterSurface` consume the same packed waves.
- Sand and rock contact shading from inverse Gerstner sampling at
  terrain WorldPos. `DepthNow = WaterZ - TerrainZ`.
- Sand wash, wet sand, a pale leading-edge highlight, ShoreKeep
  contours and steep-sand splash, all in `M_ContactSand`.
- Rock splash on `M_ContactRock` with `ObstacleMode = 1`.
- Inlet and lake continuity by clipping one water mesh.

Documented or discussed, but not implemented on v08:

- Persistent wetness and timed drying. v08 wetness follows the
  current `DepthNow` field only.
- A separate wash mesh, CPU mask, or independently animated
  shoreline geometry. The v08 beach look is contact-material
  shading on the existing shelf.
- Wave attenuation, refraction, obstacle deflection, inlet
  constriction and lake shelter.

The v08 beach therefore had to be removed from the sand material,
not faded. Lowering `ContactAmount` would have left the same
system in place.

## Isolation

v08.1 owns its own map and assets under
`/Game/WaterLab_v081SimpleBeach/`:

- `L_WaterLab_v081SimpleBeach`
- `M_Water`, `MI_Lagoon`
- `M_Coast`
- `M_ContactRock`, `MI_ContactRock`
- `SM_Shelf`, `SM_Rock`, `SM_Boat`
- `SM_WaterGrid_25`, `SM_WaterGrid_50`

There is no `M_ContactSand` or `MI_ContactSand` in this folder.

Shared plugin code was not changed. Shared v08 materials were not
edited in place. The v08.1 water graph, rock contact materials and
meshes are copies generated into the v08.1 folder.

`ALivingShore` on this map publishes packed waves to the rock
material only. `ShoreMaterial` is unset. `TerrainRun` still starts
only when the map name contains `WaterLab_v07Terrain` or
`WaterLab_v08LivingCoast`. That diagnostic path is unused here.
Play still binds and publishes through `LivingShore` BeginPlay.

Generator and capture:

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
& "$tools\run_simple_beach.ps1" -Mode Build
& "$tools\run_simple_beach.ps1" -Mode CaptureV08
& "$tools\run_simple_beach.ps1" -Mode Capture
& "$tools\run_simple_beach.ps1" -Mode MotionV08
& "$tools\run_simple_beach.ps1" -Mode Motion
& "$tools\run_simple_beach.ps1" -Mode PlayV08
& "$tools\run_simple_beach.ps1" -Mode Play
```

`Build` refuses a populated `WaterLab_v081SimpleBeach` folder and
never writes `WaterLab_v07Terrain` or `WaterLab_v08LivingCoast`.
Capture does not save the loaded map. Commandlets skip
`LivingShore` OnConstruction, so capture publishes waves to the
lagoon and to `ContactRock`.

## Beach systems removed

Removed from the sand, not reduced in opacity:

- Inverse Gerstner sampling on the shelf.
- Advancing and retreating wash from `DepthNow`, slope, noise and
  ShoreKeep.
- Animated beach coverage and wet-sand tint.
- Pale leading-edge highlight (`Lead * 0.10`).
- Procedural wash flecks and broken patches.
- Steep-sand splash that lived on the sand contact shader.
- Beach wetness history. v08 had none beyond the current field;
  v08.1 has no sand wetness field at all.

The shelf now uses vertex-colour `M_Coast` with roughness 0.83.
That is the same dry-sand colouring already used by the v08 boat
proxy. No static sand transition was added.

## What still draws the shoreline

The visible sand waterline is the intersection of:

- The existing Gerstner water surface, including displacement.
- The existing shelf terrain.
- Depth-based Single Layer Water colour, including turquoise
  shallows and darker offshore water.

No independently animated shoreline was added. No new simulation
texture, wave-front calculation or custom beach geometry was
introduced.

Kept from v08 where independent of the sand wash:

- `WaveVariation = 0.55`, with capture parameters matching v08.
- Rock contact shading on dedicated `M_ContactRock` /
  `MI_ContactRock`.
- Inlet and lake connectivity on one clipped water mesh.
- Deep-water and shallow-water colour.
- Lighting, exposure and the v08 review cameras.

v08.1 rock defaults match v08:

| Parameter | Rock |
| --- | --- |
| ContactAmount | 1 |
| WashReachCm | 16 |
| Irregularity | 0.58 |
| GentleSlope | 0.22 |
| SteepSlope | 0.70 |
| ObstacleMode | 1 |
| DryRoughness | 0.83 |
| WetRoughness | 0.48 |
| WaveVariation | 0.55 |

Wave profile, unchanged as the authored rest values:

| Wave | Amplitude cm | Wavelength m | Period s | Direction deg | Phase deg |
| --- | --- | --- | --- | --- | --- |
| Swell | 19.0 | 10.8 | 2.75 | 14 | 0 |
| Secondary | 10.5 | 7.4 | 2.23 | -18 | 73 |
| CrossWave | 5.5 | 5.4 | 1.86 | 64 | 157 |
| Chop | 2.5 | 3.6 | 1.51 | -54 | 241 |

Horizontal ratio 1.30. Amplitude scale 1.0.

## Comparison captures

v08 and v08.1 were captured with the same cameras, lighting,
exposure and wave times:

- 1280×720 SceneCapture2D, final colour LDR
- still times 0.00, 0.50, 1.00, 1.50, 2.00, 2.50 s
- motion times 0.00 to 3.00 s in 0.25 s steps

v08 stills: `Saved/WaterLab_v081SimpleBeach/v08/`
v08.1 stills: `Saved/WaterLab_v081SimpleBeach/v081/`
v08 motion: `Saved/WaterLab_v081SimpleBeach/v08_motion/`
v08.1 motion: `Saved/WaterLab_v081SimpleBeach/v081_motion/`
Parameters: `Saved/WaterLab_v081SimpleBeach/v08/parameters.json`
and `Saved/WaterLab_v081SimpleBeach/v081/parameters.json`

v08 parameters list both `MI_ContactSand` and `MI_ContactRock`.
v08.1 parameters list only `MI_ContactRock`. Both report
`wave_variation` 0.55.

Useful comparison pairs, same camera and time:

1. Close sandy beach: `BeachClose_t0.00_contact.png` and
   `BeachClose_t1.00_contact.png`.
2. Curved shoreline: `CurveShore_t0.00_contact.png` and
   `CurveShore_t1.00_contact.png`.
3. Elevated beach: `BeachOverhead_t0.00_contact.png` and
   `BeachOverhead_t1.00_contact.png`.
4. Close shoreline: `CloseShore_t0.50_contact.png` and
   `CloseShore_t1.00_contact.png`.
5. Rocky shoreline: `RockWaterline_t0.50_contact.png` and
   `RockWaterline_t1.50_contact.png`.
6. Inlet and sheltered water: `InletClose_t0.50_contact.png`,
   `InletOverhead_t0.50_contact.png`, `LakeClose_t1.00_contact.png`.
7. General overview: `Overhead_t0.00_contact.png`,
   `Gameplay_t0.50_contact.png`, `Low_t1.00_contact.png`.

## Visual comparison

Against the questions this experiment asked:

- Less globby: yes on the sand. v08 BeachClose still shows a pale
  inland band, a wet strip and a light leading edge. v08.1 shows
  dry sand meeting the water.
- Fewer distracting irregular patches: yes. v08 BeachOverhead still
  has inland contour remnants on the sand. v08.1 sand is even.
- More natural waterline: the sand line follows the wave and the
  shelf. It is cleaner, and a little crisper, because no wet band
  or leading edge softens the contact.
- Turquoise shallows preserved: yes. BeachClose, BeachOverhead,
  RockClose, Gameplay and Overhead keep the same shallow colour
  and caustic pattern.
- Coherent as waves move: yes on the sand. The waterline advances
  and retreats with the Gerstner surface. There is no second wash
  animation lagging or leading the water.

Close sandy beach, BeachClose t=0.00 and t=1.00:

- v08: faint rings, wet patches and a pale waterline on the sand.
- v08.1: uniform sand. The water covers and uncovers the shelf.
  Caustics remain in the shallows.

Curved shoreline, CurveShore t=0.00 and t=1.00:

- v08: a pale contact line follows the curve.
- v08.1: the same curve is drawn by the water meeting the sand.
  The pale line is gone.

Elevated beach, BeachOverhead t=0.00 and t=1.00:

- v08: inland contour lines and a darker wet band inland of the
  water.
- v08.1: clean sand, a readable waterline, shallows still visible
  around the west beach rock.

Close shoreline, CloseShore t=0.50 and t=1.00:

- v08: pale leading edge and wet sand above the water.
- v08.1: no wet band. The contact is slightly harder.

General overview:

- Gameplay and Overhead keep the inlet, lake, offshore darkening
  and beach shallows.
- Low still shows the beach face. The v08 pale waterline along the
  near shore is gone on v08.1.

Commandlet SceneCapture remains darker than interactive Play,
especially against steep faces. Judge colour in Play as well as in
these PNGs.

## Motion comparison

Scrub matching frames rather than judging one still:

- Sand advance and retreat: `BeachClose_t*_motion.png` and
  `CloseShore_t*_motion.png`
- Rock collar: `RockWaterline_t*_motion.png`
- Inlet continuity: `InletClose_t*_motion.png`

Observed on the BeachClose sequence from t=0.00 to t=3.00:

- v08 wash and wet patches travel with the water, and they also
  leave pale inland marks that the water itself does not occupy.
- v08.1 sand stays dry above the current waterline. Coverage
  changes only where the displaced surface crosses the shelf.
- At t=0.75, t=1.50 and t=3.00 the v08.1 waterline remains a
  single intersection. The turquoise shallows stay attached to
  that line.

CloseShore motion at t=1.00 shows the same split: v08 keeps a
pale edge on the sand; v08.1 does not.

## Inlet and rocky shoreline verification

InletClose and InletOverhead were captured on v08 and v08.1 at the
same times, including motion.

Observed on v08.1:

- Water remains continuous through the narrow throat into the lake.
- No second water surface or second wave clock was added.
- The v08 pale bank line on the sand banks is gone. The banks now
  meet the water the same way the beach does.
- InletOverhead still shows the same connected turquoise channel.
- LakeClose still shows sheltered water against the lake wall.
  The v08 pale contact line on that sand wall is gone.

RockWaterline:

- t=0.50 still shows the pale rock collar on both maps. That is
  the kept v08 rock contact pulse, not the sand wash.
- t=1.50 shows the collar gone on both maps, as the water recedes.
- RockClose keeps the rock in the shallows. The sand behind it no
  longer carries the v08 wet band.

SteepClose remains hard to judge in SceneCapture because the water
beside the cliff is almost black, as on v08. Steep sand no longer
receives the sand-shader splash. Rock splash is unchanged.

SceneCapture still darkens the right-hand inlet wall, as on v08.

## Performance

Same-session Play CSV, 1920×1080, 720 frames, skip first 60:

| Map | Frame median / p95 ms | GameThread median / max ms | GPU median / p95 ms |
| --- | --- | --- | --- |
| v08LivingCoast | 5.041 / 5.972 | 1.775 / 2.882 | 4.634 / 5.308 |
| v081SimpleBeach | 4.911 / 5.799 | 1.689 / 2.998 | 4.418 / 5.163 |

v08.1 GPU median is 0.216 ms below the same-session v08 run.
Frame median is 0.130 ms lower. GameThread median is 0.086 ms
lower. GameThread max is 0.116 ms higher, which is session noise
rather than extra beach work.

The saving is consistent with dropping the sand inverse-Gerstner
contact shader. Rock contact, the lagoon and Single Layer Water
remain. No CPU mask, Water Info texture or extra render target
was added.

CSV files:

- `Saved/WaterLab_v081SimpleBeach/play_v08/UserDir/Saved/Profiling/CSV/Profile(20261226_080020).csv`
- `Saved/WaterLab_v081SimpleBeach/play_v081/UserDir/Saved/Profiling/CSV/Profile(20261226_080053).csv`

## Implemented versus proposed

Implemented in this prototype:

- Isolated v08.1 map, assets and scripts.
- Sand wash, wetness, leading edge and wash patches removed by
  omitting the sand contact materials.
- Natural water/terrain intersection left in charge of the sand
  waterline.
- v08 wave variation, rock contact, inlet, water colour, lighting
  and cameras kept.
- Matching v08 and v08.1 stills, motion, inlet checks and Play CSV.

Not implemented, and not started:

- A replacement shoreline effect, foam line or wet-sand band.
- A static sand transition to soften the waterline.
- Persistent wetness and timed drying.
- Particle or mesh splash volumes.
- Wave attenuation, refraction or obstacle deflection.
- Any change to the original v07Terrain or v08LivingCoast maps.

## Remaining limitations

- The sand waterline is cleaner, and slightly harder, than v08
  because nothing shades a wet band above the water.
- There is no residual damp sand after the water retreats.
- Steep sand no longer has the v08 sand-shader splash. Rock splash
  remains a shaded collar and does not rise as geometry.
- Steep cliff contact is still hard to judge in SceneCapture.
- Gameplay and contact still share one Gerstner patch that
  continues through land and is clipped by terrain.
- `TerrainRun` diagnostics are not enabled for this map name.

Stop for visual comparison against v08. Do not add new shoreline
effects from this prototype. Do not promote v08.1 over v07Terrain
or v08 until that review decides whether the simpler beach should
be kept.
