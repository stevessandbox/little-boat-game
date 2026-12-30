# Island Style Prototype 05: Fracture Variation

Replaces the fracture layout on the eight large formations of Prototype 04.
Content goes to `/Game/IslandStyle/Prototype05/`; sources and captures go to
`MyProject/Saved/IslandStyle/Prototype05/`. Earlier prototypes are read only.

## Steps

1. `python make_fine_fractures.py` writes the hairline crack and chip texture.
2. `blender --background --python-exit-code 1 --python build_fractures.py -- all`
   builds the formations. A comma-separated list rebuilds only some.
3. `python make_views.py` writes the shared viewpoints.
4. `.\run_rock05.ps1 -Mode Build` replaces the Prototype 05 folder, copies
   `L_ShelteredIsle_RockPolish` and swaps the large formations.
5. `.\run_rock05.ps1 -Mode Before` and `-Mode After` capture both maps.
6. `python make_comparisons.py` joins each pair.

## Tuning

- `STYLE` in `rock_fracture.py` sets, per formation, the number of dominant
  breaks, other major fractures, clusters, isolated cracks and a depth scale.
- Sizes live in `Fractured.best` and `Fractured.secondary`. The independent
  width and depth curves live in `Fractured.cut`. `build_fractures.py`
  subdivides nearby faces and cuts edges along each crease, then
  `Fractured.apply` presses the fractures into the mesh.
- `materials_rock05.py` patches the Prototype 04 shader. `FineAmount` controls
  the hairline detail and `CavityStrength` the interior shading.
- Vertex data keeps the Prototype 04 layout. Small rocks stay on Prototype 04.
