import json, hashlib, os, sys, numpy as np, subprocess
B='../../audit/data/B1'
pool=json.load(open(B+'/pool.json')); idx=json.load(open(B+'/index.json'))
pids=sorted(c['arxiv_id'] for c in pool['cards'])
print('cards',len(pool['cards']),'unique',len(set(pids)),'ids==sorted pool ids',idx['ids']==pids, 'ids sorted',idx['ids']==sorted(idx['ids']))
b=open(B+'/vectors.f32','rb').read(); a=np.frombuffer(b,'<f4').reshape(-1,768)
print('row hashes match',[hashlib.sha256(r.tobytes()).hexdigest() for r in a]==idx['row_sha256'])
print('active_adapters',idx['active_adapters'])
print('index keys',sorted(idx))
r=subprocess.run([sys.executable,'-c',"import sys;from impl.recommender.embeddings import Embeddings;e=Embeddings.load('%s');v=e.vector(e.ids[0] if hasattr(e,'ids') else '%s');print('serve ok',v.shape,v.dtype,'torch' in sys.modules)"%(B,idx['ids'][0])],env={**os.environ,'CUDA_VISIBLE_DEVICES':'','PYTHONPATH':'.'},capture_output=True,text=True)
print(r.stdout.strip(), r.stderr.strip()[-300:])
