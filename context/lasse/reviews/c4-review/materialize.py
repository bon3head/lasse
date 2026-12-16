import json,os,shutil,sys,hashlib
tree,dest=sys.argv[1],sys.argv[2]
f=json.load(open('found.json'))
t=json.load(open(tree))
miss=[]
for e in t['tree']:
  if e['type']!='blob': continue
  src=f.get(e['sha']) or ('blobs/'+e['sha'] if os.path.exists('blobs/'+e['sha']) else None)
  p=os.path.join(dest,e['path'])
  os.makedirs(os.path.dirname(p),exist_ok=True)
  if not src: miss.append(e['path']); continue
  b=open(src,'rb').read()
  assert hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()==e['sha'],e['path']
  open(p,'wb').write(b)
  if e['mode']=='100755': os.chmod(p,0o755)
print('missing',len(miss)); [print(' ',m) for m in miss]
