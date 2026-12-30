# Render Farm Operating Model

## Plan deterministically

Read the declared project timeline module as data. Validate render-unit IDs against the project's `UNITS` list (or legacy `SHOTS`), require positive chunk size, enforce sample/resolution bounds and cap the total workflow job count. A planner emits a complete JSON matrix; never construct Python source by interpolating dispatch inputs into a shell heredoc.

## Build once per unit

Build one deterministic .blend scene for each selected render unit. The scene build matrix runs once per unit; render workers then download that scene and render disjoint frame ranges. This avoids rebuilding the same complex environment, rigs and materials for every chunk.

## Prepare stateful simulations before chunking

Stateful simulations are evaluated once across their full active interval before chunk workers start. The build worker uploads the entire per-shot directory under `build/shots/`, not just the `.blend`, so relative `blendcache_*`, cloth, fluid and other baked-simulation sidecar folders travel with the scene to every chunk worker. Builders must write persistent caches beneath that per-shot bundle and use relative paths; external absolute cache paths are not portable to the render matrix. Rigid-body trajectories are sampled sequentially and written to ordinary per-frame transform keyframes for deterministic random-access rendering; compare baked curves with sequential solver samples and test the saved scene in a fresh Blender process. Cloth, soft-body and fluid simulations require their solver-specific immutable cache package and must pass fresh-process, non-sequential frame probes. Store cache/version hashes with the scene build artifact. A chunk worker must never be expected to reconstruct an unbaked simulation by jumping directly into the middle of its range.

## Render independently

Each matrix job checks out the exact renderer and project refs, restores the matching prepared asset profile, and renders one non-overlapping inclusive frame range. Workers use deterministic filenames: `<UNIT_ID>_<START>_<END>.mp4`. The current workflow preserves the legacy `shot` matrix/input property name, but it represents any conforming render unit.

## Encode chunks

Encode each chunk with consistent codec, pixel format, frame rate, dimensions, keyframe strategy and frame count. Record renderer/project refs, Blender version, scene hash, render settings and output checksum in a per-chunk sidecar or run metadata.

## Verify and assemble

The verifier rejects gaps, overlaps, duplicates, unexpected units, missing chunks, frame-count mismatches, incorrect dimensions/FPS, corrupt files and incomplete timelines. Only after chunk integrity passes should the assembler add title cards, sound, subtitles, color and the final master.

## Failure and cost controls

Use `fail-fast: false` to collect worker failures; bound `max-parallel`, runner timeouts, total matrix jobs and artifact retention. Cache only verified public-safe data in public jobs. Private caches/artifacts stay in the private caller context. Never treat a green workflow as proof of visual quality.

## Reproducibility

Pin Blender distribution versions and SHA-256 checksums. Pin third-party Actions to reviewed full commit SHAs. Log exact refs, tool versions, command arguments and deterministic seeds. Invalidate asset caches whenever source commit, asset manifest, fetcher, optimizer or Blender version changes.
