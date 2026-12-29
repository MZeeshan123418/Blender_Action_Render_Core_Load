"""vehicles — cars, flyers, drones, trains/trams, holo-koi, lanterns. Each vehicle is a root Empty with parts;
motion helpers keyframe the root along a Path. Vehicles are built at the origin facing +Y."""
import bpy, math, random
from mathutils import Vector
from . import bcommon as bc, geom, anim
from . import materials as M
from film import timeline

TAU = math.tau
D2R = math.pi / 180


def _group(coll, name, x, y, z, yaw, parts):
    root = bc.empty(name, coll, (x, y, z), 0.5, 'PLAIN_AXES')
    root.rotation_euler = (0, 0, yaw)
    for p in parts:
        p.parent = root   # identity parent-inverse: children built at origin
    return root


def car(coll, mt, x=0, y=0, z=0, yaw=0.0, color=None, kind='sedan', glow=False, rng=None):
    rng = rng or random
    col = color or rng.choice([0xB8302A, 0x2A4A8A, 0x888888, 0x1A1A1A, 0xC8C0A8, 0x3A7A5A, 0x6A2A7A])
    bm = M.flat(f'car_{col:06x}', col, 0.35, 0.6, coat=0.8)
    L, W = (4.4, 1.9) if kind == 'sedan' else (5.2, 2.1) if kind == 'van' else (2.6, 1.6)
    h = 1.9 if kind == 'van' else 1.35
    P = []
    P.append(geom.box('car', (W, L, h * 0.55), (0, 0, 0.35), mat=bm, coll=coll, bevel=0.08))
    P.append(geom.box('cab', (W * 0.9, L * (0.55 if kind != 'van' else 0.8), h * 0.45), (0, 0, 0.33 + h * 0.55), mat=M.flat('car_glass', 0x0a1418, 0.08), coll=coll, bevel=0.06))
    wheels = []
    for sf in (-1.6, 1.6):
        for sr in (-0.85, 0.85):
            wheels.append(geom.cyl('wheel', 0.34, 0.25, 10, loc=(sr, sf, 0.34), rot=(D2R * 90, 0, 0), mat=M.flat('tyre', 0x101010, 0.9), coll=coll, pivot='center'))
    P += wheels
    for sr in (-0.6, 0.6):
        P.append(geom.box('hl', (0.3, 0.06, 0.14), (sr, L / 2, 0.75), mat=mt['neon_white'], coll=coll))
        P.append(geom.box('tl', (0.3, 0.06, 0.12), (sr, -L / 2, 0.8), mat=mt['neon_red'], coll=coll))
    if glow:
        P.append(geom.box('ug', (W * 0.8, L * 0.8, 0.03), (0, 0, 0.2), mat=mt['neon_cyan'], coll=coll))
    return _group(coll, 'car', x, y, z, yaw, P)


def spin_wheels(root, speed, f0, f1):
    for w in [c for c in root.children if c.name.startswith('wheel')]:
        for f in range(int(f0), int(f1) + 1, 4):
            w.rotation_euler = (D2R * 90, -speed * ((f - f0) / timeline.effective_fps()) / 0.34, 0)
            w.keyframe_insert('rotation_euler', frame=f)


def flyer(coll, mt, x=0, y=0, z=0, yaw=0.0, color=None, rng=None, trail=False, size=1.0, trail_color=0x30B0FF):
    rng = rng or random
    col = color or rng.choice([0xD8D8E0, 0x2A2A30, 0x8A1A2A, 0x1A3A6A, 0xCAA23A])
    bm = M.flat(f'fly_{col:06x}', col, 0.3, 0.7, coat=0.6)
    P = [geom.sphere('flyer', 1, 12, 8, (0, 0, 0), scale=(1.0 * size, 2.4 * size, 0.55 * size), mat=bm, coll=coll),
         geom.sphere('fcanopy', 1, 10, 6, (0, 0.3 * size, 0.35 * size), scale=(0.7 * size, 1.1 * size, 0.4 * size), mat=M.flat('car_glass', 0x0a1418, 0.08), coll=coll),
         geom.box('thruster', (1.6 * size, 0.2 * size, 0.3 * size), (0, -2.3 * size, 0), mat=mt['neon_cyan'], coll=coll),
         geom.box('fl', (1.2 * size, 0.1 * size, 0.1 * size), (0, 2.3 * size, 0), mat=mt['neon_white'], coll=coll)]
    if trail:
        t = geom.box('trail', (0.25 * size, 9 * size, 0.1 * size), (0, -6.5 * size, 0), mat=M.emissive('trail_' + hex(trail_color), trail_color, 6), coll=coll)
        t.visible_shadow = False
        P.append(t)
    return _group(coll, 'flyer', x, y, z, yaw, P)


def drone(coll, mt, x=0, y=0, z=0, yaw=0.0, color=None, size=1.0, blink=True):
    from . import fx
    bm = M.flat('drone_body', 0x1a1c22, 0.4, 0.8)
    P = [geom.sphere('drone', 1, 8, 5, (0, 0, 0), scale=(0.25 * size, 0.35 * size, 0.1 * size), mat=bm, coll=coll)]
    for i in range(4):
        a = TAU * i / 4 + 0.785
        P.append(geom.cyl('arm', 0.02 * size, 0.45 * size, 4, loc=(0, 0, 0), rot=(D2R * 90, 0, a), mat=bm, coll=coll))
        P.append(geom.cyl('rot', 0.16 * size, 0.012 * size, 8, loc=(math.sin(a) * 0.5 * size, math.cos(a) * 0.5 * size, 0.03 * size),
                          mat=M.flat('rotor', 0x333333, 0.5), coll=coll))
    lt = geom.sphere('dled', 0.04 * size, 5, 3, (0, 0, -0.08 * size), mat=(mt['neon_red'] if color is None else color), coll=coll)
    if blink:
        fx.blink(lt, 1.25, random.random())
    P.append(lt)
    return _group(coll, 'drone', x, y, z, yaw, P)


def train(coll, mt, x=0, y=0, z=0, yaw=0.0, n=4, car_len=14.0, w=3.0, h=3.4, gap=0.3, color=0x2A3A5A, lit=True):
    cm = M.flat(f'train_{color:06x}', color, 0.4, 0.6, coat=0.5)
    fm = bpy.data.materials.get('train_win') or M.facade('train_win', cw=1.8, ch=1.2, lit=0.85 if lit else 0.0, glow=3.0, warm=(1.0, 0.9, 0.7),
                                                          cool=(0.7, 0.85, 1.0), base=0x0c0d10, win_frac=(0.7, 0.5))
    P = []
    for i in range(n):
        cy = i * (car_len + gap)
        P += [geom.box('tcar', (w, car_len, h), (0, cy, 0), mat=cm, coll=coll, bevel=0.08),
              geom.box('twin', (w + 0.06, car_len - 1.5, 1.0), (0, cy, 1.4), mat=fm, coll=coll),
              geom.box('troof', (w - 0.4, car_len - 0.2, 0.2), (0, cy, h), mat=cm, coll=coll)]
    P.append(geom.box('tlight', (w * 0.6, 0.1, 0.2), (0, -car_len / 2, 0.6), mat=mt['neon_white'], coll=coll))
    return _group(coll, 'train', x, y, z, yaw, P)


def rail(coll, mt, x0, y0, x1, y1, z, w=6.0, piers=True, pier_every=40):
    d = Vector((x1 - x0, y1 - y0, 0))
    L = d.length
    yaw = math.atan2(d.x, d.y)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = Vector((math.cos(yaw), math.sin(yaw), 0))
    geom.box('deck', (w, L, 1.2), (cx, cy, z), rot=(0, 0, yaw), mat=mt['concrete'], coll=coll, bevel=0.05)
    for s in (-1, 1):
        geom.box('edge', (0.25, L, 1.6), (cx + r.x * s * w / 2, cy + r.y * s * w / 2, z), rot=(0, 0, yaw), mat=mt['concrete'], coll=coll)
    if piers:
        n = max(1, int(L / pier_every))
        for i in range(n + 1):
            t = i / n
            px, py = x0 + d.x * t, y0 + d.y * t
            geom.box('pier', (2.2, 2.2, z), (px, py, 0), rot=(0, 0, yaw), mat=mt['concrete'], coll=coll, bevel=0.08)
            geom.box('pier_cap', (w * 0.9, 1.4, 1.0), (px, py, z - 1.0), rot=(0, 0, yaw), mat=mt['concrete'], coll=coll)


def holo_koi(coll, x=0, y=0, z=0, yaw=0.0, size=3.0, color=(0.4, 0.85, 1.0), strength=3.0, alpha=0.7, ph=0.0):
    from . import fx
    key = f'koi_{color[0]:.2f}_{color[1]:.2f}_{color[2]:.2f}'
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        nt = M.NT(m)
        tp = nt.n('ShaderNodeBsdfTransparent')
        em = nt.n('ShaderNodeEmission')
        em.inputs['Color'].default_value = (*color, 1)
        em.inputs['Strength'].default_value = strength
        mx = nt.n('ShaderNodeMixShader')
        mx.inputs[0].default_value = alpha
        nt.t.links.new(tp.outputs[0], mx.inputs[1])
        nt.t.links.new(em.outputs[0], mx.inputs[2])
        out = nt.n('ShaderNodeOutputMaterial')
        nt.t.links.new(mx.outputs[0], out.inputs[0])
        m.blend_method = 'BLEND'
    tail = geom.sphere('koi_t', 1, 8, 5, (0, -1.25 * size, 0), scale=(0.5 * size, 0.6 * size, 0.08 * size), mat=m, coll=coll)
    fx.drv(tail, 'rotation_euler', f'0.35*sin(((frame-1)/{timeline.effective_fps():.6f})*4.32 + {ph:.2f})', 2)
    tail.visible_shadow = False
    P = [geom.sphere('koi', 1, 10, 7, (0, 0, 0), scale=(0.35 * size, 1.0 * size, 0.22 * size), mat=m, coll=coll), tail]
    for s in (-1, 1):
        P.append(geom.sphere('koi_f', 1, 6, 4, (s * 0.4 * size, 0.2 * size, -0.1 * size), scale=(0.35 * size, 0.2 * size, 0.05 * size), rot=(0, 0, s * 0.6), mat=m, coll=coll))
    for p in P:
        p.visible_shadow = False
    return _group(coll, 'koi', x, y, z, yaw, P)


def lantern(coll, x, y, z, color=None, size=0.4, rise=1.5, ph=None,
            duration=12.0, ceiling_z=None, wind=(0.12, -0.05), response_time=0.8,
            launch_frame=1):
    """Finite buoyant-lantern trajectory in metres/seconds.

    rise is terminal vertical speed (m/s); wind is horizontal velocity (m/s).
    The object fades before its lifetime/ceiling boundary and never rises forever.
    This is a deterministic kinematic approximation, not a rigid-body/fluid solve.
    """
    from . import fx
    m = M.emissive('lantern', 0xffb060, 8) if color is None else color
    ob = geom.box('lantern', (size, size, size * 1.2), (x, y, z), mat=m, coll=coll, pivot='center')
    ob.visible_shadow = False
    ph = random.random() if ph is None else ph
    fps = timeline.effective_fps()
    life = max(0.25, float(duration))
    fade = min(1.5, life * 0.18)
    tau = max(0.05, float(response_time))
    wx, wy = float(wind[0]), float(wind[1])
    vz = max(0.0, float(rise))
    # Exponential approach to terminal rise speed; all terms are in seconds.
    texpr = f'max(0, (frame-{int(launch_frame)})/{fps:.6f})'
    zexpr = f'({z:.3f} + {vz:.4f}*({texpr} - {tau:.3f}*(1-exp(-{texpr}/{tau:.3f}))))'
    if ceiling_z is not None:
        zexpr = f'min({float(ceiling_z):.3f}, {zexpr})'
    fx.drv(ob, 'location', f'{x:.3f} + {wx:.4f}*{texpr} + 0.08*sin({texpr}*0.9+{ph:.3f})', 0)
    fx.drv(ob, 'location', f'{y:.3f} + {wy:.4f}*{texpr} + 0.07*cos({texpr}*0.7+{ph*1.7:.3f})', 1)
    fx.drv(ob, 'location', zexpr, 2)
    age = texpr
    envelope = f'max(0,min(1,{age}/{fade:.4f},({life:.4f}-{age})/{fade:.4f}))'
    if ceiling_z is not None and vz > 1e-6:
        # Fade on approach to the declared ceiling, before the position clamps.
        rise_limit = max(0.1, (float(ceiling_z) - float(z)) / vz)
        envelope = f'({envelope})*max(0,min(1,({rise_limit:.4f}-{age})/{fade:.4f}))'
    fx.drv(ob, 'scale', f'{size:.4f}*{envelope}', 0)
    fx.drv(ob, 'scale', f'{size:.4f}*{envelope}', 1)
    fx.drv(ob, 'scale', f'{size*1.2:.4f}*{envelope}', 2)
    return ob


def move(root, path, speed, f0, f1, offset=0.0, step=1, bank=0.0, pitch=0.0):
    """Keyframe root along path at speed (m/s) with per-frame keys."""
    for f in range(int(f0), int(f1) + 1, step):
        t = (f - f0) / timeline.effective_fps()
        s = offset + speed * t
        p, yaw = path.at(s, end_behavior='exit')
        root.location = p
        root.rotation_euler = (pitch, bank * math.sin(t * 1.68), yaw)
        root.keyframe_insert('location', frame=f)
        root.keyframe_insert('rotation_euler', frame=f)


def bob(root, x, y, z, amp=0.3, w=0.48, ph=0.0):
    from . import fx
    fx.drv(root, 'location', f'{x:.2f} + {amp:.2f}*sin(((frame-1)/{timeline.effective_fps():.6f})*{w:.4f} + {ph:.2f})', 2)
