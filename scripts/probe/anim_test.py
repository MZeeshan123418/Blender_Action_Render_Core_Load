import bpy, sys, os, time, random
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render_probe.py')).read().split("if mode == 'cycles':")[0])
bc.set_eevee(sc, res=(1280, 536), samples=2); bc.setup_mist(sc, 8, 160)
bc.setup_compositor(sc, glare_thr=1.0, glare_size=7, fog_color=(0.03, 0.05, 0.08), fog_amount=0.75, dispersion=0.012)
for ob in bpy.data.objects:
    if ob.type == 'LIGHT' and ob.data.type == 'POINT': ob.data.use_shadow = False
sc.eevee.shadow_resolution_scale = 0.5
skin = M.per_object('crowd', [0x25303a, 0x5a1f2b, 0x1f3d2a, 0x6b5a3a, 0x3a2a4a, 0x9a9a9a, 0x7a3a2a, 0x2a3a5a])
c3 = bc.get_coll('CROWD')
for k in range(60):
    x = random.uniform(-8, 8); yy = random.uniform(-70, 40)
    for j in range(20):
        geom.sphere(f'cr{k}_{j}', 0.1, 8, 6, (x + random.uniform(-0.3, 0.3), yy + random.uniform(-0.3, 0.3), random.uniform(0.1, 1.7)), mat=skin, coll=c3)
cam.animation_data_create(); cam.animation_data.action = bpy.data.actions.new('cam')
cam.location = (-3, -70, 1.6)
for f in (1, 120):
    cam.location.y = -70 + f * 0.3
    cam.keyframe_insert('location', frame=f)
bc.look_at(cam, (2, 40, 14)); cam.keyframe_insert('rotation_euler', frame=1)
sc.frame_start, sc.frame_end = 1, 12
sc.render.filepath = '/tmp/probe/anim/f_'
os.makedirs('/tmp/probe/anim', exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/probe/anim_test.blend')
print('SAVED')
