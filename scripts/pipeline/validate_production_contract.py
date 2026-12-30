#!/usr/bin/env python3
"""Validate project-neutral creative records against the render-unit timeline.

Unlike the Seeds of Ash regression profile, this validator supports narrative,
educational, scientific, product, data, motion-design and other visual projects
without imposing acts, characters, props or dialogue.
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

RENDER_KINDS = {"shot", "unit", "segment", "simulation", "scene"}
DOC_KEYS = ("production_brief", "render_unit_cards", "entity_continuity")


def _read_json(root: Path, relative: str) -> Any:
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError(f"unsafe project document path: {relative!r}")
    path = root / rel
    resolved = path.resolve()
    if root.resolve() not in resolved.parents:
        raise ValueError(f"project document escapes project root: {relative!r}")
    if not resolved.is_file():
        raise ValueError(f"project document does not exist: {relative!r}")
    return json.loads(resolved.read_text(encoding="utf-8"))


def _text(value: Any, minimum: int = 8) -> bool:
    return isinstance(value, str) and len(value.strip()) >= minimum


def _timeline_ids(root: Path, module_name: str) -> list[str]:
    sys.path.insert(0, str(root))
    # Remove both the leaf module and its top-level package to avoid cross-project
    # imports when the validator is used repeatedly in one Python test process.
    package = module_name.split(".", 1)[0]
    for cached in list(sys.modules):
        if cached == package or cached.startswith(package + "."):
            sys.modules.pop(cached, None)
    module = importlib.import_module(module_name)
    rows = module.layout()
    return [str(row[0]) for row in rows if len(row) > 1 and row[1] in RENDER_KINDS]


def validate(project_root: Path) -> list[str]:
    root = project_root.resolve()
    errors: list[str] = []
    try:
        project = _read_json(root, "production/project.json")
        if project.get("creative_validation_profile") != "generic_v1":
            return ["generic production validator requires creative_validation_profile='generic_v1'"]
        docs = project.get("production_documents")
        if not isinstance(docs, dict):
            return ["production_documents must be an object"]
        for key in DOC_KEYS:
            if not isinstance(docs.get(key), str) or not docs[key].strip():
                errors.append(f"production_documents.{key} must be a project-relative path")
        if errors:
            return errors

        brief = _read_json(root, docs["production_brief"])
        cards_doc = _read_json(root, docs["render_unit_cards"])
        continuity = _read_json(root, docs["entity_continuity"])

        required_brief = ("project_type", "intent", "audience", "desired_outcome",
                          "creative_thesis", "style_system", "constraints",
                          "anti_patterns", "approval_gates", "reference_sources")
        for key in required_brief:
            if key not in brief or brief[key] in (None, "", [], {}):
                errors.append(f"production brief missing substantive field: {key}")
        if brief.get("project_type") != project.get("format"):
            errors.append("production_brief.project_type must match production/project.json format")
        for key in ("intent", "audience", "desired_outcome", "creative_thesis"):
            if not _text(brief.get(key), 16):
                errors.append(f"production_brief.{key} must be a specific statement")
        if not isinstance(brief.get("style_system"), dict) or not brief["style_system"]:
            errors.append("production_brief.style_system must be a non-empty object")
        for key in ("constraints", "anti_patterns", "approval_gates"):
            values = brief.get(key)
            if not isinstance(values, list) or not values or any(not _text(x, 6) for x in values):
                errors.append(f"production_brief.{key} must be a non-empty list of explicit rules")
        sources = brief.get("reference_sources")
        if not isinstance(sources, list) or not sources:
            errors.append("production_brief.reference_sources must include researched sources")
        else:
            for i, source in enumerate(sources):
                if not isinstance(source, dict):
                    errors.append(f"reference_sources[{i}] must be an object")
                    continue
                if not _text(source.get("title")) or not _text(source.get("relevance")):
                    errors.append(f"reference_sources[{i}] needs title and relevance")
                parsed = urlparse(str(source.get("url", "")))
                if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                    errors.append(f"reference_sources[{i}].url must be an absolute HTTP(S) URL")
                if not _text(source.get("accessed_at"), 8):
                    errors.append(f"reference_sources[{i}].accessed_at is required")

        if not isinstance(cards_doc, dict) or not isinstance(cards_doc.get("units"), list):
            return errors + ["render_unit_cards must contain a units array"]
        cards = cards_doc["units"]
        timeline_ids = _timeline_ids(root, project["timeline_module"])
        if not timeline_ids:
            errors.append("timeline contains no renderable units")
        card_ids = [str(c.get("unit_id", "")) for c in cards if isinstance(c, dict)]
        if len(card_ids) != len(cards):
            errors.append("every render-unit card must be an object with unit_id")
        if len(set(card_ids)) != len(card_ids):
            errors.append("render-unit card IDs must be unique")
        if card_ids != timeline_ids:
            errors.append("render-unit card coverage/order mismatch: "
                          f"missing={sorted(set(timeline_ids) - set(card_ids))}, "
                          f"extra={sorted(set(card_ids) - set(timeline_ids))}")

        for card in cards:
            if not isinstance(card, dict):
                continue
            uid = str(card.get("unit_id", "<unknown>"))
            for key in ("purpose", "subject_or_system", "action_or_operation",
                        "observable_result", "continuity_in", "continuity_out"):
                if not _text(card.get(key), 16):
                    errors.append(f"{uid}: {key} must describe a specific visible purpose or state")
            hierarchy = card.get("visual_hierarchy")
            if (not isinstance(hierarchy, list) or len(hierarchy) != 3
                    or any(not _text(x, 5) for x in hierarchy)
                    or len({x.strip().casefold() for x in hierarchy if isinstance(x, str)}) != 3):
                errors.append(f"{uid}: visual_hierarchy must contain three distinct reads")
            layout = card.get("layout")
            for key in ("composition_strategy", "readability_strategy"):
                if not isinstance(layout, dict) or not _text(layout.get(key), 8):
                    errors.append(f"{uid}: layout.{key} is required")
            view = card.get("view")
            for key in ("view_type", "motivation", "focus_target"):
                if not isinstance(view, dict) or not _text(view.get(key), 5):
                    errors.append(f"{uid}: view.{key} is required")
            for key in ("acceptance", "failure_modes"):
                values = card.get(key)
                if not isinstance(values, list) or len(values) < 2 or any(not _text(x, 6) for x in values):
                    errors.append(f"{uid}: {key} must contain at least two explicit checks")
            beats = card.get("operation_beats", [])
            if not isinstance(beats, list):
                errors.append(f"{uid}: operation_beats must be an array when supplied")
            else:
                last = -1.0
                for beat in beats:
                    if not isinstance(beat, dict) or not isinstance(beat.get("at"), (int, float)):
                        errors.append(f"{uid}: each operation beat needs a numeric 'at' value")
                        continue
                    at = float(beat["at"])
                    if (not 0.0 <= at <= 1.0 or at <= last
                            or not _text(beat.get("operation")) or not _text(beat.get("result"))):
                        errors.append(f"{uid}: operation_beats must be ordered normalized operations with visible results")
                    last = at

        if not isinstance(continuity, dict) or not isinstance(continuity.get("entities"), list):
            errors.append("entity_continuity must contain an entities array")
        else:
            entity_ids = []
            for entity in continuity["entities"]:
                if not isinstance(entity, dict) or not _text(entity.get("id"), 1):
                    errors.append("every continuity entity needs a stable id")
                    continue
                entity_ids.append(entity["id"])
                for key in ("category", "initial_state", "final_state"):
                    if not _text(entity.get(key), 5):
                        errors.append(f"continuity entity {entity['id']}: {key} is required")
                transitions = entity.get("state_transitions", [])
                if not isinstance(transitions, list):
                    errors.append(f"continuity entity {entity['id']}: state_transitions must be an array")
                    continue
                for transition in transitions:
                    if (not isinstance(transition, dict) or not _text(transition.get("cause"))
                            or not _text(transition.get("result"))):
                        errors.append(f"continuity entity {entity['id']}: each transition needs a cause and result")
            if len(entity_ids) != len(set(entity_ids)):
                errors.append("continuity entity IDs must be unique")

        return errors
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError,
            ImportError, AttributeError, SyntaxError) as exc:
        return [f"cannot load generic production contract: {exc}"]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".")
    args = parser.parse_args()
    errors = validate(Path(args.project_root))
    for error in errors:
        print(f"PRODUCTION CONTRACT ERROR: {error}")
    raise SystemExit(2 if errors else 0)
