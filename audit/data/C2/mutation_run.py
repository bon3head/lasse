"""Toy and mutation runner for C2. Usage (cwd = repo root): python3 audit/data/C2/mutation_run.py
Each mutant edits one source file in place, runs the unit's tests, and restores the file. A mutant that survives (tests still pass) is reported."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MVP = ROOT / "mvp/meta-ai-v0"
UI = MVP / "impl/swipe-ui"
API = MVP / "impl/backend/api_feed.py"
FEED = UI / "src/feed.js"
GEST = UI / "src/gestures.js"
DECK = UI / "src/SwipeDeck.js"

PY = (["python3", "-m", "pytest", "impl/backend/tests/test_api_feed.py", "-q", "-x"], MVP)
JS = (["node", "--test", "tests/v2/c2_feed.test.mjs", "tests/v2/c2_gestures.test.mjs"], UI)

MUTANTS = [
    ("B1 no event_id dedupe", API, PY, "    if seen is not None:\n        return 200", "    if False:\n        return 200"),
    ("B2 event_id written into the SwipeEvent doc", API, PY, '"rec_version": feed["rec_version"],\n    }\n    store.put', '"rec_version": feed["rec_version"], "event_id": "x",\n    }\n    store.put'),
    ("B3 undo of save writes skip, not unsave", API, PY, '{"save": "unsave",', '{"save": "skip",'),
    ("B4 undo of skip writes a skip", API, PY, 'reversal_action = {"save": "unsave", "like": "skip", "dislike": "skip"}.get(target["action"])', 'reversal_action = {"save": "unsave", "like": "skip", "dislike": "skip"}.get(target["action"], "skip")'),
    ("B5 sources_on ignored", API, PY, 'feed = _filter_by_sources(store, feed, profile["settings"]["sources_on"])', "pass"),
    ("B6 ranks not renumbered after the filter", API, PY, "items = [dict(item, rank=rank) for rank, item in enumerate(kept, start=1)]", "items = [dict(item) for item in kept]"),
    ("B7 stale feed_id after the filter", API, PY, 'return {"feed_id": _feed_id(body), **body}', 'return {"feed_id": feed["feed_id"], **body}'),
    ("B8 requested seed written into the stored feed", API, PY, 'feed = api_profile.cold_start_feed(store, profile)\n', 'feed = api_profile.cold_start_feed(store, profile)\n        feed["seed"] = int(req["query"].get("seed", 0))\n'),
    ("B9 undo ignores the ledger (always the last event)", API, PY, "        if index not in undone and index not in reversals:", "        if True:"),
    ("B10 set_meta before put", API, PY, '    try:\n        event = _swipe(store, feed, clean["paper_id"], clean["action"], clean["rank"])\n    except (ValidationError, UnknownPaper) as exc:\n        return _error(400, str(exc))\n    logged = {"feed_id": clean["feed_id"], "rank": clean["rank"]}\n    store.set_meta(clean["paper_id"], meta_key, canonical_json(logged).decode("utf-8"))', '    logged = {"feed_id": clean["feed_id"], "rank": clean["rank"]}\n    store.set_meta(clean["paper_id"], meta_key, canonical_json(logged).decode("utf-8"))\n    try:\n        event = _swipe(store, feed, clean["paper_id"], clean["action"], clean["rank"])\n    except (ValidationError, UnknownPaper) as exc:\n        return _error(400, str(exc))'),
    ("B11 github counted without repo_ids", API, PY, 'if paper.get("repo_ids"):\n                return True', 'return True'),
    ("B12 block repo papers hidden", API, PY, "        if paper is None:\n            continue\n        cards.append(", '        if paper is None or (_repo_card(store, paper) or {"license": {}})["license"].get("state") == "block":\n            continue\n        cards.append('),
    ("B13 meta value stored as bytes", API, PY, 'canonical_json(logged).decode("utf-8"))\n    return 200, {"duplicate": False', 'canonical_json(logged))\n    return 200, {"duplicate": False'),
    ("B14 any seed accepted", API, PY, 'if not digits or not digits.isascii() or not digits.isdigit():', 'if False:'),
    ("B15 feed_size ignored", API, PY, '    items = [dict(item, rank=rank) for rank, item in enumerate(kept, start=1)]', '    items = [dict(item, rank=rank) for rank, item in enumerate(kept, start=1)][:1]'),
    ("F1 double-fire guard removed (canAct)", DECK, JS, "if (this.config.canAct() === false) return false;", ""),
    ("F2 left swipe maps to the v1 name dismiss", GEST, JS, "return action === null ? null : (V2_ACTION_ALIASES[action] ?? action);", "return action;"),
    ("F3 save posts twice", FEED, JS, "  return [{\n    method: 'POST',\n    path: EVENTS_PATH,", "  return [...(action === 'save' ? [{ method: 'POST', path: EVENTS_PATH, body: {} }] : []), {\n    method: 'POST',\n    path: EVENTS_PATH,"),
    ("F4 undo does not put the card back", FEED, JS, "        view.deck.restoreCard(entry.card);\n        announcer", "        announcer"),
    ("F5 failed event gets a new event_id on retry", FEED, JS, "        retryIds.set(key, eventId);", "        retryIds.delete(key);"),
    ("F6 explore label dropped", FEED, JS, "const explore = card.is_explore ?", "const explore = false ?"),
    ("F7 undo posts with an empty history", FEED, JS, "if (busy || destroyed || view.history.length === 0) return false;", "if (busy || destroyed) return false;"),
    ("F8 skip key removed", GEST, JS, "  ArrowDown: 'skip',\n", ""),
    ("F9 tap does not open the detail route", FEED, JS, "onExpand: (card) => openDetail(card),", "onExpand: () => {},"),
]


def run(cmd):
    result = subprocess.run(cmd[0], cwd=cmd[1], capture_output=True, text=True)
    return result.returncode == 0


def main():
    only = sys.argv[1:]
    survivors = 0
    for name, path, cmd, old, new in MUTANTS:
        if only and name.split()[0] not in only:
            continue
        original = path.read_text(encoding="utf-8")
        if old not in original:
            print("SKIP  {} (pattern not found)".format(name))
            survivors += 1
            continue
        path.write_text(original.replace(old, new, 1), encoding="utf-8")
        try:
            passed = run(cmd)
        finally:
            path.write_text(original, encoding="utf-8")
        print("{}  {}".format("SURVIVED" if passed else "killed  ", name))
        survivors += passed
    print("baseline pytest:", "pass" if run(PY) else "FAIL", "| baseline node:", "pass" if run(JS) else "FAIL")
    print("survivors:", survivors)


if __name__ == "__main__":
    main()
