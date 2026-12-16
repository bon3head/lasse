import os,hashlib,json,shutil
t=json.load(open('inp/C1/headtree.json'))
need={e['sha'] for e in t['tree'] if e['type']=='blob'}
have=set(os.listdir('blobs'))
need-=have
skip={'node_modules','venv','.venv','.git','__pycache__','paper-swipe','b2-seal','agent-tools'}
for dp,dn,fn in os.walk('/workspace'):
    dn[:]=[d for d in dn if d not in skip and not d.startswith('verdict-') and not d.startswith('agent-tools')]
    if dp.startswith('/workspace/c1-review'): dn[:]=[]; continue
    for f in fn:
        p=os.path.join(dp,f)
        try:
            if os.path.islink(p) or os.path.getsize(p)>30_000_000: continue
            b=open(p,'rb').read()
        except Exception: continue
        s=hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
        if s in need: shutil.copyfile(p,'blobs/'+s); need.discard(s)
json.dump(sorted(need),open('missing.json','w'))
print('still missing',len(need))
