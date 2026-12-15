# Verify packet inputs (copied to packet/inputs) against connector truth: git blob shas and API JSON.
import json, hashlib, os, sys
sys.path.insert(0, os.path.dirname(__file__)); from j import load
AT = '/workspace/agent-tools/'
IN = 'packet/inputs'
def blob(b): return hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
def tmap(t): return {e['path']: e['sha'] for e in t['tree'] if e['type'] == 'blob'}
eb = tmap(json.load(open('tree_eb60.json')))
hd = tmap(json.load(open('tree_head.json')))
b59 = tmap(load(AT + '8f1a99f9-2ba5-425f-b0d8-9e75311d41ae.txt'))
bad = 0
def chk(label, path, want):
    global bad
    got = blob(open(path, 'rb').read()); ok = got == want; bad += not ok
    print('OK ' if ok else 'BAD', label, os.path.relpath(path, IN), got[:8], (want or 'MISSING')[:8])
for root, _, fs in os.walk(IN + '/main/files'):
    for f in fs:
        p = os.path.join(root, f); chk('main@eb60', p, eb.get(os.path.relpath(p, IN + '/main/files')))
chk('main@eb60', IN + '/main/receipts.log', eb.get('audit/receipts.log'))
for root, _, fs in os.walk(IN + '/C4/head'):
    for f in fs:
        p = os.path.join(root, f); chk('head', p, hd.get(os.path.relpath(p, IN + '/C4/head')))
for root, _, fs in os.walk(IN + '/C4/base'):
    for f in fs:
        p = os.path.join(root, f); chk('base@5944', p, b59.get(os.path.relpath(p, IN + '/C4/base')))
def same(label, a, b):
    global bad
    ok = a == b; bad += not ok; print('OK ' if ok else 'BAD', label)
same('maintree.json == connector tree eb60f469', tmap(json.load(open(IN + '/main/maintree.json'))), eb)
same('headtree.json == connector tree 9f6e58e3', tmap(json.load(open(IN + '/C4/headtree.json'))), hd)
same('base_tree_59449452.json == connector tree', tmap(json.load(open(IN + '/base_tree_59449452.json'))), b59)
cmp_f, cmp_c = json.load(open(IN + '/C4/compare.json')), load(AT + '98319824-519f-4f25-a6c7-b2251bd42a6c.txt')
for k in ('status', 'ahead_by', 'behind_by', 'total_commits'): same('compare.' + k, cmp_f.get(k), cmp_c.get(k))
same('compare.merge_base', cmp_f['merge_base_commit']['sha'], cmp_c['merge_base_commit']['sha'])
same('compare.base_commit', cmp_f['base_commit']['sha'], cmp_c['base_commit']['sha'])
same('compare.commits', [c['sha'] for c in cmp_f['commits']], [c['sha'] for c in cmp_c['commits']])
same('compare.files', {f['filename']: f['sha'] for f in cmp_f['files']}, {f['filename']: f['sha'] for f in cmp_c['files']})
pc_f, pc_c = json.load(open(IN + '/C4/prcommits.json')), load(AT + '1ae4cffe-1d2d-422c-b5e7-42665a5f7662.txt')
same('prcommits sha+parents', [(c['sha'], [p['sha'] for p in c['parents']]) for c in pc_f], [(c['sha'], [p['sha'] for p in c['parents']]) for c in pc_c])
pf_f, pf_c = json.load(open(IN + '/C4/prfiles.json')), load(AT + 'b7a42609-4ddf-4581-acb4-ebcdbb7193a2.txt')
same('prfiles', {f['filename']: f['sha'] for f in pf_f}, {f['filename']: f['sha'] for f in pf_c})
pr_f, pr_c = json.load(open(IN + '/C4/pr.json')), load(AT + 'c220d7c8-d5b2-4bbc-b6bd-9f86783a5f42.txt')
for k in ('number', 'body', 'title', 'state', 'draft'): same('pr.' + k, pr_f.get(k), pr_c.get(k))
same('pr.head.sha', pr_f['head']['sha'], pr_c['head']['sha']); same('pr.base.sha', pr_f['base']['sha'], pr_c['base']['sha'])
hc_f, hc_c = json.load(open(IN + '/main/headcommit.json')), load(AT + '5cca4e87-d1dc-4864-84f3-ad27f7199739.txt')
same('headcommit.sha', hc_f['sha'], hc_c['sha'])
same('headcommit.parents', [p['sha'] for p in hc_f['parents']], [p['sha'] for p in hc_c['parents']])
print('tip.json:', json.load(open(IN + '/main/tip.json')) if os.path.getsize(IN + '/main/tip.json') < 400 else open(IN + '/main/tip.json').read()[:300])
print('BAD count', bad)
