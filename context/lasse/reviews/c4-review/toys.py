# Run RULINGS_6 item 3 toys (P1,P2,F1-F3) against copies of the head tree.
import shutil, subprocess, sys, os, pathlib
SRC = pathlib.Path("/workspace/c4-review/head/mvp/meta-ai-v0")
WORK = pathlib.Path("/workspace/c4-review/toys")
T = "impl/backend/tests/test_api_v2.py"
ORIG_LOAD = "    return loaded, routes\n"
ORIG_HEALTH = 'return 200, {"ok": True, "modules": _req["loaded_modules"]}'
def mk(name, edit):
    d = WORK / name
    if d.exists(): shutil.rmtree(d)
    shutil.copytree(SRC, d)
    edit(d)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", "-rA", T], cwd=d, capture_output=True, text=True, env=env)
    lines = [l for l in r.stdout.splitlines() if l.startswith(("PASSED", "FAILED", "ERROR"))]
    print(name, "exit", r.returncode); [print("  ", l) for l in lines]
def sub(path, a, b):
    def f(d):
        p = d / path; s = p.read_text(); assert s.count(a) == 1, (path, a); p.write_text(s.replace(a, b))
    return f
def rm_detail(d): (d / "impl/backend/api_detail.py").unlink()
A = "impl/backend/api_v2.py"
mk("P1_no_api_modules", rm_detail)
mk("P2_with_c4", lambda d: None)
mk("F1_load_returns_MODULES", sub(A, ORIG_LOAD, "    return list(MODULES), routes\n"))
mk("F2_load_returns_empty", sub(A, ORIG_LOAD, "    return [], routes\n"))
mk("F3_health_empty", sub(A, ORIG_HEALTH, 'return 200, {"ok": True, "modules": []}'))
