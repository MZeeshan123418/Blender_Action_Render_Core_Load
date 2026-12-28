"""Look-dev: night market alley, S02a framing. Usage: ... -- [probe] [res] [spp]"""
import bpy, sys, os, math, time, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from cityfilm import bcommon as bc, geom, materials as M, city, look, sets_street, nature, vehicles as V, fx, camera as C, anim
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
use_probe = argv[0] == 'p'
res = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else 1280
spp = int(argv[2]) if len(argv) > 2 and argv[2].isdigit() else 4
t0 = time.time()
sc = bc.empty_scene('Look')
coll = bc.get_coll('SET'); lights = bc.get_coll('LIGHTS')
rng = random.Random(11)
mt = city.mats()
A = sets_street.street(sc, coll, lights, rng, mt, 'night', length=160, density=1.0)
print('SET built', round(time.time() - t0, 1), 'objs', len(bpy.data.objects))
people = bc.get_coll('PEOPLE')
P = sets_street.people(sc, people, rng, mt, 1, 1, A, n=18)
print('PEOPLE', round(time.time() - t0, 1), 'objs', len(bpy.data.objects))
fx.rain(coll, (-12, A['y0'] - 5, 0, 12, A['y0'] + 60, 26), density=0.12, seed=5)
for i in range(6):
    V.flyer(coll, mt, rng.uniform(-30, 30), rng.uniform(0, 120), rng.uniform(40, 110), yaw=rng.uniform(-0.3, 0.3), trail=True, size=rng.uniform(1.5, 2.5))
look.night(sc, lights, key_power=0.9, accents=[((-9, -52, 12), (1.0, 0.25, 0.6), 2600, 12), ((9, -40, 12), (0.2, 0.8, 1.0), 2000, 10), ((0, -24, 9), (1.0, 0.6, 0.2), 900, 6)])
look.finish(sc, res=(res, res * 536 // 1280), spp=spp, glare=(0.8, 7, 0.3), fog=((0.03, 0.035, 0.06), 0.5), mist=(8, 150), exposure=0.0, look='AgX - Punchy')
if use_probe:
    nature.planar_probe(sc, coll, (0, A['y0'] + 40, 0.01), (16, 120))
cam = C.make(sc, coll, lens=28)
C.look(cam, (-1.4, A['y0'] + 10, 1.7), (1.5, A['y0'] + 48, 7.5))
sc.frame_set(1)
os.makedirs('/tmp/probe', exist_ok=True)
sc.render.filepath = f'/tmp/probe/street_{"p" if use_probe else "n"}_{res}.png'
t1 = time.time(); bpy.ops.render.render(write_still=True); print(f'RENDER {time.time() - t1:.1f}s')
t1 = time.time(); bpy.ops.render.render(write_still=True); print(f'RENDER2 {time.time() - t1:.1f}s total {time.time() - t0:.1f}')
