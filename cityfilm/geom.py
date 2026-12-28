"""geom — raw mesh builders (boxes with metre UVs, cylinders, spheres, planes, curves, text)."""
import bpy, math
from mathutils import Vector
from . import bcommon as bc

TAU = math.tau


def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, coll=None, bevel=0.0, pivot='bottom', uv=True, scale=(1, 1, 1)):
    sx, sy, sz = size
    x, y = sx / 2, sy / 2
    z0 = -sz / 2 if pivot == 'center' else 0.0
    z1 = z0 + sz
    v = [(-x, -y, z0), (x, -y, z0), (x, y, z0), (-x, y, z0), (-x, -y, z1), (x, -y, z1), (x, y, z1), (-x, y, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    uvs = []
    if uv:
        for fi, face in enumerate(f):
            for vi in face:
                vx, vy, vz = v[vi]
                if fi in (0, 1):
                    uvs.append((vx + x, vy + y))
                elif fi == 2:
                    uvs.append((vx + x, vz - z0))
                elif fi == 3:
                    uvs.append((vy + y, vz - z0))
                elif fi == 4:
                    uvs.append((x - vx, vz - z0))
                else:
                    uvs.append((y - vy, vz - z0))
    ob = bc.mesh_obj(name, v, f, coll, mat, uvs=uvs if uv else None)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    if bevel > 0:
        mod = ob.modifiers.new('bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(60)
    return ob


def cyl(name, r, h, n=16, r_top=None, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, coll=None, smooth=True, caps=True,
        pivot='bottom', scale=(1, 1, 1), arc=TAU):
    rt = r if r_top is None else r_top
    z0 = -h / 2 if pivot == 'center' else 0.0
    v = []
    closed = abs(arc - TAU) < 1e-6
    cnt = n if closed else n + 1
    for i in range(cnt):
        a = arc * i / n
        v.append((r * math.cos(a), r * math.sin(a), z0))
    for i in range(cnt):
        a = arc * i / n
        v.append((rt * math.cos(a), rt * math.sin(a), z0 + h))
    f = []
    rng = n if closed else n
    for i in range(rng):
        j = (i + 1) % cnt
        f.append((i, j, cnt + j, cnt + i))
    smooth_faces = len(f)
    if caps and closed:
        f.append(tuple(range(cnt - 1, -1, -1)))
        f.append(tuple(range(cnt, 2 * cnt)))
    ob = bc.mesh_obj(name, v, f, coll, mat)
    me = ob.data
    me.polygons.foreach_set('use_smooth', [i < smooth_faces and smooth for i in range(len(me.polygons))])
    me.update()
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    return ob


def sphere(name, r=1.0, seg=12, ring=8, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), mat=None, coll=None):
    v = [(0, 0, r)]
    for j in range(1, ring):
        phi = math.pi * j / ring
        z, rr = r * math.cos(phi), r * math.sin(phi)
        for i in range(seg):
            a = TAU * i / seg
            v.append((rr * math.cos(a), rr * math.sin(a), z))
    v.append((0, 0, -r))
    f = []
    for i in range(seg):
        f.append((0, 1 + i, 1 + (i + 1) % seg))
    for j in range(ring - 2):
        a0 = 1 + j * seg
        b0 = 1 + (j + 1) * seg
        for i in range(seg):
            f.append((a0 + i, b0 + i, b0 + (i + 1) % seg, a0 + (i + 1) % seg))
    b = 1 + (ring - 2) * seg
    p = len(v) - 1
    for i in range(seg):
        f.append((b + i, p, b + (i + 1) % seg))
    ob = bc.mesh_obj(name, v, f, coll, mat, smooth=True)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    return ob


def plane(name, sx, sy, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, coll=None, subdiv=0):
    x, y = sx / 2, sy / 2
    if subdiv <= 0:
        v = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)]
        f = [(0, 1, 2, 3)]
    else:
        n = subdiv + 1
        v = [(-x + sx * i / subdiv, -y + sy * j / subdiv, 0.0) for j in range(n) for i in range(n)]
        f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(subdiv) for i in range(subdiv)]
    uvs = [(p[0] + x, p[1] + y) for face in f for k in face for p in [v[k]]]
    ob = bc.mesh_obj(name, v, f, coll, mat, uvs=uvs)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def disc(name, r, n=16, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, coll=None):
    v = [(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), 0) for i in range(n)]
    ob = bc.mesh_obj(name, v, [tuple(range(n))], coll, mat)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def tube(name, points, radius=0.05, mat=None, coll=None, res=3, bevel_res=2, loc=(0, 0, 0), taper=None):
    """Poly-curve with round bevel — pipes, cables, branches."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel_res
    cu.resolution_u = res
    cu.fill_mode = 'FULL'
    sp = cu.splines.new('POLY')
    sp.points.add(len(points) - 1)
    for i, p in enumerate(points):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
        if taper:
            sp.points[i].radius = taper[i] if not isinstance(taper, (int, float)) else taper
    ob = bpy.data.objects.new(name, cu)
    if mat is not None:
        cu.materials.append(mat)
    coll.objects.link(ob)
    ob.location = loc
    return ob


def bezier_tube(name, points, radius=0.05, mat=None, coll=None, res=8):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.resolution_u = res
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for i, p in enumerate(points):
        bp = sp.bezier_points[i]
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cu)
    if mat is not None:
        cu.materials.append(mat)
    coll.objects.link(ob)
    return ob


def text_obj(name, body, size=1.0, font_path=None, extrude=0.03, mat=None, coll=None, loc=(0, 0, 0), rot=(0, 0, 0),
             align='CENTER', bold=False, spacing=1.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.space_character = spacing
    if font_path:
        f = bpy.data.fonts.get(body[:8]) or bpy.data.fonts.load(font_path)
        cu.font = f
    ob = bpy.data.objects.new(name, cu)
    if mat is not None:
        cu.materials.append(mat)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def quad_strip(name, pts_a, pts_b, mat=None, coll=None, smooth=False):
    """Ribbon between two point lists of equal length."""
    n = len(pts_a)
    v = [tuple(p) for p in pts_a] + [tuple(p) for p in pts_b]
    f = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    uvs = [(i / (n - 1), 0) for i in range(n)] + [(i / (n - 1), 1) for i in range(n)]
    return bc.mesh_obj(name, v, f, coll, mat, uvs=uvs, smooth=smooth)


def instance(name, src_obj, coll, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """Linked duplicate sharing mesh data — cheap crowds/props."""
    ob = bpy.data.objects.new(name, src_obj.data)
    for m in src_obj.modifiers:
        pass  # modifiers are not shared; keep source simple
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    coll.objects.link(ob)
    return ob


def cyl_between(name, p0, p1, r0, r1=None, n=10, mat=None, coll=None):
    """Cylinder from point p0 (radius r0) to p1 (radius r1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    ob = cyl(name, r0, d.length, n, r_top=r1, loc=p0, mat=mat, coll=coll)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.to_track_quat('Z', 'Y')
    ob.rotation_mode = 'XYZ'
    return ob


def hair_cap(name, c, r, th_front, th_side, th_back, seg=14, rings=7, offset=(0, 0, 0), mat=None, coll=None):
    """Partial ellipsoid shell (hair/hood/helmet). Polar cut angle varies by azimuth: front (phi=0), side, back.
    th_* in radians from the top. Returns object with smooth shading."""
    cx, cy, cz = c
    ox, oy, oz = offset
    rx, ry, rz = r
    mid = 0.5 * (th_front + th_back)
    verts = [(cx + ox, cy + oy, cz + oz + rz)]
    for i in range(1, rings + 1):
        for j in range(seg):
            phi = TAU * j / seg
            th_max = th_front + (th_back - th_front) * (1 - math.cos(phi)) / 2 + (th_side - mid) * math.sin(phi) ** 2
            th = th_max * i / rings
            verts.append((cx + ox + rx * math.sin(th) * math.sin(phi),
                          cy + oy + ry * math.sin(th) * math.cos(phi),
                          cz + oz + rz * math.cos(th)))
    faces = []
    for j in range(seg):
        faces.append((0, 1 + (j + 1) % seg, 1 + j))
    for i in range(rings - 1):
        a0, b0 = 1 + i * seg, 1 + (i + 1) * seg
        for j in range(seg):
            faces.append((a0 + j, b0 + j, b0 + (j + 1) % seg, a0 + (j + 1) % seg))
    return bc.mesh_obj(name, verts, faces, coll, mat, smooth=True)


def join_meshes(name, objects, coll, remove_src=True):
    """Merge simple meshes into one (for static props to cut object count). No bpy.ops needed."""
    verts, faces, mats, mids = [], [], [], []
    matmap = {}
    for ob in objects:
        me = ob.data
        if not isinstance(me, bpy.types.Mesh):
            continue
        base = len(verts)
        mw = ob.matrix_world
        off = len(mats)
        for m in me.materials:
            if m.name not in matmap:
                matmap[m.name] = len(mats)
                mats.append(m)
        for v in me.vertices:
            verts.append(tuple(mw @ v.co))
        for p in me.polygons:
            faces.append(tuple(base + i for i in p.vertices))
            mids.append(matmap[me.materials[p.material_index].name] if me.materials else 0)
    ob = bc.mesh_obj(name, verts, faces, coll)
    for m in mats:
        ob.data.materials.append(m)
    ob.data.polygons.foreach_set('material_index', mids)
    if remove_src:
        for o in objects:
            bpy.data.objects.remove(o, do_unlink=True)
    return ob
