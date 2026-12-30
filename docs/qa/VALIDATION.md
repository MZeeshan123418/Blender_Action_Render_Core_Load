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


## Creative contract validation
The project must also pass `scripts/pipeline/validate_creative.py`. This checks that:
- every render-unit ID has exactly one substantive shot card and no extra cards;
- shot purpose, visual hierarchy, staging, lens/move, action beats, entry/exit continuity, sound and acceptance evidence are complete;
- narration IDs and cue timings agree between timeline, shot cards and narration manifest;
- timeline rows are contiguous, valid and match the declared runtime;
- all shot IDs are implemented by a discoverable scene builder;
- character, prop, location and motif continuity records include the essential transfers and states.

These checks prove documentation and data consistency; they do **not** prove that the images look good. The required visual ladder remains: Blender build, preview render, contact sheet, full-speed playback, adjacent-shot continuity review, human scorecard and signed approval. Status must remain `development_prototype` until the corresponding evidence exists.


## Creative acceptance and production status
Every render-unit ID must have exactly one card in timeline order. The card must contain a meaningful purpose, audience-facing goal, obstacle, visible change, three visual reads, foreground/midground/background/negative-space plan, motivated camera, at least three strictly increasing action beats, continuity in/out, light/sound/props, failure modes and acceptance checks.

Creative validators can test the completeness and consistency of this data. They cannot evaluate whether the staging is moving, the design is original, a character is sympathetic, a shot feels appropriately paced, or the cut is emotionally earned. Those questions require actual image/playback review.

Project status must remain `development_prototype` until an actual preview has been reviewed. `final_master_approved` is not an automated job state; it requires signed human picture, sound, factual, rights and technical approvals for the exact delivery file.


## Reproducible visual review pack
After the creative-quality branch is reviewed and its workflow is available in the default branch, run `Actions → creative-review-preview → Run workflow`. Start with `S03,S09a,S12,S15,S16,S17`: relationship/staging, seven-year continuity, one-shot planting, market prop ownership, generational handoff and finale.

The workflow validates the project and creative contract, checks selected IDs, fetches the public-safe asset kit, uses the pinned Blender installer, builds each selected scene and renders 3 or 5 evenly spaced QA stills. It uploads a contact sheet, stills and a provenance manifest. This is a **preview review pack**, not a final render or visual approval. Reviewers must inspect the images and play the resulting scenes at full speed; the manifest records the limitations.


## Motion / physics validation
CI runs `scripts/pipeline/validate_motion.py` to check one motion contract per render unit, registered motion modes, declared domain and boundary policies, causal interactions, pending-review status and seconds-based source conventions. A passing contract is not a collision test.

The manual `creative-review-preview` workflow runs two Blender-side probes:
- `physics-probe.json` and its blend file: a simple rigid-body drop is baked and replayed in non-sequential frame order. This verifies the Blender rigid-body world/cache path in isolation, not S07 debris.
- Per-shot `*-motion.json`: evaluated scene/object bounds and transform speed/acceleration are sampled across the shot. This reports observed AABBs; reviewers must compare them with the authored semantic domains and inspect contact pairs.

Neither probe detects all penetrations, foot sliding, hand/prop misalignment, fluid realism or artistic quality. Full-speed playback and human review remain mandatory.
