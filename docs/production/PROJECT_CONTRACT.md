# Project Contract

The renderer supports a common render-unit pipeline for narrative animation, cartoons, game cinematics, explainers, documentary visualization, motion graphics and scientific simulations. Each project declares its format and content logic; the renderer does not assume every project is a feature film.

## Project root

```
production/project.json        machine-readable project metadata
production/                     briefs, visual bible, source register and shot/unit cards
film/                           timeline, screenplay, narration (Seeds of Ash example)
cityfilm/                       existing procedural Seeds of Ash scene builder
scripts/                        project-specific unit builders and other commands
assets/                         public-safe assets only; normally generated/cached
build/                          ignored working outputs
```

## Project manifest

`production/project.json` declares a stable ID/title, format, frame rate, resolution, render engine, timeline module, builder entry point and deliverables. The accompanying JSON Schema validates the structural contract. A real project also keeps a project brief, visual bible, source register, render-unit cards and quality-gate evidence.

## Timeline contract

The planner and chunk verifier import the module named by `timeline_module` in `production/project.json`. A conforming module exposes:

- `FPS`: integer numerator used by Blender RenderSettings.
- `FPS_BASE`: positive numeric Blender frame-rate base, default `1.0`. Effective playback rate is `FPS / FPS_BASE` (for example, `24 / 1.001 = 24000/1001`). The project manifest declares both `frame_rate` and `frame_rate_base`.
- `UNITS`: preferred ordered list of render-unit records whose first item is a unique, safe unit ID. For legacy narrative projects, `SHOTS` is accepted as an alias.
- `layout()`: ordered rows shaped as `(id, kind, start_seconds, duration_seconds, cues, group, description)`.

Renderable `kind` values are `shot`, `unit`, `segment`, `simulation` and `scene`. Non-rendered editorial events may use `title` or `credits`. Durations from `layout()` are authoritative; do not infer them from minimum shot lengths or narration metadata independently.

For backward compatibility, the matrix field and workflow input are still named `shot` / `shots`. They now represent **render-unit IDs**. New projects should document their IDs as units or segments.

## Builder contract

The builder named by `builder.entrypoint` is project-specific. It must accept the selected render-unit ID followed by `--out build` and deterministically write a Blender scene to:

`build/shots/<UNIT_ID>.blend`

The folder name is a compatibility convention for the existing farm; it does not restrict the content format. A cartoon scene, lesson segment or scientific simulation unit may use the same output contract. The current `scripts/build_shot.py` is specific to the cityfilm example and must not be reused as a generic builder.

## Assembly contract

The current assembler consumes the common `layout()` contract, encoded unit chunks and project metadata:
- `master.width`, `master.height` and `master.fit` define the final canvas and contain/cover behavior;
- `master.grading` optionally declares contrast, saturation, brightness and grain. The default is neutral; the assembler must not impose a cinematic grade, vignette or grain on projects that did not request it;
- `title_subtitle` and `credits` customize title/credit cards;
- `narration_manifest` points to an optional project-relative narration JSON;
- `build/audio/mix.wav` is included when present.

The final master is checked by `scripts/pipeline/verify_master.py` against the declared frame count, frame rate, canvas dimensions and duration. A complete build is not accepted solely because FFmpeg returned exit code zero.

A project can use editorial events in its layout for title/credit cards. Specialized outputs that are not a continuous video (for example a data package or interactive simulation) need a separate, explicitly tested finalizer rather than being forced into this MP4 assembler.

## Extension path

A new format should add:
1. research-backed project brief and visual bible;
2. a project-specific timeline module conforming to the unit contract;
3. a deterministic unit builder conforming to the scene-output contract;
4. any project-specific asset adapters, rigs, simulations and caches;
5. optional narration/audio/assembly configuration;
6. tests and visual validation for its own subject matter.

Do not claim a generic plug-in system until it exists and has tests. Extend the contract through explicit, tested entry points rather than hidden assumptions.


## Project-specific creative records
The renderer contract is generic, but every creative project must declare its own authoring records. For narrative/visual work the recommended project-relative records are:
- `creative_contract.json`: intent, audience/outcome, central question, premise, story/learning spine, world rules, character arcs, visual thesis/grammar, anti-patterns and approval gates.
- `shot_cards.json`: exactly one authored card per render unit; purpose, audience question, change, hierarchy, staging, camera, action beats, continuity, craft, sound, acceptance evidence.
- `continuity.json`: character states, hero prop ownership/transfers, location/environment states and evolving motifs.

The current Seeds of Ash records are one project example, not universal defaults for all films. New projects must author their own data instead of copying IDs, characters, runtime, palette or story logic.

The sidecar records do not make an artistic approval automatic. They align intent and implementation and allow CI to reject missing or contradictory production instructions. Actual images, animation, sound and edit still require human review.


## Visual review workflow
The optional `creative-review-preview` workflow builds selected render units and creates a sample contact sheet using the pinned Blender build and public CC0 asset cache. It is a diagnostic workflow intended to expose design, staging, continuity and artifact problems early. Its stills are not a substitute for an assembled full-speed sequence, final sound mix, director review or release QA.


## Finishing and delivery profile
The current assembler produces an H.264 review/editorial master from raster frame chunks; it is not an archival high-bit-depth workflow. New projects must state the intended delivery profile and use a separate tested finalizer for OpenEXR/16-bit mezzanine, audio, color metadata, subtitles or non-video deliverables. See [Render Delivery and Color](RENDER_DELIVERY_AND_COLOR.md).


## Project validation profiles

`creative_validation_profile` selects the authoring contract. Use `generic_v1` for new work: it requires a researched brief, one render-unit card per renderable timeline item, and a project-specific entity/state ledger without assuming narrative acts, dialogue, characters or hero props. The `seeds_of_ash_narrative_v1` profile preserves this repository example's detailed narrative continuity checks as a regression suite only. The motion contract uses `render_units` for all new work; `shots` is a backwards-compatible alias with no fixed count.

A new project's creative records should begin from `templates/project/`. Replace all sample reference records with primary sources relevant to the commissioned subject before approval.
