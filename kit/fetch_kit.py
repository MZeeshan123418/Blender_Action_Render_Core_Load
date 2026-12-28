#!/usr/bin/env python3
"""Designer-kit fetcher: downloads the curated CC0 asset set from Poly Haven's API/CDN, verifying md5.
Usage: python3 kit/fetch_kit.py [--out assets] [--manifest kit/manifest.json] [--only hdri,textures,models]
Files land in assets/<hdri|textures|models>/<id>/... and a verified assets/manifest.json is written.
Everything is CC0 (polyhaven.com). No auth needed. Resumable: existing verified files are skipped."""
import argparse, hashlib, json, os, sys, time, urllib.request

API = 'https://api.polyhaven.com'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
TEX_MAPS = dict(diffuse='Diffuse', nor='nor_gl', rough='Rough', ao='AO')


def get_json(path, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(API + path, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(30 * (i + 1))


def fetch(url, dest, md5=None, tries=6):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        h = hashlib.md5(open(dest, 'rb').read()).hexdigest()
        if md5 is None or h == md5:
            return 'kept'
        os.remove(dest)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for i in range(tries):
        time.sleep(2 + 2 * i)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=300) as r, open(dest + '.part', 'wb') as w:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    w.write(b)
            h = hashlib.md5(open(dest + '.part', 'rb').read()).hexdigest()
            if md5 and h != md5:
                os.remove(dest + '.part')
                raise ValueError('md5 mismatch')
            os.rename(dest + '.part', dest)
            return 'ok'
        except Exception:
            if os.path.exists(dest + '.part'):
                os.remove(dest + '.part')
            if i == tries - 1:
                raise
            time.sleep(60 * (i + 1))


def get_hdri(man, entry, out):
    d = os.path.join(out, 'hdri', entry['id'])
    if os.path.isdir(d) and any(x.endswith('.hdr') for x in os.listdir(d)):
        return dict(type='hdri', id=entry['id'], res=entry.get('res', '2k'),
                    files=[os.path.relpath(os.path.join(d, x), out) for x in os.listdir(d)],
                    md5={}, size=0, license='CC0', source='polyhaven.com', status='kept')
    files = get_json(f"/files/{entry['id']}")
    res = entry.get('res', '2k')
    f = files['hdri'][res]['hdr']
    dest = os.path.join(out, 'hdri', entry['id'], f"{entry['id']}_{res}.hdr")
    st = fetch(f['url'], dest, f['md5'])
    return dict(type='hdri', id=entry['id'], res=res, files=[os.path.relpath(dest, out)],
                md5={os.path.basename(dest): f['md5']}, size=f['size'], license='CC0', source='polyhaven.com', status=st)


def get_texture(man, entry, out):
    tdir = os.path.join(out, 'textures', entry['id'])
    if os.path.isdir(tdir) and os.path.exists(os.path.join(tdir, 'diffuse.jpg')):
        maps = [x for x in os.listdir(tdir) if x.endswith('.jpg')]
        return dict(type='textures', id=entry['id'], res=entry.get('res', '2k'),
                    files=[os.path.relpath(os.path.join(tdir, x), out) for x in maps],
                    md5={}, size=0, maps={x[:-4]: x for x in maps}, license='CC0', source='polyhaven.com', status='kept')
    files = get_json(f"/files/{entry['id']}")
    res = entry.get('res', '2k')
    rec = dict(type='textures', id=entry['id'], res=res, files=[], md5={}, size=0, license='CC0', source='polyhaven.com', maps={})
    for short, key in TEX_MAPS.items():
        f = files.get(key, {}).get(res, {}).get('jpg')
        if not f:
            continue
        dest = os.path.join(out, 'textures', entry['id'], f'{short}.jpg')
        st = fetch(f['url'], dest, f['md5'])
        rec['files'].append(os.path.relpath(dest, out))
        rec['md5'][short + '.jpg'] = f['md5']
        rec['maps'][short] = os.path.basename(dest)
        rec['size'] += f['size']
        rec.setdefault('status', st)
    if not rec['files']:
        raise ValueError(f"texture {entry['id']}: no maps")
    return rec


def get_model(man, entry, out):
    d = os.path.join(out, 'models', entry['id'])
    gltf_path = os.path.join(d, entry['id'] + '_2k.gltf')
    if os.path.exists(gltf_path):
        fs = []
        for root, _, names in os.walk(d):
            fs += [os.path.relpath(os.path.join(root, n), out) for n in names]
        return dict(type='models', id=entry['id'], res='2k', files=fs, md5={}, size=0,
                    license='CC0', source='polyhaven.com', status='kept')
    files = get_json(f"/files/{entry['id']}")
    g = files['gltf']['2k']['gltf']
    st = fetch(g['url'], gltf_path, g['md5'])
    size = g['size']
    md5s = {os.path.basename(gltf_path): g['md5']}
    for rel, f in g.get('include', {}).items():
        dest = os.path.join(d, rel)
        st = fetch(f['url'], dest, f['md5'])
        size += f['size']
        md5s[rel] = f['md5']
    return dict(type='models', id=entry['id'], res='2k', files=[os.path.relpath(gltf_path, out)],
                md5=md5s, size=size, license='CC0', source='polyhaven.com', status=st)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='assets')
    ap.add_argument('--manifest', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'manifest.json'))
    ap.add_argument('--only', default='', help='comma list: hdri,textures,models')
    a = ap.parse_args()
    man = json.load(open(a.manifest))
    only = set(x for x in a.only.split(',') if x)
    out = a.out
    os.makedirs(out, exist_ok=True)
    done = {}
    path = os.path.join(out, 'manifest.json')
    if os.path.exists(path):
        done = {e['id']: e for e in json.load(open(path))}
    entries = [e for e in man if not only or e['type'] in only]
    results = []
    for i, e in enumerate(entries):
        try:
            if e['id'] in done and done[e['id']].get('size'):
                results.append(done[e['id']])
                continue
            fn = {'hdri': get_hdri, 'textures': get_texture, 'models': get_model}[e['type']]
            r = fn(man, e, out)
            results.append(r)
            print(f"[{i+1}/{len(entries)}] {e['type']:9s} {e['id']:28s} {r['size']/1e6:7.1f}MB {r['status']}", flush=True)
        except Exception as ex:
            print(f"[{i+1}/{len(entries)}] {e['type']:9s} {e['id']:28s} FAIL {ex}", flush=True)
            results.append(dict(type=e['type'], id=e['id'], error=str(ex)))
        json.dump(results, open(path, 'w'), indent=1)
        time.sleep(4.0)
    ok = sum(1 for r in results if not r.get('error'))
    total = sum(r.get('size', 0) for r in results) / 1e6
    print(f"DONE {ok}/{len(entries)} assets, {total:.0f}MB -> {path}")
    bad = [r['id'] for r in results if r.get('error')]
    if bad:
        print('FAILED:', bad)
        sys.exit(1)


if __name__ == '__main__':
    main()
