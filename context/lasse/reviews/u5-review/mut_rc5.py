import subprocess, pathlib, sys
root = pathlib.Path('/workspace/u5-review/run/mvp/meta-ai-v0')
py = '/workspace/u5-review/venv/bin/python'
R='impl/recommender/recommender.py'; L='impl/license_gate/license_gate.py'
M = [
 ('RC1',R,'"save": 2.0,','"save": 0.05,'),
 ('RC2',R,'"dislike": -1.0,','"dislike": 1.0,'),
 ('RC3',R,'alpha: float = 0.7,','alpha: float = 0.0,'),
 ('RC4',R,'return np.asarray(sims).ravel()','return -np.asarray(sims).ravel()'),
 ('RC5',R,'            self.history.append((paper_id, signal, weight))\n            return\n','            self.history.append((paper_id, signal, weight))\n'),
 ('RC6',R,'self.alpha * self._minmax(cosine_scores) + (1 - self.alpha) * self._minmax(svm_scores)','(1 - self.alpha) * self._minmax(cosine_scores) + self.alpha * self._minmax(svm_scores)'),
 ('LG1',L,'    if spdx in _ALLOW_SPDX or key in _ALLOW_SPDX:\n','    if False:\n'),
 ('LG2',L,'    if spdx in _FLAG_SPDX or key in _FLAG_SPDX:\n','    if False:\n'),
 ('LG3',L,'    return LicenseState.BLOCK\n','    return LicenseState.ALLOW\n'),
 ('LG4',L,'    LicenseState.FLAG: (),\n','    LicenseState.FLAG: tuple(CODE_ACTIONS),\n'),
 ('LG5',L,'    LicenseState.BLOCK: (),\n','    LicenseState.BLOCK: tuple(CODE_ACTIONS),\n'),
]
tests = {R:['impl/recommender/tests','impl/backend/tests/test_snapshot.py'], L:['impl/license_gate','impl/backend/tests/test_license_gate_filter.py']}
k=0
for mid,f,a,b in [m for m in M if m[0]=='RC5']:
    p=root/f; orig=p.read_text()
    n=orig.count(a)
    if n!=1: print(mid,'PATTERN COUNT',n); continue
    p.write_text(orig.replace(a,b))
    try:
        r=subprocess.run([py,'-m','pytest','-q','-x','-p','no:cacheprovider',*tests[f]],cwd=root,capture_output=True,text=True,timeout=600)
    finally:
        p.write_text(orig)
    st='KILLED' if r.returncode!=0 else 'SURVIVED'; k+=st=='KILLED'
    print(mid,st,r.stdout.strip().splitlines()[-1][:100])
print('killed',k,'of',len(M))
