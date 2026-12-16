import shutil, subprocess, sys, tempfile, os
# (tree, file, old, new, tests)
M=[
("a2a","impl/poller/ingest_v2.py","def _skip(","def _skip(","impl/poller/tests/test_a2a_ingest.py","M0 baseline a2a (no-op)"),
("a2b","impl/poller/links.py","def build_repo(","def build_repo(","impl/poller/tests/test_a2b_links.py","M0 baseline a2b (no-op)"),
("a2a","impl/poller/rate_limits.py","                self.sleeper(wait)\n                now = self.clock()\n        self._last_at = now\n        self.requests","                pass\n        self._last_at = now\n        self.requests","impl/poller/tests/test_a2a_ingest.py","M1 RequestBudget sleep removed"),
("a2a","impl/poller/rate_limits.py","if self.requests >= self.cap:","if self.requests > self.cap:","impl/poller/tests/test_a2a_ingest.py","M2 RequestBudget >= -> >"),
("a2a","impl/poller/ingest_v2.py",'record["version"] <= current["version"]','record["version"] < current["version"]',"impl/poller/tests/test_a2a_ingest.py","M3 dedup: same version re-stored"),
("a2a","impl/poller/ingest_v2.py","    if current is None:\n        store.put(\"paper\", record)\n        return \"new\"\n    provisional","    if True:\n        store.put(\"paper\", record)\n        return \"new\"\n    provisional","impl/poller/tests/test_a2a_ingest.py","M4 dedup: always new"),
("a2a","impl/poller/ingest_v2.py","cap = min(cap, hf_papers.HF_MAX_REQUESTS_PER_RUN)","cap = cap","impl/poller/tests/test_a2a_ingest.py","M5 HF clamp removed"),
("a2a","impl/poller/poller.py","                self.budget.acquire()","                pass","impl/poller/tests/test_a2a_ingest.py","M6 poller budget.acquire removed"),
("a2b","impl/poller/links.py",'"license_state": result.state.value,','"license_state": "allow" if spdx is None else result.state.value,',"impl/poller/tests/test_a2b_links.py","M7 null license -> allow"),
("a2b","impl/poller/links.py","openalex_limiter = RateLimiter(60.0 / OPENALEX_MIN_INTERVAL_S","openalex_limiter = RateLimiter(60000.0","impl/poller/tests/test_a2b_links.py","M8 OpenAlex interval ~0 (run path)"),
("a2b","impl/poller/openalex.py","limiter = RateLimiter(60.0 / OPENALEX_MIN_INTERVAL_S","limiter = RateLimiter(60000.0","impl/poller/tests/test_a2b_links.py","M9 OpenAlex interval ~0 (helper)"),
("a2b","impl/poller/openalex.py","return list(current) if current else list(fetched)","return list(fetched) or list(current)","impl/poller/tests/test_a2b_links.py","M10 authors always overwritten"),
("a2b","impl/poller/openalex.py","if self.used >= self.cap:","if self.used > self.cap:","impl/poller/tests/test_a2b_links.py","M11 openalex RequestBudget >= -> >"),
("a2b","impl/poller/openalex.py","        self.budget.acquire()\n        if self.wait","        if self.wait","impl/poller/tests/test_a2b_links.py","M12 BudgetedFetcher acquire removed"),
("a2b","impl/poller/links.py","    github_cap = min(github_cap, quota // 2)","    pass","impl/poller/tests/test_a2b_links.py","M13 github half-quota clamp removed"),
("a2b","impl/poller/links.py","hf_limiter = RateLimiter(60.0 / HF_MIN_INTERVAL_S","hf_limiter = RateLimiter(60000.0","impl/poller/tests/test_a2b_links.py","M14 HF interval ~0"),
]
for tree,f,old,new,tests,name in M:
    d=tempfile.mkdtemp(); root=os.path.join(d,"m")
    shutil.copytree(f"/workspace/a2-review/{tree}",d+"/t"); root=d+"/t/mvp/meta-ai-v0"
    p=os.path.join(root,f); s=open(p).read()
    assert s.count(old)==1,(name,s.count(old))
    open(p,"w").write(s.replace(old,new))
    r=subprocess.run(["unshare","-rn","/workspace/a1-review/venv/bin/python","-m","pytest","-p","no:cacheprovider","-q",tests],cwd=root,capture_output=True,text=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",LASSE_HOME=d,HOME=d))
    last=r.stdout.strip().splitlines()[-1]
    print(f"{name}\t{'KILLED' if r.returncode else 'SURVIVED'}\t{last}",flush=True)
    shutil.rmtree(d)
