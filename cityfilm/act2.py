"""act2 — the Silent War: S05 signal, S06 panic, S07 lances, S07b drones, S07c roof burns, S08 siege engine, S08b high angle."""
import bpy, math, random
from mathutils import Vector
from film import timeline
from . import bcommon as bc, geom, city, look, sets_aerial as SA, sets_street as SS, sets_roof as SR, heroes, anim, fx, vehicles as V, nature, camera as C, crowd, quad
from .shot import Shot, bake_walk, bake_still, to_local, prop_attached, backpack, armband
from . import materials as M
D2R = math.pi / 180


def alert_panels(coll, mt, rng, n=5, f_on=1, y0=-60.0, text='避難 SHELTER'):
    """Red emergency panels that pop on at frame f_on."""
    obs = []
    for i in range(n):
        side = -1 if i % 2 else 1
        x, y, z = side * 6.25, y0 + 8 + i * 14 + rng.uniform(-2, 2), rng.uniform(8, 20)
        p = geom.box('alert', (0.12, 5.0, 3.0), (x, y, z), mat=mt['screen_red'], coll=coll, pivot='center')
        t = city.text_mesh(coll, f'alert{i}', text, 1.2, (x - side * 0.1, y, z), (D2R * 90, 0, D2R * 90 * -side), mt['neon_red'], cjk=True)
        for ob in (p, t):
            for f, s in ((1, 0.0), (f_on - 1, 0.0), (f_on, 1.0), (f_on + 3, 0.2), (f_on + 6, 1.0)):
                ob.scale = (s, s, s); ob.keyframe_insert('scale', frame=f)
            obs.append(ob)
    return obs


def red_lights(lights, rng, n=4, f_on=1, power=0):
    for i in range(n):
        L = bc.point_light('alert_l', lights, (rng.choice([-1, 1]) * 5.5, -55 + i * 14, 6.0), (1.0, 0.12, 0.08), power, 0.5)
        L.data.use_shadow = False
        fx.light_pulse(L, 900, 0.8, i * 0.4, lo=0.05)
        L.data.energy = 0
        for f, e in ((1, 0.0), (f_on, 0.0), (f_on + 2, 900.0)):
            L.data.energy = e; L.data.keyframe_insert('energy', frame=f)


def build_S05(sh):
    sc = sh.sc
    A = SS.street(sc, sh.coll, sh.lights, sh.rng, sh.mt, 'night', length=160, density=0.6)
    nature.planar_probe(sc, sh.coll, (0, A['y0'] + 40, 0.01), (16, 120))
    P = SS.people(sc, sh.crowdc, sh.rng, sh.mt, 1, sh.nf, A, n=14, umbrella_p=0.6, vendors=True, head_up=0.0)
    rain = fx.rain(sh.fxc, (-12, A['y0'] - 5, 0, 12, A['y0'] + 70, 26), density=0.11, seed=5, scene=sh.sc)
    em = bpy.data.materials['rain'].node_tree.nodes['Emission'].inputs['Strength']
    for f, v in ((1, 0.35), (80, 0.35), (120, 0.0)):
        em.default_value = v; em.keyframe_insert('default_value', frame=f)
    for i in range(6):
        V.flyer(sh.coll, sh.mt, sh.rng.uniform(-30, 30), sh.rng.uniform(-60, 80), sh.rng.uniform(40, 110), yaw=sh.rng.uniform(-0.3, 0.3), trail=True, size=sh.rng.uniform(1.5, 2.5))
    SA.moon(sh.coll, (-160, 900, 620), 55)
    dpath = anim.Path([(260, 1050, 700), (-420, 760, 560)])
    for i in range(18):
        d = V.drone(sh.fxc, sh.mt, 0, 0, 0, size=1.6, color=sh.mt['neon_red'])
        V.move(d, dpath, 70.0, 1, sh.nf, offset=-i * 9.0 - (i % 3) * 5.0, step=3)
        d.location.z += (i % 4) * 14 - 20
    alert_panels(sh.coll, sh.mt, sh.rng, n=6, f_on=118)
    red_lights(sh.lights, sh.rng, n=4, f_on=118)
    sh.look(res=(1280, 536), spp=4, glare=(0.8, 7, 0.3), fog=((0.03, 0.035, 0.06), 0.45), mist=(8, 260), exposure=0.0)
    look.night(sc, sh.lights, key_power=0.6, accents=[])
    cam = sh.cam(lens=24)
    C.move(cam, [((-1.2, -62, 1.6), (2.0, -40, 30)), ((-1.0, -60, 1.7), (0.0, -30, 120)), ((-0.8, -58, 1.8), (-30, 200, 430))],
            1, sh.nf, ease=anim.smoother, shake=0.015, freq=0.5, seed=9, lens_keys=[24, 24, 28])
    return sh


def build_S06(sh):
    sc = sh.sc
    A = SS.street(sc, sh.coll, sh.lights, sh.rng, sh.mt, 'war', length=160, density=0.7)
    nature.planar_probe(sc, sh.coll, (0, A['y0'] + 40, 0.01), (16, 120))
    P = SS.people(sc, sh.crowdc, sh.rng, sh.mt, 1, sh.nf, A, n=26, umbrella_p=0.0, run=True, vendors=False, both_north=True)
    fx.rain(sh.fxc, (-12, A['y0'] - 5, 0, 12, A['y0'] + 70, 26), density=0.08, seed=5, scene=sh.sc)
    alert_panels(sh.coll, sh.mt, sh.rng, n=6, f_on=1)
    red_lights(sh.lights, sh.rng, n=4, f_on=1)
    for i in range(3):
        d = V.drone(sh.fxc, sh.mt, 0, 0, 0, size=1.4, color=sh.mt['neon_red'])
        V.move(d, anim.Path([(-20, -80 + i * 30, 16 + i * 6), (20, -80 + i * 30, 16 + i * 6)]), 12.0, 1, sh.nf, offset=i * 8, step=2)
    # Nana hurries north holding Mira's hand; Pico trots beside them; volunteer with armband helps an old woman
    nf = sh.nf
    nana = heroes.nana(sh.ch); mira = heroes.mira(sh.ch, 'child'); pico = heroes.pico(sh.ch)
    vol = crowd.Hm.Human(sh.ch, 'vol', 1.78, cloth=0x2A3A5A, pants=0x1A1A1E, style='short', seed=11)
    armband(sh, vol, 'L'); old = crowd.Hm.Human(sh.ch, 'old', 1.52, width=1.1, cloth=0x4A3A5A, pants=0x2A2A2A, style='bun', hair=0xCFCFCF, seed=12)
    path_n = anim.Path([(-4.0, -64, 0), (-3.6, -44, 0), (-3.0, -20, 0), (-2.4, 0, 0)])
    sp_n = 1.5
    def mod_n(f, act, p, yaw):
        m = to_local(mira_w, p, yaw)
        act['hands'] = dict(act['hands'])
        act['hands']['L'] = (m[0] + 0.06, m[1], m[2])
        act['head'] = (0.25, 0.3, 0.0)
        return act
    mira_w = Vector((-4.3, -64.8, 0.95))
    npos = {}
    per_n = anim.walk_period(sp_n, nana.H)
    per_m = anim.walk_period(sp_n, mira.H)
    for f in range(1, nf + 1, 1):
        t = sh.seconds(f)
        p, yaw = path_n.at(sp_n * t)
        mp_ = Vector((p.x - 0.55, p.y - 0.75, 0))
        mira_w = mp_ + Vector((0.0, 0.05, 0.95))
        act_n = anim.gait(t, per_n, sp_n, nana.H, width=nana.width, arm=0.4)
        act_n['hands'] = dict(act_n['hands']); act_n['hands']['L'] = to_local(mira_w, p, yaw)
        act_n['head'] = (0.2, 0.35, 0)
        nana.pose((p.x, p.y, 0), yaw, act_n); nana.rig.key(f)
        act_m = anim.gait(t + 0.3, per_m, sp_n, mira.H, width=mira.width, arm=0.5)
        act_m['hands'] = dict(act_m['hands']); act_m['hands']['R'] = (0.05, 0.12, 1.0 - 0.02 * math.sin(t * 12))
        act_m['hands']['L'] = (-0.14, -0.1, 0.5)  # one authoritative chest-level tin-clutch pose
        act_m['head'] = (0.1, 0.0, 0)
        mira.pose((mp_.x, mp_.y, 0), yaw, act_m); mira.rig.key(f)
        pp, pyaw = (p.x + 1.1, p.y + 1.5, 0), yaw
        pico.pose(pp, pyaw, quad.gait(t, 0.42, sp_n + 0.4, 1.0, lift=0.04)); pico.rig.key(f)
        po, oyaw = path_n.at(sp_n * t + 4.0)
        vo = po + Vector((1.6, 0.3, 0))
        act_o = anim.gait(t, anim.walk_period(1.1, old.H), 1.1, old.H, width=old.width)
        act_o['hands'] = dict(act_o['hands']); act_o['hands']['R'] = (0.3, 0.3, 1.1); act_o['lean'] = 0.12
        old.pose((po.x, po.y, 0), oyaw, act_o); old.rig.key(f)
        act_v = anim.gait(t, anim.walk_period(1.1, vol.H), 1.1, vol.H, width=vol.width)
        act_v['hands'] = dict(act_v['hands']); act_v['hands']['L'] = to_local(po + Vector((0.1, 0.3, 1.05)), vo, oyaw)
        act_v['head'] = (0.05, -0.4, 0)
        vol.pose((vo.x, vo.y, 0), oyaw, act_v); vol.rig.key(f)
    prop_attached(sh, 'tin', mira, 'hand.L')
    sh.look(res=(1280, 536), spp=4, glare=(0.8, 7, 0.3), fog=((0.06, 0.03, 0.03), 0.5), mist=(8, 150), exposure=0.0)
    look.night(sc, sh.lights, key_power=0.5, accents=[])
    cam = sh.cam(lens=28)
    C.move(cam, [((-6.5, -68, 1.5), (-3.0, -52, 1.5)), ((-6.2, -60, 1.55), (-2.8, -40, 1.6)), ((-5.6, -50, 1.6), (-2.5, -26, 1.5))],
            1, nf, ease=anim.smoother, shake=0.07, freq=1.2, seed=21)
    return sh


def build_S07(sh):
    sc = sh.sc
    A = SS.street(sc, sh.coll, sh.lights, sh.rng, sh.mt, 'war', length=160, density=0.4)
    look.night(sc, sh.lights, key_power=0.5, accents=[])
    alert_panels(sh.coll, sh.mt, sh.rng, n=5, f_on=1, y0=10)
    red_lights(sh.lights, sh.rng, n=3, f_on=1)
    targets = [(30, 130, 150, 36), (-45, 190, 120, 66), (80, 70, 180, 96)]
    for i, (x, y, z, f) in enumerate(targets):
        fx.lance(sh.fxc, sh.mt, (x - 60, y + 300, 700), (x, y, z), width=1.2, f=f, duration_seconds=0.58)
        fx.fireball(sh.fxc, sh.lights, sh.mt, (x, y, z), r=16 + 6 * i, f=f + 1, duration_seconds=2.5, light_power=40000)
        for k in range(6):
            smoke_puff(sh.fxc, (x + sh.rng.uniform(-8, 8), y + sh.rng.uniform(-8, 8), z + 4), r=8.0, f=f + 4 + k * 8, duration_seconds=3.0)
    # Cause-led dust front: deterministic puffs travel down the open avenue.
    smoke_material = smoke_mat()
    for impact_index, (ix, iy, iz, hit_frame) in enumerate(targets):
        for k in range(12):
            lane = sh.rng.uniform(-1.0, 1.0)
            start = (ix + sh.rng.uniform(-4.0, 4.0), iy + sh.rng.uniform(-2.0, 2.0),
                     1.2 + sh.rng.uniform(0.0, 1.8))
            lateral = lane * sh.rng.uniform(7.0, 15.0)
            travel_seconds = sh.rng.uniform(2.0, 3.2)
            sx = sh.rng.uniform(0.9, 1.1)
            sy = sh.rng.uniform(0.9, 1.1)
            puff = geom.sphere('shock_dust', 1, 7, 5, start, mat=smoke_material, coll=sh.fxc)
            puff.visible_shadow = False
            puff.rotation_euler = (sh.rng.uniform(-0.2,0.2), sh.rng.uniform(-0.2,0.2), 0)
            for u in (0.0, 0.15, 0.55, 0.82, 1.0):
                fr = int(round(hit_frame + u * travel_seconds * (sh.sc.render.fps / sh.sc.render.fps_base)))
                if fr > sh.nf + 1:
                    continue
                ease = 1.0 - math.exp(-3.2 * u)
                px = start[0] + lateral * ease
                py = start[1] - 110.0 * ease
                pz = start[2] + 0.65 * math.sin(math.pi * u) + 0.2 * u
                envelope = min(1.0, u / 0.15, (1.0 - u) / 0.18)
                size_ = (0.12 + 1.1 * math.sin(math.pi * min(u, 0.999))) * max(0.01, envelope)
                puff.location = (px, py, pz)
                puff.scale = (size_ * sx, size_ * sy, size_ * 0.65)
                puff.keyframe_insert('location', frame=fr)
                puff.keyframe_insert('scale', frame=fr)
    sh.look(res=(1280, 536), spp=4, glare=(0.7, 7, 0.3), fog=((0.08, 0.05, 0.04), 0.4), mist=(10, 500), exposure=0.1)
    cam = sh.cam(lens=24)
    C.move(cam, [((-2.0, 22, 1.3), (12, 90, 150)), ((-1.5, 24, 1.4), (-10, 120, 120))], 1, sh.nf, ease=anim.smoother, shake=0.0, freq=0.6, seed=4)
    C.impulse_shake(cam, [(36, (0.13, 0.08, 0.06), 0.48, 5.0), (66, (0.10, 0.07, 0.05), 0.52, 4.5), (96, (0.12, 0.08, 0.05), 0.55, 4.0)])
    return sh


def smoke_mat():
    m = bpy.data.materials.get('smoke')
    if m is None:
        m = bpy.data.materials.new('smoke'); m.use_nodes = True
        M.NT(m).principled(Base_Color=(0.05, 0.045, 0.04, 1), Roughness=1.0, Alpha=0.55)
        m.blend_method = 'BLEND'
    return m


def smoke_puff(coll, center, r=6.0, f=1.0, duration_seconds=2.5, dark=0.06):
    """Finite art-directed smoke puff: source, buoyant rise, expansion, dissipation."""
    fps = float(sh.sc.render.fps) / float(sh.sc.render.fps_base)
    frames = max(3, int(round(float(duration_seconds) * fps)))
    s = geom.sphere('smoke', 1, 7, 5, center, mat=smoke_mat(), coll=coll)
    s.visible_shadow = False
    for fr, scale_, rise in (
        (f, 0.01, 0.0),
        (f + frames * 0.45, 0.9, r * 0.7),
        (f + frames * 0.8, 1.35, r * 1.9),
        (f + frames, 0.01, r * 2.5),
    ):
        s.scale = (r * scale_ * 0.8, r * scale_ * 0.8, r * scale_ * 0.6)
        s.location = (center[0], center[1], center[2] + rise)
        s.keyframe_insert('scale', frame=fr)
        s.keyframe_insert('location', frame=fr)
    return s


def build_S07b(sh):
    sc = sh.sc
    A = SA.aerial(sc, sh.coll, sh.lights, sh.rng, sh.mt, variant='night', n=520, radius=650, traffic=6, seed=3, dark=True)
    look.night(sc, sh.lights, key_power=0.35, accents=[])
    for k in range(3):
        x, y, z, f = 40 - k * 60, 120 + k * 140, 160, 30 + k * 40
        fx.lance(sh.fxc, sh.mt, (x - 80, y + 300, 700), (x, y, z), width=1.5, f=f, duration_seconds=0.67)
        fx.fireball(sh.fxc, sh.lights, sh.mt, (x, y, z), r=18, f=f + 1, duration_seconds=3.75, light_power=60000)
        for j in range(5):
            smoke_puff(sh.fxc, (x + sh.rng.uniform(-10, 10), y + sh.rng.uniform(-10, 10), z + 6), r=10.0, f=f + 6 + j * 10, duration_seconds=5.0)
    for i in range(60):
        d = V.drone(sh.fxc, sh.mt, 0, 0, 0, size=2.6, color=sh.mt['neon_red'])
        lane_y = -120 + (i % 12) * 40
        z = 120 + (i // 12) * 25
        sp = 0.0016 + (i % 3) * 0.0003  # legacy cycles/frame converted to cycles/second
        fps = float(sc.render.fps) / float(sc.render.fps_base)
        cycles_per_second = sp * fps
        phase = f'fmod(((frame-1)/{fps:.8f})*{cycles_per_second:.8f}+{i*0.13:.3f},1.0)'
        for axis, ex in ((0, f'-700 + 1400 * ({phase})'), (1, f'{lane_y}'), (2, f'{z}')):
            fc = d.driver_add('location', axis); fc.driver.type = 'SCRIPTED'; fc.driver.expression = ex
        fade = f'max(0,min(1,({phase})/0.07,(1.0-({phase}))/0.07))'
        for axis in range(3):
            fc = d.driver_add('scale', axis); fc.driver.type = 'SCRIPTED'; fc.driver.expression = fade
        d.rotation_euler = (0, 0, -D2R * 90)
    sh.look(res=(1280, 536), spp=4, glare=(0.8, 7, 0.3), fog=((0.06, 0.03, 0.04), 0.35), mist=(200, 1600), exposure=0.1)
    cam = sh.cam(lens=40)
    C.move(cam, [((0, -900, 420), (-80, 150, 150)), ((40, -880, 400), (60, 180, 150))], 1, sh.nf, ease=anim.smoother, shake=0.2, freq=0.4, seed=6)
    return sh


def build_S07c(sh):
    sc = sh.sc
    A = SR.roof(sc, sh.coll, sh.lights, sh.rng, sh.mt, state='burnt', seed=21)
    rng = sh.rng
    for i, (x, y) in enumerate(((4.0, 0.5), (-2.5, 2.5), (-7.5, 1.2), (-9.5, 3.3), (1.0, 5.5), (6.0, -2.0))):
        f = geom.sphere('fire', 0.7, 8, 6, (x, y, 0.7), mat=M.emissive('fire_e', 0xff6a10, 2.2), coll=sh.fxc, scale=(1, 1, 1.4))
        f.visible_shadow = False
        L = bc.point_light('fire_l', sh.lights, (x, y, 1.6), (1.0, 0.5, 0.15), 700, 0.5); L.data.use_shadow = False
        fx.light_pulse(L, 700, 0.85, i * 0.7, lo=0.6)
        for k in range(3):
            smoke_puff(sh.fxc, (x, y, 2.0 + k * 3), r=1.2, f=1, duration_seconds=8.0)
    fx.drift(sh.fxc, sh.mt, 'ember', 70, (-12, -4, 0.3, 4, 8, 6.0), size=(0.01, 0.03), speed=0.55, direction='rise', lifetime=7.0, wind=(0.08, 0.025), fade_seconds=0.8, seed=9, mat=M.emissive('ember_m', 0xff8030, 4), sway=0.12)
    look.night(sc, sh.lights, key_power=0.25, accents=[])
    sh.look(res=(1280, 536), spp=4, glare=(0.7, 7, 0.3), fog=((0.08, 0.03, 0.02), 0.4), mist=(10, 300), exposure=0.2)
    cam = sh.cam(lens=35)
    C.move(cam, [((5.5, -9.5, 1.6), (-4.5, 1.5, 1.2)), ((3.5, -7.0, 1.5), (-4.5, 2.0, 1.3))], 1, sh.nf, ease=anim.smoother, shake=0.03, freq=1.0, seed=8)
    return sh


def build_S08(sh):
    sc = sh.sc
    A = SS.street(sc, sh.coll, sh.lights, sh.rng, sh.mt, 'war', length=160, density=0.3, width=26.0)
    P = SS.people(sc, sh.crowdc, sh.rng, sh.mt, 1, sh.nf, A, n=10, umbrella_p=0.0, run=True, vendors=False, both_north=False, path_x=9.0)
    alert_panels(sh.coll, sh.mt, sh.rng, n=4, f_on=1)
    red_lights(sh.lights, sh.rng, n=3, f_on=1)
    mech = quad.Quad(sh.ch, 'mech', 'mech', mech=True)
    nf = sh.nf
    mpath = anim.Path([(0, 70, 0), (0, 10, 0)])
    for f in range(1, nf + 1, 1):
        t = sh.seconds(f)
        p, yaw = mpath.at(3.5 * t)
        act = quad.gait(t, 3.2, 3.5, 42.0, duty=0.78, lift=0.04, x=0.14 * 42.0, ankle_height=0.55)
        act['neck'] = (0, 0.3, 0.0); act['head'] = (0, 1.0, -0.25)
        mech.pose((p.x, p.y, 0), math.pi, act); mech.rig.key(f)
    for k in range(2):
        sp = bc.point_light('search', sh.lights, (-8 + 16 * k, 50, 26), (0.8, 0.9, 1.0), 40000, 1.0)
        sp.data.type = 'SPOT'; sp.data.spot_size = D2R * 22; sp.data.use_shadow = False
        for f, (x, y) in ((1, (-6 + 12 * k, 30)), (60, (6 - 12 * k, 40)), (120, (-6 + 12 * k, 30)), (216, (6 - 12 * k, 40))):
            tgt = Vector((x, y, 15)); d = tgt - sp.location
            sp.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); sp.keyframe_insert('rotation_euler', frame=f)
    for i in range(3):
        d = V.drone(sh.fxc, sh.mt, 0, 0, 0, size=1.4, color=sh.mt['neon_red'])
        V.move(d, anim.Path([(-16, 20 + i * 12, 22 + i * 5), (16, 20 + i * 12, 22 + i * 5)]), 10.0, 1, sh.nf, offset=i * 6, step=2)
    sh.look(res=(1280, 536), spp=4, glare=(0.8, 7, 0.3), fog=((0.06, 0.03, 0.03), 0.45), mist=(8, 160), exposure=0.0)
    look.night(sc, sh.lights, key_power=0.5, accents=[])
    cam = sh.cam(lens=24)
    C.move(cam, [((-5.0, -28, 0.9), (0, 30, 16)), ((-5.0, -33, 0.8), (0, 12, 15))], 1, nf, ease=anim.smoother, shake=0.04, freq=0.9, seed=12)
    return sh


def build_S08b(sh):
    sc = sh.sc
    A = SS.street(sc, sh.coll, sh.lights, sh.rng, sh.mt, 'war', length=160, density=0.5)
    hx, hy = A['hatch']
    rng = sh.rng
    for k in range(16):
        x0, y0 = rng.uniform(-5, 5), rng.uniform(-70, -10)
        path = anim.Path([(x0, y0, 0), (x0, hy - 6, 0), (hx - 0.6, hy - 1.5, 0), (hx - 0.6, hy + 0.6, 0)])
        crowd.pedestrian(sh.crowdc, rng, 1, sh.nf, path, speed=rng.uniform(2.0, 3.2), start=rng.uniform(0, 10), run=True)
    P = SS.people(sc, sh.crowdc, rng, sh.mt, 1, sh.nf, A, n=12, umbrella_p=0.0, run=True, vendors=False, both_north=True)
    alert_panels(sh.coll, sh.mt, rng, n=4, f_on=1)
    red_lights(sh.lights, rng, n=3, f_on=1)
    for i in range(3):
        d = V.drone(sh.fxc, sh.mt, 0, 0, 0, size=1.4, color=sh.mt['neon_red'])
        V.move(d, anim.Path([(-20, -30 + i * 20, 18 + i * 4), (20, -30 + i * 20, 18 + i * 4)]), 9.0, 1, sh.nf, offset=i * 7, step=2)
    sh.look(res=(1280, 536), spp=4, glare=(0.8, 7, 0.3), fog=((0.06, 0.03, 0.03), 0.35), mist=(10, 140), exposure=0.8)
    look.night(sc, sh.lights, key_power=0.7, accents=[((hx, hy - 2, 4), (0.4, 1.0, 0.6), 900, 7)])
    cam = sh.cam(lens=30)
    C.move(cam, [((hx - 9.0, hy - 9.0, 27.0), (hx - 1.0, hy - 2.0, 0.5)), ((hx - 7.5, hy - 7.0, 24.0), (hx - 1.0, hy - 1.0, 0.8))], 1, sh.nf, ease=anim.smoother, shake=0.03, freq=0.8, seed=13)
    return sh


BUILDERS = {'S05': build_S05, 'S06': build_S06, 'S07': build_S07, 'S07b': build_S07b, 'S07c': build_S07c, 'S08': build_S08, 'S08b': build_S08b}
