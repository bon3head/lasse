import sys,json,hashlib,os
# usage: place.py ROOT TREEJSON  tool_file=path ...
root,treef=sys.argv[1],sys.argv[2]
T={e['path']:e['sha'] for e in json.load(open(treef))['tree'] if e['type']=='blob'}
for arg in sys.argv[3:]:
    src,p=arg.split('=',1)
    b=open(src,'rb').read()
    if b.startswith(b'<cursor_untrusted'):
        i=b.index(b'>\n\n')+3; j=b.rindex(b'\n\n</cursor_untrusted'); b=b[i:j]
    cands=[b, b+b'\n', b.rstrip(b'\n')+b'\n']
    ok=None
    for c in cands:
        if hashlib.sha1(b'blob %d\0'%len(c)+c).hexdigest()==T.get(p): ok=c;break
    dst=os.path.join(root,p); os.makedirs(os.path.dirname(dst),exist_ok=True)
    open(dst,'wb').write(ok if ok is not None else b)
    print('OK ' if ok is not None else 'BAD', p, hashlib.sha256(ok if ok is not None else b).hexdigest()[:8])
