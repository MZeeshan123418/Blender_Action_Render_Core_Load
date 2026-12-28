import bpy, sys, os, math, time, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from cityfilm import bcommon as bc, geom, materials as M, city, look, sets_roof as SR, heroes, anim, camera as C
sc = bc.empty_scene('Dbg')
coll = bc.get_coll('SET'); lights = bc.get_coll('LIGHTS'); ch = bc.get_coll('CH')
rng = random.Random(21); mt = city.mats()
A = SR.roof(sc, coll, lights, rng, mt, state='alive', seed=21)
mira = heroes.mira(ch, 'child')
cr = A['crates'][7]
act = anim.crouch(0.0, mira.H, depth=0.9); act['hands'] = {'L': (0.1, 0.32, 0.75), 'R': (-0.05, 0.34, 0.70)}; act['head'] = (0.5, 0, 0)
mira.pose((cr[0] + 0.55, cr[1] - 0.6, 0), 0.0, act)
me = mira.rig.mesh; arm = mira.rig.arm
print('mesh', me.name, 'hide_render', me.hide_render, 'in scene', me.users_collection, [c.name for c in me.users_collection], 'parent', me.parent.name if me.parent else None)
print('arm', arm.name, 'loc', tuple(arm.location), 'hide', arm.hide_render)
print('colls', [(c.name, len(c.objects)) for c in bpy.data.collections])
print('scene colls', [c.name for c in sc.collection.children])
print('pb head pos', tuple(arm.pose.bones['head'].head), 'mesh verts', len(me.data.vertices), 'vgroups', [g.name for g in me.vertex_groups][:5])
dg = bpy.context.evaluated_depsgraph_get(); ev = me.evaluated_get(dg); print('eval bounds z', min(v.co.z for v in ev.data.vertices), max(v.co.z for v in ev.data.vertices), 'x', min(v.co.x for v in ev.data.vertices), max(v.co.x for v in ev.data.vertices))
