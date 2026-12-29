#!/usr/bin/env python3
"""Final assembly: shot chunks (encoded on the render farm) -> intertitles -> graded 1080p film with sound.
Usage: python3 scripts/post/assemble.py --chunks DIR [--out download/Seeds_of_Ash_1080p.mp4] [--mix build/audio/mix.wav]
                               [--work build/assemble] [--crf 18] [--scale 1920:804] [--preview]
Chunks are named <SHOT>_<f0>_<f1>.mp4 (ffmpeg start/end frames, inclusive)."""
import argparse, glob, importlib, json, os, re, subprocess, sys, shutil
from fractions import Fraction
HERE = os.path.dirname(os.path.abspath(__file__))
# Keep renderer tooling reusable while resolving timeline/narration from the selected project.
ROOT = os.path.abspath(os.environ.get('PRODUCTION_PROJECT_ROOT', os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, ROOT)
PROJECT_SPEC_PATH = os.path.join(ROOT, 'production', 'project.json')
with open(PROJECT_SPEC_PATH, encoding='utf-8') as _project_file:
    PROJECT_SPEC = json.load(_project_file)
timeline = importlib.import_module(PROJECT_SPEC['timeline_module'])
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
FPS_RATE = Fraction(int(timeline.FPS), 1) / Fraction(str(getattr(timeline, 'FPS_BASE', 1.0)))
FPS_TEXT = str(FPS_RATE.numerator) if FPS_RATE.denominator == 1 else f'{FPS_RATE.numerator}/{FPS_RATE.denominator}'
FPS_FLOAT = float(FPS_RATE)
FRAME_W, FRAME_H = 1280, 536


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print('CMD FAILED', ' '.join(cmd)[:300]); print(r.stderr[-1500:]); sys.exit(1)
    return r


def text_card(path, lines, dur, work, size=54, color='white', fade=0.8, bg='black', sub_size=30, font=None, line_gap=1.35):
    """A static title/credits card with fades. lines: list of (text, size, font_path_or_None, color)."""
    W, H = FRAME_W, FRAME_H
    scale = min(W / 1280.0, H / 536.0)
    total_h = sum(int(l[1] * scale * line_gap) for l in lines)
    y = (H - total_h) // 2
    filters = []
    for i, (text, sz, fnt, col) in enumerate(lines):
        f = fnt or font or FONT_SANS
        sz = max(1, int(sz * scale))
        yy = y + 12
        esc = text.replace('\\', '').replace(':', '\\:').replace("'", '’').replace('%', '\\%')
        filters.append(f"drawtext=fontfile='{f}':text='{esc}':fontcolor={col}:fontsize={sz}:x=(w-text_w)/2:y={yy}")
        y += int(sz * line_gap)
    vf = ','.join(filters)
    if fade:
        vf += f",fade=t=in:st=0:d={fade},fade=t=out:st={dur - fade}:d={fade}"
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', f'color=c={bg}:s={W}x{H}:r={FPS_TEXT}', '-t', str(dur), '-vf', vf,
         '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', path])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chunks', required=True)
    ap.add_argument('--mix', default=os.path.join(ROOT, 'build', 'audio', 'mix.wav'))
    ap.add_argument('--out', default=os.path.join(os.path.dirname(ROOT), 'download', 'Seeds_of_Ash_1080p.mp4'))
    ap.add_argument('--work', default=os.path.join(ROOT, 'build', 'assemble'))
    ap.add_argument('--crf', default='18')
    ap.add_argument('--scale', default=None, help='legacy intermediate WIDTH:HEIGHT override')
    ap.add_argument('--master-width', type=int, default=None)
    ap.add_argument('--master-height', type=int, default=None)
    ap.add_argument('--fit', choices=('contain', 'cover'), default=None)
    ap.add_argument('--preview', action='store_true', help='fast preset, no grain')
    ap.add_argument('--resolution-percentage', type=int, default=100,
                    help='input chunk resolution percentage from the project manifest')
    a = ap.parse_args()
    if not 1 <= a.resolution_percentage <= 100:
        ap.error('--resolution-percentage must be between 1 and 100')
    global FRAME_W, FRAME_H
    spec_path = os.path.join(ROOT, 'production', 'project.json')
    with open(spec_path, encoding='utf-8') as _project_file:
        spec = json.load(_project_file)
    FRAME_W = max(1, round(spec['resolution']['width'] * a.resolution_percentage / 100))
    FRAME_H = max(1, round(spec['resolution']['height'] * a.resolution_percentage / 100))
    master = spec.get('master', {})
    master_w = a.master_width or int(master.get('width', 1920))
    master_h = a.master_height or int(master.get('height', 1080))
    fit = a.fit or master.get('fit', 'contain')
    if not 64 <= master_w <= 16384 or not 64 <= master_h <= 16384:
        ap.error('master dimensions must be between 64 and 16384')
    if a.scale:
        try:
            sw, sh = (int(v) for v in a.scale.split(':'))
        except Exception:
            ap.error('--scale must be WIDTH:HEIGHT')
        scale_filter = f'scale={sw}:{sh}:flags=lanczos'
    elif fit == 'cover':
        scale_filter = (
            f'scale={master_w}:{master_h}:flags=lanczos:force_original_aspect_ratio=increase,'
            f'crop={master_w}:{master_h}'
        )
    else:
        scale_filter = (
            f'scale={master_w}:{master_h}:flags=lanczos:force_original_aspect_ratio=decrease'
        )
    pad_filter = f'pad={master_w}:{master_h}:(ow-iw)/2:(oh-ih)/2'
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
    render_kinds = {'shot', 'unit', 'segment', 'simulation', 'scene'}
    for (sid, kind, start, dur, narr, act, desc) in layout:
        if kind in render_kinds:
            nf = int(round(dur * FPS_FLOAT))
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
                    title = PROJECT_SPEC.get('title', 'Untitled Production')
                    subtitle = PROJECT_SPEC.get('title_subtitle') or PROJECT_SPEC.get('description', '')
                    lines = [(title, 86, FONT_TITLE, 'white')]
                    if subtitle:
                        lines.append((subtitle, 26, FONT_SANS, 'gray'))
                    text_card(card, lines, dur, a.work, fade=1.2)
                elif kind == 'credits':
                    title = PROJECT_SPEC.get('title', 'Untitled Production')
                    credits = PROJECT_SPEC.get('credits') or ['Created with the Blender production pipeline']
                    lines = [(title, 40, FONT_TITLE, 'white'), ('', 16, None, 'white')]
                    lines.extend((str(line), 20, FONT_SANS, 'white') for line in credits)
                    text_card(card, lines, dur, a.work, fade=1.5)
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
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'libx264', '-crf', '10', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-r', FPS_TEXT, concat])
    from scripts.pipeline.finish import build_filter_chain
    grading = master.get('grading', {})
    vf = build_filter_chain(scale_filter, pad_filter, grading, preview=a.preview)
    if a.preview:
        enc = ['-c:v', 'libx264', '-preset', 'fast', '-crf', '22']
    else:
        enc = ['-c:v', 'libx264', '-preset', 'slow', '-crf', a.crf, '-tune', 'film', '-profile:v', 'high', '-level', '4.1']
    audio = ['-i', a.mix] if os.path.exists(a.mix) else []
    run(['ffmpeg', '-y', '-v', 'error', '-i', concat] + audio + ['-vf', vf] + enc +
        ['-pix_fmt', 'yuv420p', '-r', FPS_TEXT, '-movflags', '+faststart'] + (['-c:a', 'aac', '-b:a', '256k', '-shortest'] if audio else []) + [a.out])
    # Narration cues are optional and project-configurable.
    srt = os.path.splitext(a.out)[0] + '.srt'
    narration_rel = PROJECT_SPEC.get('narration_manifest', 'film/narration.json')
    narration_path = os.path.join(ROOT, narration_rel)
    narration_manifest = {}
    if os.path.isfile(narration_path):
        with open(narration_path, encoding='utf-8') as _narration_file:
            narration_manifest = json.load(_narration_file)
    render_kinds = {'shot', 'unit', 'segment', 'simulation', 'scene'}
    cue_id = 1
    with open(srt, 'w', encoding='utf-8') as fh:
        for (sid, kind, start_s, dur_s, narr, act, desc) in layout:
            if kind not in render_kinds:
                continue
            for (lid, off, cue_dur) in narr:
                cue_text = narration_manifest.get(lid, {}).get('text', '')
                if not cue_text:
                    continue
                t0, t1 = start_s + off, start_s + off + cue_dur
                def ts(value):
                    h = int(value // 3600); m = int(value % 3600 // 60); sec = value % 60
                    return f'{h:02d}:{m:02d}:{int(sec):02d},{int((sec - int(sec)) * 1000):03d}'
                fh.write(f'{cue_id}\n{ts(t0)} --> {ts(t1)}\n{cue_text}\n\n')
                cue_id += 1
    print('WROTE', a.out, os.path.getsize(a.out) // 1024 // 1024, 'MB', 'and', srt)


if __name__ == '__main__':
    main()
