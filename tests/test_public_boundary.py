from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
import validate_public_boundary as boundary


class PublicBoundaryTests(unittest.TestCase):
    def test_current_public_tree_passes(self):
        self.assertEqual(boundary.validate_repository(ROOT), [])

    def test_private_asset_or_credential_paths_are_rejected(self):
        errors = boundary.check_paths(
            ["assets/private/hero.blend", "notes/session.rdp"],
            set(), set(),
        )
        self.assertTrue(any("unapproved tracked asset path" in x for x in errors))
        self.assertTrue(any("credential/private path pattern" in x for x in errors))

    def test_unapproved_binary_is_not_in_asset_allowlist(self):
        errors = boundary.check_paths(["assets/cache/model.glb"], set(), set())
        self.assertTrue(any("unapproved tracked asset path" in x for x in errors))

    def test_high_confidence_token_patterns_are_detected(self):
        token = "gh" + "p_" + ("A" * 40)
        errors = boundary.scan_text("example.txt", "credential = " + token)
        self.assertEqual(len(errors), 1)

    def test_bearer_secret_pattern_is_detected(self):
        value = "Bearer " + ("T" * 40)
        errors = boundary.scan_text("example.txt", value)
        self.assertEqual(len(errors), 1)


if __name__ == "__main__":
    unittest.main()
