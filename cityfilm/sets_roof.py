"""sets_roof — rooftop garden 41 (local z=0 is the roof deck). States: alive (night), burnt, ruin (dawn), restored (dusk).
Returns anchors: crates, hatch, lamp posts, clothesline, scarecrow, bench, edges (for camera and actors)."""
import bpy, math, random
from mathutils import Vector
from . import bcommon as bc, geom, city, materials as M, nature, vehicles as V, fx, anim
from . import assets as A
from film import timeline
D2R = math.pi / 180


def roof(sc, coll, lights, rng, mt, state='alive', size=(26, 20), city_radius=520, seed=21, skyline=True, lush=1.0):
    sx, sy = size
    RA = dict(crates=[], hatch=(7.5, -6.0), lamps=[], line=None, scarecrow=(-5.0, 6.5), bench=(4.5, 7.0), edges=dict(n=(0, sy / 2 - 0.6), s=(0, -sy / 2 + 0.6), e=(sx / 2 - 0.6, 0), w=(-sx / 2 + 0.6, 0)))
    zc = -130.0   # the roof sits 130 m above the street
    # deck + parapet
    deck = (mt['wood'] if state != 'restored' else (A.pbr('wood_green', 'brown_planks_03', uv_scale=2.6, tint=(0.62, 0.82, 0.55)) or mt['wood']))
    geom.box('deck', (sx, sy, 0.6), (0, 0, -0.6), mat=deck, coll=coll)
    for (cx, cy, w, d) in ((0, sy / 2 - 0.2, sx, 0.4), (0, -sy / 2 + 0.2, sx, 0.4), (sx / 2 - 0.2, 0, 0.4, sy), (-sx / 2 + 0.2, 0, 0.4, sy)):
        geom.box('parapet', (w, d, 1.1), (cx, cy, 0), mat=mt['concrete'], coll=coll, bevel=0.03)
    # the building below
    geom.box('below', (sx, sy, 126), (0, 0, -127.6), mat=mt['facade'] if state != 'ruin' else mt['facade_dark'], coll=coll)
    # hatch / stair house
    hx, hy = RA['hatch']
    geom.box('stairhouse', (2.6, 2.6, 2.5), (hx, hy, 0), mat=mt['concrete_lt'], coll=coll, bevel=0.04)
    geom.box('hatch_door', (0.08, 1.0, 2.0), (hx - 1.34, hy, 1.0), rot=(0, 0, 0), mat=mt['rust'], coll=coll, pivot='center')
    RA['door'] = (hx - 1.6, hy)
    # crates with plants (rows), a tarp canopy on poles, clothesline, scarecrow, water tank, bench, stool
    if state == 'alive':
        for row in range(2):
            for i in range(5):
                x, y = -8.5 + i * 1.55, 1.0 + row * 1.4
                geom.box('crate', (1.4, 1.1, 0.55), (x, y, 0), rot=(0, 0, rng.uniform(-0.08, 0.08)), mat=mt['wood'], coll=coll, bevel=0.02)
                geom.box('soil', (1.3, 1.0, 0.06), (x, y, 0.52), mat=M.organic('dirt', 0x2a1d12, 0x3a2a18, scale=9.0), coll=coll)
                for k in range(3):
                    nature.tomato(coll, mt, rng, x + rng.uniform(-0.45, 0.45), y + rng.uniform(-0.3, 0.3), 0.55, h=0.75)
                RA['crates'].append((x, y, 0.55))
        for i in range(3):
            x, y = -3.0 + i * 1.6, 5.5
            geom.box('crate', (1.4, 1.1, 0.5), (x, y, 0), mat=mt['wood'], coll=coll, bevel=0.02)
            nature.grow_tray(coll, mt, x, y, 0.5, w=1.3, d=0.9, n=14)
            RA['crates'].append((x, y, 0.5))
    elif state == 'burnt':
        for i in range(9):
            x, y = rng.uniform(-9.5, -1.5), rng.uniform(0.2, 3.0)
            geom.box('crate', (1.4, 1.1, 0.4), (x, y, 0), rot=(rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0, 3)), mat=M.organic('char', 0x0a0908, 0x1a1612, scale=4.0, rough=1.0), coll=coll)
    elif state == 'ruin':
        for i in range(6):
            x, y = rng.uniform(-9.0, 1.0), rng.uniform(0.0, 6.5)
            geom.box('crate', (1.4, 1.1, 0.4), (x, y, 0), rot=(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, 3)), mat=M.organic('char', 0x14100c, 0x2a2418, scale=4.0, rough=1.0), coll=coll)
            geom.box('soil', (1.25, 0.95, 0.08), (x, y, 0.4), mat=M.organic('dirt_wet', 0x1e150e, 0x2c2014, scale=9.0), coll=coll)
            if rng.random() < 0.5:
                nature.bush(coll, rng, x, y, 0.45, r=0.35, leaf='b', n=2)
        RA['crates'] = [(-4.2, 1.9, 0.45), (-5.8, 1.0, 0.45), (-2.6, 2.8, 0.45)]
    else:  # restored
        for row in range(3):
            for i in range(6):
                x, y = -10.0 + i * 1.9, -0.5 + row * 2.0
                geom.box('bed', (1.7, 1.5, 0.5), (x, y, 0), mat=mt['wood'], coll=coll, bevel=0.02)
                geom.box('soil', (1.6, 1.4, 0.06), (x, y, 0.5), mat=M.organic('dirt', 0x2a1d12, 0x3a2a18, scale=9.0), coll=coll)
                for k in range(rng.randint(2, 4)):
                    nature.tomato(coll, mt, rng, x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.5, 0.5), 0.55, h=rng.uniform(0.8, 1.3))
                RA['crates'].append((x, y, 0.55))
        for (x, y, h, sp) in ((-11.5, 7.5, 5.5, 2.8), (10.5, 6.5, 6.5, 3.2), (-11.0, -7.5, 4.5, 2.4), (11.0, -6.0, 5.0, 2.6)):
            nature.tree(coll, rng, x, y, 0.0, height=h, spread=sp, kind='round', leaf=rng.choice(['a', 'b', 'd']), trunk_r=0.18)
        for (x, y) in ((-12.0, 1.0), (12.0, 2.0), (-1.0, 9.0), (1.5, -8.5), (-6.5, -7.5)):
            nature.bush(coll, rng, x, y, 0.0, r=0.9, leaf=rng.choice(['a', 'b', 'd']))
            if rng.random() < 0.6:
                nature.bush(coll, rng, x + 0.4, y - 0.5, 0.0, r=0.5, leaf='bloom')
    # tarp canopy over crates (alive/restored)
    if state in ('alive', 'restored'):
        for (px, py) in ((-9.2, 0.2), (-2.0, 0.2), (-9.2, 3.3), (-2.0, 3.3)):
            geom.cyl('pole', 0.04, 2.6, 6, loc=(px, py, 0), mat=mt['metal'], coll=coll)
        geom.box('tarp', (8.0, 4.2, 0.04), (-5.6, 1.75, 2.55), rot=(0.12, 0.05, 0), mat=mt['tarp'], coll=coll)
    # clothesline (alive); burnt (burnt); restored
    if state == 'alive' or state == 'restored':
        p0, p1 = (3.0, 5.5, 2.2), (9.0, 5.5, 2.2)
        for p in (p0, p1):
            geom.cyl('lpole', 0.04, 2.3, 6, loc=(p[0], p[1], 0), mat=mt['metal'], coll=coll)
        geom.bezier_tube('line', [p0, ((p0[0] + p1[0]) / 2, 5.5, 2.0), p1], 0.006, mt['metal'], coll)
        cols = [0xE8E0D0, 0x5A7A9A, 0xC85A4A, 0x3A5A3A, 0xD8B060]
        for i in range(5):
            x = p0[0] + 0.6 + i * 1.1
            geom.box('cloth', (0.5, 0.03, 0.7), (x, 5.5, 1.62), rot=(0, 0, rng.uniform(-0.1, 0.1)), mat=M.flat(f'cloth_{cols[i]:06x}', cols[i], 0.9), coll=coll, pivot='center')
        RA['line'] = (p0, p1)
    # scarecrow
    sx0, sy0 = RA['scarecrow']
    if state != 'ruin':
        geom.cyl('sc_pole', 0.05, 2.1, 6, loc=(sx0, sy0, 0), mat=mt['wood'], coll=coll)
        geom.box('sc_arm', (1.6, 0.06, 0.06), (sx0, sy0, 1.55), mat=mt['wood'], coll=coll, pivot='center')
        geom.box('sc_body', (0.6, 0.3, 0.8), (sx0, sy0, 0.9), mat=M.flat('sc_body', 0x4a3a2a if state != 'burnt' else 0x100c08, 0.9), coll=coll, pivot='center')
        geom.sphere('sc_head', 0.22, 8, 6, (sx0, sy0, 1.85), mat=M.organic('sc_head', 0x9a8a60, 0xb0a070, scale=3.0), coll=coll)
        geom.cyl('sc_hat', 0.4, 0.18, 10, loc=(sx0, sy0, 1.98), rot=(0.15, 0, 0), mat=M.flat('sc_hat', 0x6a5a3a, 0.9), coll=coll)
    # water tank + bench + stool
    geom.cyl('tank', 1.1, 2.0, 14, loc=(11.0, -8.5, 1.6), mat=mt['rust'], coll=coll)
    for a in (0, 2.1, 4.2):
        geom.cyl('tank_leg', 0.08, 1.6, 5, loc=(11.0 + 0.9 * math.cos(a), -8.5 + 0.9 * math.sin(a), 0), mat=mt['metal'], coll=coll)
    if state != 'burnt':
        city.bench(coll, mt, RA['bench'][0], RA['bench'][1], rot=0.0)
    if state == 'alive' or state == 'restored':
        geom.cyl('stool', 0.18, 0.45, 8, loc=(-6.2, 0.2, 0), mat=mt['wood'], coll=coll)
    # grow lamps: warm bulbs on low poles between crates; string lights on the parapet (alive/restored)
    if state == 'alive' or state == 'restored':
        for i in range(4):
            x, y = -9.0 + i * 2.3, 2.4
            geom.cyl('lp', 0.025, 2.2, 5, loc=(x, y, 0), mat=mt['metal'], coll=coll)
            geom.box('lampbar', (0.6, 0.12, 0.08), (x, y, 2.15), mat=mt['lamp_warm'], coll=coll)
            L = bc.point_light('grow_l', lights, (x, y, 1.9), (1.0, 0.72, 0.42), 220, 0.3)
            L.data.use_shadow = (i == 1)
            RA['lamps'].append((x, y))
        # string lights along the north parapet
        for i in range(14):
            x = -11 + i * 1.7
            z = 2.4 - 0.35 * abs(math.sin(i * 0.9))
            geom.sphere('sbulb', 0.06, 5, 3, (x, sy / 2 - 0.5, z), mat=mt['lamp_warm'], coll=coll)
        geom.bezier_tube('scord', [(-12, sy / 2 - 0.5, 2.5), (0, sy / 2 - 0.5, 2.0), (12, sy / 2 - 0.5, 2.5)], 0.004, mt['metal'], coll)
    if state == 'burnt':
        for i in range(4):
            x, y = -9.0 + i * 2.3, 2.4
            geom.cyl('lp', 0.025, 2.2, 5, loc=(x, y, 0), rot=(0.4 * (i - 1), 0.2, 0), mat=mt['rust'], coll=coll)
    # surrounding skyline
    if skyline:
        rng2 = random.Random(seed)
        near = city.tower_field(coll, mt, rng2, 70, 34, 150, 0, 0, 160, 360, z0=zc, mat=mt['facade'], tiers=True, crown=True)
        far = city.tower_field(coll, mt, rng2, 160, 150, city_radius, 0, 0, 60, 220, z0=zc, mat=mt['facade_far'], tiers=False, crown=False)
        for i, (x, y, w, d, h) in enumerate(near[:25]):
            if rng2.random() < 0.5:
                side = rng2.choice([-1, 1])
                city.billboard(coll, mt, f'rb{i}', x + side * (w / 2 + 0.3), y, zc + h * rng2.uniform(0.5, 0.9), rng.uniform(10, 22), rng.uniform(6, 12), facing=side,
                               screen=mt['screen'] if rng2.random() < 0.5 else mt['screen_b'], text=None if rng2.random() < 0.6 else rng2.choice(['Helix', 'NEO', 'GREEN', 'synth']), color=mt['neon_white'])
        # sky traffic lanes between towers
        for k in range(9):
            ang = rng2.choice([0, 90, 45, -45]) * D2R
            z = rng2.uniform(-60, 160)
            f = V.flyer(coll, mt, 0, 0, z, yaw=ang, trail=True, size=rng2.uniform(2.2, 3.5), trail_color=rng2.choice([0x30B0FF, 0xFF40A0, 0xFFB060]))
            d = Vector((math.sin(ang), math.cos(ang), 0))
            n = Vector((math.cos(ang), -math.sin(ang), 0))
            base = n * rng2.uniform(-120, 120)
            cycles_per_frame = rng2.uniform(0.0015, 0.003)
            cycles_per_second = cycles_per_frame * float(timeline.effective_fps())
            ph = rng2.random()
            seconds = f'((frame-1)/{float(timeline.effective_fps()):.8f})'
            phase = f'fmod(({seconds})*{cycles_per_second:.7f}+{ph:.3f},1.0)'
            for axis in (0, 1):
                fc = f.driver_add('location', axis)
                fc.driver.type = 'SCRIPTED'
                fc.driver.expression = f'{base[axis]:.1f} + {d[axis]:.4f} * (({phase}) * 500 - 250)'
            fade = f'max(0,min(1,({phase})/0.07,(1.0-({phase}))/0.07))'
            for axis in range(3):
                fc = f.driver_add('scale', axis); fc.driver.type = 'SCRIPTED'; fc.driver.expression = fade
    return RA


def props(coll, mt, kind):
    """Hero props with origin at the grip point."""
    if kind == 'tin':
        root = bc.empty('tin', coll, (0, 0, 0), 0.05)
        body = geom.box('tin_b', (0.09, 0.065, 0.035), (0, 0, -0.03), mat=M.flat('tin_metal', 0x8A7A4A, 0.35, 0.9), coll=coll, pivot='center', bevel=0.004)
        lid = geom.box('tin_lid', (0.092, 0.067, 0.006), (0, 0, -0.014), mat=M.flat('tin_metal2', 0x9A8A5A, 0.3, 0.9), coll=coll, pivot='center')
        cord = geom.cyl('cord', 0.003, 0.26, 4, loc=(0, 0, 0.1), mat=M.flat('cord', 0x2a1a10, 0.9), coll=coll)
        for o in (body, lid, cord):
            o.parent = root
        return root
    if kind == 'can':
        root = bc.empty('can', coll, (0, 0, 0), 0.1)
        b = geom.cyl('can_b', 0.09, 0.2, 10, loc=(0, 0, -0.2), mat=M.flat('can_metal', 0x3A7A5A, 0.4, 0.5), coll=coll)
        h = geom.cyl('can_h', 0.012, 0.2, 5, loc=(0.08, 0, -0.1), rot=(0, D2R * 60, 0), mat=M.flat('can_metal', 0x3A7A5A, 0.4, 0.5), coll=coll, pivot='center')
        s = geom.cyl_between('spout', (0.08, 0, -0.06), (0.3, 0, 0.05), 0.012, 0.02, 6, M.flat('can_metal', 0x3A7A5A, 0.4, 0.5), coll)
        for o in (b, h, s):
            o.parent = root
        return root
    if kind == 'trowel':
        root = bc.empty('trowel', coll, (0, 0, 0), 0.05)
        h = geom.cyl('tr_h', 0.014, 0.11, 6, loc=(0, 0, -0.11), mat=mt['wood'], coll=coll)
        b = geom.box('tr_b', (0.07, 0.012, 0.16), (0, 0, -0.19), mat=M.flat('trowel_metal', 0x6A6A70, 0.3, 0.9), coll=coll, pivot='center')
        for o in (h, b):
            o.parent = root
        return root
    if kind == 'pot':
        # Paper seedling pot; local origin is the grip point at the rim.
        root = bc.empty('paper_pot', coll, (0, 0, 0), 0.08)
        paper = M.flat('paper_pot_m', 0x9A7650, 0.95)
        rim = M.flat('paper_pot_rim_m', 0xB38A5A, 0.9)
        soil = M.flat('paper_pot_soil_m', 0x493321, 0.98)
        leaf = M.flat('paper_pot_leaf_m', 0x397A32, 0.85)
        body = geom.cyl('paper_pot_body', 0.075, 0.14, 8, r_top=0.105,
                        loc=(0, 0, -0.12), mat=paper, coll=coll, pivot='center')
        lip = geom.cyl('paper_pot_lip', 0.108, 0.012, 8,
                       loc=(0, 0, -0.05), mat=rim, coll=coll, pivot='center')
        dirt = geom.cyl('paper_pot_dirt', 0.078, 0.006, 10,
                        loc=(0, 0, -0.043), mat=soil, coll=coll, pivot='center')
        stem = geom.cyl('paper_pot_stem', 0.004, 0.075, 6,
                        loc=(0, 0, 0.015), mat=leaf, coll=coll)
        leaf_a = geom.sphere('paper_pot_leaf_a', 0.035, 8, 5,
                             (0.026, 0, 0.075), scale=(1.3, 0.45, 0.25),
                             mat=leaf, coll=coll)
        leaf_b = geom.sphere('paper_pot_leaf_b', 0.032, 8, 5,
                             (-0.025, 0.01, 0.06), scale=(1.2, 0.45, 0.24),
                             mat=leaf, coll=coll)
        for ob in (body, lip, dirt, stem, leaf_a, leaf_b):
            ob.parent = root
        return root
    return None
