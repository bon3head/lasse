"""Per top-level field: count added/removed/changed leaves between confirmed and v3 packets; list removed/changed leaves."""
import json, sys
sys.path.insert(0, '/workspace/genv3-review')
def flat(v, p=''):
    if isinstance(v, dict):
        if not v: yield p, {}
        for k in sorted(v): yield from flat(v[k], p + '.' + k if p else k)
    elif isinstance(v, list):
        if not v: yield p, []
        for i, x in enumerate(v): yield from flat(x, '%s[%d]' % (p, i))
    else: yield p, v
for u, newp in [a.split('=') for a in sys.argv[1:]]:
    old = dict(flat(json.load(open('/workspace/genv3-review/main_packets/%s_handoff.json' % u))))
    new = dict(flat(json.load(open(newp))))
    print('==', u)
    tops = {}
    for p in sorted(set(old) | set(new)):
        if old.get(p, KeyError) == new.get(p, KeyError): continue
        t = p.split('.')[0].split('[')[0]; kind = 'added' if p not in old else 'removed' if p not in new else 'changed'
        tops.setdefault(t, {}).setdefault(kind, []).append(p)
    for t, d in tops.items():
        print('  %s: %s' % (t, {k: len(v) for k, v in d.items()}))
        for k in ('removed', 'changed'):
            for p in d.get(k, [])[:8]: print('     %s %s: %s -> %s' % (k, p, json.dumps(old.get(p))[:100], json.dumps(new.get(p))[:100]))
