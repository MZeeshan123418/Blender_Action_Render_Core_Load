"""act3 — after the rain: S10 hatch, S11a ruins walk, S11b deer lobby, S11c fox office, S11d tree through bus, S12 planting, S13 time-lapse."""
import bpy, math
from mathutils import Matrix, Vector
from . import bcommon as bc, geom, city, look, sets_aerial as SA, sets_street as SS, sets_roof as SR, sets_shelter as SHS, heroes, anim, fx, vehicles as V, nature, camera as C, crowd, quad
from .shot import Shot, bake_walk, bake_still, to_local, prop_attached
from . import materials as M
D2R = math.pi / 180


def _fog_look(sh, exposure=0.0, fog_amount=0.45, mist=(10, 420), spp=4, res=(1280, 536)):
    look.foggy(sh.sc, sh.lights, sun_dir=(0.3, 0.7, -0.35), color=(1.0, 0.85, 0.7), power=1.4)
    sh.look(res=res, spp=spp, glare=(1.0, 7, 0.2), fog=((0.62, 0.6, 0.58), fog_amount), mist=mist, exposure=exposure)


def build_S10(sh):
    sc = sh.sc
    A = SHS.shelter(sc, sh.coll, sh.lights, sh.rng, sh.mt, length=12.0, stair=True)
    door = A['door']
    for f, ang in ((1, 0.0), (30, 0.0), (70, D2R * 105)):
        door.rotation_euler = (0, 0, ang); door.keyframe_insert('rotation_euler', frame=f)
    door.location = (0, -8.3, 4.3)
    shaft = bc.area_light('shaft', sh.lights, (0, -9.5, 5.6), 3.0, (1.0, 0.85, 0.65), 900, (0, -3, 2.5), shape='RECTANGLE', size_y=3.0)
    shaft.data.use_shadow = True
    mira = heroes.mira(sh.ch, 'adult'); pico = heroes.pico(sh.ch, old=True)
    path = SHS.stairs_path()
    def mod(f, act, p, yaw):
        act['head'] = (0.1 + 0.25 * anim.ramp(f, 100, 180), 0.1 * math.sin(f * 0.05), 0)
        act['lean'] = 0.08
        return act
    bake_walk(mira, 1, sh.nf, path, 0.78, start=0.3, act_mod=mod, key_every=1)
    ppath = anim.Path([(0.5, 1.6, 0), (0.5, -0.4, 0), (0.5, -7.4, 3.8)])
    for f in range(1, sh.nf + 1, 1):
        t = sh.seconds(f)
        s = min(ppath.total, 0.95 * t + 0.2)
        p, yaw = ppath.at(s, end_behavior='exit')
        pico.pose((p.x, p.y, p.z), yaw, quad.gait(t, 0.5, 0.95, 1.0, lift=0.03, x=0.07)); pico.rig.key(f)
    _fog_look(sh, exposure=0.0, fog_amount=0.5, mist=(2, 40), res=(1280, 536))
    cam = sh.cam(lens=28)
    C.move(cam, [((0.9, -7.4, 5.3), (-0.1, -3.2, 1.6)), ((0.8, -7.2, 5.2), (0.0, -3.6, 1.8))], 1, sh.nf, ease=anim.smoother, shake=0.006, freq=0.5, seed=51)
    return sh


def build_S11a(sh):
    sc = sh.sc
    A = SS.street(sc, sh.coll, sh.lights, sh.rng, sh.mt, 'ruin', length=160, density=0.3)
    nature.planar_probe(sc, sh.coll, (0, A['y0'] + 40, 0.01), (16, 120))
    # rubble mounds and weeds in the street
    for k in range(6):
        nature.rock(sh.coll, sh.rng, sh.rng.uniform(-5, 5), A['y0'] + sh.rng.uniform(5, 150), r=sh.rng.uniform(0.5, 1.6))
    for k in range(10):
        x, y = sh.rng.uniform(-5, 5), A['y0'] + sh.rng.uniform(5, 150)
        for j in range(4):
            s = sh.rng.uniform(0.3, 1.0)
            geom.box('rubble', (s, s * 0.8, s * 0.6), (x + sh.rng.uniform(-1.5, 1.5), y + sh.rng.uniform(-1.5, 1.5), 0), rot=(sh.rng.uniform(-0.5, 0.5), sh.rng.uniform(-0.5, 0.5), sh.rng.uniform(0, 3)), pivot='center', mat=sh.mt['rubble'], coll=sh.coll)
        nature.bush(sh.coll, sh.rng, x, y, 0.0, r=0.5, leaf='b', n=2)
    # the dead engine on its side in the middle of the avenue, sapling in its hand
    mech = quad.Quad(sh.coll, 'deadmech', 'mech', mech=True)
    f = Vector((math.sin(0.3), math.cos(0.3), 0))
    r = Vector((math.cos(0.3), math.sin(0.3), 0))
    lying = dict(neck=(0, 0.3, 0.15), head=(0, 0.9, -0.5))
    # body on its right side: hips direction along f with twist ~85deg; legs extend sideways-up
    lying['paws'] = {'bL': (0, -7.2, 13.0), 'fL': (0, 7.2, 13.0), 'bR': (0, -7.0, 2.0), 'fR': (0, 7.0, 2.0)}
    lying['roll'] = D2R * 96
    mech.pose((-1.0, A['y0'] + 24, -13.4), 0.3, lying)
    # moss patches and the sapling
    rng = sh.rng
    moss = M.organic('moss', 0x2A5A2A, 0x4A8A3A, scale=1.0, rough=0.95)
    for k in range(14):
        o = geom.sphere('moss', 1, 7, 5, (-1.0 + rng.uniform(-4, 4), A['y0'] + 24 + rng.uniform(-8, 8), rng.uniform(2, 8)), scale=(rng.uniform(1.0, 2.5), rng.uniform(1.5, 3.5), rng.uniform(0.3, 0.8)), mat=moss, coll=sh.coll)
    nature.tree(sh.coll, rng, 2.5, A['y0'] + 20.0, 4.0, height=5.5, spread=2.2, kind='round', leaf='a', trunk_r=0.2, detail=0)
    mira = heroes.mira(sh.ch, 'adult'); pico = heroes.pico(sh.ch, old=True)
    path = anim.Path([(-2.6, A['y0'] + 1, 0), (-2.4, A['y0'] + 18, 0), (-1.6, A['y0'] + 36, 0), (-1.2, A['y0'] + 50, 0)])
    def mod(f, act, p, yaw):
        act['head'] = (0.12, 0.35 * anim.ramp(f, 60, 150) * (1 - anim.ramp(f, 220, 300)), 0)
        act['hands'] = dict(act['hands']); act['hands']['L'] = (-0.12, -0.05, 0.5)
        return act
    bake_walk(mira, 1, sh.nf, path, 0.95, start=0.0, act_mod=mod)
    ppath = anim.Path([(-3.6, A['y0'] + 2.5, 0), (-3.4, A['y0'] + 20, 0), (-2.6, A['y0'] + 37, 0)])
    for f in range(1, sh.nf + 1, 1):
        t = sh.seconds(f)
        s = 0.9 * t
        p, yaw = ppath.at(s)
        pico.pose((p.x, p.y, 0), yaw, quad.gait(t, 0.55, 0.9, 1.0, lift=0.025, x=0.07)); pico.rig.key(f)
    fx.drift(sh.fxc, sh.mt, 'ash', 90, (-12, A['y0'] - 6, 0.5, 12, A['y0'] + 50, 5.0), size=(0.012, 0.03), speed=0.18, direction='fall', lifetime=20.0, wind=(0.025, 0.01), fade_seconds=1.2, seed=10, mat=M.flat('ash_m', 0xDDDDDD, 0.9), sway=0.18)
    _fog_look(sh, exposure=0.1, fog_amount=0.32, mist=(10, 160))
    cam = sh.cam(lens=32)
    C.move(cam, [((-2.0, A['y0'] - 1.0, 1.7), (-1.0, A['y0'] + 26, 3.0)), ((-1.2, A['y0'] + 5.0, 1.65), (-0.8, A['y0'] + 38, 2.4))], 1, sh.nf, ease=anim.smoother, shake=0.01, freq=0.5, seed=61)
    return sh


def lobby(sh):
    coll = sh.coll
    conc = sh.mt['concrete_lt'] if 'concrete_lt' in sh.mt else M.organic('lobby_floor', 0x3A3C3C, 0x4A4C4C, scale=0.3, rough=0.25)
    geom.box('floor', (22, 16, 0.4), (0, 0, -0.4), mat=conc, coll=coll)
    for i in range(3):
        for j in range(2):
            geom.cyl('column', 0.5, 5.0, 12, loc=(-6 + i * 6, -3 + j * 6, 0), mat=sh.mt['concrete_lt'], coll=coll)
    geom.box('ceil', (22, 16, 0.4), (0, 0, 5.0), mat=sh.mt['concrete'], coll=coll)
    geom.box('wall_back', (22, 0.4, 5), (0, 8.2, 0), mat=sh.mt['concrete'], coll=coll)
    for s in (-1, 1):
        geom.box('wall_side', (0.4, 16, 5), (s * 11.2, 0, 0), mat=sh.mt['concrete'], coll=coll)
    # broken front: ragged wall segments, open to the foggy city
    for k in range(5):
        w = sh.rng.uniform(1.5, 3.5)
        geom.box('wall_front', (w, 0.4, sh.rng.uniform(1.0, 3.0)), (-11 + k * 5.0 + w / 2, -8.2, 0), mat=sh.mt['concrete'], coll=coll)
    for k in range(16):
        s = sh.rng.uniform(0.3, 1.2)
        geom.box('rubble', (s, s * 0.8, s * 0.5), (sh.rng.uniform(-9, 9), sh.rng.uniform(-7, 7), 0), rot=(sh.rng.uniform(-0.5, 0.5), sh.rng.uniform(-0.5, 0.5), sh.rng.uniform(0, 3)), pivot='center', mat=sh.mt['rubble'], coll=coll)
    nature.planar_probe(sh.sc, coll, (0, -1, 0.015), (18, 12))
    for (x, y) in ((-8, -6), (7, -5), (2, 6), (-4, 7)):
        nature.bush(coll, sh.rng, x, y, 0.0, r=0.8, leaf='b', n=3)
    # light shafts from the broken ceiling
    shaft_m = bpy.data.materials.get('shaft')
    if shaft_m is None:
        shaft_m = bpy.data.materials.new('shaft'); shaft_m.use_nodes = True
        M.NT(shaft_m).principled(Base_Color=(1.0, 0.9, 0.75, 1), Roughness=1.0, Alpha=0.045, Emission_Color=(1.0, 0.9, 0.75, 1), Emission_Strength=0.1)
        shaft_m.blend_method = 'BLEND'
    for (x, y) in ((-4, -2), (3, 1), (6, -4)):
        s = geom.box('shaft', (0.7, 0.7, 6.5), (x, y, 3.0), rot=(0.3, 0.2, 0), mat=shaft_m, coll=sh.fxc, pivot='center'); s.visible_shadow = False
    # skyline in fog outside
    rng = sh.rng
    city.tower_field(coll, sh.mt, rng, 90, 30, 260, 0, -30, 40, 160, mat=sh.mt['facade_dark'], tiers=False, crown=False)
    return None


def build_S11b(sh):
    lobby(sh)
    d1 = quad.Quad(sh.ch, 'deer1', 'deer', dict(body=0x7A5A3A, antlers=False))
    d2 = quad.Quad(sh.ch, 'deer2', 'deer', dict(body=0x6A4A2A, antlers=True))
    for f in range(1, sh.nf + 1, 2):
        t = sh.seconds(f)
        up = anim.ramp(f, 70, 110)
        d1.pose((-2.0, 0.5, 0), 2.4, dict(head=(0, 0.3, -0.8 + 0.9 * up), neck=(0, 0.25, -0.7 + 0.9 * up), tail_lift=0.3 * math.sin(t * 2.0)))
        d1.rig.key(f)
        d2.pose((3.2, 3.0, 0), 2.9, dict(head=(0, 0.3, -0.8 + 0.02 * math.sin(t * 0.7)), neck=(0, 0.25, -0.7), tail_lift=0.2 * math.sin(t * 1.7 + 1)))
        d2.rig.key(f)
    fx.drift(sh.fxc, sh.mt, 'dust', 60, (-10, -8, 0.3, 10, 8, 4.5), size=(0.01, 0.025), speed=0.65, direction='fall', lifetime=6.0, wind=(0.04, 0.015), fade_seconds=0.65, seed=12, mat=M.flat('dust_m', 0xFFFFF0, 0.9), sway=0.12)
    _fog_look(sh, exposure=-0.1, fog_amount=0.14, mist=(8, 300))
    look.foggy(sh.sc, sh.lights, sun_dir=(0.35, 0.75, -0.5), color=(1.0, 0.85, 0.7), power=5.5, strength=0.5)
    cam = sh.cam(lens=40)
    C.move(cam, [((-8.5, -10.5, 1.2), (0.5, 1.0, 1.4)), ((-7.0, -9.0, 1.15), (0.5, 1.5, 1.4))], 1, sh.nf, ease=anim.smoother, shake=0.006, freq=0.5, seed=71)
    return sh


def build_S11c(sh):
    coll = sh.coll
    fill = bc.sun_light('fill', sh.lights, (0.3, -0.75, -0.6), (0.9, 0.95, 1.0), 2.6, 6.0)
    fill.data.use_shadow = True
    floor = M.organic('carpet', 0x2A3A3A, 0x3A4A4A, scale=2.0, rough=0.95)
    geom.box('floor', (16, 12, 0.4), (0, 0, -0.4), mat=floor, coll=coll)
    geom.box('ceil', (16, 12, 0.4), (0, 0, 3.4), mat=sh.mt['concrete'], coll=coll)
    for k in range(6):
        x, y = -5 + (k % 3) * 4.5, -2 + (k // 3) * 4.0
        geom.box('desk', (1.6, 0.8, 0.75), (x, y, 0), rot=(0, 0, sh.rng.uniform(-0.3, 0.3)), mat=sh.mt['wood'], coll=coll, bevel=0.02)
        geom.box('screen', (0.6, 0.05, 0.4), (x, y + 0.2, 0.98), rot=(0, 0, sh.rng.uniform(-0.3, 0.3)), mat=sh.mt['facade_dark'], coll=coll, pivot='center')
        geom.box('chair', (0.5, 0.5, 0.5), (x - 0.9, y - 0.6, 0), rot=(0, 0, sh.rng.uniform(0, 3)), mat=sh.mt['tarp'], coll=coll)
    for s in (-1, 1):
        geom.box('wall', (0.3, 12, 3.6), (s * 8.1, 0, 0), mat=sh.mt['concrete'], coll=coll)
        geom.box('wall', (16, 0.3, 3.6), (0, s * 6.1, 0), mat=sh.mt['concrete'], coll=coll)
    for k in range(7):
        x = -7 + k * 2.3
        geom.box('mullion', (0.15, 0.2, 3.0), (x, -6.05, 1.5), mat=sh.mt['metal'], coll=coll)
    geom.box('sill', (16, 0.3, 0.6), (0, -6.05, 0.3), mat=sh.mt['concrete'], coll=coll)
    rng = sh.rng
    for k in range(8):
        x0 = rng.uniform(-7, 7)
        pts = [(x0, -6.0, 3.2), (x0 + rng.uniform(-1, 1), -5.6, 2.2), (x0 + rng.uniform(-2, 2), -5.2, 1.2), (x0 + rng.uniform(-3, 3), -4.8, 0.1)]
        geom.bezier_tube('vine', pts, 0.03, M.flat('vine', 0x2A4A2A, 0.9), coll)
        for j in range(3):
            nature.bush(coll, rng, pts[j + 1][0], pts[j + 1][1], pts[j + 1][2], r=0.3, leaf='a', n=2)
    for k in range(10):
        nature.bush(coll, rng, rng.uniform(-7, 7), rng.uniform(-5.5, 5), 0.0, r=0.5, leaf='b', n=2)
    city.tower_field(coll, sh.mt, rng, 70, 30, 220, 0, -40, 40, 150, mat=sh.mt['facade_dark'], tiers=False, crown=False)
    foxes = [quad.Quad(sh.ch, f'fox{i}', 'fox', dict(body=0xC2551F, belly=0xE8DCC8)) for i in range(2)] + [quad.Quad(sh.ch, f'kit{i}', 'puppy', dict(body=0xD0703A, belly=0xF0E8D8)) for i in range(2)]
    for f in range(1, sh.nf + 1, 2):
        t = sh.seconds(f)
        foxes[0].pose((1.0, 1.0, 0), 2.6, dict(head=(0.1 * math.sin(t * 0.8), 0.7, -0.1), neck=(0, 0.6, 0.6), wag=0.3, wag_t=t))
        foxes[0].rig.key(f)
        foxes[1].pose((2.6, 2.2, 0), 2.1, dict(body=(0, 0, -0.2), neck=(0, 0.2, 0.6), head=(0, 0.9, -0.3), paws={'bL': (-0.06, -0.08, 0.02), 'bR': (0.06, -0.08, 0.02), 'fL': (-0.06, 0.14, 0.02), 'fR': (0.06, 0.14, 0.02)}, wag=0.2, wag_t=t))
        foxes[1].rig.key(f)
        for i, (x, y, ph) in enumerate(((0.3, 2.2, 0.0), (1.8, 0.2, 1.5))):
            foxes[2 + i].pose((x, y, 0), 2.3 + 0.5 * math.sin(t * 0.9 + ph), dict(head=(0, 0.7, 0.1 * math.sin(t * 1.1 + ph)), wag=0.9, wag_t=t + ph, neck=(0, 0.5, 0.7)))
            foxes[2 + i].rig.key(f)
    _fog_look(sh, exposure=0.2, fog_amount=0.14, mist=(6, 200))
    cam = sh.cam(lens=45, fstop=2.8)
    C.move(cam, [((-4.2, -8.4, 1.15), (1.2, 1.0, 0.5)), ((-2.0, -6.6, 1.0), (1.9, 1.6, 0.55))], 1, sh.nf, ease=anim.smoother, shake=0.004, freq=0.5, seed=72)
    return sh


def build_S11d(sh):
    coll = sh.coll
    geom.box('ground', (40, 40, 0.4), (0, 0, -0.4), mat=sh.mt['asphalt'], coll=coll)
    bus = geom.box('bus', (2.5, 11.0, 3.0), (0, 0, 0.6), rot=(0.12, 0.04, 0.4), mat=sh.mt['tarp'], coll=coll, pivot='center', bevel=0.1)
    geom.box('buswin', (2.56, 10.0, 1.0), (0, 0, 0.6), rot=(0.12, 0.04, 0.4), mat=sh.mt['facade_dark'], coll=coll, pivot='center')
    for s in (-1, 1):
        for k in range(2):
            geom.cyl('wheel', 0.5, 0.3, 10, loc=(s * 1.3 * math.cos(0.4) - (s * 3.5) * math.sin(0.4), s * 1.3 * math.sin(0.4) + (s * 3.5) * math.cos(0.4), 0.5), rot=(D2R * 90, 0, 0.4), mat=M.flat('tyre', 0x101010, 0.9), coll=coll, pivot='center')
    nature.tree(coll, sh.rng, 0.4, 0.5, 0.0, height=9.0, spread=4.5, kind='round', leaf='a', trunk_r=0.3, detail=1)
    for k in range(10):
        nature.bush(coll, sh.rng, sh.rng.uniform(-5, 5), sh.rng.uniform(-6, 6), 0.0, r=0.7, leaf='b', n=2)
    for k in range(6):
        x0 = sh.rng.uniform(-1.2, 1.2)
        geom.bezier_tube('vine', [(x0, 5.5, 2.5), (x0 + 0.4, 5.8, 1.5), (x0 - 0.3, 6.0, 0.1)], 0.03, M.flat('vine', 0x2A4A2A, 0.9), coll)
    city.tower_field(coll, sh.mt, sh.rng, 80, 30, 200, 0, -60, 40, 140, mat=sh.mt['facade_dark'], tiers=False, crown=False)
    _fog_look(sh, exposure=0.15, fog_amount=0.18, mist=(6, 220))
    cam = sh.cam(lens=32)
    C.move(cam, [((-9.0, -13.0, 3.2), (0.3, 0.5, 4.2)), ((-7.5, -11.0, 3.0), (0.4, 0.5, 4.6))], 1, sh.nf, ease=anim.smoother, shake=0.004, freq=0.5, seed=73)
    return sh


def build_S12(sh):
    sc = sh.sc
    A = SR.roof(sc, sh.coll, sh.lights, sh.rng, sh.mt, state='ruin', seed=21)
    mira = heroes.mira(sh.ch, 'adult')
    pico = heroes.pico(sh.ch, old=True)
    tin = SR.props(sh.ch, sh.mt, 'tin')
    cr = A['crates'][0]
    nf = sh.nf
    kp = (cr[0] + 0.65, cr[1] - 0.55, 0.0)
    kyaw = 0.86

    # One physical seed is visible on the soil, then disappears beneath the hand
    # during one authored press. It is never driven by a looping modulo phase.
    seed = geom.sphere(
        'seed_s12', 0.012, 8, 6,
        (kp[0] + 0.18, kp[1] - 0.12, 0.025),
        scale=(1.5, 0.8, 0.55),
        mat=M.flat('seed_s12_m', 0x5A3A1A, 0.95), coll=sh.coll
    )

    for f in range(1, nf + 1):
        t = sh.seconds(f)
        reach = anim.ramp(f, 44, 78)
        press = anim.ramp(f, 78, 94)
        recover = anim.ramp(f, 104, 140)
        a = anim.kneel(t, mira.H)
        a['head'] = (0.32 + 0.16 * reach * (1.0 - recover), 0.1, 0.0)
        a['lean'] = 0.16 + 0.18 * reach - 0.12 * recover
        a['hands'] = {
            'L': (-0.12, 0.18, 0.62),
            'R': (
                0.10,
                0.32 + 0.30 * reach - 0.22 * recover,
                0.53 - 0.29 * press + 0.26 * recover,
            ),
        }
        mira.pose((kp[0], kp[1], 0), kyaw, a)
        mira.rig.key(f)
        pico.pose(
            (cr[0] + 1.9, cr[1] - 1.3, 0), 2.5,
            dict(head=(0, 0.6, -0.15), neck=(0, 0.5, 0.7),
                 wag=0.12, wag_t=t)
        )
        pico.rig.key(f)

    # Open the tin once, hold it open through the seed action, then leave it open.
    tt = (mira.rig.arm.matrix_world @ mira.rig.rest['hand.L'] @ Matrix.Translation((0, mira.rig.len['hand.L'] * 0.6, 0))).translation
    tin.location = tt + Vector((0, 0, -0.02))
    mira.rig.attach(tin, 'hand.L')
    lid = next((o for o in tin.children if o.name.startswith('tin_lid')), None)
    if lid is not None:
        closed = lid.location.copy()
        opened = closed + Vector((0, 0.09, 0.025))
        for frame, loc in ((1, closed), (42, closed), (62, opened), (nf, opened)):
            lid.location = loc
            lid.keyframe_insert(data_path='location', frame=frame)
    for frame, scale in ((1, (1, 1, 1)), (78, (1, 1, 1)), (94, (0.01, 0.01, 0.01)), (nf, (0.01, 0.01, 0.01))):
        seed.scale = scale
        seed.keyframe_insert(data_path='scale', frame=frame)

    rain = fx.rain(sh.fxc, (-14, -10, 0, 14, 10, 14), density=0.06, seed=8, scene=sh.sc)
    em = bpy.data.materials['rain'].node_tree.nodes['Emission'].inputs['Strength']
    for f, v in ((1, 0.0), (200, 0.0), (nf, 0.35)):
        em.default_value = v
        em.keyframe_insert('default_value', frame=f)
    _fog_look(sh, exposure=0.1, fog_amount=0.35, mist=(10, 380))
    cam = sh.cam(lens=45, fstop=2.8)
    C.move(cam, [((cr[0] + 2.6, cr[1] - 2.3, 1.05), (cr[0] + 0.2, cr[1] - 0.15, 0.65)), ((cr[0] + 2.0, cr[1] - 1.8, 0.95), (cr[0] + 0.25, cr[1] - 0.1, 0.6))], 1, nf, ease=anim.smoother, shake=0.006, freq=0.5, seed=81)
    return sh


def build_S13(sh):
    sc = sh.sc
    A = SR.roof(sc, sh.coll, sh.lights, sh.rng, sh.mt, state='ruin', seed=21, lush=1.0)
    rng = sh.rng
    nf = sh.nf
    growth = []
    for k in range(26):
        x, y = rng.uniform(-11, 1), rng.uniform(-1, 7)
        growth.append(geom.sphere('bush', 1, 7, 5, (x, y, 0.25), scale=(0.01, 0.01, 0.01), mat=nature.leaf_mat(rng.choice(['a', 'b', 'd'])), coll=sh.coll))
    for k in range(8):
        x, y = rng.uniform(-10, 0), rng.uniform(0, 6)
        growth.append(geom.cyl('stem', 0.01, 0.01, 4, r_top=0.005, loc=(x, y, 0.45), mat=M.flat('stem', 0x2a5a20, 0.7), coll=sh.coll))
    snow = geom.box('snow', (26, 20, 0.06), (0, 0, 0.0), mat=M.flat('snow', 0xE8EEF2, 0.6), coll=sh.coll)
    snow.scale = (1, 1, 0.01)
    for f, s in ((1, 0.01), (70, 0.01), (90, 1.0), (150, 1.0), (165, 0.01)):
        snow.scale = (1, 1, s); snow.keyframe_insert('scale', frame=f)
    for i, o in enumerate(growth):
        f0 = 20 + int(i * 3.4) + rng.randint(0, 20)
        s = rng.uniform(0.3, 0.9)
        for f, sv in ((1, 0.01), (f0, 0.01), (f0 + 60, s)):
            o.scale = (sv, sv, sv * (0.8 if o.name.startswith('bush') else 3.0)); o.keyframe_insert('scale', frame=f)
    # light over the year: dawn -> noon -> dusk
    sun = bc.sun_light('sun', sh.lights, (0.3, 0.6, -0.4), (1.0, 0.8, 0.6), 1.5, 3.0)
    sun.data.use_shadow = True
    for f, c, e in ((1, (1.0, 0.8, 0.6), 1.5), (80, (0.8, 0.86, 1.0), 0.9), (150, (1.0, 0.95, 0.85), 2.5), (nf, (1.0, 0.6, 0.35), 1.4)):
        sun.data.color = c; sun.data.energy = e; sun.data.keyframe_insert('color', frame=f); sun.data.keyframe_insert('energy', frame=f)
    bc.world_sky(zenith=(0.3, 0.4, 0.6), horizon=(0.9, 0.75, 0.6), ground=(0.2, 0.2, 0.2), strength=0.8)
    w = sc.world.node_tree
    for node in w.nodes:
        if node.bl_idname == 'ShaderNodeValToRGB':
            for f, col in ((1, (0.62, 0.6, 0.6)), (90, (0.8, 0.84, 0.9)), (150, (1.0, 0.9, 0.75)), (nf, (0.9, 0.45, 0.3))):
                node.color_ramp.elements[1].color = (*col, 1); node.color_ramp.elements[1].keyframe_insert('color', frame=f)
    sh.look(res=(1280, 536), spp=4, glare=(1.0, 7, 0.2), fog=((0.6, 0.58, 0.56), 0.25), mist=(10, 500), exposure=0.1)
    cam = sh.cam(lens=30)
    C.move(cam, [((6.0, -10.5, 2.4), (-4.0, 1.5, 0.9)), ((5.6, -9.6, 2.3), (-4.2, 1.5, 0.9))], 1, nf, ease=anim.smoother, shake=0.0, seed=91)
    return sh


from mathutils import Matrix
BUILDERS = {'S10': build_S10, 'S11a': build_S11a, 'S11b': build_S11b, 'S11c': build_S11c, 'S11d': build_S11d, 'S12': build_S12, 'S13': build_S13}
