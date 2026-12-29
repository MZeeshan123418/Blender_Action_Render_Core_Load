#!/usr/bin/env blender --background --python
"""Build one shot into build/shots/<id>.blend (and optional QA stills).
blender -b --factory-startup -P scripts/build_shot.py -- S01 [--qa N] [--res W] [--spp N] [--out DIR]
QA renders N evenly spaced frames at low resolution into build/qa/<id>_fNNN.png."""
import bpy, sys, os, time, importlib, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
# The renderer code can run against a separately checked-out project source tree.
ROOT = os.path.abspath(os.environ.get('PRODUCTION_PROJECT_ROOT', os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
sid = argv[0]
qa = 0; res = 640; spp = 2; out = os.path.join(ROOT, 'build')
for i, a in enumerate(argv):
    if a == '--qa': qa = int(argv[i + 1])
    if a == '--res': res = int(argv[i + 1])
    if a == '--spp': spp = int(argv[i + 1])
    if a == '--out': out = argv[i + 1]
from cityfilm import shot as SH, act1, act1b, act2, act2b, act3, act4
from film import timeline
importlib.reload(timeline)
BUILDERS = {}
for m in (act1, act1b, act2, act2b, act3, act4):
    BUILDERS.update(m.BUILDERS)
t0 = time.time()
try:
    sh = BUILDERS[sid](SH.Shot(sid, seed=int(sid[1:4]) if sid[1:4].isdigit() else 1))
except Exception:
    traceback.print_exc()
    sys.exit(1)
print(f'BUILT {sid} in {time.time() - t0:.1f}s objects={len(bpy.data.objects)}', flush=True)
path = os.path.join(out, 'shots', f'{sid}.blend')
sh.save(path)
if qa > 0:
    os.makedirs(os.path.join(out, 'qa'), exist_ok=True)
    sh.sc.render.resolution_x, sh.sc.render.resolution_y = res, res * 536 // 1280
    sh.sc.eevee.taa_render_samples = spp
    frames = [1 + int(k * (sh.nf - 1) / max(qa - 1, 1)) for k in range(qa)]
    for f in frames:
        sh.sc.frame_set(f)
        sh.sc.render.filepath = os.path.join(out, 'qa', f'{sid}_f{f:04d}.png')
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'QA {sid} f{f} {time.time() - t1:.1f}s', flush=True)
