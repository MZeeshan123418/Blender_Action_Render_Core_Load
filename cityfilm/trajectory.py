"""Deterministic trajectory and domain math shared by Blender motion tools and CI.

Pure Python: deliberately has no bpy/mathutils dependency so contracts can be unit-tested
outside Blender. Distances are metres, time is seconds, velocities are m/s.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable, Sequence

Vec3 = tuple[float, float, float]


def effective_fps(fps: float, fps_base: float = 1.0) -> float:
    """Blender's effective frame rate (fps / fps_base), validated."""
    fps = float(fps)
    fps_base = float(fps_base)
    if not math.isfinite(fps) or not math.isfinite(fps_base) or fps <= 0 or fps_base <= 0:
        raise ValueError("fps and fps_base must be finite positive numbers")
    return fps / fps_base


def frame_seconds(frame: float, fps: float, fps_base: float = 1.0, frame_start: float = 1.0) -> float:
    """Convert a Blender frame to elapsed seconds relative to the scene start."""
    return (float(frame) - float(frame_start)) / effective_fps(fps, fps_base)


def _vec(v: Sequence[float]) -> Vec3:
    if len(v) != 3:
        raise ValueError("a 3D vector must have exactly three components")
    out = tuple(float(x) for x in v)
    if not all(math.isfinite(x) for x in out):
        raise ValueError("vector components must be finite")
    return out  # type: ignore[return-value]


def add(a: Sequence[float], b: Sequence[float]) -> Vec3:
    a, b = _vec(a), _vec(b)
    return tuple(a[i] + b[i] for i in range(3))  # type: ignore[return-value]


def scale(v: Sequence[float], factor: float) -> Vec3:
    v = _vec(v)
    factor = float(factor)
    if not math.isfinite(factor):
        raise ValueError("scale factor must be finite")
    return tuple(x * factor for x in v)  # type: ignore[return-value]


def ballistic_position(position: Sequence[float], velocity: Sequence[float],
                       acceleration: Sequence[float], seconds: float) -> Vec3:
    """Constant-acceleration trajectory: p(t) = p0 + v0*t + 0.5*a*t²."""
    p, v, a = _vec(position), _vec(velocity), _vec(acceleration)
    t = float(seconds)
    if not math.isfinite(t) or t < 0:
        raise ValueError("seconds must be finite and non-negative")
    return tuple(p[i] + v[i] * t + 0.5 * a[i] * t * t for i in range(3))  # type: ignore[return-value]


def ballistic_velocity(velocity: Sequence[float], acceleration: Sequence[float], seconds: float) -> Vec3:
    v, a = _vec(velocity), _vec(acceleration)
    t = float(seconds)
    if not math.isfinite(t) or t < 0:
        raise ValueError("seconds must be finite and non-negative")
    return tuple(v[i] + a[i] * t for i in range(3))  # type: ignore[return-value]


def buoyant_rise_position(position: Sequence[float], seconds: float, terminal_speed: float,
                          response_time: float, wind: Sequence[float] = (0.0, 0.0)) -> Vec3:
    """Simple terminal-velocity rise model for hot-air lanterns / buoyant particles.

    Vertical velocity approaches terminal_speed exponentially. Horizontal drift uses
    a constant wind velocity. It is kinematic motion, not a CFD or rigid-body solver.
    """
    p = _vec(position)
    w = tuple(float(x) for x in wind)
    if len(w) != 2 or not all(math.isfinite(x) for x in w):
        raise ValueError("wind must be a finite (x, y) velocity pair")
    t, v, tau = float(seconds), float(terminal_speed), float(response_time)
    if not all(math.isfinite(x) for x in (t, v, tau)) or t < 0 or v < 0 or tau <= 0:
        raise ValueError("seconds >= 0, terminal_speed >= 0 and response_time > 0 are required")
    rise = v * (t - tau * (1.0 - math.exp(-t / tau)))
    return (p[0] + w[0] * t, p[1] + w[1] * t, p[2] + rise)


@dataclass(frozen=True)
class AABB:
    """Axis-aligned simulation / motion domain in world metres."""
    minimum: Vec3
    maximum: Vec3
    label: str = "domain"

    def __post_init__(self) -> None:
        lo, hi = _vec(self.minimum), _vec(self.maximum)
        if any(lo[i] >= hi[i] for i in range(3)):
            raise ValueError("AABB minimum must be below maximum on every axis")
        object.__setattr__(self, "minimum", lo)
        object.__setattr__(self, "maximum", hi)

    def contains(self, point: Sequence[float], margin: float = 0.0) -> bool:
        p = _vec(point)
        m = float(margin)
        if not math.isfinite(m) or m < 0:
            raise ValueError("margin must be finite and non-negative")
        return all(self.minimum[i] - m <= p[i] <= self.maximum[i] + m for i in range(3))

    def require_contains(self, point: Sequence[float], margin: float = 0.0) -> None:
        if not self.contains(point, margin):
            raise ValueError(f"point {_vec(point)!r} exits {self.label!r} bounds")


def validate_samples(samples: Iterable[Sequence[float]], domain: AABB,
                     margin: float = 0.0) -> list[tuple[int, Vec3]]:
    """Return all sampled positions that leave a declared domain."""
    violations = []
    for index, point in enumerate(samples):
        p = _vec(point)
        if not domain.contains(p, margin):
            violations.append((index, p))
    return violations


def sphere_clearance(a: Sequence[float], radius_a: float,
                     b: Sequence[float], radius_b: float) -> float:
    """Signed surface clearance: >= 0 separated, 0 touching, < 0 penetrating."""
    pa, pb = _vec(a), _vec(b)
    ra, rb = float(radius_a), float(radius_b)
    if not all(math.isfinite(r) and r >= 0 for r in (ra, rb)):
        raise ValueError("sphere radii must be finite and non-negative")
    distance = math.sqrt(sum((pa[i] - pb[i]) ** 2 for i in range(3)))
    return distance - ra - rb


def hermite_position(p0: Sequence[float], p1: Sequence[float],
                     tangent0: Sequence[float], tangent1: Sequence[float],
                     u: float) -> Vec3:
    """Cubic Hermite interpolation with endpoint tangents in distance units."""
    a, b, m0, m1 = _vec(p0), _vec(p1), _vec(tangent0), _vec(tangent1)
    u = float(u)
    if not math.isfinite(u):
        raise ValueError("u must be finite")
    u = max(0.0, min(1.0, u))
    u2, u3 = u * u, u * u * u
    h00, h10 = 2*u3 - 3*u2 + 1, u3 - 2*u2 + u
    h01, h11 = -2*u3 + 3*u2, u3 - u2
    return tuple(h00*a[i] + h10*m0[i] + h01*b[i] + h11*m1[i]
                 for i in range(3))  # type: ignore[return-value]


def fade_envelope(age: float, lifetime: float, fade_seconds: float) -> float:
    """A 0..1 opacity/scale envelope with hidden spawn and exit boundaries."""
    age, life, fade = float(age), float(lifetime), float(fade_seconds)
    if not all(math.isfinite(x) for x in (age, life, fade)) or life <= 0 or fade < 0:
        raise ValueError("lifetime must be positive and fade_seconds non-negative")
    if age < 0 or age > life:
        return 0.0
    if fade == 0:
        return 1.0
    ramp_in = min(1.0, age / fade)
    ramp_out = min(1.0, (life - age) / fade)
    return max(0.0, min(ramp_in, ramp_out))
