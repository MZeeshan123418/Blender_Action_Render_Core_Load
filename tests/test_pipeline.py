from __future__ import annotations
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class PipelineContractTests(unittest.TestCase):
    def run_script(self, script: str, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "pipeline" / script), *args],
                              cwd=ROOT, capture_output=True, text=True, check=False)

    def test_project_manifest_validates(self):
        result = self.run_script("validate_project.py", "--project-root", str(ROOT))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_planner_emits_bounded_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "plan.json"
            result = self.run_script("plan_chunks.py", "--project-root", str(ROOT),
                                     "--shots", "S01", "--chunk-size", "24", "--output", str(output))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            plan = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(plan["shot_count"], 1)
            self.assertGreater(plan["chunk_count"], 0)
            self.assertTrue(all(item["chunk"].startswith("S01:") for item in plan["chunks"]))

    def test_planner_rejects_injected_shot_ids(self):
        result = self.run_script("plan_chunks.py", "--project-root", str(ROOT),
                                 "--shots", "S01;__import__('os').system('echo unsafe')",
                                 "--chunk-size", "24")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid shot ID syntax", result.stderr)

    def test_planner_rejects_out_of_bounds_chunk_size(self):
        result = self.run_script("plan_chunks.py", "--project-root", str(ROOT),
                                 "--shots", "S01", "--chunk-size", "0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("chunk-size", result.stderr)

if __name__ == "__main__":
    unittest.main()
