# Water experiment history

This note keeps the findings that still matter after the 2026-12-26
cleanup. The preferred live reference is
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`. Earlier WaterLab,
NativeWaterLab and StylisedWaterLab maps were retired from the
working tree. They remain recoverable from git history at
`e1695b7`.

Detailed measurements that were already in
[engineering notes](ENGINEERING_NOTES.md) stay there. This file is
the short historical record.

## WaterLab lagoon, v0.1 to v0.6A

The custom lagoon used a small number of analytical Gerstner waves,
a 100 m water mesh, Single Layer Water shading, and CPU queries for
boat buoyancy. Each version owned its own map and assets so a later
edit could not silently change an earlier comparison.

Useful results:

- Four Gerstner waves were enough for readable lagoon motion.
- Boat bobbing needed the same published wave clock as the rendered
  surface.
- v0.5 living-shore foam and wet paint were a first shoreline pass.
- v0.6A wash was a shallow film over the beach, timed from the
  lagoon Gerstner phase. Visible wash needed candidate coverage and
  a lagoon-connected path on a 10 cm CPU mask.
- Inverse Gerstner sampling can miss. The wash kept the last Height,
  Speed and Grad when the residual stayed above `1e-8`.
- Connectivity, retreat drain and CustomDepth occlusion were
  expensive and easy to get wrong. Later maps turned some of those
  systems off rather than promoting them.

v0.6AFront, FrontV5, Shore and Line were isolated wash
representations. They did not replace the lagoon solve. They showed
that a moving shoreline film can look plausible without fluid
transport, and that join, retreat and colour remain fragile.

## v0.7Terrain, retained reference

v0.7Terrain keeps the original lagoon waves unchanged. Terrain
contact is detected from inverse-mapped depth and slope.
`M_ContactSand` and `M_ContactRock` shade wet wash, impact foam and
rock wetting. The rendered Gerstner surface still passes through
land and is clipped by terrain.

What is terrain-aware: contact location, depth, slope, vertical
water speed and a coarse toward-terrain term. What is not
implemented: wave attenuation, refraction, obstacle deflection,
inlet constriction and lake shelter.

The test bed has a gentle south beach, a steep north cliff, a
narrow inlet, an enclosed lake and separate rocks. That combination
is why this map is the preferred reference for the next refinement.

## v0.8Beach and v0.9Swash

v0.8 added a beach sheet, a raised-threshold inlet and overtopping.
The sheet could hide sand or sit too thin. v0.9 used a straight
beach, a wave-driven moving front and independent wet sand. Both
were representations, not simulated water. Neither replaced
v0.7Terrain.

## Native Water, NW01 to NW05

NW01 showed that UE 5.9 native Water can render and animate an
offshore ocean with Gerstner waves, a Water Zone and Single Layer
Water. The Water Zone is world-fixed. Water Info density scales
with zone size.

NW02 put that ocean against an island with beach, rocks, inlet and
ridge. Native shoreline colour and Water Info clipping worked as a
foundation, but the result stayed close to the plugin look and
still depended on zone and info-mesh settings.

NW03 recommended keeping native Water as the offshore ocean and
adding a custom nearshore layer. That recommendation was research,
not a shipped solver. The research note is still in
[NW03](NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md).

NW04 added a native-ocean beach wash on one straight beach. The
wash could advance, thin, retreat and leave wet sand. Limitations
included a pale film, a 28 cm minimum at full retreat, and no
inlet, rock or curve.

NW04.1 painted a sand-visible film on the beach material. The ocean
join remained a seam. A later stability fix stopped wash history
from rebuilding after a water-time jump.

NW05 found that the jagged dark horizon on NW01–NW04.1 was the
join between the tessellated ocean and the native far mesh at the
Water Zone edge. Raising the zone to 4 km and Water Info to 8192
cleaned low horizons, but cost about 1.1 GB process memory and
544 MB GPU memory versus NW01. 16384 caused a D3D12 out-of-memory
failure. NW05.1 left the review map at 2 km / 4096. An elevated
pale horizon band remained. These settings were never promoted.

Native Water lesson: a world larger than a few kilometres cannot
keep Water Info resolution without paying memory that grows with
the zone.

## SW01 stylised ocean

SW01 tested a simpler stylised ocean: custom Single Layer Water,
four sine waves, a 1 km near mesh and an undisplaced far plane. It
did not use Water Info textures. On the same RTX 4080 machine the
prototype measured about 4.29 ms median GPU, 78 draw calls and no
Water Info pass. The look was readable and cheap, with placeholder
island and boat art. SW01 was a comparison prototype, not the
chosen reference. v07Terrain remains the preferred visual
foundation.

## Later isolated reviews

v08 living coast refined v07 shoreline shading on an isolated map.
v08.1 then removed that custom beach wash so the water could meet
the sand through the existing surface and terrain. v08.2 recorded
that the remaining beach motion is unattenuated Gerstner coverage
of the gentle shelf. v08.3 then tested isolated depth fades on
that same wave model. v08.4 then tested a terrain-aware water
clip on that same wave model. v08.5 then tested whether native
Water queries and buoyancy can follow that same custom surface
while the custom lagoon stays visible. v08.6 then recorded the
untouched UE 5.9 Water system on an isolated island. v08.7 then
reviewed native shoreline configuration and native buoyancy on a
separate isolated map. v08.8 then retuned duplicated native
material instances and Gerstner assets on a copy of that island.
None of these maps replaced v07Terrain.
Details are in
[WaterLab v08 living coast](WATERLAB_V08_LIVING_COAST.md),
[WaterLab v08.1 simple beach](WATERLAB_V081_SIMPLE_BEACH.md),
[WaterLab v08.2 beach diagnostics](WATERLAB_V082_BEACH_DIAGNOSTICS.md),
[WaterLab v08.3 shallow waves](WATERLAB_V083_SHALLOW_WAVES.md),
[WaterLab v08.4 terrain boundary](WATERLAB_V084_TERRAIN_BOUNDARY.md),
[WaterLab v08.5 hybrid water](WATERLAB_V085_HYBRID_WATER.md),
[WaterLab v08.6 vanilla water](WATERLAB_V086_VANILLA_WATER.md),
[WaterLab v08.7 native water review](WATERLAB_V087_NATIVE_WATER_REVIEW.md)
and
[WaterLab v08.8 native water art](WATERLAB_V088_NATIVE_WATER_ART.md).

## Performance and memory lessons

- Do not scale a world-sized Water Info target with map extent.
- Keep rendering, gameplay queries and shoreline shading on one
  published wave clock.
- Capture and diagnostic folders can grow to many gigabytes. Keep
  the map and the findings; do not keep every still.
- Full editor rebuilds of historical WaterLabLagoon unity files
  have failed even when a single plugin module compiled. Compile
  the module that actually changed.

## Recovery

To inspect a retired map, check out the matching earlier commit in
a separate worktree. Do not regenerate retired maps over
v07Terrain.
