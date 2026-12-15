import os,hashlib,json,sys
def gh(p):
    b=open(p,'rb').read(); return hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
idx={}
for root in ['/workspace/u5-review','/workspace/v2-a1']+[os.path.join('/workspace',d) for d in os.listdir('/workspace') if d not in ('paper-swipe','a1-review','agent-tools','u5-review','v2-a1')]:
    for dp,dn,fn in os.walk(root):
        dn[:]=[d for d in dn if d not in ('.git','node_modules','.venv','venv','__pycache__')]
        for f in fn:
            p=os.path.join(dp,f)
            try:
                if os.path.getsize(p)<3_000_000: idx.setdefault(gh(p),p)
            except Exception: pass
h=[t for t in json.load(open('tree_head.json'))['tree'] if t['type']=='blob']
want=[t for t in h if t['path'].startswith(('mvp/','spec/','audit/data/A1/','audit/phase1/','audit/MSG','ROLES','README','.gitignore'))]
have=[t for t in want if t['sha'] in idx]; miss=[t for t in want if t['sha'] not in idx]
json.dump({t['path']:idx[t['sha']] for t in have},open('have.json','w'),indent=0)
print(len(want),len(have)); print('\n'.join(t['path'] for t in miss))
