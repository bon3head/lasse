import os,hashlib,json,sys
need=set(json.load(open(sys.argv[1])))
found={}
roots=['/workspace']
for r in roots:
  for dp,dn,fn in os.walk(r):
    dn[:]=[d for d in dn if not (d.startswith('verdict-') or d=='paper-swipe' or d in('node_modules','venv','.git','__pycache__','agent-tools','agent-tools-old','agent-tools-old2','agent-tools-old3') or dp.startswith('/workspace/c4-review/repo'))]
    for f in fn:
      p=os.path.join(dp,f)
      try:
        if os.path.islink(p) or os.path.getsize(p)>50_000_000: continue
        b=open(p,'rb').read()
      except Exception: continue
      s=hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()
      if s in need and s not in found: found[s]=p
json.dump(found,open(sys.argv[2],'w'))
print(len(need),len(found))
