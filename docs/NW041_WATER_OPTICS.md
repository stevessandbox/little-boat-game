# NW04.1 — Nearshore water optics

NW04.1 is an isolated visual experiment on the NW04 nearshore wash. It
asks whether a thin water film painted through the beach material can
represent clear shallow water over textured sand. It does not change
the NW04 movement model, and it does not start swash events.

The native `WaterBodyOcean` remains the offshore water. The wash is
still a one-dimensional front on one straight beach. Beauty water is
still painted on the sand.

## Isolation

Git was on `master` at `4056f6e` (`NW04: NATIVE OCEAN NEARSHORE WASH`)
when NW04.1 began. The working tree was clean.

The experiment lives beside NW04:

- `MyProject/Content/NativeWaterLab/L_NW041_WaterOptics`
- NW04.1 sand, seabed, beach mesh, ocean instances and waves in the
  same folder
- `MyProject/Tools/NativeWaterLab/` NW04.1 scripts
- `docs/NW041_WATER_OPTICS.md`
- `docs/nw041/` review stills

NW04 map, materials, mesh, tools and review stills were left in place.
NW01, NW02 and WaterLab were not modified.

The shared `ANearshoreWash` actor gained three compatible additions:

- `bFreezeWash`, default false, so optics stills can hold a front
- `WaveDir` published to bound materials
- `StepWash` binds when the sand instance exists, so NW04.1 can omit
  the unused sheet mesh

NW04 still uses the same movement, default dry time of 5.5 s, and
`M_NW04_Sand`, which does not read `WaveDir`.

## Documentation discrepancies

These records were already out of date, or disagreed with the NW04
implementation, before NW04.1 changed anything.

- `docs/NW04_NEARSHORE_WASH.md` says the sand film thins toward the
  leading edge. The NW04 sand shader does compute a leading fade, but
  `FilmCover = max(Cover, Inland * Leading)` lets the binary cover
  mask keep the film on wherever `Cover` is 1.
- The same document says the wash is paler than the ocean and stays
  joined. The NW04 stills show a pale cyan overlay that hides sand and
  remains lighter than the native ocean.
- `docs/NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md` still says the project
  enables only Modeling Tools and Water. NW04 enabled
  `NativeWaterLab`.
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still opens at the
  WaterLab v0.6A handover.
- `MyProject/Tools/WaterLab/README.md` still opens with v0.6A as the
  review map.

WaterLab history was left unchanged.

## Verified NW04 shader problems

These findings were checked against `build_nw04.py`,
`NearshoreWash.cpp` and the NW04 stills before any NW04.1 material
work.

1. **Binary cover overrides the leading-edge fade.**
   `UploadState` writes `Cover = 1` wherever the cell is between
   `Line - 50 cm` and `Front`. The sand shader then uses
   `max(Cover, Inland * Leading)`. Inside the wash, `Cover` is 1, so
   the leading smoothstep cannot thin the film. The remaining
   `lerp(0.42, 0.94, Thin)` still keeps at least 42% film at the
   leading edge.

2. **The shallow-water colour gradient is inverted.**
   `Thin = saturate((FrontY - WorldPos.y) / Width)` is 0 at the
   leading edge and 1 at the waterline. `WashColour = lerp(DeepColour,
   ShallowColour, Thin)` therefore puts the darker deep colour on the
   thin inland edge and the lighter shallow colour at the waterline.

3. **The film replaces sand with a strong cyan overlay.**
   NW04 sand is a flat `DryColour` with no grain texture.
   `Colour = lerp(SandColour, WashColour, Film)` and `Film` reaches
   0.94. The NW04 stills show opaque turquoise paint. Sand is not
   visible through the wash.

4. **The material has no moving water-surface detail.**
   `M_NW04_Sand` is default-lit colour and roughness only. It writes
   no normals. `WaterTime` is published and unused by the sand
   material.

5. **The ocean join is visually distinct.**
   NW04 ShoreClose and LowBeach stills show a pale wash against a
   more saturated native ocean. The join is a colour and lighting
   break, not a continuous water surface.

NW04 TopDown at t=0.80 remains the baseline: a flat cyan wash, no sand
grain, and a lighter join with the ocean.

## Changes made

NW04.1 keeps the NW04 wash state texture and movement. Beauty coverage
ignores the binary `Cover` channel and uses waterline, front, side and
open-wash fades. The leading edge can now thin to nothing.

The sand material is a specialised beach response:

- interpolated world-space sand grain, also used as subtle relief
- wet sand darkening separate from the active film
- sand seen through a depth-dependent absorption tint
- slight refraction of that grain along the nearshore wave direction
- lower roughness and higher specular on the film
- moving normals from the published wave direction and water time
- a thin contact darkening and normal tilt at the leading edge
- a stronger ocean-colour mix only in the thicker waterline film

The first NW04.1 pass kept sand visible, but per-pixel hash grain read
as static and the water tint was too weak. A later pass used smoother
grain and a stronger tint, then became a pale sky-reflecting sheet
because water roughness was 0.08 on an opaque default-lit beach. The
reviewed material keeps sand colour under the film, uses roughness
0.16, and mixes toward ocean colour only near the waterline.

NW04.1 uses `DryTauSeconds = 28` so residual wet sand can be reviewed
over a longer drying window. That is an optics-map tuning value. NW04
still uses 5.5 s.

Captures freeze the wash after `ResimulateToTime`. Play on
`L_NW041_WaterOptics` leaves the wash running.

## Material architecture

Wash contact data stays in the existing state texture:

| Channel | Meaning |
| --- | --- |
| R | wash-front Y, cm |
| G | waterline Y, cm |
| B | residual wetness |
| A | binary cover, unused by NW04.1 beauty |

Reusable inputs published by `ANearshoreWash`:

- `WashRect`, `WashState`
- `WaterTime`, `WaveDir`
- `MeanLineY`, `MeanFrontY`
- `WetAmount`, `SheetAmount`

`M_NW041_Sand` is a beach specialisation of that contact data. It
assumes sand, a wash front and residual wetness. It is not a universal
water-contact effect.

Future surfaces should keep the same contact and wave inputs, then use
their own response:

- beaches: shallow transparent film, swash edge, wet sand
- cliffs and rocks: local splash and foam, not a sand film
- hulls: waterline contact, small ripples and wakes
- inlets and channels: later coverage, not this straight-beach film

NW04.1 does not implement those responses. It also does not add a
separate translucent water mesh. The current join is improved, but it
is not yet seamless; that remains a review question rather than a
reason to add a second water surface in this milestone.

## Visual comparisons

Captures used a frozen wash on LowBeach, ShoreClose and TopDown at
0.00, 0.80, 2.40, 3.20, 5.60, 12.00 and 24.00 s, plus motion stills at
frozen 0.80 s with wave time 1.10 s. NW04 baseline stills were captured
in the same run.

Review stills:

- `docs/nw041/NW04_ShoreClose_t0.80.png`
- `docs/nw041/NW041_ShoreClose_t0.80.png`
- `docs/nw041/NW04_TopDown_t0.80.png`
- `docs/nw041/NW041_TopDown_t0.80.png`
- `docs/nw041/NW04_LowBeach_t0.80.png`
- `docs/nw041/NW041_LowBeach_t0.80.png`
- `docs/nw041/NW041_ShoreClose_t3.20.png`
- `docs/nw041/NW041_TopDown_t3.20.png`
- `docs/nw041/NW041_ShoreClose_t0.80_motion.png`

What the stills show:

1. **Sand detail.** NW04.1 TopDown at t=0.80 shows grain through the
   turquoise film. NW04 TopDown shows a flat cyan wash.
2. **Clear shallow water.** The film reads as tinted water over sand
   from above. At ShoreClose the film is still paler and smoother than
   the native ocean, with diagonal ripple bands.
3. **Leading edge.** The inland edge is thinner than NW04 and follows
   the scalloped front. A narrow wet-sand contact remains visible.
4. **Ocean join.** The waterline film is closer to ocean colour than
   NW04, but ShoreClose and LowBeach still show a readable seam.
5. **Surface movement.** Frozen-front motion stills change the ocean
   and the film ripple bands. The film motion is subtler than the
   native ocean.
6. **Wet sand.** After retreat at t=3.20, residual sand is darker than
   dry sand and still shows grain. It is distinct from the remaining
   water film. Full 20–40 s drying is hard to isolate because the
   unchanged wash keeps returning.
7. **Art direction.** The beach is more readable than NW04 cyan paint.
   Grazing ShoreClose still looks slightly milky compared with the
   native ocean.

The material approach can show sand through a shallow film. It has not
yet made the ocean-to-film join disappear.

## Performance

Measured on AMD Ryzen 7 7700X and NVIDIA GeForce RTX 4080, DX12/SM6,
1920×1080, screen percentage 100, VSync off, LowBeach camera.

NW04.1 wash enabled CSV:
`MyProject/Saved/NativeWaterLab_NW041/bench/UserDir/Saved/Profiling/CSV/Profile(20261225_214621).csv`

NW04.1 ocean-only CSV, wash disabled:
`MyProject/Saved/NativeWaterLab_NW041/bench_ocean/UserDir/Saved/Profiling/CSV/Profile(20261225_214653).csv`

Same-day NW04 wash enabled CSV:
`MyProject/Saved/NativeWaterLab_NW04/bench/UserDir/Saved/Profiling/CSV/Profile(20261225_214721).csv`

Stable window: 270 frames after skipping 30 warmup frames.

| Metric | NW04.1 wash | NW04.1 ocean only | Same-day NW04 wash |
| --- | --- | --- | --- |
| Frame time | avg 5.273 ms, p50 4.643 ms, p95 8.759 ms | avg 4.993 ms, p50 3.994 ms, p95 10.845 ms | avg 5.203 ms, p50 4.524 ms, p95 7.977 ms |
| Game thread | avg 4.625 ms, p50 4.429 ms, p95 6.338 ms | avg 1.668 ms, p50 1.641 ms, p95 2.056 ms | avg 4.608 ms, p50 4.433 ms, p95 5.768 ms |
| GPU | avg 4.992 ms, p50 4.861 ms, p95 5.188 ms | avg 4.796 ms, p50 4.727 ms, p95 4.986 ms | avg 4.813 ms, p50 4.751 ms, p95 5.228 ms |
| Draw calls | p50 69 | p50 69 | p50 69 |

On this fixture the NW04.1 optics material adds about 0.11 ms median
GPU versus the same-day NW04 wash, and about 0.13 ms median GPU versus
the NW04.1 ocean-only run. Draw calls stay at 69. The extra sand
shading is measurable and small on this machine. These numbers are not
a lower-end hardware claim.

The earlier NW04 document recorded higher absolute times from a
different session. Same-day NW04 and NW04.1 benches are the comparison
used here.

## Remaining limitations

- The ocean-to-film seam is still visible at ShoreClose and LowBeach.
- Grazing views still read paler than the native ocean.
- Sand grain is procedural, not a painted sand texture.
- Film ripples follow the published wave direction, but they are not
  native Gerstner displacement.
- Wet-sand gloss is present, but the 1–3 s fresh-gloss stage is only
  weakly separated in stills.
- One straight beach only. No swash-event model, curve, inlet or
  second beach.
- No translucent water mesh was added.
- Native Water queries and buoyancy were not changed.
- NW04.2 has not started.

## How to open and reproduce

1. Open `MyProject/MyProject.uproject` in Unreal Engine 5.9.
2. Confirm Water and NativeWaterLab are enabled.
3. Open **Content → NativeWaterLab → L_NW041_WaterOptics**.
4. Play, or pilot `LowBeach`, `ShoreClose` and `TopDown`.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\NativeWaterLab'
& "$tools\run_nw041.ps1" -Mode Build
& "$tools\run_nw041.ps1" -Mode Capture
& "$tools\run_nw041.ps1" -Mode Bench
& "$tools\run_nw041.ps1" -Mode BenchOcean
```

`Build` deletes only the previous NW04.1 map and NW04.1 assets. It
does not delete NW04, NW01, NW02 or WaterLab assets.

## Stop

NW04.1 stops here for review. NW04 remains the wash baseline. The
optics experiment shows that a beach material can keep sand visible
under a shallow film. The ocean join is still a remaining limitation.
NW04.2, swash events, Water Advanced, Niagara Fluids, curved beaches,
inlets and overtopping have not started.
