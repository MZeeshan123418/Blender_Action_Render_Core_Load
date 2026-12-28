"""Rig test: humans in idle/walk poses; numeric verification + low-res stills from two angles."""
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from cityfilm import bcommon as bc, geom, materials as M, human as Hm, anim
os.makedirs('/tmp/probe', exist_ok=True)
t0 = time.time()
sc = bc.empty_scene('RigTest')
c = bc.get_coll('SET'); cc = bc.get_coll('CH')
geom.box('ground', (40, 40, 0.2), (0, 0, -0.2), mat=M.flat('g', 0x4a4e52, 0.7), coll=c)
chars = []
w1 = Hm.Human(cc, 'walker', 1.65, cloth=0xb9a23a, pants=0x2b2f3a, style='bob', hero=True, coat=True)
act = anim.gait(0.12, 1.1, 1.3, 1.65); w1.pose((0, 0, 0), 0.0, act)
w2 = Hm.Human(cc, 'child', 1.40, age='child', cloth=0xe8c21f, pants=0x30323a, style='short', skin=0xf0c4a4, hero=True)
act2 = anim.gait(0.6, 1.1, 1.3, 1.40); w2.pose((0, -1.4, 0), math.pi, act2)
w3 = Hm.Human(cc, 'nana', 1.50, width=1.05, cloth=0x7a4a5a, pants=0x3a3030, style='bun', hair=0xcfcfcf, skin=0xe9c2a8, seed=3)
w3.pose((1.4, 0.3, 0), 0.6, anim.idle(0.0, 1.50, 3))
w4 = Hm.Human(cc, 'runner', 1.78, width=1.1, cloth=0x2a5a4a, pants=0x222, style='short', skin=0xb07a55)
w4.pose((-1.5, 1.0, 0), 2.6, anim.gait(0.3, 0.66, 3.2, 1.78, run=True, duty=0.38))
for w in (w1, w2, w3, w4):
    ok, worst = w.rig.verify()
    print('VERIFY', w.name, ok, round(worst, 6))
print('BUILD', round(time.time() - t0, 2), 's')
bc.sun_light('sun', c, (0.5, 0.3, -1.0), (1, 0.96, 0.9), 4.0, 3.0)
bc.world_sky(zenith=(0.25, 0.4, 0.7), horizon=(0.7, 0.75, 0.8), ground=(0.3, 0.3, 0.3), strength=0.8)
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 40
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
bc.set_eevee(sc, res=(960, 540), samples=4)
for tag, loc, tgt in (('a', (-2.2, -6.5, 2.2), (0, 0, 0.9)), ('b', (6.5, 1.0, 1.6), (0, 0, 0.9))):
    cam.location = loc; bc.look_at(cam, tgt)
    sc.render.filepath = f'/tmp/probe/rig_{tag}.png'
    bpy.ops.render.render(write_still=True)
print('DONE', round(time.time() - t0, 1), 's')
