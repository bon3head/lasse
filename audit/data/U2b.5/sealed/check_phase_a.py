"""Re-check U2b.5 Phase A shape, gold accuracy, and the canary.

Reads the locked keys and the collector JSONL. Does not assign grades.
Exit 0 when the 355 labels match the snapshot cards, fewer than 2 mindsets
are under the 70% gold bar, and every canary paper is <=1 from at least 4 mindsets.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "audit" / "data"
SEALED = DATA / "U2b.5" / "sealed"
INBOX = DATA / "U2b.5" / "collector_inbox"
OUT = DATA / "U2b.5" / "collector_out"
SNAPSHOT = ROOT / "mvp" / "meta-ai-v0" / "impl" / "u2b_headless" / "fixtures" / "frozen_snapshot.json"
LABELS = DATA / "u2b5_labels.json"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main() -> None:
    snap_ids = {p["paper_id"] for p in json.loads(SNAPSHOT.read_text())["papers"]}
    gold = json.loads((SEALED / "gold_key.json").read_text())
    canary = json.loads((SEALED / "canary_key.json").read_text())
    gold_map = {(i["persona_id"], i["arxiv_id"]): i["grade"] for i in gold["items"]}
    pass1 = load_jsonl(INBOX / "pass1_cards.jsonl")
    phase = load_jsonl(INBOX / "phase_a_cards.jsonl")
    problems: list[str] = []
    if len(gold_map) != 25:
        problems.append(f"gold items {len(gold_map)}")
    if len(canary["items"]) != 10:
        problems.append(f"canary items {len(canary['items'])}")
    if len(pass1) != 35 or len(phase) != 71:
        problems.append(f"cards pass1={len(pass1)} phase={len(phase)}")

    pass1_grades: dict[tuple[str, str, str], int] = {}
    for mindset in ("M1", "M2", "M3", "M4", "M5"):
        rows = load_jsonl(OUT / f"{mindset}.jsonl")
        if len(rows) != 35:
            problems.append(f"{mindset} pass1 lines {len(rows)}")
            continue
        for card, row in zip(pass1, rows):
            if row.get("arxiv_id") != card["paper_id"] or row.get("persona_id") != card["persona_id"]:
                problems.append(f"{mindset} pass1 mismatch")
            if row.get("grade") not in (0, 1, 2, 3):
                problems.append(f"{mindset} bad grade")
            if card["paper_id"] not in (row.get("reason") or ""):
                problems.append(f"{mindset} reason missing id")
            pass1_grades[(mindset, card["persona_id"], card["paper_id"])] = row["grade"]

    excluded = []
    print("gold accuracy (exact match, exclude if < 0.70)")
    for mindset in ("M1", "M2", "M3", "M4", "M5"):
        correct = sum(
            1
            for key, expected in gold_map.items()
            if pass1_grades.get((mindset, key[0], key[1])) == expected
        )
        accuracy = correct / 25
        kept = accuracy >= 0.70
        if not kept:
            excluded.append(mindset)
        print(f"  {mindset} {correct}/25 {accuracy:.3f} {'keep' if kept else 'EXCLUDE'}")
    print(f"excluded {len(excluded)} {excluded}")

    print("canary (grade <= 1 from at least 4 of 5 mindsets)")
    canary_fail = []
    for item in canary["items"]:
        grades = [
            pass1_grades[(m, item["persona_id"], item["arxiv_id"])]
            for m in ("M1", "M2", "M3", "M4", "M5")
        ]
        low = sum(1 for g in grades if g <= 1)
        ok = low >= 4
        if not ok:
            canary_fail.append(item["arxiv_id"])
        print(f"  {item['arxiv_id']} {item['persona_id']} {grades} low={low} {'PASS' if ok else 'FAIL'}")

    labels_doc = json.loads(LABELS.read_text())
    labels = labels_doc["labels"]
    if labels_doc.get("hold_out") is not None or labels_doc.get("alpha") is not None:
        problems.append("hold-out or alpha present in phase A")
    if len(labels) != 355:
        problems.append(f"label count {len(labels)}")
    phase_grades = {}
    for mindset in ("M1", "M2", "M3", "M4", "M5"):
        rows = load_jsonl(OUT / f"phaseA_{mindset}.jsonl")
        if len(rows) != 71:
            problems.append(f"{mindset} phase lines {len(rows)}")
            continue
        for card, row in zip(phase, rows):
            phase_grades[(mindset, card["persona_id"], card["paper_id"])] = row

    for i, row in enumerate(labels):
        key = (row["mindset"], row["persona_id"], row["arxiv_id"])
        src = phase_grades.get(key)
        if src is None or src["grade"] != row["grade"] or src["reason"] != row["reason"]:
            problems.append(f"label {i} does not match collector file")
        if row["arxiv_id"] not in snap_ids:
            problems.append(f"label {i} not in snapshot")
        if row["arxiv_id"] not in row["reason"]:
            problems.append(f"label {i} reason missing id")
    units = {(r["persona_id"], r["arxiv_id"]) for r in labels}
    if len(units) != 71:
        problems.append(f"units {len(units)}")
    print(f"phase A labels {len(labels)} units {len(units)} grade_counts {dict(Counter(r['grade'] for r in labels))}")
    print(f"problems {len(problems)}")
    for problem in problems:
        print(f"  {problem}")
    ok = not problems and len(excluded) <= 1 and not canary_fail
    print("verdict_inputs_ok" if ok else "verdict_inputs_BROKEN")
    # This script does not confirm the unit. Verdict does.
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
