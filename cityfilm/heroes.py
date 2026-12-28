"""heroes — the principal characters as factories (consistent across shots)."""
import bpy
from . import human as Hm, quad


def mira(coll, age='child', name='mira'):
    if age == 'child':
        return Hm.Human(coll, name, 1.40, age='child', width=0.95, skin=0xE9B48E, hair=0x0C0A08, cloth=0xE8C21F, pants=0x2A2C34,
                        shoes=0x141519, style='bob', hero=True, coat=True, seed=1)
    if age == 'teen':
        return Hm.Human(coll, name, 1.62, width=0.95, skin=0xE3AC86, hair=0x0C0A08, cloth=0x4C5A3C, pants=0x2A2C34,
                        shoes=0x1A1612, style='bob', hero=True, coat=True, seed=2)
    return Hm.Human(coll, name, 1.63, width=0.98, skin=0xE0A882, hair=0x1A1412, cloth=0x3A5A3C, pants=0x24262A,
                    shoes=0x1A1612, style='bun', hero=True, coat=True, seed=3)


def nana(coll, name='nana'):
    return Hm.Human(coll, name, 1.50, width=1.08, skin=0xE6BD9F, hair=0xD0D0D0, cloth=0x8A4A5A, pants=0x3A3030,
                   shoes=0x1A1612, style='bun', hero=True, seed=4)


def yuna(coll, name='yuna'):
    return Hm.Human(coll, name, 1.16, age='child', width=0.96, skin=0xB57C52, hair=0x0A0806, cloth=0xE07A2A, pants=0x2A3A5A,
                   shoes=0xE0D8C8, style='short', hero=True, seed=5)


def pico(coll, old=False, name='pico'):
    return quad.Quad(coll, name, 'dog', dict(body=0x8A4B2A, belly=0xE0C8A0, muzzle=0xB8B0A0 if not old else 0xD8D4D0, accent=0xB02020, eye=0x1A120A), old=old, seed=6)


def tama(coll, name='tama'):
    return quad.Quad(coll, name, 'puppy', dict(body=0xC08050, belly=0xE8DCC8, accent=0x2060C0), seed=7)
