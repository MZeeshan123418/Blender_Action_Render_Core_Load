"""quad — quadruped rigs (dog, deer, cat, fox, and boxy mechs) on the analytic-IK Rig base.
Local frame: faces +Y. Legs: bL/bR (back), fL/fR (front); two segments + paw on the lower bone."""
import bpy, math
from mathutils import Vector
from . import geom
from . import materials as M
from .rig import Rig, Parts, two_bone, UP, rot, fwd, rgt, tilt_dir, build_skinned
from .human import materials, SKIN, CLOTH, HAIR, EYED, METAL, GLOW, PANTS

TAU = math.tau
KINDS = {
    'dog':   dict(s=1.0, neck=(0, 0.12, 0.10), head=(0, 0.22, -0.02), legx=0.075, body_w=0.085, body_l=0.22, body_h=0.095, hipz=0.40),
    'puppy': dict(s=0.62, neck=(0, 0.08, 0.09), head=(0, 0.20, 0.0), legx=0.07, body_w=0.09, body_l=0.2, body_h=0.1, hipz=0.40),
    'deer':  dict(s=1.55, neck=(0, 0.05, 0.33), head=(0, 0.22, -0.06), legx=0.06, body_w=0.08, body_l=0.2, body_h=0.1, hipz=0.78),
    'cat':   dict(s=0.42, neck=(0, 0.06, 0.05), head=(0, 0.18, 0.0), legx=0.07, body_w=0.085, body_l=0.2, body_h=0.09, hipz=0.40),
    'fox':   dict(s=0.78, neck=(0, 0.07, 0.08), head=(0, 0.2, 0.0), legx=0.07, body_w=0.085, body_l=0.22, body_h=0.09, hipz=0.40),
    'mech':  dict(s=42.0, neck=(0, 0.04, 0.0), head=(0, 0.1, 0.0), legx=0.14, body_w=0.11, body_l=0.2, body_h=0.09, hipz=0.40),
}


def gait(t, period, speed, s, duty=0.62, lift=0.03, trot=True, x=None, stance=1.0, ph=None, ankle_height=None):
    """Trot/diagonal or walk gait in LOCAL coords. Returns act dict (paws, body, neck, head, wag)."""
    u = (t / period) % 1.0
    s_len = speed * duty * period
    ph = ph or ({'bL': 0.0, 'fR': 0.0, 'fL': 0.5, 'bR': 0.5} if trot else {'bL': 0.0, 'fL': 0.25, 'bR': 0.5, 'fR': 0.75})
    ankle_height = (0.04 * s) if ankle_height is None else float(ankle_height)\n    lx = (x if x is not None else 0.075 * s) * stance
    paws = {}
    for lg, p0 in ph.items():
        tau = (u + p0) % 1.0
        y0 = -0.17 * s if lg[0] == 'b' else 0.17 * s
        if tau < duty:
            st = tau / duty
            y = s_len * (0.5 - st); z = ankle_height
        else:
            sw = (tau - duty) / (1 - duty)
            y = -s_len * 0.5 + smoother(sw) * s_len
            z = ankle_height + lift * s * math.sin(math.pi * sw)
        paws[lg] = ((-1 if lg[1] == 'L' else 1) * lx, y0 + y, z)
    return dict(paws=paws, body=(0, 0, 0.006 * s * math.cos(TAU * 2 * u)), neck=(0, 0.6, 0.8), head=(0, 0.95, 0.0),
                wag=0.5, wag_t=t, tail_lift=0.3, pitch=0.02 * math.sin(TAU * 2 * u))


def smoother(x):
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (x * 6 - 15) + 10)


class Quad:
    def __init__(self, coll, name, kind='dog', colors=None, seed=0, old=False, mech=False):
        k = self.k = KINDS[kind]
        s = k['s']
        self.name, self.kind, self.mech = name, kind, mech
        hipz, lx = k['hipz'] * s, k['legx'] * s
        L = hipz * 0.5
        ankle_z = 0.55 if self.mech else 0.04 * s
        lower = hipz - ankle_z - L
        by, fy = -0.17 * s, 0.17 * s
        self.J = {lg: Vector((sgn * lx, y, hipz)) for lg, y, sgn in (('bL', by, -1), ('bR', by, 1), ('fL', fy, -1), ('fR', fy, 1))}
        knee = {lg: self.J[lg] + Vector((0, 0.004 * s, -L)) for lg in self.J}
        ankle = {lg: self.J[lg] + Vector((0, 0, -(L + lower))) for lg in self.J}
        self.ankle = ankle
        self.L1, self.L2, self.ankle_z = L, lower, ankle_z
        self.hips_head = Vector((0, by, hipz + 0.02 * s))
        self.hips_tail = Vector((0, fy, hipz + 0.04 * s))
        self.neck_end = self.hips_tail + Vector(k['neck']) * s
        self.head_end = self.neck_end + Vector(k['head']) * s
        tp = [self.hips_head + Vector((0, -0.02 * s, 0.02 * s))]
        for i in range(3):
            tp.append(tp[-1] + Vector((0, -0.12 * s, 0.03 * s)))
        self.tp = tp
        spec = [('hips', self.hips_head, self.hips_tail, None, False), ('neck', self.hips_tail, self.neck_end, 'hips', True),
                ('head', self.neck_end, self.head_end, 'neck', True), ('tail1', tp[0], tp[1], 'hips', False),
                ('tail2', tp[1], tp[2], 'tail1', True), ('tail3', tp[2], tp[3], 'tail2', True)]
        for lg in self.J:
            spec += [(f'up.{lg}', self.J[lg], knee[lg], 'hips', False), (f'lo.{lg}', knee[lg], ankle[lg], f'up.{lg}', True)]
        self.rig = Rig(coll, name, spec)
        self.off = {lg: self.rig.rest_offset('hips', self.J[lg]) for lg in self.J}
        c = colors or {}
        base = c.get('body', 0x8A4B2A if kind == 'dog' else 0x7A5A3A if kind == 'deer' else 0xC2551F if kind == 'fox' else 0x3A3A40)
        self.col = dict(body=M._hex(c.get('body', base)), belly=M._hex(c.get('belly', 0xD8C8B0)), muzzle=M._hex(c.get('muzzle', 0xB8B0A0)),
                        dark=(0.03, 0.025, 0.02), eye=M._hex(c.get('eye', 0x1A120A)), accent=M._hex(c.get('accent', 0xB02020)),
                        metal=(0.16, 0.17, 0.19), glow=(1.0, 0.15, 0.08))
        self.old, self.antlers = old, c.get('antlers', False)
        self.rig.mesh = build_skinned(self._parts(), coll, name + '_mesh', self.rig.arm, materials())

    def _parts(self):
        k, s, c = self.k, self.k['s'], self.col
        pt = Parts()
        hh, ht = self.hips_head, self.hips_tail
        if self.mech:
            return self._mech_parts(pt)
        mid = (hh + ht) * 0.5
        pt.add(geom.sphere('bd', 1, 14, 9, mid, scale=(k['body_w'] * s, k['body_l'] * s, k['body_h'] * s)), 'hips', c['body'], SKIN)
        pt.add(geom.sphere('bd2', 1, 12, 8, (0, ht.y * 0.85, ht.z - 0.005 * s), scale=(k['body_w'] * 1.05 * s, 0.11 * s, k['body_h'] * 0.95 * s)), 'hips', c['body'], SKIN)
        pt.add(geom.sphere('bl', 1, 10, 6, (0, mid.y, mid.z - k['body_h'] * s * 0.55), scale=(k['body_w'] * 0.7 * s, k['body_l'] * 0.8 * s, k['body_h'] * 0.45 * s)), 'hips', c['belly'], SKIN)
        pt.add(geom.cyl_between('nk', ht, self.neck_end, 0.062 * s, 0.05 * s, 10), 'neck', c['body'], SKIN)
        if self.kind in ('dog', 'puppy'):
            pt.add(geom.cyl_between('col', self.neck_end - Vector((0, 0.02 * s, 0)), self.neck_end + Vector((0, 0.01 * s, 0)), 0.056 * s, 0.056 * s, 12), 'neck', c['accent'], CLOTH)
        ne, he = self.neck_end, self.head_end
        hc = ne + (he - ne) * 0.3
        hr = 0.07 * s
        pt.add(geom.sphere('hd', 1, 12, 8, hc, scale=(hr * 0.95, hr, hr * 0.95)), 'head', c['body'], SKIN)
        pt.add(geom.sphere('mz', 1, 10, 6, ne + (he - ne) * 0.68, scale=(hr * 0.5, hr * 0.8, hr * 0.45)), 'head', c['muzzle'] if self.old or self.kind != 'dog' else c['body'], SKIN)
        pt.add(geom.sphere('no', 1, 8, 5, he, scale=(hr * 0.2, hr * 0.18, hr * 0.16)), 'head', c['dark'], EYED)
        for sgn in (-1, 1):
            pt.add(geom.sphere('ey', 1, 8, 5, (sgn * hr * 0.45, hc.y + hr * 0.75, hc.z + hr * 0.25), scale=(hr * 0.15, hr * 0.12, hr * 0.15)), 'head', c['eye'], EYED)
            ear_h = 0.05 * s if self.kind != 'deer' else 0.12 * s
            rot = (0.35, sgn * 0.55, 0) if (self.kind == 'dog' and sgn == 1) else (-0.15, sgn * 0.25, 0)
            pt.add(geom.cyl('ear', hr * 0.32, ear_h, 8, r_top=hr * 0.03, loc=(sgn * hr * 0.55, hc.y - hr * 0.15, hc.z + hr * 0.75), rot=rot), 'head', c['body'], SKIN)
            if self.kind == 'cat':
                pt.add(geom.cyl_between('wh', (sgn * hr * 0.4, hc.y + hr * 0.9, hc.z - hr * 0.1), (sgn * hr * 2.2, hc.y + hr * 1.6, hc.z - hr * 0.2), 0.002 * s, 0.001 * s, 4), 'head', (1, 1, 1), HAIR)
        if self.antlers:
            for sgn in (-1, 1):
                b = Vector((sgn * hr * 0.4, hc.y - hr * 0.2, hc.z + hr * 0.8))
                t1 = b + Vector((sgn * 0.05 * s, -0.04 * s, 0.12 * s))
                pt.add(geom.cyl_between('an', b, t1, 0.012 * s, 0.008 * s, 6), 'head', c['belly'], HAIR)
                pt.add(geom.cyl_between('an', t1, t1 + Vector((sgn * 0.04 * s, 0.02 * s, 0.08 * s)), 0.008 * s, 0.004 * s, 6), 'head', c['belly'], HAIR)
                pt.add(geom.cyl_between('an', t1 + Vector((0, 0, 0.04 * s)), t1 + Vector((-sgn * 0.04 * s, 0.02 * s, 0.07 * s)), 0.006 * s, 0.003 * s, 6), 'head', c['belly'], HAIR)
        for i in range(3):
            a, b = self.tp[i], self.tp[i + 1]
            pt.add(geom.cyl_between('tl', a, b, (0.024 - 0.006 * i) * s, (0.018 - 0.006 * i) * s, 8), f'tail{i + 1}', c['body'], SKIN)
        if self.kind == 'fox':
            pt.add(geom.sphere('tt', 1, 8, 6, self.tp[3], scale=(0.03 * s, 0.05 * s, 0.03 * s)), 'tail3', c['belly'], SKIN)
        for lg, J in self.J.items():
            K = self.rig.spec[f'up.{lg}'][1]
            A = self.ankle[lg]
            pt.add(geom.cyl_between('u', J, K, 0.03 * s, 0.022 * s, 8), f'up.{lg}', c['body'], SKIN)
            pt.add(geom.sphere('k', 1, 6, 5, K, scale=(0.022 * s, 0.022 * s, 0.022 * s)), f'lo.{lg}', c['body'], SKIN)
            pt.add(geom.cyl_between('l', K, A, 0.019 * s, 0.016 * s, 8), f'lo.{lg}', c['muzzle'] if self.old else c['body'], SKIN)
            pt.add(geom.sphere('p', 1, 8, 5, (A.x, A.y + 0.015 * s, self.ankle_z * 0.9), scale=(0.028 * s, 0.036 * s, self.ankle_z * 0.9)), f'lo.{lg}', c['dark'] if self.kind == 'cat' else c['body'], SKIN)
        return pt

    def _mech_parts(self, pt):
        s, c = self.k['s'], self.col
        hh, ht = self.hips_head, self.hips_tail
        mid = (hh + ht) * 0.5
        L = (ht - hh).length
        pt.add(geom.box('bd', (0.24 * s, L * 1.25, 0.2 * s), (mid.x, mid.y, mid.z - 0.1 * s), bevel=0.004 * s), 'hips', c['metal'], METAL)
        pt.add(geom.box('bd2', (0.18 * s, L * 0.7, 0.08 * s), (mid.x, mid.y - 0.1 * s, mid.z + 0.1 * s), bevel=0.004 * s), 'hips', c['metal'], METAL)
        for sgn in (-1, 1):
            pt.add(geom.cyl('pod', 0.04 * s, 0.16 * s, 8, loc=(sgn * 0.1 * s, mid.y - 0.15 * s, mid.z + 0.16 * s), rot=(math.pi / 2, 0, 0)), 'hips', c['metal'], METAL)
            pt.add(geom.cyl('ant', 0.006 * s, 0.3 * s, 6, loc=(sgn * 0.05 * s, hh.y + 0.05 * s, mid.z + 0.1 * s)), 'hips', c['metal'], METAL)
        pt.add(geom.box('nk', (0.1 * s, 0.1 * s, 0.08 * s), (ht.x, ht.y, ht.z)), 'neck', c['metal'], METAL)
        ne, he = self.neck_end, self.head_end
        pt.add(geom.box('hd', (0.14 * s, 0.2 * s, 0.1 * s), ne + (he - ne) * 0.5 + Vector((0, 0, 0)), bevel=0.006 * s), 'head', c['metal'], METAL)
        pt.add(geom.sphere('eye', 1, 10, 7, he + Vector((0, 0.02 * s, 0)), scale=(0.03 * s, 0.02 * s, 0.03 * s)), 'head', c['glow'], GLOW)
        for i in range(3):
            a, b = self.tp[i], self.tp[i + 1]
            pt.add(geom.cyl_between('tl', a, b, 0.02 * s, 0.012 * s, 6), f'tail{i + 1}', c['metal'], METAL)
        for lg, J in self.J.items():
            K = self.rig.spec[f'up.{lg}'][1]
            A = self.ankle[lg]
            pt.add(geom.box('u', (0.08 * s, 0.08 * s, (K - J).length), (J + K) * 0.5, pivot='center', bevel=0.003 * s), f'up.{lg}', c['metal'], METAL)
            pt.add(geom.cyl('k', 0.055 * s, 0.1 * s, 10, loc=K, rot=(0, math.pi / 2, 0), pivot='center'), f'lo.{lg}', c['metal'], METAL)
            pt.add(geom.box('l', (0.06 * s, 0.07 * s, (A - K).length), (K + A) * 0.5, pivot='center', bevel=0.003 * s), f'lo.{lg}', c['metal'], METAL)
            pt.add(geom.box('p', (0.14 * s, 0.22 * s, A.z + 0.01 * s), (A.x, A.y + 0.03 * s, 0), bevel=0.003 * s), f'lo.{lg}', c['metal'], METAL)
        return pt

    def pose(self, root=(0, 0, 0), yaw=0.0, act=None):
        act = act or {}
        s = self.k['s']
        root = Vector(root)
        f, r = fwd(yaw), rgt(yaw)
        bb = act.get('body', (0, 0, 0))
        bp = act.get('pitch', 0.0)
        pos = root + r * bb[0] + f * bb[1] + UP * bb[2]
        hh = pos + fwd(yaw) * (-0.17 * s) + UP * (self.k['hipz'] * s + 0.02 * s)
        self.rig.place('hips', hh, (fwd(yaw) * math.cos(bp * 0.5) + UP * math.sin(bp * 0.5)).normalized(), yaw + act.get('roll', 0.0))
        nd = act.get('neck', None)
        neck_d = (r * nd[0] + fwd(yaw) * nd[1] + UP * nd[2]) if nd else (fwd(yaw) * 0.6 + UP * 0.8)
        self.rig.chain('neck', neck_d.normalized(), yaw + act.get('neck_twist', 0.0))
        hd = act.get('head', None)
        head_d = (r * hd[0] + fwd(yaw) * hd[1] + UP * hd[2]) if hd else (fwd(yaw) * 0.95 + UP * -0.05)
        self.rig.chain('head', head_d.normalized(), yaw + act.get('head_twist', 0.0))
        wag = act.get('wag', 0.0)
        wt = act.get('wag_t', 0.0)
        Mh = self.rig.posed['hips']
        t0 = Mh.translation
        d = -fwd(yaw)
        base = act.get('tail', -0.6)
        for i in range(1, 4):
            ang = wag * math.sin(wt * TAU * 1.6 + i * 0.6) * (0.5 + 0.5 * i / 3)
            di = (rot(UP, ang) @ rot(r, base + i * 0.15 + act.get('tail_lift', 0.0)) @ d).normalized()
            if i == 1:
                self.rig.place('tail1', t0 + UP * 0.02 * s, di, yaw)
            else:
                self.rig.chain(f'tail{i}', di, yaw)
        paws = act.get('paws')
        self.paw_w = {}
        for lg, J in self.J.items():
            Hp = Mh @ self.off[lg]
            p = paws[lg] if paws else (J.x, J.y, self.ankle_z)
            Pt = root + r * p[0] + f * p[1] + UP * p[2]
            pole = fwd(yaw) + r * (1 if J.x > 0 else -1) * 0.25
            K, A = two_bone(Hp, Pt, self.L1, self.L2, pole)
            self.rig.place(f'up.{lg}', Hp, (K - Hp).normalized(), yaw)
            self.rig.chain(f'lo.{lg}', (A - K).normalized(), yaw)
            self.paw_w[lg] = A
        self.head_world = self.rig.posed['head'].translation + self.rig.bone_dir('head') * (0.035 * s)
        return self

    def act(self, frame, root, yaw, act=None):
        self.pose(root, yaw, act)
        self.rig.key(frame)
        return self
