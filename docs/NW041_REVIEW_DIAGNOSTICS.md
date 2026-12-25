# NW04.1 review diagnostics

This is a diagnostic record for the NW04.1 review. It does not change
the water architecture, and it does not start NW04.2.

Git was on `master` at `852fd96` (`NW04.1: NEARSHORE WATER OPTICS`)
when the investigation began. The working tree was clean. NW04.1 maps,
materials, review stills and earlier experiments were left in place.
No plugin or external dependency was added.

Diagnostic scripts and captures from this review live under
`MyProject/Saved/NativeWaterLab_NW041_review/`. They are not production
assets.

## Scope

Three review concerns were investigated:

1. Opening `L_NW041_WaterOptics` can leave the editor unresponsive,
   including a full editor hang after alt-tab or a screenshot.
2. Water seen horizontally can jitter or show a broken horizon.
3. What native Water can already do for inlets and channels.

Verified behaviour is separated from inference. Production maps,
materials and `ANearshoreWash` were not modified.

## Reproduction

### Editor hang

1. Open `MyProject/MyProject.uproject` in Unreal Engine 5.9.
2. Open **Content → NativeWaterLab → L_NW041_WaterOptics**.
3. Leave the map open with the wash running. A focused editor can
   stay interactive for tens of seconds.
4. Alt-tab or otherwise unfocus the editor, then return. A screenshot
   while the editor is unfocused can produce the same class of stall.
5. After the wash has accumulated history, the editor can hitch for
   seconds, crawl at a few frames per second, ignore window clicks,
   and require a forced close.

The same wash reconstruction exists on `L_NW04_NearshoreWash`.
`L_NW01_Ocean` has no wash actor.

### Horizon artifacts

1. Open `L_NW01_Ocean`, `L_NW04_NearshoreWash` or
   `L_NW041_WaterOptics`.
2. Place a camera near water height and look along the water plane
   toward the far ocean.
3. On NW04 and NW04.1 the camera must sit seaward of the beach mesh.
   That mesh extends to `SHORE_Y - 28 m` (`-6400 cm`). A camera at
   `Y = -4200 cm` looking seaward sees sand, not open water.

### Inlets

1. Open `L_NW02_Shoreline`.
2. Pilot the `Inlet` camera.
3. Compare the stills in `docs/nw02/Inlet_t0.00.png` and
   `Inlet_t1.00.png`.

## Investigation A — editor freeze and full hang

### What opening the map does

Map load is not the hang.

| Map | Editor load |
| --- | --- |
| `L_NW01_Ocean` | 0.12–0.32 s |
| `L_NW04_NearshoreWash` | 0.12 s |
| `L_NW041_WaterOptics` | 0.12–0.32 s |

The original NW04.1 review session also loaded
`L_NW041_WaterOptics` in about 0.1 s
(`MyProject/Saved/Logs/MyProject-backup-2026.12.25-16.36.40.log`,
16:32:12 UTC). Construction, shader compilation and viewport
initialisation did not produce a multi-second load stall in these
runs.

`ANearshoreWash::OnConstruction` binds materials, resets the wash and
calls `StepWash` unless the process is a commandlet. That first step
is a few milliseconds when water time is near zero. It is not the
reported hang.

`ShouldTickIfViewportsOnly` is true, so the wash ticks in the editor
viewport. A normal editor `StepWash` costs about 2.2–4.8 ms. The
667 × 233 state texture upload runs on that path.

Entering Play was not required to reproduce the stall. The hang
occurs in the editor viewport.

### Verified wash reconstruction cost

`ANearshoreWash::StepWash` treats a water-time change larger than
0.20 s as a jump:

```597:605:MyProject/Plugins/NativeWaterLab/Source/NativeWaterLab/Private/NearshoreWash.cpp
	const bool bJump = !bHasState || SampleTime + 1.e-3f < LastSampleTime || FMath::Abs(SampleTime - LastSampleTime) > 0.20f;
	if (!bHasState)
	{
		ResetWash();
	}
	if (bJump)
	{
		ResimulateToTime(SampleTime);
	}
```

`ResimulateToTime` resets the wash and integrates from `t = 0` at
30 Hz. Commandlet timings on this machine:

| Water time | NW04 | NW04.1 |
| --- | --- | --- |
| 1 s | 46 ms | 46 ms |
| 4 s | 180 ms | 178 ms |
| 8 s | 348 ms | 349 ms |
| 16 s | 708 ms | 698 ms |
| 32 s | 1.40 s | 1.42 s |
| 64 s | 2.86 s | 2.83 s |
| 96 s | 4.24 s | 4.34 s |

That is about 44 ms per second of wash history. After about 5 s of
water time, one reconstruction already exceeds the 0.20 s jump
threshold.

Editor water time comes from `UWaterSubsystem::GetWaterTimeSeconds()`.
In the editor that clock is `NonSmoothedWorldTimeSeconds`, which
advances by `DeltaTime` while waves are not frozen.

### Hitch cascade, reproduced

A focused editor hitch test ran NW01, NW04 and NW04.1 for 24 s, then
injected a 0.50 s game-thread sleep.

- NW01 recovered immediately. There is no wash actor.
- NW04 was stepping at about 2.2–3.0 ms. After the hitch,
  `wash_update_ms` jumped to 1101–1234 ms and then alternated with
  ordinary 2 ms steps.
- NW04.1 did the same: 1090–1259 ms reconstruction alternating with
  2–3 ms steps.

The reconstruction itself lasts longer than 0.20 s, so the next
water-time sample is another jump. The wash then rebuilds history
from zero again. That is a cascade, not a one-frame hitch.

The same actor code is shared by NW04 and NW04.1. The hang is not
unique to the optics materials.

### Full editor hang, reproduced

A later NW04.1 session kept the map open and logged wash cost once
per second.

While the editor was focused:

- ticks were about 8–12 ms
- wash time advanced with wall time
- `wash_update_ms` stayed about 2.2–5.8 ms

The editor was then unfocused. Unreal throttled slate ticks to
125 ms. Shortly afterwards:

- wash time was 43.655 s
- `wash_update_ms` became 1917 ms
- wash time then froze at 43.655 s while the editor remained
  unfocused
- slate ticks continued at 125 ms, about 3 fps in the Unreal log

On return, water time jumped from 43.655 s to 68.069 s and
`ResimulateToTime` took 2986 ms. That is a multi-second game-thread
block on the same path that draws the editor UI.

This matches the review report: alt-tab away and back can freeze the
whole editor, including the close button. The game thread is busy
inside wash reconstruction. Windows still reported
`UnrealEditor.Responding = True` during some of these stalls, so the
process can look alive while the UI does not accept input.

### Screenshot stall

A high-resolution screenshot of NW04.1 was requested at 16:50:17 UTC.
The first three horizon shots completed in about 0.2–1.1 s. The
fourth shot did not complete until 16:53:44 UTC, 3.5 minutes later.

During that stall:

- Unreal logged repeated `generate_204` HTTP timeouts
- the frame counter crawled
- a File-menu click did not open
- the eventual PNG,
  `editor_NW041_Horizon_f03.png`, was a broken capture with a black
  upper half

NW01 and NW04 screenshots in the same session completed normally
while those maps were focused. A later focused seaward capture of
NW04.1 completed all four shots without a stall.

The screenshot stall is therefore a GPU readback / high-res capture
wait that can last minutes when the editor is not presenting
normally. It is a second hang path. It can also create the >0.20 s
hitch that starts the wash cascade.

The original user review session of `L_NW041_WaterOptics`
(16:32:12–16:36:36 UTC) logged HTTP timeouts at 16:33:58 and
16:34:50, then stayed quiet until quit. Frame numbers in that
interval are consistent with a crawl of about 2.5 fps. That session
had already logged that the editor window was unfocused.

### What was ruled out

| Candidate | Result |
| --- | --- |
| Map loading | Loads in well under a second |
| First `OnConstruction` / `StepWash` | Milliseconds at water time 0 |
| Shader compilation as the hang | No compile storm in the hang logs |
| Play-in-editor | Not required |
| NW04.1 optics materials as the unique cause | NW04 shows the same reconstruction cascade |
| DX12 device removal / TDR | No Display 4101 or nvlddmkm reset during these sessions |
| Deadlock with no game-thread progress | Logs continued; HTTP timeouts and slow frames show a blocked or crawling game thread, not a silent deadlock |
| Historical WaterLabLagoon crashes | Unrelated asserts from earlier experiments |

Windows Reliability / WER did report older LiveKernelEvent 141
watchdog dumps from October and 2 December 2026. Those dumps are
not from this review. No new GPU timeout was recorded while
reproducing the NW04.1 hang.

### Likely cause, confidence, recommended fix

**Likely cause.** `ANearshoreWash` reconstructs the entire wash
history on the game thread whenever editor water time jumps by more
than 0.20 s. Alt-tab, unfocus throttling, screenshot readback and
other hitches create that jump. After a few seconds of history the
reconstruction itself exceeds 0.20 s, so the editor can enter a
cascade of multi-second rebuilds. Returning to a map whose water
clock jumped while unfocused does the same thing in one shot.

**Confidence.** High for the wash reconstruction hang on NW04 and
NW04.1. High that opening the map is not the hang. Medium-high that
the 3.5 minute screenshot stall is an unfocused high-res capture
wait, which can also trigger the wash cascade. Low that this is a
DX12 swap-chain or driver TDR failure.

**Recommended fix.** Do not rebuild wash history from `t = 0` on the
game thread in response to an editor hitch. Keep the last valid
state, clamp or skip missed time, or reconstruct off the hitch path
with a hard cost cap. Editor unfocus and screenshot capture must not
be able to start a multi-second `ResimulateToTime`. Increasing
timeouts or hiding the stall would leave the defect in place.

NW01 is the comparison that isolates the wash: the same editor,
renderer and native ocean stay interactive when no wash actor is
present.

## Investigation B — horizontal water artifacts

### What the stills show

Seaward editor captures at water height, pitch −2°:

- `editor_NW01_Seaward_f00.png` / `f03.png`
- `editor_NW04_Seaward_f00.png` / `f03.png`
- `editor_NW041_Seaward_f00.png` / `f03.png`

All three maps show the same far-water defects:

- a jagged dark band on the horizon
- horizontal striping and broken specular on the far surface
- a hard, noisy join between near tessellated water and the far
  sheet

NW01 also shows the known 4 m origin hole. NW04 and NW04.1 show the
same horizon band without that hole. NW04.1 LowBeach review stills
already showed a dark far band above the beach.

NW02 overview and inlet stills also contain a far dark band. The
defect is older than NW04.

Sequential frames change because Gerstner waves move. The horizon
band itself is present in every frame. Frame-to-frame stills prove a
persistent horizon artifact. They do not, by themselves, prove a
separate high-frequency jitter unique to NW04.1.

A live NW04 viewport during this review showed the same jagged
horizon band while the wash was ticking normally.

### Origin

The artifact is already present on the NW01 native ocean, which has
no wash, no NW04 sand material and no NW04.1 optics material.

Shared native settings on these maps:

- Water mesh tile size 2400
- tessellation factor 6
- LOD scale 1
- far mesh extent 4 000 000
- Water Zone extent 51200 cm
- `Water_Material_Ocean` plus `Water_Material_Ocean_LOD`

NW01 already recorded a dark band at the Water Zone edge. NW02
recorded the same class of far-water band. The nearshore wash and
optics materials paint the beach; they do not create the far ocean
mesh.

Camera height matters. A nearly horizontal view makes the LOD / far
mesh join occupy a thin screen band, which is where the jagged dark
line and striping are most obvious. That is a camera/view
sensitivity of a native Water artifact, not evidence that the
camera configuration created a new NW04.1 bug.

Temporal anti-aliasing, precision and surface overlap were
considered. No evidence in these captures isolates TAA or a wash
sheet overlap as the horizon cause. The wash sheet mesh is hidden.
The far band exists on NW01 with neither wash nor optics.

**Conclusion.** The horizontal artifact originates in native Water
mesh LOD / far-mesh rendering. NW04 and NW04.1 inherit it. It is
not introduced by the NW04.1 sand optics.

No rendering API or anti-aliasing setting was changed during this
investigation.

## Investigation C — inlets and channels

NW02 already built a rendered inlet on `L_NW02_Shoreline`. Native
Water in this project can do the following.

| Capability | Native Water here | Evidence |
| --- | --- | --- |
| Continuous rendered ocean surface | Yes | Inlet stills show water from mouth through throat into the cove |
| Terrain clipping | Yes | Banks cut the surface; the clip can look jagged |
| Shallow / deep colour | Yes | Depth colour over the shelf and inlet floor |
| Wave attenuation | Depth mask only | `TargetWaveMaskDepth` 2048 cm; factor `1 - exp(-depth / (mask/2))` |
| Actual water transport | No | Ocean does not move a volume through the inlet |
| Current velocity / directional flow | Spline velocity, not inlet flow | Queries use spline tangent × scalar unless a Water Advanced bake is bound |
| Narrow-channel wave behaviour | Ocean Gerstner continues into the cut | Inlet stills still show waves in the channel; no diffraction, reflection or throat solve |

`UWaterSplineMetadata::DefaultVelocity` is 128 cm/s. On NW04.1 the
ocean query at spline key 0 is `(128, 0, 0)`. On NW02 the island
spline follows the coastline, including the inlet cut, so the
default velocity follows that spline rather than a channel current.

`UWaterBodyComponent::QueryWaterInfoClosestToWorldLocation` uses
baked shallow-water velocity only when
`UseBakedSimulationForQueriesAndPhysics()` is true. That requires a
valid Water Advanced bake. These NativeWaterLab maps do not enable
that path.

Water Info is a heightfield. A basin below sea level can look wet
even when a dry ridge separates it from the sea. That is not inlet
flow.

Default `ShapeDilation` of 4096 cm would close the NW02 inlet. The
shoreline map uses 256 cm so the throat stays open.

### Simplest maintainable inlet approach

For this stylised game, keep the NW02 method:

1. Cut the ocean spline through the inlet so one native surface
   remains continuous.
2. Let terrain clip the banks and colour shallow water by depth.
3. Keep `ShapeDilation` small enough that the throat stays open.
4. Accept depth-based wave attenuation as shelter. If a cove still
   looks too rough, reduce wave amplitude locally or rely on the
   existing depth mask. Do not add a second ocean.
5. Do not simulate inlet transport, tidal flow or narrow-channel
   waves unless a later boat test proves that queries or visuals
   need them.

Water Advanced or Niagara Fluids remain optional later tools for
local interaction. They are not required to make a readable
sheltered inlet, and NW03 already found that they are not a
world-scale shoreline solver.

No inlet simulation was implemented in this review.

## Performance implications

- Focused editor wash step: about 2–5 ms, acceptable for this
  fixture.
- One reconstruction after 24 s of history: about 1.1 s.
- One reconstruction after 43 s: 1.9 s.
- One reconstruction after 68 s: 3.0 s.
- One reconstruction after 96 s: about 4.3 s.
- Unfocused editor throttle: 125 ms ticks, about 8 fps, even before
  the wash cascade.
- After a cascade or a resume reconstruction, the game thread can
  block long enough for the whole editor UI to ignore input.
- Horizon rendering cost was not separately profiled. The artifact
  is visual.

The wash grid is 667 × 233 at 12 cm. `UploadState` rebuilds that
texture every step. That upload is part of the ordinary 2–5 ms step
and is not the hang.

## Source files and functions

| Item | Location |
| --- | --- |
| Wash tick, jump test, reconstruction | `MyProject/Plugins/NativeWaterLab/Source/NativeWaterLab/Private/NearshoreWash.cpp` — `OnConstruction`, `Tick`, `StepWash`, `ResimulateToTime`, `UploadState`, `Integrate` |
| Editor viewport tick | `NearshoreWash.h` — `ShouldTickIfViewportsOnly` |
| Editor water clock | `WaterSubsystem.cpp` — `Tick`, `GetWaterTimeSeconds` |
| Ocean velocity query | `WaterBodyComponent.cpp` — `QueryWaterInfoClosestToWorldLocation`, `GetWaterVelocityVectorAtSplineInputKey` |
| Wave attenuation | `GerstnerWaveEvaluation.cpp` — `GetWaveAttenuationFactor` |
| Water mesh LOD / far mesh | `WaterMeshComponent.cpp`; map settings recorded in `docs/NW01_NATIVE_OCEAN.md` |
| Inlet fixture | `docs/NW02_SHORELINE.md`, `docs/nw02/Inlet_t0.00.png` |
| NW04.1 map | `/Game/NativeWaterLab/L_NW041_WaterOptics` |

## Recommended next steps

Ordered by importance:

1. **Fix the wash hitch reconstruction before any further wash or
   optics work.** Stop `ResimulateToTime` from running unbounded on
   the game thread when editor water time jumps. This is the hang.
2. **Keep editor unfocus, alt-tab and screenshot capture from
   starting that reconstruction.** A resume after a frozen water
   clock currently rebuilds tens of seconds of history in one frame.
3. **Treat the horizon band as a native Water LOD / far-mesh issue.**
   Investigate it on `L_NW01_Ocean` if far-water quality is the next
   visual priority. Do not change DX12, TAA or the NW04.1 optics
   material as a first response.
4. **Use the NW02 inlet method for sheltered coves:** spline cut,
   terrain clip, depth colour, small `ShapeDilation`. Do not add an
   inlet flow solver for the stylised look.
5. **Leave NW04.2 unstarted until the hang is reviewed.** The wash
   actor is shared, so later nearshore work would inherit the same
   editor stall.

## Stop

This review stops here. NW04.2 has not started. Production water
architecture was not modified.

## Follow-up: bounded wash time recovery

The hang described above was fixed after this review. Live
`ANearshoreWash::StepWash` no longer calls `ResimulateToTime`. A
water-time jump now keeps the last front, takes one clamped
integrate at the current wave phase, and decays uncovered wetness
for skipped time. Recovery cost no longer grows with wash history.

The verified fix, measurements and remaining limits are in
[NW04.1 stability fix](NW041_STABILITY_FIX.md). NW04.2 remains
unstarted.
