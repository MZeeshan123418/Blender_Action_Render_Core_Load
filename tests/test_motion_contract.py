from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
import validate_motion


def load_contract():
    return json.loads((ROOT / "production/motion_physics_contract.json").read_text(encoding="utf-8"))


def render_ids():
    from film import timeline
    kinds = {"shot", "unit", "segment", "simulation", "scene"}
    return [str(row[0]) for row in timeline.layout() if len(row) > 1 and row[1] in kinds]


class MotionContractTests(unittest.TestCase):
    def test_current_motion_contract_passes(self):
        self.assertEqual(validate_motion.validate_contract_data(load_contract(), render_ids()), [])

    def test_missing_shot_contract_is_rejected(self):
        contract = load_contract()
        contract["shots"] = contract["shots"][:-1]
        errors = validate_motion.validate_contract_data(contract, render_ids())
        self.assertTrue(any("coverage/order mismatch" in error for error in errors))

    def test_unknown_motion_mode_is_rejected(self):
        contract = load_contract()
        contract["shots"][0]["motion_mode"] = "magic_teleport"
        errors = validate_motion.validate_contract_data(contract, render_ids())
        self.assertTrue(any("unsupported motion_mode" in error for error in errors))

    def test_empty_boundary_policy_is_rejected(self):
        contract = load_contract()
        contract["shots"][0]["boundary_policy"] = ""
        errors = validate_motion.validate_contract_data(contract, render_ids())
        self.assertTrue(any("boundary_policy" in error for error in errors))

    def test_physics_must_remain_pending(self):
        contract = load_contract()
        contract["shots"][0]["status"] = "physics_approved"
        errors = validate_motion.validate_contract_data(contract, render_ids())
        self.assertTrue(any("status must remain pending" in error for error in errors))

    def test_source_contract_has_no_raw_24fps_formula(self):
        errors = validate_motion.validate_source(ROOT)
        self.assertEqual(errors, [])

    def test_path_sampler_declares_smooth_and_linear_modes(self):
        source = (ROOT / "cityfilm/anim.py").read_text(encoding="utf-8")
        self.assertIn("interpolation='centripetal'", source)
        self.assertIn("interpolation must be centripetal or linear", source)
        self.assertIn("self.n_segments = len(self.pts) if self.loop else len(self.pts) - 1", source)

    def test_path_accepts_exact_final_endpoint(self):
        source = (ROOT / "cityfilm/anim.py").read_text(encoding="utf-8")
        self.assertIn("s < 0.0 or s > self.total", source)
        self.assertIn("if not self.loop and s >= self.total", source)
        self.assertNotIn("s < 0.0 or s >= self.total", source)

    def test_generic_contract_can_have_one_render_unit(self):
        contract = load_contract()
        contract["render_units"] = [copy.deepcopy(contract["shots"][0])]
        contract["render_units"][0]["unit_id"] = "LESSON001"
        contract.pop("shots")
        self.assertEqual(validate_motion.validate_contract_data(contract, ["LESSON001"]), [])

    def test_generic_contract_accepts_variable_render_unit_count(self):
        contract = load_contract()
        contract["render_units"] = copy.deepcopy(contract["shots"][:2])
        contract["render_units"][0]["unit_id"] = "UNIT001"
        contract["render_units"][1]["unit_id"] = "UNIT002"
        contract.pop("shots")
        self.assertEqual(validate_motion.validate_contract_data(contract, ["UNIT001", "UNIT002"]), [])

    def test_contract_rejects_both_unit_keys(self):
        contract = load_contract()
        contract["render_units"] = copy.deepcopy(contract["shots"])
        errors = validate_motion.validate_contract_data(contract, render_ids())
        self.assertTrue(any("not both" in error for error in errors))

    def test_path_default_is_fail_fast(self):
        anim = (ROOT / "cityfilm/anim.py").read_text(encoding="utf-8")
        self.assertIn("end_behavior='error'", anim)
        self.assertIn("end_behavior='exit'", (ROOT / "cityfilm/vehicles.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
