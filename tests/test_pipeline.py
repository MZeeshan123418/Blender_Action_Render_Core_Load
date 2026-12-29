from __future__ import annotations
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class PipelineContractTests(unittest.TestCase):
    def run_script(self, script: str, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "pipeline" / script), *args],
                              cwd=ROOT, capture_output=True, text=True, check=False)

    def make_unit_project(self, root: Path, count: int = 1, frames: int = 60) -> None:
        (root / "production").mkdir(parents=True, exist_ok=True)
        (root / "demo").mkdir(parents=True, exist_ok=True)
        (root / "demo" / "__init__.py").write_text("", encoding="utf-8")
        units = [f"LESSON{i:03d}" for i in range(count)]
        timeline_source = (
            f"FPS = 24\nUNITS = {[(u,) for u in units]!r}\n"
            f"def layout():\n    return {[ (u, 'segment', 0.0, frames/24.0, [], 1, u) for u in units ]!r}\n"
        )
        (root / "demo" / "timeline.py").write_text(timeline_source, encoding="utf-8")
        (root / "production" / "project.json").write_text(
            json.dumps({"timeline_module": "demo.timeline"}), encoding="utf-8"
        )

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
            self.assertEqual(plan["shot_matrix"], [{"shot": "S01"}])
            self.assertFalse(plan["full_timeline"])

    def test_planner_supports_declared_non_film_unit_timeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_unit_project(root, count=1, frames=60)
            result = self.run_script("plan_chunks.py", "--project-root", str(root),
                                     "--shots", "all", "--chunk-size", "24")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            plan = json.loads(result.stdout)
            self.assertEqual(plan["shot_matrix"], [{"shot": "LESSON000"}])
            self.assertTrue(plan["full_timeline"])
            self.assertEqual(plan["chunk_count"], 3)

    def test_master_contract_uses_declared_output_dimensions_and_timeline(self):
        sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
        import verify_master
        contract = verify_master.expected_contract(ROOT, 100)
        self.assertEqual(contract["fps"], 24)
        self.assertEqual(contract["width"], 1920)
        self.assertEqual(contract["height"], 1080)
        self.assertEqual(
            contract["expected_frames"],
            round(sum(row[3] for row in __import__("film.timeline", fromlist=["layout"]).layout()) * 24),
        )

    def test_planner_enforces_github_total_job_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_unit_project(root, count=100, frames=2)
            result = self.run_script("plan_chunks.py", "--project-root", str(root),
                                     "--shots", "all", "--chunk-size", "1")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("GitHub limit is 256", result.stderr)

    def test_planner_rejects_injected_shot_ids(self):
        result = self.run_script("plan_chunks.py", "--project-root", str(ROOT),
                                 "--shots", "S01;__import__('os').system('echo unsafe')",
                                 "--chunk-size", "24")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid render-unit ID syntax", result.stderr)

    def test_planner_rejects_out_of_bounds_chunk_size(self):
        result = self.run_script("plan_chunks.py", "--project-root", str(ROOT),
                                 "--shots", "S01", "--chunk-size", "0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("chunk-size", result.stderr)

if __name__ == "__main__":
    unittest.main()
