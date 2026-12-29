#!/usr/bin/env python3
"""Validate production/project.json and its declared timeline/build entry point."""
from __future__ import annotations
import argparse, importlib, json, re, sys
from pathlib import Path

def validate(project_root: Path) -> list[str]:
    root = project_root.resolve()
    manifest_path = root / "production" / "project.json"
    if not manifest_path.is_file():
        return [f"missing {manifest_path.relative_to(root)}"]
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid project.json: {exc}"]
    errors = []
    required = ("schema_version", "id", "title", "format", "frame_rate", "resolution",
                "render_engine", "timeline_module", "builder")
    for key in required:
        if key not in data:
            errors.append(f"missing required field: {key}")
    if errors:
        return errors
    if data["schema_version"] != "1.0":
        errors.append("schema_version must be 1.0")
    if not isinstance(data["id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", data["id"]):
        errors.append("id must be a lowercase slug (2–63 characters)")
    if not isinstance(data["title"], str) or not data["title"].strip():
        errors.append("title must be non-empty")
    allowed = {"narrative_animation", "cartoon", "game_cinematic", "explainer",
               "documentary_visualization", "scientific_simulation", "motion_graphics", "hybrid"}
    if data["format"] not in allowed:
        errors.append(f"unsupported format: {data['format']}")
    if not isinstance(data["frame_rate"], int) or not 1 <= data["frame_rate"] <= 120:
        errors.append("frame_rate must be an integer between 1 and 120")
    resolution = data["resolution"]
    if not isinstance(resolution, dict) or any(
        not isinstance(resolution.get(k), int) or not 64 <= resolution[k] <= 16384
        for k in ("width", "height")
    ):
        errors.append("resolution.width/height must be integers between 64 and 16384")
    module_name = data["timeline_module"]
    if not isinstance(module_name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", module_name):
        errors.append("timeline_module must be a dotted Python module path")
    else:
        sys.path.insert(0, str(root))
        try:
            module = importlib.import_module(module_name)
            timeline_fps = getattr(module, "FPS", None)
            if not isinstance(timeline_fps, int):
                errors.append("timeline module must expose integer FPS")
            elif isinstance(data["frame_rate"], int) and timeline_fps != data["frame_rate"]:
                errors.append(f"project frame_rate {data['frame_rate']} does not match timeline FPS {timeline_fps}")
            if not callable(getattr(module, "layout", None)):
                errors.append("timeline module must expose layout()")
            else:
                unit_rows = getattr(module, "UNITS", None) or getattr(module, "SHOTS", [])
                unit_ids = [str(row[0]) for row in unit_rows]
                if not unit_ids or len(unit_ids) != len(set(unit_ids)):
                    errors.append("timeline must expose unique IDs through UNITS (or legacy SHOTS)")
                render_kinds = {"shot", "unit", "segment", "simulation", "scene"}
                rows = module.layout()
                render_rows = [row for row in rows if len(row) >= 4 and row[1] in render_kinds]
                if not render_rows:
                    errors.append("timeline.layout() must contain at least one renderable unit")
                else:
                    render_ids = {str(row[0]) for row in render_rows}
                    if set(unit_ids) != render_ids:
                        errors.append("timeline unit IDs must exactly match renderable IDs in layout()")
                    for row in render_rows:
                        try:
                            duration = float(row[3])
                        except (TypeError, ValueError):
                            duration = 0
                        if duration <= 0:
                            errors.append(f"timeline unit {row[0]} has invalid duration")
                            break
        except Exception as exc:
            errors.append(f"cannot import/validate timeline module: {exc}")
    master = data.get("master")
    if master is not None:
        if not isinstance(master, dict):
            errors.append("master must be an object")
        else:
            for key in ("width", "height"):
                value = master.get(key)
                if not isinstance(value, int) or not 64 <= value <= 16384:
                    errors.append(f"master.{key} must be an integer between 64 and 16384")
            if master.get("fit", "contain") not in {"contain", "cover"}:
                errors.append("master.fit must be contain or cover")
    narration_manifest = data.get("narration_manifest")
    if narration_manifest is not None:
        if not isinstance(narration_manifest, str) or not narration_manifest:
            errors.append("narration_manifest must be a non-empty relative path")
        else:
            path = Path(narration_manifest)
            if path.is_absolute() or ".." in path.parts:
                errors.append("narration_manifest must not escape project root")
            elif not (root / path).is_file():
                errors.append(f"narration_manifest does not exist: {narration_manifest}")
    if "credits" in data and (not isinstance(data["credits"], list) or
                              any(not isinstance(line, str) for line in data["credits"])):
        errors.append("credits must be an array of strings")
    builder = data["builder"]
    if not isinstance(builder, dict):
        errors.append("builder must be an object")
    else:
        entry = builder.get("entrypoint")
        if not isinstance(entry, str) or not entry:
            errors.append("builder.entrypoint must be a non-empty relative path")
        else:
            relative = Path(entry)
            if relative.is_absolute() or ".." in relative.parts:
                errors.append("builder.entrypoint must not be absolute or escape project root")
            elif not (root / relative).is_file():
                errors.append(f"builder entrypoint does not exist: {entry}")
        if builder.get("kind") not in {"shot", "unit", "segment", "simulation", "scene"}:
            errors.append("builder.kind is not supported")
        if not isinstance(builder.get("cli_contract"), str) or not builder["cli_contract"].strip():
            errors.append("builder.cli_contract must be a non-empty string")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".")
    args = parser.parse_args()
    errors = validate(Path(args.project_root))
    if errors:
        for message in errors:
            print(f"PROJECT ERROR: {message}", file=sys.stderr)
        return 2
    print("PROJECT OK")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
