# Designer Kit — licenses & sources

All assets in this kit are **CC0 1.0 (public domain)** — free for any use, commercial included,
no attribution required (given anyway as good practice).

| Source | URL | License | What we use |
|---|---|---|---|
| Poly Haven | https://polyhaven.com | CC0 | HDRIs (night streets, ruins, sunsets), PBR texture sets, natural models (trees, plants, rocks) |

## Per-asset record

Every downloaded asset is tracked in `assets/manifest.json`: id, type, files, md5 checksums,
size, license, source. `kit/fetch_kit.py` verifies each md5 at download time and skips
already-verified files on re-runs. `kit/optimize.py` produces the film-scale `_lite.glb`
versions (decimated meshes, capped textures) — raw source files are left untouched.

## Adding sources

New free sources worth integrating (checked, not yet used): ambientCG (CC0 textures; direct
downloads), Kenney (CC0 stylized kits; site blocks headless fetch here), Quaternius (CC0 packs;
download gated by donation modal). When a source serves headless clients reliably, add entries to
`kit/manifest.json` and a getter in `kit/fetch_kit.py`.

## Rules

- **Never** commit licensed/restricted assets. If license ≠ CC0-compatible, it does not enter the kit.
- Assets are never distributed through the public render repo — CI re-fetches them from upstream.
