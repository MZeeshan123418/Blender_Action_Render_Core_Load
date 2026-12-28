"""synth — tiny procedural synth & sound-design toolkit (numpy/scipy, 48 kHz float). No samples.
Voices are built from additive partials; noise sources are filtered; verbs are Schroeder networks."""
import numpy as np
from scipy import signal

SR = 48000
rng = np.random.default_rng(7)


def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def env_ad(n, a, d, curve=3.0):
    """Attack (s) then exponential-ish decay over d seconds (n samples)."""
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-curve * np.maximum(t - a, 0) / max(d, 1e-3))
    return e


def adsr(n, a, d, s, r):
    t = np.arange(n) / SR
    L = n / SR
    e = np.ones(n) * s
    e = np.where(t < a, t / max(a, 1e-4), e)
    e = np.where((t >= a) & (t < a + d), 1 - (1 - s) * (t - a) / max(d, 1e-4), e)
    rel = np.maximum(0, t - (L - r))
    return e * np.exp(-4 * rel / max(r, 1e-3))


def lowpass(x, fc, order=2):
    b, a = signal.butter(order, min(fc, SR * 0.45) / (SR / 2))
    return signal.lfilter(b, a, x)


def highpass(x, fc, order=2):
    b, a = signal.butter(order, max(fc, 10) / (SR / 2), btype='high')
    return signal.lfilter(b, a, x)


def bandpass(x, lo, hi, order=2):
    b, a = signal.butter(order, [max(lo, 10) / (SR / 2), min(hi, SR * 0.45) / (SR / 2)], btype='band')
    return signal.lfilter(b, a, x)


def noise(dur, color='white'):
    n = int(dur * SR)
    w = rng.standard_normal(n)
    if color == 'pink':
        b = np.array([0.049922035, -0.095993537, 0.050612699, -0.004408213])
        a = np.array([1, -2.494956002, 2.017265875, -0.522189400])
        return signal.lfilter(b, a, w) * 4
    if color == 'brown':
        return np.cumsum(w) / np.sqrt(n) * 0.3
    return w


def smooth_noise(dur, fc, color='white'):
    return lowpass(noise(dur, color), fc)


def partial(freq, dur, decay, amp=1.0, attack=0.005, phase=0.0, vib=0.0, vib_rate=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + vib * np.sin(2 * np.pi * vib_rate * t))
    ph = 2 * np.pi * np.cumsum(f) / SR + phase
    return amp * np.sin(ph) * env_ad(n, attack, decay)


def pad(freq, dur, amp=0.25, bright=1.0, attack=0.8, release=None, detune=0.004):
    """Soft pad: detuned harmonic stack with slow attack/release."""
    n = int(dur * SR)
    out = np.zeros(n)
    for det in (-detune, 0.0, detune):
        for k in range(1, 9):
            a = (1.0 / (k ** 1.6)) * (bright ** (k - 1))
            out += partial(freq * k * (1 + det), dur, dur * 0.6, amp=a * 0.33, attack=attack)
    r = release if release is not None else min(1.5, dur * 0.4)
    return out * adsr(n, attack, 0.1, 1.0, r)


def pluck(freq, dur=1.4, amp=0.5, drop=0.002):
    out = np.zeros(int(dur * SR))
    for k in range(1, 7):
        out += partial(freq * k * (1 - drop * k), dur, 0.5 + 0.3 / k, amp=amp * (0.8 ** (k - 1)) / k ** 0.7, attack=0.003)
    return out


def bell(freq, dur=3.0, amp=0.35):
    out = np.zeros(int(dur * SR))
    for ratio, a, d in ((1, 1.0, 2.5), (2.76, 0.45, 1.4), (5.4, 0.25, 0.8), (8.93, 0.12, 0.45)):
        out += partial(freq * ratio, dur, d, amp=amp * a, attack=0.002)
    return out


def bass(freq, dur, amp=0.5):
    n = int(dur * SR)
    out = partial(freq, dur, dur, amp=amp, attack=0.02)
    out += partial(freq * 2, dur, dur, amp=amp * 0.35, attack=0.02)
    return np.tanh(out * 1.5) * adsr(n, 0.02, 0.1, 0.8, 0.15)


def strings(freq, dur, amp=0.25):
    n = int(dur * SR)
    out = np.zeros(n)
    for k in range(1, 10):
        out += partial(freq * k, dur, dur, amp=amp / k ** 1.1, attack=0.35, vib=0.004, vib_rate=5.5, phase=rng.uniform(0, 6.28))
    return out * adsr(n, 0.35, 0.1, 1.0, min(1.2, dur * 0.4))


def thud(dur=0.5, amp=0.6, f0=90, f1=35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-9 * t) * amp


def impact(dur=3.0, amp=0.9):
    n = int(dur * SR)
    out = lowpass(noise(dur, 'brown'), 400) * np.exp(-2.5 * np.arange(n) / SR) * 3
    th = thud(min(dur * 0.6, dur), amp=0.8, f0=70, f1=25)
    buf = np.zeros(n); buf[:len(th)] += th
    out = out + buf
    out = out + lowpass(noise(dur, 'white'), 3000) * np.exp(-12 * np.arange(n) / SR) * 0.6
    return out * amp


def whoosh(dur=1.2, lo=200, hi=2500, amp=0.35):
    n = int(dur * SR)
    x = bandpass(noise(dur), lo, hi)
    e = np.sin(np.pi * np.arange(n) / n) ** 1.5
    return x * e * amp


def whistle(dur=1.5, f0=2400, f1=300, amp=0.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * adsr(n, 0.05, 0.1, 0.8, 0.1) * amp


def siren(dur=3.0, amp=0.25, f_a=600, f_b=900, period=1.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f_a + (f_b - f_a) * (0.5 + 0.5 * np.sin(2 * np.pi * t / period))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * adsr(n, 0.3, 0.1, 1, 0.4) * amp


def chirp(dur=0.25, f0=2800, f1=4200, amp=0.15, n_pulses=3):
    out = np.zeros(int(dur * SR))
    for i in range(n_pulses):
        s = i * dur / n_pulses
        seg = whistle(dur / n_pulses * 0.8, f0, f1, amp)
        out[int(s * SR):int(s * SR) + len(seg)] += seg
    return out


def bark(dur=0.18, f0=420, amp=0.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.3 * np.exp(-25 * t))) / SR
    x = signal.sawtooth(ph, 0.5) + 0.5 * signal.sawtooth(ph * 1.5, 0.5)
    x = bandpass(x, 300, 2200)
    return x * np.exp(-14 * t) * np.minimum(1, t / 0.008) * amp


def rain(dur, amp=0.2, bright=1.0, gust=True):
    n = int(dur * SR)
    x = bandpass(noise(dur), 500 * bright, 7000) * 0.5 + highpass(noise(dur, 'pink'), 300) * 0.5
    if gust:
        t = np.arange(n) / SR
        x *= 0.8 + 0.25 * np.sin(2 * np.pi * 0.07 * t) * np.sin(2 * np.pi * 0.031 * t + 1)
    return x * amp


def hum(dur, f=100, amp=0.08, buzz=0.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t) + 0.25 * np.sin(2 * np.pi * 3 * f * t)
    if buzz:
        x += buzz * np.sign(np.sin(2 * np.pi * 120 * t)) * 0.1
    return x * amp


def crowd(dur, amp=0.15, panic=False, seed=0):
    n = int(dur * SR)
    x = bandpass(noise(dur, 'pink'), 150, 1200)
    t = np.arange(n) / SR
    mod = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 0.9 * t) * np.sin(2 * np.pi * 0.37 * t + 2))
    x *= mod
    if panic:
        r = np.random.default_rng(seed)
        for k in range(int(dur * 1.3)):
            s = int(r.uniform(0, dur - 0.3) * SR)
            f = r.uniform(220, 420)
            seg = bandpass(signal.sawtooth(2 * np.pi * (f + 30 * np.sin(2 * np.pi * 5 * np.arange(int(0.25 * SR)) / SR)) * np.arange(int(0.25 * SR)) / SR), 300, 2000)
            x[s:s + len(seg)] += seg[:max(0, min(len(seg), n - s))] * 0.5 * np.hanning(len(seg))[:max(0, min(len(seg), n - s))]
    return x * amp


def fire(dur, amp=0.2):
    n = int(dur * SR)
    x = lowpass(noise(dur), 900) * 0.6
    r = np.random.default_rng(3)
    for k in range(int(dur * 6)):
        s = int(r.uniform(0, dur - 0.05) * SR)
        L = int(r.uniform(0.004, 0.03) * SR)
        x[s:s + L] += r.standard_normal(L) * r.uniform(1, 4) * np.exp(-np.arange(L) / (L * 0.3))
    return x * amp


def crickets(dur, amp=0.08):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 4200 * t) * (np.sin(2 * np.pi * 25 * t) > 0.6) * (np.sin(2 * np.pi * 0.5 * t + 1) > 0.0)
    x += np.sin(2 * np.pi * 3800 * t + 2) * (np.sin(2 * np.pi * 21 * t) > 0.7) * (np.sin(2 * np.pi * 0.37 * t + 3) > 0.3) * 0.6
    return x * amp


def whale(dur=6.0, f0=180, amp=0.18):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.35 * np.sin(np.pi * t / dur) + 0.02 * np.sin(2 * np.pi * 6 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)
    return x * np.sin(np.pi * t / dur) ** 1.2 * amp


def creak(dur=1.2, amp=0.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 180 + 90 * np.sin(2 * np.pi * 1.5 * t)
    x = bandpass(noise(dur), 300, 1800) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t)) * np.exp(-t * 1.5)
    x += signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * 0.15 * np.exp(-t * 2)
    return x * amp


def reverb(x, wet=0.25, size=1.0):
    """Schroeder reverb (4 combs + 2 allpass)."""
    y = np.zeros_like(x)
    for d_ms, fb in ((29.7, 0.78), (37.1, 0.8), (41.1, 0.82), (43.7, 0.84)):
        d = int(d_ms * size * SR / 1000)
        b = np.zeros(d + 1); b[0] = 1
        a = np.zeros(d + 1); a[0] = 1; a[d] = -fb
        y += signal.lfilter(b, a, x)
    y /= 4
    for d_ms, g in ((5.1, 0.7), (1.7, 0.7)):
        d = int(d_ms * size * SR / 1000)
        b = np.zeros(d + 1); b[0] = -g; b[d] = 1
        a = np.zeros(d + 1); a[0] = 1; a[d] = -g
        y = signal.lfilter(b, a, y)
    return (1 - wet) * x + wet * y


class Bus:
    """Stereo bus with sample-accurate placement and per-event pan."""

    def __init__(self, dur):
        self.n = int(dur * SR) + SR * 4
        self.x = np.zeros((2, self.n))

    def put(self, start, sig, amp=1.0, pan=0.0, wet=0.0):
        if wet:
            sig = reverb(sig, wet)
        i0 = int(start * SR)
        i1 = min(i0 + len(sig), self.n)
        if i1 <= i0:
            return
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        self.x[0, i0:i1] += sig[:i1 - i0] * amp * l * 1.414
        self.x[1, i0:i1] += sig[:i1 - i0] * amp * r * 1.414

    def fade(self, start, dur, in_=True):
        a, b = int(start * SR), int((start + dur) * SR)
        env = np.linspace(0, 1, max(b - a, 1)) if in_ else np.linspace(1, 0, max(b - a, 1))
        self.x[:, a:b] *= env

    def duck(self, start, dur, depth=0.5, ramp=0.6):
        a = int(start * SR); b = min(int((start + dur) * SR), self.n)
        env = np.ones(b - a)
        ra = int(ramp * SR)
        env[:ra] = np.linspace(1, 1 - depth, ra)
        env[-ra:] = np.linspace(1 - depth, 1, ra)
        self.x[:, a:b] *= env

    def write(self, path, dur, peak=0.89):
        import wave
        x = self.x[:, :int(dur * SR)].copy()
        x = np.tanh(x * 1.1) / np.tanh(1.1)
        m = np.max(np.abs(x))
        if m > 0:
            x = x / m * peak
        x = (np.clip(x, -1, 1) * 32767).astype('<i2')
        with wave.open(path, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes(x.T.tobytes())
        return path


def note_freq(name):
    names = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
    n, octv = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((names[n] + 12 * (octv + 1) - 69) / 12)


def chord_notes(root, kind='min', octv=3):
    iv = {'min': (0, 3, 7), 'maj': (0, 4, 7), 'maj7': (0, 4, 7, 11), 'min7': (0, 3, 7, 10), 'sus2': (0, 2, 7), 'add9': (0, 4, 7, 14), 'dim': (0, 3, 6), 'sus4': (0, 5, 7)}
    base = note_freq(root + str(octv))
    return [base * 2 ** (i / 12) for i in iv[kind]]
