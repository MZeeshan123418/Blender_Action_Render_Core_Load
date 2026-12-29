# Production Quality Gates

Projects advance only when each gate has evidence. Tailor numeric thresholds to the project, document exceptions and obtain approval.

## Gate 0 — Scope and research
- Approved project brief, audience, outcome, runtime and delivery specification.
- Factual claims trace to reliable sources; uncertainty/simplifications are labeled.
- Every asset has exact license and redistribution evidence.
- Confidentiality and publication boundaries are explicit.

## Gate 1 — Visual development
- Visual thesis, reference analysis, visual bible and color script exist.
- Character/environment scale, shape language, camera grammar, materials, lighting and motion are defined.
- Storyboard/animatic communicates intent and pacing.
- No hidden design decisions remain disguised as placeholders.

## Gate 2 — Vertical slice
- Representative shot includes intended camera, model, rig, materials, lighting, FX and sound intent.
- Close/mid/wide views meet the craft bar.
- Geometry and animation survive camera, movement and lighting.
- Render time and memory measured on target hardware/runner.
- Director approves visual/technical direction before scale-out.

## Gate 3 — Asset lock
- Every used asset records creator, source, exact license, checksum and transformation history.
- Original is preserved; adapted variants are versioned.
- No broken dependencies, missing textures, wrong normal conventions or unsafe files.
- Assets fit scene scale, style and quality; required attribution retained.

## Gate 4 — Shot production
- Planned shots built/rendered with deterministic settings and known seeds.
- No missing/duplicate frame ranges, corrupt outputs or silent render failures.
- Chunk frame range, FPS, dimensions, codec and checksum validated.
- Outputs correspond to the intended scene, commit and render settings.
- Contact sheets and representative full-resolution stills reviewed.

## Gate 5 — Picture, sound and color
- Edit order/runtime match approved plan; no gaps, overlaps, accidental black frames or broken fades.
- Color/exposure and materials are consistent across cuts.
- Dialogue intelligible; SFX/music balanced; transitions clean; loudness/peaks meet brief.
- Captions match transcript and timing.
- Titles, credits, graphics and safe margins reviewed.

## Gate 6 — Technical delivery
- Master plays end-to-end and passes ffprobe/metadata checks.
- Codec, dimensions, FPS, pixel format, duration and audio layout match brief.
- Final render reviewed at intended playback size and rate.
- No corrupt packets, missing frames, unwanted overlays or watermarks.
- Project source/build reproducible from documented refs and commands.

## Gate 7 — Release clearance
- Director approves the actual final master.
- Rights, attribution, private data, metadata and third-party content cleared.
- Public export audited for source leakage and private visual material.
- Masters, captions, stems, source versions and QA evidence archived.


## Mandatory creative approval rules
- Gate 1 is incomplete without an annotated reference board, visual thesis with anti-patterns, color script and world/character design system.
- Gate 2 requires a timed animatic and cold-viewer comprehension check; attractive stills are not an animatic.
- Gate 2's vertical slice tests the hardest representative character/prop action, hero close/medium, wide context, lighting/material response and actual delivery framing. Review at thumbnail, playback and final resolution. No scale-out below production-ready.
- Gate 4 requires a shot card for every render unit and continuity ledger for character, prop, geography, environment and motif state.
- Gate 5 includes full-speed edit and sound review. Narration must correspond to the dramatic meaning of the image.
- Gate 6 requires review of the exact decoded final master, not only source frames or chunks.
- Gate 7 requires explicit picture, sound, factual, rights and publication approvals.
  
## Defect severity
Blockers stop production/release. Major defects require correction before advancing a gate. Minor defects are tracked and may be accepted only by the responsible reviewer. Notes are optional. Record evidence, cause, owner and retest; do not merely record the symptom.


## Creative review preview
The manual `creative-review-preview` workflow builds a selected set of shots (default: S03, S09a, S12, S15, S16 and S17) and uploads a contact sheet plus representative QA stills. It is intended for early visual review after the workflow is available in the default branch. A preview pack is not a full-speed sequence or creative approval; reviewers must inspect performance, edit, sound and continuity separately.
