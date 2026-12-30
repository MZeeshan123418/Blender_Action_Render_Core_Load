from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PropHandoffImportTests(unittest.TestCase):
    def test_handoff_helper_is_defined_in_shot_module(self):
        source = (ROOT / "cityfilm" / "shot.py").read_text(encoding="utf-8")
        self.assertIn("def handoff_prop_frame(", source)

    def test_both_handoff_callers_import_the_shared_helper(self):
        for relative in ("cityfilm/act1b.py", "cityfilm/act4.py"):
            source = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("from .shot import", source)
            import_line = next(line for line in source.splitlines() if line.startswith("from .shot import"))
            self.assertIn("handoff_prop_frame", import_line)
            self.assertIn("handoff_prop_frame(", source)


if __name__ == "__main__":
    unittest.main()
