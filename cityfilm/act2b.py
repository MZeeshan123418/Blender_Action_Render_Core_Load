"""act2b — S09a shelter life, S09b Nana."""
import bpy, math
from mathutils import Vector
from . import bcommon as bc, geom, city, look, sets_shelter as SH, sets_roof as SR, heroes, anim, fx, camera as C, crowd
from .shot import Shot, bake_still, to_local, prop_attached
from . import materials as M
D2R = math.pi / 180


def build_S09a(sh):
    sc = sh.sc
    A = SH.shelter(sc, sh.coll, sh.lights, sh.rng, sh.mt, length=40.0, stair=False)
    nf = sh.nf
    rng = sh.rng
    # people sitting on bunks (lower and upper tiers)
    for i, (x, y, z, tier, s) in enumerate(A['bunks']):
        if rng.random() < 0.45 and abs(y - 16) > 2.5:
            yaw = D2R * 90 * (-1 if x < 0 else 1)
            H = rng.uniform(1.5, 1.8) if tier == 0 else rng.uniform(1.0, 1.35)
            seat = z + 0.12
            def fn(t, _idle, seat=seat, H=H, seed=i):
                a = anim.sit(t, H, seat_h=seat)
                a['head'] = (0.15 + 0.05 * math.sin(t * 0.7 + seed), 0.1 * math.sin(t * 0.3 + seed), 0)
                a['hands'] = {'L': (-0.07, 0.2, seat + 0.09), 'R': (0.07, 0.2, seat + 0.09)}
                return a
            if tier == 0:
                crowd.stander(sh.crowdc, rng, 1, nf, x - s * 0.25, y, yaw, H=H, act_fn=fn)
            else:
                crowd.stander(sh.crowdc, rng, 1, nf, x - s * 0.25, y, yaw, H=H, act_fn=fn)
    # teen Mira kneels at the grow shelves tending lettuce; Pico lies on a bunk
    mira = heroes.mira(sh.ch, 'teen')
    sx, sy = A['shelves'][1]
    for f in range(1, nf + 1, 2):
        t = (f - 1) / 24.0
        a = anim.crouch(t, mira.H, depth=0.55)
        a['hands'] = {'L': (-0.25, 0.42 + 0.06 * math.sin(t * 1.3), 1.15 + 0.1 * math.sin(t * 0.9)), 'R': (0.05, 0.45, 0.75 + 0.08 * math.cos(t * 1.1))}
        a['head'] = (0.35, 0.2, 0.0)
        mira.pose((sx + 0.95, sy - 0.2, 0), D2R * 90, a); mira.rig.key(f)
    pico = heroes.pico(sh.ch, old=False)
    bx, by, bz, tier, s = A['bunks'][9]
    for f in range(1, nf + 1, 4):
        t = (f - 1) / 24.0
        pico.pose((bx - s * 0.05, by, bz + 0.14), D2R * 90, dict(body=(0, 0, -0.22), neck=(0, 0.2, 0.6), head=(0, 0.9, -0.1), wag=0.1, wag_t=t, tail_lift=-0.9,
                                                                  paws={'bL': (-0.07, -0.08, 0.02), 'bR': (0.07, -0.08, 0.02), 'fL': (-0.07, 0.14, 0.02), 'fR': (0.07, 0.14, 0.02)}))
        pico.rig.key(f)
    sh.look(res=(1280, 536), spp=4, glare=(0.9, 7, 0.25), fog=((0.05, 0.06, 0.07), 0.25), mist=(4, 60), exposure=0.2, look='AgX - Medium High Contrast')
    look.interior(sc, sh.lights, power=60)
    cam = sh.cam(lens=26)
    C.move(cam, [((0.3, 31.0, 1.65), (-0.6, 16, 1.4)), ((0.2, 24.0, 1.6), (-0.6, 14, 1.4)), ((0.1, 18.5, 1.55), (-0.5, 12, 1.35))], 1, nf, ease=anim.smoother, shake=0.008, freq=0.6, seed=31)
    return sh


def build_S09b(sh):
    sc = sh.sc
    A = SH.shelter(sc, sh.coll, sh.lights, sh.rng, sh.mt, length=40.0, stair=False)
    nf = sh.nf
    bx, by, bz, tier, s = A['bunks'][11]      # lower bunk, left wall, around y=14.4
    seat = bz + 0.12
    yaw = D2R * 90
    nana = heroes.nana(sh.ch); mira = heroes.mira(sh.ch, 'teen')
    npos = (bx - s * 0.2, by, 0.0); mpos = (bx - s * 0.2, by + 1.25, 0.0)
    tr_a = SR.props(sh.ch, sh.mt, 'trowel'); tr_b = SR.props(sh.ch, sh.mt, 'trowel')
    f_take = 150
    for ob, s0 in ((tr_a, 1.0), (tr_b, 0.0)):
        for f, sv in ((1, s0), (f_take - 1, s0), (f_take, 1.0 - s0)):
            ob.scale = (sv, sv, sv); ob.keyframe_insert('scale', frame=f)
    for f in range(1, nf + 1, 1):
        t = (f - 1) / 24.0
        a = anim.sit(t, nana.H, seat_h=seat)
        a['head'] = (0.5, 0.05, 0.08)
        a['hands'] = {'R': (0.08, 0.22, seat + 0.06), 'L': (-0.07, 0.22, seat + 0.06)}
        a['lean'] = 0.12
        nana.pose(npos, yaw, a); nana.rig.key(f)
        m = anim.sit(t + 3.0, mira.H, seat_h=seat)
        reach = anim.ramp(f, 70, 135) * (1 - anim.ramp(f, f_take + 10, f_take + 60))
        hold = anim.ramp(f, f_take + 50, f_take + 90)
        nhand = Vector((npos[0] + 0.22, npos[1] + 0.0, seat + 0.06))   # Nana's left hand approx (world)
        mh = to_local(nhand, mpos, yaw - math.pi * 0.25)
        rest = (0.08, 0.25, seat + 0.06)
        reach_hand = (rest[0] + (mh[0] - rest[0]) * reach * (1 - hold), rest[1] + (mh[1] - rest[1] + 0.1) * reach * (1 - hold), rest[2] + (mh[2] - rest[2] + 0.04) * reach * (1 - hold))
        chest = (0.1, 0.2 + 0.3 * hold, seat + 0.05 + 0.12 * (1 - hold))
        m['hands'] = {'L': (-0.07, 0.22, seat + 0.06), 'R': tuple(c2 + (r2 - c2) * hold for c2, r2 in zip(chest, reach_hand))}
        m['head'] = (0.35 + 0.15 * hold, -0.3, 0)
        mira.pose(mpos, yaw - math.pi * 0.25, m); mira.rig.key(f)
    tt = (nana.rig.arm.matrix_world @ nana.rig.rest['hand.R'] @ Matrix.Translation((0, nana.rig.len['hand.R'] * 0.6, 0))).translation
    tr_a.location = tt + Vector((0, 0, -0.03)); nana.rig.attach(tr_a, 'hand.R')
    tt2 = (mira.rig.arm.matrix_world @ mira.rig.rest['hand.R'] @ Matrix.Translation((0, mira.rig.len['hand.R'] * 0.6, 0))).translation
    tr_b.location = tt2 + Vector((0, 0, -0.03)); mira.rig.attach(tr_b, 'hand.R')
    tube = A['tubes'][3]
    fx.light_pulse(tube, 120, 0.9, 0.2, lo=0.03)
    sh.look(res=(1280, 536), spp=4, glare=(0.9, 7, 0.25), fog=((0.05, 0.06, 0.07), 0.2), mist=(4, 60), exposure=0.15, look='AgX - Medium High Contrast')
    look.interior(sc, sh.lights, power=40)
    cam = sh.cam(lens=45, fstop=2.8)
    C.move(cam, [((bx + 2.6, by - 3.4, 1.3), (bx + 0.3, by + 0.6, 1.0)), ((bx + 2.2, by - 2.6, 1.25), (bx + 0.3, by + 0.5, 1.0))], 1, nf, ease=anim.smoother, shake=0.004, freq=0.5, seed=41)
    return sh


from mathutils import Matrix
BUILDERS = {'S09a': build_S09a, 'S09b': build_S09b}
