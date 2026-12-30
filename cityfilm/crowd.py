"""crowd — pedestrians, standers, umbrellas. Bakes deterministic keyframes over a frame range."""
import bpy, math, random
from mathutils import Vector, Matrix
from . import bcommon as bc, geom, anim, human as Hm
from . import materials as M
from .rig import UP, fwd, rgt
from film import timeline

PALETTES = dict(
    coat=[0x35465A, 0x5A2A2A, 0x2A4A3A, 0x6A5A3A, 0x3A2A4A, 0x8A8A8A, 0x1A1A1A, 0x7A3A2A, 0x2A3A5A, 0x8A7A5A, 0x4A2A2A, 0x2A5A5A],
    pants=[0x23262E, 0x1A1A1E, 0x3A3A40, 0x2A2A3A, 0x4A3A2A, 0x1A2A3A],
    hair=[0x1C1512, 0x0E0C0A, 0x3A2A1A, 0x5A4A3A, 0x6A6A6A, 0x9A9A9A, 0x2A1A0A],
    skin=[0xE3B493, 0xC8956E, 0x8A5A3A, 0xF0C4A4, 0xA06A45, 0x6A4230, 0xD9A98A],
    umb=[0x1A1A1A, 0x8A1A2A, 0x1A3A6A, 0x3A3A3A, 0x2A6A3A, 0x6A6A6A, 0x5A2A6A, 0xC8A030],
    shoes=[0x141519, 0x2A1A10, 0x3A3A3A, 0x4A2A1A, 0xE0D0B0],
)


def pick(rng, key):
    return rng.choice(PALETTES[key])


def umbrella(rig, bone, coll, color, seed=0, scale=1.0, canopy=True):
    """Umbrella held in hand; returns root empty attached to the bone."""
    root = bc.empty('umbrella', coll, (0, 0, 0), 0.2)
    parts = [geom.cyl('shaft', 0.012 * scale, 0.95 * scale, 6, loc=(0, 0, -0.12 * scale), mat=M.flat('umb_shaft', 0x333333, 0.4, 0.8), coll=coll)]
    if canopy:
        parts.append(geom.cyl('canopy', 0.62 * scale, 0.2 * scale, 10, r_top=0.02 * scale, loc=(0, 0, 0.75 * scale), mat=M.flat(f'umb_{color:06x}', color, 0.35, 0.0, coat=0.5), coll=coll, caps=False))
    for p in parts:
        p.parent = root
    tt = (rig.arm.matrix_world @ rig.rest[bone] @ Matrix.Translation((0, rig.len[bone] * 0.6, 0))).translation
    root.location = tt
    rig.attach(root, bone)
    return root


def pedestrian(coll, rng, f0, f1, path, speed=None, offset=0.0, start=0.0, umbrella_p=0.0, run=False, hero=False, styles=None, age=None, width=None):
    """Walk a human along path from arclength `start` at `speed` between frames f0..f1."""
    speed = speed if speed is not None else rng.uniform(1.0, 1.55) * (1.7 if run else 1)
    H = rng.uniform(1.5, 1.85) if age != 'child' else rng.uniform(1.05, 1.4)
    kw = dict(H=H, age='child' if age == 'child' else 'adult', width=width or rng.uniform(0.85, 1.15),
              skin=pick(rng, 'skin'), hair=pick(rng, 'hair'), cloth=pick(rng, 'coat'), pants=pick(rng, 'pants'),
              shoes=pick(rng, 'shoes'), style=styles or rng.choice(['short', 'short', 'bob', 'long', 'bun', 'hood', 'cap', 'bald']),
              hero=hero, coat=rng.random() < 0.4, hood=rng.random() < 0.12, seed=rng.random())
    if rng.random() < 0.3:
        kw['sleeves'] = 'short'
    ch = Hm.Human(coll, f'p{rng.randint(0, 99999)}', **kw)
    umb = None
    if umbrella_p and rng.random() < umbrella_p:
        umb = umbrella(ch.rig, 'hand.R', coll, pick(rng, 'umb'), scale=H / 1.65)
    period = anim.walk_period(speed, H, run)
    t0 = rng.uniform(0, period)
    for f in range(int(f0), int(f1) + 1):
        t = (f - f0) / timeline.effective_fps()
        s = start + speed * t
        p, yaw = path.at(s, end_behavior='exit')
        act = anim.gait(t0 + t, period, speed, H, width=ch.width, run=run, duty=0.38 if run else 0.62)
        act['pelvis'] = (act['pelvis'][0], act['pelvis'][1], act['pelvis'][2] + (p.z if hasattr(p, 'z') else 0))
        if umb:
            act['hands'] = dict(act['hands'])
            act['hands']['R'] = (0.11 * H, 0.05 * H, 0.72 * H)   # raised, shaft vertical above the head
            act['hand_dir'] = {'R': (0, 0, -1)}
            act['hand_twist'] = {'R': 0.0}
        ch.pose(p, yaw, act)
        ch.rig.key(f)
    return ch


def stander(coll, rng, f0, f1, x, y, yaw, H=None, act_fn=None, hero=False, **kw):
    H = H or rng.uniform(1.5, 1.8)
    base = dict(H=H, skin=pick(rng, 'skin'), hair=pick(rng, 'hair'), cloth=pick(rng, 'coat'), pants=pick(rng, 'pants'),
                shoes=pick(rng, 'shoes'), style=rng.choice(['short', 'bob', 'long', 'bun', 'cap', 'bald']), hero=hero, coat=rng.random() < 0.4, seed=rng.random())
    base.update(kw)
    ch = Hm.Human(coll, f's{rng.randint(0, 99999)}', **base)
    seed = rng.randint(0, 999)
    for f in range(int(f0), int(f1) + 1, 2):
        t = (f - f0) / timeline.effective_fps()
        act = act_fn(t, anim.idle(t, H, seed)) if act_fn else anim.idle(t, H, seed)
        ch.pose((x, y, 0), yaw, act)
        ch.rig.key(f)
    return ch
