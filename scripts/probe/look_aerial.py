"""Look-dev: aerial megacity (S01 framing)."""
import bpy, sys, os, math, time, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from cityfilm import bcommon as bc, geom, materials as M, city, look, sets_aerial as SA, vehicles as V, fx, camera as C, anim
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
variant = argv[0] if argv else 'night'
res = int(argv[1]) if len(argv) > 1 else 1280
t0 = time.time()
sc = bc.empty_scene('Look')
coll = bc.get_coll('SET'); lights = bc.get_coll('LIGHTS')
rng = random.Random(5)
mt = city.mats()
A = SA.aerial(sc, coll, lights, rng, mt, variant=variant, n=650, radius=650, traffic=30, seed=3, green=0.7)
print('SET', round(time.time() - t0, 1), 'objs', len(bpy.data.objects))
if variant == 'night':
    SA.moon(coll); SA.holo_whale(coll, -60, 120, 190, 45)
    look.night(sc, lights, key_power=1.0, accents=[])
    look.finish(sc, res=(res, res * 536 // 1280), spp=4, glare=(0.8, 7, 0.3), fog=((0.04, 0.03, 0.06), 0.35), mist=(150, 1400), exposure=0.1)
    cam = C.make(sc, coll, lens=32)
    C.look(cam, (90, -560, 320), (-10, 80, 120))
else:
    look.day(sc, lights, sun_dir=(0.3, 0.6, -0.35), sun_color=(1.0, 0.72, 0.45), power=3.0, zenith=(0.2, 0.3, 0.6), horizon=(1.0, 0.55, 0.35), strength=0.7)
    look.finish(sc, res=(res, res * 536 // 1280), spp=4, glare=(1.0, 7, 0.2), fog=((0.45, 0.25, 0.2), 0.25), mist=(150, 1400), exposure=0.0)
    cam = C.make(sc, coll, lens=35)
    C.look(cam, (70, -520, 260), (0, 60, 140))
sc.frame_set(1)
sc.render.filepath = f'/tmp/probe/aerial_{variant}_{res}.png'
t1 = time.time(); bpy.ops.render.render(write_still=True); print(f'RENDER {time.time() - t1:.1f}s')
t1 = time.time(); bpy.ops.render.render(write_still=True); print(f'RENDER2 {time.time() - t1:.1f}s total {time.time() - t0:.1f}')
