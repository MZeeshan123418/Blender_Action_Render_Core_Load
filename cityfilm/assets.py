"""assets — adaptation layer over the Designer Kit (CC0, Poly Haven): PBR materials, HDRI worlds,
GLB models (imported once as hidden templates, then data-linked instances). Degrades gracefully to
procedural materials if the kit is absent (root() is None)."""
import bpy, math, os
from mathutils import Vector, Euler, Matrix

_root = None
_tpl_coll = None
_imported = {}


def root():
    """Asset root: CITYFILM_ASSETS env, repo assets/, or ~/.cache/cityfilm/assets (validated by manifest)."""
    global _root
    if _root is not None:
        return _root or None
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for cand in (os.environ.get('CITYFILM_ASSETS'), os.path.join(here, 'assets'),
                 os.path.expanduser('~/.cache/cityfilm/assets')):
        if cand and os.path.exists(os.path.join(cand, 'manifest.json')):
            _root = cand
            return _root
    _root = ''
    return None


def available():
    return root() is not None


def _img(path, noncolor=False):
    img = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        img.colorspace_settings.name = 'Non-Color'
    return img


# ---------------------------------------------------------------- PBR materials
def pbr(name, tex_id, uv_scale=3.5, rough=1.0, normal=1.0, tint=None, metallic=0.0, ao=1.0):
    """Principled material from a kit texture set (diffuse/normal/rough/ao, metre UVs on the surface)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    r = root()
    if r is None:
        return None
    tdir = os.path.join(r, 'textures', tex_id)
    if not os.path.exists(os.path.join(tdir, 'diffuse.jpg')):
        return None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (900, 0)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.location = (600, 0)
    nt.links.new(p.outputs[0], out.inputs[0])
    uv = nt.nodes.new('ShaderNodeTexCoord')
    uv.location = (-900, 200)
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.location = (-700, 200)
    mapping.inputs['Scale'].default_value = (1.0 / max(uv_scale, 1e-3),) * 3
    nt.links.new(uv.outputs['UV'], mapping.inputs['Vector'])
    nodes = {}
    for key, y, nc in (('diffuse', 300, False), ('nor', 60, True), ('rough', -60, True), ('ao', -220, False)):
        if key == 'ao' and ao <= 0:
            continue
        f = os.path.join(tdir, key + '.jpg')
        if not os.path.exists(f):
            continue
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.location = (-400 + 250 * len(nodes), y)
        tex.image = _img(f, noncolor=nc)
        nt.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
        nodes[key] = tex
    if not nodes.get('diffuse'):
        return None
    col_out = nodes['diffuse'].outputs['Color']
    if tint is not None:
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs[6].default_value = (1, 1, 1, 1)
        mix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(col_out, mix.inputs[6])
        col_out = mix.outputs[2]
    if 'ao' in nodes:
        mixao = nt.nodes.new('ShaderNodeMix')
        mixao.data_type = 'RGBA'
        mixao.blend_type = 'MULTIPLY'
        mixao.inputs[0].default_value = ao
        nt.links.new(nodes['ao'].outputs['Color'], mixao.inputs[7])
        nt.links.new(col_out, mixao.inputs[6])
        col_out = mixao.outputs[2]
    nt.links.new(col_out, p.inputs['Base Color'])
    if 'rough' in nodes:
        if rough != 1.0:
            mul = nt.nodes.new('ShaderNodeMath')
            mul.operation = 'MULTIPLY'
            mul.inputs[1].default_value = rough
            nt.links.new(nodes['rough'].outputs['Color'], mul.inputs[0])
            nt.links.new(mul.outputs[0], p.inputs['Roughness'])
        else:
            nt.links.new(nodes['rough'].outputs['Color'], p.inputs['Roughness'])
    else:
        p.inputs['Roughness'].default_value = max(rough, 0.02)
    p.inputs['Metallic'].default_value = metallic
    if 'nor' in nodes:
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.location = (400, 60)
        nm.inputs['Strength'].default_value = normal
        nt.links.new(nodes['nor'].outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], p.inputs['Normal'])
    return m


def hdri_world(sc, hdri_id, strength=0.3, rotation=0.0):
    """Scene world from a kit HDRI (IBL + visible backdrop). Returns the Background node."""
    r = root()
    if r is None:
        return None
    d = os.path.join(r, 'hdri', hdri_id)
    try:
        f = [os.path.join(d, x) for x in os.listdir(d) if x.endswith('.hdr')][0]
    except Exception:
        return None
    w = bpy.data.worlds.get('KitWorld') or bpy.data.worlds.new('KitWorld')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    out.location = (0, 0)
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.location = (-300, 0)
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.location = (-600, 0)
    env.image = _img(f)
    if rotation:
        uv = nt.nodes.new('ShaderNodeTexCoord')
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.location = (-800, 0)
        mp.inputs['Rotation'].default_value[2] = rotation
        nt.links.new(uv.outputs['Generated'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    return bg


# ---------------------------------------------------------------- models
def _tpl_collection():
    global _tpl_coll
    if _tpl_coll is None:
        _tpl_coll = bpy.data.collections.new('KIT_TEMPLATES')
        bpy.context.scene.collection.children.link(_tpl_coll)
        _tpl_coll.hide_viewport = True
    return _tpl_coll


def import_model(model_id):
    """Import a kit model once; templates hidden from render. Returns template objects."""
    if model_id in _imported:
        return _imported[model_id]
    r = root()
    if r is None:
        return []
    path = os.path.join(r, 'models', model_id, model_id + '_lite.glb')
    if not os.path.exists(path):
        path = os.path.join(r, 'models', model_id, model_id + '_2k.gltf')
    if not os.path.exists(path):
        _imported[model_id] = []
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        _tpl_collection().objects.link(o)
        o.hide_render = True
        o.hide_viewport = True
    _imported[model_id] = new
    return new


def _bounds(obs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for o in obs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def place(model_id, loc, rot_z=0.0, scale=1.0, coll=None, tilt=(0.0, 0.0, 0.0)):
    """Data-linked instance of a kit model: centred on the root, feet at local z=0."""
    tmpl = import_model(model_id)
    if not tmpl:
        return None
    lo, hi = _bounds(tmpl)
    c = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    root_o = bpy.data.objects.new(model_id + '_i', None)
    root_o.empty_display_size = 0.2
    root_o.rotation_euler = (tilt[0], tilt[1], rot_z + tilt[2])
    root_o.scale = (scale,) * 3
    root_o.location = Vector(loc)
    (coll or bpy.context.scene.collection).objects.link(root_o)
    for t in tmpl:
        o = bpy.data.objects.new(t.name, t.data)
        o.matrix_world = t.matrix_world.copy()
        (coll or bpy.context.scene.collection).objects.link(o)
        o.parent = root_o
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_local = Matrix.Translation(c) @ o.matrix_world
    return root_o


def scatter(model_id, rng, n, area, coll, scale=(0.7, 1.4), z=0.0):
    out = []
    x0, y0, x1, y1 = area
    for i in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        o = place(model_id, (x, y, z), rot_z=rng.uniform(0, math.tau), scale=rng.uniform(*scale), coll=coll,
                  tilt=(rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), 0.0))
        if o:
            out.append(o)
    return out


# ---- nature-API-compatible wrappers (drop-in for the procedural versions) ----
_TREE_IDS = dict(pine='fir_sapling_medium', conifer='fir_sapling_medium', fir='fir_sapling_medium',
                island='island_tree_02', island2='island_tree_02', round='island_tree_02',
                jacaranda='quiver_tree_01', quiver='quiver_tree_01', small='quiver_tree_01',
                dead='dead_tree_trunk_02', sapling='fir_sapling_medium', palm='quiver_tree_01')
_BUSH_IDS = ('searsia_burchellii', 'celandine_01', 'dry_branches_medium_01')
_ROCK_IDS = ('boulder_01', 'coast_rocks_01', 'coast_rocks_02', 'coast_land_rocks_02', 'moon_rock_01')


def tree(coll, rng, x, y, z=0.0, height=None, spread=None, kind=None, leaf=None, trunk_r=None, detail=None):
    """Natural kit tree; height defaults to the model's natural height."""
    mid = _TREE_IDS.get(kind or 'round', 'island_tree_02')
    tmpl = import_model(mid)
    if not tmpl:
        return None
    lo, hi = _bounds(tmpl)
    h = max(hi.z - lo.z, 1e-4)
    s = (height / h) if height else 1.0
    return place(mid, (x, y, z), rot_z=rng.uniform(0, math.tau), scale=s, coll=coll,
                 tilt=(rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0.0))


def sapling(coll, rng, x, y, z=0.0, height=2.0):
    return tree(coll, rng, x, y, z, height=height, kind='sapling')


def bush(coll, rng, x, y, z=0.0, r=0.6, leaf=None, n=None):
    mid = leaf if leaf in _BUSH_IDS else _BUSH_IDS[rng.randrange(len(_BUSH_IDS))]
    tmpl = import_model(mid)
    if not tmpl:
        return None
    lo, hi = _bounds(tmpl)
    s = (r * 1.7) / max(hi.z - lo.z, 1e-4)
    return place(mid, (x, y, z), rot_z=rng.uniform(0, math.tau), scale=s, coll=coll,
                 tilt=(rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0.0))


def rock(coll, rng, x, y, z=0.0, r=1.0):
    mid = _ROCK_IDS[rng.randrange(len(_ROCK_IDS))]
    tmpl = import_model(mid)
    if not tmpl:
        return None
    lo, hi = _bounds(tmpl)
    s = (r * 1.5) / max((hi - lo).length, 1e-4)
    return place(mid, (x, y, z), rot_z=rng.uniform(0, math.tau), scale=s, coll=coll,
                 tilt=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, math.tau)))
