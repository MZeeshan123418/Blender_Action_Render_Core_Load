"""sets_street — the Kagura Ward market alley (Act I / war panic / Act IV variants) and its crowd."""
import bpy, math, random
from mathutils import Vector
from . import bcommon as bc, geom, city, materials as M, crowd, vehicles as V, fx, anim
from .city import D2R

SIGNS = ['麺', 'ラーメン', 'NOODLE', 'HOTEL', 'カラオケ', 'SYNTH', '桃', 'PAWN', '酒', 'BAR', '雨', '合成食', '電脳', '義体', '24H', 'LOVE',
         'Repair', 'カプセル', 'NOVA', '貸', '薬', '茶', 'SUSHI', 'GANE', 'DREAMS', 'GIRL', '赌', '光', 'HOT', '密', 'PEACH', 'SHELTER']
CJK = set('麺ラーメンカラオケ桃酒雨合成食電脳義体 repairカプセル貸薬茶光密')


def is_cjk(t):
    return any(ch in CJK for ch in t) or any(ord(ch) > 0x2E80 for ch in t)


def street(sc, coll, lights, rng, mt, variant='night', length=180.0, width=12.0, density=1.0, hatch=(4.2, 6.0), y0=-70.0):
    """Builds the alley centred at x=0, from y0 to y0+length. Returns dict of anchors."""
    half = width / 2
    A = dict(hatch=hatch, stalls=[], vendors=[], lamps=[], y0=y0, length=length)
    geom.box('ground', (60, length + 60, 0.4), (0, y0 + length / 2, -0.4), mat=mt['asphalt'], coll=coll)
    for s in (-1, 1):
        geom.box('curb', (0.3, length, 0.15), (s * (half - 0.15), y0 + length / 2, 0), mat=mt['concrete'], coll=coll)
    # buildings along both sides
    for side in (-1, 1):
        y = y0 - 10
        i = 0
        while y < y0 + length + 10:
            w = rng.uniform(11, 18)
            d = rng.uniform(12, 20)
            h = rng.uniform(28, 120) * (0.7 if variant == 'ruin' else 1.0)
            cx = side * (half + d / 2 + rng.uniform(0, 2.5))
            if variant == 'ruin':
                city.building(coll, mt, cx, y + w / 2, d, w, h, seed=i * 7 + side, mat=mt['facade_dark'], ruin=rng.uniform(0.4, 1.0), pod=False, crown=False, min_x=half + 0.4)
            elif variant == 'war':
                city.building(coll, mt, cx, y + w / 2, d, w, h, seed=i * 7 + side, mat=mt['facade'] if rng.random() < 0.6 else mt['facade_b'], ruin=0.6 if rng.random() < 0.3 else 0.0)
            else:
                city.building(coll, mt, cx, y + w / 2, d, w, h, seed=i * 7 + side, mat=None)
            # facade detail near street level
            if variant in ('night', 'green') and i < 10:
                for k in range(rng.randint(1, 3)):
                    sy = y + rng.uniform(2, w - 2)
                    sz = rng.uniform(3.5, 26)
                    txt = rng.choice(SIGNS)
                    color = rng.choice([mt['neon_pink'], mt['neon_cyan'], mt['neon_amber'], mt['neon_lime'], mt['neon_red'], mt['neon_blue'], mt['neon_violet']])
                    city.blade_sign(coll, mt, f'sg{i}_{k}', txt, side * (half + 0.2), sy, sz, rng.uniform(0.7, 1.6), color, side=side, cjk=is_cjk(txt), rng=rng)
                if rng.random() < 0.5:
                    city.billboard(coll, mt, f'bb{i}', side * (half + 0.3), y + w / 2, rng.uniform(14, 30), rng.uniform(8, 14), rng.uniform(4, 7),
                                   facing=-side, screen=mt['screen'] if rng.random() < 0.6 else mt['screen_b'],
                                   text=None if rng.random() < 0.5 else rng.choice(['Helix', 'GREEN+', 'synth', 'NEO', 'RAIN', 'DREAM']),
                                   cjk=False, color=mt['neon_white'])
                city.ac_units(coll, mt, side * (half + 0.2), y + 1, 2.8, n=2, facing=-side)
                city.pipes(coll, mt, side * (half + 0.25), y + 0.5, 0.0, n=2, length=3.0, r=0.1, vertical=True)
            if variant in ('night', 'green') and y < y0 + 60:
                # storefronts: lit shop windows, awnings, dark doorways
                fx_ = side * half
                for k in range(rng.randint(1, 2)):
                    sy = y + rng.uniform(2, w - 3)
                    sw = rng.uniform(2.5, 5.0)
                    geom.box('shop', (0.08, sw, 2.0), (fx_ + side * 0.02, sy, 0.5), mat=mt['shop'], coll=coll)
                    if rng.random() < 0.6:
                        geom.box('awn', (1.4, sw + 0.6, 0.08), (fx_ - side * 0.65, sy, 2.9), rot=(0, D2R * 12 * (-side), 0), mat=mt['awning'], coll=coll)
                    look_l = bc.point_light('shop_l', lights, (fx_ - side * 1.2, sy, 1.6), (1.0, 0.8, 0.6), 140, 0.6)
                    look_l.data.use_shadow = False
                geom.box('door', (0.1, 1.2, 2.3), (fx_ + side * 0.03, y + w - 1.4, 1.15), mat=mt['door'], coll=coll)
            i += 1
            y += w + rng.uniform(0.5, 2.5)
    # overhead: bridges, cables
    for by in (y0 + 35, y0 + 92, y0 + 140):
        if by < y0 + length:
            city.bridge(coll, mt, 0, by, rng.uniform(13, 19), span=width + 6, along_x=True, lit=(variant != 'ruin'))
    for k in range(int(length / 14)):
        yy = y0 + 7 + k * 14 + rng.uniform(-2, 2)
        city.cable(coll, mt, (-half - 0.2, yy, rng.uniform(8, 13)), (half + 0.2, yy + rng.uniform(-2, 2), rng.uniform(8, 13)), sag=rng.uniform(0.5, 1.4), r=0.035)
    # lamps
    for k in range(int(length / 24) + 1):
        side = -1 if k % 2 else 1
        x, y = side * (half - 0.6), y0 + 8 + k * 24
        if variant == 'ruin':
            geom.cyl('pole', 0.07, 6, 8, loc=(x, y, 0), rot=(0.3 * side, 0, 0.2), mat=mt['rust'], coll=coll)
        else:
            A['lamps'].append(city.lamp_post(coll, lights, mt, x, y, 6.0, 900 if variant == 'night' else 120, shadow=(k == 1 and variant == 'night')))
    # stalls & furniture
    if variant in ('night', 'green', 'war'):
        n = int(7 * density)
        for k in range(n):
            side = -1 if k % 2 else 1
            x = side * rng.uniform(half - 3.2, half - 2.2)
            y = y0 + 6 + k * (length - 10) / max(n, 1) + rng.uniform(-2, 2)
            if abs(y - hatch[1]) < 3 and side == 1:
                continue
            st = city.stall(coll, lights, mt, rng, x, y, rot=D2R * 90 * (-side) if rng.random() < 0.5 else 0.0, w=rng.uniform(1.8, 2.6), lamp=(variant == 'night'))
            A['stalls'].append((x, y, side))
            A['vendors'].append((x - side * 0.9, y, D2R * 90 * side))
            if rng.random() < 0.5:
                fx.steam(coll, x - side * 0.4, y, 1.05, n=4, h=2.2, r0=0.16, speed=0.012, seed=k)
        for k in range(3):
            side = rng.choice([-1, 1])
            city.vending(coll, mt, side * (half - 0.6), y0 + 12 + k * 38, rot=D2R * 90 * side)
        for k in range(4):
            city.bin_(coll, mt, rng.choice([-1, 1]) * (half - 0.8), y0 + rng.uniform(5, length - 5))
        if variant == 'green':
            for k in range(6):
                side = rng.choice([-1, 1])
                x, y = side * (half - 1.0), y0 + 10 + k * 24
                city.planter(coll, mt, rng, x, y, size=1.3, h=0.55, mat=mt['concrete_lt'])
                A.setdefault('planters', []).append((x, y))
    # shelter entrance: stair descending behind a gate at the hatch
    if variant in ('night', 'war', 'ruin'):
        hx, hy = hatch
        steps = city.stairs(coll, mt, hx, hy, w=2.6, steps=14, direction=(1, 0)) if variant != 'ruin' else None
        geom.box('hatch_gate', (0.2, 3.0, 2.6), (hx - 0.2, hy, 0), mat=mt['metal'], coll=coll)
        sign = geom.box('shelter_sign', (0.15, 2.4, 0.6), (hx - 0.35, hy, 3.0), mat=mt['screen'], coll=coll)
        city.text_mesh(coll, 'shelter_t', '避難 SHELTER', 0.42, (hx - 0.45, hy, 3.0), (D2R * 90, 0, D2R * 90), mt['neon_lime'], cjk=True)
        A['stairs'] = (hx, hy)
    # parked / moving cars at the kerbs
    for k in range(3):
        side = rng.choice([-1, 1])
        x = side * rng.uniform(3.4, 4.6)
        y = y0 + 18 + k * 44
        if abs(y - hatch[1]) < 4:
            continue
        c = V.car(coll, mt, x, y, 0, yaw=math.pi if side > 0 else 0.0, glow=(variant == 'night'), rng=rng)
        if variant == 'ruin':
            c.rotation_euler = (rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.2), rng.uniform(0, 3))
            c.location.z = -0.2
    # wet puddles
    if variant != 'ruin':
        pm = M.flat('puddle', 0x05070a, 0.03, 0.0, coat=1.0)
        for k in range(int(14 * density)):
            geom.disc('puddle', rng.uniform(0.6, 1.8), 12, (rng.uniform(-half + 1, half - 1), y0 + rng.uniform(0, length), 0.012), mat=pm, coll=coll)
    return A


def people(sc, coll, rng, mt, f0, f1, A, n=24, umbrella_p=0.35, run=False, vendors=True, path_x=3.8, exclude=None, both_north=False, head_up=0.0):
    """Pedestrians along the alley both ways + vendors at stalls."""
    out = dict(peds=[], vendors=[])
    path_n = anim.Path([(-path_x, A['y0'] - 6, 0), (-path_x, A['y0'] + A['length'] + 6, 0)])
    path_s = anim.Path([(path_x, A['y0'] + A['length'] + 6, 0), (path_x, A['y0'] - 6, 0)])
    for k in range(n):
        north = k % 2 == 0
        path = path_n if north else path_s
        s0 = rng.uniform(0, path.total)
        if both_north:
            path = anim.Path([(path_x * (-1 if north else 1) + rng.uniform(-1.2, 1.2), A['y0'] - 6, 0), (path_x * (-1 if north else 1) + rng.uniform(-1.2, 1.2), A['y0'] + A['length'] + 6, 0)])
            s0 = rng.uniform(0, path.total)
        ch = crowd.pedestrian(coll, rng, f0, f1, path, speed=None, start=s0, offset=0.0, umbrella_p=umbrella_p, run=run,
                              age='child' if rng.random() < 0.1 else None)
        out['peds'].append(ch)
    if vendors and A.get('vendors'):
        for (x, y, yaw) in A['vendors']:
            out['vendors'].append(crowd.stander(coll, rng, f0, f1, x, y, yaw))
    return out
