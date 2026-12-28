"""nature — trees, plants, terrain: natural kit models when assets are present, procedural otherwise."""
import bpy, math, random
from mathutils import Vector, noise
from . import bcommon as bc, geom
from . import materials as M
from . import assets as A


def tree_procedural(coll, rng, x, y, z=0.0, height=6.0, spread=3.0, kind='round', leaf='a', trunk_r=0.22, slim=1.0, detail=1):
    """Natural kit tree when available; procedural fallback otherwise."""
    if A.available():
        t = A.tree(coll, rng, x, y, z, height=height, spread=spread, kind=kind, leaf=leaf, trunk_r=trunk_r, detail=detail)
        if t is not None:
            return t
    return tree_procedural(coll, rng, x, y, z, height, spread, kind, leaf, trunk_r, slim, detail)


def bush_procedural(coll, rng, x, y, z=0.0, r=0.6, leaf='b', n=None):
    if A.available():
        b = A.bush(coll, rng, x, y, z, r=r, leaf=None if leaf in ('a', 'b', 'c', 'd', 'dark', 'bloom') else leaf, n=n)
        if b is not None:
            return b
    return bush_procedural(coll, rng, x, y, z, r, leaf, n)


def rock(coll, rng, x, y, z=0.0, r=1.0):
    if A.available():
        rk = A.rock(coll, rng, x, y, z, r=r)
        if rk is not None:
            return rk
    return geom.sphere('rock', r, 7, 5, (x, y, z), scale=(1, 1, 0.7), mat=M.organic('rock_m', 0x4a4a48, 0x6a6a68, scale=0.8), coll=coll)


def leaf_mat(kind='a'):
    k = dict(a=(0x1E4D2B, 0x3A7D3A), b=(0x2D6A3F, 0x5A9A4A), c=(0x6A3A1A, 0x9A5A2A), d=(0x3F7A2A, 0x7AB04A),
             dark=(0x123320, 0x245A2A), bloom=(0x3A6A3A, 0xE88AA8))[kind]
    return M.organic('leaf_' + kind, k[0], k[1], scale=1.4, rough=0.85)


def bark_mat():
    return M.organic('bark', 0x3A2A1C, 0x55402A, scale=8.0, rough=0.95)


def tree(coll, rng, x, y, z=0.0, height=6.0, spread=3.0, kind='round', leaf='a', trunk_r=0.22, slim=1.0, detail=1):
    """Procedural tree. kind: round | conifer | palm | dead | sapling."""
    bm = bark_mat()
    if kind == 'sapling':
        geom.cyl('tr', 0.03, height, 5, r_top=0.012, loc=(x, y, z), mat=bm, coll=coll)
        for i in range(3):
            a = rng.uniform(0, math.tau)
            geom.sphere('lf', 1, 6, 4, (x + math.cos(a) * spread * 0.3, y + math.sin(a) * spread * 0.3, z + height * rng.uniform(0.6, 1.0)),
                        scale=(spread * 0.6, spread * 0.6, spread * 0.4), mat=leaf_mat(leaf), coll=coll)
        return
    if kind == 'conifer':
        geom.cyl('tr', trunk_r, height * 0.3, 6, r_top=trunk_r * 0.6, loc=(x, y, z), mat=bm, coll=coll)
        n = 4
        for i in range(n):
            t = i / (n - 1)
            r = spread * (1 - t * 0.75)
            geom.cyl('cn', r, height * 0.28, 9, r_top=0.05, loc=(x, y, z + height * (0.22 + 0.2 * i)), mat=leaf_mat('dark' if leaf == 'dark' else 'a'), coll=coll)
        return
    if kind == 'dead':
        tr = geom.cyl('tr', trunk_r, height * 0.55, 7, r_top=trunk_r * 0.55, loc=(x, y, z), mat=bm, coll=coll)
        for i in range(rng.randint(4, 7)):
            a = rng.uniform(0, math.tau)
            el = rng.uniform(0.5, 1.2)
            p0 = Vector((x, y, z + height * rng.uniform(0.35, 0.55)))
            L = height * rng.uniform(0.2, 0.45)
            p1 = p0 + Vector((math.cos(a) * math.cos(el) * L, math.sin(a) * math.cos(el) * L, math.sin(el) * L))
            geom.cyl_between('br', p0, p1, trunk_r * 0.35, trunk_r * 0.1, 5, bm, coll)
        return
    th = height * (0.55 if kind == 'round' else 0.7)
    tr = geom.cyl('tr', trunk_r, th, 7, r_top=trunk_r * (0.6 if kind == 'round' else 0.75), loc=(x, y, z), mat=bm, coll=coll)
    lm = leaf_mat(leaf)
    if kind == 'palm':
        for i in range(7):
            a = math.tau * i / 7 + rng.uniform(-0.2, 0.2)
            p1 = Vector((x + math.cos(a) * spread, y + math.sin(a) * spread, z + th + spread * 0.25))
            geom.cyl_between('fr', (x, y, z + th), p1, 0.25, 0.08, 4, lm, coll)
            geom.sphere('cr', trunk_r * 0.9, 6, 4, (x, y, z + th), mat=lm, coll=coll)
        return
    top = Vector((x, y, z + th))
    n = 3 if detail == 1 else 5
    for i in range(n):
        a = rng.uniform(0, math.tau)
        el = rng.uniform(0.5, 1.1)
        L = spread * rng.uniform(0.5, 0.9)
        p1 = top + Vector((math.cos(a) * math.cos(el) * L, math.sin(a) * math.cos(el) * L, math.sin(el) * L))
        geom.cyl_between('br', top, p1, trunk_r * 0.45, trunk_r * 0.15, 5, bm, coll)
    cz = z + th + spread * 0.55
    nb = rng.randint(4, 7) if detail == 1 else rng.randint(7, 11)
    for i in range(nb):
        a = rng.uniform(0, math.tau)
        rr = spread * rng.uniform(0.0, 0.55)
        s = spread * rng.uniform(0.35, 0.55)
        geom.sphere('lf', 1, 7, 5, (x + math.cos(a) * rr, y + math.sin(a) * rr, cz + rng.uniform(-0.25, 0.45) * spread),
                    scale=(s, s * rng.uniform(0.8, 1.1), s * rng.uniform(0.6, 0.8)), rot=(0, 0, rng.uniform(0, 3)), mat=lm, coll=coll)


def bush(coll, rng, x, y, z=0.0, r=0.6, leaf='b', n=None):
    lm = leaf_mat(leaf)
    for i in range(n or rng.randint(2, 4)):
        a = rng.uniform(0, math.tau)
        s = r * rng.uniform(0.6, 1.0)
        geom.sphere('bs', 1, 7, 5, (x + math.cos(a) * r * 0.35, y + math.sin(a) * r * 0.35, z + s * 0.55), scale=(s, s, s * 0.75), mat=lm, coll=coll)


def grass(coll, mt, x, y, z=0.0, r=1.5, mat=None):
    gm = mat or M.organic('grass', 0x2A5A22, 0x4A8A36, scale=1.0, rough=0.9)
    geom.cyl('gr', r, 0.06, 9, r_top=r * 0.98, loc=(x, y, z), mat=gm, coll=coll)


def tomato(coll, mt, rng, x, y, z, h=0.7, with_fruit=True):
    stem = M.flat('stem', 0x2a5a20, 0.7)
    fruit = M.flat('tomato', 0xD8301C, 0.3)
    for i in range(3):
        ox, oy = rng.uniform(-0.15, 0.15), rng.uniform(-0.12, 0.12)
        a = rng.uniform(-0.25, 0.25)
        geom.cyl('st', 0.012, h * rng.uniform(0.7, 1.0), 4, loc=(x + ox, y + oy, z), rot=(a, 0, a * 0.5), mat=stem, coll=coll)
        for j in range(3):
            geom.sphere('lf', 0.09, 6, 4, (x + ox + rng.uniform(-0.1, 0.1), y + oy + rng.uniform(-0.1, 0.1), z + h * rng.uniform(0.35, 0.95)), scale=(1.4, 1.0, 0.3), mat=leaf_mat('b'), coll=coll)
            if with_fruit and rng.random() < 0.5:
                geom.sphere('fr', 0.045, 6, 4, (x + ox + rng.uniform(-0.12, 0.12), y + oy + rng.uniform(-0.1, 0.1), z + h * rng.uniform(0.3, 0.8)), mat=fruit, coll=coll)


def lettuce(coll, x, y, z, n=6, w=0.5, d=0.3, rng=None):
    lm = leaf_mat('d')
    rng = rng or random
    for i in range(n):
        geom.sphere('lt', 1, 6, 4, (x + rng.uniform(-w, w), y + rng.uniform(-d, d), z + 0.05), scale=(0.08, 0.08, 0.05), mat=lm, coll=coll)


def grow_tray(coll, mt, x, y, z, w=1.2, d=0.5, n=9):
    geom.box('tray', (w, d, 0.08), (x, y, z), mat=M.flat('tray_pl', 0x3a3a3a, 0.5), coll=coll)
    lettuce(coll, x, y, z + 0.08, n=n, w=w * 0.42, d=d * 0.3)


def mountain(coll, mt, x, y, w=400, h=180, seed=0, color=0x3A4A5A, color2=0x6A7A8A):
    mm = M.organic('mount', color, color2, scale=0.02, rough=0.95)
    v, f = [], []
    n = 7
    off = Vector((seed * 7.3, seed * 3.1, 0))
    for j in range(n + 1):
        for i in range(n + 1):
            u, t = i / n, j / n
            px, py = (u - 0.5) * w, (t - 0.5) * w
            r = math.sqrt(u * u + t * t) * 2
            nz = noise.noise(Vector((px * 0.03, py * 0.03, seed)) + off)
            pz = max(0.0, (1.0 - r * 1.1) * h + nz * h * 0.45)
            v.append((x + px, y + py, pz))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            f.append((a, a + 1, a + n + 2, a + n + 1))
    return bc.mesh_obj('mount', v, f, coll, mm, smooth=True)


def planar_probe(sc, coll, loc=(0, 0, 0), size=(40, 60), rot=(0, 0, 0)):
    """EEVEE planar reflection probe for wet ground / water. Size is the object scale (half-extents)."""
    try:
        d = bpy.data.lightprobes.new('planar', 'PLANE')
        d.influence_distance = max(size) * 3
        ob = bpy.data.objects.new('planar_probe', d)
        coll.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = rot
        ob.scale = (size[0] * 0.5, size[1] * 0.5, 1.0)
        ob.visible_camera = False
        return ob
    except Exception as e:
        print('planar probe failed', e)
        return None
