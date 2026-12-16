#!/bin/bash
# usage: runtests.sh <checkout-root>
R=$(readlink -f $1)
export PATH=/workspace/c1-review/node22/bin:${VENV:-/workspace/c1-review/venv}/bin:/usr/bin:/bin LANG=C.UTF-8
export PYTHONDONTWRITEBYTECODE=1; unset LASSE_FLAGS LASSE_QA LASSE_HOME
export HOME=$(mktemp -d /tmp/d3home.XXXX)
echo "ROOT=$R HOME=$HOME"; node -v; python3 -V; python3 -c 'import numpy,scipy,sklearn;print("numpy",numpy.__version__,"scipy",scipy.__version__,"sklearn",sklearn.__version__)'
cd $R/mvp/meta-ai-v0
for t in impl/backend/tests/test_api_handoff.py impl/backend/tests/test_api_v2.py impl/handoff impl/backend; do
  echo "== pytest $t"; [ -e $t ] || { echo MISSING; continue; }
  python3 -m pytest -q -p no:cacheprovider -rs $t 2>&1 | tail -6
done
cd impl/swipe-ui
echo "== node d3"; ls tests/v2/d3_*.test.mjs >/dev/null 2>&1 && node --test "tests/v2/d3_*.test.mjs" 2>&1 | grep -E '^# (tests|pass|fail|skipped)' || echo none
echo "== node v2"; node --test "tests/v2/*.test.mjs" 2>&1 | grep -E '^# (tests|pass|fail|skipped)|^not ok'
echo "== v1"; node tests/run-tests.cjs 2>&1 | tail -1
ls -a $HOME; ls /home/box/.lasse 2>&1 | head -1
