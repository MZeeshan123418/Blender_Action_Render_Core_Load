from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SetTimelineFpsTests(unittest.TestCase):
    def test_roof_imports_timeline_and_uses_effective_fps(self):
        source = (ROOT / "cityfilm" / "sets_roof.py").read_text(encoding="utf-8")
        self.assertIn("from film import timeline", source)
        self.assertIn("timeline.effective_fps()", source)
        self.assertNotIn("timeline.FPS", source)

    def test_aerial_uses_effective_fps(self):
        source = (ROOT / "cityfilm" / "sets_aerial.py").read_text(encoding="utf-8")
        self.assertIn("from film import timeline", source)
        self.assertIn("timeline.effective_fps()", source)
        self.assertNotIn("timeline.FPS", source)


if __name__ == "__main__":
    unittest.main()
