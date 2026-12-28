"""Look-dev: rooftop garden alive (night) with Mira (child, crouching by crates) and Nana (standing)."""
import bpy, sys, os, math, time, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from cityfilm import bcommon as bc, geom, materials as M, city, look, sets_roof as SR, heroes, anim, fx, camera as C
from cityfilm.rig import UP, fwd, rgt
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
state = argv[0] if argv else 'alive'
res = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else 1280
t0 = time.time()
sc = bc.empty_scene('Look')
coll = bc.get_coll('SET'); lights = bc.get_coll('LIGHTS'); ch = bc.get_coll('CH')
rng = random.Random(21)
mt = city.mats()
A = SR.roof(sc, coll, lights, rng, mt, state=state, seed=21)
print('SET', round(time.time() - t0, 1), 'objs', len(bpy.data.objects))
mira = heroes.mira(ch, 'child'); nana = heroes.nana(ch); pico = heroes.pico(ch)
if state == 'alive':
    cr = A['crates'][7]
    act = anim.crouch(0.0, mira.H, depth=0.9)
    act['hands'] = {'L': (0.1, 0.32, 0.75), 'R': (-0.05, 0.34, 0.70)}
    act['head'] = (0.5, 0, 0)
    mira.pose((cr[0] + 0.55, cr[1] - 0.6, 0), 0.0, act)
    nana.pose((6.0, 6.0, 0), 2.6, anim.idle(0, nana.H, 3) | dict(hands={'L': (0.25, 0.45, 1.35), 'R': (0.05, 0.5, 1.3)}, head=(0.3, 0, 0)))
    pico.pose((cr[0] + 1.6, cr[1] - 1.3, 0), 2.4, dict(head=(0, 0.3, -0.2), neck=(0, 0.3, 0.3), wag=0.6, wag_t=0.1, tail_lift=0.3))
    look.night(sc, lights, key_power=0.8, accents=[((-14, -8, 10), (1.0, 0.25, 0.6), 1400, 10), ((14, 6, 8), (0.2, 0.8, 1.0), 1100, 9)])
    look.finish(sc, res=(res, res * 536 // 1280), spp=4, glare=(0.8, 7, 0.3), fog=((0.03, 0.035, 0.06), 0.45), mist=(10, 420), exposure=0.0)
    cam = C.make(sc, coll, lens=32)
    C.look(cam, (2.5, -9.5, 1.9), (-5.0, 1.5, 1.2))
elif state == 'burnt':
    for i, (x, y, z) in enumerate(((4, 0, 1), (-2, 3, 1.5), (-7, 1, 2))):
        fx.fireball.__self__ if False else None
    mt2 = mt
    from cityfilm import fx as F
    for i, (x, y) in enumerate(((4.0, 0.5), (-2.5, 2.5), (-7.5, 1.2), (-9.5, 3.3), (1.0, 5.5))):
        geom.sphere('fire', 0.6, 8, 6, (x, y, 0.9), mat=M.emissive('fire_e', 0xff7a20, 6), coll=coll, scale=(1, 1, 1.4))
        L = bc.point_light('fire_l', lights, (x, y, 1.6), (1.0, 0.5, 0.15), 900, 0.5); L.data.use_shadow = False
    F.drift(coll, mt, 'ember', 60, (-12, -4, 0.3, 4, 8, 1.0), size=(0.01, 0.03), speed=0.006, seed=9, mat=M.emissive('ember_m', 0xff8030, 4), sway=0.2)
    look.night(sc, lights, key_power=0.3, accents=[])
    look.finish(sc, res=(res, res * 536 // 1280), spp=4, glare=(0.7, 7, 0.3), fog=((0.08, 0.03, 0.02), 0.4), mist=(10, 300), exposure=0.2)
    cam = C.make(sc, coll, lens=30)
    C.look(cam, (3.0, -8.5, 2.0), (-5.0, 1.5, 1.0))
else:
    mira = heroes.mira(ch, 'teen')
    mira.pose((-4.2 + 0.6, 1.9 - 0.7, 0), 0.2, anim.crouch(0, mira.H, depth=0.8) | dict(hands={'L': (0.05, 0.3, 0.55), 'R': (-0.08, 0.32, 0.5)}, head=(0.55, 0, 0)))
    pico = heroes.pico(ch, old=True)
    pico.pose((-1.8, 1.4, 0), 2.2, dict(head=(0, 0.3, -0.2), neck=(0, 0.3, 0.2), tail_lift=0.1))
    if state == 'ruin':
        look.foggy(sc, lights, sun_dir=(0.3, 0.7, -0.35), color=(1.0, 0.85, 0.7), power=1.4)
        F.drift(coll, mt, 'ash', 80, (-12, -6, 0.5, 12, 10, 5.0), size=(0.012, 0.03), speed=0.003, seed=10, mat=M.flat('ash_m', 0xDDDDDD, 0.9), sway=0.25)
        look.finish(sc, res=(res, res * 536 // 1280), spp=4, glare=(1.0, 7, 0.2), fog=((0.6, 0.58, 0.55), 0.45), mist=(10, 420), exposure=0.0)
    else:
        look.day(sc, lights, sun_dir=(0.4, 0.5, -0.3), sun_color=(1.0, 0.68, 0.42), power=2.5, zenith=(0.18, 0.28, 0.6), horizon=(1.0, 0.55, 0.35), strength=0.8)
        look.finish(sc, res=(res, res * 536 // 1280), spp=4, glare=(1.0, 7, 0.2), fog=((0.5, 0.28, 0.2), 0.3), mist=(10, 420), exposure=0.0)
    cam = C.make(sc, coll, lens=32)
    C.look(cam, (2.5, -9.5, 2.1), (-5.0, 1.5, 1.2))
sc.frame_set(1)
sc.render.filepath = f'/tmp/probe/roof_{state}_{res}.png'
t1 = time.time(); bpy.ops.render.render(write_still=True); print(f'RENDER {time.time() - t1:.1f}s total {time.time() - t0:.1f}')
