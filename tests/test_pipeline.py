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

    def test_reusable_scene_artifact_contains_simulation_cache_sidecars(self):
        workflow = (ROOT / ".github" / "workflows" / "render-reusable.yml").read_text(encoding="utf-8")
        self.assertIn("path: project/build/shots/", workflow)
        self.assertNotIn("path: project/build/shots/${{ matrix.shot }}.blend", workflow)
        farm_docs = (ROOT / "docs" / "pipeline" / "RENDER_FARM.md").read_text(encoding="utf-8")
        self.assertIn("blendcache_*", farm_docs)
        self.assertIn("relative paths", farm_docs)

    def test_project_format_validator_matches_schema_catalog(self):
        from scripts.pipeline.validate_project import SUPPORTED_FORMATS
        schema = json.loads((ROOT / "schemas" / "project.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(SUPPORTED_FORMATS, set(schema["properties"]["format"]["enum"]))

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
        self.assertEqual(contract["fps"], "24")
        self.assertEqual(contract["width"], 1920)
        self.assertEqual(contract["height"], 1080)
        self.assertEqual(
            contract["expected_frames"],
            round(sum(row[3] for row in __import__("film.timeline", fromlist=["layout"]).layout()) * 24),
        )

    def test_planner_preserves_fractional_blender_timebase(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "production").mkdir(parents=True)
            (root / "demo").mkdir(parents=True)
            (root / "demo" / "__init__.py").write_text("", encoding="utf-8")
            (root / "production" / "project.json").write_text(
                json.dumps({"timeline_module": "demo.timeline", "frame_rate": 24, "frame_rate_base": 1.001}),
                encoding="utf-8",
            )
            (root / "demo" / "timeline.py").write_text(
                "FPS = 24\nFPS_BASE = 1.001\nUNITS = [('LESSON001',)]\n"
                "def layout(): return [('LESSON001', 'segment', 0.0, 10.0, [], 1, 'lesson')]\n",
                encoding="utf-8",
            )
            result = self.run_script("plan_chunks.py", "--project-root", str(root),
                                     "--shots", "all", "--chunk-size", "60")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            plan = json.loads(result.stdout)
            self.assertEqual(plan["fps"], "24000/1001")
            self.assertEqual(plan["chunk_count"], 4)
            self.assertEqual(plan["fps_numerator"], 24000)
            self.assertEqual(plan["fps_denominator"], 1001)

    def test_master_finishing_is_neutral_without_explicit_project_grade(self):
        sys.path.insert(0, str(ROOT))
        from scripts.pipeline.finish import build_filter_chain
        self.assertEqual(build_filter_chain("scale=1920:1080", "pad=1920:1080"),
                         "scale=1920:1080,pad=1920:1080")

    def test_master_finishing_applies_only_explicit_project_grade(self):
        sys.path.insert(0, str(ROOT))
        from scripts.pipeline.finish import build_filter_chain
        value = build_filter_chain("scale=1920:1080", "pad=1920:1080",
                                   {"contrast": 1.04, "grain": 3.0})
        self.assertIn("eq=contrast=1.040000", value)
        self.assertIn("noise=alls=3.000", value)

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

    def test_asset_manifest_sync_tracks_sources_and_derived_outputs(self):
        sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
        import sync_asset_manifest
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "models" / "demo"
            folder.mkdir(parents=True)
            (folder / "demo.gltf").write_bytes(b"raw gltf")
            (folder / "demo_lite.glb").write_bytes(b"optimized glb")
            record = {
                "type": "models", "id": "demo", "license": "CC0 1.0",
                "files": [], "source_files": [], "derived_files": [],
            }
            refreshed = sync_asset_manifest.refresh_record(root, record)
            self.assertEqual(refreshed["source_files"], ["models/demo/demo.gltf"])
            self.assertEqual(refreshed["derived_files"], ["models/demo/demo_lite.glb"])
            self.assertEqual(
                set(refreshed["git_blob_sha1"]),
                {"models/demo/demo.gltf", "models/demo/demo_lite.glb"},
            )

    def test_asset_manifest_sync_cli_writes_manifest_atomically(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "assets"
            folder = root / "models" / "demo"
            folder.mkdir(parents=True)
            (folder / "demo.glb").write_bytes(b"sample model bytes")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps([{
                "type": "models", "id": "demo", "license": "CC0 1.0",
                "files": [], "source_files": [], "derived_files": []
            }]), encoding="utf-8")
            result = self.run_script("sync_asset_manifest.py", "--assets", str(root))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            updated = json.loads(manifest.read_text(encoding="utf-8"))[0]
            self.assertEqual(updated["files"], ["models/demo/demo.glb"])
            self.assertEqual(len(updated["git_blob_sha1"]["models/demo/demo.glb"]), 40)
            self.assertFalse((root / "manifest.json.part").exists())

    def test_asset_manifest_validator_detects_tampered_file(self):
        sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
        import validate_asset_manifest
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "models" / "demo"
            folder.mkdir(parents=True)
            asset = folder / "demo.glb"
            asset.write_bytes(b"valid model bytes")
            relative = "models/demo/demo.glb"
            record = {
                "schema_version": "2.0",
                "type": "models",
                "id": "demo",
                "source": "Poly Haven",
                "source_page_url": "https://polyhaven.com/a/demo",
                "license": "CC0 1.0",
                "license_url": "https://polyhaven.com/license",
                "files": [relative],
                "source_files": [relative],
                "derived_files": [],
                "md5": { "demo.glb": hashlib.md5(asset.read_bytes()).hexdigest() },
            }
            record = __import__("sync_asset_manifest").refresh_record(root, record)
            manifest_path = root / "manifest.json"
            catalog_path = root / "catalog.json"
            manifest_path.write_text(json.dumps([record]), encoding="utf-8")
            catalog_path.write_text(json.dumps([{"type":"models","id":"demo"}]), encoding="utf-8")
            errors = validate_asset_manifest.validate(root, manifest_path, catalog_path)
            self.assertEqual(errors, [])
            asset.write_bytes(b"tampered bytes")
            errors = validate_asset_manifest.validate(root, manifest_path, catalog_path)
            self.assertTrue(any("Git blob SHA-1 mismatch" in error for error in errors))
            self.assertTrue(any("upstream MD5 mismatch" in error for error in errors))

if __name__ == "__main__":
    unittest.main()
