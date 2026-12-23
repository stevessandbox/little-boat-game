# Environment research findings: an original stylized ocean

**Project:** Little Boat Game · Unreal Engine 5.9  
**Date:** 23 December 2026  
**Status:** Research and proposed experiments. No in-engine results yet.  
**Companion brief:** [Water Rendering Study](WATER_RENDERING_STUDY.md)

## Recommendation

Build one playable lagoon before expanding to an archipelago. Use it to answer
two questions: can we achieve the visual quality we admire in *Atlas Ocean*
from our gameplay camera, and can we produce a second location with the same
tools and a distinct identity?

The water study identifies depth, reflections and restrained motion as the
first things to prove. The main finding from reviewing the reference is that
**the seabed and the camera belong in that first experiment**. From above,
much of what reads as water colour and detail is visible through the surface.
A shader tested over a featureless floor would tell us too little.

For this project, self-reliance means we author and maintain the art, materials,
generation rules and boat interactions. We can use Unreal's renderer and native
tools, Blender and local scripts without depending on purchased environment
packs, proprietary ocean middleware or assets from the reference game.

## What the reference shows

The [original developer post](https://www.reddit.com/r/IndieDev/comments/1ynvxq3/making_a_game_about_sailing_fishing_and_cooking/)
links to [Sea Corsairs' Atlas Ocean](https://store.steampowered.com/app/5793910/Atlas_Ocean/).
The following observations come from its public gameplay images. They are
not evidence of which engine, shaders or simulation the developer uses.

- **[Daylight lagoon](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/5793910/e880725210eb9f7fc506d1ab0ff2151e19ef2ec8/ss_e880725210eb9f7fc506d1ab0ff2151e19ef2ec8.1920x1080.jpg):**
  Pale sand, muted turquoise shallows and darker blue patches form broad
  shapes. Submerged plants and rocks appear in clusters with quiet water
  between them. The small, dark hull stands out against a light background.
- **[Darker open water](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/5793910/954cd7e092c592df570ff5a655c11cbf40e962df/ss_954cd7e092c592df570ff5a655c11cbf40e962df.1920x1080.jpg):**
  Broken highlights are much more prominent against dark water. A setting
  that looks subtle in bright shallows could overwhelm the boat elsewhere.
- **[Underwater view](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/5793910/c8246eb56344e9b0c4b85f4d0b09d6bab7e6fbbb/ss_c8246eb56344e9b0c4b85f4d0b09d6bab7e6fbbb.1920x1080.jpg):**
  Simple silhouettes, long shadows and a small pool of warm light establish
  depth. This is useful art direction, not a requirement to implement diving.

For our own coast, start with faceted silhouettes, a limited palette, warm
sunlit land and cooler water. Leave space around the sailing route. Design
our own geography, vegetation, architecture and landmarks. Judge the result
by how clearly the player can read the scene, not by matching a screenshot
pixel for pixel.

## Unreal findings and technical choices

The [project descriptor](../MyProject/MyProject.uproject) targets UE 5.9 and
does not explicitly enable the Water plugin. The [renderer configuration](../MyProject/Config/DefaultEngine.ini)
selects DX12, Substrate, Lumen GI and reflections, and Virtual Shadow Maps.
These are configured capabilities, not a performance measurement.

1. **Start with a simple mesh and our own material.** Use the
   [Substrate SingleLayerWater BSDF](https://dev.epicgames.com/documentation/unreal-engine/overview-of-substrate-materials-in-unreal-engine?lang=en-US).
   Tune [absorption and scattering](https://dev.epicgames.com/documentation/en-us/unreal-engine/single-layer-water-shading-model-in-unreal-engine)
   over real underwater geometry. Compare light sand and dark rock at the
   same depth before adding an artistic colour gradient or extra Fresnel term.
2. **Test reflections from two angles.** Epic documents that
   [Lumen forces mirror reflections on Single Layer Water](https://dev.epicgames.com/documentation/unreal-engine/lumen-global-illumination-and-reflections-in-unreal-engine?lang=en-US).
   Do not count on roughness alone to blur reflected shapes. Compare a flat
   surface with gently animated normals at gameplay height and near the
   horizon. Check the dock reflection as it moves off screen.
3. **Separate ripples from boat motion.** Use two subtle, differently scaled
   normal patterns for fine detail and reduce their strength at distance.
   If larger swells are needed, drive visible displacement and boat height
   queries from the same wave parameters and clock. Keep fine ripples out of
   the buoyancy calculation.
4. **Defer large-world infrastructure.** When the lagoon needs a continuous
   horizon or physical buoyancy, compare Unreal's [water meshing](https://dev.epicgames.com/documentation/en-us/unreal-engine/water-meshing-system-and-surface-rendering-in-unreal-engine),
   [Gerstner waves](https://dev.epicgames.com/documentation/unreal-engine/simulating-waves-using-the-water-waves-asset-in-unreal-engine?lang=en-US)
   and [buoyancy component](https://dev.epicgames.com/documentation/en-us/unreal-engine/water-buoyancy-component-in-unreal-engine)
   against the prototype. Check for a visible transition to the far mesh and
   for disagreement between the hull and surface before committing.

## First experiment: a 100 × 100 metre water laboratory

Choose a provisional gameplay camera and save its height, pitch and field of
view. Add a lower camera for reflection checks and an overhead view for depth
checks. Fix sun direction, sky, exposure and resolution across comparisons.

Sculpt a sand shelf sloping into a deep channel. Repeat the same rock and
plant at measured depths, add a dock post for reflections and place a
boat-sized proxy on the route. Use these **starting targets**, not measured
values from *Atlas Ocean*:

- **0–1 m:** Sand texture and small objects remain clearly visible.
- **1–3 m:** Plants and rocks retain identifiable shapes and colour.
- **3–6 m:** Colour and contrast fade progressively.
- **6–12 m:** Only broad silhouettes remain.
- **Beyond 12 m:** The seabed no longer draws attention.

Capture the same short sailing route after each change: first the still
surface, then depth tuning, reflection breakup and finally motion. Change
one variable at a time. If the boat disappears against the bottom, compare
seabed contrast and lighting before making the whole ocean more opaque.

## From one lagoon to a reusable production process

### 1. Handcraft the first island

Use Blender or Unreal Modeling Mode to create a small original kit. A starting
scope is six rock forms, four trees, five ground-cover variants, four aquatic
plants, three reef forms, five shoreline props, a modular dock and one coastal
building. Share a palette and use vertex colours, scale and rotation for
variation. Keep editable source assets alongside the import workflow.

Shape sandbanks, shelves and the channel by hand. Establish the landmark and
the boat's approach before scattering smaller details. Add foam and restrained
caustics only where they improve the shoreline or help reveal depth.

### 2. Make the environment respond together

Use one environment controller for sunlight, sky, clouds, fog, exposure and
wind. Start with daylight and low sun. Check that water, vegetation and sails
agree on wind direction. Add hull disturbance, a speed-dependent bow wave and
a fading wake. Check the boat at rest, accelerating, turning and stopping.

### 3. Automate the repeatable parts

Turn successful placement decisions into editor-time [Unreal PCG rules](https://dev.epicgames.com/documentation/en-us/unreal-engine/procedural-content-generation-framework-node-reference-in-unreal-engine).
Filter rocks by slope, land plants by elevation, seagrass by water depth and
reef clusters by proximity to submerged formations. Reserve exclusion areas
for routes, docks and sightlines. Save seeds, input masks and presets so the
scene can be regenerated without overwriting hand-placed landmarks.

Use Blender Geometry Nodes or local Python scripts for repeated asset tasks
once the manual workflow is understood. Prove reuse by building a second,
visually distinct inlet with the same kit before expanding the world.

## How we will judge quality

Compare stills and moving footage at similar camera angles and boat sizes.
Keep the reference captures, project settings, build, hardware and GPU
timings together for each review. A successful prototype should demonstrate:

- The boat and a navigable channel are easy to identify without UI markers.
- The seabed fades gradually without obvious colour bands or abrupt cutoffs.
- Reflections respond to angle without distracting shimmer, popping or tiling.
- The hull stays in contact with the visible surface and its wake dissipates.
- Daylight and low sun preserve the boat silhouette and the island's identity.
- The scene meets an agreed performance target. Start with **1080p at 60 fps**
  (16.7 ms per frame) as a provisional goal; select test hardware and quality
  settings before treating it as a pass/fail requirement.

The first decision is whether the lagoon holds up in motion from the intended
camera. The second is whether we can reproduce that quality elsewhere without
rebuilding the materials or purchasing new assets. Until both are tested,
visual parity and production independence remain goals, not findings.
