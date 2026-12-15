import json,urllib.request,time
c=json.load(open('audit/data/U7r3/pool.json'))['cards']
out={}
for x in c:
    i=x['arxiv_id']
    try:
        r=json.load(urllib.request.urlopen(f'https://huggingface.co/api/papers/{i}',timeout=20))
        out[i]={'gh':r.get('githubRepo'),'proj':r.get('projectPage'),'stars':r.get('githubStars')}
    except Exception as e:
        out[i]={'err':str(e)}
    time.sleep(0.2)
json.dump(out,open('/workspace/d1arb/hf.json','w'),indent=1)
print('with gh',sum(1 for v in out.values() if v.get('gh')),'errs',sum(1 for v in out.values() if 'err' in v))
