#!/usr/bin/env python3
"""GitHub render-farm control (token read from ~/.gh_token, never printed).
  gh_farm.py dispatch [--shots all|S01,S03] [--chunk 120] [--spp 4] [--pct 100] [--ref main] [--repo owner/repo]
  gh_farm.py status  [--repo owner/repo]        # latest render run: job counts, failures
  gh_farm.py fetch   [--repo owner/repo] [--dir build/chunks_ci]   # download chunk artifacts
  gh_farm.py run <workflow> [--repo owner/repo]  # dispatch bench/stills workflows"""
import argparse, io, json, os, re, subprocess, sys, time, urllib.request, urllib.error, zipfile

API = 'https://api.github.com'


def token():
    return open(os.path.expanduser('~/.gh_token')).read().strip()


def repo_from_git():
    try:
        url = subprocess.check_output(['git', 'remote', 'get-url', 'origin'], text=True).strip()
    except Exception:
        return None
    m = re.search(r'github\.com[/:]([\w.-]+/[\w.-]+?)(\.git)?$', url)
    return m.group(1) if m else None


def api(method, path, repo=None, body=None, raw=False):
    url = API + (path.format(repo=repo) if '{repo}' in path else path)
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={'Authorization': f'Bearer {token()}', 'Accept': 'application/vnd.github+json',
                                          'X-GitHub-Api-Version': '2022-11-28'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
            return data if raw else (json.loads(data) if data else {})
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, e.read()[:300]); sys.exit(1)


def dispatch(a):
    repo = a.repo or repo_from_git()
    body = {'ref': a.ref, 'inputs': {'shots': a.shots, 'chunk': str(a.chunk), 'spp': str(a.spp), 'pct': str(a.pct), 'ref': a.ref}}
    api('POST', '/repos/{repo}/actions/workflows/render.yml/dispatches', repo, body)
    print('dispatched render for', a.shots, 'chunk', a.chunk, '->', repo, 'ref', a.ref)


def status(a):
    repo = a.repo or repo_from_git()
    runs = api('GET', '/repos/{repo}/actions/workflows/render.yml/runs?per_page=3', repo).get('workflow_runs', [])
    if not runs:
        print('no runs'); return
    run = runs[0]
    print(f"latest run {run['id']} status={run['status']} conclusion={run['conclusion']} created={run['created_at']} url={run['html_url']}")
    jobs = api('GET', f"/repos/{{repo}}/actions/runs/{run['id']}/jobs?per_page=100", repo).get('jobs', [])
    counts = {}
    failed, running = [], []
    for j in jobs:
        if j['name'] in ('plan',):
            continue
        key = j['status'] if j['status'] != 'completed' else j['conclusion']
        counts[key] = counts.get(key, 0) + 1
        if j['conclusion'] in ('failure', 'cancelled', 'timed_out'):
            failed.append(j['name'])
        if j['status'] == 'in_progress':
            running.append(j['name'])
    print('jobs:', counts, 'total', len(jobs) - 1)
    if failed:
        print('FAILED:', failed)
    if running:
        print('running:', len(running), running[:20])


def download_artifact(art_id, repo):
    """Artifact zips redirect to signed Azure URLs that reject auth headers: follow manually."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kw):
            return None
    req = urllib.request.Request(f'{API}/repos/{repo}/actions/artifacts/{art_id}/zip',
                                 headers={'Authorization': f'Bearer {token()}', 'Accept': 'application/vnd.github+json'})
    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(req, timeout=120)
        raise RuntimeError('expected redirect')
    except urllib.error.HTTPError as e:
        if e.code != 302:
            raise
        loc = e.headers['Location']
    with urllib.request.urlopen(urllib.request.Request(loc), timeout=600) as r:
        return r.read()


def fetch(a):
    repo = a.repo or repo_from_git()
    os.makedirs(a.dir, exist_ok=True)
    arts, page = [], 1
    if a.run:
        while True:
            res = api('GET', f'/repos/{{repo}}/actions/runs/{a.run}/artifacts?per_page=100&page={page}', repo)
            arts += res.get('artifacts', [])
            if len(res.get('artifacts', [])) < 100:
                break
            page += 1
    else:
        while True:
            res = api('GET', f'/repos/{{repo}}/actions/artifacts?per_page=100&page={page}', repo)
            arts += res.get('artifacts', [])
            if len(res.get('artifacts', [])) < 100:
                break
            page += 1
    chunks = [x for x in arts if x['name'].startswith('chunk-') and not x['expired']]
    have = set(os.listdir(a.dir))
    n = 0
    for art in chunks:
        name = art['name'][6:]           # chunk-S02a-1-24 -> S02a-1-24
        parts = name.split('-')
        if len(parts) < 3:
            continue
        sid, f0, f1 = parts[0], parts[1], parts[-1]
        target = f'{sid}_{f0}_{f1}.mp4'
        if target in have and os.path.getsize(os.path.join(a.dir, target)) > 10000:
            continue
        data = download_artifact(art['id'], repo)
        z = zipfile.ZipFile(io.BytesIO(data))
        for zf in z.namelist():
            if zf.endswith('.mp4'):
                out = os.path.join(a.dir, os.path.basename(zf))
                open(out, 'wb').write(z.read(zf))
                n += 1
                print('fetched', out, os.path.getsize(out) // 1024, 'KB')
    print('chunks available:', len(chunks), 'downloaded:', n)


def run(a):
    repo = a.repo or repo_from_git()
    api('POST', f'/repos/{{repo}}/actions/workflows/{a.workflow}.yml/dispatches', repo, {'ref': 'main', 'inputs': {}})
    print('dispatched', a.workflow)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name, fn in (('dispatch', dispatch), ('status', status), ('fetch', fetch), ('run', run)):
        p = sub.add_parser(name)
        p.add_argument('--repo', default=None)
        p.set_defaults(fn=fn)
        if name == 'dispatch':
            p.add_argument('--shots', default='all'); p.add_argument('--chunk', type=int, default=120)
            p.add_argument('--spp', type=int, default=4); p.add_argument('--pct', type=int, default=100); p.add_argument('--ref', default='main')
        if name == 'fetch':
            p.add_argument('--dir', default='build/chunks_ci')
            p.add_argument('--run', default=None, help='scope to one workflow run id')
        if name == 'run':
            p.add_argument('workflow', help='bench or stills')
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
