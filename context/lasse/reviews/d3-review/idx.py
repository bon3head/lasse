import os,hashlib,json,sys
T=json.load(open('trees.json'))
need={}
for which in ('H','B'):
    for p,(s,m) in T[which].items(): need.setdefault(s,p)
have={}
roots=['/workspace/c5-review/head','/workspace/c3-review/head','/workspace/c2-review','/workspace/c1-review/head','/workspace/d2-review','/workspace/d1-review','/workspace/c4-review','/workspace/c5-review/blobs','/workspace/c3-review/blobs','/workspace/blobs','/workspace/handoff-gen-v4/tests/fixtures/inputs-d3-2c42caee','/workspace/handoff-gen-v4/tests/fixtures/inputs-c5-4d7b680f','/workspace/d3']
for r in roots:
    for dp,dn,fn in os.walk(r):
        for f in fn:
            fp=os.path.join(dp,f)
            try: b=open(fp,'rb').read()
            except: continue
            s=hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()
            if s in need and s not in have: have[s]=fp
os.makedirs('blobs',exist_ok=True)
import shutil
for s,fp in have.items(): shutil.copy(fp,'blobs/'+s)
miss={s:p for s,p in need.items() if s not in have}
print('need',len(need),'have',len(have),'missing',len(miss))
json.dump(miss,open('missing.json','w'),indent=0)
for s,p in sorted(miss.items(),key=lambda x:x[1]): print(s[:8],p)
