"""city — procedural cyberpunk buildings, signage, street furniture, city fields. Pure bpy, no ops."""
import bpy, math, os, random
from mathutils import Vector, Matrix
from film import timeline
from . import bcommon as bc, geom
from . import assets as A
from . import materials as M

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_EN = os.path.join(ROOT, 'assets', 'fonts', 'LiberationSans-Bold.ttf')
FONT_CJK = os.path.join(ROOT, 'assets', 'fonts', 'NotoSansSC-Regular.ttf')
D2R = math.pi / 180

# ---- shared material caches
def mats():
    m = bpy.data.materials
    mt = dict(
        facade=M.facade('facade_night', lit=0.5, glow=3.6, base=0x101216),
        facade_b=M.facade('facade_night_b', cw=2.4, ch=1.3, lit=0.3, glow=3.0, warm=(1.0, 0.8, 0.55), cool=(0.5, 0.9, 1.0), base=0x0f1115),
        facade_far=M.facade('facade_far', cw=3.0, ch=1.6, lit=0.36, glow=1.5, win_frac=(0.6, 0.56), per_object=False, ground_floor=0.0),
        facade_dark=M.facade('facade_dark', lit=0.0, glow=0.0, base=0x0b0c0f),
        asphalt=A.pbr('street_asphalt', 'asphalt_01', uv_scale=3.2, rough=0.62) or M.asphalt('asphalt_wet', wet=0.5),
        concrete=A.pbr('conc_wall', 'concrete_block_wall_03', uv_scale=3.0) or M.organic('concrete', 0x2a2c30, 0x3a3c40, scale=0.5, rough=0.9),
        concrete_lt=A.pbr('conc_lt', 'concrete_floor_02', uv_scale=2.5) or M.organic('concrete_lt', 0x4a4c50, 0x5c5e62, scale=0.4, rough=0.85),
        metal=A.pbr('metal_kit', 'metal_plate_02', uv_scale=2.0, metallic=0.85, rough=0.9) or M.flat('metal_dark', 0x2a2c30, 0.45, 0.85),
        metal_lt=M.flat('metal_lt', 0x6a6c70, 0.35, 0.9),
        rust=A.pbr('rust_kit', 'green_metal_rust', uv_scale=2.5) or M.organic('rust', 0x4a2a18, 0x6a3a20, scale=3.0, rough=0.9),
        wood=A.pbr('wood_kit', 'brown_planks_03', uv_scale=2.6) or M.organic('wood', 0x4a3420, 0x5c4428, scale=6.0, rough=0.8),
        neon_pink=M.emissive('n_pink', 0xff2d95, 7), neon_cyan=M.emissive('n_cyan', 0x18e0ff, 7),
        neon_amber=M.emissive('n_amber', 0xffa828, 6), neon_lime=M.emissive('n_lime', 0x9dff3a, 5),
        neon_red=M.emissive('n_red', 0xff2020, 6), neon_white=M.emissive('n_white', 0xe8f0ff, 4),
        neon_blue=M.emissive('n_blue', 0x3060ff, 6), neon_violet=M.emissive('n_violet', 0xa040ff, 6),
        lamp_warm=M.emissive('lamp_glow', 0xffc27a, 10), screen=M.screen('screen_a', speed=1.0, strength=1.6),
        screen_b=M.screen('screen_b', speed=0.6, c1=(1.0, 0.3, 0.1), c2=(1.0, 0.9, 0.2), strength=1.8),
        screen_red=M.screen('screen_red', speed=0.3, c1=(0.6, 0.02, 0.02), c2=(0.1, 0.0, 0.0), strength=1.6),
        glass=M.glass('glass'),
        shop=M.per_object('shop_win', [0xFF9A30, 0xFFC870, 0x40B0E0, 0xE06090, 0x80E0B0, 0xFFE0A0, 0x60A8FF], rough=0.3, emit_str=1.25),
        door=M.flat('door_dark', 0x0a0a0c, 0.6),
        awning=M.per_object('awning', [0x8a2a3a, 0x2a5a8a, 0x8a6a2a, 0x3a7a4a, 0x6a3a7a, 0x3a3a44], rough=0.7),
        rubble=A.pbr('rubble_kit', 'concrete_debris', uv_scale=2.0) or M.organic('rubble', 0x3a3a3c, 0x555557, scale=0.8, rough=0.95),
        gravel=A.pbr('gravel_kit', 'gravel_floor_04', uv_scale=1.6) or M.organic('rubble', 0x3a3a3c, 0x555557, scale=0.8, rough=0.95),
        tarp=A.pbr('tarp_kit', 'bi_stretch', uv_scale=1.2, rough=0.85, tint=(0.35, 0.45, 0.65)) or M.per_object('tarp', [0x2a3a5a, 0x3a2a2a, 0x2a4a3a, 0x5a4a2a], rough=0.6),
    )
    return mt


def _hexc(h):
    return M._hex(h)


# ------------------------------------------------------------------ buildings
def building(coll, mt, x, y, w, d, h, seed=0, tiers=True, crown=True, roof=True, ruin=0.0, mat=None, pod=True, z0=0.0, edge=False, min_x=0.0):
    """Box tower with optional setback tiers, pods, crown antenna, roof clutter. ruin in 0..1 (broken top)."""
    rng = random.Random(seed)
    fm = mat or (mt['facade'] if rng.random() < 0.7 else mt['facade_b'])
    ob = geom.box(f'b{seed}', (w, d, h), (x, y, z0), mat=fm, coll=coll, bevel=0.15)
    parts = [ob]
    if tiers:
        n = rng.choice([0, 1, 1, 2])
        cx, cy, cw, cd, cz = x, y, w, d, z0 + h
        for i in range(n):
            f = rng.uniform(0.55, 0.8)
            cw, cd = cw * f, cd * f
            cz_h = h * rng.uniform(0.12, 0.35)
            cx += rng.uniform(-0.08, 0.08) * w
            cy += rng.uniform(-0.08, 0.08) * d
            parts.append(geom.box(f'b{seed}t{i}', (cw, cd, cz_h), (cx, cy, cz), mat=fm, coll=coll, bevel=0.1))
            cz += cz_h
        top_z, top_x, top_y, top_w, top_d = cz, cx, cy, cw, cd
    else:
        top_z, top_x, top_y, top_w, top_d = z0 + h, x, y, w, d
    if crown:
        ah = rng.uniform(3, 16)
        geom.cyl(f'ant{seed}', 0.25, ah, 6, loc=(top_x + rng.uniform(-0.3, 0.3) * top_w, top_y + rng.uniform(-0.3, 0.3) * top_d, top_z),
                 mat=mt['metal'], coll=coll)
        tip = geom.sphere(f'tip{seed}', 0.5, 6, 4, (top_x, top_y, top_z + ah + 0.3), mat=mt['neon_red'], coll=coll)
        bc_blink(tip, 1.4, rng.random())
    if roof:
        for i in range(rng.randint(1, 3)):
            bw, bd, bh = rng.uniform(1.5, 4), rng.uniform(1.5, 4), rng.uniform(1, 2.5)
            geom.box(f'rf{seed}_{i}', (bw, bd, bh), (top_x + rng.uniform(-0.35, 0.35) * top_w, top_y + rng.uniform(-0.35, 0.35) * top_d, top_z),
                     rot=(0, 0, rng.uniform(0, 3)), mat=mt['concrete'], coll=coll)
    if pod:
        for i in range(rng.randint(0, 2)):
            pw, pd = rng.uniform(3, 7), rng.uniform(2.5, 5)
            ph = rng.uniform(2.2, 3.2)
            px = x + (w / 2 + pd / 2 - 0.4) * rng.choice([-1, 1])
            py = y + rng.uniform(-0.4, 0.4) * d
            pz = z0 + h * rng.uniform(0.25, 0.85)
            geom.box(f'pod{seed}_{i}', (pd, pw, ph), (px, py, pz), mat=mt['facade'], coll=coll, bevel=0.12)
    if edge:
        em = M.per_object('edge_glow', [0x18E0FF, 0xFF2D95, 0xFFA828, 0x9DFF3A, 0xE8F0FF, 0x3060FF], rough=0.4, emit_str=2.5)
        geom.box(f'edge{seed}', (w + 0.3, d + 0.3, 0.5), (x, y, z0 + h - 0.6), mat=em, coll=coll)
        if tiers and top_z > z0 + h:
            geom.box(f'edge2{seed}', (top_w + 0.25, top_d + 0.25, 0.4), (top_x, top_y, top_z - 0.5), mat=em, coll=coll)
    if ruin > 0:
        ruinify(coll, mt, x, y, w, d, h, seed, ruin, min_x)
    return parts


def ruinify(coll, mt, x, y, w, d, h, seed, amount=0.5, min_x=0.0):
    """Rubble at the base, jagged slabs at the top, torn facade plates."""
    rng = random.Random(seed * 7 + 3)
    n = int(10 + 18 * amount)
    for i in range(n):
        s = rng.uniform(0.4, 1.5) * (1 + amount * 0.6)
        px = x + rng.uniform(-w / 2, w / 2) * 1.1 + rng.choice([-1, 1]) * (w / 2 + rng.uniform(0, 1.8 + 2 * amount))
        if min_x and abs(px) < min_x:
            px = (1 if x > 0 else -1) * (min_x + rng.uniform(0, 2.5))
        py = y + rng.uniform(-d / 2 - 1, d / 2 + 1)
        geom.box(f'rb{seed}_{i}', (s, s * rng.uniform(0.6, 1.4), s * rng.uniform(0.4, 1.0)), (px, py, 0),
                 rot=(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 3)), pivot='center',
                 mat=mt['rubble'], coll=coll).location.z += s * 0.25
    for i in range(int(4 + 8 * amount)):
        s = rng.uniform(1.5, 4.5)
        geom.box(f'sl{seed}_{i}', (s, s * rng.uniform(0.5, 1.2), s * rng.uniform(0.2, 0.6)), (x + rng.uniform(-0.45, 0.45) * w, y + rng.uniform(-0.45, 0.45) * d, h - rng.uniform(0, 4)),
                 rot=(rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), rng.uniform(0, 3)), pivot='center', mat=mt['concrete'], coll=coll)
    for i in range(int(3 + 5 * amount)):
        geom.box(f'pl{seed}_{i}', (0.3, rng.uniform(2, 5), rng.uniform(4, 10)), (x + rng.choice([-1, 1]) * (w / 2 + 0.3), y + rng.uniform(-0.4, 0.4) * d, rng.uniform(0, max(h - 10, 1))),
                 rot=(rng.uniform(-0.3, 0.3), rng.choice([-1, 1]) * rng.uniform(0.05, 0.4), 0), pivot='bottom', mat=mt['concrete'], coll=coll)


def tower_field(coll, mt, rng, n, rmin, rmax, cx, cy, hmin, hmax, spacing=26, z0=0.0, mat=None, tiers=False, crown=False):
    """Random non-overlapping towers in an annulus. Returns list of (x, y, w, d, h)."""
    out, tries = [], 0
    while len(out) < n and tries < n * 30:
        tries += 1
        a = rng.uniform(0, math.tau)
        r = math.sqrt(rng.uniform(rmin * rmin, rmax * rmax))
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        w, d = rng.uniform(16, 34), rng.uniform(16, 34)
        if any(abs(x - ox) < (w + ow) / 2 + 2 and abs(y - oy) < (d + od) / 2 + 2 for ox, oy, ow, od, oh in out):
            continue
        h = rng.uniform(hmin, hmax) * (1.0 - 0.35 * (r - rmin) / max(rmax - rmin, 1e-3))
        out.append((x, y, w, d, h))
        building(coll, mt, x, y, w, d, h, seed=tries, tiers=tiers, crown=crown, roof=False, pod=(r < rmax * 0.5), mat=mat, z0=z0)
    return out


# ------------------------------------------------------------------ signs & screens
def bc_blink(ob, period_seconds, phase=0.0):
    """Blink with a declared period in seconds, independent of render FPS."""
    period = float(period_seconds)
    if period <= 0:
        raise ValueError("period_seconds must be positive")
    t = f"((frame-1)/{float(timeline.FPS):.8f})"
    fc = ob.driver_add('scale', 2)
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = f'1.0 if sin(({t})*{2 * math.pi / period:.6f}+{phase:.3f}) > -0.2 else 0.05'


def text_mesh(coll, name, body, size, loc, rot, mat, cjk=False, extrude=0.03, align='CENTER', spacing=1.0):
    return geom.text_obj(name, body, size, FONT_CJK if cjk else FONT_EN, extrude, mat, coll, loc, rot, align=align, spacing=spacing)


def blade_sign(coll, mt, name, text, x, y, z, size, color, side=1, cjk=False, depth=0.18, vertical=None, rng=None):
    """Sign sticking out of a facade at x (facade plane), readable along the street (+-Y). side=+1: facade on -X side."""
    vertical = vertical if vertical is not None else (len(text) > 2)
    body = '\n'.join(text) if vertical else text
    w = size * (1.5 if vertical else len(text) * 0.72 + 0.6)
    h = size * (len(text) * 1.15 + 0.4 if vertical else 1.8)
    out = 0.6 + w / 2
    cx = x + side * out
    frame = geom.box(name + '_f', (w, depth, h), (cx, y, z - h / 2), mat=mt['metal'], coll=coll, pivot='bottom', bevel=0.03)
    txt = text_mesh(coll, name, body, size, (cx, y - depth / 2 - 0.01, z), (D2R * 90, 0, 0), color, cjk)
    txt2 = text_mesh(coll, name + 'b', body, size, (cx, y + depth / 2 + 0.01, z), (D2R * 90, 0, D2R * 180), color, cjk)
    geom.box(name + '_arm', (out, 0.12, 0.12), (x + side * out / 2, y, z + 0.3), mat=mt['metal'], coll=coll, pivot='center')
    return frame, txt, txt2


def wall_sign(coll, mt, name, text, x, y, z, size, color, facing=1, cjk=False):
    """Sign flat on a facade at x, facing the street (facing=+1 means text faces +X)."""
    rot = (D2R * 90, 0, D2R * 90 * facing)
    t = text_mesh(coll, name, text, size, (x + facing * 0.12, y, z), rot, color, cjk)
    return t


def billboard(coll, mt, name, x, y, z, w, h, facing=1, screen=None, text=None, cjk=False, color=None, tilt=0.0):
    """Large panel on a facade. facing=+1 panel normal faces +X."""
    scr = screen or mt['screen']
    rot = (0, D2R * 90, 0) if facing else (0, 0, 0)
    panel = geom.box(name + '_p', (0.2, w, h), (x, y, z), rot=(0, D2R * 90 * facing, 0), mat=scr, coll=coll, pivot='center')
    geom.box(name + '_fr', (0.3, w + 0.5, h + 0.5), (x - facing * 0.08, y, z), rot=(0, 0, 0), mat=mt['metal'], coll=coll, pivot='center')
    out = [panel]
    if text:
        c = color or mt['neon_white']
        t = text_mesh(coll, name + '_t', text, min(h * 0.45, w / (len(text) * 0.75)), (x + facing * 0.16, y, z),
                      (D2R * 90, 0, D2R * 90 * facing) if facing else (D2R * 90, 0, 0), c, cjk)
        out.append(t)
    return out


# ------------------------------------------------------------------ street furniture
def stall(coll, lights, mt, rng, x, y, rot=0.0, w=2.2, d=1.0, canopy=None, goods=True, lamp=True, h=0.9):
    """Market stall: counter, legs, canopy, goods, bulb. Returns dict of parts."""
    c = canopy or rng.choice([0x8a2a3a, 0x2a5a8a, 0x8a6a2a, 0x3a7a4a, 0x6a3a7a])
    cm = M.flat(f'canopy_{c:06x}', c, 0.7)
    parts = {}
    parts['counter'] = geom.box('counter', (w, d, h), (x, y, 0), rot=(0, 0, rot), mat=mt['wood'], coll=coll, bevel=0.03)
    top = geom.box('top', (w + 0.1, d + 0.1, 0.05), (x, y, h), rot=(0, 0, rot), mat=mt['metal_lt'], coll=coll)
    parts['top'] = top
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = x + (math.cos(rot) * sx * (w / 2 - 0.1) - math.sin(rot) * sy * (d / 2 - 0.05))
            py = y + (math.sin(rot) * sx * (w / 2 - 0.1) + math.cos(rot) * sy * (d / 2 - 0.05))
            geom.cyl('leg', 0.03, 2.3, 6, loc=(px, py, 0), mat=mt['metal'], coll=coll)
    can = geom.box('canopy', (w + 0.6, d + 0.8, 0.06), (x, y, 2.35), rot=(0.12, 0, rot), mat=cm, coll=coll, pivot='center')
    parts['canopy'] = can
    if goods:
        gm = M.per_object('goods', [0xff6a3a, 0xffd23a, 0x7ad43a, 0xe83a6a, 0xfaf0c0, 0x9a4ad3])
        for i in range(rng.randint(6, 12)):
            r = rng.uniform(0.06, 0.14)
            ox, oy = rng.uniform(-w / 2 + 0.2, w / 2 - 0.2), rng.uniform(-d / 2 + 0.15, d / 2 - 0.15)
            px = x + math.cos(rot) * ox - math.sin(rot) * oy
            py = y + math.sin(rot) * ox + math.cos(rot) * oy
            geom.sphere('good', r, 8, 5, (px, py, h + 0.05 + r), mat=gm, coll=coll)
    if lamp and lights is not None:
        bx, by = x + math.cos(rot) * (w / 2 - 0.3), y + math.sin(rot) * (w / 2 - 0.3)
        geom.sphere('bulb', 0.09, 6, 4, (bx, by, 2.15), mat=mt['lamp_warm'], coll=coll)
        geom.cyl('cord', 0.008, 0.2, 4, loc=(bx, by, 2.15), mat=mt['metal'], coll=coll)
        bc.point_light('stall_l', lights, (bx, by, 1.95), (1.0, 0.72, 0.42), 160, 0.25)
    return parts


def lamp_post(coll, lights, mt, x, y, h=6.0, power=420, color=(1.0, 0.74, 0.45), arm=1.2, shadow=False):
    geom.cyl('pole', 0.07, h, 8, loc=(x, y, 0), mat=mt['metal'], coll=coll)
    geom.cyl('arm', 0.04, arm, 6, loc=(x, y, h - 0.05), rot=(0, D2R * 90, 0), mat=mt['metal'], coll=coll)
    hx = x + arm
    geom.box('head', (0.5, 0.3, 0.12), (hx, y, h - 0.1), mat=mt['metal'], coll=coll)
    geom.sphere('bulb', 0.14, 8, 5, (hx, y, h - 0.18), mat=mt['lamp_warm'], coll=coll)
    L = bc.point_light('lamp', lights, (hx, y, h - 0.4), color, power, 0.3)
    L.data.use_shadow = shadow
    return L


def vending(coll, mt, x, y, rot=0.0, color=None):
    body = geom.box('vend', (1.0, 0.75, 1.95), (x, y, 0), rot=(0, 0, rot), mat=M.flat('vend_body', 0xd8dde4, 0.4), coll=coll, bevel=0.03)
    f = Vector((math.sin(rot), -math.cos(rot), 0))
    panel = geom.box('vend_p', (0.75, 0.05, 1.3), (x + f.x * 0.4, y + f.y * 0.4, 0.5), rot=(0, 0, rot), mat=mt['screen'], coll=coll)
    return body


def planter(coll, mt, rng, x, y, size=1.2, plants=None, h=0.5, mat=None):
    geom.box('planter', (size, size, h), (x, y, 0), mat=mat or mt['concrete'], coll=coll, bevel=0.03)
    dirt = geom.box('dirt', (size - 0.1, size - 0.1, 0.04), (x, y, h - 0.03), mat=M.organic('dirt', 0x2a1d12, 0x3a2a18, scale=9.0), coll=coll)
    if plants:
        plants(coll, x, y, h, rng, size)


def pipes(coll, mt, x, y, z, n=3, length=20, r=0.12, vertical=False):
    for i in range(n):
        off = i * (r * 2.6)
        if vertical:
            geom.cyl('pipe', r, length, 8, loc=(x, y + off, z), mat=mt['rust'], coll=coll)
        else:
            geom.cyl('pipe', r, length, 8, loc=(x + off, y, z), rot=(D2R * 90, 0, 0), mat=mt['rust'], coll=coll)


def cable(coll, mt, p0, p1, sag=0.6, r=0.03):
    p0, p1 = Vector(p0), Vector(p1)
    mid = (p0 + p1) / 2 - Vector((0, 0, sag))
    return geom.bezier_tube('cable', [p0, mid, p1], r, mt['metal'], coll)


def ac_units(coll, mt, x, y, z, n=3, facing=1):
    for i in range(n):
        geom.box('ac', (0.5, 0.9, 0.6), (x + facing * 0.3, y + i * 1.3, z + (i % 2) * 1.1), mat=mt['metal_lt'], coll=coll, bevel=0.02)


def bridge(coll, mt, x, y, z, span=14, width=2.6, along_x=True, lit=True):
    """Overhead walkway. along_x: spans across X (street along Y)."""
    sx, sy = (span, width) if along_x else (width, span)
    geom.box('bridge', (sx, sy, 2.6), (x, y, z), mat=mt['concrete'], coll=coll, bevel=0.05)
    geom.box('bridge_win', (sx + 0.1, sy * 0.8, 0.9), (x, y, z + 0.9), mat=mt['screen'] if lit else mt['facade_dark'], coll=coll)
    for s in (-1, 1):
        if along_x:
            geom.box('rail', (sx, 0.08, 0.9), (x, y + s * width / 2, z + 2.6), mat=mt['metal'], coll=coll)
        else:
            geom.box('rail', (0.08, sy, 0.9), (x + s * width / 2, y, z + 2.6), mat=mt['metal'], coll=coll)


def bench(coll, mt, x, y, rot=0.0, mat=None):
    geom.box('bench_s', (1.8, 0.5, 0.08), (x, y, 0.45), rot=(0, 0, rot), mat=mat or mt['wood'], coll=coll)
    geom.box('bench_b', (1.8, 0.08, 0.45), (x - math.sin(rot) * 0.25, y + math.cos(rot) * 0.25, 0.5), rot=(0, 0, rot), mat=mat or mt['wood'], coll=coll)
    for s in (-1, 1):
        geom.box('bench_l', (0.08, 0.45, 0.45), (x + math.cos(rot) * s * 0.8, y + math.sin(rot) * s * 0.8, 0), rot=(0, 0, rot), mat=mt['metal'], coll=coll)


def bin_(coll, mt, x, y):
    geom.cyl('bin', 0.3, 0.9, 10, loc=(x, y, 0), mat=mt['metal'], coll=coll)


def stairs(coll, mt, x, y, w=3.0, steps=12, rise=0.17, run=0.3, direction=(0, -1), mat=None):
    """Staircase descending from street level (top at z=0) toward `direction` into a shelter entrance."""
    for i in range(steps):
        dx, dy = direction[0] * run * i, direction[1] * run * i
        geom.box('step', (w, run + 0.02, rise), (x + dx, y + dy, -rise * (i + 1)), mat=mat or mt['concrete'], coll=coll)
    return (x + direction[0] * run * steps, y + direction[1] * run * steps, -rise * steps)


def bollards(coll, mt, x0, y0, x1, y1, n=6):
    for i in range(n):
        t = i / (n - 1)
        geom.cyl('bollard', 0.12, 0.8, 8, loc=(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 0), mat=mt['metal'], coll=coll)
