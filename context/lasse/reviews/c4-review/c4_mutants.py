# Acceptance toy mutants for C4: null spdx shown ALLOWED, or code actions on block, must FAIL the C4 tests.
import os, shutil, subprocess, sys
SRC, W = '/workspace/c4-review/head', '/workspace/c4-review/c4mut'
VENV = '/workspace/c4-review/venv/bin'
F = 'mvp/meta-ai-v0/impl/backend/api_detail.py'
M = {
 'null_badge_ALLOWED': ('LicenseState.BLOCK: "UNKNOWN"', 'LicenseState.BLOCK: "ALLOWED"'),
 'actions_on_block': ('"code_actions": list(summary["code_actions"]),', '"code_actions": list(summary["code_actions"]) or ["copy_clone_url"],'),
}
for name, (a, b) in M.items():
    d = os.path.join(W, name); shutil.rmtree(d, ignore_errors=True); shutil.copytree(SRC, d)
    p = os.path.join(d, F); s = open(p).read(); assert s.count(a) == 1; open(p, 'w').write(s.replace(a, b))
    env = dict(os.environ, PATH=VENV + ':' + os.environ['PATH'], PYTHONDONTWRITEBYTECODE='1')
    mv = os.path.join(d, 'mvp/meta-ai-v0')
    py = subprocess.run([VENV + '/python', '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'impl/backend/tests/test_api_detail.py'], cwd=mv, env=env, capture_output=True, text=True)
    js = subprocess.run(['node', '--test', 'tests/v2/c4_detail.test.mjs'], cwd=mv + '/impl/swipe-ui', env=env, capture_output=True, text=True)
    jl = [l for l in js.stdout.splitlines() if l.startswith(('# pass', '# fail'))]
    print(name, '| pytest exit', py.returncode, py.stdout.strip().splitlines()[-1], '| node exit', js.returncode, jl)
