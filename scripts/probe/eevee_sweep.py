"""EEVEE software-GL cost sweep: samples x resolution, with/without compositor. Measures steady-state frame time."""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render_probe.py')).read().split("if mode == 'cycles':")[0])
def t(sc):
    sc.render.filepath = '/tmp/probe/sweep.png'
    bpy.ops.render.render(write_still=True)
    t0 = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t0
    sc.render.filepath = f'/tmp/probe/sweep_{len(os.listdir("/tmp/probe"))}.png'
    return dt
bc.set_eevee(sc, res=(1280, 720), samples=1); bc.setup_mist(sc, 8, 160)
print('EEVEE', sc.render.engine)
for res in ((1280, 720), (960, 540), (854, 480)):
    for spp in (1, 2, 4, 8):
        bc.set_eevee(sc, res=res, samples=spp)
        print(f'SWEEP res={res} spp={spp} t={t(sc):.1f}s')
# cost split at 1280x720 spp=4
bc.set_eevee(sc, res=(1280, 720), samples=4)
sc.use_nodes = False; print(f'SPLIT nocomp t={t(sc):.1f}s'); sc.use_nodes = True
vl = sc.view_layers[0]; vl.use_pass_mist = False; print(f'SPLIT nomist t={t(sc):.1f}s'); vl.use_pass_mist = True
sc.eevee.use_shadows = False; print(f'SPLIT noshadow t={t(sc):.1f}s'); sc.eevee.use_shadows = True
print('EEVEE props', [p.identifier for p in sc.eevee.bl_rna.properties][:60])
