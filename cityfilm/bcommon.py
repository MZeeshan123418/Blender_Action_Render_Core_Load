"""bcommon — scene helpers: collections, raw mesh objects, lights, render presets, compositor.
All object creation is context-free (no bpy.ops) so it runs reliably in --background.
"""
import bpy, math, random
from mathutils import Vector, Matrix, Euler

TAU = math.tau


def scene():
    return bpy.context.scene


def empty_scene(name="Scene"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = name
    return sc


def get_coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent if parent is not None else bpy.context.scene.collection).children.link(c)
    return c


def put(obj, c):
    """Move object into collection c only."""
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    c.objects.link(obj)
    return obj


def new_obj(name, me, coll, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), mat=None):
    ob = bpy.data.objects.new(name, me)
    if mat is not None and mat.name not in me.materials:
        me.materials.append(mat)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    return ob


def mesh_obj(name, verts, faces, coll, mat=None, uvs=None, smooth=False, mat_indices=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate(verbose=False)
    me.update()
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [c for uv in uvs for c in uv])
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    if mat is not None:
        me.materials.append(mat)
    if mat_indices is not None:
        me.polygons.foreach_set("material_index", mat_indices)
    if coll is not None:
        coll.objects.link(ob)
    return ob


def look_at(ob, target):
    """Aim -Z of object at target, Y up (camera/light convention)."""
    d = Vector(target) - ob.location
    ob.rotation_mode = 'XYZ'
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def empty(name, coll, loc=(0, 0, 0), size=0.5, kind='PLAIN_AXES'):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = kind
    ob.empty_display_size = size
    ob.location = loc
    coll.objects.link(ob)
    return ob


def parent_keep(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


# ---------------------------------------------------------------- lights
def point_light(name, coll, loc, color=(1, 1, 1), power=100.0, radius=0.25):
    d = bpy.data.lights.new(name, 'POINT')
    d.energy = power
    d.color = color
    d.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, d)
    coll.objects.link(ob)
    ob.location = loc
    return ob


def area_light(name, coll, loc, size=10.0, color=(1, 1, 1), power=100.0, target=(0, 0, 0), shape='SQUARE', size_y=None):
    d = bpy.data.lights.new(name, 'AREA')
    d.energy = power
    d.color = color
    d.shape = shape
    d.size = size
    if size_y is not None and shape == 'RECTANGLE':
        d.size_y = size_y
    ob = bpy.data.objects.new(name, d)
    coll.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def sun_light(name, coll, direction=(0.3, 0.2, -1.0), color=(1, 1, 1), strength=3.0, angle_deg=2.0):
    d = bpy.data.lights.new(name, 'SUN')
    d.energy = strength
    d.color = color
    d.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, d)
    coll.objects.link(ob)
    dvec = Vector(direction).normalized()
    ob.rotation_euler = dvec.to_track_quat('-Z', 'Y').to_euler()
    return ob


# ---------------------------------------------------------------- world
def world_sky(zenith=(0.01, 0.015, 0.04), horizon=(0.16, 0.08, 0.10), ground=(0.02, 0.02, 0.025),
              strength=1.0, sun=None, dir_rot=(0.6, 0.2, 0.8)):
    """Cheap gradient sky (no textures). sun=(elevation_deg, azimuth_deg, strength, color)."""
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    # Generated for world = view direction; remap z(-1..1) -> 0..1
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -0.15
    mr.inputs['From Max'].default_value = 0.6
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*ground, 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (*zenith, 1)
    e = cr.elements.new(0.18)
    e.color = (*horizon, 1)
    nt.links.new(mr.outputs[0], ramp.inputs['Fac'])
    bg.inputs['Strength'].default_value = strength
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w


# ---------------------------------------------------------------- render presets
def set_cycles(sc, res=(1280, 720), pct=100, samples=24, min_samples=4, threshold=0.08, mb=False, shutter=0.5,
               denoise=True, exposure=0.0, look='AgX - Medium High Contrast', transparent_bounces=8, clamp_ind=4.0):
    r = sc.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = pct
    r.film_transparent = False
    r.use_persistent_data = True
    r.use_motion_blur = mb
    r.motion_blur_shutter = shutter
    sc.cycles.device = 'CPU'
    c = sc.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = threshold
    c.adaptive_min_samples = min_samples
    c.use_denoising = denoise
    try:
        c.denoiser = 'OPENIMAGEDENOISE'
        c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        c.denoising_prefilter = 'ACCURATE'
        c.denoising_use_gpu = False
    except Exception:
        pass
    c.max_bounces = 4
    c.diffuse_bounces = 2
    c.glossy_bounces = 2
    c.transmission_bounces = 2
    c.volume_bounces = 0
    c.transparent_max_bounces = transparent_bounces
    c.sample_clamp_indirect = clamp_ind
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.use_light_tree = True
    c.blur_glossy = 1.0
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = look
    except Exception:
        pass
    sc.view_settings.exposure = exposure
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.image_settings.compression = 15
    r.use_overwrite = True
    r.use_placeholder = True
    return sc


def set_eevee(sc, res=(1280, 720), pct=100, samples=16, mb=False):
    r = sc.render
    try:
        r.engine = 'BLENDER_EEVEE'
    except Exception:
        r.engine = 'BLENDER_EEVEE_NEXT'
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = pct
    r.use_motion_blur = mb
    e = sc.eevee
    e.taa_render_samples = samples
    sc.view_settings.view_transform = 'AgX'
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    return sc


def setup_mist(sc, start=5.0, depth=150.0):
    if sc.world is None:
        w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
        sc.world = w
    vl = sc.view_layers[0]
    vl.use_pass_mist = True
    vl.use_pass_z = True
    ms = sc.world.mist_settings
    ms.start = start
    ms.depth = depth
    ms.falloff = 'LINEAR'


def setup_compositor(sc, glare_thr=1.0, glare_size=7, glare_mix=0.0, fog_color=None, fog_amount=0.0,
                     fog_height=0.0, dispersion=0.0, saturation=1.0, contrast=(0.5, 1.0)):
    """Glare (bloom), depth fog from the Mist pass, light lens dispersion. Tolerant of 4.4/4.5 socket layout."""
    try:
        sc.use_nodes = True
    except Exception:
        sc.compositing_node_group = bpy.data.node_groups.new("Comp", 'CompositorNodeTree')
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new('CompositorNodeRLayers')
    rl.location = (-900, 0)
    g = nt.nodes.new('CompositorNodeGlare')
    g.location = (-650, 0)
    for attr, val in (('glare_type', 'FOG_GLOW'), ('quality', 'HIGH')):
        try:
            setattr(g, attr, val)
        except Exception:
            pass
    for nm, val in (('Threshold', glare_thr), ('Size', glare_size), ('Strength', 0.35)):
        if nm in g.inputs and hasattr(g.inputs[nm], 'default_value'):
            try:
                g.inputs[nm].default_value = val
            except Exception:
                pass
    try:
        g.inputs['Smoothness'].default_value = 0.2
    except Exception:
        pass
    nt.links.new(rl.outputs['Image'], g.inputs['Image'])
    last = g.outputs['Image']
    x = -400
    if fog_amount > 0 and fog_color is not None:
        # mist -> exponential-ish ramp, extra weight near the ground
        pw = nt.nodes.new('CompositorNodeMath'); pw.operation = 'POWER'; pw.location = (x, -300)
        pw.inputs[1].default_value = 1.6
        nt.links.new(rl.outputs['Mist'], pw.inputs[0])
        mul = nt.nodes.new('CompositorNodeMath'); mul.operation = 'MULTIPLY'; mul.location = (x + 200, -300)
        mul.inputs[1].default_value = fog_amount
        mul.use_clamp = True
        nt.links.new(pw.outputs[0], mul.inputs[0])
        mix = nt.nodes.new('CompositorNodeMixRGB'); mix.blend_type = 'MIX'; mix.location = (x + 400, 0)
        mix.inputs[2].default_value = (*fog_color, 1.0)
        nt.links.new(mul.outputs[0], mix.inputs[0])
        nt.links.new(last, mix.inputs[1])
        last = mix.outputs[0]
        x += 400
    if dispersion:
        ld = nt.nodes.new('CompositorNodeLensdist'); ld.location = (x + 250, 0)
        ld.inputs['Dispersion'].default_value = dispersion
        try:
            ld.use_fit = False
        except Exception:
            pass
        nt.links.new(last, ld.inputs['Image'])
        last = ld.outputs[0]
        x += 250
    if saturation != 1.0:
        hs = nt.nodes.new('CompositorNodeHueSat'); hs.location = (x + 250, 0)
        hs.inputs['Saturation'].default_value = saturation
        nt.links.new(last, hs.inputs['Image'])
        last = hs.outputs[0]
        x += 250
    if contrast != (0.5, 1.0):
        cb = nt.nodes.new('CompositorNodeColorBalance'); cb.location = (x + 250, 0)
        try:
            cb.correction_method = 'LIFT_GAMMA_GAIN'
            cb.lift = (1.0, 1.0, 1.0)
            cb.gamma = (1.0, 1.0, 1.0)
            cb.gain = (1.0, 1.0, 1.0)
        except Exception:
            pass
        nt.links.new(last, cb.inputs['Image'])
        last = cb.outputs[0]
        x += 250
    comp = None
    for t in ('CompositorNodeComposite', 'CompositorNodeViewer', 'NodeGroupOutput'):
        try:
            comp = nt.nodes.new(t)
            break
        except Exception:
            comp = None
    comp.location = (x + 500, 0)
    if comp is not None:
        if comp.bl_idname == 'NodeGroupOutput':
            nt.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
        nt.links.new(last, comp.inputs[0])
    return nt
