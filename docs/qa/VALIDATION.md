# Validation and Quality Assurance

## Automated
- Validate `production/project.json` against the published schema.
- Validate shot IDs and chunk plan bounds before matrix expansion.
- Run Python unit tests and static syntax checks.
- Build a representative scene in headless Blender.
- Render a short preview range.
- Verify encoded frame count, dimensions, FPS, codec, pixel format and file integrity with ffprobe.
- Verify exact chunk coverage: no holes, overlap or duplicates.
- Verify final master frame count, dimensions, FPS, duration, streams and decodeability with `scripts/pipeline/verify_master.py`.

## Visual
- Contact sheet: sequence rhythm, screen direction, palette, scale and continuity.
- Full-resolution stills: silhouette, topology, UV seams, material response, lighting, text and FX.
- Playback: animation spacing, camera motion, motion blur, transitions, audio sync, pacing and titles.
- Scientific/educational: label/units, readability and factual correctness.
- Compare with the brief and visual bible; record defects and corrective actions.

## Evidence labels

Use exact labels:
- **Not run** — no test was executed.
- **Static pass** — schema, syntax or unit checks passed.
- **Blender build pass** — scene generation succeeded in the declared Blender version.
- **Preview reviewed** — actual frames/playback were inspected.
- **Final QA pass** — full assembled delivery and required technical/creative checks passed.

A workflow success badge is not a visual-review result.
