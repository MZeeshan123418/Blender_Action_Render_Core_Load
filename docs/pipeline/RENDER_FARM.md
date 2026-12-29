# Render Farm Operating Model

## Plan deterministically

Read the project's timeline as data. Validate shot IDs against the timeline, require positive chunk size, enforce sample/resolution bounds and cap total chunks. A planner emits a complete JSON matrix; do not build Python source by interpolating dispatch inputs into a shell heredoc.

## Render independently

Each matrix job checks out the exact renderer and project refs, prepares an isolated asset root, and builds the required shot scene. Each worker renders a non-overlapping inclusive frame range to deterministic filenames. Existing non-empty frames may be skipped only when the pipeline also verifies their provenance and integrity.

## Encode chunks

Encode each chunk using a consistent codec, pixel format, frame rate, dimensions, keyframe strategy and frame count. Use predictable names: `<SHOT>_<START>_<END>.mp4`. Record source commit, renderer commit, scene hash, Blender version, render settings and output checksum in a per-chunk sidecar/manifest.

## Verify and assemble

The assembler must reject gaps, overlaps, duplicates, unexpected shots, missing chunks, frame-count mismatches, incorrect dimensions/FPS, corrupt files and incomplete timelines. Only after chunk integrity passes should it assemble titles, sound, subtitles, color and final master. Final QA inspects the entire playback and representative frames.

## Failure and cost controls

Use `fail-fast: false` to gather worker failures; use bounded `max-parallel`, runner timeouts, matrix caps and short-lived intermediates. Cache only verified, public-safe data in public jobs. Keep private caches/artifacts in private caller context. Never treat a workflow green result as proof of visual quality.

## Reproducibility

Pin Blender distribution versions and SHA-256 checksums. Pin third-party Actions to full commit SHAs. Log exact git refs, tool versions, command arguments and deterministic random seeds. For changed Blender versions, update URL, checksum, archive size and compatibility tests together.
