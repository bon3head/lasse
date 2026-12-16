# usage: unwrap.py TREEJSON  src=repo/path [src=path ...]   writes to OUTROOT/path
import sys,hashlib,json,re,os
def gh(b): return hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
tree=json.load(open(sys.argv[1])); root=sys.argv[2]
shas={t['path']:t['sha'] for t in tree['tree'] if t['type']=='blob'}
ok=True
for arg in sys.argv[3:]:
    src,path=arg.split('=',1); want=shas[path]; raw=open(src,'rb').read()
    cands=[raw]
    m=re.match(rb'<cursor_untrusted_data_\w+ source="[^"]*">',raw)
    if m:
        body=raw[m.end():]; e=re.search(rb'</cursor_untrusted_data_\w+>\s*$',body)
        if e: body=body[:e.start()]
        for i in range(0,4):
            for j in range(0,8): cands.append(body[i:len(body)-j if j else None])
    for b in cands:
        if gh(b)==want:
            dst=os.path.join(root,path); os.makedirs(os.path.dirname(dst),exist_ok=True); open(dst,'wb').write(b); print('OK',path); break
    else: print('NOMATCH',path); ok=False
sys.exit(0 if ok else 1)
