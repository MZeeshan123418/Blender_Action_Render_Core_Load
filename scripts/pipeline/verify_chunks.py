#!/usr/bin/env python3
"""Verify complete, gap-free chunk coverage and encoded metadata for a project timeline."""
from __future__ import annotations
import argparse, importlib, json, re, subprocess, sys
from fractions import Fraction
from pathlib import Path

NAME_RE = re.compile(r"^(?P<shot>[A-Za-z0-9][A-Za-z0-9_-]{0,31})_(?P<first>\d+)_(?P<last>\d+)\.mp4$")

def probe(path: Path) -> dict:
    cmd = ["ffprobe", "-v", "error", "-count_frames", "-show_entries",
           "stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,nb_read_frames,pix_fmt",
           "-show_entries", "format=format_name,duration", "-of", "json", str(path)]
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)

def verify(project_root: Path, chunks_dir: Path, shots_arg: str, expected_fps: str | int,
           resolution_percentage: int = 100) -> list[str]:
    root = project_root.resolve()
    try:
        project = json.loads((root / "production" / "project.json").read_text(encoding="utf-8"))
        module_name = project["timeline_module"]
    except Exception as exc:
        return [f"cannot read project timeline_module: {exc}"]
    if not isinstance(module_name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", module_name):
        return ["project timeline_module is invalid"]
    sys.path.insert(0, str(root))
    try:
        timeline = importlib.import_module(module_name)
    except Exception as exc:
        return [f"cannot import declared timeline module {module_name!r}: {exc}"]
    timeline_rate = Fraction(int(timeline.FPS), 1) / Fraction(str(getattr(timeline, "FPS_BASE", 1.0)))
    try:
        requested_rate = Fraction(str(expected_fps))
    except (ValueError, ZeroDivisionError):
        return [f"invalid expected FPS: {expected_fps!r}"]
    if requested_rate != timeline_rate:
        return [f"requested FPS {requested_rate} does not match timeline effective FPS {timeline_rate}"]
    fps = timeline_rate
    unit_rows = getattr(timeline, "UNITS", None) or getattr(timeline, "SHOTS", [])
    declared = [str(row[0]) for row in unit_rows]
    if shots_arg.strip().lower() == "all":
        selected = declared
    else:
        selected = [v.strip() for v in shots_arg.split(",") if v.strip()]
        unknown = [sid for sid in selected if sid not in declared]
        if unknown:
            return [f"unknown shot IDs: {unknown}"]
    fps = int(getattr(timeline, "FPS", 0))
    if fps != expected_fps:
        return [f"project FPS {fps} does not match expected {expected_fps}"]
    durations = {}
    render_kinds = {"shot", "unit", "segment", "simulation", "scene"}
    for row in timeline.layout():
        if len(row) >= 4 and row[1] in render_kinds and row[0] in selected:
            durations[str(row[0])] = int(round(float(row[3]) * float(fps)))
    errors = []
    seen = {sid: [] for sid in selected}
    for path in sorted(chunks_dir.glob("*.mp4")):
        match = NAME_RE.fullmatch(path.name)
        if not match:
            errors.append(f"unexpected file name: {path.name}")
            continue
        sid = match.group("shot")
        first, last = int(match.group("first")), int(match.group("last"))
        if sid not in seen:
            errors.append(f"unexpected shot chunk: {path.name}")
            continue
        if first < 1 or last < first:
            errors.append(f"invalid frame range: {path.name}")
            continue
        seen[sid].append((first, last, path))
    try:
        spec = json.loads((root / "production" / "project.json").read_text(encoding="utf-8"))
        expected_width = int(spec["resolution"]["width"] * resolution_percentage / 100)
        expected_height = int(spec["resolution"]["height"] * resolution_percentage / 100)
    except Exception:
        return ["cannot read expected resolution from production/project.json"]
    for sid in selected:
        if sid not in durations:
            errors.append(f"{sid}: missing timeline duration")
            continue
        ranges = sorted(seen[sid], key=lambda item: (item[0], item[1]))
        cursor = 1
        for first, last, path in ranges:
            if first != cursor:
                errors.append(f"{sid}: expected frame {cursor}, found chunk {first}-{last}")
            cursor = last + 1
            try:
                meta = probe(path)
                streams = [s for s in meta.get("streams", []) if s.get("codec_type") == "video"]
                if len(streams) != 1:
                    errors.append(f"{path.name}: expected one video stream")
                    continue
                stream = streams[0]
                count = int(stream.get("nb_read_frames", stream.get("nb_frames", -1)))
                if count != last - first + 1:
                    errors.append(f"{path.name}: encoded {count} frames; expected {last - first + 1}")
                rate = Fraction(stream.get("avg_frame_rate", stream.get("r_frame_rate", "0/1")))
                if rate != fps:
                    errors.append(f"{path.name}: frame rate {rate} does not match {fps}")
                if stream.get("width") != expected_width or stream.get("height") != expected_height:
                    errors.append(f"{path.name}: resolution {stream.get('width')}x{stream.get('height')} does not match {expected_width}x{expected_height}")
                if not path.stat().st_size:
                    errors.append(f"{path.name}: empty output")
            except (OSError, subprocess.CalledProcessError, json.JSONDecodeError, ValueError) as exc:
                errors.append(f"{path.name}: ffprobe failed: {exc}")
        final_frame = cursor - 1
        if final_frame != durations[sid]:
            errors.append(f"{sid}: coverage ends at {final_frame}; expected frame {durations[sid]}")
        if not ranges:
            errors.append(f"{sid}: no chunks found")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--chunks", required=True)
    parser.add_argument("--shots", default="all")
    parser.add_argument("--fps", default="24")
    parser.add_argument("--resolution-percentage", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.resolution_percentage <= 100:
        print("resolution-percentage must be in 1..100", file=sys.stderr)
        return 2
    errors = verify(Path(args.project_root), Path(args.chunks), args.shots, args.fps,
                    args.resolution_percentage)
    if errors:
        for message in errors:
            print(f"CHUNK ERROR: {message}", file=sys.stderr)
        return 2
    print("CHUNKS OK: complete coverage and encoded metadata verified")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
