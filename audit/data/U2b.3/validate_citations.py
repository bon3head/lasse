"""U2b.3 citation validator.

Must-pass (PLAN v1.3): every persona judgment cites a real arXiv ID.

A cite is real when arXiv returns a record for the ID AND that record's title
matches the title the run already holds for the ID (the persona seed table or
the snapshot card). The title check exists because 60 snapshot cards carry IDs
2401.10000-10059 whose arXiv records are unrelated papers.

Usage:
  python3 validate_citations.py                # offline, against arxiv_registry.json
  python3 validate_citations.py --refresh      # re-fetch titles from export.arxiv.org first
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET  # nosec B405: parses arXiv's own Atom feed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PERSONAS = ROOT / "audit/phase1/U2B3_PERSONAS.builder.md"
SNAPSHOT = ROOT / "mvp/meta-ai-v0/impl/u2b_headless/fixtures/frozen_snapshot.json"
REGISTRY = HERE / "arxiv_registry.json"
SLATES = HERE / "slates.jsonl"
JUDGMENTS = HERE / "judgments.jsonl"

ARXIV_ID = re.compile(r"^\d{2}(0[1-9]|1[0-2])\.\d{4,5}$")
ATOM = "{http://www.w3.org/2005/Atom}"
DECISIONS = frozenset({"save", "skip"})


def norm(title: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9.]+", " ", title.lower()).split())


def titles_match(known: str, live: str) -> bool:
    k, lv = norm(known), norm(live)
    return bool(k) and (k == lv or k in lv)


def persona_seeds(path: Path = PERSONAS) -> dict[str, dict[str, str]]:
    seeds: dict[str, dict[str, str]] = {}
    current = None
    for line in path.read_text().splitlines():
        head = re.match(r"^## (P\d+)\b", line)
        if head:
            current = head.group(1)
            seeds[current] = {}
            continue
        row = re.match(r"^\|\s*(\d{4}\.\d{4,5})\s*\|\s*(.+?)\s*\|$", line)
        if row and current:
            seeds[current][row.group(1)] = row.group(2)
    return seeds


def snapshot_titles(path: Path = SNAPSHOT) -> dict[str, str]:
    return {p["paper_id"]: p["title"] for p in json.loads(path.read_text())["papers"]}


def fetch_titles(ids: list[str]) -> dict[str, str]:
    url = "https://export.arxiv.org/api/query?id_list=" + ",".join(ids) + f"&max_results={len(ids)}"
    if not url.startswith("https://"):
        raise ValueError(url)
    with urllib.request.urlopen(url, timeout=60) as resp:  # nosec B310: https asserted above
        root = ET.fromstring(resp.read())  # nosec B314: trusted arXiv endpoint
    out: dict[str, str] = {}
    for entry in root.findall(f"{ATOM}entry"):
        abs_id = entry.findtext(f"{ATOM}id", "").rsplit("/abs/", 1)[-1]
        title = " ".join(entry.findtext(f"{ATOM}title", "").split())
        out[re.sub(r"v\d+$", "", abs_id)] = title
    time.sleep(3.0)
    return out


def refresh_registry(ids: set[str], path: Path = REGISTRY) -> dict[str, str]:
    ordered = sorted(ids)
    registry: dict[str, str] = {}
    for i in range(0, len(ordered), 100):
        registry.update(fetch_titles(ordered[i : i + 100]))
    path.write_text(json.dumps(registry, indent=1, sort_keys=True) + "\n")
    return registry


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def validate(
    slates: list[dict],
    judgments: list[dict],
    seeds: dict[str, dict[str, str]],
    cards: dict[str, str],
    registry: dict[str, str],
) -> list[str]:
    """Return one error string per violation; empty means every judgment passes."""
    errors: list[str] = []
    shown = {(s["persona"], s["round"], pid) for s in slates for pid in s["cards"]}
    judged: set[tuple] = set()
    for n, j in enumerate(judgments):
        where = f"judgment {n} ({j.get('persona')} r{j.get('round')} {j.get('paper_id')})"
        key = (j.get("persona"), j.get("round"), j.get("paper_id"))
        if key not in shown:
            errors.append(f"{where}: card was never shown in that slate")
        if key in judged:
            errors.append(f"{where}: duplicate judgment")
        judged.add(key)
        if j.get("decision") not in DECISIONS:
            errors.append(f"{where}: decision must be one of {sorted(DECISIONS)}")
        if not str(j.get("reason", "")).strip():
            errors.append(f"{where}: empty reason")
        cites = j.get("cites") or []
        if not cites:
            errors.append(f"{where}: no arXiv citation")
        own_seeds = seeds.get(j.get("persona"), {})
        for cid in cites:
            if not ARXIV_ID.match(str(cid)):
                errors.append(f"{where}: {cid!r} is not an arXiv ID")
                continue
            known = own_seeds.get(cid) or (cards.get(cid) if cid == j.get("paper_id") else None)
            if known is None:
                errors.append(f"{where}: {cid} is neither a seed of {j.get('persona')} nor the judged card")
                continue
            live = registry.get(cid)
            if live is None:
                errors.append(f"{where}: {cid} has no arXiv record")
            elif not titles_match(known, live):
                errors.append(f"{where}: {cid} title {known!r} does not match arXiv {live!r}")
    for key in sorted(shown - judged):
        errors.append(f"card {key[2]} shown to {key[0]} r{key[1]} has no judgment")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-fetch titles from arXiv before validating")
    ap.add_argument("--slates", type=Path, default=SLATES)
    ap.add_argument("--judgments", type=Path, default=JUDGMENTS)
    args = ap.parse_args()
    seeds, cards = persona_seeds(), snapshot_titles()
    if args.refresh:
        registry = refresh_registry({i for s in seeds.values() for i in s} | set(cards))
    else:
        registry = json.loads(REGISTRY.read_text())
    judgments = read_jsonl(args.judgments)
    errors = validate(read_jsonl(args.slates), judgments, seeds, cards, registry)
    for e in errors:
        print("FAIL", e)
    print(f"judgments={len(judgments)} errors={len(errors)} verdict={'PASS' if not errors else 'FAIL'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
