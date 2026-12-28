"""rig — analytic-IK rig base (no IK constraints): joint positions are computed in Python per frame
and baked to keyframes, so posing is deterministic (safe for out-of-order chunked rendering) and
cannot flip. Conventions: character faces +Y locally; right = +X; up = +Z. Angles in radians."""
import bpy, math
from mathutils import Vector, Matrix, Euler, Quaternion
from . import bcommon as bc, geom

UP = Vector((0, 0, 1))


def rot(axis, ang):
    return Matrix.Rotation(ang, 3, axis)


def two_bone(S, T, l1, l2, pole):
    """Analytic 2-bone IK. Returns (elbow, clamped_target)."""
    v = T - S
    d = v.length
    if d < 1e-6:
        v = Vector((0, 0, -1e-6)); d = 1e-6
    dmax = (l1 + l2) * 0.998
    if d > dmax:
        v = v * (dmax / d); d = dmax
    dirv = v / d
    T2 = S + v
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = pole - dirv * pole.dot(dirv)
    if p.length < 1e-5:
        p = Vector((0, 1, 0)) - dirv * dirv.y
    p.normalize()
    E = S + dirv * a + p * h
    return E, T2


def fwd(yaw):
    return Vector((-math.sin(yaw), math.cos(yaw), 0.0))


def rgt(yaw):
    return Vector((math.cos(yaw), math.sin(yaw), 0.0))


def tilt_dir(pitch_fwd, roll_right, yaw):
    """Unit 'up-ish' direction: pitch>0 leans toward forward, roll>0 leans toward right, in the yaw frame."""
    f, r = fwd(yaw), rgt(yaw)
    return (rot(f, roll_right) @ rot(r, -pitch_fwd)) @ UP


class Parts:
    """Collects small part meshes (world space) tagged with a bone, a colour and a material slot."""

    def __init__(self):
        self.v, self.f, self.mat, self.sm, self.col, self.groups = [], [], [], [], [], {}

    def add(self, ob, bone, color, mat):
        Mtx = Matrix.LocRotScale(Vector(ob.location), Euler(ob.rotation_euler), Vector(ob.scale))
        me = ob.data
        base = len(self.v)
        self.v.extend(tuple(Mtx @ v.co) for v in me.vertices)
        c = (color[0], color[1], color[2], 1.0)
        self.col.extend([c] * len(me.vertices))
        for p in me.polygons:
            self.f.append([base + i for i in p.vertices])
            self.mat.append(mat)
            self.sm.append(p.use_smooth)
        self.groups.setdefault(bone, []).extend(range(base, len(self.v)))
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(me)


def build_skinned(parts, coll, name, arm, mats):
    """One skinned mesh: rigid vertex groups per bone, colour attribute, material slots, armature modifier."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(parts.v, [], parts.f)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', parts.mat)
    me.polygons.foreach_set('use_smooth', parts.sm)
    me.validate(verbose=False)
    me.update()
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', [c for col in parts.col for c in col])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = arm
    mod = ob.modifiers.new('arm', 'ARMATURE')
    mod.object = arm
    for bone, idxs in parts.groups.items():
        vg = ob.vertex_groups.new(name=bone)
        vg.add(idxs, 1.0, 'REPLACE')
    return ob


class Rig:
    """Armature + pose math. spec: list of (name, head, tail, parent, connect)."""

    def __init__(self, coll, name, spec):
        self.name = name
        ad = bpy.data.armatures.new(name)
        self.arm = bpy.data.objects.new(name, ad)
        coll.objects.link(self.arm)
        self.arm.show_in_front = True
        ad.display_type = 'OCTAHEDRAL'
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode='EDIT')
        self.spec = {}
        for (bn, head, tail, parent, connect) in spec:
            eb = ad.edit_bones.new(bn)
            eb.head, eb.tail = head, tail
            eb.roll = 0.0
            self.spec[bn] = (Vector(head), Vector(tail), parent, connect)
        for (bn, head, tail, parent, connect) in spec:
            if parent:
                ad.edit_bones[bn].parent = ad.edit_bones[parent]
                ad.edit_bones[bn].use_connect = bool(connect)
        bpy.ops.object.mode_set(mode='OBJECT')
        self.rest = {b.name: b.matrix_local.copy() for b in ad.bones}
        self.len = {b.name: b.length for b in ad.bones}
        self.restdir = {n: (self.spec[n][1] - self.spec[n][0]).normalized() for n in self.spec}
        self.pb = {p.name: p for p in self.arm.pose.bones}
        for p in self.pb.values():
            p.rotation_mode = 'QUATERNION'
        self.parent = {n: self.spec[n][2] for n in self.spec}
        self.posed, self.lastq, self.mesh = {}, {}, None

    def bone_dir(self, name):
        return self.posed[name].col[1].xyz.normalized()

    def tail(self, name):
        return self.posed[name].translation + self.bone_dir(name) * self.len[name]

    def _matrix(self, name, d, twist):
        R = self.rest[name]
        q = self.restdir[name].rotation_difference(d.normalized())
        M = q.to_matrix().to_4x4() @ R
        if twist:
            M = Matrix.Rotation(twist, 4, d) @ M
        return M

    def place(self, name, head, d, twist=0.0):
        """Pose bone with its head at world position head, pointing along d."""
        M = self._matrix(name, d, twist)
        M.translation = Vector(head)
        self.set(name, M)

    def chain(self, name, d, twist=0.0):
        """Connected bone: head at parent's tail."""
        self.place(name, self.tail(self.parent[name]), d, twist)

    def set(self, name, M):
        pb = self.pb[name]
        par = self.parent[name]
        if par is None:
            A = self.rest[name].inverted()
        else:
            A = (self.posed[par] @ (self.rest[par].inverted() @ self.rest[name])).inverted()
        pb.matrix_basis = A @ M
        self.posed[name] = M.copy()

    def rest_offset(self, bone, p):
        """World point p (rest pose) expressed in the rest frame of bone: posed point = posed[bone] @ off."""
        return self.rest[bone].inverted() @ Vector(p)

    def key(self, frame, sparse_scale=False):
        for n in self.posed:
            pb = self.pb[n]
            q = pb.rotation_quaternion.copy()
            if n in self.lastq and self.lastq[n].dot(q) < 0:
                pb.rotation_quaternion = -q
            self.lastq[n] = pb.rotation_quaternion.copy()
            pb.keyframe_insert('location', frame=frame, group=n)
            pb.keyframe_insert('rotation_quaternion', frame=frame, group=n)

    def attach(self, ob, bone):
        """Parent object rigidly to a bone keeping its current world transform (rest pose)."""
        Pw = self.arm.matrix_world @ self.rest[bone] @ Matrix.Translation((0, self.len[bone], 0))
        world = Matrix.LocRotScale(Vector(ob.location), Euler(ob.rotation_euler), Vector(ob.scale))
        ob.parent = self.arm
        ob.parent_type = 'BONE'
        ob.parent_bone = bone
        ob.matrix_parent_inverse = Pw.inverted()
        loc, q, s = world.decompose()
        ob.location, ob.rotation_mode, ob.rotation_quaternion, ob.scale = loc, 'QUATERNION', q, s
        return ob

    def verify(self, tol=1e-4):
        """Numeric check that Blender's evaluated pose equals the intended matrices."""
        bpy.context.view_layer.update()
        worst = 0.0
        for n, M in self.posed.items():
            worst = max(worst, (self.pb[n].matrix.translation - M.translation).length,
                        (self.pb[n].matrix.col[1].xyz - M.col[1].xyz).length)
        return worst < tol, worst
