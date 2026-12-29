#!/usr/bin/env python3
"""Validate an assembled master against its declared project timeline and delivery spec."""
from __future__ import annotations

import argparse
import importlib
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def expected_contract(project_root: Path, resolution_percentage: int = 100) -> dict:
    root = project_root.resolve()
    spec = json.loads((root / "production" / "project.json").read_text(encoding="utf-8"))
    module_name = spec["timeline_module"]
    sys.path.insert(0, str(root))
    timeline = importlib.import_module(module_name)
    fps = Fraction(int(timeline.FPS), 1) / Fraction(str(getattr(timeline, 'FPS_BASE', 1.0)))
    layout = timeline.layout()
    total_seconds = sum(float(row[3]) for row in layout)
    frames = int(round(total_seconds * float(fps)))
    master = spec.get("master", {})
    width = int(master.get("width", 1920))
    height = int(master.get("height", 1080))
    fps_text = str(fps.numerator) if fps.denominator == 1 else f"{fps.numerator}/{fps.denominator}"
    return {
        "fps": fps_text,
        "expected_frames": frames,
        "expected_duration": frames / float(fps),
        "width": width,
        "height": height,
        "resolution_percentage": resolution_percentage,
        "title": spec.get("title", spec.get("id", "production")),
    }


def probe(path: Path) -> dict:
    command = [
        "ffprobe", "-v", "error", "-count_frames",
        "-show_entries",
        "stream=codec_type,codec_name,width,height,avg_frame_rate,r_frame_rate,nb_frames,nb_read_frames,pix_fmt,sample_rate,channels",
        "-show_entries", "format=duration,size,format_name",
        "-of", "json", str(path),
    ]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def verify(project_root: Path, master_path: Path, resolution_percentage: int = 100) -> tuple[list[str], dict]:
    errors: list[str] = []
    if not 1 <= resolution_percentage <= 100:
        return ["resolution percentage must be between 1 and 100"], {}
    if not master_path.is_file() or master_path.stat().st_size <= 0:
        return [f"master file is missing or empty: {master_path}"], {}
    try:
        expected = expected_contract(project_root, resolution_percentage)
        metadata = probe(master_path)
    except Exception as exc:
        return [f"could not inspect master/project contract: {exc}"], {}

    streams = metadata.get("streams", [])
    video = [stream for stream in streams if stream.get("codec_type") == "video"]
    audio = [stream for stream in streams if stream.get("codec_type") == "audio"]
    if len(video) != 1:
        errors.append(f"expected exactly one video stream; found {len(video)}")
    else:
        stream = video[0]
        count = int(stream.get("nb_read_frames", stream.get("nb_frames", -1)))
        if count != expected["expected_frames"]:
            errors.append(f"video has {count} frames; expected {expected['expected_frames']}")
        rate = Fraction(stream.get("avg_frame_rate", stream.get("r_frame_rate", "0/1")))
        if rate != Fraction(expected["fps"]):
            errors.append(f"video frame rate is {rate}; expected {expected['fps']}")
        if stream.get("width") != expected["width"] or stream.get("height") != expected["height"]:
            errors.append(
                f"video dimensions are {stream.get('width')}x{stream.get('height')}; "
                f"expected {expected['width']}x{expected['height']}"
            )
        if stream.get("codec_name") not in {"h264", "hevc", "av1", "vp9"}:
            errors.append(f"unexpected video codec: {stream.get('codec_name')}")
        if stream.get("pix_fmt") not in {"yuv420p", "yuv420p10le", "yuv422p10le", "yuv444p10le"}:
            errors.append(f"unexpected pixel format: {stream.get('pix_fmt')}")
    format_info = metadata.get("format", {})
    try:
        duration = float(format_info.get("duration", 0))
        tolerance = max(1.0 / float(Fraction(expected["fps"])), 0.05)
        if abs(duration - expected["expected_duration"]) > tolerance:
            errors.append(
                f"master duration is {duration:.3f}s; expected "
                f"{expected['expected_duration']:.3f}s (tolerance {tolerance:.3f}s)"
            )
    except (TypeError, ValueError):
        errors.append("master has no valid duration metadata")
    if expected["title"] == "":  # defensive; title is not used as a quality proxy
        errors.append("project title must not be empty")
    report = {
        "project": expected,
        "format": format_info,
        "streams": streams,
        "audio_stream_count": len(audio),
        "master_bytes": master_path.stat().st_size,
    }
    return errors, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--master", required=True)
    parser.add_argument("--resolution-percentage", type=int, default=100)
    parser.add_argument("--report", default="")
    args = parser.parse_args()
    errors, report = verify(
        Path(args.project_root), Path(args.master), args.resolution_percentage
    )
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if errors:
        for message in errors:
            print(f"MASTER ERROR: {message}", file=sys.stderr)
        return 2
    print(
        f"MASTER OK: {report['project']['expected_frames']} frames, "
        f"{report['project']['width']}x{report['project']['height']} @ "
        f"{report['project']['fps']} fps, {report['format'].get('duration')}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
