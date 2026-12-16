import os, hashlib, json, sys
need = {}
t = json.load(open(os.environ.get('TREE','headtree_1acfde87.json')))
for e in t['tree']:
    if e['type']=='blob': need.setdefault(e['sha'], []).append(e['path'])
found = {}
for root in sys.argv[1:]:
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in ('.git','node_modules','paper-swipe','__pycache__','.pytest_cache')]
        if 'paper-swipe' in dp: continue
        for f in fn:
            p = os.path.join(dp, f)
            try:
                if os.path.islink(p) or os.path.getsize(p) > 5_000_000: continue
                b = open(p,'rb').read()
            except Exception: continue
            s = hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
            if s in need and s not in found: found[s] = p
json.dump(found, open(os.environ.get('OUT','blobfound.json'),'w'))
print('need', len(need), 'found', len(found))
