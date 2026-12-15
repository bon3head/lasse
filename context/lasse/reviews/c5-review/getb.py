import sys,json
sys.path.insert(0,'/workspace'); from getblob import extract
def tree(f):
    t=json.load(open(f)); return {e['path']:e['sha'] for e in t['tree']}
T={'main':tree('raw/maintree_4d7b680f.json'),'head':tree('raw/headtree.json'),'base':tree('raw/basetree.json')}
for line in sys.stdin:
    if not line.strip(): continue
    f,which,path=line.split()
    want=T[which][path]
    x=extract('/workspace/agent-tools/'+f+'.txt',want)
    if x is None: print('FAIL',f,path)
    else: open('blobs/'+want,'wb').write(x); print('ok',which,want[:8],len(x),path)
