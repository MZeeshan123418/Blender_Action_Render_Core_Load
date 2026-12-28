"""Quadruped test: dog walk phases, old dog idle wag, deer grazing, mech stance."""
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from cityfilm import bcommon as bc, geom, materials as M, quad, anim
os.makedirs('/tmp/probe', exist_ok=True)
t0 = time.time()
sc = bc.empty_scene('QuadTest')
c = bc.get_coll('SET'); cc = bc.get_coll('CH')
geom.box('ground', (60, 60, 0.2), (0, 0, -0.2), mat=M.flat('g', 0x4a4e52, 0.7), coll=c)


def quad_gait(t, period, speed, s, duty=0.68, lift=0.03, trot=False, run=False):
    u = (t / period) % 1.0
    s_len = speed * duty * period
    ph = ({'bL': 0.0, 'fR': 0.0, 'fL': 0.5, 'bR': 0.5} if trot else {'bL': 0.0, 'fL': 0.25, 'bR': 0.5, 'fR': 0.75})
    paws = {}
    for lg, p0 in ph.items():
        tau = (u + p0) % 1.0
        y0 = -0.17 * s if lg[0] == 'b' else 0.17 * s
        if tau < duty:
            st = tau / duty
            y = s_len * (0.5 - st); z = 0.04 * s
        else:
            sw = (tau - duty) / (1 - duty)
            y = -s_len * 0.5 + anim.smooth(sw) * s_len
            z = 0.04 * s + lift * s * math.sin(math.pi * sw)
        paws[lg] = ((-1 if lg[1] == 'L' else 1) * 0.075 * s, y0 + y, z)
    return dict(paws=paws, body=(0, 0, 0.004 * s * math.cos(TAU * 2 * u)), pitch=0.0)


TAU = math.tau
dog = quad.Quad(cc, 'pico', 'dog', dict(body=0x8A4B2A), seed=1)
dog.pose((0, 0, 0), 0.0, quad_gait(0.05, 0.9, 0.9, 1.0) | dict(wag=0.5, wag_t=0.2))
old = quad.Quad(cc, 'pico_old', 'dog', dict(body=0x8A5230), old=True)
old.pose((0.9, 0.4, 0), 2.0, dict(head=(0, 0.3, -0.9), neck=(0, 0.2, -0.6)))
deer = quad.Quad(cc, 'deer', 'deer', dict(body=0x7A5A3A, antlers=True))
deer.pose((3.2, 0.5, 0), 3.4, dict(head=(0, 0.2, -0.8), neck=(0, 0.25, -0.75), tail_lift=0.4))
mech = quad.Quad(cc, 'mech', 'mech', mech=True)
mech.pose((0, 300, 0), math.pi, quad_gait(0.05, 4.0, 3.0, 42.0, duty=0.75, lift=0.05) | dict(neck=(0, 0.2, 0.0), head=(0, 1, 0)))
for q in (dog, old, deer, mech):
    ok, worst = q.rig.verify()
    print('VERIFY', q.name, ok, round(worst, 5))
print('BUILD', round(time.time() - t0, 2), 's')
bc.sun_light('sun', c, (0.5, 0.3, -1.0), (1, 0.96, 0.9), 4.0, 3.0)
bc.world_sky(zenith=(0.25, 0.4, 0.7), horizon=(0.7, 0.75, 0.8), ground=(0.3, 0.3, 0.3), strength=0.8)
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 40
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
bc.set_eevee(sc, res=(960, 540), samples=4)
for tag, loc, tgt, lens in (('a', (-2.5, -3.5, 1.0), (1.2, 0, 0.5), 40), ('b', (50, 212, 28), (0, 300, 16), 35)):
    cam_d.lens = lens; cam.location = loc; bc.look_at(cam, tgt)
    sc.render.filepath = f'/tmp/probe/quad_{tag}.png'
    bpy.ops.render.render(write_still=True)
print('DONE', round(time.time() - t0, 1), 's')
