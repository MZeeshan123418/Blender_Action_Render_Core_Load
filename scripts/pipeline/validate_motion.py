#!/usr/bin/env python3
"""Validate the authored motion/physics contract against the render timeline and source.

This checks declarations and code conventions. It does not claim Blender simulation
or visual realism has been tested.
"""
from __future__ import annotations

import argparse
import importlib
import json
import re
import sys
from pathlib import Path
from typing import Any


KNOWN_MODES = {
    "authored_kinematic", "path_kinematic", "character_kinematic",
    "rigid_body_baked", "cloth_baked", "fluid_baked",
    "particle_field_bounded", "procedural_growth", "camera_kinematic", "hybrid",
}
REQUIRED_SHOT_FIELDS = (
    "unit_id", "motion_mode", "current_model", "domain",
    "boundary_policy", "causal_chain", "interactions",
    "validation_evidence", "status",
)


def validate_contract_data(contract: dict[str, Any], render_ids: list[str]) -> list[str]:
    errors: list[str] = []
    if contract.get("schema_version") != "1.0":
        errors.append("motion contract schema_version must be 1.0")
    if contract.get("status") != "design_contract_not_physics_approved":
        errors.append("motion contract must not claim physics approval without solver/cache/playback evidence")
    units = contract.get("units", {})
    expected_units = {
        "distance": "metre", "time": "second", "velocity": "metre_per_second",
        "acceleration": "metre_per_second_squared", "mass": "kilogram",
    }
    for key, expected in expected_units.items():
        if units.get(key) != expected:
            errors.append(f"units.{key} must be {expected}")
    fps_text = str(units.get("frame_rate", ""))
    if "fps" not in fps_text or "fps_base" not in fps_text:
        errors.append("units.frame_rate must include both scene FPS and fps_base")
    coords = contract.get("coordinate_system", {})
    if coords.get("up") != "+Z" or coords.get("gravity_m_per_s2") != [0, 0, -9.81]:
        errors.append("coordinate system must declare +Z up and the baseline -9.81 m/s^2 gravity")
    modes = set(contract.get("motion_modes", []))
    if not modes:
        errors.append("motion_modes must declare at least one supported mode")
    unknown_modes = modes - KNOWN_MODES
    if unknown_modes:
        errors.append(f"motion_modes contains unsupported declarations: {sorted(unknown_modes)}")
    domain_policy = contract.get("domain_policy", {})
    for field in ("required_fields", "boundary_behaviors", "forbidden_defaults"):
        if not isinstance(domain_policy.get(field), list) or not domain_policy[field]:
            errors.append(f"domain_policy.{field} must be a non-empty list")
    profiles = contract.get("physical_profiles", {})
    if not isinstance(profiles, dict):
        errors.append("physical_profiles must be an object keyed by project-specific physical profiles")

    if "render_units" in contract and "shots" in contract:
        return errors + ["declare render_units or legacy shots, not both"]
    units = contract.get("render_units", contract.get("shots"))
    if not isinstance(units, list) or not units:
        return errors + ["motion contract render_units (or legacy shots) must be a non-empty array"]
    unit_ids = [str(item.get("unit_id", "")) for item in units if isinstance(item, dict)]
    if len(unit_ids) != len(units):
        errors.append("every motion render-unit record must be an object with unit_id")
    if len(set(unit_ids)) != len(unit_ids):
        errors.append("motion render-unit IDs must be unique")
    if unit_ids != render_ids:
        errors.append(
            "motion render-unit coverage/order mismatch: "
            f"missing={sorted(set(render_ids) - set(unit_ids))}, "
            f"extra={sorted(set(unit_ids) - set(render_ids))}"
        )
    for item in units:
        if not isinstance(item, dict):
            continue
        uid = item.get("unit_id", "<unknown>")
        for field in REQUIRED_SHOT_FIELDS:
            if field not in item:
                errors.append(f"{uid}: missing {field}")
        if item.get("motion_mode") not in modes:
            errors.append(f"{uid}: unsupported motion_mode {item.get('motion_mode')!r}")
        for field in ("current_model", "domain", "boundary_policy", "causal_chain"):
            value = item.get(field)
            if not isinstance(value, str) or len(value.strip()) < 24:
                errors.append(f"{uid}: {field} must describe a concrete production constraint")
        for field in ("interactions", "validation_evidence"):
            value = item.get(field)
            if not isinstance(value, list) or not value or any(not isinstance(x, str) or len(x.strip()) < 6 for x in value):
                errors.append(f"{uid}: {field} must list explicit interaction/evidence records")
        spec = item.get("domain_spec", {})
        for field in ("domain_id", "bounds_status", "bounds_source", "active_interval_seconds",
                      "entry_exit_definition", "evidence_status"):
            if not isinstance(spec.get(field), str) or len(spec[field].strip()) < 8:
                errors.append(f"{uid}: domain_spec.{field} must be explicit")
        if spec.get("bounds_status") not in {"pending_blender_scene_probe", "measured_from_scene_probe"}:
            errors.append(f"{uid}: invalid domain bounds status")
        if spec.get("bounds_status") == "pending_blender_scene_probe" and spec.get("world_bounds_m") is not None:
            errors.append(f"{uid}: pending domain bounds must be null")
        if spec.get("bounds_status") == "measured_from_scene_probe":
            bounds = spec.get("world_bounds_m")
            if not isinstance(bounds, dict) or set(bounds) != {"min", "max"}:
                errors.append(f"{uid}: measured world_bounds_m must contain min/max")
        if not isinstance(spec.get("permitted_interactions"), list) or not spec["permitted_interactions"]:
            errors.append(f"{uid}: domain_spec.permitted_interactions must be non-empty")
        if not isinstance(spec.get("forbidden_interactions"), list) or not spec["forbidden_interactions"]:
            errors.append(f"{uid}: domain_spec.forbidden_interactions must be non-empty")
        if item.get("status") not in {"design_contract_not_physics_approved", "design_contract_added_visual_and_solver_verification_pending", "solver_evidence_pending_visual_review"}:
            errors.append(f"{uid}: status must remain unapproved until Blender and human review evidence exists")
    return errors


def validate_source(root: Path, project: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    if project and project.get("creative_validation_profile") == "generic_v1":
        return errors
    cityfilm = root / "cityfilm"
    if not cityfilm.is_dir():
        return ["cityfilm source directory is missing"]
    fps_patterns = (
        re.compile(r"\bfmod\s*\(\s*frame\s*\*"),
        re.compile(r"\bframe\s*\*\s*(?:\d|\{)"),
        re.compile(r"\bframe\s*/\s*24(?:\.0)?\b"),
    )
    for path in sorted(cityfilm.rglob("*.py")):
        if path.name == "timeline.py":
            continue
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            if any(pattern.search(line) for pattern in fps_patterns):
                errors.append(f"{path.relative_to(root)}:{line_no}: raw frame-based time formula; use seconds and effective FPS")
    anim_path = cityfilm / "anim.py"
    if anim_path.is_file():
        anim_text = anim_path.read_text(encoding="utf-8")
        if "end_behavior='error'" not in anim_text:
            errors.append("anim.Path must default to end_behavior='error'; hold/exit/loop must be explicit")
        if "s < 0.0 or s > self.total" not in anim_text:
            errors.append("anim.Path must reject samples outside [0, total] while accepting the exact endpoint")
        if "interpolation='centripetal'" not in anim_text or "self.n_segments = len(self.pts) if self.loop else len(self.pts) - 1" not in anim_text:
            errors.append("anim.Path must arc-length sample smooth paths and include the closing segment for loops")
    fx_path = cityfilm / "fx.py"
    if fx_path.is_file():
        fx_text = fx_path.read_text(encoding="utf-8")
        if "def drift(" not in fx_text or "particle_life" not in fx_text:
            errors.append("fx.drift must apply a finite per-particle lifetime")
        if "def rain(" not in fx_text or "scene.ray_cast(" not in fx_text:
            errors.append("fx.rain must support scene-geometry occlusion ray casts")
    for path in (cityfilm / "act1.py", cityfilm / "act2.py", cityfilm / "act3.py"):
        if path.is_file() and "fx.rain(" in path.read_text(encoding="utf-8"):
            source = path.read_text(encoding="utf-8")
            if re.search(r"fx\.rain\([^\n]*scene=sh\.sc", source) is None:
                errors.append(f"{path.relative_to(root)}: rain call must pass the active scene for surface occlusion")
    return errors


def validate(root: Path) -> list[str]:
    root = root.resolve()
    try:
        project = json.loads((root / "production/project.json").read_text(encoding="utf-8"))
        contract_path = project.get("production_documents", {}).get("motion_physics_contract")
        if not isinstance(contract_path, str) or not contract_path:
            return ["production/project.json must declare production_documents.motion_physics_contract"]
        candidate = Path(contract_path)
        if candidate.is_absolute() or ".." in candidate.parts:
            return ["motion contract path must be project-relative and cannot traverse directories"]
        contract = json.loads((root / candidate).read_text(encoding="utf-8"))
        sys.path.insert(0, str(root))
        timeline = importlib.import_module(project["timeline_module"])
        rows = timeline.layout()
        kinds = {"shot", "unit", "segment", "simulation", "scene"}
        render_ids = [str(row[0]) for row in rows if len(row) > 1 and row[1] in kinds]
        errors = validate_contract_data(contract, render_ids)
        errors.extend(validate_source(root, project))
        return errors
    except (OSError, KeyError, TypeError, ValueError, ImportError, SyntaxError, json.JSONDecodeError) as exc:
        return [f"cannot load motion/physics contract: {exc}"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".")
    args = parser.parse_args()
    errors = validate(Path(args.project_root))
    if errors:
        for error in errors:
            print(f"MOTION ERROR: {error}", file=sys.stderr)
        return 2
    project_root = Path(args.project_root).resolve()
    data = json.loads((project_root / "production/motion_physics_contract.json").read_text(encoding="utf-8"))
    records = data.get("render_units", data.get("shots", []))
    print(f"MOTION CONTRACT OK: {len(records)} render units, domains, boundaries and causal chains")
    print("NOTE: source/contract validation is not solver verification or visual approval.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
