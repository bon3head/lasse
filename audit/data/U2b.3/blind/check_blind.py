"""U2b.3 iteration-2 citation check for the blind-stream judgments.

Reuses the locked iteration-1 validator's title rule without editing it. Every
judgment line must match the stream card at the same position, and its reason
must name at least one arXiv ID. Each named ID must be one of that stream's
prior saves, or the judged card itself, and its live arXiv title must match.

  python3 check_blind.py --streams DIR [--refresh]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from validate_citations import fetch_titles, read_jsonl, titles_match  # noqa: E402

REGISTRY = HERE / "arxiv_registry.json"
JUDGMENTS = HERE / "judgments.jsonl"
ORDER = HERE / "stream_order.txt"
ID_IN_TEXT = re.compile(r"(?<![\d.])(\d{2}(?:0[1-9]|1[0-2])\.\d{4,5})(?![\d])")
DECISIONS = frozenset({"save", "skip"})


def load_streams(stream_dir: Path, order: list[str]) -> list[dict]:
    return [json.loads((stream_dir / f"{sid}.json").read_text()) for sid in order]


def expected_rows(streams: list[dict]) -> list[tuple[str, dict, dict[str, str]]]:
    rows = []
    for s in streams:
        saves = {p["paper_id"]: p["title"] for p in s["prior_saves"]}
        rows.extend((s["stream_id"], card, saves) for card in s["cards"])
    return rows


def check(streams: list[dict], judgments: list[dict], registry: dict[str, str]) -> list[str]:
    errors: list[str] = []
    rows = expected_rows(streams)
    if len(judgments) != len(rows):
        errors.append(f"expected {len(rows)} judgments in stream order, got {len(judgments)}")
    for n, (j, (sid, card, saves)) in enumerate(zip(judgments, rows)):
        where = f"line {n + 1} ({sid} {card['paper_id']})"
        if j.get("stream_id") != sid or j.get("paper_id") != card["paper_id"]:
            errors.append(f"{where}: got {j.get('stream_id')} {j.get('paper_id')}, order or identity differs")
            continue
        if j.get("decision") not in DECISIONS:
            errors.append(f"{where}: decision must be one of {sorted(DECISIONS)}")
        reason = str(j.get("reason", "")).strip()
        cited = ID_IN_TEXT.findall(reason)
        if not cited:
            errors.append(f"{where}: reason cites no arXiv ID")
        for cid in cited:
            known = saves.get(cid) or (card["title"] if cid == card["paper_id"] else None)
            if known is None:
                errors.append(f"{where}: {cid} is neither a prior save of this stream nor the judged card")
            elif cid not in registry:
                errors.append(f"{where}: {cid} has no arXiv record")
            elif not titles_match(known, registry[cid]):
                errors.append(f"{where}: {cid} title {known!r} does not match arXiv {registry[cid]!r}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--streams", type=Path, required=True, help="directory holding the extracted <stream_id>.json files")
    ap.add_argument("--refresh", action="store_true", help="re-fetch titles from arXiv before checking")
    args = ap.parse_args()
    streams = load_streams(args.streams, ORDER.read_text().split())
    if args.refresh:
        ids = sorted({c["paper_id"] for s in streams for c in s["cards"]} | {p["paper_id"] for s in streams for p in s["prior_saves"]})
        registry: dict[str, str] = {}
        for i in range(0, len(ids), 100):
            registry.update(fetch_titles(ids[i : i + 100]))
        REGISTRY.write_text(json.dumps(registry, indent=1, sort_keys=True) + "\n")
    registry = json.loads(REGISTRY.read_text())
    judgments = read_jsonl(JUDGMENTS)
    errors = check(streams, judgments, registry)
    for e in errors:
        print("FAIL", e)
    print(f"judgments={len(judgments)} errors={len(errors)} verdict={'PASS' if not errors else 'FAIL'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
