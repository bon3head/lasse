"""Verdict's D3 mutants: builder's 6 (B1-B6) reproduced plus Verdict's own (V*). Scratch copies only."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
HEAD = Path("/workspace/d3-review/head")
UI = "mvp/meta-ai-v0/impl/swipe-ui"; APP = UI+"/src/app.js"; IDX = UI+"/src/handoff/index.js"
MOD = UI+"/src/handoff/model.js"; REN = UI+"/src/handoff/render.js"
API = "mvp/meta-ai-v0/impl/backend/api_handoff.py"
C1 = ("node --test tests/v2/c1_router.test.mjs", UI)
D3 = ('node --test "tests/v2/d3_handoff.test.mjs"', UI)
AL = ('node --test "tests/v2/d3_allowlist.test.mjs"', UI)
D3ALL = ('node --test "tests/v2/d3_*.test.mjs"', UI)
PY = ("python3 -m pytest -q -p no:cacheprovider impl/backend/tests/test_api_handoff.py", "mvp/meta-ai-v0")
PYV2 = ("python3 -m pytest -q -p no:cacheprovider impl/backend/tests/test_api_v2.py", "mvp/meta-ai-v0")
M = [
 ("B1 retry no re-fetch app.js:209", APP, "if (target && target.dataset.routerAction === 'retry') render({ force: true });", "if (target && target.dataset.routerAction === 'retry') undefined;", C1),
 ("B2 truncated copy", IDX, "await globalThis.navigator.clipboard.writeText(text);", "await globalThis.navigator.clipboard.writeText(text.slice(0, -1));", D3),
 ("B3 .json embeds package_sha256", API, 'body = canonical_json({k: v for k, v in package.items() if k != "package_sha256"})', "body = canonical_json(package)", PY),
 ("B4 package cache removed", API, "    if cached is not None:\n        return 200, cached\n", "", PY),
 ("B5 flag gate removed POST /package", API, "def post_package(req: Dict[str, Any]) -> Response:\n    if not enabled(FLAG):\n        return _off()\n", "def post_package(req: Dict[str, Any]) -> Response:\n", PY),
 ("B6 .md truncated 1 byte", API, 'return 200, payload["text"].encode("utf-8")', 'return 200, payload["text"].encode("utf-8")[:-1]', PY),
 ("V1 flag gate removed GET .md", API, "def get_download_md(req: Dict[str, Any]) -> Response:\n    if not enabled(FLAG):\n        return _off()\n", "def get_download_md(req: Dict[str, Any]) -> Response:\n", PY),
 ("V2 flag gate removed POST /render", API, "def post_render(req: Dict[str, Any]) -> Response:\n    if not enabled(FLAG):\n        return _off()\n", "def post_render(req: Dict[str, Any]) -> Response:\n", PY),
 ("V3 flag gate removed GET .json", API, "def get_download_json(req: Dict[str, Any]) -> Response:\n    if not enabled(FLAG):\n        return _off()\n", "def get_download_json(req: Dict[str, Any]) -> Response:\n", PY),
 ("V4 cache ignores version", API, 'if info["id"] == paper["id"] and info["version"] == paper["version"]:', 'if info["id"] == paper["id"]:', PY),
 ("V5 repo_path isdir check removed", API, "    if not os.path.isdir(value):\n", "    if False:\n", PY),
 ("V6 repo_path exists check removed", API, "    if not os.path.exists(value):\n", "    if False:\n", PY),
 ("V7 agent check accepts anything", API, "if not isinstance(value, str) or value not in AGENTS:", "if False:", PY),
 ("V8 failed build cached (store fallback)", API, "        return _error(500, \"could not build the package: {}\".format(exc))", "        return 200, {}", PY),
 ("V9 .json filename prefix", MOD, "return `lasse_package_${packageSha256}.json`;", "return `lasse_pkg_${packageSha256}.json`;", D3),
 ("V10 .md filename sha7", MOD, "return `lasse_prompt_${packageSha256.slice(0, 8)}_${agent}.md`;", "return `lasse_prompt_${packageSha256.slice(0, 7)}_${agent}.md`;", D3),
 ("V11 cursor cap <= to <", MOD, "url.length <= CURSOR_LINK_MAX ?", "url.length < CURSOR_LINK_MAX ?", D3),
 ("V12 cursor cap 8000 -> 16000", MOD, "export const CURSOR_LINK_MAX = 8000;", "export const CURSOR_LINK_MAX = 16000;", D3),
 ("V13 codex form changed", MOD, "text: `codex exec \"$(cat ${file})\"`", "text: `codex \"$(cat ${file})\"`", D3ALL),
 ("V14 default agent no fallback", MOD, "return isAgent(value) ? value : DEFAULT_AGENT;", "return value ?? DEFAULT_AGENT;", D3),
 ("V15 manual pick overwritten", IDX, "if (!picked) view.agent = agent;", "view.agent = agent;", D3),
 ("V16 flag off ignored (always on)", IDX, "if (!ctx.flags || ctx.flags.handoff !== true) {", "if (false) {", D3),
 ("V17 text_sha256 check removed", IDX, "if (digest !== null && digest !== rendered.text_sha256) throw", "if (false) throw", D3),
 ("V18 download hash check removed", IDX, "if (digest !== null && digest !== expected) throw", "if (false) throw", D3),
 ("V19 outcome placeholder never shown", IDX, "view.outcomeNote = 'Outcome tracking is not available yet.';", "view.outcomeNote = null;", D3),
 ("V20 Mark outcome shown before export", REN, "const outcome = view.exported\n", "const outcome = true\n", D3),
 ("V21 clipboard error hides downloads", IDX, "You can still download the files.` };", "` }; view.step = 'preview';", D3),
 ("V22 planted vscode:// link in model.js", MOD, "export const DEFAULT_AGENT = 'generic';", "export const DEFAULT_AGENT = 'generic';\nexport const X = 'vscode://file/x';", AL),
 ("V23 planted aider CLI in render.js", REN, "const back = ", "const AID = 'aider --message hi';\nconst back = ", AL),
 ("V24 planted ollama run (unlisted CLI name)", REN, "const back = ", "const OLL = 'ollama run llama3';\nconst back = ", AL),
 ("V25 planted claude-code -p (hyphenated)", REN, "const back = ", "const CC = 'npx claude-code -p hi';\nconst back = ", AL),
 ("V26 md download drops repo_path", IDX, "${view.renderedRepoPath ? `&repo_path=${encodeURIComponent(view.renderedRepoPath)}` : ''}", "", D3),
 ("V27 off state fetches settings", IDX, "    rootEl.innerHTML = renderOff();\n", "    rootEl.innerHTML = renderOff();\n    (ctx.fetch || globalThis.fetch)?.('/api/v2/settings').catch(() => {});\n", D3),
 ("V28 Retry not wired", IDX, "    retry: generate,\n", "", D3),
 ("V29 destroy keeps click listener", IDX, "for (const [type, fn] of [['click', onClick], ['change', onEdit], ['input', onEdit]])", "for (const [type, fn] of [['change', onEdit], ['input', onEdit]])", D3),
 ("V30 empty repo_path sent as ''", IDX, "repo_path: repoPath || null", "repo_path: repoPath", D3),
 ("V31 repo_path: both checks AND render 400 mapping removed (bad path accepted)", API, ("    if not os.path.exists(value):\n        return None, _error(400, \"repo_path does not exist: {}\".format(value))\n    if not os.path.isdir(value):\n        return None, _error(400, \"repo_path is not a directory: {}\".format(value))\n", "        return _error(400, \"repo_path cannot be read: {}: {}\".format(path, exc))"), ("", "        return 200, {}"), PY),
 ("V32 repo_path: both _repo_path checks removed (render guard only)", API, "    if not os.path.exists(value):\n        return None, _error(400, \"repo_path does not exist: {}\".format(value))\n    if not os.path.isdir(value):\n        return None, _error(400, \"repo_path is not a directory: {}\".format(value))\n", "", PY),
 ("V33 repo_path: render 400 mapping becomes 200 {} (checks kept)", API, "        return _error(400, \"repo_path cannot be read: {}: {}\".format(path, exc))", "        return 200, {}", PY),
]
def run(cmd, cwd, env):
    p = subprocess.run(cmd, shell=True, cwd=cwd, env=env, capture_output=True, text=True, timeout=600)
    out = (p.stdout+p.stderr).splitlines()
    keep = [l for l in out if l.startswith(("# tests","# pass","# fail","not ok","FAILED")) or " passed" in l or " failed" in l]
    return p.returncode, keep[-10:]
def main(sel):
    env = dict(os.environ, PYTHONPATH="", PYTHONDONTWRITEBYTECODE="1", HOME=tempfile.mkdtemp(prefix="d3v-home-"), LASSE_HOME=tempfile.mkdtemp(prefix="d3v-lh-"))
    for k in ("LASSE_FLAGS","LASSE_QA"): env.pop(k, None)
    for label, rel, old, new, (cmd, sub) in M:
        if sel and label.split()[0] not in sel: continue
        s = Path(tempfile.mkdtemp(prefix="d3v-mut-"))
        shutil.copytree(HEAD/"mvp", s/"mvp"); shutil.copytree(HEAD/"spec", s/"spec")
        t = s/rel; txt = t.read_text()
        pairs = list(zip(old, new)) if isinstance(old, tuple) else [(old, new)]
        bad = [txt.count(o) for o, _ in pairs if txt.count(o) != 1]
        if bad: print(f"\n## {label}\nNOT APPLIED (pattern count {bad})"); continue
        for o, nw in pairs: txt = txt.replace(o, nw, 1)
        t.write_text(txt)
        code, tail = run(cmd, s/sub, env)
        print(f"\n## {label} | mutant | {'FAIL (killed)' if code else 'PASS (SURVIVED)'}\n$ (cd {sub} && {cmd})")
        print("\n".join(tail)); sys.stdout.flush()
        shutil.rmtree(s)
if __name__ == "__main__": main(sys.argv[1:])
