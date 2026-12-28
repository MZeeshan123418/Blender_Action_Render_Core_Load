"""look — lighting, world and compositor presets per scene type (night city, war, dawn ruins, dusk green city, shelter)."""
import bpy, math, os
from . import bcommon as bc
from . import assets as A

D2R = math.pi / 180


def finish(sc, res=(1280, 536), spp=4, glare=(1.0, 7, 0.3), fog=None, dispersion=0.015, exposure=0.0, look='AgX - Medium High Contrast',
           mist=(6, 140), shadows=True, shadow_scale=0.5, gtao=True, mb=False):
    bc.set_eevee(sc, res=res, samples=spp, mb=mb)
    sc.eevee.use_shadows = shadows
    sc.eevee.shadow_resolution_scale = shadow_scale
    sc.eevee.use_gtao = gtao
    sc.eevee.gtao_distance = 2.5
    sc.eevee.gtao_quality = 0.5
    sc.view_settings.exposure = exposure
    try:
        sc.view_settings.look = look
    except Exception:
        pass
    if fog:
        bc.setup_mist(sc, mist[0], mist[1])
    bc.setup_compositor(sc, glare_thr=glare[0], glare_size=glare[1], glare_mix=glare[2],
                        fog_color=fog[0] if fog else None, fog_amount=fog[1] if fog else 0.0, dispersion=dispersion)
    return sc


def night(sc, lights, key_pos=(40, -60, 90), key_color=(0.55, 0.65, 1.0), key_power=1.4, accents=(), moon=None,
          hdri='cobblestone_street_night', hdri_strength=0.55, rotation=0.0):
    if A.available() and hdri:
        A.hdri_world(sc, hdri, hdri_strength, rotation)
    else:
        bc.world_sky(zenith=(0.008, 0.011, 0.028), horizon=(0.07, 0.035, 0.06), ground=(0.02, 0.02, 0.025), strength=1.0)
    sun = bc.sun_light('moon', lights, (0.35, 0.25, -1.0), key_color, key_power, 1.5)
    sun.data.use_shadow = True
    for (loc, color, power, size) in accents:
        L = bc.area_light('accent', lights, loc, size, color, power, (loc[0] * 0.3, loc[1] + 10 if loc[1] < 0 else loc[1] - 10, 2))
        L.data.use_shadow = False
    return sun


def day(sc, lights, sun_dir=(0.3, 0.5, -0.6), sun_color=(1.0, 0.72, 0.45), power=3.0, zenith=(0.3, 0.42, 0.65), horizon=(0.9, 0.62, 0.45),
        ground=(0.1, 0.1, 0.1), strength=0.9, fog_sky=None, shadow=True, hdri=None, hdri_strength=1.0):
    if A.available() and hdri:
        A.hdri_world(sc, hdri, hdri_strength)
    else:
        bc.world_sky(zenith=zenith, horizon=horizon, ground=ground, strength=strength)
    sun = bc.sun_light('sun', lights, sun_dir, sun_color, power, 2.5)
    sun.data.use_shadow = shadow
    return sun


def foggy(sc, lights, sun_dir=(0.2, 0.6, -0.5), color=(1.0, 0.85, 0.7), power=1.6, zenith=(0.55, 0.6, 0.65), horizon=(0.85, 0.82, 0.78), strength=1.0,
          hdri='abandoned_waterworks', hdri_strength=0.65):
    if A.available() and hdri:
        A.hdri_world(sc, hdri, hdri_strength)
    else:
        bc.world_sky(zenith=zenith, horizon=horizon, ground=(0.3, 0.3, 0.3), strength=strength)
    sun = bc.sun_light('sun', lights, sun_dir, color, power, 8.0)
    sun.data.use_shadow = True
    return sun


def interior(sc, lights, color=(0.8, 0.9, 1.0), power=180, zenith=(0.05, 0.06, 0.07), strength=0.4):
    bc.world_sky(zenith=zenith, horizon=(0.12, 0.12, 0.12), ground=(0.02, 0.02, 0.02), strength=strength)
    sun = bc.sun_light('fill', lights, (0.2, 0.3, -1), color, power, 10.0)
    sun.data.use_shadow = True
    return sun


def neon_lights(sc, lights, pts):
    """pts: list of (loc, color, power, radius). Point lights without shadows for local neon glow."""
    for (loc, color, power, radius) in pts:
        L = bc.point_light('neon_l', lights, loc, color, power, radius)
        L.data.use_shadow = False
