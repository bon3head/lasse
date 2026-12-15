import os,hashlib,json,sys
def gh(p):
    b=open(p,'rb').read(); return hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
skip={'paper-swipe','a2-review','agent-tools','handoff-gen'}
idx={}
for d in sorted(os.listdir('/workspace')):
    if d in skip: continue
    root=os.path.join('/workspace',d)
    if not os.path.isdir(root): continue
    for dp,dn,fn in os.walk(root):
        dn[:]=[x for x in dn if x not in ('.git','node_modules','.venv','venv','__pycache__','.pytest_cache')]
        for f in fn:
            p=os.path.join(dp,f)
            try:
                if os.path.isfile(p) and os.path.getsize(p)<20_000_000: idx.setdefault(gh(p),p)
            except Exception: pass
json.dump(idx,open('blobidx.json','w'))
print(len(idx))
