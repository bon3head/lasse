"""Mutation check for C5: apply one small defect at a time and confirm the C5 tests notice it.

Usage (cwd = mvp/meta-ai-v0): python3 ../../audit/data/C5/mutation_run.py
Each mutant edits a C5 source file in place and restores it in a finally block. A mutant is KILLED when the
named test command fails, SURVIVED when it passes. Reports counts; it grades nothing.
"""

import os
import site
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path.cwd()
BACKEND = ROOT / "impl/backend/api_settings.py"
UI = ROOT / "impl/swipe-ui/src/settings"
PYTEST = [sys.executable, "-m", "pytest", "impl/backend/tests/test_api_settings.py", "-q", "-x", "-p", "no:cacheprovider"]
NODE = ["node", "--test", "tests/v2/c5_settings.test.mjs", "tests/v2/c5_live.test.mjs"]

MUTANTS = [
    ("py", BACKEND, "put keeps onboarding", '{**profile, "settings": settings}', '{**profile, "onboarding": {"topics": [], "seed_paper_ids": profile["onboarding"]["seed_paper_ids"]}, "settings": settings}'),
    ("py", BACKEND, "put stores nothing", 'store.put("user_profile", {**profile, "settings": settings})', "pass"),
    ("py", BACKEND, "get returns defaults", 'return 200, profile["settings"]', "return 200, api_profile.DEFAULT_SETTINGS"),
    ("py", BACKEND, "put without profile is 400", 'return _error(404, "no profile")\n    try:', 'return _error(400, "no profile")\n    try:'),
    ("py", BACKEND, "float feed_size not coerced", "settings[\"feed_size\"] = int(size)", "pass"),
    ("py", BACKEND, "stale window 72h", "timedelta(hours=48)", "timedelta(hours=72)"),
    ("py", BACKEND, "stale inverted", "stale = not any(", "stale = any("),
    ("py", BACKEND, "oldest run wins", "finished >= current[0]", "finished <= current[0]"),
    ("py", BACKEND, "by_source drops never-run keys", "for source in INGEST_SOURCES}", "for source in INGEST_SOURCES if source in newest}"),
    ("py", BACKEND, "invalid lines not counted", "        except (ValueError, RecursionError):\n            skipped += 1", "        except (ValueError, RecursionError):\n            pass"),
    ("py", BACKEND, "unknown source accepted", 'or line.get("source") not in INGEST_SOURCES', ""),
    ("py", BACKEND, "log path ignores LASSE_HOME", 'return Path(os.environ.get("LASSE_HOME") or Path.home() / ".lasse")', 'return Path.home() / ".lasse"'),
    ("py", BACKEND, "export not canonical", "canonical_json(export)", "json.dumps(export).encode()"),
    ("py", BACKEND, "export leaks other users' events", '"swipe_events": store.list("swipe_event", user_id=USER_ID)', '"swipe_events": store.list("swipe_event")'),
    ("py", BACKEND, "export drops feeds", '"feeds": store.list("feed", user_id=USER_ID)', '"feeds": []'),
    ("py", BACKEND, "export drops outcomes", '"handoff_outcomes": store.list("handoff_outcome", user_id=USER_ID)', '"handoff_outcomes": []'),
    ("py", BACKEND, "delete accepts lowercase", "confirm != DELETE_CONFIRM", "confirm.upper() != DELETE_CONFIRM"),
    ("py", BACKEND, "delete needs no confirm", 'if not isinstance(confirm, str) or confirm != DELETE_CONFIRM:', "if False:"),
    ("py", BACKEND, "delete wrong user", 'req["store"].delete_user(USER_ID)', 'req["store"].delete_user("nobody")'),
    ("py", BACKEND, "delete does nothing", 'req["store"].delete_user(USER_ID)', "pass"),
    ("js", UI / "model.js", "feed size max 99", "export const FEED_SIZE_MAX = 50;", "export const FEED_SIZE_MAX = 99;"),
    ("js", UI / "model.js", "feed size min 0", "export const FEED_SIZE_MIN = 1;", "export const FEED_SIZE_MIN = 0;"),
    ("js", UI / "model.js", "source toggle ignored", "return { ...draft, sources_on: on ? [...rest, source] : rest };", "return draft;"),
    ("js", UI / "model.js", "settings drop exploration", "exploration_on: draft.exploration_on === true,\n      feed_size", "exploration_on: true,\n      feed_size"),
    ("js", UI / "index.js", "delete accepts lowercase", "ui.confirmText !== DELETE_WORD", "String(ui.confirmText).toUpperCase() !== DELETE_WORD"),
    ("js", UI / "index.js", "delete skips confirm check", "if (ui.confirmText !== DELETE_WORD) {", "if (false) {"),
    ("js", UI / "index.js", "save has no busy guard", "async function save() {\n    if (ui.busy) return;", "async function save() {"),
    ("js", UI / "index.js", "save sends PUT as POST", "method: 'PUT',", "method: 'POST',"),
    ("js", UI / "index.js", "delete never navigates", "return ctx.navigate?.('#/onboarding');", "return undefined;"),
    ("js", UI / "index.js", "export downloads nothing", "download(exportFilename(clock()), text);", ""),
    ("js", UI / "index.js", "destroy leaves listeners", "rootEl.removeEventListener?.(type, fn)", "undefined"),
    ("js", UI / "render.js", "never-run banner lost", "view.neverRun\n    ? '<p class=\"msg never\" role=\"status\" data-ingest=\"never\">Never run</p>'", "false\n    ? ''"),
    ("js", UI / "render.js", "retry button lost", '<button type="button" data-action="retry">Retry</button>', ''),
]


def run(kind):
    cmd, cwd = (PYTEST, ROOT) if kind == "py" else (NODE, ROOT / "impl/swipe-ui")
    # A mutant that ignores LASSE_HOME must not be able to reach the real home directory.
    with tempfile.TemporaryDirectory() as fake_home:
        env = dict(os.environ, HOME=fake_home, PYTHONUSERBASE=site.getuserbase())
        env.pop("LASSE_HOME", None)
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env).returncode


def main():
    for kind in ("py", "js"):
        assert run(kind) == 0, "the unmutated {} tests must pass first".format(kind)
    killed = survived = 0
    for kind, path, name, old, new in MUTANTS:
        original = path.read_text(encoding="utf-8")
        if original.count(old) != 1:
            print("SKIPPED (pattern not unique): {}".format(name))
            continue
        try:
            path.write_text(original.replace(old, new), encoding="utf-8")
            failed = run(kind) != 0
        finally:
            path.write_text(original, encoding="utf-8")
        killed += failed
        survived += not failed
        print("{:8} {:3} {}".format("KILLED" if failed else "SURVIVED", kind, name))
    print("killed {} of {}, survived {}".format(killed, killed + survived, survived))


if __name__ == "__main__":
    main()
