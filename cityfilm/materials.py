"""materials — node-based material library (no texture files; everything procedural)."""
import bpy, colorsys
from mathutils import Vector
from film import timeline


def _hex(c):
    """Accept (r,g,b) floats 0..1, or 0xRRGGBB int, or '#rrggbb'."""
    if isinstance(c, str):
        c = c.lstrip('#')
        c = int(c, 16)
    if isinstance(c, int):
        return ((c >> 16) & 255) / 255.0, ((c >> 8) & 255) / 255.0, (c & 255) / 255.0
    return tuple(c)


class NT:
    """Tiny node-tree builder: maths wiring without boilerplate."""

    def __init__(self, mat):
        self.m = mat
        mat.use_nodes = True
        self.t = mat.node_tree
        self.t.nodes.clear()
        self.x = 0

    def n(self, type_, x=None, y=0, **props):
        node = self.t.nodes.new(type_)
        self.x += 200
        node.location = (self.x if x is None else x, y)
        for k, v in props.items():
            setattr(node, k, v)
        return node

    def _feed(self, node, idx, val):
        if isinstance(idx, str):
            idx = idx.replace('_', ' ')
        sock = node.inputs[idx]
        if val is None:
            return
        if isinstance(val, (int, float)):
            sock.default_value = float(val)
        elif isinstance(val, (tuple, list)) and len(val) in (3, 4) and not isinstance(val[0], bpy.types.Node):
            if hasattr(sock, 'default_value') and len(sock.default_value) in (3, 4):
                sock.default_value = val if len(val) == len(sock.default_value) else (*val, 1.0)
            else:
                sock.default_value = val[0]
        elif isinstance(val, bpy.types.Node):
            self.t.links.new(val.outputs[0], sock)
        elif isinstance(val, bpy.types.NodeSocket):
            self.t.links.new(val, sock)
        elif isinstance(val, tuple):  # (node, socket)
            self.t.links.new(val[0].outputs[val[1]], sock)
        else:
            sock.default_value = val

    def mixf(self, fac, a, b, x=None, y=0, clamp=False):
        node = self.n('ShaderNodeMix', x=x, y=y, data_type='FLOAT', clamp_result=clamp)
        self._feed(node, 0, fac)
        self._feed(node, 2, a)
        self._feed(node, 3, b)
        return node

    def math(self, op, a=None, b=None, c=None, clamp=False, x=None, y=0):
        node = self.n('ShaderNodeMath', x=x, y=y, operation=op, use_clamp=clamp)
        for i, v in ((0, a), (1, b), (2, c)):
            self._feed(node, i, v)
        return node

    def vm(self, op, a=None, b=None, c=None, scale=None, x=None, y=0):
        node = self.n('ShaderNodeVectorMath', x=x, y=y, operation=op)
        for i, v in ((0, a), (1, b), (2, c)):
            self._feed(node, i, v)
        if scale is not None:
            self._feed(node, 'Scale', scale)
        return node

    def mix(self, fac, a, b, blend='MIX', x=None, y=0, clamp=False):
        node = self.n('ShaderNodeMix', x=x, y=y, data_type='RGBA', blend_type=blend, clamp_result=clamp)
        self._feed(node, 0, fac)
        self._feed(node, 6, a)
        self._feed(node, 7, b)
        return node

    def sep(self, vec, x=None, y=0):
        node = self.n('ShaderNodeSeparateXYZ', x=x, y=y)
        self._feed(node, 0, vec)
        return node

    def comb(self, xs, ys, zs, x=None, y=0):
        node = self.n('ShaderNodeCombineXYZ', x=x, y=y)
        for i, v in ((0, xs), (1, ys), (2, zs)):
            self._feed(node, i, v)
        return node

    def ramp(self, fac, stops, interp='LINEAR', x=None, y=0):
        node = self.n('ShaderNodeValToRGB', x=x, y=y)
        node.color_ramp.interpolation = interp
        cr = node.color_ramp
        while len(cr.elements) > 1:
            cr.elements.remove(cr.elements[-1])
        for i, (pos, col) in enumerate(stops):
            e = cr.elements[0] if i == 0 else cr.elements.new(pos)
            e.position = pos
            e.color = (*_hex(col), 1.0) if len(_hex(col)) == 3 else _hex(col)
        self._feed(node, 'Fac', fac)
        return node

    def noise(self, vec, scale=5.0, detail=2.0, rough=0.5, x=None, y=0, dim='3D'):
        node = self.n('ShaderNodeTexNoise', x=x, y=y, noise_dimensions=dim)
        self._feed(node, 'Scale', scale)
        self._feed(node, 'Detail', detail)
        self._feed(node, 'Roughness', rough)
        self._feed(node, 'Vector', vec)
        return node

    def principled(self, **inputs):
        p = self.n('ShaderNodeBsdfPrincipled')
        for k, v in inputs.items():
            name = k.replace('_', ' ')
            if name in p.inputs:
                self._feed(p, name, v)
        out = self.n('ShaderNodeOutputMaterial')
        self.t.links.new(p.outputs[0], out.inputs[0])
        return p

    def emission_shader(self, color, strength):
        e = self.n('ShaderNodeEmission')
        self._feed(e, 'Color', color)
        self._feed(e, 'Strength', strength)
        out = self.n('ShaderNodeOutputMaterial')
        self.t.links.new(e.outputs[0], out.inputs[0])
        return e


def _get(name):
    return bpy.data.materials.get(name)


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def flat(name, color, rough=0.5, metal=0.0, emit=None, emit_str=0.0, alpha=1.0, spec=0.5, coat=0.0):
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    kw = dict(Base_Color=(*_hex(color), 1), Roughness=rough, Metallic=metal, Specular_IOR_Level=spec)
    if emit is not None:
        kw['Emission_Color'] = (*_hex(emit), 1)
        kw['Emission_Strength'] = emit_str
    if alpha < 1:
        kw['Alpha'] = alpha
        m.blend_method = 'BLEND'
    if coat:
        kw['Coat_Weight'] = coat
        kw['Coat_Roughness'] = 0.05
    nt.principled(**kw)
    return m


def emissive(name, color, strength=5.0):
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    nt.emission_shader((*_hex(color), 1), strength)
    return m


def glow_principled(name, color, strength):
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    nt.principled(Base_Color=(0, 0, 0, 1), Emission_Color=(*_hex(color), 1), Emission_Strength=strength)
    return m


def glass(name, tint=(0.6, 0.8, 0.9), rough=0.05):
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    nt.principled(Base_Color=(*_hex(tint), 1), Roughness=rough, Transmission_Weight=1.0, IOR=1.45)
    return m


def facade(name, cw=1.9, ch=1.5, lit=0.55, glow=2.0, base=0x1b1d24, warm=(1.0, 0.5, 0.16), cool=(0.28, 0.58, 1.0),
           win_frac=(0.5, 0.46), glass=0x0e141c, day=0.0, per_object=True, floor_band=True, ground_floor=4.0):
    """Window-grid facade driven by UV (metres). Windows glow for camera & glossy rays only (cheap, low noise).
    day: 0 = night (windows lit), 1 = daytime (no lit windows, glass reflects sky)."""
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    uv = nt.n('ShaderNodeUVMap')
    uv.uv_map = "UVMap"
    s = nt.sep(uv)
    cu = nt.math('DIVIDE', s, cw, x=200, y=200)       # u
    cv = nt.math('DIVIDE', (s, 1), ch, x=200, y=0)    # v (height, metres)
    info = nt.n('ShaderNodeObjectInfo', x=200, y=-200)
    rnd = info.outputs['Random']
    off = nt.math('MULTIPLY', rnd, 13.0, x=400, y=-200)
    cu2 = nt.math('ADD', (cu, 0), (off, 0), x=400, y=200) if per_object else cu
    cv2 = nt.math('ADD', (cv, 0), (off, 0), x=400, y=0) if per_object else cv
    fu = nt.math('FLOOR', (cu2, 0), x=600, y=200)
    fv = nt.math('FLOOR', (cv2, 0), x=600, y=0)
    rid = nt.math('MULTIPLY', rnd, 71.0, x=400, y=-400)
    cell = nt.comb((fu, 0), (fv, 0), (rid, 0), x=800, y=100)
    wn = nt.n('ShaderNodeTexWhiteNoise', x=1000, y=100, noise_dimensions='3D')
    nt.t.links.new(cell.outputs[0], wn.inputs['Vector'])
    wc = nt.sep(wn.outputs['Color'], x=1200, y=100)
    r1, r2, r3 = (wc, 0), (wc, 1), (wc, 2)
    # window mask
    pu = nt.math('SUBTRACT', nt.math('FRACT', (cu2, 0), x=600, y=400), 0.5, x=800, y=400)
    pu = nt.math('ABSOLUTE', (pu, 0), x=1000, y=400)
    mu = nt.math('LESS_THAN', (pu, 0), win_frac[0] / 2, x=1200, y=400)
    pv = nt.math('SUBTRACT', nt.math('FRACT', (cv2, 0), x=600, y=-200), 0.5, x=800, y=-200)
    pv = nt.math('ABSOLUTE', (pv, 0), x=1000, y=-200)
    mv = nt.math('LESS_THAN', (pv, 0), win_frac[1] / 2, x=1200, y=-200)
    mask = nt.math('MULTIPLY', (mu, 0), (mv, 0), x=1400, y=300)
    if ground_floor > 0:  # no windows below world z = ground_floor (storefronts), judged by world height
        geomz = nt.n('ShaderNodeNewGeometry', x=1200, y=600)
        pz = nt.sep(geomz, x=1300, y=600)
        gf = nt.math('GREATER_THAN', (pz, 2), ground_floor, x=1400, y=600)
        mask = nt.math('MULTIPLY', (mask, 0), (gf, 0), x=1500, y=400)
    geom = nt.n('ShaderNodeNewGeometry', x=200, y=-600)
    gn = nt.sep(geom, x=400, y=-600)
    nt.t.links.new(geom.outputs['Normal'], gn.inputs[0])
    az = nt.math('ABSOLUTE', (gn, 2), x=600, y=-600)
    vert = nt.math('LESS_THAN', (az, 0), 0.5, x=800, y=-600)
    mask = nt.math('MULTIPLY', (mask, 0), (vert, 0), x=1600, y=300)
    # lit windows: per-object threshold jitter
    thr = nt.math('MULTIPLY_ADD', rnd, 0.3, 1.0 - lit, x=600, y=-800)
    litm = nt.math('GREATER_THAN', r1, (thr, 0), x=1400, y=-400)
    litm = nt.math('MULTIPLY', (litm, 0), (mask, 0), x=1600, y=-400)
    # tint warm..cool per window, with variety in brightness
    tint = nt.ramp(r2, [(0.0, warm), (0.5, (0.9, 0.88, 0.8)), (1.0, cool)], x=1400, y=-800)
    lp = nt.n('ShaderNodeLightPath', x=1000, y=-1000)
    vis = nt.math('MAXIMUM', (lp, 'Is Camera Ray'), (lp, 'Is Glossy Ray'), x=1200, y=-1000)  # camera or glossy
    vis = nt.math('MULTIPLY_ADD', (vis, 0), 0.97, 0.03, x=1400, y=-1000)
    bright = nt.math('MULTIPLY_ADD', r3, 0.7, 0.25, x=1400, y=-1200)
    night = nt.math('MULTIPLY', litm, glow, x=1800, y=-400)
    night = nt.math('MULTIPLY', (night, 0), (bright, 0), x=2000, y=-400)
    strength = nt.math('MULTIPLY', (night, 0), (vis, 0), x=2200, y=-400)
    # facade base with subtle grime
    pos = nt.n('ShaderNodeNewGeometry', x=200, y=-1400)
    nz = nt.noise(geom, scale=0.12, detail=3.0, rough=0.6, x=600, y=-1400)
    b = _hex(base)
    bcol = nt.ramp(nz, [(0.3, tuple(c * 0.55 for c in b)), (0.7, tuple(c * 1.25 for c in b))], x=800, y=-1400)
    if floor_band:
        # darker slab band at the bottom of each floor
        fb = nt.math('GREATER_THAN', nt.math('FRACT', (cv2, 0), x=1600, y=-200), 0.90, x=1800, y=-200)
        bcol = nt.mix(fb, bcol, (0, 0, 0, 1), x=1000, y=-1400)
        bcol = bcol.outputs[2]
    glasscol = nt.mix(0.2, _hex(glass), tint, x=1800, y=200)
    col = nt.mix(mask, bcol, glasscol, x=2200, y=200)
    strength = nt.math('MULTIPLY_ADD', (strength, 0), 1.0 - day, 0.0, x=2400, y=-400)
    rough = nt.mixf(mask, 0.22, 0.9)  # glass smooth, facade rough (inverted: mask=1 -> glass -> low rough)
    rough = nt.math('SUBTRACT', 1.12, (rough, 0))
    p = nt.principled(Roughness=rough)
    nt._feed(p, 'Base Color', col)
    nt._feed(p, 'Emission Color', tint)
    nt._feed(p, 'Emission Strength', strength)
    return m


def asphalt(name, wet=0.35, base=0x15161a):
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    pos = nt.n('ShaderNodeNewGeometry')
    n = nt.noise(pos, scale=0.35, detail=4.0, rough=0.65)
    n2 = nt.noise(pos, scale=4.0, detail=3.0, rough=0.5)
    b = _hex(base)
    col = nt.ramp(n, [(0.35, tuple(c * 0.7 for c in b)), (0.6, tuple(c * 1.6 for c in b)), (0.75, (0.09, 0.085, 0.08))])
    puddle = nt.ramp(n2, [(0.52, (0, 0, 0)), (0.58, (1, 1, 1))])
    rough = nt.mixf(puddle, 0.75 - 0.45 * wet, 0.04 + 0.1 * (1 - wet))
    p = nt.principled(Roughness=rough)
    nt._feed(p, 'Base Color', col)
    nt._feed(p, 'Specular_IOR_Level', 0.5)
    return m


def organic(name, c1, c2, scale=3.0, rough=0.7, emit=None, emit_str=0.0):
    """Two-tone noise material for foliage, ground, rock, cloth."""
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    pos = nt.n('ShaderNodeNewGeometry')
    n = nt.noise(pos, scale=scale, detail=3.0, rough=0.6)
    col = nt.ramp(n, [(0.35, c1), (0.65, c2)])
    kw = dict(Roughness=rough)
    if emit is not None:
        kw['Emission_Color'] = (*_hex(emit), 1)
        kw['Emission_Strength'] = emit_str
    p = nt.principled(**kw)
    nt._feed(p, 'Base Color', col)
    return m


def per_object(name, colors, rough=0.6, emit_str=0.0, noise_mix=0.0, noise_scale=25.0, metal=0.0):
    """Per-object random colour from a palette — crowds, cars, props. One material, many looks."""
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    info = nt.n('ShaderNodeObjectInfo')
    rnd = info.outputs['Random']
    n = len(colors)
    stops = [(i / max(n - 1, 1), c) for i, c in enumerate(colors)]
    col = nt.ramp(rnd, stops, interp='CONSTANT')
    if noise_mix > 0:
        pos = nt.n('ShaderNodeNewGeometry')
        nz = nt.noise(pos, scale=noise_scale, detail=2.0, rough=0.5)
        shade = nt.ramp(nz, [(0.35, (0.8, 0.8, 0.8)), (0.65, (1.15, 1.15, 1.15))])
        col = nt.mix(1.0, col, shade, blend='MULTIPLY')
    kw = dict(Roughness=rough, Metallic=metal)
    if emit_str > 0:
        kw['Emission_Strength'] = emit_str
    p = nt.principled(**kw)
    nt._feed(p, 'Base Color', col)
    if emit_str > 0:
        nt._feed(p, 'Emission Color', col)
    return m


def screen(name, speed=1.0, c1=(0.1, 0.6, 1.0), c2=(1.0, 0.2, 0.6), strength=3.0, cells=18):
    """Animated holographic screen/billboard: scrolling colour noise, scanlines."""
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    uv = nt.n('ShaderNodeUVMap')
    uv.uv_map = "UVMap"
    mp = nt.n('ShaderNodeMapping')
    nt.t.links.new(uv.outputs[0], mp.inputs['Vector'])
    mp.inputs['Scale'].default_value = (cells, cells * 0.5, 1)
    # Scroll uses seconds. At 24 fps, the legacy 0.02 units/frame becomes
    # 0.48 mapping units/second; this preserves the previous timing and is FPS-safe.
    fc = mp.inputs['Location'].driver_add('default_value', 1)
    fc.driver.type = 'SCRIPTED'
    scroll_units_per_second = 0.02 * float(timeline.FPS) * float(speed)
    fc.driver.expression = f"((frame-1)/{float(timeline.FPS):.8f})*{scroll_units_per_second:.8f}"
    nz = nt.n('ShaderNodeTexNoise')
    nt.t.links.new(mp.outputs[0], nz.inputs['Vector'])
    nz.inputs['Scale'].default_value = 1.0
    nz.inputs['Detail'].default_value = 1.0
    col = nt.ramp(nz, [(0.42, c1), (0.58, c2)], interp='CONSTANT')
    # scanlines
    s = nt.sep(uv)
    sl = nt.math('SINE', nt.math('MULTIPLY', (s, 1), 240.0))
    sl = nt.math('MULTIPLY_ADD', (sl, 0), 0.15, 0.85)
    em = nt.n('ShaderNodeEmission')
    nt._feed(em, 'Color', col)
    nt._feed(em, 'Strength', nt.math('MULTIPLY', (sl, 0), strength))
    out = nt.n('ShaderNodeOutputMaterial')
    nt.t.links.new(em.outputs[0], out.inputs[0])
    return m


def water(name, base=0x0a1a22, rough=0.08, wave_scale=0.4):
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    pos = nt.n('ShaderNodeNewGeometry')
    nz = nt.noise(pos, scale=wave_scale, detail=4.0, rough=0.55)
    bump = nt.n('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    nt._feed(bump, 'Height', nz)
    p = nt.principled(Base_Color=(*_hex(base), 1), Roughness=rough, Coat_Weight=0.6, Coat_Roughness=0.03)
    nt.t.links.new(bump.outputs[0], p.inputs['Normal'])
    return m


def skin_tone(name, tone=0xE8B89A, rough=0.55):
    m = _get(name)
    if m:
        return m
    m = _new(name)
    nt = NT(m)
    nt.principled(Base_Color=(*_hex(tone), 1), Roughness=rough, Subsurface_Weight=0.15,
                  Subsurface_Radius=(0.6, 0.3, 0.2))
    return m
