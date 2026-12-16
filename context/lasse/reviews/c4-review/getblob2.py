import sys,hashlib
sys.path.insert(0,'/workspace')
from getblob import extract
bad=0
for line in sys.stdin:
    if not line.strip(): continue
    f,want=line.split()
    x=extract('/workspace/agent-tools/'+f+'.txt',want)
    if x is None: print('FAIL',f,want); bad+=1
    else: open('/workspace/c4-review/blobs/'+want,'wb').write(x); print('ok',want[:8],len(x))
