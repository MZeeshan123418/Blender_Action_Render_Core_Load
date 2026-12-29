# Public Renderer Documentation

1. [Asset Boundaries](architecture/ASSET_BOUNDARIES.md) — public-safe assets, private-store handoff and publication rules.
2. [Render Farm](pipeline/RENDER_FARM.md) — plan, matrix, chunk, render, verify and assemble.
3. [Project Contract](production/PROJECT_CONTRACT.md) — required project manifest, entry points and extension model.
4. [Production Standards](production/PRODUCTION_STANDARDS.md) — cross-format creative and technical expectations.
5. [Validation](qa/VALIDATION.md) — tests, visual inspection and delivery acceptance.
6. [Schemas](../../schemas/project.schema.json) — machine-readable project configuration contract.

## Current project

The repository currently carries the *Seeds of Ash* procedural animated-film project. It is a production example and a regression fixture—not the only project type this engine should support.

## Pipeline stages

```
Project Contract → Input Validation → Chunk Plan → Worker Matrix
    → Project Build → Asset Adaptation → Frame Render → Chunk Encode
    → Chunk Integrity → Assembly → Media QA → Release Review
```
