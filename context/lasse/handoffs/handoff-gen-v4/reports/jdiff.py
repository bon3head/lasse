import json, sys
def walk(a, b, p=''):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            q = p + '.' + k if p else k
            if k not in a: print('ADDED   ', q, '=', json.dumps(b[k])[:300])
            elif k not in b: print('REMOVED ', q)
            else: walk(a[k], b[k], q)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): walk(x, y, '%s[%d]' % (p, i))
    elif a != b:
        if isinstance(a, list) and isinstance(b, list):
            ka = [json.dumps(x, sort_keys=True) for x in a]; kb = [json.dumps(x, sort_keys=True) for x in b]
            extra = [x for x in kb if x not in ka]; gone = [x for x in ka if x not in kb]
            print('LIST    ', p, 'len %d -> %d; added %d, removed %d' % (len(a), len(b), len(extra), len(gone)))
            for x in extra: print('   + ', x[:300])
            for x in gone: print('   - ', x[:300])
        else: print('CHANGED ', p, ':', json.dumps(a)[:150], '->', json.dumps(b)[:150])
walk(json.load(open(sys.argv[1])), json.load(open(sys.argv[2])))
