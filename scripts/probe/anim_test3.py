import bpy, sys, os, time
sc = bpy.context.scene
os.makedirs('/tmp/probe/anim3', exist_ok=True)
sc.render.filepath = '/tmp/probe/anim3/f_'
def run(tag, frames=10):
    sc.frame_start, sc.frame_end = 1, frames
    t0 = time.time(); bpy.ops.render.render(animation=True); dt = (time.time() - t0) / frames
    print(f'TEST {tag:28s} per-frame={dt:5.2f}s')
mode = sys.argv[sys.argv.index('--') + 1]
lights = [o for o in bpy.data.objects if o.type == 'LIGHT']
if mode in ('L3', 'L3_noshadow', 'L3_spp1', 'L3_spp1_noshadow'):
    keep = {'moon', 'magenta', 'lamp-2'}
    for o in lights:
        if o.name not in keep: bpy.data.objects.remove(o, do_unlink=True)
    if 'noshadow' in mode:
        for o in bpy.data.objects:
            if o.type == 'LIGHT': o.data.use_shadow = False
    if 'spp1' in mode: sc.eevee.taa_render_samples = 1
    run(mode)
elif mode.startswith('res'):
    w = int(mode[3:]); sc.render.resolution_x = w; sc.render.resolution_y = int(round(w * 536 / 1280)); run(mode)
