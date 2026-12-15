import json,os,sys,hashlib
def bs(b): return hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()
T=json.load(open('trees.json')); which,out=sys.argv[1],sys.argv[2]
n=om=0; omitted=[]
for p,(s,m) in sorted(T[which].items()):
    src=next((d+'/'+s for d in ('conn','blobs') if os.path.exists(d+'/'+s)),None)
    if not src: omitted.append(p); continue
    b=open(src,'rb').read(); assert bs(b)==s,p
    fp=os.path.join(out,p); os.makedirs(os.path.dirname(fp),exist_ok=True)
    open(fp,'wb').write(b); os.chmod(fp,0o755 if m=='100755' else 0o644); n+=1
print(which,'written+verified',n,'of',len(T[which]),'omitted',len(omitted))
for p in omitted: print('  omit',p)
