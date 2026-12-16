"""Bar 3: materialize each sealed repo at its pinned commit, run D2's detect_repos.py, compare per field. Prints item numbers only."""
import json, subprocess, os, glob, sys
S = json.load(open('/workspace/d2-bar3-sealed/set.json'))
clones = {}
for g in glob.glob('/workspace/d2-bar3-sealed/clones/**/.git', recursive=True):
    d = os.path.dirname(g)
    u = subprocess.run(['git', '-C', d, 'config', '--get', 'remote.origin.url'], capture_output=True, text=True).stdout.strip()
    clones.setdefault(u.rstrip('/').removesuffix('.git').lower(), d)
res = []
for i, it in enumerate(S, 1):
    src = clones.get(it['url'].rstrip('/').removesuffix('.git').lower())
    dst = f'/workspace/d2-review/bar3/item{i}'
    if src is None:
        res.append({'item': i, 'error': 'no clone'}); continue
    if not os.path.isdir(dst):
        subprocess.run(['git', 'clone', '-q', '--no-hardlinks', src, dst], check=True)
    subprocess.run(['git', '-C', dst, 'checkout', '-q', '--detach', it['commit_sha']], check=True)
    subprocess.run(['git', '-C', dst, 'clean', '-qfdx'], check=True)
    head = subprocess.run(['git', '-C', dst, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', dst, 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()
    line = subprocess.run([sys.executable, '/workspace/d2-review/head/audit/data/D2/detect_repos.py', dst], capture_output=True, text=True, check=True).stdout
    got = json.loads(line)['detection']; want = it['expected Detection']
    mism = sorted(k for k in set(got) | set(want) if got.get(k) != want.get(k))
    res.append({'item': i, 'pinned_ok': head == it['commit_sha'], 'clean': not dirty, 'mismatch': mism,
                'got': got, 'want': want})
json.dump(res, open('/workspace/d2-review/bar3/results.private.json', 'w'), indent=1)
for r in res:
    print(r['item'], 'pinned', r.get('pinned_ok'), 'clean', r.get('clean'), 'PASS' if not r.get('mismatch') and 'error' not in r else 'FAIL', r.get('mismatch', r.get('error')))
