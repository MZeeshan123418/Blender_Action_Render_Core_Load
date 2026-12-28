"""sets_shelter — underground corridor under Kagura Ward: bunks, fluorescent tubes, grow-lamp racks, stair up.
Corridor runs along +Y from y=0 (stairwell with hatch door) to y=length; width 4.6; ceiling 3.0."""
import bpy, math, random
from mathutils import Vector
from . import bcommon as bc, geom, materials as M, nature, fx
D2R = math.pi / 180


def shelter(sc, coll, lights, rng, mt, length=40.0, width=4.6, h=3.0, stair=True):
    A = dict(bunks=[], shelves=[], tubes=[])
    conc = M.organic('shelter_conc', 0x3A3C3A, 0x4C4E4A, scale=0.6, rough=0.9)
    conc_d = M.organic('shelter_conc_d', 0x24262A, 0x33353A, scale=0.5, rough=0.9)
    floor_m = mt['concrete_lt'] if 'concrete_lt' in mt else conc
    geom.box('floor', (width, length + 6, 0.4), (0, length / 2 - 3, -0.4), mat=floor_m, coll=coll)
    for s in (-1, 1):
        geom.box('wall', (0.4, length + 6, h + 0.6), (s * (width / 2 + 0.2), length / 2 - 3, -0.3), mat=conc_d, coll=coll)
    geom.box('ceil', (width, length + 6, 0.4), (0, length / 2 - 3, h), mat=conc_d, coll=coll)
    geom.box('endwall', (width + 1, 0.4, h + 1), (0, length + 0.2, 0), mat=conc_d, coll=coll)
    for k in range(int(length / 4) + 1):
        yy = k * 4.0
        geom.box('beam', (width, 0.3, 0.3), (0, yy, h - 0.15), mat=mt['metal'], coll=coll)
        for s in (-1, 1):
            geom.cyl('pipe', 0.09, 4.0, 8, loc=(s * (width / 2 - 0.25), yy, h - 0.45), rot=(D2R * 90, 0, 0), mat=mt['rust'], coll=coll, pivot='center')
    # fluorescent tubes every 5 m
    tube_m = M.emissive('tube', 0xE8F4FF, 6)
    for k in range(int(length / 5)):
        yy = 2.5 + k * 5.0
        geom.box('tube', (1.4, 0.12, 0.08), (0, yy, h - 0.12), mat=tube_m, coll=coll)
        L = bc.area_light('tubel', lights, (0, yy, h - 0.2), 1.4, (0.82, 0.9, 1.0), 120, (0, yy, 0), shape='RECTANGLE', size_y=0.3)
        L.data.use_shadow = (k % 3 == 0)
        L.rotation_euler = (0, 0, D2R * 90)
        A['tubes'].append(L)
    # bunks along both walls (two tiers), with people
    for s in (-1, 1):
        for k in range(int(length / 2.3)):
            yy = 3.0 + k * 2.3
            for tier in (0, 1):
                z = 0.42 + tier * 1.0
                x = s * (width / 2 - 0.55)
                geom.box('bframe', (1.0, 2.0, 0.08), (x, yy, z), mat=mt['metal'], coll=coll)
                col = rng.choice([0x3A4A5A, 0x5A3A3A, 0x4A4A3A, 0x3A3A4A, 0x5A4A3A, 0x2A3A3A])
                geom.box('matt', (0.95, 1.95, 0.12), (x, yy, z + 0.04), mat=M.flat(f'matt_{col:06x}', col, 0.9), coll=coll)
                if rng.random() < 0.5:
                    bc_ = rng.choice([0x6A2A2A, 0x2A4A6A, 0x6A6A2A, 0x4A2A6A])
                    geom.box('blanket', (0.9, 1.1, 0.08), (x, yy + 0.3, z + 0.14), mat=M.flat(f'blk_{bc_:06x}', bc_, 0.95), coll=coll)
                geom.box('pillow', (0.5, 0.3, 0.12), (x, yy - 0.8, z + 0.14), rot=(0, 0, rng.uniform(-0.2, 0.2)), mat=M.flat('pillow', 0xC8C4B8, 0.9), coll=coll)
                A['bunks'].append((x, yy, z, tier, s))
            for post in ((yy - 1.0), (yy + 1.0)):
                geom.box('bpost', (0.06, 0.06, 1.5), (s * (width / 2 - 0.08), post, 0), mat=mt['metal'], coll=coll)
    # grow-lamp racks (middle section) on the left wall
    for k in range(3):
        yy = 10.0 + k * 1.9
        x = -width / 2 + 0.45
        for tier in (0.55, 1.25, 1.95):
            geom.box('shelf', (0.7, 1.8, 0.05), (x, yy, tier), mat=mt['metal'], coll=coll)
            for j in range(2):
                nature.grow_tray(coll, mt, x, yy - 0.45 + j * 0.9, tier + 0.03, w=0.6, d=0.8, n=12)
            lamp = M.emissive('grow_lamp', 0xB060FF, 4) if k % 2 else M.emissive('grow_lamp_b', 0x40B0FF, 4)
            geom.box('glamp', (0.6, 1.7, 0.06), (x, yy, tier + 0.6), mat=lamp, coll=coll)
        L = bc.point_light('grow_l', lights, (x + 0.6, yy, 1.5), (0.8, 0.5, 1.0) if k % 2 else (0.4, 0.8, 1.0), 90, 0.5)
        L.data.use_shadow = False
        A['shelves'].append((x, yy))
    for k in range(4):
        x = width / 2 - 0.5
        geom.box('crate', (0.6, 0.6, 0.5), (x, 22 + k * 0.7, 0), rot=(0, 0, rng.uniform(-0.3, 0.3)), mat=mt['wood'], coll=coll, bevel=0.02)
    for k in range(int(length / 6)):
        yy = 3 + k * 6
        geom.box('poster', (0.02, 0.8, 1.1), (width / 2 - 0.01, yy, 1.7), mat=mt['screen_red'] if k % 2 else mt['screen'], coll=coll)
    if stair:
        # stairwell at y<0: steps rising to z=4.2 toward a hatch door at the top (y=-6), daylight beyond
        for i in range(24):
            geom.box('step', (2.6, 0.32, 0.175), (0, -0.6 - i * 0.32, 0.175 + i * 0.175 - 0.175), mat=floor_m, coll=coll)
        geom.box('swall', (0.3, 8.5, 7.0), (-1.45, -4.0, -0.3), mat=conc_d, coll=coll)
        geom.box('swall', (0.3, 8.5, 7.0), (1.45, -4.0, -0.3), mat=conc_d, coll=coll)
        geom.box('sceil', (3.2, 8.5, 0.3), (0, -4.0, 6.8), mat=conc_d, coll=coll)
        for i in range(3):
            geom.box('stube', (1.0, 0.1, 0.06), (0, -1.5 - i * 2.5, 4.2 + i * 0.9), mat=M.emissive('tube', 0xE8F4FF, 6), coll=coll)
        door = geom.box('hatch_door', (2.2, 0.12, 2.4), (0, -8.3, 4.3), mat=mt['rust'], coll=coll)
        A['door'] = door
        A['door_top'] = (0, -8.3, 4.2)
    return A


def stairs_path(z0=0.0):
    from . import anim
    return anim.Path([(0, -0.4, 0.0), (0, -7.6, 3.85), (0, -8.4, 4.2)])
