import json, os, tempfile, sys
from pathlib import Path
os.environ["LASSE_FLAGS"]="ingest_v2"; os.environ["LASSE_HOME"]=tempfile.mkdtemp()
sys.path.insert(0,"impl/poller/tests")
import test_a2b_links as T
from impl.poller import links
links.BATCH_SIZE=1   # so S2 makes 1 request per id and its cap is reachable
res={}
fresh=lambda p: T.seeded_store(Path(tempfile.mkdtemp()), p)
def probe(src,kw,N,npap,zero_others=True):
    c=T.FakeClock(); n=T.Net(c); st=fresh(T.many_papers(npap))
    caps=dict(openalex_cap=0,hf_cap=0,s2_cap=0,github_cap=0) if zero_others else {}
    caps[kw]=N
    s=T.run(st,n,c,**caps); L=T.line(s,src)
    return dict(calls=len(n.calls[src]),requests=L["requests"],request_cap=L["request_cap"],stopped=L["stopped_by_budget"])
for src,kw,N,npap in (("openalex","openalex_cap",600,605),("openalex","openalex_cap",500,605),
                      ("hf","hf_cap",150,155),("hf","hf_cap",100,155),
                      ("s2","s2_cap",150,205),("s2","s2_cap",100,205),("s2","s2_cap",10**6,205)):
    res[f"over_{src}_{N}"]=probe(src,kw,N,npap,zero_others=(src!="s2"))
for src,kw in (("openalex","openalex_cap"),("hf","hf_cap"),("s2","s2_cap")):
    for N in (0,1,3,7,99):
        res[f"under_{src}_N{N}"]=probe(src,kw,N,120,zero_others=(src!="s2"))
print(json.dumps(res,indent=0))
