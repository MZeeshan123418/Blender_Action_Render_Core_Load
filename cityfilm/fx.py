"""fx — rain, drifting particles (ash/snow/embers/fireflies), steam, smoke, explosions, flashes.
All motion uses simple driver expressions of `frame` (deterministic per frame, no caches)."""
import bpy, math, random
from mathutils import Vector
from . import bcommon as bc, geom
from . import materials as M

TAU = math.tau


def drv(ob, path, expr, index=None):
    fc = ob.driver_add(path) if index is None else ob.driver_add(path, index)
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = expr
    return fc


def rain_mat(name='rain', color=(0.75, 0.85, 1.0), strength=0.35, speed=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = M.NT(m)
    uv = nt.n('ShaderNodeUVMap')
    sep = nt.sep(uv)
    # phase = u*17 + v*1.0 - frame*speed  -> lit window moves down the streak
    off = nt.math('MULTIPLY_ADD', (sep, 0), 17.0, (sep, 1))
    mapping = nt.n('ShaderNodeMapping')
    nt.t.links.new(uv.outputs[0], mapping.inputs['Vector'])
    fc = mapping.inputs['Location'].driver_add('default_value', 1)
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = f'frame*{0.9 * speed:.4f}'
    mp = nt.sep(mapping)
    ph = nt.math('FRACT', nt.math('ADD', (mp, 1), nt.math('MULTIPLY', (mp, 0), 11.0)))
    lit = nt.math('POWER', nt.math('MULTIPLY', ph, 4.0), 3.0)
    out = nt.n('ShaderNodeOutputMaterial')
    tp = nt.n('ShaderNodeBsdfTransparent')
    em = nt.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = strength
    mixs = nt.n('ShaderNodeMixShader')
    nt._feed(mixs, 0, lit)
    nt.t.links.new(tp.outputs[0], mixs.inputs[1])
    nt.t.links.new(em.outputs[0], mixs.inputs[2])
    nt.t.links.new(mixs.outputs[0], out.inputs[0])
    m.blend_method = 'BLEND'
    return m


def rain(coll, box, density=0.07, seed=0, length=(0.25, 0.5), width=0.006, mat=None, wind=(0.06, 0.02)):
    """One static mesh of vertical streaks; animation is in the shader (scrolled phase)."""
    x0, y0, z0, x1, y1, z1 = box
    rng = random.Random(seed)
    n = int((x1 - x0) * (y1 - y0) * (z1 - z0) * density)
    v, f, uvs = [], [], []
    for i in range(n):
        x, y, z = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(z0, z1)
        L = rng.uniform(*length)
        a = rng.uniform(0, TAU)
        dx, dy = math.cos(a) * width, math.sin(a) * width
        wx, wy = wind[0] * L, wind[1] * L
        base = len(v)
        v += [(x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx + wx, y + dy + wy, z + L), (x - dx + wx, y - dy + wy, z + L)]
        f.append((base, base + 1, base + 2, base + 3))
        uvs += [(rng.random(), 0), (rng.random(), 0), (rng.random(), 1), (rng.random(), 1)]
    ob = bc.mesh_obj('rain', v, f, coll, mat or rain_mat(), uvs=uvs)
    ob.visible_shadow = False
    return ob


def drift(coll, mt, name, n, box, size=(0.02, 0.05), speed=0.004, seed=0, mat=None, sway=0.3, f0=0.0, center_z=None):
    """Looping falling/rising particles: z cycles over the box height; x/y sway. Used for ash, snow, embers, fireflies."""
    x0, y0, z0, x1, y1, z1 = box
    rng = random.Random(seed)
    mat = mat or M.flat('flake', 0xEEEEEE, 0.6)
    obs = []
    for i in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        ph = rng.random()
        sp = speed * rng.uniform(0.7, 1.3)
        s = rng.uniform(*size)
        ob = geom.sphere(name, 1, 5, 3, (x, y, z0), scale=(s, s, s * rng.uniform(0.6, 1.5)), mat=mat, coll=coll)
        drv(ob, 'location', f'{x:.3f} + {sway:.3f}*sin(frame*0.031 + {ph * 6.28:.3f})', 0)
        drv(ob, 'location', f'{y:.3f} + {sway:.3f}*cos(frame*0.027 + {ph * 4.1:.3f})', 1)
        drv(ob, 'location', f'{z1:.3f} - {z1 - z0:.3f}*fmod(frame*{sp:.5f} + {ph:.3f}, 1.0)', 2)
        drv(ob, 'scale', f'{s:.4f}*{rng.uniform(0.7, 1.3):.3f}', 0)
        obs.append(ob)
    return obs


def blink(ob, period, phase=0.0, lo=0.05, hi=1.0, axis=2):
    """Pulse an object's scale (light bulbs, drones, antenna tips)."""
    w = TAU / max(period, 0.01)
    drv(ob, 'scale', f'{lo:.3f} + {hi - lo:.3f}*max(0, min(1, (sin(frame*{w:.4f} + {phase:.3f}) + 0.2)*5))', axis)
    return ob


def light_pulse(light_ob, base, period, phase=0.0, lo=0.1):
    d = light_ob.data
    fc = d.driver_add('energy')
    fc.driver.type = 'SCRIPTED'
    w = TAU / max(period, 0.01)
    fc.driver.expression = f'{base:.2f}*({lo:.2f} + {1 - lo:.2f}*max(0, min(1, (sin(frame*{w:.4f} + {phase:.3f}) + 0.3)*3)))'
    return light_ob


def steam(coll, x, y, z, n=5, h=2.5, r0=0.25, speed=0.01, seed=0, color=(0.8, 0.82, 0.85), alpha=0.12):
    m = bpy.data.materials.get(f'steam_{alpha}')
    if m is None:
        m = bpy.data.materials.new(f'steam_{alpha}')
        m.use_nodes = True
        nt = M.NT(m)
        nt.principled(Base_Color=(*color, 1), Roughness=1.0, Alpha=alpha)
        m.blend_method = 'BLEND'
    rng = random.Random(seed)
    for i in range(n):
        ph = rng.random()
        s = r0 * rng.uniform(0.8, 1.3)
        ob = geom.sphere('steam', 1, 7, 5, (x, y, z), scale=(s, s, s), mat=m, coll=coll)
        ox, oy = rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1)
        sp = speed * rng.uniform(0.8, 1.25)
        drv(ob, 'location', f'{x + ox:.3f} + 0.25*fmod(frame*{sp:.5f} + {ph:.3f}, 1.0)*sin(frame*0.02 + {ph:.2f})', 0)
        drv(ob, 'location', f'{y + oy:.3f} + 0.25*fmod(frame*{sp:.5f} + {ph:.3f}, 1.0)*cos(frame*0.02 + {ph:.2f})', 1)
        drv(ob, 'location', f'{z:.3f} + {h:.3f}*fmod(frame*{sp:.5f} + {ph:.3f}, 1.0)', 2)
        drv(ob, 'scale', f'{s:.3f}*(1.0 + 2.0*fmod(frame*{sp:.5f} + {ph:.3f}, 1.0))', 0)
        drv(ob, 'scale', f'{s:.3f}*(1.0 + 2.0*fmod(frame*{sp:.5f} + {ph:.3f}, 1.0))', 1)
        ob.visible_shadow = False


def fireball(coll, lights, mt, center, r=6.0, f=1.0, dur=18, color=(1.0, 0.55, 0.15), light_power=20000):
    """Explosion at frame f: emissive sphere scaling up then fading (keyed), point light flash, smoke puffs."""
    m = bpy.data.materials.new('fire')
    m.use_nodes = True
    nt = M.NT(m)
    e = nt.emission_shader((*color, 1), 1.0)
    fl = nt.n('ShaderNodeBlackbody'); fl.inputs['Temperature'].default_value = 2500
    nt._feed(e, 'Color', fl)
    ob = geom.sphere('fireball', 1, 10, 7, center, mat=m, coll=coll)
    ob.visible_shadow = False
    for fr, sc, st in ((f - 1, 0.01, 0.0), (f + 2, 0.6, 60.0), (f + dur * 0.4, 1.0, 18.0), (f + dur, 1.3, 0.0)):
        ob.scale = (r * sc, r * sc, r * sc)
        ob.keyframe_insert('scale', frame=fr)
        e.inputs['Strength'].default_value = st
        e.inputs['Strength'].keyframe_insert('default_value', frame=fr)
    L = bc.point_light('flash', lights, center, (1.0, 0.7, 0.4), 0, r)
    for fr, p in ((f - 1, 0.0), (f + 1, light_power), (f + dur * 0.5, light_power * 0.2), (f + dur, 0.0)):
        L.data.energy = p
        L.data.keyframe_insert('energy', frame=fr)
    sm = bpy.data.materials.get('smoke')
    if sm is None:
        sm = bpy.data.materials.new('smoke'); sm.use_nodes = True
        M.NT(sm).principled(Base_Color=(0.05, 0.045, 0.04, 1), Roughness=1.0, Alpha=0.55)
        sm.blend_method = 'BLEND'
    for i in range(5):
        a = TAU * i / 5
        s = geom.sphere('smoke', 1, 7, 5, (center[0] + math.cos(a) * r * 0.3, center[1] + math.sin(a) * r * 0.3, center[2]), mat=sm, coll=coll)
        s.visible_shadow = False
        for fr, sc, z in ((f + 1, 0.05, 0.0), (f + dur * 1.5, 1.3, r * 1.6), (f + dur * 3, 2.2, r * 3.5)):
            s.scale = (r * sc * 0.8, r * sc * 0.8, r * sc * 0.6)
            s.location = (center[0] + math.cos(a) * r * 0.4 * sc, center[1] + math.sin(a) * r * 0.4 * sc, center[2] + z)
            s.keyframe_insert('scale', frame=fr); s.keyframe_insert('location', frame=fr)
    return ob


def lance(coll, mt, top, bottom, width=0.8, f=1.0, dur=10, color=(0.85, 0.92, 1.0)):
    """Orbital beam: emissive cylinder appearing at frame f, fading over dur frames."""
    m = bpy.data.materials.new('lance'); m.use_nodes = True
    nt = M.NT(m)
    e = nt.emission_shader((*color, 1), 0.0)
    top, bottom = Vector(top), Vector(bottom)
    d = bottom - top
    ob = geom.cyl('lance', width, d.length, 8, loc=top, mat=m, coll=coll)
    ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = d.to_track_quat('Z', 'Y')
    ob.visible_shadow = False
    for fr, st in ((f - 3, 0.0), (f - 2, 40.0), (f + dur, 30.0), (f + dur + 4, 0.0)):
        e.inputs['Strength'].default_value = st
        e.inputs['Strength'].keyframe_insert('default_value', frame=fr)
    return ob
