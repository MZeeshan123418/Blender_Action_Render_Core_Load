#!/usr/bin/env python3
"""Create a bounded, deterministic Actions matrix from the declared project timeline."""
from __future__ import annotations
import argparse, importlib, json, os, re, sys
from fractions import Fraction
from pathlib import Path

SHOT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$")

def build_plan(project_root: Path, shots_arg: str, chunk_size: int, max_chunks: int = 250) -> dict:
    if not 1 <= chunk_size <= 600:
        raise ValueError("chunk-size must be between 1 and 600 frames")
    if not 1 <= max_chunks <= 250:
        raise ValueError("max-chunks must be between 1 and 250")
    root = project_root.resolve()
    if not root.is_dir():
        raise ValueError(f"project root does not exist: {root}")
    project_manifest = root / "production" / "project.json"
    try:
        project = json.loads(project_manifest.read_text(encoding="utf-8"))
        module_name = project["timeline_module"]
    except Exception as exc:
        raise ValueError(f"cannot read production/project.json timeline_module: {exc}") from exc
    if not isinstance(module_name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", module_name):
        raise ValueError("project timeline_module must be a dotted Python module path")
    sys.path.insert(0, str(root))
    try:
        timeline = importlib.import_module(module_name)
    except Exception as exc:
        raise ValueError(f"cannot import declared timeline module {module_name!r}: {exc}") from exc
    fps_numerator = int(getattr(timeline, "FPS", 0))
    fps_base = Fraction(str(getattr(timeline, "FPS_BASE", 1.0)))
    if fps_numerator < 1 or fps_base <= 0:
        raise ValueError("timeline FPS numerator and FPS_BASE must be positive")
    fps = Fraction(fps_numerator, 1) / fps_base
    if not 1 <= float(fps) <= 120:
        raise ValueError(f"invalid effective project FPS: {fps}")
    unit_rows = getattr(timeline, "UNITS", None) or getattr(timeline, "SHOTS", [])
    declared = [str(row[0]) for row in unit_rows]
    if not declared or len(declared) != len(set(declared)):
        raise ValueError("timeline.UNITS (or legacy SHOTS) must contain unique render-unit IDs")
    if shots_arg.strip().lower() == "all":
        selected = declared
    else:
        selected = [part.strip() for part in shots_arg.split(",") if part.strip()]
        if not selected:
            raise ValueError("select 'all' or at least one render-unit ID")
        if len(selected) != len(set(selected)):
            raise ValueError("duplicate shot IDs are not allowed")
        invalid = [sid for sid in selected if not SHOT_ID_RE.fullmatch(sid)]
        if invalid:
            raise ValueError(f"invalid render-unit ID syntax: {invalid}")
        unknown = [sid for sid in selected if sid not in declared]
        if unknown:
            raise ValueError(f"unknown render-unit IDs: {unknown}")
    # layout() is authoritative: it supplies the exact frame duration for each render unit.
    durations = {}
    render_kinds = {"shot", "unit", "segment", "simulation", "scene"}
    for row in timeline.layout():
        if len(row) >= 4 and row[1] in render_kinds:
            frames = int(round(float(row[3]) * float(fps)))
            if frames <= 0:
                raise ValueError(f"render unit {row[0]} has a non-positive duration")
            durations[str(row[0])] = frames
    missing = [sid for sid in selected if sid not in durations]
    if missing:
        raise ValueError(f"render units missing from declared timeline layout(): {missing}")
    chunks = []
    for sid in selected:
        for first in range(1, durations[sid] + 1, chunk_size):
            last = min(first + chunk_size - 1, durations[sid])
            chunks.append({"shot": sid, "f0": first, "f1": last, "chunk": f"{sid}:{first}:{last}"})
            if len(chunks) > max_chunks:
                raise ValueError(f"plan exceeds max-chunks={max_chunks}; increase chunk-size or select fewer render units")
    # GitHub Actions permits at most 256 jobs in a matrix/workflow. Reserve jobs
    # for scene builds, planner, asset preparation and final assembly.
    total_jobs = len(chunks) + len(selected) + 3
    if total_jobs > 256:
        raise ValueError(
            f"workflow would create {total_jobs} jobs ({len(selected)} scene builds + "
            f"{len(chunks)} render chunks + 3 orchestration jobs); GitHub limit is 256. "
            "Increase chunk-size or select fewer shots."
        )
    full_timeline = len(selected) == len(declared) and set(selected) == set(declared)
    fps_text = str(fps.numerator) if fps.denominator == 1 else f"{fps.numerator}/{fps.denominator}"
    return {"fps": fps_text, "fps_numerator": fps.numerator, "fps_denominator": fps.denominator,
            "fps_float": float(fps), "shot_count": len(selected), "chunk_count": len(chunks),
            "full_timeline": full_timeline,
            "shot_matrix": [{"shot": sid} for sid in selected],
            "include": [{"chunk": item["chunk"]} for item in chunks], "chunks": chunks}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--shots", default="all")
    parser.add_argument("--chunk-size", type=int, default=120)
    parser.add_argument("--max-chunks", type=int, default=250)
    parser.add_argument("--output", default="")
    parser.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""))
    args = parser.parse_args()
    try:
        plan = build_plan(Path(args.project_root), args.shots, args.chunk_size, args.max_chunks)
    except (ValueError, OSError) as exc:
        print(f"PLAN ERROR: {exc}", file=sys.stderr)
        return 2
    matrix = json.dumps({"include": plan["include"]}, separators=(",", ":"))
    shot_matrix = json.dumps({"include": plan["shot_matrix"]}, separators=(",", ":"))
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as handle:
            handle.write(f"matrix={matrix}\n")
            handle.write(f"shot_matrix={shot_matrix}\n")
            handle.write(f"chunk_count={plan['chunk_count']}\n")
            handle.write(f"fps={plan['fps']}\n")
            handle.write(f"full_timeline={str(plan['full_timeline']).lower()}\n")
    print(json.dumps(plan, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
