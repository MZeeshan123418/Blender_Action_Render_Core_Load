"""sets_aerial — the megacity seen from above: towers, traffic lanes, holo-billboards, sea, clouds, moon.
Night (Acts I-II) and green (Act IV) variants. Local origin at the city centre; z=0 is street level."""
import bpy, math, random
from mathutils import Vector
from . import bcommon as bc, geom, city, materials as M, vehicles as V, fx, nature
from . import anim
from film import timeline
D2R = math.pi / 180


def aerial(sc, coll, lights, rng, mt, variant='night', n=420, radius=900, center=(0, 0), green=0.0, z0=0.0, traffic=40, sea=True, seed=0, dark=False):
    rng = random.Random(seed)
    A = dict(towers=[], lanes=[])
    # base plate + sea
    geom.box('base', (radius * 2.4, radius * 2.4, 2.0), (center[0], center[1], z0 - 2.0), mat=M.organic('city_base', 0x090A0C, 0x121418, scale=0.004, rough=0.9), coll=coll)
    if sea:
        geom.box('sea', (6000, 6000, 0.5), (center[0], center[1] + 2600, z0 - 2.4), mat=M.flat('sea', 0x03050a, 0.08, 0.0, coat=1.0), coll=coll)
    # towers in a filled disc, higher near the centre
    towers = city.tower_field(coll, mt, rng, n, 0.0, radius, center[0], center[1], 40, 300, spacing=0, z0=z0,
                              mat=(mt['facade_dark'] if dark else (None if variant == 'night' else mt['facade'])), tiers=True, crown=True)
    for i, (x, y, w, d, h) in enumerate(towers):
        r = math.hypot(x - center[0], y - center[1])
        if r < radius * 0.7:
            em = M.per_object('edge_glow', [0x18E0FF, 0xFF2D95, 0xFFA828, 0x9DFF3A, 0xE8F0FF, 0x3060FF], rough=0.4, emit_str=2.5 if variant == 'night' else 1.2)
            geom.box(f'edge{i}', (w + 0.3, d + 0.3, 0.6), (x, y, z0 + h - 0.7), mat=em, coll=coll)
        if variant == 'green' and green > 0 and rng.random() < green:
            # rooftop forest + hanging gardens
            for k in range(rng.randint(3, 7)):
                nature.tree(coll, rng, x + rng.uniform(-0.38, 0.38) * w, y + rng.uniform(-0.38, 0.38) * d, z0 + h, height=rng.uniform(9, 20), spread=rng.uniform(5.5, 10.0),
                            kind='round', leaf=rng.choice(['a', 'b', 'd']), trunk_r=0.45, detail=0)
            gm = M.organic('green_wall', 0x1E6A2B, 0x4AA04A, scale=0.02, rough=0.9)
            for k in range(rng.randint(1, 4)):
                zz = z0 + h * rng.uniform(0.3, 0.9)
                geom.box(f'terr{i}_{k}', (w * rng.uniform(0.5, 0.95), d * rng.uniform(0.5, 0.95), 1.2), (x, y, zz), mat=gm, coll=coll)
        A['towers'].append((x, y, w, d, h))
    # street glow lines (grid) to suggest roads at night
    if variant in ('night', 'green'):
        sm = M.emissive('street_glow', 0xff9a40 if variant == 'night' else 0xffd070, 0.9 if variant == 'night' else 0.6)
        for g in range(-radius, radius + 1, 90):
            geom.box('rd', (radius * 2.0, 1.6, 0.3), (center[0], center[1] + g, z0 + 0.15), mat=sm, coll=coll)
            geom.box('rd', (1.6, radius * 2.0, 0.3), (center[0] + g, center[1], z0 + 0.15), mat=sm, coll=coll)
    # giant billboards on some tall towers near the centre
    if variant == 'night':
        for i, (x, y, w, d, h) in enumerate(towers[:60]):
            if h > 180 and rng.random() < 0.35:
                side = rng.choice([-1, 1])
                txt = rng.choice(['Helix', 'GREEN', 'SEEDS', 'synth', 'NEO', 'DREAM', 'grow', 'ラーメン', '光'])
                city.billboard(coll, mt, f'abb{i}', x + side * (w / 2 + 0.4), y, z0 + h * rng.uniform(0.45, 0.8), rng.uniform(24, 44), rng.uniform(12, 22), facing=side,
                               screen=mt['screen'] if rng.random() < 0.5 else mt['screen_b'], text=txt if rng.random() < 0.7 else None, color=mt['neon_white'])
    # traffic lanes: straight lanes at various heights; each flyer moves via drivers (deterministic per frame)
    lanes = []
    span = radius * 2.4
    for k in range(traffic):
        ang = rng.choice([0, 90, 45, -45, 15, 75, 165, -15]) * D2R + rng.uniform(-0.04, 0.04)
        z = z0 + rng.uniform(35, 250)
        off = rng.uniform(-radius * 0.6, radius * 0.6)
        speed = rng.uniform(14, 30) * rng.choice([-1, 1])
        f = V.flyer(coll, mt, 0, 0, z, yaw=ang, trail=True if abs(speed) > 18 else rng.random() < 0.5, size=rng.uniform(1.8, 3.2),
                    trail_color=rng.choice([0x30B0FF, 0xFF40A0, 0xFFB060, 0xA0FF70]))
        d = Vector((math.sin(ang), math.cos(ang), 0))
        n = Vector((math.cos(ang), -math.sin(ang), 0))
        base = Vector((center[0], center[1], 0)) + n * off
        ph = rng.random()
        cycles_per_second = abs(speed) / span
        seconds = f'((frame-1)/{float(timeline.effective_fps()):.8f})'
        tp = f'fmod(({seconds})*{cycles_per_second:.8f} + {ph:.3f}, 1.0)' if speed > 0 else f'(1.0 - fmod(({seconds})*{cycles_per_second:.8f} + {ph:.3f}, 1.0))'
        for axis in (0, 1):
            fc = f.driver_add('location', axis)
            fc.driver.type = 'SCRIPTED'
            fc.driver.expression = f'{base[axis]:.1f} + {d[axis]:.4f} * ({tp} * {span:.0f} - {span * 0.5:.0f})'
        # The lane wraps only while the flyer is fully hidden at each endpoint.
        fade = f'max(0,min(1,({tp})/0.07,(1.0-({tp}))/0.07))'
        for axis in range(3):
            fc = f.driver_add('scale', axis); fc.driver.type = 'SCRIPTED'; fc.driver.expression = f'{fade}'
        lanes.append(f)
    A['lanes'] = lanes
    return A


def moon(coll, loc=(-300, 1400, 700), r=60, color=(0.9, 0.92, 1.0), strength=3.0):
    return geom.sphere('moon', r, 16, 10, loc, mat=M.emissive('moon', tuple(int(c * 255) for c in color), strength), coll=coll)


def cloud_deck(coll, z, size=6000, color=(0.55, 0.6, 0.7), alpha=0.85, scale=0.0006, loc=(0, 0)):
    """Broken cloud layer as a large translucent noise-masked plane."""
    m = bpy.data.materials.get('cloud')
    if m is None:
        m = bpy.data.materials.new('cloud')
        m.use_nodes = True
        nt = M.NT(m)
        pos = nt.n('ShaderNodeNewGeometry')
        nz = nt.noise(pos, scale=scale, detail=4.0, rough=0.6)
        a = nt.ramp(nz, [(0.45, (0, 0, 0)), (0.55, (1, 1, 1))])
        p = nt.principled(Base_Color=(*color, 1), Roughness=1.0, Alpha=1.0, Emission_Color=(*color, 1), Emission_Strength=0.15)
        nt._feed(p, 'Alpha', (a, 1))
        m.blend_method = 'BLEND'
    return geom.plane('clouds', size, size, (loc[0], loc[1], z), mat=m, coll=coll)


def holo_whale(coll, x, y, z, size=40.0):
    """Giant translucent koi ('advertising whale') drifting between towers."""
    return V.holo_koi(coll, x, y, z, yaw=0.3, size=size, color=(0.45, 0.9, 1.0), strength=1.6, alpha=0.35)
