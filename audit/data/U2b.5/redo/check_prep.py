"""Verify the U2b.5 redo lock. Does not label.

  python3 audit/data/U2b.5/redo/check_prep.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
REDO = ROOT / "audit" / "data" / "U2b.5" / "redo"
MANIFEST = REDO / "lock_manifest.json"
MINDSETS = ("M1", "M2", "M3", "M4", "M5")
BANNED_KEYS = {"grade", "label", "labels", "expected", "max_grade", "basis", "bucket", "source"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    manifest_bytes = MANIFEST.read_bytes()
    manifest = json.loads(manifest_bytes)
    problems: list[str] = []
    files = manifest["files"]
    for rel, digest in files.items():
        path = ROOT / rel
        if not path.exists():
            problems.append(f"missing {rel}")
            continue
        got = sha256(path)
        if got != digest:
            problems.append(f"hash mismatch {rel}")
    if "audit/data/U2b.5/redo/lock_manifest.json" in files:
        problems.append("manifest hashes itself")

    shape = manifest["shape"]
    cards = list((REDO / "cards").glob("*.json"))
    packets = [REDO / "packets" / f"{mind}.json" for mind in MINDSETS]
    if len(cards) != shape["cards"]:
        problems.append(f"card files {len(cards)} != {shape['cards']}")
    if shape["labels_if_each_collector_grades_every_card"] < shape["label_floor_plan_151"]:
        problems.append("label count under floor")
    if shape["label_floor_plan_151"] != 355:
        problems.append("floor is not 355")

    per = {}
    for path in cards:
        card = json.loads(path.read_text())
        if set(card) & BANNED_KEYS:
            problems.append(f"{path.name} has a grade field")
        if not card.get("title") or not card.get("abstract") or not card.get("paper_id"):
            problems.append(f"{path.name} missing live text")
        per[card["persona_id"]] = per.get(card["persona_id"], 0) + 1
        rel = f"audit/data/U2b.5/redo/cards/{path.name}"
        if rel not in files:
            problems.append(f"card not in manifest {rel}")
    if per != shape["cards_per_persona"]:
        problems.append(f"per persona {per} != {shape['cards_per_persona']}")

    for mind, path in zip(MINDSETS, packets):
        if not path.exists():
            problems.append(f"missing packet {mind}")
            continue
        packet = json.loads(path.read_text())
        if packet["mindset"]["id"] != mind:
            problems.append(f"{mind} mindset id mismatch")
        header = json.dumps({"mindset": packet["mindset"], "output_instructions": packet["output_instructions"]})
        for other in MINDSETS:
            if other != mind and other in header:
                problems.append(f"{mind} header mentions {other}")
        if "sealed" in header or "gold_key" in header or "max_grade" in header:
            problems.append(f"{mind} header points at the sealed key")
        if len(packet["cards"]) != shape["cards"]:
            problems.append(f"{mind} cards {len(packet['cards'])}")
        if len(packet["gold_set"]) != 25 or len(packet["canary"]) != 10:
            problems.append(f"{mind} gold/canary size")
        for group in ("cards", "gold_set", "canary"):
            for item in packet[group]:
                if set(item) & BANNED_KEYS:
                    problems.append(f"{mind} {group} has a grade field")
                    break
        rel = f"audit/data/U2b.5/redo/packets/{mind}.json"
        if rel not in files or files[rel] != sha256(path):
            problems.append(f"packet hash not locked {mind}")

    out_dir = REDO / "out"
    if out_dir.exists() and any(out_dir.glob("*.jsonl")):
        problems.append("label files exist; prep must not label")

    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    print(f"manifest_sha256 {manifest_sha}")
    print(f"cards {shape['cards']} per_persona {json.dumps(shape['cards_per_persona'], sort_keys=True)}")
    print(f"on_topic {json.dumps(shape['on_topic_per_persona'], sort_keys=True)}")
    print(f"labels_if_collected {shape['labels_if_each_collector_grades_every_card']} floor {shape['label_floor_plan_151']}")
    print(f"locked_files {len(files)} card_files {len(cards)} packets {len(packets)}")
    print(f"collection {manifest['collection']}")
    if problems:
        print(f"problems {len(problems)}")
        for line in problems:
            print(f"PROBLEM {line}")
        raise SystemExit(1)
    print("problems 0")
    print("prep check passed")


if __name__ == "__main__":
    main()
