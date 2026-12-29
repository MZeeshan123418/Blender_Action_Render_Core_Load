# Public Asset Manifest Contract

The public render kit is a curated, redistributable subset. Its source catalog is `kit/manifest.json`; its generated inventory is `assets/manifest.json` inside the render workspace.

## Per-source asset record

The generated record contains:
- stable type/ID and requested resolution;
- original source name/ID and canonical page URL;
- source creator/author data returned by Poly Haven's official `/info/{id}` endpoint;
- license name and license URL;
- upstream file MD5 values from `/files/{id}`;
- all downloaded files, file sizes and maps;
- derived model files as a separately recorded set;
- Git blob SHA-1 values recalculated after optimization.

The source checksum (MD5) verifies provider downloads; the Git blob hash verifies the exact bytes in the prepared production cache. They are separate checks.

## Complete inventory

`files` is the full set of source and derived files for an asset. `source_files` and `derived_files` partition it. License documents, where included, are listed under `license_files` and are hashed but are not part of the asset payload.

Run `scripts/pipeline/sync_asset_manifest.py` after any download, optimization or file edit. Run `scripts/pipeline/validate_asset_manifest.py --assets assets --catalog kit/manifest.json` before production. CI and render preparation perform the validation automatically.

## Licensing

Only use entries whose license and source are recorded. The public profile is the current Poly Haven CC0 asset set; it does not include the source website's logo, branding, copy or user-submitted renders. A new source must be reviewed independently.
