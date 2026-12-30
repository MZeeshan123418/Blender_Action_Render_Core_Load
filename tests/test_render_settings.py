from types import SimpleNamespace
import unittest

from scripts.render_settings import configure_samples
from scripts.pipeline.media_contract import gop_size_from_fps


class RenderEngineSettingsTests(unittest.TestCase):
    def test_eevee_sample_override(self):
        scene = SimpleNamespace(
            render=SimpleNamespace(engine="BLENDER_EEVEE_NEXT"),
            eevee=SimpleNamespace(taa_render_samples=16),
        )
        self.assertEqual(configure_samples(scene, 8), ("eevee_taa_render_samples", 8))
        self.assertEqual(scene.eevee.taa_render_samples, 8)

    def test_cycles_sample_override(self):
        scene = SimpleNamespace(
            render=SimpleNamespace(engine="CYCLES"),
            cycles=SimpleNamespace(samples=64),
        )
        self.assertEqual(configure_samples(scene, 24), ("cycles_samples", 24))
        self.assertEqual(scene.cycles.samples, 24)

    def test_workbench_uses_its_engine_defaults(self):
        scene = SimpleNamespace(render=SimpleNamespace(engine="BLENDER_WORKBENCH"))
        self.assertEqual(configure_samples(scene, 8), ("workbench_engine_default", None))

    def test_unknown_engine_fails_instead_of_using_eevee_property(self):
        scene = SimpleNamespace(render=SimpleNamespace(engine="THIRD_PARTY_RENDERER"))
        with self.assertRaisesRegex(ValueError, "engine adapter"):
            configure_samples(scene, 8)

    def test_samples_are_bounded_positive_integers(self):
        scene = SimpleNamespace(render=SimpleNamespace(engine="CYCLES"), cycles=SimpleNamespace(samples=16))
        for bad in (0, 129, 2.5, True):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                configure_samples(scene, bad)

    def test_fractional_frame_rate_gop_is_integer(self):
        self.assertEqual(gop_size_from_fps("24000/1001"), 24)
        self.assertEqual(gop_size_from_fps("30000/1001"), 30)
        self.assertEqual(gop_size_from_fps("25"), 25)

    def test_invalid_frame_rates_are_rejected(self):
        for bad in ("0", "-24", "not-a-rate"):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                gop_size_from_fps(bad)


if __name__ == "__main__":
    unittest.main()
