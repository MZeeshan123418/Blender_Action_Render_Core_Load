# Agent Operating Contract — Public Renderer

This repository is the public rendering/pipeline engine and may also contain explicitly public project source. It is not a storage location for private assets.

## Read first

Read the root README, this file, `docs/architecture/ASSET_BOUNDARIES.md`, `docs/pipeline/RENDER_FARM.md`, `docs/production/PROJECT_CONTRACT.md` and `docs/qa/VALIDATION.md`. For the existing film, also read `film/screenplay.md`, `film/timeline.py`, `cityfilm/` and its current build/render scripts before changing anything.

## Project independence

Seeds of Ash is an initial project and regression example, not the default creative brief, design language or quality target. Never copy its characters, story, shot IDs, palettes, environments, assets or motion choices into a new project unless explicitly commissioned. Start with the new project's audience promise, evidence/source register, project type, domain rules, format, performance budget and acceptance tests.

The renderer is shared unit-build/chunk-render/verify/assemble infrastructure. The current film and cityfilm directories are project-specific. A new project supplies its own timeline, builder, creative records, asset adapters, simulation/cache plan and tests. Do not call an extension generic until it has a schema, tests and a demonstrated second project. Scientific work validates its numerical model; educational work validates claims and learning outcomes; real-time work validates in its target engine; data work preserves provenance and uncertainty.

## Working method

1. Inspect repository history, current tree, scripts, workflows, issues and prior run logs.
2. Define audience, outcome, format, delivery spec, constraints and acceptance criteria.
3. Research current official manuals, tool versions, technical facts and exact asset rights; record sources and uncertainties.
4. Create/refresh the project brief, visual bible, shot list and asset plan. A technically working pipeline is not a creative direction.
5. Build a representative vertical slice and inspect its actual render before multiplying the approach.
6. Preserve the original source assets and existing project history. Use isolated branches and small, reviewable commits.
7. Run unit/static tests, headless Blender builds, representative preview renders, contact sheets, media metadata checks and full assembly as applicable.
8. Hand off with exact paths, versions, commands, logs, actual test results, visual evidence, known limitations and next actions.

## Visual standards

Build coherent, reference-driven designs. Use intentional silhouette, proportion, topology, UVs, material layering, lighting, camera staging, animation timing, physics and continuity. Procedural generation must be art-directed, reproducible and bounded. Characters need acting and readable gesture; cameras need motivation; materials need believable response to light. Avoid default primitives as finished hero assets, repetitive geometry, random details, robotic motion and generic AI-looking composition.

For educational/scientific projects, all claims, units, equations, scale models and simulations must be validated against reliable sources and explicitly stated assumptions. Visual simplification is allowed only when it does not mislead the learner.

## Public repository security

- Never commit or download private Blender-Store assets into this repo.
- Before using or committing public kit assets, run `kit/fetch_kit.py`, then `scripts/pipeline/sync_asset_manifest.py --assets assets` and `scripts/pipeline/validate_asset_manifest.py --assets assets --catalog kit/manifest.json`. Run the Blender optimizer where required, then sync and validate hashes again. Never ship an asset directory with an untracked file or stale manifest.
- Never place private PATs or store tokens in public repository secrets.
- Public workflows are public-safe only. Private runs originate from the private caller workflow and use the caller's read-only token to retrieve private assets — with the single exception below.
- Treat all rendered media as potentially confidential until explicitly cleared.
- Do not add private file names, manifests, IDs, notes, screenshots or paths to issues/PRs.
- No tokens, signed URLs, auth headers, .git directories, caches or source asset bundles in artifacts.
- Use `persist-credentials: false`, least-privilege permissions, pinned action SHAs, data validation, bounded matrices and restricted artifact retention.
- Do not use `pull_request_target` to run untrusted code with secrets or private assets.

### Director-authorized temporary render bundles (from 2027-01-01)

The director has authorized rendering a private project through this public repository's Actions with the
project material placed here only for the duration of a render and removed afterwards. Until the director
withdraws that authorization, the only permitted form is:

- one temporary branch `render-tmp/<project>-<date>` carrying a single generated commit: the minimal render
  bundle (project scene code, builder and media contract, scene data, and the records its validators require)
  on top of `main` — never narration, research, claim ledgers, production documents, indexes or tokens;
- the dispatch, the branch, its commits and the run ids recorded in the project's decision log;
- results downloaded and verified first; then the run's artifacts deleted and the branch removed; nothing from
  the bundle is merged to `main` or kept in `production/` here;
- store tokens and PATs still never go into this repository's secrets; private asset-store material that is not
  cleared for even temporary publication continues to go through the private caller only.

## Definition of done

A green workflow is not a creative review. Report exactly which tests ran. A visual-quality pass requires inspected frames and/or playback. A release pass requires rights/privacy clearance and director approval. Do not claim end-to-end validation if Blender or visual inspection was unavailable.


## Creative contract enforcement
For this film, `production/creative_contract.json`, `production/shot_cards.json` and `production/continuity.json` are mandatory authored inputs. Every timeline render unit must have exactly one card. Narration IDs must agree with the timeline and narration manifest. Builders must be discoverable for every planned unit. Run `scripts/pipeline/validate_creative.py` and its tests before rendering.

Do not implement a one-time story action with a repeating modulo cycle. Do not leave described hero props unbuilt or unattached. Do not map a narration line over an unrelated visual event. Any time jump requires visible state progression. The city, roof, characters and hero props are subject to the continuity ledger. A passing validator confirms the contract is internally consistent; it cannot approve rendered quality. The current project status remains development_prototype until actual preview playback and human review.
