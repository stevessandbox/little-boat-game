# Water Rendering Study --- Atlas Ocean Reference

**Project:** Little Boat Game (UE5)\
**Status:** Exploration brief\
**Purpose:** Record a visual and technical direction for investigating
attractive, transparent, reflective stylized water.

------------------------------------------------------------------------

## 1. Why this study exists

The water in *Atlas Ocean* stood out as a particularly strong visual
reference. Its appeal is not just that the surface is blue or has
animated waves. The water appears to communicate depth, reflect the
surrounding world, and change character as the camera and environment
move.

We do not yet have a verified technical breakdown of how *Atlas Ocean*
renders its water. The techniques below are therefore **our proposed
approach to reproducing the visual qualities**, not claims about the
game's actual implementation.

The goal is to make the ocean a defining part of the game's atmosphere
rather than a background surface.

## 2. Visual qualities to investigate

### 2.1 Transparency and perceived depth

-   Shallow water should allow the seabed to remain visible.
-   The seabed should become progressively less visible as the water
    gets deeper.
-   Water colour should respond to depth rather than use one uniform
    tint.
-   The transition from shallow turquoise to deeper blue should feel
    gradual and natural.

### 2.2 Reflections

-   The surface should reflect the sky and nearby environment.
-   Reflections should vary with viewing angle.
-   Ripples and waves should gently distort reflected shapes.
-   Reflections should remain attractive without making the water look
    like a perfect mirror.

### 2.3 Surface movement

-   Use layered, subtle wave movement rather than relying on large
    dramatic waves.
-   Small-scale ripples should break up reflections and give the surface
    life.
-   Wave movement should feel coherent across the visible water area.
-   The water should remain readable and calm enough to support the
    intended atmosphere.

### 2.4 Lighting and underwater appearance

-   Investigate sunlight patterns and soft underwater light variation.
-   Consider restrained caustic-style patterns on visible seabeds.
-   Shorelines may use subtle foam or lighter edge treatment.
-   Avoid excessive effects that make the water look noisy or overly
    tropical.

## 3. UE5 techniques worth investigating

These are candidate tools and techniques, not a final implementation
decision.

### 3.1 Single Layer Water shading model

Unreal Engine's **Single Layer Water** shading model is a strong
starting point for investigation. It is designed to support
water-specific effects including scattering, absorption, reflection,
refraction and shadowing while avoiding some limitations of ordinary
translucent materials.

Documentation:\
https://dev.epicgames.com/documentation/en-us/unreal-engine/single-layer-water-shading-model-in-unreal-engine

Questions to test:

-   Can it provide the desired shallow-water transparency and depth
    colour?
-   How well does it reflect the sky and nearby geometry?
-   What are its performance and setup implications for our intended
    camera and world scale?
-   Does it work cleanly with the seabed and shoreline approach we
    choose?

### 3.2 Fresnel and environment reflections

A Fresnel response makes the surface more reflective at shallow viewing
angles and less reflective when viewed more directly. This is an
important visual cue for water.

Investigate how the chosen material and reflection setup behave:

-   Looking down into shallow water.
-   Looking across the surface toward the horizon.
-   Looking at the water near the boat.
-   Looking at reflected islands, sky and other nearby objects.

Do not add a separate Fresnel effect blindly if the selected water
shading model already provides the required response.

### 3.3 Depth-based colour and absorption

Use water depth as an input to colour and visibility:

-   Shallow water: brighter, clearer, more turquoise; seabed visible.
-   Intermediate depth: stronger blue-green colour; seabed detail fades.
-   Deep water: darker and richer blue; seabed no longer visible.

The exact palette should be tuned to the game's art direction and
lighting, not copied from a generic tropical-water preset.

### 3.4 Wave normals and animation

Layered animated normal patterns are a candidate way to create small
ripples and distort reflections. Large-scale wave displacement may be
added if needed, but should not be the first thing we optimize.

Test:

-   Wave scale and direction.
-   Animation speed.
-   Normal intensity.
-   Whether multiple wave layers create natural variation or visual
    interference.
-   Whether the boat's motion and wake can integrate with the surface.

### 3.5 Shoreline and underwater details

Potential finishing elements:

-   Restrained shoreline foam.
-   Soft shallow-water gradients around beaches and rocks.
-   Subtle underwater light patterns.
-   A gradual transition between water depths.
-   Boat wake and local disturbance around the hull.

These should be added only after the base water material reads well.

UE5 Water System documentation:\
https://dev.epicgames.com/documentation/en-us/unreal-engine/water-system-in-unreal-engine

## 4. First prototype: isolated water study

Do not begin by building a complete ocean world. Create a small,
controlled test scene that makes it easy to judge the water.

### Required test layout

1.  A shallow area with a clearly visible seabed.
2.  A gradual transition into intermediate depth.
3.  A deep-water area where the seabed disappears.
4.  A few submerged objects or terrain features to judge transparency
    and refraction.
5.  A simple nearby object or small boat to judge reflections and
    surface scale.
6.  A consistent sky and lighting setup.

### Initial acceptance criteria

The prototype should demonstrate:

-   A convincing shallow-to-deep colour transition.
-   Visible seabed detail in shallow water.
-   Environment reflections that respond convincingly to viewing angle.
-   Reflections that are gently distorted by surface movement.
-   Calm, coherent animation without distracting repetition.
-   A visual result that works from the intended gameplay camera, not
    only from a carefully staged close-up.

## 5. Suggested iteration order

Keep the experiment incremental so we can identify which features
actually contribute to the result.

1.  **Base surface:** establish the water material, colour and lighting.
2.  **Depth:** introduce depth-based colour and seabed visibility.
3.  **Reflections:** tune environment reflections and viewing-angle
    response.
4.  **Movement:** add subtle wave and ripple animation.
5.  **Shoreline:** add foam and shallow-water edge treatment where
    needed.
6.  **Boat interaction:** introduce a boat, then investigate wakes and
    local surface disturbance.
7.  **Atmosphere:** evaluate the result under different lighting and
    weather conditions.

At each stage, capture screenshots from the same camera positions so
changes can be compared fairly.

## 6. Art-direction guardrails

-   Prioritize attractive, legible water over maximum physical realism.
-   Preserve the intended stylized visual identity of the game.
-   Avoid excessive specular highlights, noisy normal maps or overly
    strong refraction.
-   Do not make the whole ocean uniformly turquoise.
-   Keep the surface calm enough to support exploration and quiet
    atmosphere.
-   Ensure the water works with the boat, islands, sky and lighting as
    one coherent scene.

## 7. Open questions

-   Should the ocean be mostly calm, with stronger conditions reserved
    for weather events?
-   How much of the seabed should be visible, and in which environments?
-   Should shallow-water colour be driven primarily by depth, seabed
    material, or a combination?
-   Which UE5 water approach gives us the best balance of visual
    quality, control and performance?
-   How should water interact visually with the boat and its wake?
-   How should the water respond to different times of day and weather?

These questions should be answered through the prototype rather than
settled in advance.

## 8. Reference and research links

-   Atlas Ocean Reddit post:\
    https://www.reddit.com/r/IndieDev/comments/1ynvxq3/making_a_game_about_sailing_fishing_and_cooking/
-   Unreal Engine --- Single Layer Water shading model:\
    https://dev.epicgames.com/documentation/en-us/unreal-engine/single-layer-water-shading-model-in-unreal-engine
-   Unreal Engine --- Water System:\
    https://dev.epicgames.com/documentation/en-us/unreal-engine/water-system-in-unreal-engine

------------------------------------------------------------------------

**Current recommendation:** Build the isolated water study before
committing to a full ocean environment. Treat transparency, reflections,
depth colour and restrained surface movement as the core qualities to
prove first.
