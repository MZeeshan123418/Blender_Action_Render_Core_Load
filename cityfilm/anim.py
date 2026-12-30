"""anim — performance library: gaits, idle, paths, easing. All deterministic functions of time."""
import math, random
from mathutils import Vector

TAU = math.tau


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(s):
    s = clamp(s)
    return s * s * (3 - 2 * s)


def smoother(s):
    s = clamp(s)
    return s * s * s * (s * (s * 6 - 15) + 10)


def ease_out(s):
    return 1 - (1 - clamp(s)) ** 3


def ease_in(s):
    return clamp(s) ** 3


def lerp(a, b, s):
    return a + (b - a) * s


def lerp3(a, b, s):
    return (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s)


def ramp(frame, f0, f1, fn=smooth):
    """0..1 ramp of frame between f0 and f1 with easing."""
    if f1 == f0:
        return 1.0 if frame >= f1 else 0.0
    return fn((frame - f0) / (f1 - f0))


def blend_act(a, b, s):
    """Blend two act dicts (numeric leaves) — transitions between behaviours."""
    if s <= 0:
        return a
    if s >= 1:
        return b
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k), b.get(k)
        if va is None:
            out[k] = vb
        elif vb is None:
            out[k] = va
        elif isinstance(va, dict):
            out[k] = {kk: lerp3(va.get(kk, vb.get(kk)), vb.get(kk, va.get(kk)), s) if isinstance(va.get(kk), tuple) else va.get(kk, vb.get(kk))
                      for kk in set(va) | set(vb)}
        elif isinstance(va, (tuple, list)):
            out[k] = tuple(x + (y - x) * s for x, y in zip(va, vb))
        else:
            out[k] = va + (vb - va) * s
    return out


def walk_period(speed, H, run=False):
    if run:
        return 0.66
    step = min(0.78, 0.42 + 0.26 * speed) * (H / 1.65)
    return max(0.62, 2 * step / max(speed, 0.2))


def gait(t, period, speed, H, width=1.0, duty=0.62, lift=None, run=False, run_speed=None, stride_w=0.95, arm=1.0, crouch=0.0):
    """Walk/run cycle in LOCAL coords (x right, y forward, z up). Feet move backward at `speed` during stance,
    so the root must travel forward at `speed` (handled by the caller). No foot sliding by construction."""
    u = (t / period) % 1.0
    ankle = 0.045 * H + crouch * 0.0
    s_len = speed * duty * period
    lift = lift if lift is not None else (0.07 + 0.06 * H) * (1.0 if run else 0.7)
    feet = {}
    for s, ph in (('L', 0.0), ('R', 0.5)):
        tau = (u + ph) % 1.0
        if tau < duty:
            st = tau / duty
            y = s_len * (0.5 - st)
            z = ankle
            if run:
                pitch = 0.0
            else:
                pitch = 0.22 * (1 - min(st / 0.25, 1)) if st < 0.25 else (-0.42 * (st - 0.8) / 0.2 if st > 0.8 else 0.0)
                if st > 0.8:
                    z += 0.02 * H * (st - 0.8) / 0.2
        else:
            sw = (tau - duty) / (1 - duty)
            y = -s_len * 0.5 + smooth(sw) * s_len
            z = ankle + lift * math.sin(math.pi * sw)
            pitch = -0.42 + 0.64 * sw
        feet[s] = ((-1 if s == 'L' else 1) * 0.055 * H * width * stride_w, y, z, pitch)
    bob = (0.045 if run else 0.016) * H
    pz = -bob * math.cos(TAU * 2 * (u - 0.06))
    sway = (0.004 if run else 0.022) * H
    px = -sway * math.sin(TAU * (u - 0.06))
    A_p = 0.2 if run else 0.1
    pelvis_yaw = A_p * math.cos(TAU * (u - 0.06))
    lean = (0.2 if run else 0.04) + crouch
    amp = (0.2 if run else 0.13) * (H / 1.65) * arm
    sinp = math.sin(TAU * (u - 0.06))
    hz = (0.6 if run else 0.46) * H
    hands = {'L': (-(0.1 * H * width + 0.045 * H), -amp * sinp + (0.08 * H if run else 0.0), hz + bob * 0.5 * math.cos(TAU * 2 * (u - 0.06))),
             'R': ((0.1 * H * width + 0.045 * H), amp * sinp + (0.08 * H if run else 0.0), hz + bob * 0.5 * math.cos(TAU * 2 * (u - 0.06)))}
    if run:
        hands['L'] = (hands['L'][0], hands['L'][1], hz - 0.02 * H * sinp)
        hands['R'] = (hands['R'][0], hands['R'][1], hz + 0.02 * H * sinp)
    return dict(feet=feet, hands=hands, pelvis=(px, 0.0, pz + crouch), pelvis_yaw=pelvis_yaw, lean=lean,
                twist=-0.7 * pelvis_yaw, side=-px * 0.5, head=(0.0, 0.0, 0.0))


def idle(t, H, seed=0, breath=1.0, shift=1.0):
    """Standing: breathing, slow weight shift, small head motion."""
    rnd = random.Random(seed)
    p1, p2 = rnd.uniform(0, TAU), rnd.uniform(0, TAU)
    br = math.sin(TAU * 0.27 * t + p1)
    sw = math.sin(TAU * 0.07 * t + p2)
    return dict(feet={'L': (-0.055 * H, 0.01 * H, 0.045 * H, 0.0), 'R': (0.055 * H, -0.01 * H, 0.045 * H, 0.0)},
                pelvis=(0.012 * H * shift * sw, 0.0, 0.003 * H * breath * br), pelvis_yaw=0.03 * shift * sw,
                lean=0.02 + 0.012 * breath * br, twist=0.02 * shift * sw, side=0.03 * shift * sw,
                head=(0.02 * breath * br * 0.5, 0.05 * shift * math.sin(TAU * 0.05 * t + p1), 0.0))


def sit(t, H, seat_h=0.45):
    """Sitting on a seat of height seat_h, hands on thighs."""
    a = idle(t, H)
    a['pelvis'] = (0.0, 0.0, seat_h - 0.53 * H + 0.045 * H)
    a['feet'] = {'L': (-0.09 * H, 0.32 * H, 0.045 * H, 0.0), 'R': (0.09 * H, 0.30 * H, 0.045 * H, 0.0)}
    a['hands'] = {'L': (-0.07 * H, 0.2 * H, seat_h + 0.08 * H), 'R': (0.07 * H, 0.2 * H, seat_h + 0.08 * H)}
    a['lean'] = 0.05
    return a


def kneel(t, H, side='R'):
    """Kneeling on the right knee: hip low, right shin along the ground behind, left foot planted ahead."""
    a = idle(t, H)
    a['pelvis'] = (0.0, 0.0, 0.275 * H - 0.53 * H)
    a['feet'] = {'L': (-0.08 * H, 0.30 * H, 0.045 * H, 0.0), 'R': (0.08 * H, -0.22 * H, 0.035 * H, -math.pi)}
    a['knee'] = {'R': (0.0, 0.25, -1.0)}
    a['lean'] = 0.12
    a['hands'] = None
    return a


def crouch(t, H, depth=1.0):
    """Squat/crouch: pelvis low, knees bent, torso leaning forward, hands near ground."""
    a = idle(t, H)
    z = -0.30 * H * depth
    a['pelvis'] = (0.0, -0.02 * H, z)
    a['feet'] = {'L': (-0.09 * H, 0.03 * H, 0.045 * H, 0.0), 'R': (0.09 * H, 0.03 * H, 0.045 * H, 0.0)}
    a['lean'] = 0.5 * depth
    return a


class Path:
    """Arc-length sampled path with smooth centripetal Catmull-Rom interpolation.

    Coordinates/distances use project world units (metres by default). Use
    interpolation='linear' for an intentionally sharp mechanical route. Closed
    paths include the final segment back to the first point. End behavior is explicit:
    error (default), hold (designed mark), exit (continue along endpoint tangent), or
    loop (closed paths only; visible resets remain a shot-design defect).
    """

    def __init__(self, pts, loop=False, end_behavior='error',
                 interpolation='centripetal', samples_per_segment=32):
        self.pts = [Vector(p) for p in pts]
        if len(self.pts) < 2:
            raise ValueError("Path requires at least two points")
        self.loop = bool(loop)
        self.end_behavior = 'loop' if self.loop else end_behavior
        if self.end_behavior not in {'hold', 'exit', 'loop', 'error'}:
            raise ValueError("end_behavior must be hold, exit, loop or error")
        if self.end_behavior == 'loop' and not self.loop:
            raise ValueError("loop endpoint behavior requires loop=True")
        if interpolation not in {'centripetal', 'linear'}:
            raise ValueError("interpolation must be centripetal or linear")
        self.interpolation = interpolation
        self.samples_per_segment = int(samples_per_segment)
        if self.samples_per_segment < 4:
            raise ValueError("samples_per_segment must be at least 4")
        if self.loop and len(self.pts) < 3:
            raise ValueError("closed paths require at least three control points")

        self.n_segments = len(self.pts) if self.loop else len(self.pts) - 1
        self._segment_samples = []
        self.seg = []
        self.total = 0.0
        for segment in range(self.n_segments):
            samples = [(0.0, 0.0, self._curve_point(segment, 0.0))]
            previous = samples[0][2]
            distance = 0.0
            for step in range(1, self.samples_per_segment + 1):
                u = step / self.samples_per_segment
                point = self._curve_point(segment, u)
                distance += (point - previous).length
                samples.append((distance, u, point))
                previous = point
            if distance <= 1e-8:
                raise ValueError("Path contains a zero-length or degenerate segment")
            self.seg.append(distance)
            self._segment_samples.append(samples)
            self.total += distance

    def _control_point(self, index):
        count = len(self.pts)
        if self.loop:
            return self.pts[index % count]
        if index < 0:
            return self.pts[0] * 2.0 - self.pts[1]
        if index >= count:
            return self.pts[-1] * 2.0 - self.pts[-2]
        return self.pts[index]

    def _curve_point(self, segment, u):
        p1 = self.pts[segment]
        p2 = self._control_point(segment + 1)
        if self.interpolation == 'linear':
            return p1.lerp(p2, u)
        p0 = self._control_point(segment - 1)
        p3 = self._control_point(segment + 2)
        eps = 1e-8
        t0 = 0.0
        t1 = t0 + max((p1 - p0).length, eps) ** 0.5
        t2 = t1 + max((p2 - p1).length, eps) ** 0.5
        t3 = t2 + max((p3 - p2).length, eps) ** 0.5
        t = t1 + max(0.0, min(1.0, u)) * (t2 - t1)
        a1 = p0 * ((t1 - t) / (t1 - t0)) + p1 * ((t - t0) / (t1 - t0))
        a2 = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
        a3 = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
        b1 = a1 * ((t2 - t) / (t2 - t0)) + a2 * ((t - t0) / (t2 - t0))
        b2 = a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
        return b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1))

    def _tangent(self, segment, u):
        h = 1e-4
        lo, hi = max(0.0, u - h), min(1.0, u + h)
        tangent = self._curve_point(segment, hi) - self._curve_point(segment, lo)
        if tangent.length <= 1e-8:
            tangent = self._control_point(segment + 1) - self.pts[segment]
        if tangent.length > 1e-8:
            tangent.normalize()
        return tangent

    def _pose_segment(self, segment, distance):
        samples = self._segment_samples[segment]
        for index in range(1, len(samples)):
            d1, u1, _ = samples[index]
            d0, u0, _ = samples[index - 1]
            if distance <= d1 or index == len(samples) - 1:
                blend = 0.0 if d1 <= d0 else (distance - d0) / (d1 - d0)
                u = u0 + (u1 - u0) * max(0.0, min(1.0, blend))
                point = self._curve_point(segment, u)
                tangent = self._tangent(segment, u)
                yaw = math.atan2(tangent.x, tangent.y) if tangent.length > 1e-8 else 0.0
                return point, yaw
        return self._curve_point(segment, 1.0), 0.0

    def _endpoint_pose(self, first=False):
        segment = 0 if first else self.n_segments - 1
        u = 0.0 if first else 1.0
        point = self._curve_point(segment, u)
        tangent = self._tangent(segment, u)
        yaw = math.atan2(tangent.x, tangent.y) if tangent.length > 1e-8 else 0.0
        return point, tangent, yaw

    def at(self, s, end_behavior=None):
        policy = end_behavior or self.end_behavior
        if policy not in {'hold', 'exit', 'loop', 'error'}:
            raise ValueError("unknown path endpoint policy")
        if policy == 'loop' and not self.loop:
            raise ValueError("loop endpoint behavior requires a closed Path")
        s = float(s)
        if not math.isfinite(s):
            raise ValueError("path distance must be finite")
        if policy == 'loop':
            s = s % self.total
        elif s < 0.0 or s > self.total:
            if policy == 'error':
                raise ValueError(f"path sample {s:.4f} outside 0..{self.total:.4f} m")
            if policy == 'exit':
                point, tangent, yaw = self._endpoint_pose(first=s < 0.0)
                return point + tangent * (s if s < 0.0 else s - self.total), yaw
            s = max(0.0, min(s, self.total))

        if not self.loop and s >= self.total:
            point, _, yaw = self._endpoint_pose(first=False)
            return point, yaw
        remaining = s
        for segment, length in enumerate(self.seg):
            if remaining <= length or segment == self.n_segments - 1:
                return self._pose_segment(segment, min(max(remaining, 0.0), length))
            remaining -= length
        point, _, yaw = self._endpoint_pose(first=False)
        return point, yaw
