"""Render-cost probe: representative cyberpunk street in Cycles CPU at several sample counts, then EEVEE (software GL)."""
import bpy, sys, os, time, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cityfilm import bcommon as bc, geom, materials as M

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
mode = argv[0] if argv else 'cycles'
out = argv[1] if len(argv) > 1 else '/tmp/probe'
res = int(argv[2]) if len(argv) > 2 else 1280
samples = int(argv[3]) if len(argv) > 3 else 16
os.makedirs(out, exist_ok=True)
random.seed(7)

t0 = time.time()
sc = bc.empty_scene('Probe')
c = bc.get_coll('SET')
c2 = bc.get_coll('LIGHTS')
facade = M.facade('facade_night', lit=0.5, glow=6.0)
facade2 = M.facade('facade_night_b', cw=2.4, ch=1.2, lit=0.35, glow=4.0, warm=(1.0, 0.85, 0.6), cool=(0.4, 0.9, 1.0))
ground = M.asphalt('asphalt_wet')
geom.box('ground', (400, 400, 0.4), (0, 0, -0.4), mat=ground, coll=c)
y = -140.0
i = 0
while y < 140:
    for side in (-1, 1):
        w = random.uniform(10, 20); d = random.uniform(10, 18); h = random.uniform(16, 120)
        x = side * (16 + d / 2 + random.uniform(0, 30))
        geom.box(f'b{i}', (d, w, h), (x, y + w / 2, 0), mat=(facade if i % 3 else facade2), coll=c, bevel=0.25)
        if random.random() < 0.5:
            geom.box(f'pod{i}', (d * 0.4, w * 0.5, 4), (x - side * d * 0.55, y + w / 2, h * random.uniform(0.3, 0.9)), mat=facade2, coll=c, bevel=0.1)
        i += 1
    y += random.uniform(14, 22)
# neon signs
neons = [M.emissive('n_pink', 0xff2d95, 12), M.emissive('n_cyan', 0x18e0ff, 12), M.emissive('n_amber', 0xffa828, 10), M.emissive('n_lime', 0x8dff3a, 9)]
for k in range(14):
    side = random.choice([-1, 1])
    yy = random.uniform(-120, 120)
    x = side * random.uniform(9, 14)
    z = random.uniform(3, 25)
    m = neons[k % 4]
    geom.box(f'neon{k}', (0.25, random.uniform(2, 6), random.uniform(0.6, 2.2)), (x, yy, z), mat=m, coll=c, pivot='center')
# street lights
for k in range(-5, 6):
    geom.cyl(f'pole{k}', 0.08, 6, n=8, loc=(6.5, k * 24, 0), mat=M.flat('metal_dark', 0x2a2c30, 0.4, 0.8), coll=c)
    bc.point_light(f'lamp{k}', c2, (5.8, k * 24, 5.8), (1.0, 0.72, 0.42), 900, 0.4)
    geom.sphere(f'bulb{k}', 0.22, 8, 6, (5.8, k * 24, 5.8), mat=M.emissive('lamp_glow', 0xffc27a, 20), coll=c)
bc.area_light('moon', c2, (0, 0, 90), 80, (0.45, 0.55, 1.0), 1800, (0, 0, 0))
bc.area_light('magenta', c2, (-30, -40, 30), 30, (1.0, 0.25, 0.6), 6000, (0, -40, 0))
bc.world_sky(strength=1.0)
# people proxies
skin = M.per_object('people', [0x25303a, 0x5a1f2b, 0x1f3d2a, 0x6b5a3a, 0x3a2a4a, 0x9a9a9a])
for k in range(12):
    x = random.uniform(-8, 8); yy = random.uniform(-60, 20)
    geom.cyl(f'body{k}', 0.22, 1.3, 10, r_top=0.26, loc=(x, yy, 0.85), mat=skin, coll=c)
    geom.sphere(f'head{k}', 0.12, 8, 6, (x, yy, 1.58), mat=M.skin_tone('skin', 0xC89476), coll=c)
    geom.cyl(f'legs{k}', 0.17, 0.85, 8, loc=(x, yy, 0), mat=M.flat('pants', 0x1a1a20, 0.8), coll=c)
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 28
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam)
cam.location = (-3, -70, 1.6)
bc.look_at(cam, (2, 40, 14))
sc.camera = cam
bc.setup_mist(sc, 8, 160)
print('BUILD', round(time.time() - t0, 2), 's objects', len(bpy.data.objects))

if mode == 'cycles':
    bc.set_cycles(sc, res=(res, res * 9 // 16), samples=samples, threshold=0.1)
    bc.setup_compositor(sc, glare_thr=1.0, glare_size=7, fog_color=(0.03, 0.05, 0.08), fog_amount=0.75, dispersion=0.012)
    nt = sc.node_tree
    g = [n for n in nt.nodes if n.bl_idname == 'CompositorNodeGlare'][0]
    print('GLARE in', [(s.name, s.type) for s in g.inputs])
    try:
        print('GLARE props', g.glare_type, getattr(g, 'quality', '?'), g.threshold, g.size, g.mix)
    except Exception as e:
        print('glare props err', e)
else:
    bc.set_eevee(sc, res=(res, res * 9 // 16), samples=samples)
    bc.setup_mist(sc, 8, 160)
    bc.setup_compositor(sc, glare_thr=1.0, glare_size=7, fog_color=(0.03, 0.05, 0.08), fog_amount=0.75, dispersion=0.012)
    print('EEVEE engine', sc.render.engine)
sc.render.filepath = os.path.join(out, f'{mode}_{res}_{samples}.png')
t1 = time.time()
bpy.ops.render.render(write_still=True)
print(f'RENDER {mode} {res} {samples}spp time={time.time() - t1:.1f}s')
t2 = time.time()
bpy.ops.render.render(write_still=True)
print(f'RENDER2 {mode} {res} {samples}spp time={time.time() - t2:.1f}s')
