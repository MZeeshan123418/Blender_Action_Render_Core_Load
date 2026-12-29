"""act1b — S03 rooftop arrival, S04 the tin, S04b the seed."""
import bpy, math
from mathutils import Vector
from . import bcommon as bc, geom, city, look, sets_roof as SR, heroes, anim, fx, nature, camera as C
from .shot import Shot, bake_walk, bake_still, to_local, prop_attached
from .rig import UP, fwd, rgt
from . import materials as M
D2R = math.pi / 180


def _roof_look(sh, state='alive'):
    look.night(sh.sc, sh.lights, key_power=0.8, accents=[((-14, -8, 10), (1.0, 0.25, 0.6), 700, 10), ((14, 6, 8), (0.2, 0.8, 1.0), 600, 9)])
    sh.look(res=(1280, 536), spp=4, glare=(0.8, 7, 0.3), fog=((0.03, 0.035, 0.06), 0.45), mist=(10, 420), exposure=0.0)


def build_S03(sh):
    sc = sh.sc
    A = SR.roof(sc, sh.coll, sh.lights, sh.rng, sh.mt, state='alive', seed=21)
    _roof_look(sh)
    mira = heroes.mira(sh.ch, 'child'); nana = heroes.nana(sh.ch); pico = heroes.pico(sh.ch)
    dx, dy = A['door']
    nf = sh.nf\n    fps = float(sh.sc.render.fps)
    # Nana: at the clothesline, hangs a cloth (arms up), then idle
    lp = A['line'][0]
    nana_pos = (lp[0] + 1.2, lp[1] - 0.7, 0)
    def nana_act(f, t):
        a = anim.idle(t, nana.H, 5)
        reach = anim.ramp(f, 40, 110) * (1 - anim.ramp(f, 170, 230))
        a['hands'] = {'L': (-0.15, 0.45 - 0.1 * reach, 1.25 + 0.45 * reach), 'R': (0.1, 0.5 - 0.15 * reach, 1.2 + 0.4 * reach)}
        a['head'] = (0.2 - 0.35 * reach, 0.0, 0.0)
        a['lean'] = 0.03 + 0.08 * reach
        return a
    bake_still(nana, 1, nf, nana_pos, D2R * 90, nana_act, key_every=2)
    # Mira: out of the door, along the south edge, stops near the middle; Pico runs to her; she crouches & pets; up; to the crates
    door = (dx - 0.3, dy, 0)
    stop = (1.2, -4.6, 0)
    path = anim.Path([door, (dx - 2.2, dy - 1.8, 0), (3.0, -5.8, 0), stop, (-2.2, -3.6, 0), (-4.0, -0.3, 0)])
    d_walk1 = path.seg[0] + path.seg[1] + path.seg[2]
    d_walk2 = path.seg[3] + path.seg[4]
    f_walk1 = int(d_walk1 / 1.25 * fps)
    f_pet0, f_pet1 = f_walk1 + 14, f_walk1 + 170
    period = anim.walk_period(1.25, mira.H)
    pet_pos, pet_yaw = stop, D2R * 95
    pico_meet = Vector((stop[0] - 0.9, stop[1] - 0.4, 0))
    pet_frames = {}
    f = 1
    # phase 1: walk
    for f in range(1, f_walk1 + 1):
        s = min(d_walk1, 1.25 * sh.seconds(f))
        p, yaw = path.at(s)
        act = anim.gait(sh.seconds(f), period, 1.25, mira.H, width=mira.width)
        act['head'] = (0.05, 0, 0)
        mira.pose((p.x, p.y, 0), yaw, act); mira.rig.key(f)
    f = f_walk1 + 1
    for f in range(f_walk1 + 1, f_pet0 + 1):   # turn & crouch
        s = anim.smooth((f - f_walk1 - 1) / max(f_pet0 - f_walk1 - 1, 1))
        stand = anim.idle(sh.seconds(f), mira.H, 9)
        crouch = anim.crouch(sh.seconds(f), mira.H, depth=1.0)
        crouch['head'] = (0.55, 0, 0)
        crouch['hands'] = {'L': (0.18, 0.3, 0.55), 'R': (-0.05, 0.42, 0.62)}
        act = anim.blend_act(stand, crouch, s)
        yaw = yaw0 = pet_yaw * s + path.at(d_walk1)[1] * (1 - s)
        mira.pose(pet_pos, yaw, act); mira.rig.key(f)
    # Pico trots in from the scarecrow side and meets her
    ppath = anim.Path([(-3.5, 4.0, 0), (-2.0, 0.5, 0), (pico_meet.x, pico_meet.y, 0)])
    pspd = 2.4
    f_arrive = 1 + int(ppath.total / pspd * fps)
    from . import quad as Q
    def quad_gait(t, period_, speed, s_, duty=0.52, lift=0.05):
        u = (t / period_) % 1.0
        s_len = speed * duty * period_
        paws = {}
        for lg, p0 in {'bL': 0.0, 'fR': 0.0, 'fL': 0.5, 'bR': 0.5}.items():
            tau = (u + p0) % 1.0
            y0 = -0.17 * s_ if lg[0] == 'b' else 0.17 * s_
            if tau < duty:
                y = s_len * (0.5 - tau / duty); z = 0.04 * s_
            else:
                sw = (tau - duty) / (1 - duty)
                y = -s_len * 0.5 + anim.smooth(sw) * s_len
                z = 0.04 * s_ + lift * s_ * math.sin(math.pi * sw)
            paws[lg] = ((-1 if lg[1] == 'L' else 1) * 0.075 * s_, y0 + y, z)
        return dict(paws=paws, body=(0, 0, 0.006 * s_ * math.cos(TAU * 2 * u)), neck=(0, 0.5, 0.8), head=(0, 0.5, 0.3), wag=0.7, wag_t=t, tail_lift=0.3)
    TAU = math.tau
    for f in range(1, f_arrive + 1):
        s = min(ppath.total, pspd * sh.seconds(f))
        p, yaw = ppath.at(s)
        pico.pose((p.x, p.y, 0), yaw, quad_gait(sh.seconds(f), 0.5, pspd, 1.0)); pico.rig.key(f)
    for f in range(max(f_arrive + 1, 1), nf + 1, 1):
        t = sh.seconds(f)
        # head up toward Mira while petted, then follow her
        up = anim.ramp(f, f_arrive, f_arrive + 12) * (1 - anim.ramp(f, f_pet1, f_pet1 + 20))
        pico.pose((pico_meet.x, pico_meet.y, 0), 0.6 + 0.3 * up, dict(neck=(0, 0.5 - 0.3 * up, 0.8 + 0.2 * up), head=(0, 0.6, 0.2 + 0.5 * up),
                                                                   wag=0.9, wag_t=t, tail_lift=0.3 + 0.4 * up)); pico.rig.key(f)
    for f in range(f_pet0 + 1, f_pet1 + 1):  # petting
        t = sh.seconds(f)
        crouch = anim.crouch(t, mira.H, depth=1.0)
        crouch['head'] = (0.55, 0.15, 0)
        head_w = pico.head_world
        pet = 0.06 * math.sin(t * 9.0)
        crouch['hands'] = {'L': to_local(head_w + Vector((0.1, -0.05, -0.12)), pet_pos, pet_yaw), 'R': (to_local(head_w, pet_pos, pet_yaw)[0], to_local(head_w, pet_pos, pet_yaw)[1] + pet, to_local(head_w, pet_pos, pet_yaw)[2] + 0.04 + 0.04 * math.cos(t * 9.0))}
        mira.pose(pet_pos, pet_yaw, crouch); mira.rig.key(f)
    f_up = f_pet1 + 1
    f_w2 = f_pet1 + int(d_walk2 / 1.2 * fps)
    for f in range(f_pet1 + 1, f_up + 16):  # stand up
        s = anim.smooth((f - f_pet1 - 1) / 15)
        crouch = anim.crouch(sh.seconds(f), mira.H, depth=1.0); crouch['head'] = (0.55, 0, 0)
        stand = anim.idle(sh.seconds(f), mira.H, 9)
        mira.pose(pet_pos, pet_yaw, anim.blend_act(crouch, stand, s)); mira.rig.key(f)
    f_start2 = f_up + 17
    for f in range(f_start2, min(nf, f_w2) + 1):
        s = min(d_walk2, 1.2 * (sh.seconds(f) - sh.seconds(f_start2)))
        p, yaw = path.at(d_walk1 + s)
        act = anim.gait(sh.seconds(f), anim.walk_period(1.2, mira.H), 1.2, mira.H, width=mira.width)
        mira.pose((p.x, p.y, 0), yaw, act); mira.rig.key(f)
    f_end_walk = min(nf, f_w2)
    for f in range(f_end_walk + 1, nf + 1):  # tend the tomatoes
        t = sh.seconds(f)
        crouch = anim.crouch(t, mira.H, depth=0.7)
        crouch['head'] = (0.5, 0.3, 0)
        crouch['hands'] = {'L': (0.2, 0.4 + 0.05 * math.sin(t * 1.7), 0.75 + 0.05 * math.sin(t * 2.3)), 'R': (-0.05, 0.45, 0.72 + 0.05 * math.cos(t * 1.9))}
        mira.pose((-4.0, -0.3, 0), 0.1, crouch); mira.rig.key(f)
        pico.pose((-2.4, -1.3, 0), 2.3, dict(head=(0, 0.5, -0.1), neck=(0, 0.5, 0.7), wag=0.5, wag_t=t)); pico.rig.key(f)
    cam = sh.cam(lens=35)
    C.move(cam, [((7.2, -12.5, 1.4), (5.5, -5.5, 1.4)), ((3.4, -9.5, 1.6), (1.0, -4.6, 0.9)), ((2.6, -8.6, 2.2), (-2.5, -0.5, 1.0)), ((2.4, -8.2, 2.3), (-4.0, -0.2, 0.9))],
            1, nf, ease=anim.smoother, shake=0.012, freq=0.6, seed=7)
    return sh


def build_S04(sh):
    sc = sh.sc
    A = SR.roof(sc, sh.coll, sh.lights, sh.rng, sh.mt, state='alive', seed=21, skyline=True)
    _roof_look(sh)
    mira = heroes.mira(sh.ch, 'child'); nana = heroes.nana(sh.ch)
    nf = sh.nf
    mp, myaw = (-1.4, -0.9, 0.0), 0.0
    np_, nyaw = (-1.4, -0.35, 0.0), math.pi
    f_reach0, f_reach1, f_on = 14, 70, 84
    tin_a = SR.props(sh.ch, sh.mt, 'tin'); tin_b = SR.props(sh.ch, sh.mt, 'tin')
    for ob, scale0 in ((tin_a, 1.0), (tin_b, 0.0)):
        for f, s in ((1, scale0), (f_on - 1, scale0), (f_on, 1.0 - scale0)):
            ob.scale = (s, s, s); ob.keyframe_insert('scale', frame=f)
    for f in range(1, nf + 1, 1):
        t = sh.seconds(f)
        reach = anim.ramp(f, f_reach0, f_reach1)
        back = anim.ramp(f, f_on + 6, f_on + 40)
        a = anim.idle(t, nana.H, 5)
        neck = (-1.4, -0.9 + 0.07, 1.22)
        hand = to_local(neck, np_, nyaw)
        a['hands'] = {'R': (0.06, 0.25 + (hand[1] - 0.25) * reach * (1 - back), 1.0 + (hand[2] - 1.0) * reach * (1 - back)),
                      'L': (-0.12, 0.2 + 0.1 * reach * (1 - back), 0.95 + 0.2 * reach * (1 - back))}
        a['head'] = (0.25 + 0.1 * reach, 0, 0)
        a['lean'] = 0.04 + 0.1 * reach
        nana.pose(np_, nyaw, a)
        nana.rig.key(f)
        m = anim.idle(t, mira.H, 9)
        hold = anim.ramp(f, f_on + 10, f_on + 50)
        look = anim.ramp(f, f_on + 20, f_on + 60)
        m['hands'] = {'L': (-0.06, 0.12, 0.95 + 0.05 * hold), 'R': (0.06, 0.12, 0.95 + 0.05 * hold)}
        m['hands']['L'] = (-0.05, 0.1 + 0.14 * hold, 0.9 + 0.02 * hold)
        m['hands']['R'] = (0.05, 0.1 + 0.14 * hold, 0.9 + 0.02 * hold)
        m['head'] = (0.03 + 0.45 * look, 0, 0)
        mira.pose(mp, myaw, m); mira.rig.key(f)
    # tin A in Nana's right hand until f_on, then tin B on Mira's chest
    tt = (nana.rig.arm.matrix_world @ nana.rig.rest['hand.R'] @ Matrix.Translation((0, nana.rig.len['hand.R'] * 0.6, 0))).translation
    tin_a.location = tt + Vector((0, -0.02, -0.02)); nana.rig.attach(tin_a, 'hand.R')
    tc = (mira.rig.arm.matrix_world @ mira.rig.rest['chest']).translation
    tin_b.location = Vector((tc.x, tc.y + 0.07, tc.z + 0.16)); mira.rig.attach(tin_b, 'chest')
    cam = sh.cam(lens=50, fstop=2.8)
    C.move(cam, [((2.6, -4.2, 1.45), (-1.4, -0.6, 1.2)), ((2.0, -3.3, 1.35), (-1.4, -0.6, 1.25))], 1, nf, ease=anim.smoother, shake=0.006, seed=2)
    return sh


def build_S04b(sh):
    sc = sh.sc
    A = SR.roof(sc, sh.coll, sh.lights, sh.rng, sh.mt, state='alive', seed=21, skyline=False)
    _roof_look(sh)
    mira = heroes.mira(sh.ch, 'child')
    cr = A['crates'][2]
    nf = sh.nf
    seed_o = geom.sphere('seed', 0.012, 6, 4, (cr[0] + 0.3, cr[1] - 0.1, cr[2] + 0.012), mat=M.flat('seed_c', 0x6A4A2A, 0.6), coll=sh.ch, scale=(1, 1.4, 1))
    sprout = []
    for k in range(3):
        sprout.append(geom.sphere('sprout', 0.03, 6, 4, (cr[0] + 0.3, cr[1] - 0.1, cr[2] + 0.03), scale=(1.6, 0.5, 0.3), rot=(0.3, 0, k * 2.0), mat=nature.leaf_mat('d'), coll=sh.fxc))
    stem = geom.cyl('stem', 0.004, 0.04, 4, loc=(cr[0] + 0.3, cr[1] - 0.1, cr[2]), mat=M.flat('stem', 0x2a5a20, 0.7), coll=sh.fxc)
    for f, s, h in ((1, 0.0, 0.0), (60, 0.0, 0.0), (96, 1.0, 0.045)):
        for o in sprout:
            o.scale = (1.6 * s, 0.5 * s, 0.3 * s); o.keyframe_insert('scale', frame=f)
        stem.scale = (1, 1, max(h, 0.001)); stem.keyframe_insert('scale', frame=f)
    for f in range(1, nf + 1, 1):
        t = sh.seconds(f)
        press = anim.ramp(f, 20, 36) * (1 - anim.ramp(f, 56, 72))
        a = anim.crouch(t, mira.H, depth=0.85)
        a['hands'] = {'R': (0.06, 0.36 + 0.06 * press, 0.62 - 0.06 * press), 'L': (0.22, 0.3, 0.66)}
        a['head'] = (0.5, 0.1, 0)
        mira.pose((cr[0] + 0.2, cr[1] + 0.95, 0), math.pi, a); mira.rig.key(f)
    cam = sh.cam(lens=60, fstop=2.0)
    C.move(cam, [((cr[0] - 1.3, cr[1] - 1.5, 1.1), (cr[0] + 0.3, cr[1] + 0.15, 0.8)), ((cr[0] - 0.9, cr[1] - 1.2, 0.95), (cr[0] + 0.3, cr[1] + 0.0, 0.66))], 1, nf, ease=anim.smoother, shake=0.004, seed=5)
    return sh


from mathutils import Matrix
BUILDERS = {'S03': build_S03, 'S04': build_S04, 'S04b': build_S04b}
