"""kit/optimize.py — tailor raw scans into film-scale assets (run inside Blender):
decimate dense meshes to <= max_tris, cap texture sizes, export compact GLB per model.
Usage: blender -b --factory-startup -P kit/optimize.py -- [--assets assets] [--max-tris 45000] [--max-tex 1024]
Writes <model_dir>/<id>_lite.glb; safe to re-run (skips optimized models)."""
import bpy, os, sys

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ASSETS = 'assets'
MAX_TRIS = 45000
MAX_TEX = 1024
FORCE = False
i = 0
while i < len(argv):
    if argv[i] == '--assets': ASSETS = argv[i + 1]
    if argv[i] == '--max-tris': MAX_TRIS = int(argv[i + 1])
    if argv[i] == '--max-tex': MAX_TEX = int(argv[i + 1])
    if argv[i] == '--force': FORCE = True
    i += 2
MDIR = os.path.join(ASSETS, 'models')


def tri_count(obs):
    return sum(len(o.data.polygons) for o in obs if o.type == 'MESH')


def import_gltf(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before and o.type == 'MESH']


def cap_textures(max_px):
    n = 0
    for img in bpy.data.images:
        if img.size[0] <= max_px and img.size[1] <= max_px:
            continue
        sx, sy = img.size
        f = max_px / max(sx, sy)
        img.scale(int(sx * f), int(sy * f))   # in memory only: exporter packs capped pixels
        n += 1
    return n


for mid in sorted(os.listdir(MDIR)):
    d = os.path.join(MDIR, mid)
    src = os.path.join(d, mid + '_2k.gltf')
    out = os.path.join(d, mid + '_lite.glb')
    if not os.path.exists(src):
        print(f'NO SOURCE {mid}', flush=True)
        continue
    if os.path.exists(out) and not FORCE:
        print(f'SKIP {mid} (already optimized; pass --force to rebuild)', flush=True)
        continue
    if os.path.exists(out) and FORCE:
        os.remove(out)
    obs = import_gltf(src)
    if not obs:
        print(f'EMPTY {mid}', flush=True)
        continue
    tris = tri_count(obs)
    ncap = cap_textures(MAX_TEX)
    if tris > MAX_TRIS:
        ratio = max(0.02, MAX_TRIS / max(tris, 1))
        for o in obs:
            bpy.context.view_layer.objects.active = o
            mod = o.modifiers.new('dec', 'DECIMATE')
            mod.ratio = ratio
            mod.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier='dec')
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True)
    print(f'OPT {mid}: {tris} tris -> lite, {ncap} tex capped', flush=True)
    bpy.ops.object.delete()
    for b in list(bpy.data.meshes):
        if b.users == 0:
            bpy.data.meshes.remove(b)
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)
print('OPTIMIZE DONE', flush=True)
