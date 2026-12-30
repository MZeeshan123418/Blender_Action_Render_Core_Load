from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
import validate_production_contract


class GenericProductionContractTests(unittest.TestCase):
    def make_project(self, root: Path, unit_ids=("LESSON001", "LESSON002")):
        (root / "production").mkdir(parents=True)
        (root / "demo").mkdir(parents=True)
        (root / "demo" / "__init__.py").write_text("", encoding="utf-8")
        rows = [(uid, "segment", i * 4.0, 4.0, [], 1, uid) for i, uid in enumerate(unit_ids)]
        (root / "demo" / "timeline.py").write_text(
            "FPS = 24\nFPS_BASE = 1.0\ndef layout(): return " + repr(rows) + "\n",
            encoding="utf-8")
        project = {
            "creative_validation_profile": "generic_v1",
            "format": "explainer",
            "timeline_module": "demo.timeline",
            "production_documents": {
                "production_brief": "production/production_brief.json",
                "render_unit_cards": "production/render_unit_cards.json",
                "entity_continuity": "production/entity_continuity.json",
                "motion_physics_contract": "production/motion_physics_contract.json"
            }
        }
        (root / "production" / "project.json").write_text(json.dumps(project), encoding="utf-8")
        brief = {
            "project_type": "explainer",
            "intent": "Explain a complex process through a clear sequence of visual demonstrations.",
            "audience": "Learners who need a visual introduction to the process.",
            "desired_outcome": "Viewers can describe the key stages and their relationships.",
            "creative_thesis": "Use restrained, legible diagrams and physical demonstrations.",
            "style_system": {"palette": ["neutral"], "typography": "clear"},
            "constraints": ["Keep labels readable at delivery size."],
            "anti_patterns": ["Do not add decorative motion without explanatory purpose."],
            "approval_gates": ["Subject expert checks claims and terminology."],
            "reference_sources": [{
                "title": "Blender Manual", "url": "https://docs.blender.org/manual/",
                "relevance": "Defines tool behavior used by the production.", "accessed_at": "2026-12-30"
            }]
        }
        (root / "production" / "production_brief.json").write_text(json.dumps(brief), encoding="utf-8")
        cards = []
        for uid in unit_ids:
            cards.append({
                "unit_id": uid,
                "purpose": "Show one step and explain why it matters to the overall process.",
                "subject_or_system": "The mechanism and its relevant interacting parts.",
                "action_or_operation": "The input changes and the system responds in a visible way.",
                "observable_result": "A measurable state change is visible and explained.",
                "visual_hierarchy": ["primary mechanism", "input and output", "context labels"],
                "layout": {"composition_strategy": "Keep the mechanism central.", "readability_strategy": "Separate labels from moving parts."},
                "view": {"view_type": "orthographic", "motivation": "Preserve dimensional comparisons.", "focus_target": "The main interacting components."},
                "continuity_in": "The system starts in a defined baseline state.",
                "continuity_out": "The system reaches a clearly described resulting state.",
                "acceptance": ["All parts remain visible.", "The state change is understandable."],
                "failure_modes": ["Labels overlap the subject.", "The change is visually ambiguous."],
                "operation_beats": [{"at": 0.0, "operation": "Establish baseline", "result": "Initial state is visible."},
                                    {"at": 1.0, "operation": "Apply input", "result": "Output state becomes visible."}]
            })
        (root / "production" / "render_unit_cards.json").write_text(json.dumps({"schema_version": "1.0", "units": cards}), encoding="utf-8")
        (root / "production" / "entity_continuity.json").write_text(
            json.dumps({"schema_version": "1.0", "entities": []}), encoding="utf-8")
        return project

    def test_non_narrative_project_passes_without_characters_or_acts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_project(root)
            self.assertEqual(validate_production_contract.validate(root), [])

    def test_missing_timeline_unit_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_project(root)
            path = root / "production/render_unit_cards.json"
            doc = json.loads(path.read_text(encoding="utf-8"))
            doc["units"].pop()
            path.write_text(json.dumps(doc), encoding="utf-8")
            errors = validate_production_contract.validate(root)
            self.assertTrue(any("coverage/order mismatch" in error for error in errors))

    def test_reference_sources_are_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_project(root)
            path = root / "production/production_brief.json"
            doc = json.loads(path.read_text(encoding="utf-8"))
            doc["reference_sources"] = []
            path.write_text(json.dumps(doc), encoding="utf-8")
            self.assertTrue(any("reference_sources" in error for error in validate_production_contract.validate(root)))

    def test_project_document_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self.make_project(root)
            project["production_documents"]["production_brief"] = "../private.json"
            (root / "production/project.json").write_text(json.dumps(project), encoding="utf-8")
            errors = validate_production_contract.validate(root)
            self.assertTrue(any("unsafe project document path" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
