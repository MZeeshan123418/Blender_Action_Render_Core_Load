"""camera — shot camera with smooth moves, handheld noise, DOF. Keys are baked per frame."""
import bpy, math, random
from mathutils import Matrix, Vector
from . import bcommon as bc, anim
from film import timeline

D2R = math.pi / 180


def make(sc, coll, lens=35.0, fstop=None, sensor=36.0, clip=(0.05, 20000.0)):
    d = bpy.data.cameras.new('cam')
    d.lens = lens
    d.sensor_width = sensor
    d.clip_start, d.clip_end = clip
    ob = bpy.data.objects.new('cam', d)
    sc.collection.objects.link(ob)
    sc.camera = ob
    if fstop:
        d.dof.use_dof = True
        d.dof.aperture_fstop = fstop
    return ob


def _cr(points, t):
    """Catmull-Rom through a list of Vector points, t in 0..1 over segments."""
    n = len(points) - 1
    if n <= 0:
        return points[0].copy()
    x = min(max(t, 0.0), 1.0) * n
    i = min(int(x), n - 1)
    u = x - i
    p0 = points[max(i - 1, 0)]
    p1, p2 = points[i], points[i + 1]
    p3 = points[min(i + 2, n)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u)


def move(cam, keys, f0, f1, ease=anim.smoother, shake=0.0, freq=1.0, seed=0, roll=0.0, lens_keys=None, step=1, hold_first=0, hold_last=0):
    """keys: list of (position, target) control points (or (pos, target, lens)). Bake per frame with easing.
    shake: handheld amplitude in metres (random smooth)."""
    pos = [Vector(k[0]) for k in keys]
    tgt = [Vector(k[1]) for k in keys]
    n = f1 - f0
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    last = None
    for f in range(int(f0), int(f1) + 1, step):
        u = (f - f0) / max(n, 1)
        s = ease(u)
        p, t = _cr(pos, s), _cr(tgt, s)
        if shake:
            w = (f - 1) / timeline.effective_fps()
            p = p + Vector((shake * (math.sin(w * 1.7 * freq + ph[0]) * 0.6 + math.sin(w * 3.9 * freq + ph[1]) * 0.4),
                            shake * (math.sin(w * 1.3 * freq + ph[2]) * 0.6 + math.sin(w * 4.7 * freq + ph[3]) * 0.4),
                            shake * (math.sin(w * 2.1 * freq + ph[4]) * 0.5 + math.sin(w * 5.3 * freq + ph[5]) * 0.5)))
        cam.location = p
        d = t - p
        q = d.to_track_quat('-Z', 'Y')
        cam.rotation_mode = 'XYZ'
        e = q.to_euler()
        if last:
            e.make_compatible(last)
        last = e.copy()
        if roll:
            e.rotate_axis('Z', roll)
        cam.rotation_euler = e
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)
        if lens_keys:
            cam.data.lens = _cr([Vector((v, 0, 0)) for v in lens_keys], s).x
            cam.data.keyframe_insert('lens', frame=f)
        if cam.data.dof.use_dof:
            cam.data.dof.focus_distance = max(d.length, 0.1)
            cam.data.keyframe_insert('dof.focus_distance', frame=f)
    return cam


def impulse_shake(cam, events):
    """Add bounded, decaying impact impulses through a parent rig.

    events are (frame, amplitude_xyz_metres, decay_seconds, frequency_hz).
    Base camera keys remain untouched; offsets never accumulate from a prior frame.
    """
    if not events:
        return cam
    rig = bpy.data.objects.new('camera_impulse_rig', None)
    rig.empty_display_type = 'PLAIN_AXES'
    collection = cam.users_collection[0] if cam.users_collection else bpy.context.scene.collection
    collection.objects.link(rig)
    # The identity parent preserves the already-authored world-space camera path.
    cam.parent = rig
    cam.matrix_parent_inverse = Matrix.Identity(4)
    for axis, phase in enumerate((0.0, 1.7, 2.8)):
        terms = []
        for start_frame, amplitude, decay, frequency in events:
            decay = max(float(decay), 0.01)
            frequency = max(float(frequency), 0.01)
            start_time = (float(start_frame) - 1.0) / timeline.effective_fps()
            age = f"max(0,((frame-1)/{timeline.effective_fps():.8f}-{start_time:.8f}))"
            gate = f"max(0,min(1,(frame-{int(start_frame)}+1)/2.0))"
            amp = float(amplitude[axis])
            terms.append(
                f"({amp:.5f}*exp(-({age})/{decay:.5f})*"
                f"sin(({age})*{(2*math.pi)*frequency:.5f}+{phase:.4f})*({gate}))"
            )
        fc = rig.driver_add('location', axis)
        fc.driver.type = 'SCRIPTED'
        fc.driver.expression = '+'.join(terms) if terms else '0.0'
    return cam


def look(cam, pos, target, lens=None, fstop=None, focus_dist=None):
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_mode = 'XYZ'
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if lens:
        cam.data.lens = lens
    if fstop:
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = fstop
        cam.data.dof.focus_distance = focus_dist or d.length
    return cam


def frame_subject(cam, subject, dist=None, lens=None):
    """Place camera at `dist` from subject along its current view direction and focus on it."""
    view = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
    cam.location = Vector(subject) - view * (dist or 5.0)
    if lens:
        cam.data.lens = lens
    d = Vector(subject) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if cam.data.dof.use_dof:
        cam.data.dof.focus_distance = d.length
    return cam
