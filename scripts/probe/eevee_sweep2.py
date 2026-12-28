import bpy, sys, os, time
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render_probe.py')).read().split("if mode == 'cycles':")[0])
def t(sc, n):
    sc.render.filepath = f'/tmp/probe/sw2_{n}.png'
    bpy.ops.render.render(write_still=True)
    t0 = time.time(); bpy.ops.render.render(write_still=True); return time.time() - t0
def base(res=(1280, 536), spp=2):
    bc.set_eevee(sc, res=res, samples=spp); sc.eevee.use_shadows = True
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT': ob.data.use_shadow = True
W, H = 1280, 536
base(); print(f'A all-shadow 2spp        t={t(sc,"a"):5.1f}')
for ob in bpy.data.objects:
    if ob.type == 'LIGHT' and ob.data.type == 'POINT': ob.data.use_shadow = False
print(f'B point-noshadow 2spp    t={t(sc,"b"):5.1f}')
for ob in bpy.data.objects:
    if ob.type == 'LIGHT': ob.data.use_shadow = False
print(f'C noshadow 2spp          t={t(sc,"c"):5.1f}')
sc.eevee.use_gtao = True; print(f'D noshadow+AO 2spp       t={t(sc,"d"):5.1f}')
for ob in bpy.data.objects:
    if ob.type == 'LIGHT': ob.data.use_shadow = True
sc.eevee.shadow_resolution_scale = 0.5
print(f'E shadow@0.5 2spp        t={t(sc,"e"):5.1f}')
base(); sc.eevee.shadow_ray_count = 1; sc.eevee.shadow_step_count = 2
print(f'F shadow ray1 step2 2spp t={t(sc,"f"):5.1f}')
base(); sc.render.use_motion_blur = True
print(f'G motionblur 2spp        t={t(sc,"g"):5.1f}')
# overhead isolation: hide everything but ground
base()
hidden = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('ground')]
for o in hidden: o.hide_render = True
print(f'H ground-only 1spp       t={t(sc,"h2"):5.1f}')
for o in hidden: o.hide_render = False
# crowd cost: add 60 segmented figures (20 parts each) with materials
skin = M.per_object('crowd', [0x25303a, 0x5a1f2b, 0x1f3d2a, 0x6b5a3a, 0x3a2a4a, 0x9a9a9a, 0x7a3a2a, 0x2a3a5a])
c3 = bc.get_coll('CROWD')
for k in range(60):
    x = random.uniform(-8, 8); yy = random.uniform(-70, 40)
    for j in range(20):
        geom.sphere(f'cr{k}_{j}', 0.1, 8, 6, (x + random.uniform(-0.3, 0.3), yy + random.uniform(-0.3, 0.3), random.uniform(0.1, 1.7)), mat=skin, coll=c3)
print(f'I +1200 spheres 2spp     t={t(sc,"i"):5.1f}')
print('DONE')
