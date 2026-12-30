"""act4 — green within: S14 aerial, S14b tram, S14c koi, S15 market returned, S15b sparrows, S15c kids & puppy, S16 tin again, S17 lanterns."""
import bpy, math, random
from mathutils import Vector
from . import bcommon as bc, geom, city, look, sets_aerial as SA, sets_street as SS, sets_roof as SR, heroes, anim, fx, vehicles as V, nature, camera as C, crowd, quad
from .shot import Shot, bake_walk, bake_still, to_local, prop_attached, handoff_prop_frame
from . import materials as M
D2R = math.pi / 180


def _dusk_look(sh, exposure=0.0, fog_amount=0.3, mist=(10, 500), res=(1280, 536), spp=4, glare=(1.0, 7, 0.2)):
    look.day(sh.sc, sh.lights, sun_dir=(0.5, 0.5, -0.3), sun_color=(1.0, 0.82, 0.62), power=2.8, zenith=(0.14, 0.3, 0.55), horizon=(0.95, 0.62, 0.42), strength=0.85)
    sh.look(res=res, spp=spp, glare=glare, fog=((0.5, 0.28, 0.2), fog_amount), mist=mist, exposure=exposure)


def build_S14(sh):
    sc = sh.sc
    A = SA.aerial(sc, sh.coll, sh.lights, sh.rng, sh.mt, variant='green', n=560, radius=650, traffic=24, seed=9, green=0.75)
    for i in range(7):
        V.holo_koi(sh.fxc, sh.rng.uniform(-200, 200), sh.rng.uniform(-200, 200), sh.rng.uniform(90, 220), yaw=sh.rng.uniform(0, 6.3), size=sh.rng.uniform(8, 18),
                   color=sh.rng.choice([(0.4, 0.85, 1.0), (1.0, 0.6, 0.3), (1.0, 0.4, 0.7)]), ph=sh.rng.random() * 6)
    _dusk_look(sh, exposure=0.0, fog_amount=0.3, mist=(150, 1400))
    cam = sh.cam(lens=32)
    C.move(cam, [((90, -620, 300), (0, 60, 150)), ((60, -480, 250), (0, 60, 150)), ((30, -340, 210), (10, 80, 160))], 1, sh.nf, ease=anim.smoother, shake=0.025, freq=0.4, seed=101, lens_keys=[32, 34, 36])
    return sh


def build_S14b(sh):
    sc = sh.sc
    A = SA.aerial(sc, sh.coll, sh.lights, sh.rng, sh.mt, variant='green', n=260, radius=400, traffic=4, seed=9, green=0.8)
    V.rail(sh.coll, sh.mt, -160, 120, 180, 120, 170.0, w=7.0, piers=True, pier_every=60)
    tr = V.train(sh.coll, sh.mt, 0, 0, 171.2, yaw=D2R * 90, n=4, car_len=14.0, color=0x3A6A4A, lit=True)
    V.move(tr, anim.Path([(-200, 120, 171.2), (220, 120, 171.2)]), 16.0, 1, sh.nf, offset=0, step=2)
    for i in range(4):
        V.holo_koi(sh.fxc, sh.rng.uniform(-60, 60), 150 + sh.rng.uniform(-10, 10), sh.rng.uniform(165, 190), yaw=D2R * 90 + sh.rng.uniform(-0.4, 0.4), size=sh.rng.uniform(6, 11), color=(0.4, 0.85, 1.0), ph=i)
    _dusk_look(sh, exposure=0.0, fog_amount=0.25, mist=(100, 900))
    cam = sh.cam(lens=40)
    C.move(cam, [((-60, 40, 150), (-20, 120, 170)), ((-20, 60, 160), (10, 120, 172))], 1, sh.nf, ease=anim.smoother, shake=0.0, seed=102)
    return sh


def build_S14c(sh):
    sc = sh.sc
    A = SA.aerial(sc, sh.coll, sh.lights, sh.rng, sh.mt, variant='green', n=200, radius=320, traffic=3, seed=9, green=0.9)
    koi = V.holo_koi(sh.fxc, 0, 0, 200, yaw=0.0, size=14, color=(0.4, 0.85, 1.0), ph=0.0)
    kpath = anim.Path([(-40, 60, 200), (0, 0, 195), (30, -60, 205)])
    for f in range(1, sh.nf + 1, 1):
        p, yaw = kpath.at(2.5 * sh.seconds(f))
        koi.location = p; koi.rotation_euler = (0, 0.12 * math.sin(f * 0.07), yaw)
        koi.keyframe_insert('location', frame=f); koi.keyframe_insert('rotation_euler', frame=f)
    for i in range(12):
        z0 = sh.rng.uniform(150, 230)
        V.lantern(sh.fxc, sh.rng.uniform(-60, 60), sh.rng.uniform(-40, 80), z0, size=1.2, rise=0.55, duration=10.0, ceiling_z=z0 + 7.0, wind=(0.8, -0.25), ph=sh.rng.random())
    _dusk_look(sh, exposure=0.0, fog_amount=0.2, mist=(60, 700))
    cam = sh.cam(lens=50)
    C.move(cam, [((20, -80, 195), (-10, 20, 198)), ((12, -50, 198), (0, -10, 198))], 1, sh.nf, ease=anim.smoother, shake=0.0, seed=103)
    return sh


def build_S15(sh):
    sc = sh.sc
    A = SS.street(sc, sh.coll, sh.lights, sh.rng, sh.mt, 'green', length=160, density=1.0)
    nature.planar_probe(sc, sh.coll, (0, A['y0'] + 40, 0.01), (16, 120))
    rng = sh.rng
    for k in range(8):
        x, y = rng.choice([-1, 1]) * rng.uniform(4.4, 5.2), A['y0'] + 6 + k * 18
        nature.tree(sh.coll, rng, x, y, 0.0, height=rng.uniform(4, 7), spread=rng.uniform(1.8, 3.0), kind='round', leaf=rng.choice(['a', 'b', 'd']), trunk_r=0.16, detail=0)
        geom.box('grate', (1.4, 1.4, 0.05), (x, y, 0.0), mat=sh.mt['metal'], coll=sh.coll)
    # the old engine, mossy, at the far end of the alley; children pet it
    mech = quad.Quad(sh.coll, 'oldmech', 'mech', mech=True)
    mech.pose((1.0, A['y0'] + 52, -13.4), 0.4, dict(roll=D2R * 96, neck=(0, 0.3, 0.1), head=(0, 0.9, -0.5), paws={'bL': (0, -7.2, 13.0), 'fL': (0, 7.2, 13.0), 'bR': (0, -7.0, 2.0), 'fR': (0, 7.0, 2.0)}))
    moss = M.organic('moss', 0x2A5A2A, 0x5A9A3A, scale=1.0, rough=0.95)
    for k in range(16):
        geom.sphere('moss', 1, 7, 5, (1.0 + rng.uniform(-4, 4), A['y0'] + 52 + rng.uniform(-8, 8), rng.uniform(2, 8)), scale=(rng.uniform(1.0, 2.5), rng.uniform(1.5, 3.5), rng.uniform(0.3, 0.8)), mat=moss, coll=sh.coll)
    nature.tree(sh.coll, rng, 4.6, A['y0'] + 48.0, 3.0, height=5.5, spread=2.2, kind='round', leaf='d', trunk_r=0.2, detail=0)
    kids = [crowd.Hm.Human(sh.ch, f'kid{i}', rng.uniform(1.05, 1.25), age='child', cloth=rng.choice([0xE07A2A, 0x2A7A9A, 0x9A3A6A]), pants=0x3A3A4A, skin=crowd.pick(rng, 'skin'), hair=crowd.pick(rng, 'hair'), style='short', seed=20 + i) for i in range(2)]
    for f in range(1, sh.nf + 1, 2):
        t = sh.seconds(f)
        for i, kid in enumerate(kids):
            x, y = (1.0 - 4.5 + i * 0.8, A['y0'] + 48 - i * 1.2)
            up = 0.9 + 0.08 * math.sin(t * 2.0 + i)
            kid.pose((x, y, 0), D2R * 40 * (1 if i else -1), anim.idle(t, kid.H, 30 + i) | dict(hands={'R': (0.3, 0.35, up), 'L': (0.05, 0.2, 0.7)}, head=(0.35, 0.0, 0.0), lean=0.12))
            kid.rig.key(f)
    P = SS.people(sc, sh.crowdc, rng, sh.mt, 1, sh.nf, A, n=16, umbrella_p=0.0, vendors=True, both_north=False)
    mira = heroes.mira(sh.ch, 'adult'); yuna = heroes.yuna(sh.ch); tama = heroes.tama(sh.ch)
    prop_attached(sh, 'pot', yuna, 'hand.R')  # Yuna visibly carries her paper seedling pot
    path = anim.Path([(-2.6, A['y0'] - 4, 0), (-2.4, A['y0'] + 20, 0), (-1.6, A['y0'] + 42, 0)])
    def mod(f, act, p, yaw):
        act['hands'] = dict(act['hands']); act['hands']['L'] = (-0.22, 0.12, 0.95)
        act['head'] = (0.0, 0.35 * anim.ramp(f, 160, 260) * (1 - anim.ramp(f, 330, 400)), 0)
        return act
    bake_walk(mira, 1, sh.nf, path, 0.95, act_mod=mod)
    ypath = anim.Path([(-1.6, A['y0'] - 4.6, 0), (-1.4, A['y0'] + 20.4, 0), (-0.7, A['y0'] + 42.2, 0)])
    def ymod(f, act, p, yaw):
        act['hands'] = dict(act['hands']); act['hands']['R'] = (0.12, 0.18, 0.75)
        act['head'] = (0.05, -0.3 * anim.ramp(f, 150, 260) * (1 - anim.ramp(f, 330, 400)), 0)
        return act
    bake_walk(yuna, 1, sh.nf, ypath, 0.95, start=0.3, act_mod=ymod)
    tpath = anim.Path([(-1.0, A['y0'] - 5.5, 0), (-0.8, A['y0'] + 18, 0), (-0.2, A['y0'] + 40, 0)])
    for f in range(1, sh.nf + 1, 1):
        t = sh.seconds(f)
        s = 0.95 * t
        if s < tpath.total:
            p, yaw = tpath.at(s, end_behavior='exit')
            tama.pose((p.x, p.y, 0), yaw, quad.gait(t, 0.36, 1.35, 0.62, lift=0.03, x=0.07)); tama.rig.key(f)
    _dusk_look(sh, exposure=0.0, fog_amount=0.2, mist=(8, 200))
    cam = sh.cam(lens=32)
    C.move(cam, [((-5.0, A['y0'] - 2.0, 1.5), (1.0, A['y0'] + 46, 4.0)), ((-3.6, A['y0'] + 6.0, 1.55), (1.0, A['y0'] + 48, 4.5))], 1, sh.nf, ease=anim.smoother, shake=0.01, freq=0.5, seed=111)
    return sh


def build_S15b(sh):
    sc = sh.sc
    coll = sh.coll
    geom.box('ground', (30, 30, 0.4), (0, 0, -0.4), mat=M.organic('park_grass', 0x2A5A22, 0x4A8A36, scale=1.0, rough=0.9), coll=coll)
    city.bench(coll, sh.mt, 0, 0, rot=0.0)
    for k in range(5):
        nature.tree(coll, sh.rng, -8 + k * 4.5, 5 + sh.rng.uniform(-2, 2), 0, height=sh.rng.uniform(5, 8), spread=2.8, leaf='a', detail=0)
    vet = crowd.Hm.Human(sh.ch, 'vet', 1.74, width=1.05, cloth=0x3A4A3A, pants=0x2A2A2A, hair=0x9A9A9A, style='cap', skin=0xC8956E, seed=77)
    nf = sh.nf
    for f in range(1, nf + 1, 2):
        t = sh.seconds(f)
        throw = anim.ramp(f, 30, 44) * (1 - anim.ramp(f, 46, 60)) + anim.ramp(f, 90, 104) * (1 - anim.ramp(f, 106, 120))
        a = anim.sit(t, vet.H, seat_h=0.45)
        a['hands'] = {'R': (0.15 + 0.1 * throw, 0.3 + 0.25 * throw, 0.7 + 0.25 * throw), 'L': (-0.1, 0.25, 0.6)}
        a['head'] = (0.1, -0.4, 0.0)
        vet.pose((0.2, 0.1, 0), D2R * 270, a); vet.rig.key(f)
    birds = []
    for i in range(7):
        b = V._group(sh.fxc, 'bird', sh.rng.uniform(-1.5, 2.5), sh.rng.uniform(-1.8, -0.8), 0.05, sh.rng.uniform(0, 6),
                     [geom.sphere('bb', 1, 7, 5, (0, 0, 0.05), scale=(0.045, 0.08, 0.045), mat=M.flat('sparrow', 0x7A6A58, 0.8), coll=sh.fxc),
                      geom.sphere('bh', 1, 6, 4, (0, 0.06, 0.08), scale=(0.03, 0.03, 0.03), mat=M.flat('sparrow_h', 0x4A3A2A, 0.8), coll=sh.fxc),
                      geom.box('wing', (0.12, 0.05, 0.01), (0, 0, 0.05), rot=(0, 0.4, 0), mat=M.flat('sparrow_w', 0x5A4A3A, 0.8), coll=sh.fxc),
                      geom.box('wing', (0.12, 0.05, 0.01), (0, 0, 0.05), rot=(0, -0.4, 0), mat=M.flat('sparrow_w', 0x5A4A3A, 0.8), coll=sh.fxc)])
        fps = float(sh.sc.render.fps) / float(sh.sc.render.fps_base)
        for axis, ex in ((0, f'{b.location.x:.2f} + 0.12*sin(((frame-1)/{fps:.8f})*1.2 + {i})'),
                         (1, f'{b.location.y:.2f} + 0.1*cos(((frame-1)/{fps:.8f})*1.032 + {i * 1.3})'),
                         (2, f'0.05 + 0.06*max(0, sin(((frame-1)/{fps:.8f})*12.0 + {i * 0.7}))')):
            fc = b.driver_add('location', axis); fc.driver.type = 'SCRIPTED'; fc.driver.expression = ex
        fc = b.driver_add('rotation_euler', 2); fc.driver.type = 'SCRIPTED'; fc.driver.expression = f'sin(((frame-1)/{fps:.8f})*0.72 + {i})'
        birds.append(b)
    _dusk_look(sh, exposure=0.0, fog_amount=0.15, mist=(10, 120))
    cam = sh.cam(lens=50, fstop=2.8)
    C.move(cam, [((-1.6, -3.4, 0.7), (0.2, -0.4, 0.5)), ((-1.2, -3.0, 0.65), (0.2, -0.3, 0.5))], 1, nf, ease=anim.smoother, shake=0.004, freq=0.5, seed=121)
    return sh


def build_S15c(sh):
    sc = sh.sc
    coll = sh.coll
    geom.box('ground', (30, 30, 0.4), (0, 0, -0.4), mat=M.organic('park_grass', 0x2A5A22, 0x4A8A36, scale=1.0, rough=0.9), coll=coll)
    city.bench(coll, sh.mt, 1.6, 1.4, rot=D2R * 20, mat=M.flat('bench_green', 0x3A6A4A, 0.7))
    for k in range(3):
        nature.tree(coll, sh.rng, -5 + k * 5, 4 + sh.rng.uniform(-2, 2), 0, height=sh.rng.uniform(5, 8), spread=2.8, leaf='d', detail=0)
    rng = sh.rng
    kids = [crowd.Hm.Human(sh.ch, f'k{i}', rng.uniform(1.1, 1.3), age='child', cloth=rng.choice([0xE07A2A, 0x2A7A9A, 0x9A3A6A]), pants=0x3A3A4A, skin=crowd.pick(rng, 'skin'), hair=crowd.pick(rng, 'hair'), style=rng.choice(['short', 'bob']), seed=40 + i) for i in range(2)]
    tama = heroes.tama(sh.ch)
    nf = sh.nf
    for f in range(1, nf + 1, 1):
        t = sh.seconds(f)
        for i, kid in enumerate(kids):
            a = anim.crouch(t, kid.H, depth=0.7 + 0.1 * math.sin(t * 1.3 + i))
            a['hands'] = {'R': (0.15, 0.35 + 0.05 * math.sin(t * 4 + i), 0.55 + 0.05 * math.cos(t * 4 + i)), 'L': (-0.1, 0.3, 0.6)}
            a['head'] = (0.5, 0.0, 0.0)
            kid.pose((-0.6 + i * 0.9, -0.2 - i * 0.3, 0), D2R * 10 + i * 0.3, a); kid.rig.key(f)
        bounce = 0.08 * max(0.0, math.sin(t * 7.0))
        tama.pose((0.1, -1.2, 0), D2R * 90, dict(body=(0, 0, bounce), neck=(0, 0.7, 0.9), head=(0, 0.8, 0.2), wag=1.0, wag_t=t, tail_lift=0.6,
                                               paws={'bL': (-0.07, -0.1, 0.02), 'bR': (0.07, -0.1, 0.02), 'fL': (-0.07, 0.12, 0.02 + bounce * 0.5), 'fR': (0.07, 0.12, 0.02 + bounce * 0.5)}))
        tama.rig.key(f)
    _dusk_look(sh, exposure=0.0, fog_amount=0.15, mist=(10, 120))
    cam = sh.cam(lens=40, fstop=2.8)
    C.move(cam, [((2.2, -3.6, 0.9), (0.2, -0.6, 0.45)), ((1.8, -3.1, 0.8), (0.2, -0.5, 0.45))], 1, nf, ease=anim.smoother, shake=0.005, freq=0.5, seed=122)
    return sh


def build_S16(sh):
    sc = sh.sc
    A = SR.roof(sc, sh.coll, sh.lights, sh.rng, sh.mt, state='restored', seed=21)
    mira = heroes.mira(sh.ch, 'adult'); yuna = heroes.yuna(sh.ch); tama = heroes.tama(sh.ch)
    cr = A['crates'][7]
    nf = sh.nf
    yp = (cr[0] + 0.2, cr[1] - 0.55, 0.0); yyaw = 0.0
    f_reach0, f_reach1, f_on = 100, 160, 170
    tin = SR.props(sh.ch, sh.mt, 'tin')
    mp = (cr[0] + 0.6, cr[1] - 0.6 - 0.55, 0.0)
    for f in range(1, nf + 1, 1):
        t = sh.seconds(f)
        press = anim.ramp(f, 30, 44) * (1 - anim.ramp(f, 46, 60))
        y = anim.crouch(t, yuna.H, depth=0.85)
        y['hands'] = {'R': (0.06, 0.34 + 0.08 * press, 0.58 - 0.05 * press), 'L': (0.22, 0.28, 0.66)}
        y['head'] = (0.55, 0.0, 0.0)
        look = anim.ramp(f, f_on - 10, f_on + 30)
        hold = anim.ramp(f, f_on - 12, f_on + 8)
        y['hands'] = {'R': (0.06 + (0.05 - 0.06) * hold, 0.34 + (0.18 - 0.34) * hold, 0.58 + (0.95 - 0.58) * hold), 'L': (0.22 + (-0.05 - 0.22) * hold, 0.28 + (0.18 - 0.28) * hold, 0.66 + (0.95 - 0.66) * hold)}
        y['head'] = (0.55 * (1 - look) + 0.03, 0.0, 0.0)
        y['lean'] = 0.45 * (1 - hold) + 0.05 * hold
        y['pelvis'] = (0, 0, -0.30 * 0.85 * (1 - hold))
        yuna.pose(yp, yyaw, y); yuna.rig.key(f)
        reach = anim.ramp(f, f_reach0, f_reach1); back = anim.ramp(f, f_on + 6, f_on + 40)
        m = anim.idle(t, mira.H, 9)
        neck = Vector((yp[0], yp[1] + 0.07, 1.05))
        mh = to_local(neck, mp, 0.0)
        m['hands'] = {'R': (0.08 + (mh[0] + 0.07 - 0.08) * reach * (1 - back), 0.25 + (mh[1] - 0.25) * reach * (1 - back), 1.0 + (mh[2] - 1.0) * reach * (1 - back)),
                      'L': (-0.12 + (mh[0] - 0.07 + 0.12) * reach * (1 - back), 0.2 + (mh[1] - 0.2) * reach * (1 - back), 0.95 + (mh[2] - 0.95) * reach * (1 - back))}
        m['head'] = (0.3 * reach * (1 - back) + 0.1, 0.0, 0.0)
        m['lean'] = 0.05 + 0.25 * reach * (1 - back)
        mira.pose(mp, 0.0, m); mira.rig.key(f)
        tama.pose((cr[0] + 2.4, cr[1] - 0.4, 0), 2.4, dict(body=(0, 0, -0.08), neck=(0, 0.4, -0.2), head=(0, 0.6, -0.6), wag=0.8, wag_t=t,
                                                          paws={'fL': (-0.07, 0.1, 0.02), 'fR': (0.07, 0.1, 0.02 + 0.05 * max(0, math.sin(t * 6))), 'bL': (-0.07, -0.08, 0.02), 'bR': (0.07, -0.08, 0.02)}))
        tama.rig.key(f)
        transfer = anim.ramp(f, f_on - 12, f_on + 12)
        handoff_prop_frame(tin, mira.rig, 'hand.R', yuna.rig, 'chest', transfer, f,
                           source_offset=(0, -0.02, -0.02), target_offset=(0, 0.06, 0.10),
                           source_anchor='tail', target_anchor='origin')
    _dusk_look(sh, exposure=0.0, fog_amount=0.25, mist=(10, 420))
    cam = sh.cam(lens=45, fstop=2.8)
    C.move(cam, [((cr[0] + 2.4, cr[1] - 3.2, 1.3), (cr[0] + 0.4, cr[1] - 0.6, 0.9)), ((cr[0] + 1.9, cr[1] - 2.7, 1.25), (cr[0] + 0.4, cr[1] - 0.6, 1.0))], 1, nf, ease=anim.smoother, shake=0.005, freq=0.5, seed=131)
    return sh


def build_S17(sh):
    sc = sh.sc
    A = SR.roof(sc, sh.coll, sh.lights, sh.rng, sh.mt, state='restored', seed=21)
    mira = heroes.mira(sh.ch, 'adult'); yuna = heroes.yuna(sh.ch); tama = heroes.tama(sh.ch)
    nf = sh.nf
    ey, eyaw = A['edges']['s']
    sp = (0.8, ey + 0.25); syaw = math.pi
    for f in range(1, nf + 1, 2):
        t = sh.seconds(f)
        a = anim.sit(t, mira.H, seat_h=1.1)
        a['hands'] = {'L': (-0.1, 0.25, 1.15), 'R': (0.1, 0.25, 1.15)}
        a['feet'] = {'L': (-0.1, -0.45, -0.6, 0.0), 'R': (0.1, -0.45, -0.6, 0.0)}
        a['head'] = (0.0, 0.0, 0.0)
        mira.pose((sp[0] + 0.4, sp[1], 0), syaw, a); mira.rig.key(f)
        y = anim.sit(t + 1.0, yuna.H, seat_h=1.1)
        y['hands'] = {'L': (-0.08, 0.2, 1.15), 'R': (0.08, 0.2, 1.15)}
        y['feet'] = {'L': (-0.08, -0.4, -0.5, 0.0), 'R': (0.08, -0.4, -0.5, 0.0)}
        y['head'] = (0.05 * math.sin(t * 0.6), 0.2 * math.sin(t * 0.3), 0)
        yuna.pose((sp[0] - 0.5, sp[1], 0), syaw, y); yuna.rig.key(f)
        tama.pose((sp[0] + 1.3, sp[1] + 0.6, 0), 2.5, dict(head=(0, 0.6, -0.2), neck=(0, 0.5, 0.6), wag=0.4, wag_t=t)); tama.rig.key(f)
    # Lanterns launch from the rooftop after the shared look. All spawn above the roof,
    # rise under a common wind field and fade before leaving the shot's sky domain.
    for i in range(24):
        lx = sp[0] + sh.rng.uniform(-7.0, 7.0)
        ly = sp[1] + sh.rng.uniform(-3.0, 7.0)
        lz = 2.2 + sh.rng.uniform(0.1, 0.35)
        launch = 48 + (i % 12) * 2
        V.lantern(sh.fxc, lx, ly, lz, size=sh.rng.uniform(0.55, 0.9),
                  rise=sh.rng.uniform(1.1, 1.6), duration=8.0,
                  ceiling_z=17.0, wind=(0.16, 0.07), response_time=0.9,
                  launch_frame=launch, ph=sh.rng.random())
    fx.drift(sh.fxc, sh.mt, 'fly', 36, (-12, -9, 0.3, 12, 10, 4.0),
             size=(0.012, 0.02), speed=0.04, direction='hover', lifetime=9.0,
             wind=(0.015, 0.012), fade_seconds=1.1, seed=14,
             mat=M.emissive('firefly', 0xD8FF70, 12), sway=0.12)
    look.night(sc, sh.lights, key_power=1.6, accents=[((-14, -8, 10), (1.0, 0.25, 0.6), 1400, 10), ((14, 6, 8), (0.2, 0.8, 1.0), 1200, 9)])
    sh.look(res=(1280, 536), spp=4, glare=(0.9, 8, 0.35), fog=((0.03, 0.035, 0.06), 0.3), mist=(10, 900), exposure=0.6)
    cam = sh.cam(lens=35)
    C.move(cam, [((-2.5, -14.5, 1.6), (0.6, -8.5, 1.3)), ((-1.0, -12.5, 2.2), (0.5, -8.5, 1.4)), ((6.0, -6.0, 10.0), (0.5, -6.0, 3.0)), ((14.0, 30.0, 70.0), (0.0, 60.0, 120.0))],
            1, nf, ease=anim.smoother, shake=0.0, seed=141, lens_keys=[40, 38, 32, 28])
    return sh


from mathutils import Matrix
BUILDERS = {'S14': build_S14, 'S14b': build_S14b, 'S14c': build_S14c, 'S15': build_S15, 'S15b': build_S15b, 'S15c': build_S15c, 'S16': build_S16, 'S17': build_S17}
