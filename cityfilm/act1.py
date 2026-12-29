"""act1 — S01 aerial dive, S02a market track, S02b noodle stall."""
import bpy, math
from mathutils import Vector
from . import bcommon as bc, geom, city, look, sets_aerial as SA, sets_street as SS, sets_roof as SR, heroes, anim, fx, vehicles as V, nature, camera as C
from .shot import Shot, bake_walk, bake_still, to_local, prop_attached, backpack
from . import crowd
D2R = math.pi / 180


def build_S01(sh):
    sc = sh.sc
    SA.aerial(sc, sh.coll, sh.lights, sh.rng, sh.mt, variant='night', n=650, radius=650, traffic=30, seed=3)
    SA.moon(sh.coll, (-420, 1500, 760), 70)
    SA.holo_whale(sh.coll, -80, 140, 190, 46)
    SA.cloud_deck(sh.coll, 470, color=(0.5, 0.52, 0.6), alpha=0.9, scale=0.0004)
    sh.look(res=(1280, 536), spp=4, glare=(0.8, 7, 0.3), fog=((0.04, 0.03, 0.06), 0.35), mist=(150, 1400), exposure=0.1)
    look.night(sh.sc, sh.lights, key_power=1.0)
    cam = sh.cam(lens=28)
    C.move(cam, [((70, -780, 440), (0, 100, 140)), ((62, -600, 360), (10, 90, 150)), ((45, -430, 280), (20, 60, 160)), ((30, -300, 240), (30, 40, 170))],
            1, sh.nf, ease=anim.ease_out, shake=0.35, freq=0.5, lens_keys=[28, 30, 34, 36])
    return sh


def _street_base(sh, variant='night', people=True, n=22, umb=0.35, run=False, probe=True, seed=11):
    sc = sh.sc
    rng = random.Random(seed) if False else sh.rng
    A = SS.street(sc, sh.coll, sh.lights, rng, sh.mt, variant, length=160, density=1.0)
    if probe:
        nature.planar_probe(sc, sh.coll, (0, A['y0'] + 40, 0.01), (16, 120))
    P = {}
    if people:
        P = SS.people(sc, sh.crowdc, rng, sh.mt, 1, sh.nf, A, n=n, umbrella_p=umb, run=run)
    fx.rain(sh.fxc, (-12, A['y0'] - 5, 0, 12, A['y0'] + 70, 26), density=0.045, seed=5, scene=sh.sc)
    for i in range(6):
        V.flyer(sh.coll, sh.mt, sh.rng.uniform(-30, 30), sh.rng.uniform(-60, 80), sh.rng.uniform(40, 110), yaw=sh.rng.uniform(-0.3, 0.3), trail=True, size=sh.rng.uniform(1.5, 2.5))
    look.night(sc, sh.lights, key_power=0.9, accents=[((-9, -52, 12), (1.0, 0.25, 0.6), 900, 12), ((9, -40, 12), (0.2, 0.8, 1.0), 700, 10), ((0, -24, 9), (1.0, 0.6, 0.2), 400, 6)])
    return A, P


import random


def build_S02a(sh):
    sc = sh.sc
    A, P = _street_base(sh, 'night', people=True, n=22)
    sh.look(res=(1280, 536), spp=4, glare=(0.8, 7, 0.3), fog=((0.03, 0.035, 0.06), 0.5), mist=(8, 150), exposure=-0.1)
    # Mira runs home along the alley toward the camera, watering can in hand, backpack on
    mira = heroes.mira(sh.ch, 'child')
    backpack(sh, mira)
    can = prop_attached(sh, 'can', mira, 'hand.L')
    path = anim.Path([(3.4, -24, 0), (2.9, -36, 0), (2.3, -48, 0), (2.0, -62, 0)])
    def mod(f, act, p, yaw):
        act['hands'] = dict(act['hands'])
        act['hands']['L'] = (0.16, 0.14 + 0.08 * math.sin(f * 0.5), 0.55)      # carrying the can low
        act['hands']['R'] = (-0.14, -0.1, 0.62)
        act['hand_dir'] = {'L': (0, 0.1, -1)}
        act['head'] = (0.08, 0, 0)
        return act
    bake_walk(mira, 1, sh.nf, path, 2.7, start=0.0, run=True, act_mod=mod, key_every=1)
    cam = sh.cam(lens=28)
    C.move(cam, [((-1.8, -60, 1.55), (2.0, -34, 1.9)), ((-1.2, -52, 1.6), (2.2, -30, 1.7)), ((-0.4, -44, 1.65), (2.2, -26, 1.6))],
            1, sh.nf, ease=anim.smoother, shake=0.03, freq=0.8, seed=3)
    return sh


def build_S02b(sh):
    sc = sh.sc
    A, P = _street_base(sh, 'night', people=True, n=14)
    rng = sh.rng
    stalls = A['stalls']
    sx, sy, side = stalls[1]
    # noodle stall: pots with steam, bowls; cook behind, two customers in front; GREEN+ billboard above
    for k in range(3):
        geom.cyl('pot', 0.22, 0.26, 12, loc=(sx - 0.5 + k * 0.5, sy + 0.1, 0.95), mat=sh.mt['metal_lt'], coll=sh.coll)
        fx.steam(sh.fxc, sx - 0.5 + k * 0.5, sy + 0.1, 1.22, n=4, h=1.6, r0=0.14, speed=0.32, seed=k, alpha=0.16)
    for k in range(4):
        geom.cyl('bowl', 0.07, 0.05, 10, loc=(sx - 0.8 + k * 0.5, sy - 0.25, 0.95), mat=city.mats()['metal_lt'], coll=sh.coll)
    city.billboard(sh.coll, sh.mt, 'green_ad', side * (6.3), sy + 7.0, 21.0, 13.0, 7.0, facing=-side, screen=sh.mt['screen_b'], text='GREEN+', cjk=False, color=sh.mt['neon_lime'])
    cook = crowd.stander(sh.ch, rng, 1, sh.nf, sx - side * 0.95, sy + 0.1, D2R * 90 * side + math.pi, H=1.72)
    cust1 = crowd.stander(sh.ch, rng, 1, sh.nf, sx - 2.0, sy - 0.6, D2R * 90 * side, H=1.66)
    cust2 = crowd.stander(sh.ch, rng, 1, sh.nf, sx - 2.1, sy + 0.9, D2R * 90 * side + 0.3, H=1.58)
    sh.look(res=(1280, 536), spp=4, glare=(0.8, 7, 0.3), fog=((0.03, 0.035, 0.06), 0.5), mist=(8, 150), exposure=-0.45)
    cam = sh.cam(lens=40, fstop=2.8)
    cp = (sx - side * 4.6, sy - 3.4, 1.05)
    C.move(cam, [(cp, (sx, sy + 0.3, 1.05)), ((sx - side * 3.0, sy - 2.0, 1.35), (sx, sy + 0.2, 1.15)), (cp, (side * 6.2, sy + 7.0, 21.0))],
            1, sh.nf, ease=anim.smoother, shake=0.01, freq=0.6, seed=4, lens_keys=[40, 40, 32])
    return sh


BUILDERS = {'S01': build_S01, 'S02a': build_S02a, 'S02b': build_S02b}
