import sys,json,os,shutil
sys.path.insert(0,'/workspace')
from getblob import extract
mt={e['path']:e['sha'] for e in json.load(open('inp/main/maintree.json'))['tree'] if e['type']=='blob'}
ht={e['path']:e['sha'] for e in json.load(open('inp/C1/headtree.json'))['tree'] if e['type']=='blob'}
A='/workspace/agent-tools/'
jobs=[('3f90f909-4819-4b96-baf5-9e6e67d872e2','main','audit/receipts.log','inp/main/receipts.log'),
('86208c61-f063-42b9-bd75-98d7b7b66711','main','audit/phase1/PLAN.md',None),
('3324a18e-9a92-4174-a4bc-e37119d528d4','main','audit/phase1/PLAN_V2_TRACK.md',None),
('b7893382-4b6a-44c5-afcc-b410b81aa589','main','audit/phase1/U0_GATE_RULINGS_8.md',None),
('74ed6210-ca1a-4a4d-8454-bf5db3bece78','main','audit/phase2/c1/C1_LAUNCH_PROMPT.md',None),
('9938a776-d54b-4790-acf3-637ab27da48b','main','audit/phase2/c1/SHA256SUMS',None),
('41001c89-d46a-4eb3-83ea-6bb278f30746','main','audit/phase2/c1/build_c1_prompt.py',None),
('4578a98e-0c05-42d6-b9b7-3a687a35a323','main','spec/briefs/C1.md',None),
('10a9ec53-d6c6-402b-b22b-408465c7d3ea','head','mvp/meta-ai-v0/impl/swipe-ui/src/app.js',None),
('31580490-af56-42f5-ba1e-4badf7f9c5db','head','mvp/meta-ai-v0/impl/swipe-ui/index.html',None)]
for f,which,path,dst in jobs:
    want=(mt if which=='main' else ht)[path]
    x=extract(A+f+'.txt',want)
    if x is None: print('FAIL',path); continue
    dst=dst or (('inp/main/files/' if which=='main' else 'inp/C1/head/')+path)
    os.makedirs(os.path.dirname(dst),exist_ok=True); open(dst,'wb').write(x); print('ok',want[:8],path)
