# Public Kit Acquisition Policy

The renderer's public asset profile is curated and limited to content cleared for redistribution. Current profile: Poly Haven HDRIs, PBR textures and natural models under its CC0 asset policy.

## Source API

Use the official Poly Haven API:
- `GET https://api.polyhaven.com/info/{id}` for canonical asset metadata and a current `files_hash`.
- `GET https://api.polyhaven.com/files/{id}` for available downloads, sizes and provider MD5 values.
- Canonical public page: `https://polyhaven.com/a/{id}`.

The downloader queries the live metadata, downloads only requested formats/resolutions and verifies every byte stream against the provider MD5. Existing files are retained only when their MD5 still matches. Failed acquisition does not delete the last known good manifest record.

## Pipeline

1. Maintain the curated ID/resolution list in `kit/manifest.json`.
2. Run `python3 kit/fetch_kit.py --out assets`.
3. Optimize with Blender only when the project profile requires derived models:
   `blender -b --factory-startup -P kit/optimize.py -- --assets assets --max-tris 45000 --max-tex 1024 --force`.
4. Run `python3 scripts/pipeline/sync_asset_manifest.py --assets assets`.
5. Run `python3 scripts/pipeline/validate_asset_manifest.py --assets assets --catalog kit/manifest.json`.
6. Inspect representative assets under the target camera and lighting before using them.

The public cache key also includes the current remote `files_hash` values from Poly Haven so changed upstream payloads invalidate prepared assets.

## Restrictions

Do not add private Blender-Store files, non-redistributable assets, copied branding, source website content or credentials here. Never bypass logins, payment, platform restrictions, source API policies or license terms.
