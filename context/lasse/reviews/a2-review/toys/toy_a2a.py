import hashlib, json, re, sys, tempfile, os
from pathlib import Path
from impl.backend.store import Store
from impl.poller import ingest_v2, hf_papers
FX = Path("impl/poller/fixtures")
ATOM = (FX/"sample_atom.xml").read_text()
EMPTY = b'<?xml version="1.0" encoding="UTF-8"?><feed xmlns="http://www.w3.org/2005/Atom"></feed>'
HF = (FX/"hf_daily_papers.json").read_bytes()
class Clock:
    def __init__(s): s.t=1000.0
    def __call__(s): return s.t
    def sleep(s,x): s.t+=x
def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
res={}
def run_ax(cap, pages, page_size=100):
    c=Clock(); calls=[]
    def f(url):
        calls.append(c()); i=len(calls)-1
        return pages(i)
    d=tempfile.mkdtemp(); st=Store(os.path.join(d,"db"))
    line=ingest_v2.run_arxiv(st,"r",cap,Path(d)/"log",f,c,c.sleep,page_size=page_size)
    return st,line,calls
# dedup toy: same entry twice on one page
first=re.search(r"<entry>.*?</entry>",ATOM,re.S).group(0)
dup_atom=ATOM.replace(first,first+first,1).encode()
nentries=len(re.findall(r"<entry>",ATOM))
st,line,calls=run_ax(10,lambda i: dup_atom if i==0 else EMPTY)
papers=st.list("paper")
res["dedup"]=dict(entries_in_feed=nentries+1,stored=len(papers),new=line["papers_new"],dup=line["papers_dup"])
# integrity
bad=[]
for p in papers:
    q={k:v for k,v in p.items() if k not in("ingest_sha256","embedding_ref")}
    if hashlib.sha256(canon(q)).hexdigest()!=p["ingest_sha256"]: bad.append(p["id"])
res["integrity_mismatch"]=bad
# budget toy: always non-empty pages
for N in (1,2,5):
    st,line,calls=run_ax(N,lambda i: ATOM.encode())
    gaps=[b-a for a,b in zip(calls,calls[1:])]
    res[f"budget_arxiv_N{N}"]=dict(calls=len(calls),stopped=line["stopped_by_budget"],requests=line["requests"],min_gap=min(gaps) if gaps else None)
# HF clamp and spacing
for N in (3,100,150):
    c=Clock(); calls=[]
    def f(url): calls.append(c()); return HF
    d=tempfile.mkdtemp(); st=Store(os.path.join(d,"db"))
    line=ingest_v2.run_hf(st,"r",N,Path(d)/"log",f,c,c.sleep)
    gaps=[b-a for a,b in zip(calls,calls[1:])]
    res[f"hf_N{N}"]=dict(calls=len(calls),cap=line["request_cap"],stopped=line["stopped_by_budget"],min_gap=min(gaps) if gaps else None,keys=sorted(line))
print(json.dumps(res,indent=1))
