"""C3 backend mutation check. Usage (cwd = mvp/meta-ai-v0): python3 ../../audit/data/C3/mutation_run.py
Each mutant edits impl/backend/api_library.py in place, runs test_api_library.py, then restores the file.
A mutant is caught when pytest fails. Prints one line per mutant and a final tally."""

import subprocess
import sys
from pathlib import Path

TARGET = Path("impl/backend/api_library.py")
TESTS = "impl/backend/tests/test_api_library.py"

MUTANTS = [
    ("unsave writes no event (the item persists)", '        store.put("swipe_event", event)\n', "        pass\n"),
    ("unsave events are ignored when reading state", '            state.pop(event["paper_id"], None)', "            pass"),
    ("a repeated save moves saved_at", 'state.setdefault(event["paper_id"], {', 'state.__setitem__(event["paper_id"], {'),
    ("like clears saved", 'elif action == "unsave":', 'elif action in ("unsave", "like"):'),
    ("order is inverted", 'reverse=order == "desc"', 'reverse=order == "asc"'),
    ("filter ignores authors", ', *paper.get("authors", [])]', "]"),
    ("filter is case sensitive", 'needle = query.get("q", "").casefold()', 'needle = query.get("q", "")'),
    ("unsave of an unsaved paper succeeds", '        return _error(404, "paper is not saved")', '        saved = {"rec_version": "v1"}'),
    ("every user's events count", 'store.list("swipe_event", user_id=USER_ID)', 'store.list("swipe_event")'),
    ("unsave rec_version is hard-coded", '"rec_version": saved["rec_version"],', '"rec_version": "v1",'),
    ("unsave uses the wrong feed_id", '"feed_id": UNSAVE_FEED_ID,', '"feed_id": "f1",'),
    ("sort ignores listed_at", 'items.sort(key=lambda item: _when(item["paper"]["listed_at"]), reverse=order == "desc")', 'items.sort(key=lambda item: _when(item["saved_at"]), reverse=order == "desc")'),
    ("sort compares strings, not instants", "key=lambda item: _when(item[\"saved_at\"])", "key=lambda item: item[\"saved_at\"]"),
    ("no tie-break by paper id", '    items.sort(key=lambda item: item["paper"]["id"])\n', ""),
    ("unsave writes a meta row", '    return 200, {"event": event}', '    store.set_meta(paper_id, "event_id:x", "{}")\n    return 200, {"event": event}'),
]


def run():
    original = TARGET.read_text(encoding="utf-8")
    caught = 0
    try:
        for name, old, new in MUTANTS:
            if old not in original:
                print("SKIP (pattern missing):", name)
                continue
            TARGET.write_text(original.replace(old, new, 1), encoding="utf-8")
            result = subprocess.run([sys.executable, "-m", "pytest", TESTS, "-q", "-x"], capture_output=True, text=True)
            verdict = "CAUGHT" if result.returncode != 0 else "SURVIVED"
            caught += verdict == "CAUGHT"
            print("{:8s} {}".format(verdict, name))
    finally:
        TARGET.write_text(original, encoding="utf-8")
    print("caught {} of {}".format(caught, len(MUTANTS)))


if __name__ == "__main__":
    run()
