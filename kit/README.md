# The Designer Kit — content-creation baseline

This repository is the **baseline asset library and tooling** for all of our graphical content work:
films, stills, prototypes. It is the permanent, private store; render jobs run on the public farm
repo and fetch assets from upstream CC0 sources at build time (nothing private is ever pushed there).

## Layout

```
kit/manifest.json    curated catalog: {type, id, res} entries (hdri | textures | models)
kit/fetch_kit.py    md5-verified downloader (Poly Haven API + CDN), resumable, paced
kit/optimize.py     scans -> film-scale _lite.glb (decimate + capped textures)
kit/LICENSES.md     licenses and sources
assets/hdri/<id>/   environment maps (.hdr, 2k-4k)
assets/textures/<id>/  PBR sets: diffuse.jpg, nor.jpg (OpenGL), rough.jpg, ao.jpg, height.jpg (when upstream provides a displacement map)
assets/models/<id>/   raw scan (.gltf + textures + .bin) and optimized <id>_lite.glb
assets/manifest.json  fetched-asset records (md5, size, license)
```

## Curated set (v1)

- **HDRIs** — night city (cobblestone_street_night, courtyard_night, dresden_station_night,
  hansaplatz 4k), ruins/overcast (abandoned_waterworks, abandoned_construction), sunsets
  (industrial_sunset 4k, grasslands_sunset).
- **PBR textures** — asphalt_01 (streets), concrete (floor/wall/debris for ruins, shelters, lobbies),
  brown/dark planks (roofs, crates, decks), bark, bi_stretch fabric (tarps, canopies),
  corrugated iron, metal plate, rusting metal (mechs), gravel, worn tiles;
  terrain detail at 1k with height maps (rock_face_03, dark_rock_02, rocks_ground_04, sandy_gravel_02,
  snow_02, ganges_river_pebbles) for slope-weighted detail over satellite colour.
- **Natural models** — island & quiver trees, fir saplings, dead trunks, shrubs (searsia),
  weeds (dandelion, celandine), dry branches, boulders and coast rocks — each with an
  optimized `_lite.glb` (≤45k tris, ≤1k textures).

## Using it in a project

The project code (see `cityfilm/assets.py` in the film repo) does the adaptation — never a raw dump:

```python
from cityfilm import assets as A
mat = A.pbr('street_asphalt', 'asphalt_01', uv_scale=3.2, rough=0.62)   # PBR material, metre UVs
A.hdri_world(scene, 'cobblestone_street_night', strength=0.55)          # IBL + backdrop
A.tree(coll, rng, x, y, height=7.0, kind='pine')                        # natural instanced tree
A.rock / A.bush / A.scatter(...)                                         # scatter helpers
```

Rules of engagement, per the kit's purpose:

1. **Adapt, don't dump** — every asset enters a project through a tailored wrapper (scale, UV, tint,
   roughness re-mapped to the scene's lighting budget) and degrades gracefully to the procedural
   fallback if the kit is absent.
2. One material instance per name; instanced data-linked models; keep scenes light.
3. 2k textures and HDRIs by default (4k only for backdrops seen full-frame) — render budget first.
4. Verify md5s; re-fetch on upstream change; record everything in the manifest.
5. Optimize scans to film scale before use (`kit/optimize.py`); never render raw 1M-tri meshes.
