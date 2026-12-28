#!/usr/bin/env python3
"""Generate narration lines with the z-ai TTS CLI, measure durations, write narration.json.
Usage: python3 scripts/audio/make_narration.py [--speed 0.9] [--voice tongtong] [--out build/audio]
Lines come from film/narration_lines.py (single source of truth for text and ids)."""
import argparse, json, os, subprocess, sys, time, wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from film.narration_lines import LINES  # noqa: E402


def wav_duration(path):
    with wave.open(path, 'rb') as w:
        return w.getnframes() / float(w.getframerate())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--speed', type=float, default=0.9)
    ap.add_argument('--voice', default='tongtong')
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'audio'))
    ap.add_argument('--only', default='', help='comma-separated ids to (re)generate')
    ap.add_argument('--pause', type=float, default=20.0, help='seconds between API calls (rate limit)')
    a = ap.parse_args()
    ndir = os.path.join(a.out, 'narration')
    os.makedirs(ndir, exist_ok=True)
    only = set(a.only.split(',')) if a.only else None
    manifest_path = os.path.join(a.out, 'narration.json')
    manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}
    for lid, text in LINES:
        if only and lid not in only:
            continue
        path = os.path.join(ndir, f'{lid}.wav')
        side = os.path.join(ndir, f'{lid}.txt')
        if os.path.exists(path) and os.path.exists(side) and open(side).read() == text:
            if lid not in manifest:
                manifest[lid] = {'text': text, 'file': os.path.relpath(path, ROOT), 'dur': round(wav_duration(path), 3),
                                 'voice': a.voice, 'speed': a.speed}
            continue  # already generated (text matches sidecar)
        for attempt in range(30):
            r = subprocess.run(['z-ai', 'tts', '-i', text, '-o', path, '-v', a.voice, '--speed', str(a.speed)],
                               capture_output=True, text=True)
            if r.returncode == 0 and os.path.exists(path) and os.path.getsize(path) > 1000:
                break
            wait = min(15 * (attempt + 1), 150)
            print(f'  retry {lid} in {wait}s ({(r.stderr or r.stdout).strip().splitlines()[-1][:80]})', flush=True)
            time.sleep(wait)
        else:
            print('FAIL', lid)
            sys.exit(1)
        d = wav_duration(path)
        open(side, 'w').write(text)
        manifest[lid] = {'text': text, 'file': os.path.relpath(path, ROOT), 'dur': round(d, 3), 'voice': a.voice, 'speed': a.speed}
        json.dump(manifest, open(manifest_path, 'w'), indent=1)
        print(f'{lid:6s} {d:6.2f}s  {text[:70]}', flush=True)
        time.sleep(a.pause)
    total = sum(v['dur'] for v in manifest.values())
    print(f'TOTAL narration {total:.1f}s over {len(manifest)} lines')


if __name__ == '__main__':
    main()
