"""U2b.3 persona swipe driver over the U2b.1 headless copy.

Slates are a pure function of (persona seeds, judgments so far, seed), so
`replay` rebuilds every slate from judgments.jsonl and diffs it against
slates.jsonl.

  python3 swipe.py next --round N      # append round-N slates, print persona-visible cards
  python3 swipe.py replay              # determinism check; exit 1 on any drift
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from validate_citations import JUDGMENTS, ROOT, SLATES, persona_seeds, read_jsonl

sys.path.insert(0, str(ROOT / "mvp/meta-ai-v0"))

from impl.u2b_headless.scoring_loop import Paper, TfidfPaperVectorizer, UserProfile, ranked_slate  # noqa: E402
from impl.u2b_headless.snapshot import load_frozen_snapshot  # noqa: E402

CARD_FIELDS = ("paper_id", "title", "abstract", "tags", "code_url", "license")


class Swipe:
    @staticmethod
    def slate(persona: str, rnd: int, judgments: list[dict]) -> list[Paper]:
        snap = load_frozen_snapshot(paper_cls=Paper)
        by_id = snap.paper_by_id()
        vectorizer = TfidfPaperVectorizer().fit(snap.papers)
        dim = vectorizer.transform(snap.papers[:1]).shape[1]
        profile = UserProfile(dim=dim, vectorizer=vectorizer)
        seeds = persona_seeds()[persona]
        for pid, title in seeds.items():
            profile.record(by_id.get(pid) or Paper(paper_id=pid, title=title, abstract=""), "save")
        seen = set(seeds)
        for j in judgments:
            if j["persona"] == persona and j["round"] < rnd:
                profile.record(by_id[j["paper_id"]], j["decision"])
                seen.add(j["paper_id"])
        candidates = [p for p in snap.papers if p.paper_id not in seen]
        seed = 100 * int(persona[1:]) + rnd
        return [p for p, _, _ in ranked_slate(profile, candidates, seed=seed, now=snap.now)]

    @staticmethod
    def card(p: Paper) -> dict:
        return {f: getattr(p, f) for f in CARD_FIELDS}

    @staticmethod
    def next_round(rnd: int) -> None:
        judgments = read_jsonl(JUDGMENTS) if JUDGMENTS.exists() else []
        with SLATES.open("a") as out:
            for persona in sorted(persona_seeds()):
                cards = Swipe.slate(persona, rnd, judgments)
                out.write(json.dumps({"persona": persona, "round": rnd, "cards": [p.paper_id for p in cards]}) + "\n")
                print(json.dumps({"persona": persona, "round": rnd, "cards": [Swipe.card(p) for p in cards]}))

    @staticmethod
    def replay() -> int:
        judgments = read_jsonl(JUDGMENTS)
        drift = 0
        for s in read_jsonl(SLATES):
            rebuilt = [p.paper_id for p in Swipe.slate(s["persona"], s["round"], judgments)]
            if rebuilt != s["cards"]:
                drift += 1
                print(f"DRIFT {s['persona']} r{s['round']}: logged {s['cards']} rebuilt {rebuilt}")
        print(f"slates={len(read_jsonl(SLATES))} drift={drift} verdict={'PASS' if not drift else 'FAIL'}")
        return 1 if drift else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("next").add_argument("--round", type=int, required=True)
    sub.add_parser("replay")
    args = ap.parse_args()
    if args.cmd == "next":
        Swipe.next_round(args.round)
        return 0
    return Swipe.replay()


if __name__ == "__main__":
    sys.exit(main())
