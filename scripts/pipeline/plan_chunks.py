#!/usr/bin/env python3
"""Create a bounded, deterministic Actions matrix from film.timeline."""
from __future__ import annotations
import argparse, importlib, json, os, re, sys
from pathlib import Path

SHOT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$")

def build_plan(project_root: Path, shots_arg: str, chunk_size: int, max_chunks: int = 5000) -> dict:
    if not 1 <= chunk_size <= 600:
        raise ValueError("chunk-size must be between 1 and 600 frames")
    if not 1 <= max_chunks <= 10000:
        raise ValueError("max-chunks must be between 1 and 10000")
    root = project_root.resolve()
    if not root.is_dir():
        raise ValueError(f"project root does not exist: {root}")
    sys.path.insert(0, str(root))
    try:
        timeline = importlib.import_module("film.timeline")
    except Exception as exc:
        raise ValueError(f"cannot import film.timeline from {root}: {exc}") from exc
    fps = int(getattr(timeline, "FPS", 0))
    if not 1 <= fps <= 120:
        raise ValueError(f"invalid project FPS: {fps}")
    declared = [str(row[0]) for row in getattr(timeline, "SHOTS", [])]
    if not declared or len(declared) != len(set(declared)):
        raise ValueError("timeline.SHOTS must contain unique shot IDs")
    if shots_arg.strip().lower() == "all":
        selected = declared
    else:
        selected = [part.strip() for part in shots_arg.split(",") if part.strip()]
        if not selected:
            raise ValueError("select 'all' or at least one shot ID")
        if len(selected) != len(set(selected)):
            raise ValueError("duplicate shot IDs are not allowed")
        invalid = [sid for sid in selected if not SHOT_ID_RE.fullmatch(sid)]
        if invalid:
            raise ValueError(f"invalid shot ID syntax: {invalid}")
        unknown = [sid for sid in selected if sid not in declared]
        if unknown:
            raise ValueError(f"unknown shot IDs: {unknown}")
    # layout() is authoritative because narration can extend a shot past its minimum duration.
    durations = {}
    for row in timeline.layout():
        if len(row) >= 4 and row[1] == "shot":
            frames = int(round(float(row[3]) * fps))
            if frames <= 0:
                raise ValueError(f"shot {row[0]} has a non-positive duration")
            durations[str(row[0])] = frames
    missing = [sid for sid in selected if sid not in durations]
    if missing:
        raise ValueError(f"shots missing from timeline.layout(): {missing}")
    chunks = []
    for sid in selected:
        for first in range(1, durations[sid] + 1, chunk_size):
            last = min(first + chunk_size - 1, durations[sid])
            chunks.append({"shot": sid, "f0": first, "f1": last, "chunk": f"{sid}:{first}:{last}"})
            if len(chunks) > max_chunks:
                raise ValueError(f"plan exceeds max-chunks={max_chunks}; increase chunk-size or render fewer shots")
    return {"fps": fps, "shot_count": len(selected), "chunk_count": len(chunks),
            "include": [{"chunk": item["chunk"]} for item in chunks], "chunks": chunks}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--shots", default="all")
    parser.add_argument("--chunk-size", type=int, default=120)
    parser.add_argument("--max-chunks", type=int, default=5000)
    parser.add_argument("--output", default="")
    parser.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""))
    args = parser.parse_args()
    try:
        plan = build_plan(Path(args.project_root), args.shots, args.chunk_size, args.max_chunks)
    except (ValueError, OSError) as exc:
        print(f"PLAN ERROR: {exc}", file=sys.stderr)
        return 2
    matrix = json.dumps({"include": plan["include"]}, separators=(",", ":"))
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as handle:
            handle.write(f"matrix={matrix}\n")
            handle.write(f"chunk_count={plan['chunk_count']}\n")
    print(json.dumps(plan, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
