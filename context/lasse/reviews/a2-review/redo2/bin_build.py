import json,os,shutil,hashlib,subprocess,sys
idx=json.load(open('/workspace/a2-review/redo2/blobidx2.json'))
gh=lambda b:hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()
tf,label=sys.argv[1],sys.argv[2]
for e in os.listdir('.'):
    if e!='.git': shutil.rmtree(e) if os.path.isdir(e) else os.remove(e)
t=json.load(open(tf)); t=t['tree'] if isinstance(t,dict) else t
miss=[]
for e in t:
    if e['type']!='blob': continue
    if e['sha'] not in idx: miss.append(e['path']); continue
    b=open(idx[e['sha']],'rb').read(); assert gh(b)==e['sha']
    os.makedirs(os.path.dirname(e['path']) or '.',exist_ok=True); open(e['path'],'wb').write(b)
    if e['mode']=='100755': os.chmod(e['path'],0o755)
subprocess.run(['git','add','-A'],check=True); subprocess.run(['git','commit','-qm',label,'--allow-empty'],check=True)
print(label,'missing',miss)
