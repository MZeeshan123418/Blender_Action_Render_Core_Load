#!/usr/bin/env python3
"""Validate creative production records against timeline, narration and scene builders.

This checker validates the authored contract and production documentation. It does not
render frames or approve artistic quality.
"""
from __future__ import annotations

import argparse
import ast
import importlib
import json
import math
import sys
from pathlib import Path
from typing import Any


def _json(root: Path, relative: str) -> dict[str, Any] | list[Any]:
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"unsafe project document path: {relative!r}")
    path = root / rel
    return json.loads(path.read_text(encoding="utf-8"))


def discover_builder_ids(root: Path) -> set[str]:
    """Read BUILDERS mapping keys from act modules without importing Blender."""
    found: set[str] = set()
    for path in sorted((root / "cityfilm").glob("act*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in tree.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if not any(isinstance(t, ast.Name) and t.id == "BUILDERS" for t in targets):
                continue
            value_node = node.value
            # Builder values are function-name AST nodes, so literal_eval of the
            # entire mapping is intentionally avoided; extract only constant keys.
            if isinstance(value_node, ast.Dict):
                found.update(
                    key.value for key in value_node.keys
                    if isinstance(key, ast.Constant) and isinstance(key.value, str)
                )
    return found


def _find_function(tree: ast.AST, name: str) -> ast.FunctionDef | None:
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    return None


def _validate_code_contract(root: Path) -> list[str]:
    errors: list[str] = []
    # One-time planting is a story event, never an endlessly repeated modulo cycle.
    act3_path = root / "cityfilm" / "act3.py"
    if act3_path.is_file():
        tree = ast.parse(act3_path.read_text(encoding="utf-8"), filename=str(act3_path))
        fn = _find_function(tree, "build_S12")
        if fn and any(isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod) for n in ast.walk(fn)):
            errors.append("S12 plants a seed: modulo-based repetition is forbidden for this one-time action")
        if fn is None:
            errors.append("missing build_S12 implementation")
    # The child carries a paper pot in the screenplay and must receive a real prop.
    roof_path = root / "cityfilm" / "sets_roof.py"
    act4_path = root / "cityfilm" / "act4.py"
    if roof_path.is_file() and act4_path.is_file():
        roof_text = roof_path.read_text(encoding="utf-8")
        act4_text = act4_path.read_text(encoding="utf-8")
        if "kind == 'pot'" not in roof_text and 'kind == "pot"' not in roof_text:
            errors.append("continuity requires a paper pot, but sets_roof.props() has no pot implementation")
        if "prop_attached(sh, 'pot', yuna, 'hand.R')" not in act4_text and 'prop_attached(sh, "pot", yuna, "hand.R")' not in act4_text:
            errors.append("S15 must attach the paper pot to Yuna's hand.R")
    # The evacuation tin-clutch hand pose must not be overwritten in the same function.
    act2_path = root / "cityfilm" / "act2.py"
    if act2_path.is_file():
        tree = ast.parse(act2_path.read_text(encoding="utf-8"), filename=str(act2_path))
        fn = _find_function(tree, "build_S06")
        if fn:
            left_hand_writes = 0
            for node in ast.walk(fn):
                if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    for target in targets:
                        if (isinstance(target, ast.Subscript)
                            and isinstance(target.value, ast.Subscript)
                            and isinstance(target.value.value, ast.Name)
                            and target.value.value.id == "act_m"
                            and isinstance(target.value.slice, ast.Constant)
                            and target.value.slice.value == "hands"
                            and isinstance(target.slice, ast.Constant)
                            and target.slice.value == "L"):
                            left_hand_writes += 1
            if left_hand_writes > 1:
                errors.append("S06 overwrites Mira's left-hand pose; the tin-clutch action must have one authoritative assignment")
    # All frame/time conversion in shot builders must use the project's declared FPS.
    import re
    time_paths = sorted((root / "cityfilm").glob("act*.py")) + [root / "cityfilm" / "shot.py"]
    fps_pattern = re.compile(r"/\s*24(?:\.0)?\b|\*\s*24\b")
    for path in time_paths:
        if path.is_file() and fps_pattern.search(path.read_text(encoding="utf-8")):
            errors.append(f"{path.relative_to(root)} contains a hard-coded 24-fps conversion")

    return errors


def validate_data(
    root: Path,
    project: dict[str, Any],
    layout_rows: list[tuple],
    cards_doc: dict[str, Any],
    contract: dict[str, Any],
    continuity: dict[str, Any],
    narration: dict[str, Any],
    builder_ids: set[str],
) -> list[str]:
    errors: list[str] = []
    documents = project.get("production_documents")
    if not isinstance(documents, dict):
        errors.append("project.production_documents must declare creative_contract, shot_cards and continuity_ledger")
    if project.get("production_status") != "development_prototype":
        errors.append("production_status must remain development_prototype until actual preview and human approval evidence exists")
    if project.get("creative_approval_required") is not True:
        errors.append("creative_approval_required must be true")
    for key in ("creative_contract", "shot_cards", "continuity_ledger"):
        if not isinstance(documents, dict) or not isinstance(documents.get(key), str) or not documents[key].strip():
            errors.append(f"production_documents.{key} must be a project-relative path")
    if errors:
        return errors

    required_contract = ("intent", "audience", "audience_outcome", "central_question",
                         "logline", "theme", "story_spine", "world_rules",
                         "character_arcs", "visual_thesis", "visual_grammar",
                         "anti_patterns", "sequence_rules", "approvals")
    for key in required_contract:
        if key not in contract or contract[key] in (None, "", [], {}):
            errors.append(f"creative contract missing substantive field: {key}")
    if len(contract.get("story_spine", [])) != 4:
        errors.append("creative contract must define four act-level story turns")
    if len(contract.get("anti_patterns", [])) < 8:
        errors.append("creative contract needs explicit anti-patterns")
    grammar = contract.get("visual_grammar", {})
    for key in ("shape", "palette", "value", "camera", "lighting", "materials", "motion"):
        if not grammar.get(key):
            errors.append(f"visual grammar missing {key}")

    # Timeline must be continuous, monotonic and have a declared, realistic runtime.
    if not layout_rows:
        errors.append("timeline.layout() is empty")
        return errors
    previous_end = 0.0
    fps = project.get("frame_rate")
    render_kinds = {"shot", "unit", "segment", "simulation", "scene"}
    render_rows = []
    seen_timeline: set[str] = set()
    for row in layout_rows:
        if len(row) < 4:
            errors.append(f"malformed timeline row: {row!r}")
            continue
        uid, kind, start, duration = str(row[0]), row[1], float(row[2]), float(row[3])
        if uid in seen_timeline:
            errors.append(f"duplicate timeline ID: {uid}")
        seen_timeline.add(uid)
        if not math.isfinite(start) or not math.isfinite(duration) or duration <= 0:
            errors.append(f"invalid timeline time range for {uid}")
        if abs(start - previous_end) > (1.0 / float(fps or 24)) + 1e-6:
            errors.append(f"timeline gap/overlap before {uid}: expected {previous_end:.3f}s, got {start:.3f}s")
        previous_end = start + duration
        if kind in render_kinds:
            render_rows.append(row)
    actual_runtime = previous_end
    target = project.get("runtime_target_seconds")
    tolerance = project.get("runtime_tolerance_seconds")
    if not isinstance(target, (int, float)) or not isinstance(tolerance, (int, float)):
        errors.append("runtime_target_seconds and runtime_tolerance_seconds must be declared")
    elif abs(actual_runtime - float(target)) > float(tolerance):
        errors.append(f"runtime mismatch: timeline={actual_runtime:.3f}s target={float(target):.3f}s tolerance={float(tolerance):.3f}s")

    timeline_ids = [str(row[0]) for row in render_rows]
    cards = cards_doc.get("cards") if isinstance(cards_doc, dict) else None
    if not isinstance(cards, list):
        errors.append("shot_cards document must contain a cards array")
        return errors
    card_ids = [str(c.get("unit_id", "")) for c in cards if isinstance(c, dict)]
    if len(card_ids) != len(cards):
        errors.append("every shot card must be an object with unit_id")
    if len(set(card_ids)) != len(card_ids):
        errors.append("shot card unit IDs must be unique")
    if set(card_ids) != set(timeline_ids):
        errors.append(f"shot card coverage mismatch: missing={sorted(set(timeline_ids)-set(card_ids))}, extra={sorted(set(card_ids)-set(timeline_ids))}")
    if card_ids != timeline_ids:
        errors.append("shot cards must appear in the same order as timeline render units")
    builder_missing = set(timeline_ids) - builder_ids
    builder_extra = builder_ids - set(timeline_ids)
    if builder_missing or builder_extra:
        errors.append(f"scene builder coverage mismatch: missing={sorted(builder_missing)}, extra={sorted(builder_extra)}")

    row_by_id = {str(row[0]): row for row in render_rows}
    used_narration: list[str] = []
    required_text = ("dramatic_function", "story_goal", "obstacle", "meaningful_change",
                     "subject", "action", "visual_hook", "continuity_in", "continuity_out")
    for card in cards:
        if not isinstance(card, dict):
            continue
        uid = str(card.get("unit_id", ""))
        for key in required_text:
            value = card.get(key)
            if not isinstance(value, str) or len(value.strip()) < 20:
                errors.append(f"{uid}: {key} must contain a specific, substantive statement")
        if not isinstance(card.get("act"), int) or card.get("act") not in (1, 2, 3, 4):
            errors.append(f"{uid}: act must be an integer from 1 to 4")
        hierarchy = card.get("visual_hierarchy")
        if (not isinstance(hierarchy, list) or len(hierarchy) != 3
                or any(not isinstance(x, str) or len(x.strip()) < 5 for x in hierarchy)
                or len({x.strip().casefold() for x in hierarchy if isinstance(x, str)}) != 3):
            errors.append(f"{uid}: visual_hierarchy must define three distinct reads")
        staging = card.get("staging", {})
        for key in ("foreground", "midground", "background", "negative_space"):
            if not isinstance(staging.get(key), str) or len(staging[key].strip()) < 5:
                errors.append(f"{uid}: staging.{key} is required")
        camera = card.get("camera", {})
        for key in ("shot_scale", "movement", "motivation", "focus_target", "entry_frame", "exit_frame"):
            if not isinstance(camera.get(key), str) or len(camera[key].strip()) < 5:
                errors.append(f"{uid}: camera.{key} is required")
        if not isinstance(camera.get("focal_length_mm"), (int, float)) or not 8 <= camera["focal_length_mm"] <= 300:
            errors.append(f"{uid}: camera.focal_length_mm must be between 8 and 300")
        beats = card.get("action_beats")
        if not isinstance(beats, list) or len(beats) < 3:
            errors.append(f"{uid}: at least three timed action beats are required")
        else:
            at_values = []
            for beat in beats:
                if not isinstance(beat, dict) or not isinstance(beat.get("at"), (int, float)):
                    errors.append(f"{uid}: action beat requires normalized 'at'")
                    continue
                at_values.append(float(beat["at"]))
                for field in ("action", "visible_result"):
                    if not isinstance(beat.get(field), str) or len(beat[field].strip()) < 8:
                        errors.append(f"{uid}: action beat {field} must state what is seen")
            if at_values != sorted(at_values) or at_values[0] != 0.0 or at_values[-1] != 1.0 or any(b <= a for a, b in zip(at_values, at_values[1:])):
                errors.append(f"{uid}: action beats must be ordered from 0.0 to 1.0")
        for key in ("sound", "props", "anti_patterns", "acceptance"):
            if not isinstance(card.get(key), list) or not card[key]:
                errors.append(f"{uid}: {key} must be a non-empty list")
        if len(card.get("anti_patterns", [])) < 2 or len(card.get("acceptance", [])) < 2:
            errors.append(f"{uid}: define at least two failure modes and two acceptance checks")
        if not isinstance(card.get("lighting"), str) or len(card["lighting"].strip()) < 10:
            errors.append(f"{uid}: lighting intent is required")
        narr_ids = card.get("narration_ids")
        if not isinstance(narr_ids, list):
            errors.append(f"{uid}: narration_ids must be a list")
            narr_ids = []
        used_narration.extend(str(x) for x in narr_ids)
        if uid in row_by_id:
            row_cues = row_by_id[uid][4] if len(row_by_id[uid]) > 4 else []
            cue_ids = [str(cue[0]) for cue in row_cues]
            if [str(x) for x in narr_ids] != cue_ids:
                errors.append(f"{uid}: shot-card narration_ids do not match timeline cues {cue_ids}")
            shot_duration = float(row_by_id[uid][3])
            for cue in row_cues:
                if len(cue) < 3:
                    errors.append(f"{uid}: malformed narration cue {cue!r}")
                    continue
                nid, offset, duration = cue[0], float(cue[1]), float(cue[2])
                if nid not in narration:
                    errors.append(f"{uid}: narration cue {nid!r} missing from narration manifest")
                elif not isinstance(narration[nid].get("text"), str) or not narration[nid]["text"].strip():
                    errors.append(f"{uid}: narration {nid!r} has no text")
                if offset < 0 or duration <= 0 or offset + duration > shot_duration + (1.0 / float(fps or 24)):
                    errors.append(f"{uid}: narration cue {nid!r} falls outside the shot duration")

    manifest_ids = set(narration)
    used_ids = set(used_narration)
    if manifest_ids != used_ids:
        errors.append(f"narration coverage mismatch: unused={sorted(manifest_ids-used_ids)}, unknown={sorted(used_ids-manifest_ids)}")
    for nid, item in narration.items():
        if not isinstance(item, dict) or not isinstance(item.get("dur"), (int, float)) or item["dur"] <= 0:
            errors.append(f"narration {nid}: duration must be positive")

    # Continuity data is required for every principal character and hero prop.
    char_ids = {str(c.get("id")) for c in continuity.get("characters", []) if isinstance(c, dict)}
    required_chars = {"mira", "nana", "pico", "yuna", "tama"}
    if not required_chars.issubset(char_ids):
        errors.append(f"continuity missing principal characters: {sorted(required_chars-char_ids)}")
    prop_records = {str(p.get("id")): p for p in continuity.get("props", []) if isinstance(p, dict)}
    for pid in ("seed_tin", "trowel", "paper_pot"):
        if pid not in prop_records:
            errors.append(f"continuity missing hero prop record: {pid}")
    tin = prop_records.get("seed_tin", {})
    if tin.get("unique") is not True or len(tin.get("transfers", [])) < 2:
        errors.append("seed_tin must be unique and have two explicit, visible transfers")
    trowel = prop_records.get("trowel", {})
    if len(trowel.get("transfers", [])) < 1:
        errors.append("trowel transfer from Nana to Mira must be recorded")
    for collection in ("locations", "motifs"):
        items = continuity.get(collection)
        if not isinstance(items, list) or len(items) < 3:
            errors.append(f"continuity.{collection} must contain at least three records")
    return errors


def validate(project_root: Path) -> list[str]:
    root = project_root.resolve()
    try:
        project = _json(root, "production/project.json")
        profile = project.get("creative_validation_profile", "seeds_of_ash_narrative_v1")
        if profile == "generic_v1":
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from validate_production_contract import validate as validate_generic
            return validate_generic(root)
        if profile != "seeds_of_ash_narrative_v1":
            return [f"unknown creative_validation_profile: {profile!r}"]
        paths = project.get("production_documents", {})
        contract = _json(root, paths["creative_contract"])
        cards = _json(root, paths["shot_cards"])
        continuity = _json(root, paths["continuity_ledger"])
        narration = _json(root, project["narration_manifest"])
        if not isinstance(project.get("timeline_module"), str):
            return ["project.timeline_module must be declared"]
        sys.path.insert(0, str(root))
        module = importlib.import_module(project["timeline_module"])
        rows = module.layout()
        fps = getattr(module, "FPS", None)
        if fps != project.get("frame_rate"):
            return [f"timeline FPS {fps!r} does not match project frame_rate {project.get('frame_rate')!r}"]
        builder_ids = discover_builder_ids(root)
        errors = validate_data(root, project, rows, cards, contract, continuity, narration, builder_ids)
        errors.extend(_validate_code_contract(root))
        return errors
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError, ImportError, SyntaxError) as exc:
        return [f"cannot load creative production contract: {exc}"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".")
    args = parser.parse_args()
    errors = validate(Path(args.project_root))
    if errors:
        for error in errors:
            print(f"CREATIVE ERROR: {error}", file=sys.stderr)
        return 2
    root = Path(args.project_root).resolve()
    cards = json.loads((root / "production/shot_cards.json").read_text(encoding="utf-8"))["cards"]
    print(f"CREATIVE CONTRACT OK: {len(cards)} render units, shot cards, narration, continuity and builder coverage")
    print("NOTE: this is structural validation, not visual approval.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
