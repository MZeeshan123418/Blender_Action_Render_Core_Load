from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
import film.timeline as timeline
import validate_creative


def context():
    project = json.loads((ROOT / "production/project.json").read_text(encoding="utf-8"))
    docs = project["production_documents"]
    cards = json.loads((ROOT / docs["shot_cards"]).read_text(encoding="utf-8"))
    contract = json.loads((ROOT / docs["creative_contract"]).read_text(encoding="utf-8"))
    continuity = json.loads((ROOT / docs["continuity_ledger"]).read_text(encoding="utf-8"))
    narration = json.loads((ROOT / project["narration_manifest"]).read_text(encoding="utf-8"))
    return project, cards, contract, continuity, narration


class CreativeContractTests(unittest.TestCase):
    def validate(self, project, cards, contract, continuity, narration, builders=None):
        return validate_creative.validate_data(
            ROOT, project, timeline.layout(), cards, contract, continuity, narration,
            validate_creative.discover_builder_ids(ROOT) if builders is None else builders,
        )

    def test_current_creative_package_passes(self):
        project, cards, contract, continuity, narration = context()
        self.assertEqual(self.validate(project, cards, contract, continuity, narration), [])

    def test_every_render_unit_has_exactly_one_card(self):
        project, cards, contract, continuity, narration = context()
        cards["cards"] = cards["cards"][:-1]
        errors = self.validate(project, cards, contract, continuity, narration)
        self.assertTrue(any("shot card coverage mismatch" in error for error in errors))

    def test_duplicate_card_id_is_rejected(self):
        project, cards, contract, continuity, narration = context()
        cards["cards"].append(copy.deepcopy(cards["cards"][0]))
        errors = self.validate(project, cards, contract, continuity, narration)
        self.assertTrue(any("must be unique" in error for error in errors))

    def test_narration_must_match_timeline(self):
        project, cards, contract, continuity, narration = context()
        card = next(item for item in cards["cards"] if item["unit_id"] == "S03")
        card["narration_ids"] = []
        errors = self.validate(project, cards, contract, continuity, narration)
        self.assertTrue(any("narration_ids do not match" in error for error in errors))

    def test_one_shot_action_beats_must_be_ordered(self):
        project, cards, contract, continuity, narration = context()
        card = next(item for item in cards["cards"] if item["unit_id"] == "S12")
        card["action_beats"][1]["at"] = 0.0
        errors = self.validate(project, cards, contract, continuity, narration)
        self.assertTrue(any("action beats must be ordered" in error for error in errors))

    def test_runtime_drift_is_rejected(self):
        project, cards, contract, continuity, narration = context()
        project["runtime_target_seconds"] += 10
        errors = self.validate(project, cards, contract, continuity, narration)
        self.assertTrue(any("runtime mismatch" in error for error in errors))

    def test_missing_scene_builder_is_rejected(self):
        project, cards, contract, continuity, narration = context()
        builders = validate_creative.discover_builder_ids(ROOT)
        builders.discard("S12")
        errors = self.validate(project, cards, contract, continuity, narration, builders)
        self.assertTrue(any("scene builder coverage mismatch" in error for error in errors))

    def test_duplicate_visual_reads_are_rejected(self):
        project, cards, contract, continuity, narration = context()
        card = next(item for item in cards["cards"] if item["unit_id"] == "S12")
        card["visual_hierarchy"][1] = card["visual_hierarchy"][0]
        errors = self.validate(project, cards, contract, continuity, narration)
        self.assertTrue(any("three distinct reads" in error for error in errors))

    def test_hero_prop_transfers_are_required(self):
        project, cards, contract, continuity, narration = context()
        tin = next(item for item in continuity["props"] if item["id"] == "seed_tin")
        tin["transfers"] = tin["transfers"][:1]
        errors = self.validate(project, cards, contract, continuity, narration)
        self.assertTrue(any("seed_tin must be unique" in error for error in errors))

    def test_code_level_story_and_prop_contracts_pass(self):
        self.assertEqual(validate_creative._validate_code_contract(ROOT), [])


if __name__ == "__main__":
    unittest.main()
