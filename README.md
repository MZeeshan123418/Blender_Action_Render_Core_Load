# Blender Production Renderer — Multi-format Creative Production Core

*Reusable Blender build/render infrastructure with Seeds of Ash retained as an example project and regression fixture.*

This repository currently contains **Seeds of Ash**, a procedural animated short about a rooftop garden, heirloom seeds and a city rebuilding after catastrophe. The film is an initial project and regression example only—not a creative template or quality ceiling; the reusable farm is structured around render units so future projects can include cartoons, game cinematics, explainers, documentary visualization, motion graphics and scientific simulations.

## System architecture

| Repository | Role | Visibility |
|---|---|---|
| Blender-Store | Canonical asset vault, source assets, private references, provenance and internal production standards | Private |
| This repository | Blender tooling, public project code, render orchestration, QA/assembly and explicitly public-safe assets | Public |

**Private assets never belong in this repository.** The public manual workflow uses the public-safe CC0 kit only. A private caller in Blender-Store invokes the reusable render workflow with a read-only caller token; private assets and artifacts remain in that private caller's workflow context. See docs/architecture/ASSET_BOUNDARIES.md.

## Current film

- Runtime target: approximately 5 minutes 23 seconds including credits.
- Render frame: 1280×536, 24/1 fps (fractional Blender rates are also supported), approximately 2.39:1.
- Scene toolkit: Blender EEVEE and the cityfilm procedural environment/character/rig/vehicle/FX modules.
- Timeline: film/timeline.py is the declared project timeline and the authoritative shot layout.
- Public natural assets: kit/ fetches a public-safe Poly Haven profile; cityfilm/assets.py adapts natural models, HDRIs and PBR textures with procedural fallback.
- Render farm: validate the declared project, build one scene per selected unit, parallelize frame chunks, verify coverage and assemble a picture master.

The existing film's contract is declared in production/project.json. New projects select their own timeline, builder, creative records, visual language, simulation plan and acceptance tests; see docs/production/PROJECT_CONTRACT.md. Never treat this film as a default art direction.

## Start a new project

Use `templates/project/` as a contract starter—not as a pre-designed story or scene. Copy its `production/` records into the new project, select `creative_validation_profile: generic_v1`, then author a project-specific brief, source register, visual system, render-unit cards, entity/state continuity and motion/physics domains. Implement the project's own `timeline_module` and deterministic builder before dispatch. Every renderable timeline unit must have exactly one matching card, in order. Run `validate_project.py`, `validate_creative.py`, `validate_motion.py` and the unit tests before the first Blender build. The generic validator does not require acts, dialogue, characters or hero props.

The `creative-review-preview` workflow here is a Seeds of Ash regression preview, not a universal project renderer. New projects use `.github/workflows/render-reusable.yml` through a public or private caller workflow, with their own builder entry point and project contract. For non-video deliverables, custom high-bit-depth masters or interactive outputs, add a tested project-specific finalizer rather than treating the H.264 assembler as universal.

## Repository map

| Path | Responsibility |
|---|---|
| AGENTS.md | Mandatory implementor/agent operating standards |
| docs/ | Asset boundaries, render farm, project contract, production and QA standards |
| production/project.json | Machine-readable Seeds of Ash project manifest |
| schemas/ | Project, motion, brief and render-unit JSON Schemas |
| film/ | Screenplay, narration and authoritative timeline |
| cityfilm/ | Procedural scene, character, rig, environment, look, vehicles and asset adaptation |
| kit/ | Public-safe asset catalog, downloader, optimizer, acquisition policy and manifest schema |
| scripts/pipeline/ | Project planning, Blender installer, generic/narrative creative validation, asset sync/QA, chunk verification and final-master QA |
| scripts/build_shot.py | Seeds of Ash-specific scene builder |
| scripts/render_chunk.py | Frame-range rendering |
| scripts/post/assemble.py | Chunk validation/assembly, title cards and subtitles |
| scripts/audio/ | Narration preparation and procedural sound/music tools |
| .github/workflows/render.yml | Public manual entry point; public-safe assets only |
| .github/workflows/render-reusable.yml | Reusable worker/assembly pipeline |
| templates/project/ | Project-neutral starter records for new work |
| .github/workflows/quality.yml | Static, project-contract, public-boundary and unit tests |

## Run a public render

Open **Actions → render → Run workflow**. Choose all for the full timeline or comma-separated render-unit IDs for a partial run. The current input is still named shots for compatibility. The planner validates IDs and bounds before creating the matrix. A full-timeline run triggers the picture-master assembler.

Outputs:
- Per-unit MP4 chunk artifacts with short retention.
- production-picture-master after full timeline coverage and encoded metadata pass.

The workflow creates a **picture master**. It includes narration/music only when a project audio mix is available at build/audio/mix.wav; audio creation remains a separate production stage.

## Local workflow

Run scripts/pipeline/validate_project.py, then scripts/pipeline/plan_chunks.py. For the public profile, use kit/fetch_kit.py and kit/optimize.py. Build the current film with scripts/build_all.sh, generate narration with scripts/audio/make_narration.py (requires the configured z-ai CLI), generate score/mix with scripts/audio/make_audio.py, and assemble with scripts/post/assemble.py.

The production baseline is pinned to Blender 4.5.18. The official Blender build listing checked on 2026-12-29 also shows newer stable builds; this project stays on 4.5.18 until the compatibility gate in docs/decisions/0001_blender-version-policy.md passes.

## Quality and creative direction

A successful render job is not proof of visual quality. Follow docs/production/PRODUCTION_STANDARDS.md and docs/qa/VALIDATION.md: actual frame review, contact sheets, full-speed playback, rights verification and release clearance are required.


## Render delivery status
The current output path is an 8-bit PNG → H.264 chunk → H.264 MP4 review/editorial pipeline, not an archival mezzanine master. A high-bit-depth/color-managed finishing profile is specified in [Render Delivery and Color](docs/production/RENDER_DELIVERY_AND_COLOR.md) but is not yet implemented.

## Creative contract and review
The project remains `development_prototype` until a fresh preview is reviewed. Authored records are `production/creative_contract.json`, `production/shot_cards.json` and `production/continuity.json`. Run `python3 scripts/pipeline/validate_creative.py` to verify consistency with the timeline, narration and scene builders. Structural validation is not visual approval.

The manual `creative-review-preview` workflow builds selected shots using the pinned Blender version and uploads a contact sheet and QA stills. Review composition, acting, contact, continuity, edit and sound at playback size before seeking picture approval.


## Motion, physics and phenomena
The renderer carries `production/motion_physics_contract.json` and validates it with `python3 scripts/pipeline/validate_motion.py`. It distinguishes authored kinematic work from true rigid-body, cloth and fluid simulation. The manual `creative-review-preview` workflow runs an isolated baked rigid-body probe and produces per-shot measured motion/bounds reports. Those reports are diagnostic evidence, not creative approval.
