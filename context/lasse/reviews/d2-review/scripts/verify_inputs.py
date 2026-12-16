"""Check every input file the packet cites (input_path + input_blob_sha1) against the staged inputs dir."""
import json, hashlib, os, sys
pk, IN = json.load(open(sys.argv[1])), sys.argv[2]
seen = {}
def walk(x):
    if isinstance(x, dict):
        if 'input_path' in x and 'input_blob_sha1' in x: seen[x['input_path']] = x['input_blob_sha1']
        for v in x.values(): walk(v)
    elif isinstance(x, list):
        for v in x: walk(v)
walk(pk)
bad = []
for p, s in sorted(seen.items()):
    f = os.path.join(IN, p)
    b = open(f, 'rb').read() if os.path.isfile(f) else None
    if b is None or hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest() != s: bad.append(p)
print(len(seen), 'cited inputs; mismatched/missing:', bad)
