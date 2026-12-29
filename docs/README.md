# Public Renderer Documentation

1. [Asset Boundaries](architecture/ASSET_BOUNDARIES.md) — public-safe assets, private-store handoff and publication rules.
2. [Render Farm](pipeline/RENDER_FARM.md) — prepare, build units, matrix, render, verify and assemble.
3. [Project Contract](production/PROJECT_CONTRACT.md) — timeline/unit interface, builder output and format extension rules.
4. [Production Standards](production/PRODUCTION_STANDARDS.md) — cross-format creative and technical expectations.
5. [Validation](qa/VALIDATION.md) — tests, visual inspection and delivery acceptance.
6. [Project Schema](../../schemas/project.schema.json) — machine-readable project configuration contract.

## Current project

The repository currently carries *Seeds of Ash*, a procedural animated-film project. It is a production example and regression fixture—not the only project type the engine is intended to serve.

## Pipeline stages

```
Project Contract → Input Validation → Unit/Chunk Plan → Scene Build Matrix
    → Asset Adaptation → Frame Render → Chunk Encode → Integrity Check
    → Assembly → Media QA → Creative/Release Review
```
