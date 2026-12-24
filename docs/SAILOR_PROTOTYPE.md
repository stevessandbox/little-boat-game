# Procedural sailor prototype 0.2

Isolated visual experiment for a stylised low-poly sailor. It does not change
WaterLab maps, water, boat, shoreline or world systems.

## Documentation versus code

The required WaterLab documents currently describe experimental v0.6A as the
active water stage. Git HEAD is `4dca1b9` (`WaterLab v0.5`). The v0.6A source,
docs and content are present as uncommitted work. That discrepancy does not
block this prototype. No character system existed in those documents or in the
project source before this plugin.

`MyProject.uproject` lists ModelingToolsEditorMode. WaterLab and SailorPrototype
are project plugins enabled by default.

## What exists

- Runtime plugin: `MyProject/Plugins/SailorPrototype`
- Mesh builder: `FSailorMeshBuilder`
- Inspection actor: `ASailorCharacterActor`
- Studio actor: `ASailorStudioActor`
- Map generator: `MyProject/Tools/SailorPrototype/build_sailor_lab.py`
- Capture script: `MyProject/Tools/SailorPrototype/capture_sailor.py`
- Saved map: `/Game/SailorPrototype/L_SailorPrototype`

The character faces +X, with feet at Z=0, in centimetres. Parts stay separate:
body, head, shirt, trousers, boots, belt and accessories. That split is only a
modularity seam. Skeletons, clothing swaps, hair sets, armour and equipment are
not implemented.

## Geometry

The mesh is generated in C++ from shaped rings and reusable lofts. Cross-sections
use independent width and depth, plus front, back and side scales. Garment rings
can also carry circumferential folds. Collar flaps, hair locks and the cap brim
use hanging or profile rings rather than extra primitive stacks. Limbs follow
short paths. Caps, ellipsoids and a small box are used only where a closed
volume is needed. Vertices are not stored as hardcoded dumps.

0.2 retargets the figure toward a shorter stylised silhouette: larger head,
broader shoulders, narrower waist, wider hips and shorter legs. The shirt is a
looser loft with chest volume and fold modulation. The navy collar is a separate
layer with a back flap, shoulder pieces and a front V. The neckerchief sits over
that opening. Trousers are looser through the seat and thigh, then taper toward
the boot. Boots have a folded cuff, thicker sole, heel and a longer toe. Hands
have a wrist transition, flatter palm, fingers and thumb. The head has a
stronger jaw, larger eyes, a more projected nose, side hair and a cap with brim,
band and button.

Loft winding was corrected so generated normals face outward. Each part
recalculates smooth normals after assembly. The inspection material reads vertex
colour.

Latest generated count: **4696 triangles**.

## Inspection

Open `/Game/SailorPrototype/L_SailorPrototype` and use the Front, Side,
ThreeQuarter, Back and Face cameras. Launch notes are in
[Tools/SailorPrototype/README.md](../MyProject/Tools/SailorPrototype/README.md).

Commandlet SceneCapture currently draws the procedural sailor and studio, and
does not draw ordinary static-mesh studio props. The studio is therefore also
procedural.

Rear inspection lights now face the back of the character. Key-light shadows
are off in the inspection map so the front and face stay readable in commandlet
captures.

Captures are written to `MyProject/Saved/SailorPrototype/`.

## Limits

- No skeleton, animation, customisation UI, cloth, combat or AI.
- Hands, face and clothing are still procedural approximations.
- The shirt, trousers and boots do not yet match the reference garment
  construction. Folds, collar scale, neckerchief tails and boot toes remain
  weak.
- The head is still closer to a smooth stylised volume than the reference face.
- Visual success is not implied by compilation or mesh generation. The current
  figure is closer to the 0.2 reference than 0.1, and still needs art review
  for silhouette, facial appeal and clothing shape.
