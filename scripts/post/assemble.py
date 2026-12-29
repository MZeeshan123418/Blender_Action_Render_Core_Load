#!/usr/bin/env python3
"""Final assembly: shot chunks (encoded on the render farm) -> intertitles -> graded 1080p film with sound.
Usage: python3 scripts/post/assemble.py --chunks DIR [--out download/Seeds_of_Ash_1080p.mp4] [--mix build/audio/mix.wav]
                               [--work build/assemble] [--crf 18] [--scale 1920x804] [--preview]
Chunks are named <SHOT>_<f0>_<f1>.mp4 (ffmpeg start/end frames, inclusive)."""
import argparse, glob, json, os, re, subprocess, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
# Keep renderer tooling reusable while resolving timeline/narration from the selected project.
ROOT = os.path.abspath(os.environ.get('PRODUCTION_PROJECT_ROOT', os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, ROOT)
from film import timeline
def _first_font(*candidates):
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    raise RuntimeError("No usable font found; install DejaVu fonts or set PRODUCTION_FONT_*")

FONT_TITLE = os.environ.get('PRODUCTION_FONT_TITLE') or _first_font(
    os.path.join(ROOT, 'assets', 'fonts', 'NotoSansSC-Regular.ttf'),
    '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
)
FONT_SANS = os.environ.get('PRODUCTION_FONT_SANS') or _first_font(
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
)
FONT_SANS_B = os.environ.get('PRODUCTION_FONT_SANS_BOLD') or _first_font(
    os.path.join(ROOT, 'assets', 'fonts', 'LiberationSans-Bold.ttf'),
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
)
FPS = 24


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print('CMD FAILED', ' '.join(cmd)[:300]); print(r.stderr[-1500:]); sys.exit(1)
    return r


def text_card(path, lines, dur, work, size=54, color='white', fade=0.8, bg='black', sub_size=30, font=None, line_gap=1.35):
    """A static title/credits card with fades. lines: list of (text, size, font_path_or_None, color)."""
    W, H = 1920, 804
    total_h = sum(int(l[1] * line_gap) for l in lines)
    y = (H - total_h) // 2
    filters = []
    for i, (text, sz, fnt, col) in enumerate(lines):
        f = fnt or font or FONT_SANS
        sz = int(sz * 1.5)
        yy = y + 12
        esc = text.replace('\\', '').replace(':', '\\:').replace("'", '’').replace('%', '\\%')
        filters.append(f"drawtext=fontfile='{f}':text='{esc}':fontcolor={col}:fontsize={sz}:x=(w-text_w)/2:y={yy}")
        y += int(sz * line_gap)
    vf = ','.join(filters)
    if fade:
        vf += f",fade=t=in:st=0:d={fade},fade=t=out:st={dur - fade}:d={fade}"
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', f'color=c={bg}:s={W}x{H}:r={FPS}', '-t', str(dur), '-vf', vf,
         '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', path])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chunks', required=True)
    ap.add_argument('--mix', default=os.path.join(ROOT, 'build', 'audio', 'mix.wav'))
    ap.add_argument('--out', default=os.path.join(os.path.dirname(ROOT), 'download', 'Seeds_of_Ash_1080p.mp4'))
    ap.add_argument('--work', default=os.path.join(ROOT, 'build', 'assemble'))
    ap.add_argument('--crf', default='18')
    ap.add_argument('--scale', default='1920:804')
    ap.add_argument('--preview', action='store_true', help='fast preset, no grain')
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    files = sorted(glob.glob(os.path.join(a.chunks, '*.mp4')))
    by = {}
    for f in files:
        m = re.match(r'([A-Za-z0-9][A-Za-z0-9_-]{0,31})_(\d+)_(\d+)\.mp4', os.path.basename(f))
        if m:
            by.setdefault(m.group(1), []).append((int(m.group(2)), int(m.group(3)), f))
    missing = []
    segments = []
    layout = timeline.layout()
    for (sid, kind, start, dur, narr, act, desc) in layout:
        if kind == 'shot':
            nf = int(round(dur * FPS))
            chunks = sorted(by.get(sid, []))
            f = 1
            for (f0, f1, path) in chunks:
                if f0 != f:
                    missing.append(f'{sid}: gap at {f} (have {f0}-{f1})')
                f = f1 + 1
            if not chunks:
                missing.append(f'{sid}: no chunks')
            elif f <= nf:
                missing.append(f'{sid}: ends at {f - 1} of {nf}')
            for (_, _, path) in chunks:
                segments.append(path)
        else:
            card = os.path.join(a.work, f'{sid}.mp4')
            if not os.path.exists(card):
                if sid == 'T_open':
                    text_card(card, [('SEEDS OF ASH', 86, FONT_TITLE, 'white'), ('a procedural short film', 26, FONT_SANS, 'gray')], dur, a.work, fade=1.2)
                elif sid == 'T_credits':
                    text_card(card, [('SEEDS OF ASH', 40, FONT_TITLE, 'white'),
                                     ('', 20, None, 'white'),
                                     ('written, built and animated procedurally', 24, FONT_SANS, 'white'),
                                     ('cityfilm pipeline  ·  Blender 4.5  ·  rendered on GitHub Actions', 20, FONT_SANS, 'gray'),
                                     ('', 16, None, 'white'),
                                     ('Narration: Mira, old  ·  z-ai voices', 22, FONT_SANS, 'white'),
                                     ('Music and sound design: procedural (numpy/scipy)', 22, FONT_SANS, 'white'),
                                     ('Sets, characters, vehicles, creatures: code, no assets', 20, FONT_SANS, 'gray'),
                                     ('', 16, None, 'white'),
                                     ('Nana’s tomatoes were real.', 22, FONT_TITLE, 'white')], dur, a.work, fade=1.5)
                else:
                    text_card(card, [(desc, 54, FONT_TITLE, 'white')], dur, a.work, fade=0.8)
            segments.append(card)
    if missing:
        print('INCOMPLETE RENDER:'); print('\n'.join(missing)); sys.exit(2)
    lst = os.path.join(a.work, 'concat.txt')
    with open(lst, 'w') as fh:
        for p in segments:
            fh.write(f"file '{os.path.abspath(p)}'\n")
    print('segments', len(segments), 'total', round(sum(r[3] for r in layout), 1), 's')
    concat = os.path.join(a.work, 'concat.mp4')
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'libx264', '-crf', '10', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-r', str(FPS), concat])
    sw, sh = a.scale.split(':')
    if a.preview:
        vf = f'scale={sw}:{sh}:flags=lanczos,pad=1920:1080:(ow-iw)/2:(oh-ih)/2'
        enc = ['-c:v', 'libx264', '-preset', 'fast', '-crf', '22']
    else:
        vf = (f'scale={sw}:{sh}:flags=lanczos,eq=contrast=1.03:saturation=1.06:brightness=0.0,'
              f'vignette=PI/5,noise=alls=5:allf=t+u,pad=1920:1080:(ow-iw)/2:(oh-ih)/2')
        enc = ['-c:v', 'libx264', '-preset', 'slow', '-crf', a.crf, '-tune', 'film', '-profile:v', 'high', '-level', '4.1']
    audio = ['-i', a.mix] if os.path.exists(a.mix) else []
    run(['ffmpeg', '-y', '-v', 'error', '-i', concat] + audio + ['-vf', vf] + enc +
        ['-pix_fmt', 'yuv420p', '-r', str(FPS), '-movflags', '+faststart'] + (['-c:a', 'aac', '-b:a', '256k', '-shortest'] if audio else []) + [a.out])
    # narration subtitles (optional sidecar)
    srt = os.path.splitext(a.out)[0] + '.srt'
    n = 1
    with open(srt, 'w') as fh:
        for (sid, kind, start, dur, narr, act, desc) in layout:
            if kind != 'shot':
                continue
            import json as _j
            man = _j.load(open(os.path.join(ROOT, 'film', 'narration.json')))
            for (lid, off, d) in narr:
                t0, t1 = start + off, start + off + d
                def ts(t):
                    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
                    return f'{h:02d}:{m:02d}:{int(s):02d},{int((s - int(s)) * 1000):03d}'
                fh.write(f'{n}\n{ts(t0)} --> {ts(t1)}\n{man.get(lid, {}).get("text", "")}\n\n'); n += 1
    print('WROTE', a.out, os.path.getsize(a.out) // 1024 // 1024, 'MB', 'and', srt)


if __name__ == '__main__':
    main()
