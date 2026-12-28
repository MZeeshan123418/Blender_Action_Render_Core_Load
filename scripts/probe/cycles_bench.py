"""Cycles cost check on the built shot scene: render frame 1 at 1280x536, 16 spp + denoise, CPU. Runs in Blender."""
import bpy, time
sc = bpy.context.scene
r = sc.render
r.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 16
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.1
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = 1280, 536
sc.render.resolution_percentage = 100
sc.render.use_compositing = True
sc.frame_set(1)
sc.render.filepath = 'build/bench/cycles_1280_16.png'
t = time.time()
bpy.ops.render.render(write_still=True)
print(f'CYCLES 1280x536 16spp frame time {time.time() - t:.1f}s', flush=True)
