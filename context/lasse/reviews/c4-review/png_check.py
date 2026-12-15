# Screens leg: try to recover the 6 C4 PNGs from connector outputs; check blob sha, manifest sha256, PNG dims.
import hashlib, json, struct, sys
sys.path.insert(0, '/workspace'); from getblob import extract
AT = '/workspace/agent-tools/'
OUTS = sys.argv[1:]
tree = {e['path']: e for e in json.load(open('tree_head.json'))['tree']}
man = json.load(open('head/audit/data/C4/screens/manifest.json'))
for m in man:
    p = 'audit/data/C4/screens/' + m['file']; want = tree[p]['sha']; size = tree[p]['size']
    got, src = None, None
    for f in OUTS:
        x = extract(AT + f, want)
        if x is not None: got, src = x, f; break
    if got is None:
        print('UNVERIFIABLE', m['file'], 'blob', want[:8], 'size', size, '| no connector output reproduces the blob'); continue
    s256 = hashlib.sha256(got).hexdigest()
    ok_png = got[:8] == b'\x89PNG\r\n\x1a\n' and got[12:16] == b'IHDR'
    w, h = struct.unpack('>II', got[16:24]) if ok_png else (None, None)
    open('pngs/' + m['file'], 'wb').write(got)
    vw, vh = map(int, m['viewport'].split('x'))
    dims = ok_png and (w, h) == (vw, vh)
    print('PASS' if (s256 == m['sha256'] and dims) else 'FAIL', m['file'], 'blob ok', 'sha256', s256 == m['sha256'], 'dims', w, h, 'src', src)
