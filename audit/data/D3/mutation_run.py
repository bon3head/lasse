"""D3 toys and mutants. Each mutant is applied to a scratch copy under a temp dir and never committed.

Usage (from the repo root): python3 audit/data/D3/mutation_run.py > audit/data/D3/mutation_output.txt
A mutant must FAIL its test command; the unmutated head must PASS the same command.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
UI = "mvp/meta-ai-v0/impl/swipe-ui"
APP = UI + "/src/app.js"
INDEX = UI + "/src/handoff/index.js"
API = "mvp/meta-ai-v0/impl/backend/api_handoff.py"

NODE_C1 = ("node --test tests/v2/c1_router.test.mjs", UI)
NODE_D3 = ('node --test "tests/v2/d3_handoff.test.mjs"', UI)
PY = ("python3 -m pytest impl/backend/tests/test_api_handoff.py -q", "mvp/meta-ai-v0")

MUTANTS = [
    ("M1 retry does not re-fetch (app.js:209 render({ force: true }) -> undefined)", APP,
     "if (target && target.dataset.routerAction === 'retry') render({ force: true });",
     "if (target && target.dataset.routerAction === 'retry') undefined;", NODE_C1),
    ("M2 truncated copy (writeText(text) -> writeText(text.slice(0, -1)))", INDEX,
     "await globalThis.navigator.clipboard.writeText(text);",
     "await globalThis.navigator.clipboard.writeText(text.slice(0, -1));", NODE_D3),
    ("M3 .json download embeds package_sha256 (serves the stored doc as is)", API,
     'body = canonical_json({k: v for k, v in package.items() if k != "package_sha256"})',
     "body = canonical_json(package)", PY),
    ("M4 package cache removed (every POST refetches)", API,
     "    if cached is not None:\n        return 200, cached\n", "", PY),
    ("M5 flag gate removed from POST /package", API,
     "def post_package(req: Dict[str, Any]) -> Response:\n    if not enabled(FLAG):\n        return _off()\n",
     "def post_package(req: Dict[str, Any]) -> Response:\n", PY),
    (".md download truncated by one byte", API,
     'return 200, payload["text"].encode("utf-8")', 'return 200, payload["text"].encode("utf-8")[:-1]', PY),
]


def run(cmd, cwd, env):
    p = subprocess.run(cmd, shell=True, cwd=cwd, env=env, capture_output=True, text=True)
    lines = [l for l in (p.stdout + p.stderr).splitlines() if l.strip()]
    keep = [l for l in lines if l.startswith(("# tests", "# pass", "# fail", "not ok", "FAILED", "=", "ok ")) or " passed" in l or " failed" in l]
    return p.returncode, keep[-12:]


def main():
    env = dict(os.environ, LASSE_HOME=tempfile.mkdtemp(prefix="d3-home-"), PYTHONPATH="")
    print("# D3 toys and mutants; mutants run on scratch copies, never committed")
    for label, rel, old, new, (cmd, sub) in MUTANTS:
        scratch = Path(tempfile.mkdtemp(prefix="d3-mut-"))
        shutil.copytree(REPO / "mvp", scratch / "mvp", ignore=shutil.ignore_patterns("node_modules", "__pycache__", ".pytest_cache"))
        shutil.copytree(REPO / "spec", scratch / "spec")
        shutil.copytree(REPO / "audit/data/D3", scratch / "audit/data/D3", ignore=shutil.ignore_patterns("screens", "__pycache__"))
        target = scratch / rel
        text = target.read_text()
        if old not in text:
            print("\n## {}\nNOT APPLIED: pattern missing".format(label))
            sys.exit(1)
        target.write_text(text.replace(old, new, 1))
        for name, root in (("mutant", scratch), ("head", REPO)):
            code, tail = run(cmd, root / sub, env)
            print("\n## {} | {} | {}\n$ (cd {} && {})\nexit {} -> {}".format(label, name, "FAIL" if code else "PASS", sub, cmd, code, "FAIL" if code else "PASS"))
            print("\n".join(tail))
        shutil.rmtree(scratch)


if __name__ == "__main__":
    main()
