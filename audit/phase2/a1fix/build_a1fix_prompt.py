#!/usr/bin/env python3
"""Deterministic builder for the A1fix launch prompt.

Inputs: byte-exact copies of the RULINGS files and test_api_v2.py / api_v2.py at
base b848cab0, fetched via the cursor-github MCP into ./fetched/. Every input is
checked against its git blob sha (from the GitHub tree at the base) and, where
known, its sha256 prefix. Output: A1FIX_LAUNCH_PROMPT.md. No clock, no randomness.
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FETCHED = os.path.join(HERE, "fetched")
OUT = os.path.join(HERE, "A1FIX_LAUNCH_PROMPT.md")

REPO = "bon3head/lasse"
BASE = "b848cab035b9f0350613be9b14abbdc8d1c882a0"
BRANCH = "cursor/v2-a1fix-test-modules"
C4_HEAD = "8d29f8663dedc055724a646b72258423328b833b"
C4_API_DETAIL_BLOB = "7d5e135b4742c2043511244cbac629a0ba2abb1c"
TEST_PATH = "mvp/meta-ai-v0/impl/backend/tests/test_api_v2.py"
API_PATH = "mvp/meta-ai-v0/impl/backend/api_v2.py"

# name -> (git blob at BASE, expected sha256 prefix or None)
RULINGS = [
    ("U0_GATE_RULINGS.md", "1ec8a3f98946510a31587c5ff430b783f8a69951", "30000a3b"),
    ("U0_GATE_RULINGS_2.md", "ebb3a30b65f21fb5ed1a5535bd0af379dd97b652", "af71deb6"),
    ("U0_GATE_RULINGS_3.md", "213f0823e6e6adbddf75f87d855466b3ce8dbcd2", "3960ac3f"),
    ("U0_GATE_RULINGS_4.md", "055c92c005cef2566cd1b6f7ecb81be8926d2eae", "7cf4bbc5"),
    ("U0_GATE_RULINGS_5.md", "1e963c79ffe7fbc3eaf4678da34ea4ebaa81afb6", "9efeae87"),
    ("U0_GATE_RULINGS_6.md", "f5b618d0c15fe7e6814dbfbf6a240666b16161a7", "02c45765"),
]
CODE = [
    ("test_api_v2.py", "603bcb8775bbe5b9d7c572f2e2b771401164c473"),
    ("api_v2.py", "4210ef7f9463e05b612039e668c6f204cff42233"),
]

GREP_TERMS = [
    r"A1fix", r"\bA1\b", r"test_api_v2", r"api_v2", r"MODULES", r"_load_routes",
    r"test_behavior_6_api_v2_health_modules_and_fault_gating",
]
GREP_RE = re.compile("|".join(GREP_TERMS), re.IGNORECASE)

BLIND_RULE = ("Don't pass NOMINATIONS.md, /workspace/hp-reseal/raw/, Research Arbiter's "
              "message, or any nominee id or title to a builder, persona, or judge. "
              "Don't add any nominee to the pool or the fixtures.")


def die(msg):
    sys.stderr.write("BUILD STOP: " + msg + "\n")
    sys.exit(1)


def read(name):
    with open(os.path.join(FETCHED, name), "rb") as f:
        return f.read()


def git_blob(b):
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def parse(text):
    """Split a RULINGS file into (preamble lines, {item_no: item text})."""
    lines = text.split("\n")
    pre, items, cur = [], {}, None
    for ln in lines:
        m = re.match(r"^(\d+)\. ", ln)
        if m:
            cur = int(m.group(1))
            items[cur] = [ln]
        elif cur is not None and ln.startswith("   "):
            items[cur].append(ln)
        elif cur is None:
            pre.append(ln)
        else:
            cur = None if ln.strip() == "" else cur
    return pre, {k: "\n".join(v) for k, v in items.items()}


def quote(text):
    return "\n".join(("> " + ln) if ln else ">" for ln in text.split("\n"))


def main():
    files = {}
    for name, blob, prefix in RULINGS:
        b = read(name)
        if git_blob(b) != blob:
            die("%s blob %s != %s" % (name, git_blob(b), blob))
        if prefix and not sha256(b).startswith(prefix):
            die("%s sha256 %s lacks prefix %s" % (name, sha256(b), prefix))
        files[name] = b
    for name, blob in CODE:
        b = read(name)
        if git_blob(b) != blob:
            die("%s blob %s != %s" % (name, git_blob(b), blob))
        files[name] = b

    test_lines = files["test_api_v2.py"].decode("utf-8").split("\n")
    api_lines = files["api_v2.py"].decode("utf-8").split("\n")
    # Pin the line facts RULINGS_6 relies on.
    if test_lines[23].strip() != "assert loaded == []":
        die("test line 24 is not 'assert loaded == []'")
    if test_lines[32].strip() != 'assert body["modules"] == []':
        die("test line 33 is not the modules [] assert")
    if test_lines[22].strip() != "loaded, _routes = _load_routes()":
        die("test line 23 unexpected")

    parsed = {n: parse(files[n].decode("utf-8")) for n, _, _ in RULINGS}
    r6_pre, r6 = parsed["U0_GATE_RULINGS_6.md"]
    r3_pre, r3 = parsed["U0_GATE_RULINGS_3.md"]
    for k in (1, 2, 3, 4, 5):
        if k not in r6:
            die("RULINGS_6 item %d missing" % k)
    if 3 not in r3:
        die("RULINGS_3 item 3 missing")

    # Launch-gate grep over every RULINGS file.
    matches = []  # (file, label, text)
    for n, _, _ in RULINGS:
        pre, items = parsed[n]
        pre_txt = "\n".join(l for l in pre if l.strip())
        if GREP_RE.search(pre_txt):
            matches.append((n, "header/preamble", pre_txt))
        for k in sorted(items):
            if GREP_RE.search(items[k]):
                matches.append((n, "item %d" % k, items[k]))

    sha6 = sha256(files["U0_GATE_RULINGS_6.md"])
    blob6 = git_blob(files["U0_GATE_RULINGS_6.md"])

    o = []
    w = o.append
    w("# LAUNCH PROMPT: unit A1fix (Tier C, test-only fix to A1 behavior test 6)")
    w("")
    w("You are the A1fix builder. This is a tiny, test-only unit. Read the whole prompt before touching anything.")
    w("")
    w("## 1. Repo, base, branch, PR")
    w("")
    w("- Repo: https://github.com/%s (private)." % REPO)
    w("- Base: `main` at `%s` (b848cab0, \"audit: RULINGS_6 (A1 test 6 fix)\")." % BASE)
    w("- Branch: create `%s` from that exact base commit." % BRANCH)
    w("- Open a **draft** PR from `%s` into `main`. Never push to, merge into, or write `main`." % BRANCH)
    w("")
    w("## 2. Preflight (STALL on any mismatch)")
    w("")
    w("Do these before any edit. On any mismatch, post STALL with the observed value and stop.")
    w("")
    w("1. The sha256 of this prompt file is given in the LAUNCH message. Compute `sha256sum` over the exact prompt bytes you received and compare. Mismatch: STALL.")
    w("2. `git rev-parse HEAD` on your fresh branch equals `%s`. Mismatch: STALL." % BASE)
    w("3. `sha256sum audit/phase1/U0_GATE_RULINGS_6.md` equals `%s` (git blob `%s`). Mismatch: STALL." % (sha6, blob6))
    w("4. `git hash-object %s` equals `%s`, and `git hash-object %s` equals `%s`. Mismatch: STALL." % (TEST_PATH, CODE[0][1], API_PATH, CODE[1][1]))
    w("5. `ls audit/phase1/U0_GATE_RULINGS*.md` lists exactly the six files in section 8. A newer RULINGS file means this prompt is stale: STALL.")
    w("")
    w("## 3. Write list")
    w("")
    w("- Write ONLY `%s`." % TEST_PATH)
    w("- No other file: not `%s`, not `impl/backend/store/`, not `audit/receipts.log`, not any `api_*` module, not any other test, not any C4 file. Never write `main`." % API_PATH)
    w("- The final diff `git diff --name-only %s..HEAD` must print exactly that one path. Anything else is a FAIL." % BASE)
    w("- Mutants, overlays and harnesses for the toys (section 6) live outside the repo (e.g. `/tmp/a1fix/`) and are never committed. Leave the working tree clean apart from the one test file.")
    w("")
    w("## 4. Budget, tier, kill rule, concurrency")
    w("")
    w("- Budget: 15 agent-min. Tier C, model composer-2.5.")
    w("- Killed at 3 FAILs or 2x budget (30 agent-min).")
    w("- Concurrency cap: 5 agents. Running now: B2 (PR #30), D2 (bc-7dd4475b) and A1fix (you). Spawn no agents.")
    w("")
    w("## 5. Current code at the base (read-only facts)")
    w("")
    w("`%s` (blob `%s`), lines 23-24 and 33 as they stand:" % (TEST_PATH, CODE[0][1]))
    w("")
    w("```python")
    for i in (22, 23):
        w("%d: %s" % (i + 1, test_lines[i]))
    w("...")
    w("%d: %s" % (33, test_lines[32]))
    w("```")
    w("")
    w("Current module imports (lines 5-15):")
    w("")
    w("```python")
    for i in range(4, 15):
        w("%d: %s" % (i + 1, test_lines[i]))
    w("```")
    w("")
    w("`%s` (blob `%s`), the current `MODULES` and `_load_routes` (lines 17-41), unchanged by this unit:" % (API_PATH, CODE[1][1]))
    w("")
    w("```python")
    for i in range(16, 41):
        w("%d: %s" % (i + 1, api_lines[i]))
    w("```")
    w("")
    w("Health returns `_req[\"loaded_modules\"]` (api_v2.py line 46), which `ApiV2.server` takes from `_load_routes()` (line 139). `_load_routes` imports `impl.backend.<name>` for each name in `MODULES` and skips on `ImportError`.")
    w("")
    w("Why it fails today: with C4's `impl/backend/api_detail.py` present (PR #32, head `%s`, blob `%s`), `_load_routes()` returns `[\"api_detail\"]`, so lines 24 and 33 fail." % (C4_HEAD, C4_API_DETAIL_BLOB))
    w("")
    w("## 6. Required behavior: U0_GATE_RULINGS_6 (sha256 `%s`), verbatim" % sha6)
    w("")
    w("Preamble:")
    w("")
    w(quote("\n".join(l for l in r6_pre if l.strip())))
    w("")
    for k in (1, 2, 3):
        w("Item %d:" % k)
        w("")
        w(quote(r6[k]))
        w("")
    w("Items 4 and 5 (who owns this and how it is checked), verbatim:")
    w("")
    for k in (4, 5):
        w(quote(r6[k]))
        w("")
    w("Implementation notes (these restate items 1-3, they do not add bars):")
    w("")
    w("- Keep `test_modules_tuple_matches_spec`, the flags assertions and the `_fault` / `LASSE_QA` assertions byte-for-byte.")
    w("- `test_behavior_6b_skip_and_list` must patch the `MODULES` that `_load_routes` reads (the `impl.backend.api_v2` module attribute) and must remove its `sys.modules` stub afterwards (use `monkeypatch`), so no state leaks into other tests.")
    w("- Do not write the expected list by hand. It is computed from `MODULES` with `importlib.util.find_spec`, as item 2 says.")
    w("")
    w("## 7. Self-test (run all, paste verbatim pytest output)")
    w("")
    w("Run from `mvp/meta-ai-v0`. Paste each command and its full, verbatim pytest output in RESULT.")
    w("")
    w("1. Before your edit, on the base: `python -m pytest impl/backend/tests/test_api_v2.py -v` (expect PASS, nothing loaded).")
    w("2. (P1) On your head: `python -m pytest impl/backend/tests/test_api_v2.py -v`. All tests, including `test_behavior_6b_skip_and_list`, PASS.")
    w("3. (P2) On your head plus C4's `api_detail.py`: read it from commit `%s` (`git show %s:mvp/meta-ai-v0/impl/backend/api_detail.py`, blob `%s`). Make it importable as `impl.backend.api_detail` without committing it, for example by placing it in `/tmp/a1fix/overlay/` and extending `impl.backend.__path__` from a pytest plugin under `/tmp` (`-p`). Do not copy it into the repo tree, even untracked. Run the full `test_api_v2.py`; it must PASS and health must list `api_detail`. Then confirm `git status --porcelain` shows nothing but your test file. Do not commit `api_detail.py`." % (C4_HEAD, C4_HEAD, C4_API_DETAIL_BLOB))
    w("4. (F1, F2, F3) Run the three mutants from item 3 against your head, from a throwaway harness outside the repo (for example a `/tmp` pytest plugin that replaces `impl.backend.api_v2._load_routes` or the health built-in before the test module imports it). F1 and F2: `test_behavior_6b_skip_and_list` FAILS. F3 (with C4's module present as in step 3): `test_behavior_6_api_v2_health_modules_and_fault_gating` FAILS. Paste each run. A mutant that does not make the named test fail means the test is too weak: fix the test, not the mutant.")
    w("5. A1 bar (7) suite, unchanged: `cd mvp/meta-ai-v0 && python -m pytest impl/backend impl/poller impl/license_gate impl/recommender`. Paste the summary lines.")
    w("6. `git diff --name-only %s..HEAD` prints only `%s`. Paste it." % (BASE, TEST_PATH))
    w("")
    w("## 8. Launch-gate quotes (RULINGS_3 item 3)")
    w("")
    w("RULINGS_3 item 3, verbatim:")
    w("")
    w(quote(r3[3]))
    w("")
    w("Every `audit/phase1/U0_GATE_RULINGS*.md` on `main` at `%s` (no newer file exists at the base):" % BASE[:8])
    w("")
    w("| file | sha256 | git blob |")
    w("|---|---|---|")
    for n, blob, _ in RULINGS:
        w("| `audit/phase1/%s` | `%s` | `%s` |" % (n, sha256(files[n]), blob))
    w("")
    w("Grep terms (case-insensitive): `A1fix`, `A1` (whole word), `test_api_v2`, `api_v2`, `MODULES`, `_load_routes`, `test_behavior_6_api_v2_health_modules_and_fault_gating`. Every match outside RULINGS_6 (RULINGS_6 is quoted in section 6), verbatim:")
    w("")
    for n, label, text in matches:
        if n == "U0_GATE_RULINGS_6.md":
            continue
        w("**%s, %s:**" % (n, label))
        w("")
        w(quote(text))
        w("")
    hit_files = sorted({n for n, _, _ in matches})
    nohit = [n for n, _, _ in RULINGS if n not in hit_files]
    w("No match in: %s. RULINGS_5 binds Verdict only." % ", ".join("`%s`" % n for n in nohit))
    w("")
    w("RULINGS_6 matches: %s (all quoted in section 6)." % ", ".join(label for n, label, _ in matches if n == "U0_GATE_RULINGS_6.md"))
    w("")
    w("## 9. Canonical JSON and set_meta")
    w("")
    w("RULINGS_2 item 2 and RULINGS_3 item 1 (quoted above) touch `set_meta` / `get_meta` and `canonical_json`. They govern C2's calls into the A1 Store. A1fix calls neither and must not touch the store. If you find yourself needing either, STALL.")
    w("")
    w("## 10. Grading and RESULT")
    w("")
    w("- Don't grade yourself. Verdict scores (RULINGS_6 item 5). Plan Auditor gates this prompt once (RULINGS_6 item 4).")
    w("- RESULT reports: head sha (full), draft PR number, the verbatim test output from section 7, agent-min used vs the 15 agent-min budget, and the model (composer-2.5).")
    w("- Stamp: `[LASSE] <date> <h:mm AM/PM> ET | KEYWORD | from=<lane> | to=<lane> | unit=A1fix | ref=<sha8>`. Keywords: LAUNCH / RESULT / STALL.")
    w("- Never write `audit/receipts.log`.")
    w("")
    w("## 11. Blind rule (verbatim)")
    w("")
    w(BLIND_RULE)

    data = ("\n".join(o) + "\n").encode("utf-8")
    with open(OUT, "wb") as f:
        f.write(data)
    print("%s  %s" % (sha256(data), OUT))


if __name__ == "__main__":
    main()
