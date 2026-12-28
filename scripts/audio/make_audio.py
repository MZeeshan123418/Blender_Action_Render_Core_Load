#!/usr/bin/env python3
"""Procedural soundtrack: music beds per act, sound design per shot, narration, mixdown.
Usage: python3 scripts/audio/make_audio.py [--out build/audio] [--narr build/audio/narration] [--no-narration]
Writes build/audio/mix.wav (48 kHz stereo) and cues.json (for reference)."""
import argparse, json, os, sys, math, wave
import numpy as np
from scipy import signal
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import synth as S
from synth import Bus, note_freq, chord_notes
from film import timeline


def read_wav(path):
    with wave.open(path, 'rb') as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        data = np.frombuffer(w.readframes(n), dtype='<i2' if sw == 2 else '<u1').astype(np.float64) / (2 ** (8 * sw - 1))
        if ch > 1:
            data = data.reshape(-1, ch).mean(axis=1)
        if sr != S.SR:
            g = math.gcd(sr, S.SR)
            data = signal.resample_poly(data, S.SR // g, sr // g)
        return data


ACT_MUSIC = {
    1: dict(tempo=58, bright=0.85, arp='sparse', pad_amp=0.16, strings=False, bell=False,
            prog=[('A', 'min'), ('F', 'maj7'), ('C', 'maj'), ('G', 'add9')]),
    2: dict(tempo=100, bright=0.6, arp='pulse', pad_amp=0.14, strings=False, bell=True,
            prog=[('D', 'min'), ('Bb', 'maj'), ('G', 'min'), ('A', 'sus4')]),
    3: dict(tempo=64, bright=0.9, arp='sparse', pad_amp=0.15, strings=False, bell=False,
            prog=[('C', 'maj'), ('G', 'maj'), ('A', 'min7'), ('F', 'maj7')]),
    4: dict(tempo=60, bright=1.0, arp='bell', pad_amp=0.16, strings=True, bell=True,
            prog=[('F', 'maj'), ('C', 'maj7'), ('G', 'add9'), ('A', 'min7')]),
    0: dict(tempo=50, bright=0.7, arp='none', pad_amp=0.2, strings=False, bell=True, prog=[('A', 'min')]),
}


def music(bus, rows):
    """Chord beds with bass, arps/pulses/bells following the acts."""
    bar = 8.0
    chord_i = {1: 0, 2: 0, 3: 0, 4: 0}
    for (sid, kind, start, dur, narr, act, desc) in rows:
        m = ACT_MUSIC.get(act, ACT_MUSIC[0])
        t = start
        end = start + dur
        while t < end - 0.05:
            chord_i[act] = chord_i.get(act, 0)
            root, k = m['prog'][chord_i[act] % len(m['prog'])]
            chord_i[act] += 1
            L = min(bar, end - t)
            notes = chord_notes(root, k, 3)
            # pad
            for i, f in enumerate(notes):
                p = bus.put(t, S.pad(f * 2, L + 1.2, amp=m['pad_amp'], bright=m['bright'], attack=min(1.2, L * 0.3), release=1.0), amp=1.0, pan=(i - 1) * 0.35, wet=0.3)
            if m['strings']:
                for i, f in enumerate(notes[:3]):
                    bus.put(t + 0.3, S.strings(f * 2, L * 0.9, amp=0.1), pan=(i - 1) * 0.5, wet=0.35)
            bus.put(t, S.bass(notes[0] / 2, L * 0.9, amp=0.4), wet=0.0)
            beat = 60.0 / m['tempo']
            nbeats = int(L / beat)
            if m['arp'] == 'sparse':
                for b in range(nbeats):
                    if (b + chord_i.get(act, 0)) % 2 == 0:
                        f = notes[(b * 2) % len(notes)] * 2
                        bus.put(t + b * beat, S.pluck(f, 1.8, amp=0.22), pan=0.25 * ((-1) ** b), wet=0.45)
            elif m['arp'] == 'pulse':
                for b in range(nbeats):
                    f = notes[0] * (2 if b % 2 else 1)
                    bus.put(t + b * beat, S.pluck(f, 0.5, amp=0.3), wet=0.2)
                    if m['bell'] and b % 4 == 0:
                        bus.put(t + b * beat, S.bell(notes[1] * 4, 2.5, amp=0.12), pan=0.3, wet=0.5)
            elif m['arp'] == 'bell':
                for b in range(nbeats):
                    if b % 2 == 0:
                        f = notes[(b // 2) % len(notes)] * 4
                        bus.put(t + b * beat, S.bell(f, 2.0, amp=0.11), pan=0.4 * math.sin(b), wet=0.55)
            if kind == 'title' and m['bell']:
                bus.put(t + 0.2, S.bell(chord_notes(root, k, 2)[0] * 4, 4.0, amp=0.25), wet=0.6)
            t += bar
    # final chord: long, resolving
    tend = sum(r[3] for r in rows)
    for i, f in enumerate(chord_notes('A', 'add9', 3)):
        bus.put(tend - 9.5, S.pad(f * 2, 9.0, amp=0.22, attack=1.5), pan=(i - 1) * 0.3, wet=0.5)
    bus.put(tend - 9.5, S.bass(note_freq('A1'), 8.5, amp=0.45))


def sfx(bus, rows):
    """Sound design cues per shot."""
    for (sid, kind, start, dur, narr, act, desc) in rows:
        t0, D = start, dur
        if sid == 'S01':
            bus.put(t0, S.rain(D, amp=0.12, bright=1.2, gust=False), wet=0.0)
            bus.put(t0, S.smooth_noise(D, 400) * 0.1 * np.abs(np.sin(2 * np.pi * 0.05 * np.arange(int(D * S.SR)) / S.SR)), pan=0.2)
            bus.put(t0 + 0.5, S.whale(7.0, amp=0.16), wet=0.5)
            bus.put(t0 + 4.0, S.whale(6.0, f0=140, amp=0.12), pan=-0.3, wet=0.5)
            for k in range(5):
                bus.put(t0 + 1.0 + k * 1.6, S.whoosh(1.3, 300, 2000, amp=0.16), pan=(-1) ** k * 0.5)
        elif sid in ('S02a', 'S02b'):
            bus.put(t0, S.rain(D, amp=0.18), wet=0.0)
            bus.put(t0, S.crowd(D, amp=0.16, seed=1), wet=0.1)
            bus.put(t0, S.hum(D, 60, amp=0.05), pan=0.3)
            if sid == 'S02b':
                bus.put(t0, S.smooth_noise(D, 2500) * 0.06, pan=-0.5)      # steam
                for k in range(3):
                    bus.put(t0 + 2.0 + k * 2.3, S.bell(880, 0.6, amp=0.1), pan=-0.4, wet=0.3)   # bowls / UI chimes
            for k in range(int(D * 0.7)):
                bus.put(t0 + k * 1.45 + 0.3, S.thud(0.25, amp=0.05, f0=120, f1=60), pan=0.1 * (-1) ** k)
        elif sid in ('S03', 'S04', 'S04b'):
            bus.put(t0, S.rain(D, amp=0.09), wet=0.0)
            bus.put(t0, S.hum(D, 50, amp=0.04, buzz=0.1))
            if sid == 'S03':
                bus.put(t0 + 1.2, S.thud(0.4, amp=0.3, f0=160, f1=50))          # hatch door
                bus.put(t0 + 1.3, S.creak(0.9, amp=0.2))
                for k in range(4):
                    bus.put(t0 + 4.9 + k * 0.28, S.bark(0.16, f0=520 + 40 * (k % 2), amp=0.22), pan=0.2, wet=0.25)   # Pico
                bus.put(t0 + 6.5, S.whistle(0.4, 1400, 2400, amp=0.05), pan=0.2)   # happy whimper
            if sid == 'S04':
                bus.put(t0 + 3.4, S.bell(1760, 1.2, amp=0.12), wet=0.4)          # the tin clicks shut
            if sid == 'S04b':
                bus.put(t0 + 1.0, S.smooth_noise(0.5, 800) * 0.15)              # seed into soil
                bus.put(t0 + 2.6, S.bell(2637, 2.0, amp=0.1), wet=0.5)          # sprout
        elif sid == 'S05':
            r = S.rain(D, amp=0.18)
            r *= np.linspace(1, 0, len(r)) ** 1.5
            bus.put(t0, r)
            bus.put(t0 + 3.0, S.siren(D - 3.0, amp=0.2), pan=-0.4, wet=0.3)
            bus.put(t0 + 3.0, S.siren(D - 3.0, amp=0.14, f_a=500, f_b=760, period=1.3), pan=0.5, wet=0.3)
            bus.put(t0 + 1.5, S.whoosh(3.0, 150, 900, amp=0.25))               # drone swarm
            buzz = S.signal.sawtooth(2 * np.pi * 110 * np.arange(int((D - 3.0) * S.SR)) / S.SR) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 38 * np.arange(int((D - 3.0) * S.SR)) / S.SR)))
            bus.put(t0 + 3.0, S.lowpass(buzz, 1800) * 0.1, wet=0.2)
        elif sid == 'S06':
            bus.put(t0, S.crowd(D, amp=0.3, panic=True, seed=2), wet=0.15)
            bus.put(t0, S.siren(D, amp=0.18), pan=0.3, wet=0.3)
            for k in range(int(D * 5)):
                bus.put(t0 + k * 0.2, S.thud(0.15, amp=0.08, f0=100, f1=50), pan=0.6 * math.sin(k))
            bus.put(t0 + 2.0, S.bark(0.2, f0=600, amp=0.18), pan=-0.2, wet=0.2)
        elif sid == 'S07':
            for k, f in enumerate((36, 66, 96)):
                bus.put(t0 + f / 24.0 - 1.2, S.whistle(1.2, 3200, 500, amp=0.3))
                bus.put(t0 + f / 24.0, S.impact(4.0, amp=1.0), wet=0.3)
                bus.put(t0 + f / 24.0 + 0.2, S.whoosh(2.0, 80, 600, amp=0.35))
            bus.put(t0 + 1.0, S.smooth_noise(D - 1.0, 300) * 0.25)           # dust roar
        elif sid == 'S07b':
            bus.put(t0, S.lowpass(S.noise(D) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 30 * np.arange(int(D * S.SR)) / S.SR))), 2400) * 0.12)
            for f in (30, 70, 110):
                bus.put(t0 + f / 24.0, S.impact(5.0, amp=0.5), wet=0.5)
        elif sid == 'S07c':
            bus.put(t0, S.fire(D, amp=0.3))
            bus.put(t0, S.smooth_noise(D, 250) * 0.2)
        elif sid == 'S08':
            for k in range(int(D / 0.8) + 1):
                bus.put(t0 + 0.3 + k * 0.8, S.impact(0.9, amp=0.35), wet=0.3)    # mech steps
                bus.put(t0 + 0.3 + k * 0.8, S.thud(0.6, amp=0.5, f0=60, f1=25))
            bus.put(t0 + 1.0, S.creak(2.0, amp=0.25))
            bus.put(t0 + 4.0, S.creak(2.0, amp=0.2))
            bus.put(t0, S.crowd(D, amp=0.12, panic=True, seed=3), wet=0.2)
        elif sid == 'S08b':
            bus.put(t0, S.crowd(D, amp=0.2, panic=True, seed=4), wet=0.15)
            bus.put(t0, S.siren(D, amp=0.12), pan=-0.5, wet=0.4)
            for k in range(int(D / 0.8) + 1):
                bus.put(t0 + k * 0.8, S.impact(0.9, amp=0.15), wet=0.5)
        elif sid in ('S09a', 'S09b'):
            bus.put(t0, S.hum(D, 100, amp=0.07, buzz=0.4))
            bus.put(t0, S.smooth_noise(D, 1500) * 0.05)
            bus.put(t0 + 2.0, S.thud(0.4, amp=0.15, f0=150, f1=60), pan=-0.5)   # bunks
            bus.put(t0 + 5.5, S.chirp(0.3, 200, 400, amp=0.05, n_pulses=1))     # cough-ish
            if sid == 'S09b':
                for k in range(4):
                    bus.put(t0 + 2.0 + k * 2.8, S.thud(0.12, amp=0.25, f0=3000, f1=1500), pan=0.3)   # tube flicker ticks
                bus.put(t0 + 6.2, S.bell(1318, 2.5, amp=0.12), wet=0.6)         # the trowel changes hands
        elif sid == 'S10':
            bus.put(t0 + 0.4, S.creak(1.8, amp=0.35))
            bus.put(t0 + 1.0, S.whoosh(2.5, 100, 1200, amp=0.2))
            bus.put(t0 + 1.5, S.smooth_noise(D - 1.5, 500) * 0.12)                # wind outside
            for k in range(9):
                bus.put(t0 + 3.0 + k * 1.1, S.thud(0.2, amp=0.12, f0=180, f1=90), pan=0.2)   # steps on stairs
            for k in range(6):
                bus.put(t0 + 5.0 + k * 1.3, S.chirp(0.3, 2600, 3600, amp=0.08), pan=0.6 * (-1) ** k, wet=0.3)
        elif sid in ('S11a', 'S11b', 'S11c', 'S11d'):
            bus.put(t0, S.smooth_noise(D, 500) * 0.1)
            for k in range(int(D * 0.8)):
                bus.put(t0 + 1.0 + k * 1.2, S.chirp(0.25, 2400 + 300 * (k % 3), 3800, amp=0.07), pan=0.7 * math.sin(k * 1.7), wet=0.4)
            if sid == 'S11a':
                for k in range(int(D / 0.5)):
                    bus.put(t0 + k * 0.5 + 0.2, S.thud(0.12, amp=0.07, f0=140, f1=80), pan=-0.2)
            if sid == 'S11b':
                for k in range(4):
                    bus.put(t0 + 1.0 + k * 1.3, S.thud(0.15, amp=0.08, f0=160, f1=90), pan=0.3)
            if sid == 'S11c':
                bus.put(t0 + 1.0, S.chirp(0.5, 600, 900, amp=0.08, n_pulses=1), pan=-0.3, wet=0.3)
        elif sid == 'S12':
            r = S.rain(D, amp=0.14)
            r *= np.clip((np.arange(len(r)) / S.SR - 7.5) / 5.0, 0, 1)
            bus.put(t0, r)
            for k in range(3):
                bus.put(t0 + 2.0 + k * 3.0, S.smooth_noise(0.4, 900) * 0.15)
                bus.put(t0 + 3.4 + k * 3.0, S.smooth_noise(0.3, 600) * 0.12)
            bus.put(t0 + 1.0, S.bell(1975, 1.5, amp=0.1), wet=0.5)                # the tin opens
        elif sid == 'S13':
            w = S.smooth_noise(D, 500)
            w *= 0.08 + 0.06 * np.abs(np.sin(2 * np.pi * 3 * np.arange(len(w)) / S.SR))
            bus.put(t0, w)
            bus.put(t0 + 3.2, S.whoosh(3.0, 100, 1500, amp=0.25))              # winter
            bus.put(t0 + 6.5, S.bell(1568, 3.0, amp=0.12), wet=0.6)
            for k in range(10):
                bus.put(t0 + 8.5 + k * 0.6, S.chirp(0.3, 2800, 4200, amp=0.07), pan=0.8 * math.sin(k), wet=0.4)
        elif sid in ('S14', 'S14b', 'S14c'):
            bus.put(t0, S.smooth_noise(D, 700) * 0.07)
            for k in range(int(D * 1.2)):
                bus.put(t0 + k * 0.9, S.bell(1046 + 400 * ((k * 7) % 5), 1.6, amp=0.07), pan=0.8 * math.sin(k * 2.3), wet=0.6)
            if sid == 'S14b':
                bus.put(t0 + 0.5, S.whoosh(4.0, 200, 1800, amp=0.3))
                bus.put(t0, S.hum(D, 55, amp=0.06, buzz=0.1))
        elif sid in ('S15', 'S15b', 'S15c'):
            bus.put(t0, S.crowd(D, amp=0.14, seed=5), wet=0.1)
            for k in range(int(D * 0.7)):
                bus.put(t0 + 0.5 + k * 1.4, S.chirp(0.25, 2500 + 200 * (k % 3), 4000, amp=0.06), pan=0.8 * math.sin(k * 1.3), wet=0.3)
            if sid == 'S15b':
                for k in range(14):
                    bus.put(t0 + 0.3 + k * 0.35, S.chirp(0.18, 3000 + 300 * (k % 4), 5000, amp=0.07), pan=0.5 * math.sin(k * 2.1), wet=0.3)
            if sid == 'S15c':
                for k in range(3):
                    bus.put(t0 + 0.8 + k * 1.3, S.bark(0.12, f0=900, amp=0.2), pan=0.1, wet=0.25)   # puppy yips
                bus.put(t0 + 2.0, S.bell(2093, 1.0, amp=0.08), wet=0.4)           # laugh-ish sparkle
        elif sid == 'S16':
            bus.put(t0, S.smooth_noise(D, 900) * 0.06)
            bus.put(t0 + 1.2, S.smooth_noise(0.5, 700) * 0.12)
            bus.put(t0 + 4.6, S.bell(1760, 1.4, amp=0.12), wet=0.5)             # tin around the neck
            for k in range(3):
                bus.put(t0 + 2.0 + k * 0.9, S.smooth_noise(0.3, 500) * 0.1, pan=0.5)   # Tama digging
        elif sid == 'S17':
            bus.put(t0, S.crickets(D, amp=0.07))
            bus.put(t0, S.smooth_noise(D, 400) * 0.06)
            w = np.linspace(0, 1, int(2.0 * S.SR))
            bus.put(t0 + D - 3.5, S.lowpass(S.noise(2.0), 1500) * w * 0.15)      # rising wind
            for k in range(6):
                bus.put(t0 + 1.0 + k * 1.6, S.bell(1174 + 200 * (k % 3), 2.0, amp=0.07), pan=0.6 * math.sin(k), wet=0.6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'audio'))
    ap.add_argument('--narr', default=None)
    ap.add_argument('--no-narration', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = timeline.layout()
    total = sum(r[3] for r in rows)
    music_bus, sfx_bus, narr_bus = Bus(total), Bus(total), Bus(total)
    print('total', total, 's')
    music(music_bus, rows)
    sfx(sfx_bus, rows)
    ndir = a.narr or os.path.join(a.out, 'narration')
    cues = []
    if not a.no_narration:
        for (sid, kind, start, dur, narr, act, desc) in rows:
            for (n, off, d) in narr:
                path = os.path.join(ndir, n + '.wav')
                if os.path.exists(path):
                    sig = read_wav(path)
                    narr_bus.put(start + off, sig, amp=1.0, pan=0.0, wet=0.12)
                    music_bus.duck(start + off, d + 0.4, depth=0.55, ramp=0.5)
                    sfx_bus.duck(start + off, d, depth=0.3, ramp=0.4)
                    cues.append((n, round(start + off, 3)))
    # levels
    mix = music_bus.x * 0.42 + sfx_bus.x * 0.5 + narr_bus.x * 1.0
    # fade in/out of the whole film
    n = mix.shape[1]
    fi = int(1.5 * S.SR); fo = int(4.0 * S.SR)
    mix[:, :fi] *= np.linspace(0, 1, fi)
    mix[:, -fo:] *= np.linspace(1, 0, fo)
    out = os.path.join(a.out, 'mix.wav')
    x = mix[:, :int(total * S.SR)]
    x = np.tanh(x * 1.1) / np.tanh(1.1)
    x = x / max(np.max(np.abs(x)), 1e-9) * 0.89
    x = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(S.SR)
        w.writeframes(x.T.tobytes())
    json.dump({'total': total, 'narration_cues': cues}, open(os.path.join(a.out, 'cues.json'), 'w'), indent=1)
    print('wrote', out, round(total, 1), 's')


if __name__ == '__main__':
    main()
