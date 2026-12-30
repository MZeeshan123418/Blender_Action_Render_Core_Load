"""Render a frame range of a shot .blend to PNG (resumable). Runs inside Blender:
blender -b build/shots/S01.blend -P scripts/render_chunk.py -- OUTDIR F0 F1 [--pct N] [--spp N] [--res WxH]
Frames already on disk (non-empty) are skipped, so a chunk can be re-run after interruption."""
import bpy, sys, os, time
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from render_settings import configure_samples
argv = sys.argv[sys.argv.index('--') + 1:]
outdir, f0, f1 = argv[0], int(argv[1]), int(argv[2])
i = 3
pct, spp, res = None, None, None
while i < len(argv):
    if argv[i] == '--pct': pct = int(argv[i + 1])
    if argv[i] == '--spp': spp = int(argv[i + 1])
    if argv[i] == '--res': res = tuple(int(v) for v in argv[i + 1].lower().split('x'))
    i += 2
os.makedirs(outdir, exist_ok=True)
sc = bpy.context.scene
r = sc.render
if res:
    r.resolution_x, r.resolution_y = res
if pct:
    r.resolution_percentage = pct
sample_method, effective_samples = configure_samples(sc, spp)
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '8'
r.use_overwrite = True
r.use_placeholder = False
sc.render.use_sequencer = False
sc.render.use_compositing = True
sid = os.path.basename(bpy.data.filepath).split('.')[0]
print(f'RENDER {sid} engine={r.engine} frames {f0}-{f1} res={r.resolution_x}x{r.resolution_y}@{r.resolution_percentage}% sampling={sample_method}:{effective_samples}', flush=True)
t_start = time.time()
done = 0
for f in range(f0, f1 + 1):
    path = os.path.join(outdir, f'{sid}_f{f:04d}.png')
    if os.path.exists(path) and os.path.getsize(path) > 2000:
        continue
    sc.frame_set(f)
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    done += 1
    print(f'FRAME {sid} {f} {time.time() - t0:.1f}s', flush=True)
print(f'RENDER_DONE {sid} {f0}-{f1} rendered={done} total={time.time() - t_start:.0f}s', flush=True)
