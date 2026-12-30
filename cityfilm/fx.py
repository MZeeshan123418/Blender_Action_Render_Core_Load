"""Deterministic bounded effects. Kinematic approximations are not substitutes for fluid/rigid-body solvers."""
import bpy, math, random
from mathutils import Vector
from . import bcommon as bc, geom
from . import materials as M
from film import timeline

TAU = math.tau
FPS = float(timeline.effective_fps())


def seconds_expr():
    return f"((frame-1)/{FPS:.8f})"


def drv(ob, path, expr, index=None):
    fc = ob.driver_add(path) if index is None else ob.driver_add(path, index)
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = expr
    return fc


def _positive(value, label):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{label} must be finite and positive")
    return value


def _fade(age, life, fade):
    return f"max(0,min(1,({age})/{fade:.6f},({life:.6f}-({age}))/{fade:.6f}))"


def rain_mat(name='rain', color=(0.75, 0.85, 1.0), strength=0.35, speed=0.9):
    """Shader phase speed is cycles per second."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = M.NT(m)
    uv = nt.n('ShaderNodeUVMap')
    sep = nt.sep(uv)
    nt.math('MULTIPLY_ADD', (sep, 0), 17.0, (sep, 1))
    mapping = nt.n('ShaderNodeMapping')
    nt.t.links.new(uv.outputs[0], mapping.inputs['Vector'])
    fc = mapping.inputs['Location'].driver_add('default_value', 1)
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = f"{seconds_expr()}*{float(speed):.6f}"
    mp = nt.sep(mapping)
    phase = nt.math('FRACT', nt.math('ADD', (mp, 1), nt.math('MULTIPLY', (mp, 0), 11.0)))
    lit = nt.math('POWER', nt.math('MULTIPLY', phase, 4.0), 3.0)
    out = nt.n('ShaderNodeOutputMaterial')
    transparent = nt.n('ShaderNodeBsdfTransparent')
    emission = nt.n('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (*color, 1)
    emission.inputs['Strength'].default_value = strength
    mix = nt.n('ShaderNodeMixShader')
    nt._feed(mix, 0, lit)
    nt.t.links.new(transparent.outputs[0], mix.inputs[1])
    nt.t.links.new(emission.outputs[0], mix.inputs[2])
    nt.t.links.new(mix.outputs[0], out.inputs[0])
    m.blend_method = 'BLEND'
    return m


def rain(coll, box, density=0.07, seed=0, length=(0.25, 0.5), width=0.006,
        mat=None, wind=(0.06, 0.02), scene=None, surface_clearance=0.06):
    """Build rain streaks only in the exposed vertical column above the first surface.

    When scene is supplied, each sample ray-casts downward against evaluated geometry.
    The lower endpoint stops just above the first roof/awning/ground hit. This is a
    static streak approximation; close-ups still need animated drops, splash, wetness
    and runoff at the surface.
    """
    x0,y0,z0,x1,y1,z1 = map(float,box)
    if not (x0<x1 and y0<y1 and z0<z1):
        raise ValueError("rain box must have positive volume")
    depsgraph = bpy.context.evaluated_depsgraph_get() if scene is not None else None
    if scene is not None and bpy.context.scene != scene:
        raise RuntimeError("rain occlusion requires the supplied scene to be active in Blender context")
    rng = random.Random(seed)
    count = int((x1-x0)*(y1-y0)*(z1-z0)*density)
    verts,faces,uvs = [],[],[]
    for _ in range(count):
        x,y = rng.uniform(x0,x1),rng.uniform(y0,y1)
        lower = z0
        if scene is not None:
            origin = Vector((x,y,z1+0.25))
            hit, location, normal, index, obj, matrix = scene.ray_cast(
                depsgraph, origin, Vector((0,0,-1)), distance=(z1-z0)+1.0
            )
            if hit:
                # An overhead roof at/above the emitter ceiling occludes this entire column.
                if location.z >= z1:
                    continue
                lower = max(z0, location.z + float(surface_clearance))
        max_column = z1-lower
        if max_column <= 0.04:
            continue
        streak_length = min(rng.uniform(*length),max_column)
        if streak_length <= 0.04:
            continue
        top_z = rng.uniform(lower+streak_length,z1) if max_column > streak_length else z1
        bottom_z = max(lower,top_z-streak_length)
        actual_length = top_z-bottom_z
        angle = rng.uniform(0,TAU)
        dx,dy = math.cos(angle)*width,math.sin(angle)*width
        wx,wy = float(wind[0])*actual_length,float(wind[1])*actual_length
        base = len(verts)
        # Quad is oriented upward in mesh coordinates but represents a downward-moving streak.
        verts += [(x-dx,y-dy,bottom_z),(x+dx,y+dy,bottom_z),
                  (x+dx+wx,y+dy+wy,top_z),(x-dx+wx,y-dy+wy,top_z)]
        faces.append((base,base+1,base+2,base+3))
        uvs += [(rng.random(),0),(rng.random(),0),(rng.random(),1),(rng.random(),1)]
    ob = bc.mesh_obj('rain',verts,faces,coll,mat or rain_mat(),uvs=uvs)
    ob.visible_shadow = False
    return ob


def drift(coll, mt, name, n, box, size=(0.02,0.05), speed=0.3, seed=0, mat=None,
          sway=0.3, direction='fall', lifetime=None, wind=(0.01,0.01),
          fade_seconds=0.65, center_z=None):
    """Finite particle field. speed/wind are m/s. Recycles only while opacity/scale is zero."""
    x0,y0,z0,x1,y1,z1 = map(float,box)
    if not (x0<x1 and y0<y1 and z0<z1):
        raise ValueError("particle box must have positive volume")
    if direction not in {'fall','rise','hover'}:
        raise ValueError("direction must be fall, rise or hover")
    speed = _positive(speed,"speed")
    height = z1-z0
    requested_life = _positive(lifetime,"lifetime") if lifetime is not None else (8.0 if direction == 'hover' else height/speed)
    # Reserve the longest possible travel for the slowest particle so no particle
    # exits the declared horizontal domain before its fade is complete.
    max_size = max(float(size[0]),float(size[1]))
    slowest_speed = speed*0.78
    life = min(requested_life, height/slowest_speed) if direction != 'hover' else requested_life
    fade_seconds = _positive(fade_seconds,"fade_seconds")
    rng = random.Random(seed)
    mat = mat or M.flat('flake',0xEEEEEE,0.6)
    t = seconds_expr()
    obs = []
    margin_x = abs(float(wind[0]))*life + abs(float(sway)) + max_size*1.5
    margin_y = abs(float(wind[1]))*life + abs(float(sway))*0.7 + max_size*1.5
    if margin_x*2 >= (x1-x0) or margin_y*2 >= (y1-y0):
        raise ValueError("particle wind/lifetime/sway exceed the declared x/y domain")
    for _ in range(int(n)):
        x,y = rng.uniform(x0+margin_x,x1-margin_x),rng.uniform(y0+margin_y,y1-margin_y)
        ph = rng.random()
        size_m = rng.uniform(*size)
        local_speed = speed*rng.uniform(0.78,1.22)
        particle_life = min(requested_life,height/local_speed) if direction != 'hover' else requested_life
        fade = min(fade_seconds,particle_life*0.22)
        age = f"fmod({t}+{ph*particle_life:.6f},{particle_life:.6f})"
        envelope = _fade(age,particle_life,fade)
        xexpr = f"{x:.4f}+{float(wind[0]):.4f}*({age})+{float(sway):.4f}*sin(({age})*0.7+{ph*TAU:.4f})"
        yexpr = f"{y:.4f}+{float(wind[1]):.4f}*({age})+{float(sway)*0.7:.4f}*cos(({age})*0.53+{ph*4.1:.4f})"
        if direction == 'fall':
            zexpr = f"{z1:.4f}-{local_speed:.4f}*({age})"
            spawn_z = z1
        elif direction == 'rise':
            zexpr = f"{z0:.4f}+{local_speed:.4f}*({age})"
            spawn_z = z0
        else:
            mid = float(center_z) if center_z is not None else (z0+z1)*0.5
            zexpr = f"{mid:.4f}+{min(float(sway)*0.35,height*0.05):.4f}*sin(({age})*0.45+{ph*3.7:.4f})"
            spawn_z = mid
        ob = geom.sphere(name,1,5,3,(x,y,spawn_z),scale=(size_m,size_m,size_m),mat=mat,coll=coll)
        ob.visible_shadow = False
        drv(ob,'location',xexpr,0)
        drv(ob,'location',yexpr,1)
        drv(ob,'location',zexpr,2)
        for axis in range(3):
            drv(ob,'scale',f"{size_m:.5f}*({envelope})",axis)
        obs.append(ob)
    return obs


def blink(ob, period_seconds, phase=0.0, lo=0.05, hi=1.0, axis=2):
    period = _positive(period_seconds,"period_seconds")
    t = seconds_expr()
    omega = TAU/period
    drv(ob,'scale',f"{lo:.3f}+{hi-lo:.3f}*max(0,min(1,(sin(({t})*{omega:.6f}+{phase:.3f})+0.2)*5))",axis)
    return ob


def light_pulse(light_ob, base, period_seconds, phase=0.0, lo=0.1):
    period = _positive(period_seconds,"period_seconds")
    t = seconds_expr()
    omega = TAU/period
    fc = light_ob.data.driver_add('energy')
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = f"{base:.2f}*({lo:.2f}+{1-lo:.2f}*max(0,min(1,(sin(({t})*{omega:.6f}+{phase:.3f})+0.3)*3)))"
    return light_ob


def steam(coll,x,y,z,n=5,h=2.5,r0=0.25,speed=0.35,seed=0,
          color=(0.8,0.82,0.85),alpha=0.12,wind=(0.025,0.01),fade_seconds=0.7):
    """Finite buoyant steam approximation from a hot/wet source; not a gas solver."""
    m = bpy.data.materials.get(f'steam_{alpha}')
    if m is None:
        m = bpy.data.materials.new(f'steam_{alpha}')
        m.use_nodes = True
        nt = M.NT(m)
        nt.principled(Base_Color=(*color,1),Roughness=1.0,Alpha=alpha)
        m.blend_method = 'BLEND'
    speed = _positive(speed,"speed")
    life = float(h)/speed
    fade = min(_positive(fade_seconds,"fade_seconds"),life*0.2)
    rng = random.Random(seed)
    t = seconds_expr()
    for _ in range(int(n)):
        ph = rng.random()
        s = r0*rng.uniform(0.8,1.3)
        ox,oy = rng.uniform(-0.1,0.1),rng.uniform(-0.1,0.1)
        age = f"fmod({t}+{ph*life:.6f},{life:.6f})"
        fraction = f"min(1,max(0,({age})/{life:.6f}))"
        envelope = _fade(age,life,fade)
        ob = geom.sphere('steam',1,7,5,(x+ox,y+oy,z),scale=(s,s,s),mat=m,coll=coll)
        drv(ob,'location',f"{x+ox:.4f}+{wind[0]:.4f}*({age})+0.12*sin(({age})*0.8+{ph*TAU:.4f})",0)
        drv(ob,'location',f"{y+oy:.4f}+{wind[1]:.4f}*({age})+0.10*cos(({age})*0.65+{ph*3.2:.4f})",1)
        drv(ob,'location',f"{z:.4f}+{h:.4f}*({fraction})",2)
        drv(ob,'scale',f"{s:.4f}*(0.25+1.6*({fraction}))*({envelope})",0)
        drv(ob,'scale',f"{s:.4f}*(0.25+1.6*({fraction}))*({envelope})",1)
        drv(ob,'scale',f"{s:.4f}*(0.35+1.5*({fraction}))*({envelope})",2)
        ob.visible_shadow = False


def fireball(coll,lights,mt,center,r=6.0,f=1.0,duration_seconds=1.6,
             color=(1.0,0.55,0.15),light_power=20000):
    """Art-directed ignition flash, not fluid simulation. Duration is seconds."""
    m = bpy.data.materials.new('fire')
    m.use_nodes = True
    nt = M.NT(m)
    emission = nt.emission_shader((*color,1),1.0)
    blackbody = nt.n('ShaderNodeBlackbody')
    blackbody.inputs['Temperature'].default_value = 2500
    nt._feed(emission,'Color',blackbody)
    frames = max(3,int(round(_positive(duration_seconds,"duration_seconds")*FPS)))
    ob = geom.sphere('fireball',1,10,7,center,mat=m,coll=coll)
    ob.visible_shadow = False
    for fr,sc,strength in ((f-1,0.01,0.0),(f+2,0.6,60.0),(f+frames*0.4,1.0,18.0),(f+frames,1.3,0.0)):
        ob.scale=(r*sc,r*sc,r*sc)
        ob.keyframe_insert('scale',frame=fr)
        emission.inputs['Strength'].default_value=strength
        emission.inputs['Strength'].keyframe_insert('default_value',frame=fr)
    flash = bc.point_light('flash',lights,center,(1.0,0.7,0.4),0,r)
    for fr,power in ((f-1,0.0),(f+1,light_power),(f+frames*0.5,light_power*0.2),(f+frames,0.0)):
        flash.data.energy=power
        flash.data.keyframe_insert('energy',frame=fr)
    smoke_material = bpy.data.materials.get('smoke')
    if smoke_material is None:
        smoke_material=bpy.data.materials.new('smoke')
        smoke_material.use_nodes=True
        M.NT(smoke_material).principled(Base_Color=(0.05,0.045,0.04,1),Roughness=1.0,Alpha=0.55)
        smoke_material.blend_method='BLEND'
    smoke_frames=frames*3
    for i in range(5):
        angle=TAU*i/5
        puff=geom.sphere('smoke',1,7,5,(center[0]+math.cos(angle)*r*0.3,center[1]+math.sin(angle)*r*0.3,center[2]),mat=smoke_material,coll=coll)
        puff.visible_shadow=False
        for fr,sc,rise in ((f,0.01,0.0),(f+1,0.05,0.0),(f+smoke_frames*0.45,1.3,r*1.6),(f+smoke_frames,2.2,r*3.5),(f+smoke_frames+int(FPS*0.8),0.01,r*4.2)):
            puff.scale=(r*sc*0.8,r*sc*0.8,r*sc*0.6)
            puff.location=(center[0]+math.cos(angle)*r*0.4*sc,center[1]+math.sin(angle)*r*0.4*sc,center[2]+rise)
            puff.keyframe_insert('scale',frame=fr)
            puff.keyframe_insert('location',frame=fr)
    return ob


def lance(coll,mt,top,bottom,width=0.8,f=1.0,duration_seconds=0.55,color=(0.85,0.92,1.0)):
    """Art-directed orbital flash. Tower damage and debris response are separate systems."""
    m = bpy.data.materials.new('lance')
    m.use_nodes=True
    nt=M.NT(m)
    emission=nt.emission_shader((*color,1),0.0)
    top,bottom=Vector(top),Vector(bottom)
    direction=bottom-top
    ob=geom.cyl('lance',width,direction.length,8,loc=top,mat=m,coll=coll)
    ob.rotation_mode='QUATERNION'
    ob.rotation_quaternion=direction.to_track_quat('Z','Y')
    ob.visible_shadow=False
    frames=max(2,int(round(_positive(duration_seconds,"duration_seconds")*FPS)))
    for fr,strength in ((f-3,0.0),(f-2,40.0),(f+frames,30.0),(f+frames+4,0.0)):
        emission.inputs['Strength'].default_value=strength
        emission.inputs['Strength'].keyframe_insert('default_value',frame=fr)
    return ob
