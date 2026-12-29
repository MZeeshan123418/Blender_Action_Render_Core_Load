"""shot — framework for one shot = one scene = one .blend (built by a single Blender process)."""
import bpy, math, os, random, sys
from mathutils import Vector
from . import bcommon as bc, geom, city, look, anim, camera as C
from film import timeline
from .rig import UP, fwd, rgt


class Shot:
    def __init__(self, sid, seed=0):
        self.sid = sid
        shot_row = next((row for row in timeline.layout() if row[0] == sid and row[1] == 'shot'), None)
        if shot_row is None:
            raise KeyError(f"shot {sid!r} is missing from timeline.layout()")
        self.nf = int(round(shot_row[3] * timeline.FPS))
        self.sc = bc.empty_scene(sid)
        self.sc.render.fps = timeline.FPS
        self.sc.render.fps_base = 1.0  # authored seconds use the declared project frame rate
        self.sc.frame_start, self.sc.frame_end = 1, self.nf
        self.coll = bc.get_coll('SET')
        self.lights = bc.get_coll('LIGHTS')
        self.ch = bc.get_coll('CHARS')
        self.crowdc = bc.get_coll('CROWD')
        self.fxc = bc.get_coll('FX')
        self.rng = random.Random(seed)
        self.mt = city.mats()
        self.heroes = []

    def cam(self, lens=35, fstop=None):
        self.camera = C.make(self.sc, self.coll, lens=lens, fstop=fstop)
        return self.camera

    def look(self, **kw):
        return look.finish(self.sc, **kw)

    def seconds(self, f):
        return (f - 1) / float(timeline.FPS)

    def save(self, path):
        self.sc.frame_set(1)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
        print(f'SAVED {path} frames={self.nf} objects={len(bpy.data.objects)}', flush=True)


def to_local(pos, root, yaw):
    """World point -> character-local coords (x right, y forward, z up)."""
    r, f = rgt(yaw), fwd(yaw)
    d = Vector(pos) - Vector(root)
    return (d.dot(r), d.dot(f), d.z)


def bake_walk(ch, f0, f1, path, speed, start=0.0, run=False, act_mod=None, key_every=1, t0=0.0, yaw_off=0.0, root_z=0.0):
    """Hero walking along path. Returns dict frame -> (pos, yaw)."""
    period = anim.walk_period(speed, ch.H, run)
    out = {}
    for f in range(int(f0), int(f1) + 1, key_every):
        t = t0 + (f - f0) / float(timeline.FPS)
        s = start + speed * (f - f0) / float(timeline.FPS)
        p, yaw = path.at(s, end_behavior='error')
        act = anim.gait(t, period, speed, ch.H, width=ch.width, run=run, duty=0.38 if run else 0.62)
        if act_mod:
            act = act_mod(f, act, p, yaw)
        ch.pose((p.x, p.y, p.z + root_z), yaw + yaw_off, act)
        ch.rig.key(f)
        out[f] = (p, yaw)
    return out


def bake_still(ch, f0, f1, root, yaw, act_fn, key_every=2, yaw_fn=None):
    for f in range(int(f0), int(f1) + 1, key_every):
        act = act_fn(f, (f - 1) / float(timeline.FPS))
        ch.pose(root, yaw_fn(f) if yaw_fn else yaw, act)
        ch.rig.key(f)


def hand_at(root, yaw, world, z=None):
    l = to_local(world, root, yaw)
    return (l[0], l[1], l[2] if z is None else z)


def prop_attached(sh, kind, ch, bone, local_offset=(0, 0, 0)):
    """Create a hero prop and attach it to a character's bone (rest pose), offset in world coords from the bone tail."""
    from . import sets_roof as SR
    ob = SR.props(sh.ch, sh.mt, kind)
    rig = ch.rig
    tt = (rig.arm.matrix_world @ rig.rest[bone] @ Matrix.Translation((0, rig.len[bone] * 0.6, 0))).translation
    ob.location = tt + Vector(local_offset)
    rig.attach(ob, bone)
    return ob

def handoff_prop_frame(ob, source_rig, source_bone, target_rig, target_bone,
                       alpha, frame, source_offset=(0, 0, 0),
                       target_offset=(0, 0, 0), source_anchor='tail',
                       target_anchor='origin'):
    """Key one prop moving continuously from a giver grip to a receiver anchor.

    Rig matrices are world-space pose matrices. The same object is evaluated on
    every frame; no scale-zero duplicate or visibility cross-fade is used.
    Offsets are expressed in each bone's local orientation.
    """
    u = max(0.0, min(1.0, float(alpha)))
    sm = source_rig.posed[source_bone]
    tm = target_rig.posed[target_bone]
    sq = sm.to_quaternion()
    tq = tm.to_quaternion()
    sp = source_rig.tail(source_bone) if source_anchor == 'tail' else sm.translation.copy()
    tp = target_rig.tail(target_bone) if target_anchor == 'tail' else tm.translation.copy()
    sp = sp + (sq @ Vector(source_offset))
    tp = tp + (tq @ Vector(target_offset))
    ob.parent = None
    ob.location = sp.lerp(tp, u)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = sq.slerp(tq, u)
    ob.keyframe_insert(data_path='location', frame=frame)
    ob.keyframe_insert(data_path='rotation_quaternion', frame=frame)
    return ob


from mathutils import Matrix


def backpack(sh, ch, color=0x3A5A8A):
    from . import materials as M
    box = geom.box('backpack', (0.3, 0.16, 0.38), (0, 0, 0), mat=M.flat(f'bp_{color:06x}', color, 0.8), coll=sh.ch, bevel=0.02)
    rig = ch.rig
    bone = 'chest'
    tt = (rig.arm.matrix_world @ rig.rest[bone]).translation
    # behind the chest, in the character's rest frame (faces +Y): back = -Y
    box.location = tt + Vector((0, -0.14, 0.02))
    box.rotation_euler = (0, 0, 0)
    rig.attach(box, bone)
    return box


def armband(sh, ch, side='L', color=0xE8C21F):
    from . import materials as M
    r = ch.rig
    bone = f'upper_arm.{side}'
    S = r.rest[bone].translation
    E = S + r.restdir[bone] * r.len[bone] * 0.55
    band = geom.cyl('armband', 0.04 * ch.H, 0.09 * ch.H, 10, loc=E, mat=M.flat(f'band_{color:06x}', color, 0.7), coll=sh.ch, pivot='center')
    band.rotation_mode = 'QUATERNION'
    band.rotation_quaternion = r.restdir[bone].to_track_quat('Z', 'Y')
    band.rotation_mode = 'XYZ'
    r.attach(band, bone)
    return band


