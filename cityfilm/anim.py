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
    """Polyline with arclength sampling and an explicit endpoint policy.

    end_behavior is hold (intentional mark), exit (continue on the first/last
    tangent so the object leaves the path naturally), loop (wrap; use only
    outside camera view), or error (fail on an out-of-domain sample).
    """

    def __init__(self, pts, loop=False, end_behavior='hold'):
        self.pts = [Vector(p) for p in pts]
        if len(self.pts) < 2:
            raise ValueError("Path requires at least two points")
        self.loop = bool(loop)
        self.end_behavior = 'loop' if self.loop else end_behavior
        if self.end_behavior not in {'hold', 'exit', 'loop', 'error'}:
            raise ValueError("end_behavior must be hold, exit, loop or error")
        self.seg = [(self.pts[i + 1] - self.pts[i]).length for i in range(len(self.pts) - 1)]
        if any(length <= 1e-8 for length in self.seg):
            raise ValueError("Path cannot contain zero-length segments")
        self.total = sum(self.seg)

    def at(self, s, end_behavior=None):
        policy = end_behavior or self.end_behavior
        if policy not in {'hold', 'exit', 'loop', 'error'}:
            raise ValueError("unknown path endpoint policy")
        s = float(s)
        if not math.isfinite(s):
            raise ValueError("path distance must be finite")
        if policy == 'loop':
            s = s % self.total
        elif s < 0.0 or s > self.total:
            if policy == 'error':
                raise ValueError(f"path sample {s:.4f} outside 0..{self.total:.4f} m")
            if policy == 'exit':
                if s < 0.0:
                    d = self.pts[1] - self.pts[0]
                    p = self.pts[0] + d * (s / self.seg[0])
                else:
                    d = self.pts[-1] - self.pts[-2]
                    p = self.pts[-1] + d * ((s - self.total) / self.seg[-1])
                yaw = math.atan2(d.x, d.y)
                return p, yaw
            s = max(0.0, min(s, self.total))
        s = min(s, self.total - 1e-9)
        acc = 0.0
        for i, length in enumerate(self.seg):
            if s <= acc + length or i == len(self.seg) - 1:
                k = (s - acc) / length
                p = self.pts[i].lerp(self.pts[i + 1], k)
                d = self.pts[i + 1] - self.pts[i]
                yaw = math.atan2(d.x, d.y)
                return p, yaw
            acc += length
        d = self.pts[-1] - self.pts[-2]
        return self.pts[-1], math.atan2(d.x, d.y)
