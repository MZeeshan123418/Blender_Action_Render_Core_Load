from __future__ import annotations

import math
import unittest

from cityfilm.trajectory import (
    AABB, ballistic_position, ballistic_velocity, buoyant_rise_position,
    effective_fps, fade_envelope, frame_seconds, hermite_position,
    sphere_clearance, validate_samples,
)


class TrajectoryTests(unittest.TestCase):
    def test_blender_fps_base_is_respected(self):
        self.assertAlmostEqual(effective_fps(24, 1.001), 23.976023976, places=6)
        self.assertAlmostEqual(frame_seconds(25, 24, 1.0, 1), 1.0)

    def test_ballistic_drop_matches_gravity(self):
        p = ballistic_position((0, 0, 10), (0, 0, 0), (0, 0, -9.81), 1.0)
        v = ballistic_velocity((0, 0, 0), (0, 0, -9.81), 1.0)
        self.assertAlmostEqual(p[2], 5.095)
        self.assertAlmostEqual(v[2], -9.81)

    def test_ballistics_reject_negative_time(self):
        with self.assertRaises(ValueError):
            ballistic_position((0, 0, 0), (0, 0, 0), (0, 0, -9.81), -1)

    def test_buoyant_rise_starts_smoothly_and_approaches_terminal_speed(self):
        p0 = buoyant_rise_position((1, 2, 3), 0, 1.5, 0.7, (0.2, -0.1))
        p1 = buoyant_rise_position((1, 2, 3), 5, 1.5, 0.7, (0.2, -0.1))
        self.assertEqual(p0, (1, 2, 3))
        self.assertGreater(p1[2], 3)
        self.assertAlmostEqual(p1[0], 2.0)
        self.assertAlmostEqual(p1[1], 1.5)

    def test_domain_rejects_boundary_crossing(self):
        domain = AABB((0, 0, 0), (10, 10, 10), "test volume")
        self.assertTrue(domain.contains((0, 5, 10)))
        self.assertFalse(domain.contains((10.01, 5, 5)))
        self.assertEqual(len(validate_samples([(1, 1, 1), (11, 5, 5)], domain)), 1)

    def test_domain_margin_is_explicit(self):
        domain = AABB((0, 0, 0), (10, 10, 10))
        self.assertTrue(domain.contains((-0.1, 5, 5), margin=0.2))
        self.assertFalse(domain.contains((-0.3, 5, 5), margin=0.2))

    def test_sphere_clearance_detects_penetration(self):
        self.assertAlmostEqual(sphere_clearance((0, 0, 0), 1, (3, 0, 0), 1), 1)
        self.assertAlmostEqual(sphere_clearance((0, 0, 0), 1, (1.5, 0, 0), 1), -0.5)

    def test_hermite_respects_endpoints(self):
        self.assertEqual(hermite_position((0, 0, 0), (10, 0, 0), (1, 0, 0), (1, 0, 0), 0), (0, 0, 0))
        self.assertEqual(hermite_position((0, 0, 0), (10, 0, 0), (1, 0, 0), (1, 0, 0), 1), (10, 0, 0))

    def test_fade_hides_particle_at_spawn_and_exit(self):
        self.assertEqual(fade_envelope(0, 4, 0.5), 0)
        self.assertAlmostEqual(fade_envelope(0.25, 4, 0.5), 0.5)
        self.assertEqual(fade_envelope(2, 4, 0.5), 1)
        self.assertEqual(fade_envelope(4, 4, 0.5), 0)


if __name__ == "__main__":
    unittest.main()
