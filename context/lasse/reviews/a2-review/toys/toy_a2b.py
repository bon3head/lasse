import json, os, tempfile, sys
from pathlib import Path
os.environ["LASSE_FLAGS"]="ingest_v2"; os.environ["LASSE_HOME"]=tempfile.mkdtemp()
sys.path.insert(0,"impl/poller/tests")
import test_a2b_links as T
from jsonschema import Draft202012Validator
res={}
def fresh(papers=None):
    return T.seeded_store(Path(tempfile.mkdtemp()), papers)
# MIT/null toy + integrity
c=T.FakeClock(); n=T.Net(c); st=fresh(); s=T.run(st,n,c)
from impl.license_gate.license_gate import resolve_license, allowed_code_actions
for k in ("acme/mit-lib","acme/no-license","acme/gpl-lib","acme/noassertion-lib"):
    r=st.get("repo",k); res[k]=dict(spdx=r["spdx"],state=r["license_state"],actions=allowed_code_actions(resolve_license(n.repos[k])))
bad=[]
for kind in ("repo","paper"):
    v=T.validator(kind)
    for d in st.list(kind):
        if list(v.iter_errors(d)): bad.append((kind,d["id"]))
        if kind=="paper" and T.ingest_sha256(d)!=d["ingest_sha256"]: bad.append(("hash",d["id"]))
res["invalid"]=bad; res["summary_invalid"]=s["invalid"]
# spacing on full run
for src in ("openalex","hf","github","s2"):
    t=n.times[src]; g=[b-a for a,b in zip(t,t[1:])]; res["gap_"+src]=(len(t),min(g) if g else None)
# budget N exact
for src,kw in (("openalex","openalex_cap"),("hf","hf_cap")):
    for N in (0,1,3):
        c=T.FakeClock(); n=T.Net(c); st=fresh(T.many_papers(6))
        caps=dict(openalex_cap=0,hf_cap=0,s2_cap=0); caps[kw]=N
        s=T.run(st,n,c,**caps); L=T.line(s,src)
        res[f"budget_{src}_N{N}"]=(len(n.calls[src]),L["requests"],L["stopped_by_budget"])
# cap above assumption ceiling?
for src,kw,N,npap in (("openalex","openalex_cap",600,605),("hf","hf_cap",150,155)):
    c=T.FakeClock(); n=T.Net(c); st=fresh(T.many_papers(npap))
    caps=dict(openalex_cap=0,hf_cap=0,s2_cap=0,github_cap=0); caps[kw]=N
    s=T.run(st,n,c,**caps); L=T.line(s,src)
    res[f"over_{src}_{N}"]=dict(calls=len(n.calls[src]),request_cap=L["request_cap"])
print(json.dumps(res))
