import bpy, sys, os, time
sc = bpy.context.scene
os.makedirs('/tmp/probe/anim2', exist_ok=True)
sc.render.filepath = '/tmp/probe/anim2/f_'
def run(tag, frames=10):
    sc.frame_start, sc.frame_end = 1, frames
    t0 = time.time(); bpy.ops.render.render(animation=True); dt = (time.time() - t0) / frames
    print(f'TEST {tag:28s} per-frame={dt:5.2f}s')
mode = sys.argv[sys.argv.index('--') + 1]
if mode == 'base':
    run('base 2spp')
elif mode == 'nocomp':
    sc.render.use_compositing = False; run('no compositing')
elif mode == 'glare_med':
    g = [n for n in sc.node_tree.nodes if n.bl_idname == 'CompositorNodeGlare'][0]; g.quality = 'MEDIUM'; run('glare medium')
elif mode == 'glare_low':
    g = [n for n in sc.node_tree.nodes if n.bl_idname == 'CompositorNodeGlare'][0]; g.quality = 'LOW'; run('glare low')
elif mode == 'noglare':
    nt = sc.node_tree; g = [n for n in nt.nodes if n.bl_idname == 'CompositorNodeGlare'][0]
    rl = [n for n in nt.nodes if n.bl_idname == 'CompositorNodeRLayers'][0]; nxt = [n for l in nt.links if l.from_node == g][0].to_node
    nt.links.new(rl.outputs['Image'], nxt.inputs['Image']); run('no glare (fog only)')
elif mode == 'spp4':
    sc.eevee.taa_render_samples = 4; run('4spp')
elif mode == 'spp3':
    sc.eevee.taa_render_samples = 3; run('3spp')
elif mode == 'seq':
    sc.render.use_sequencer = False; run('no sequencer')
elif mode == 'noseq_nocomp':
    sc.render.use_sequencer = False; sc.render.use_compositing = False; run('no seq + no comp')
