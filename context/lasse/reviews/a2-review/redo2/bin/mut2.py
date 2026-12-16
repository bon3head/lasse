import shutil, subprocess, sys, tempfile, os
# (tree, file, old, new, tests)
M=[('redo2/head', 'impl/poller/links.py', '    openalex_cap = min(openalex_cap, OPENALEX_MAX_REQUESTS)\n', '    openalex_cap = min(openalex_cap, OPENALEX_MAX_REQUESTS)\n', 'impl/poller/tests/test_a2b_links.py::test_caps_above_the_spec_ceilings_are_clamped', 'M0_noop_newtest'), ('redo2/head', 'impl/poller/links.py', '    openalex_cap = min(openalex_cap, OPENALEX_MAX_REQUESTS)\n', '    openalex_cap = min(openalex_cap, OPENALEX_MAX_REQUESTS)\n', 'impl/poller/tests/test_a2b_links.py', 'M0_noop_file'), ('redo2/head', 'impl/poller/links.py', '    openalex_cap = min(openalex_cap, OPENALEX_MAX_REQUESTS)\n', '', 'impl/poller/tests/test_a2b_links.py::test_caps_above_the_spec_ceilings_are_clamped', 'M1_no_openalex_clamp'), ('redo2/head', 'impl/poller/links.py', '    hf_cap = min(hf_cap, HF_MAX_REQUESTS)\n', '', 'impl/poller/tests/test_a2b_links.py::test_caps_above_the_spec_ceilings_are_clamped', 'M2_no_hf_clamp'), ('redo2/head', 'impl/poller/links.py', '    s2_cap = min(s2_cap, S2_MAX_REQUESTS)\n', '', 'impl/poller/tests/test_a2b_links.py::test_caps_above_the_spec_ceilings_are_clamped', 'M3_no_s2_clamp'), ('redo2/head', 'impl/poller/links.py', '    openalex_cap = min(openalex_cap, OPENALEX_MAX_REQUESTS)\n    hf_cap = min(hf_cap, HF_MAX_REQUESTS)\n    s2_cap = min(s2_cap, S2_MAX_REQUESTS)\n', '', 'impl/poller/tests/test_a2b_links.py::test_caps_above_the_spec_ceilings_are_clamped', 'M4_no_clamps'), ('redo2/head', 'impl/poller/links.py', '    openalex_cap = min(openalex_cap, OPENALEX_MAX_REQUESTS)\n', '', 'impl/poller/tests/test_a2b_links.py', 'M1f_no_openalex_clamp_file'), ('redo2/head', 'impl/poller/links.py', '    hf_cap = min(hf_cap, HF_MAX_REQUESTS)\n', '', 'impl/poller/tests/test_a2b_links.py', 'M2f_no_hf_clamp_file'), ('redo2/head', 'impl/poller/links.py', '    s2_cap = min(s2_cap, S2_MAX_REQUESTS)\n', '', 'impl/poller/tests/test_a2b_links.py', 'M3f_no_s2_clamp_file')]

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
