"""human — human character rig (analytic IK base in rig.py). Stylised low-poly, rigid-weight parts.
Local frame: faces +Y, right = +X. 'act' dictionaries use local coords (x right, y forward, z up)."""
import bpy, math
from mathutils import Vector, Matrix
from . import bcommon as bc, geom
from . import materials as M
from .rig import Rig, Parts, two_bone, UP, rot, fwd, rgt, tilt_dir, build_skinned

SKIN, CLOTH, PANTS, SHOES, HAIR, EYEW, EYED, MOUTH, METAL, GLOW = range(10)
SLOTS = ['skin', 'cloth', 'pants', 'shoes', 'hair', 'eyew', 'eyed', 'mouth', 'metal', 'glow']
D2R = math.pi / 180


def materials():
    mats = []
    specs = {SKIN: (0.55, 0.0), CLOTH: (0.85, 0.25), PANTS: (0.9, 0.0), SHOES: (0.4, 0.2), HAIR: (0.3, 0.1),
             METAL: (0.35, 0.0)}
    for i, nm in enumerate(SLOTS):
        m = bpy.data.materials.get('char_' + nm)
        if m is None:
            m = bpy.data.materials.new('char_' + nm)
            m.use_nodes = True
            nt = M.NT(m)
            if i == EYEW:
                nt.principled(Base_Color=(0.92, 0.9, 0.88, 1), Roughness=0.2)
            elif i == EYED:
                nt.principled(Base_Color=(0.03, 0.025, 0.02, 1), Roughness=0.08, Coat_Weight=0.6)
            elif i == MOUTH:
                nt.principled(Base_Color=(0.22, 0.08, 0.07, 1), Roughness=0.6)
            elif i == GLOW:
                col = nt.n('ShaderNodeVertexColor'); col.layer_name = 'Col'
                p = nt.principled(Base_Color=(0, 0, 0, 1), Emission_Strength=5.0)
                nt._feed(p, 'Emission Color', col)
            else:
                rough, sheen = specs[i]
                col = nt.n('ShaderNodeVertexColor'); col.layer_name = 'Col'
                kw = dict(Roughness=rough, Sheen_Weight=sheen)
                if i == METAL:
                    kw['Metallic'] = 0.85
                if i == HAIR:
                    kw['Specular_IOR_Level'] = 0.4
                p = nt.principled(**kw)
                nt._feed(p, 'Base Color', col)
        mats.append(m)
    return mats


class Human:
    def __init__(self, coll, name, H=1.65, age='adult', width=1.0, skin=0xE3B493, hair=0x1C1512, cloth=0x35465A,
                 pants=0x23262E, shoes=0x141519, style='short', hero=False, coat=False, helmet=None, hood=False,
                 sleeves='long', robot=False, seed=0):
        self.name, self.H, self.width = name, H, width
        hr = (0.07 if age == 'child' else 0.06) * H
        P = self.P = dict(H=H, hr=hr, anklez=0.045 * H, kneez=0.285 * H, hipz=0.53 * H, waistz=0.60 * H, midz=0.70 * H,
                          shoulderz=0.815 * H, headbase=0.875 * H, hipw=0.055 * H * width, shw=0.10 * H * width)
        P['L_hand'] = 0.10 * H
        self.col = dict(skin=M._hex(skin), hair=M._hex(hair), cloth=M._hex(cloth), pants=M._hex(pants),
                        shoes=M._hex(shoes), metal=(0.42, 0.45, 0.48), glow=(0.4, 1.0, 0.6))
        self.hero, self.style, self.coat, self.helmet, self.hood, self.sleeves, self.robot = hero, style, coat, helmet, hood, sleeves, robot
        sh = P['shoulderz']
        S = {'L': Vector((-P['shw'], 0, sh)), 'R': Vector((P['shw'], 0, sh))}
        E = {s: Vector((sgn * (P['shw'] + 0.005 * H), -0.005 * H, sh - 0.175 * H)) for s, sgn in (('L', -1), ('R', 1))}
        W = {s: E[s] + Vector((sgn * 0.007 * H, 0.025 * H, -0.145 * H)) for s, sgn in (('L', -1), ('R', 1))}
        Hp = {'L': Vector((-P['hipw'], 0, P['hipz'])), 'R': Vector((P['hipw'], 0, P['hipz']))}
        K = {s: Hp[s] + Vector((0, 0.004 * H, -(P['hipz'] - P['kneez']))) for s in Hp}
        A = {s: Vector((Hp[s].x * 0.95, 0, P['anklez'])) for s in Hp}
        toe = {s: A[s] + Vector((0, 0.15 * H, -0.025 * H)) for s in A}
        hand_d = Vector((0, 0.2, -0.98)).normalized()
        self.S, self.E, self.W, self.Hp, self.K, self.A = S, E, W, Hp, K, A
        spec = [('hips', (0, 0, P['hipz']), (0, 0, P['waistz']), None, False),
                ('spine', (0, 0, P['waistz']), (0, 0, P['midz']), 'hips', True),
                ('chest', (0, 0, P['midz']), (0, 0, sh), 'spine', True),
                ('neck', (0, 0, sh), (0, 0, P['headbase']), 'chest', True),
                ('head', (0, 0, P['headbase']), (0, 0, H), 'neck', True)]
        for s in Hp:
            spec += [(f'upper_arm.{s}', S[s], E[s], 'chest', False), (f'forearm.{s}', E[s], W[s], f'upper_arm.{s}', True),
                     (f'hand.{s}', W[s], W[s] + hand_d * P['L_hand'], f'forearm.{s}', True),
                     (f'thigh.{s}', Hp[s], K[s], 'hips', False), (f'shin.{s}', K[s], A[s], f'thigh.{s}', True),
                     (f'foot.{s}', A[s], toe[s], f'shin.{s}', True)]
        self.rig = Rig(coll, name, spec)
        P['L_up'] = (E['L'] - S['L']).length
        P['L_fore'] = (W['L'] - E['L']).length
        P['L_thigh'] = (K['L'] - Hp['L']).length
        P['L_shin'] = (A['L'] - K['L']).length
        self.off_sh = {s: self.rig.rest_offset('chest', S[s]) for s in S}
        self.off_hip = {s: self.rig.rest_offset('hips', Hp[s]) for s in Hp}
        self.wrist, self.ankle = {}, {}
        self.head_pos = Vector((0, 0, 0.94 * H))
        self.rig.mesh = build_skinned(self._parts(), coll, name + '_mesh', self.rig.arm, materials())

    def _parts(self):
        P, H, w, c = self.P, self.H, self.width, self.col
        pt = Parts()
        skin, cloth, pants, shoes, hairc = c['skin'], c['cloth'], c['pants'], c['shoes'], c['hair']
        if self.robot:
            skin, cloth = c['metal'], c['metal']
        pt.add(geom.sphere('pv', 1, 10, 7, (0, 0, P['hipz'] + 0.012 * H), scale=(0.08 * H * w, 0.058 * H, 0.085 * H)), 'hips', pants, PANTS)
        pt.add(geom.cyl('lt', 0.076 * H * w, P['midz'] - P['waistz'] + 0.03 * H, 12, r_top=0.092 * H * w,
                        loc=(0, 0, P['waistz'] - 0.02 * H), scale=(1, 0.72, 1)), 'spine', cloth, CLOTH)
        pt.add(geom.sphere('ch', 1, 12, 8, (0, 0, P['shoulderz'] - 0.055 * H), scale=(0.105 * H * w, 0.066 * H, 0.095 * H)), 'chest', cloth, CLOTH)
        pt.add(geom.cyl('nk', 0.021 * H, 0.07 * H, 10, loc=(0, 0, P['shoulderz'] - 0.012 * H)), 'neck', skin, SKIN)
        hr = P['hr']
        hc = (0, 0.004 * H, P['headbase'] + hr * 1.05)
        pt.add(geom.sphere('hd', 1, 14, 10, hc, scale=(hr * 0.88, hr, hr * 1.05)), 'head', skin, SKIN)
        for sgn in (-1, 1):
            pt.add(geom.sphere('ew', 1, 8, 6, (sgn * 0.33 * hr, hc[1] + 0.84 * hr, hc[2] - 0.05 * hr), scale=(0.13 * hr, 0.08 * hr, 0.13 * hr)), 'head', (0.92, 0.9, 0.88), EYEW)
            pt.add(geom.sphere('ei', 1, 8, 6, (sgn * 0.33 * hr, hc[1] + 0.92 * hr, hc[2] - 0.05 * hr), scale=(0.065 * hr, 0.03 * hr, 0.065 * hr)), 'head',
                               c['glow'] if self.robot else (0.03, 0.025, 0.02), GLOW if self.robot else EYED)
            pt.add(geom.box('br', (0.36 * hr, 0.06 * hr, 0.045 * hr), (sgn * 0.34 * hr, hc[1] + 0.9 * hr, hc[2] + 0.14 * hr), rot=(0, sgn * 0.12, 0), pivot='center'), 'head', hairc, HAIR)
        pt.add(geom.sphere('mo', 1, 8, 4, (0, hc[1] + 0.93 * hr, hc[2] - 0.52 * hr), scale=(0.2 * hr, 0.05 * hr, 0.045 * hr)), 'head', (0.22, 0.08, 0.07), MOUTH)
        pt.add(geom.sphere('no', 1, 6, 4, (0, hc[1] + 0.98 * hr, hc[2] - 0.1 * hr), scale=(0.07 * hr, 0.05 * hr, 0.07 * hr)), 'head', skin, SKIN)
        style = self.style
        rr = (hr * 0.88 * 1.07, hr * 1.07, hr * 1.05 * 1.07)
        if self.hood or style == 'hood':
            pt.add(geom.hair_cap('hd_', hc, (rr[0] * 1.25, rr[1] * 1.3, rr[2] * 1.25), 1.25, 1.75, 2.05, offset=(0, -0.03 * H, 0)), 'head', cloth, CLOTH)
        elif self.helmet or style == 'helmet':
            pt.add(geom.hair_cap('hm', hc, (rr[0] * 1.12, rr[1] * 1.12, rr[2] * 1.12), 1.3, 1.6, 1.75), 'head', c['cloth'] if not self.robot else c['metal'], CLOTH if not self.robot else METAL)
        elif style != 'bald':
            th = {'short': (1.2, 1.7, 1.75), 'bob': (1.15, 1.8, 2.15), 'long': (1.15, 1.85, 2.4), 'bun': (1.25, 1.7, 1.9), 'cap': (1.2, 1.7, 1.75)}[style]
            pt.add(geom.hair_cap('hr', hc, rr, th[0], th[1], th[2]), 'head', hairc, HAIR)
            if style == 'bun':
                pt.add(geom.sphere('bun', 0.3 * hr, 8, 6, (0, hc[1] - 0.9 * hr, hc[2] + 0.55 * hr)), 'head', hairc, HAIR)
            if style == 'cap':
                pt.add(geom.cyl('capb', hr * 0.95, 0.012 * H, 14, loc=(0, hc[1] + 0.45 * hr, hc[2] + 0.42 * hr), scale=(1, 1, 1)), 'head', hairc, HAIR)
        for s, sgn in (('L', -1), ('R', 1)):
            S, E, W, Hp, K, A = self.S[s], self.E[s], self.W[s], self.Hp[s], self.K[s], self.A[s]
            pt.add(geom.sphere('sh', 1, 8, 6, S, scale=(0.046 * H * w, 0.046 * H, 0.046 * H)), f'upper_arm.{s}', cloth, CLOTH)
            arm_mat = SKIN if self.sleeves == 'short' and not self.robot else CLOTH
            arm_col = skin if arm_mat == SKIN else cloth
            pt.add(geom.cyl_between('ua', S, E, 0.035 * H, 0.03 * H, 10), f'upper_arm.{s}', arm_col, arm_mat)
            pt.add(geom.sphere('el', 1, 8, 6, E, scale=(0.031 * H, 0.031 * H, 0.031 * H)), f'forearm.{s}', arm_col, arm_mat)
            pt.add(geom.cyl_between('fa', E, W, 0.029 * H, 0.022 * H, 10), f'forearm.{s}', arm_col, arm_mat)
            hd = Vector((0, 0.2, -0.98)).normalized()
            if self.hero:
                self._hand(pt, W, hd, s, sgn, skin)
            else:
                mid = W + hd * (P['L_hand'] * 0.5)
                pt.add(geom.sphere('pa', 1, 8, 6, mid, rot=(0.2, 0, 0), scale=(0.024 * H, 0.011 * H, 0.04 * H)), f'hand.{s}', skin, SKIN)
            pt.add(geom.cyl_between('th', Hp, K, 0.056 * H * w, 0.043 * H, 10), f'thigh.{s}', pants, PANTS)
            pt.add(geom.sphere('kn', 1, 8, 6, K, scale=(0.041 * H, 0.041 * H, 0.041 * H)), f'shin.{s}', pants, PANTS)
            pt.add(geom.cyl_between('sn', K, A, 0.04 * H, 0.027 * H, 10), f'shin.{s}', pants, PANTS)
            pt.add(geom.sphere('ft', 1, 8, 6, (A.x, 0.045 * H, 0.028 * H), scale=(0.03 * H * w, 0.078 * H, 0.028 * H)), f'foot.{s}', shoes, SHOES)
        if self.coat:
            pt.add(geom.cyl('ct', 0.09 * H, 0.17 * H, 12, r_top=0.07 * H, loc=(0, 0, P['hipz'] - 0.13 * H), scale=(w, 0.78, 1)), 'hips', cloth, CLOTH)
        return pt

    def _hand(self, pt, W, hd, s, sgn, skin):
        """Detailed hand: palm + 4 fingers (2 segments) + thumb. Palm faces the body."""
        H = self.H
        n = Vector((sgn, 0, 0))          # palm normal (toward body centre)
        w = hd.cross(n).normalized()     # across the palm (index -> pinky direction)
        L = 0.055 * H
        centre = W + hd * (L * 0.5)
        # palm: overlapping flattened spheres along the hand axis
        for k in (-1, 0, 1):
            pt.add(geom.sphere('pm', 1, 6, 5, centre + hd * (k * L * 0.3), scale=(0.02 * H, 0.007 * H, 0.012 * H)), f'hand.{s}', skin, SKIN)
        fw, fr = 0.0045 * H, 0.0055 * H
        for i, k in enumerate((-1.5, -0.5, 0.5, 1.5)):
            base = W + hd * (L * 0.9) + w * (k * fw * 2.2)
            l1, l2 = (0.026 - 0.003 * abs(k)) * H, (0.02 - 0.003 * abs(k)) * H
            d1 = (hd + n * 0.25).normalized()
            m1 = base + d1 * l1
            pt.add(geom.cyl_between('f1', base, m1, fr * (1 - 0.12 * abs(k)), fr * 0.85, 6), f'hand.{s}', skin, SKIN)
            d2 = (d1 + n * 0.9).normalized()
            pt.add(geom.cyl_between('f2', m1, m1 + d2 * l2, fr * 0.85, fr * 0.65, 6), f'hand.{s}', skin, SKIN)
        tb = W + hd * (L * 0.35) + w * (-2.0 * fw)
        pt.add(geom.cyl_between('th', tb, tb + (hd * 0.5 + w * -0.8 + n * 0.3).normalized() * 0.035 * H, fr * 1.2, fr * 0.9, 6), f'hand.{s}', skin, SKIN)

    # ------------------------------------------------------------------ pose
    def pose(self, root=(0, 0, 0), yaw=0.0, act=None):
        """Pose in world space. act: dict with pelvis, pelvis_yaw, lean, side, twist, head=(pitch,yaw,roll),
        feet={L:(x,y,z,pitch)..}, hands={L:(x,y,z)..} in LOCAL coords, hand_twist={L:rad}, arm_twist."""
        act = act or {}
        P, H = self.P, self.H
        root = Vector(root)
        f, r = fwd(yaw), rgt(yaw)
        pel = act.get('pelvis', (0, 0, 0))
        hp = root + r * pel[0] + f * pel[1] + UP * (P['hipz'] + pel[2])
        py = yaw + act.get('pelvis_yaw', 0.0)
        pp, pr = act.get('pelvis_pitch', 0.0), act.get('pelvis_roll', 0.0)
        lean, side, twist = act.get('lean', 0.0), act.get('side', 0.0), act.get('twist', 0.0)
        self.rig.place('hips', hp, tilt_dir(pp, pr, yaw), py)
        self.rig.chain('spine', tilt_dir(pp + lean * 0.5, pr + side * 0.5, yaw), py + twist * 0.5)
        self.rig.chain('chest', tilt_dir(pp + lean, pr + side, yaw), py + twist)
        self.rig.chain('neck', tilt_dir(pp + lean * 0.9 + act.get('neck_pitch', 0.0), pr + side * 0.9, yaw), py + twist * 0.85)
        hpit, hyaw, hrol = act.get('head', (0, 0, 0))
        hy = py + twist * 0.8 + hyaw
        self.rig.chain('head', tilt_dir(pp + lean * 0.8 + hpit, pr + side * 0.8 + hrol, hy), hy)
        Mc, Mhp = self.rig.posed['chest'], self.rig.posed['hips']
        feet = act.get('feet')
        hands = act.get('hands')
        hand_twist = act.get('hand_twist', {})
        hand_dir = act.get('hand_dir')
        arm_twist = act.get('arm_twist', 0.0)
        at = arm_twist
        for i, (s, sgn) in enumerate((('L', -1), ('R', 1))):
            S = Mc @ self.off_sh[s]
            Hp = Mhp @ self.off_hip[s]
            if hands is None or hands.get(s) is None:
                Wt = root + r * (sgn * (P['shw'] + 0.03 * H) * self.width) + f * 0.04 * H + UP * (0.47 * H + pel[2])
            else:
                hl = hands[s]
                Wt = root + r * hl[0] + f * hl[1] + UP * hl[2]
            pole = -f + r * sgn * 0.45 - UP * 0.1
            E, W = two_bone(S, Wt, P['L_up'], P['L_fore'], pole)
            self.rig.place(f'upper_arm.{s}', S, (E - S).normalized(), yaw + at)
            self.rig.chain(f'forearm.{s}', (W - E).normalized(), yaw)
            dh = Vector(hand_dir[s]).normalized() if hand_dir and hand_dir.get(s) else (W - E).normalized()
            self.rig.chain(f'hand.{s}', dh, yaw + hand_twist.get(s, 0.0))
            self.wrist[s] = W
            A = feet[s] if feet else None
            if A is None:
                At = root + r * (sgn * P['hipw'] * 0.95) + UP * (P['anklez'])
            else:
                At = root + r * A[0] + f * A[1] + UP * A[2]
            pitch = A[3] if A is not None and len(A) > 3 else 0.0
            fyaw = yaw + (A[4] if A is not None and len(A) > 4 else 0.0)
            pole = (act.get('knee') or {}).get(s)
            pole = (root + r * pole[0] + f * pole[1] + UP * pole[2]) - Hp if pole else (fwd(py) + r * sgn * 0.12)
            K, A2 = two_bone(Hp, At, P['L_thigh'], P['L_shin'], pole)
            self.rig.place(f'thigh.{s}', Hp, (K - Hp).normalized(), yaw)
            self.rig.chain(f'shin.{s}', (A2 - K).normalized(), yaw)
            self.rig.place(f'foot.{s}', A2, rot(rgt(fyaw), pitch) @ fwd(fyaw), fyaw)
            self.ankle[s] = A2
        self.head_pos = self.rig.posed['head'].translation + self.rig.bone_dir('head') * (0.063 * H)
        return self

    def act(self, frame, root, yaw, act=None):
        """Pose and bake keyframes at `frame`."""
        self.pose(root, yaw, act)
        self.rig.key(frame)
        return self
