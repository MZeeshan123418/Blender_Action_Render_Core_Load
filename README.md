# Blender Production Renderer — Seeds of Ash

*The public render engine and an example animated-film project.*

This repository currently contains **Seeds of Ash**, a procedural animated short about a rooftop garden, heirloom seeds and a city rebuilding after catastrophe. The film is a real project and regression example; the long-term engine is intended to support narrative animation, cartoons, game cinematics, explainers, documentary visualization and scientific simulations.

## System architecture

| Repository | Role | Visibility |
|---|---|---|
| Blender-Store | Canonical asset vault, source assets, private references, provenance and internal production standards | Private |
| This repository | Blender tooling, public project code, render orchestration, QA/assembly and explicitly public-safe assets | Public |

**Private assets never belong in this repository.** The public manual workflow uses the public-safe CC0 kit only. A private caller in Blender-Store invokes the reusable render workflow with a read-only caller token; private assets and artifacts remain in that private caller's workflow context. See docs/architecture/ASSET_BOUNDARIES.md.

## Current film

- Runtime target: approximately 5 minutes.
- Render frame: 1280×536, 24 fps, approximately 2.39:1.
- Scene toolkit: Blender EEVEE and the cityfilm procedural environment/character/rig/vehicle/FX modules.
- Timeline: film/timeline.py is the authoritative shot layout.
- Public natural assets: kit/ fetches a public-safe Poly Haven profile; cityfilm/assets.py adapts natural models, HDRIs and PBR textures with procedural fallback.
- Render farm: bounded timeline planning → parallel frame chunks → per-chunk encode → full coverage validation → picture-master assembly.

The existing project remains intact; production/project.json declares its current contract.

## Repository map

| Path | Responsibility |
|---|---|
| AGENTS.md | Mandatory implementor/agent operating standards |
| docs/ | Asset boundaries, render farm, project contract, production and QA standards |
| production/project.json | Machine-readable Seeds of Ash project manifest |
| schemas/project.schema.json | Project manifest JSON Schema |
| film/ | Screenplay, narration and authoritative timeline |
| cityfilm/ | Procedural scene, character, rig, environment, look, vehicles and asset adaptation |
| kit/ | Public-safe asset catalog, downloader and optimizer |
| scripts/pipeline/ | Input validation, matrix planner, chunk verification and pinned Blender installer |
| scripts/build_shot.py | Project-specific shot scene builder |
| scripts/render_chunk.py | Frame-range rendering |
| scripts/post/assemble.py | Chunk validation/assembly, title cards and subtitles |
| scripts/audio/ | Narration preparation and procedural sound/music tools |
| .github/workflows/render.yml | Public manual entry point; public-safe assets only |
| .github/workflows/render-reusable.yml | Reusable worker/assembly pipeline |
| .github/workflows/quality.yml | Static, project-contract and unit tests |

## Run a public render

Open **Actions → render → Run workflow**. Choose all for a full timeline or comma-separated shot IDs for a chunk-only test. The planner validates shot IDs and bounds before creating the matrix. Only an all-shots run triggers complete-film assembly.

Outputs:
- Per-chunk MP4 artifacts with short retention.
- production-picture-master after full-timeline coverage and encoded metadata pass.

The workflow creates a **picture master**. It includes narration/music only when a project audio mix is already available at build/audio/mix.wav; audio creation is a separate production stage and is not silently fabricated by the render workflow.

## Local workflow

Run scripts/pipeline/validate_project.py, then scripts/pipeline/plan_chunks.py. For the public profile, use kit/fetch_kit.py and kit/optimize.py. Build the scenes with scripts/build_all.sh, generate narration with scripts/audio/make_narration.py (requires the configured z-ai CLI), generate score/mix with scripts/audio/make_audio.py, and assemble with scripts/post/assemble.py.

The pinned CI baseline is Blender 4.5.18. Changing Blender requires a verified distribution URL, SHA-256, archive size and compatibility checks in scripts/pipeline/install_blender.sh.

## Quality and creative direction

A successful render job is not proof of visual quality. Follow docs/production/PRODUCTION_STANDARDS.md and docs/qa/VALIDATION.md: actual frame review, contact sheets, full-speed playback, rights verification and release clearance are required.
