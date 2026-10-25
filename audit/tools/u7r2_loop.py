"""U7 redo persona loop over the running Lasse API (PLAN v1.22a f3c7c8c3).

  python3 audit/tools/u7r2_loop.py db                  # frozen pool.json -> /tmp/u7r2/app.sqlite3
  python3 -m impl.backend --skip-ingest --db /tmp/u7r2/app.sqlite3 --port 8077 --recommender v2 \
      --now 2026-10-13T00:00:00+00:00
  python3 audit/tools/u7r2_loop.py deal --round R [--persona P]    # GET /api/feed per unit -> served.jsonl
  python3 audit/tools/u7r2_loop.py deck --round R [--persona P]    # persona input files in /tmp/u7r2
  python3 audit/tools/u7r2_loop.py swipe --round R --persona P --actions FILE   # POST /api/feedback per card
  python3 audit/tools/u7r2_loop.py cards               # served + swipes -> U7r2_served_cards.jsonl (the judge's file)
  python3 audit/tools/u7r2_loop.py replay              # rebuild every served slate in-process; exit 1 on drift
  python3 audit/tools/u7r2_loop.py metrics             # hits per round, explore hits, bootstrap lower bound

Persona prompts are the stripped bundle files in audit/data/U7r2/prompts (bundle sha256 ff61efa4). The pool is
the frozen U7 pool (sha256 427d8373), which holds none of the 30 persona seeds, so no held-out paper can be served.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mvp/meta-ai-v0"))

from impl.backend.pipeline import Card, Feed, PaperStore  # noqa: E402

DATA = ROOT / "audit/data/U7r2"
POOL = ROOT / "audit/data/U7/pool.json"
PROMPTS = DATA / "prompts"
SERVED = DATA / "served.jsonl"
ACTIONS = DATA / "actions.jsonl"
CARDS = ROOT / "audit/data/U7r2_served_cards.jsonl"
WORK = Path("/tmp/u7r2")
DB = WORK / "app.sqlite3"
API = "http://127.0.0.1:8077"

NOW = datetime(2026, 10, 13, tzinfo=timezone.utc)
PERSONAS = ["P1", "P2", "P3", "P4", "P5"]
RUN_SEEDS = [1, 2, 3]
SERVED_K = 8
ABSTRACT_CHARS = 350
SIGNALS = {"like", "save", "dislike"}
HIT = {"like", "save"}
BOOT_SEED = 20261013
BOOT_N = 10_000


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def append_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as out:
        for row in rows:
            out.write(json.dumps(row, sort_keys=True) + "\n")


def prompt(persona: str) -> str:
    return (PROMPTS / f"{persona}.txt").read_text()


def visible_seed_ids() -> set[str]:
    return {i for p in PERSONAS for i in re.findall(r"^\| (\d{4}\.\d{4,5}) \|", prompt(p), re.M)}


def unit_user(persona: str, s: int) -> str:
    return f"U7r2-{persona}-s{s}"


def slate_seed(persona: str, s: int, rnd: int) -> int:
    return 1000 * s + 10 * int(persona[1:]) + rnd


def pool_cards() -> list[Card]:
    return [Card.from_json(json.dumps(c)) for c in json.loads(POOL.read_text())["cards"]]


def http_json(url: str, body: dict | None = None) -> dict:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:  # nosec B310: fixed local http API
        return json.loads(resp.read())


def key(r: dict) -> tuple:
    return r["round"], r["persona"], r["unit"]


def cmd_db() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    DB.unlink(missing_ok=True)
    PaperStore(str(DB)).upsert(pool_cards())
    print(f"db={DB} papers={len(pool_cards())} pool_sha256={sha256_bytes(POOL.read_bytes())}")


def cmd_deal(rnd: int, personas: list[str], recommender: str) -> None:
    seeds = visible_seed_ids()
    served = read_jsonl(SERVED)
    acted = {(r["round"], r["persona"]) for r in read_jsonl(ACTIONS)}
    for p in personas:
        if any(r["round"] == rnd and r["persona"] == p for r in served):
            raise SystemExit(f"{p} round {rnd} already dealt")
        if rnd > 1 and (rnd - 1, p) not in acted:
            raise SystemExit(f"{p} round {rnd - 1} has no swipes yet")
    rows = []
    for p in personas:
        for s in RUN_SEEDS:
            cards = http_json(f"{API}/api/feed?user={unit_user(p, s)}&seed={slate_seed(p, s, rnd)}")["cards"][:SERVED_K]
            if seeds & {c["arxiv_id"] for c in cards}:
                raise SystemExit("VOID: a persona seed was served")
            rows.append({"round": rnd, "persona": p, "unit": f"s{s}", "seed": slate_seed(p, s, rnd),
                         "recommender": recommender,
                         "cards": [{"rank": i + 1, "arxiv_id": c["arxiv_id"], "slot": c["slot"], "score": c["score"]}
                                   for i, c in enumerate(cards)]})
    append_jsonl(SERVED, rows)
    print(f"round={rnd} personas={','.join(personas)} served_units={len(rows)}")


def cmd_deck(rnd: int, personas: list[str]) -> None:
    """Persona input: the locked bundle prompt, then each unit's 8 ids and one shared card list (abstracts cut)."""
    pool = {c.arxiv_id: c for c in pool_cards()}
    WORK.mkdir(parents=True, exist_ok=True)
    for p in personas:
        units = {r["unit"]: [c["arxiv_id"] for c in r["cards"]] for r in read_jsonl(SERVED)
                 if r["round"] == rnd and r["persona"] == p}
        cards = {i: {"title": pool[i].title, "abstract": pool[i].abstract[:ABSTRACT_CHARS]}
                 for i in sorted({i for ids in units.values() for i in ids})}
        (WORK / f"persona_{p}_r{rnd}.txt").write_text(
            prompt(p) + f"\nRound {rnd} decks (each session lists its 8 arXiv ids; card text is shared):\n"
            + json.dumps({"decks": units, "cards": cards}, indent=1) + "\n")
        print(f"{p} round={rnd} bytes={(WORK / f'persona_{p}_r{rnd}.txt').stat().st_size}")


def cmd_swipe(rnd: int, persona: str, actions_file: Path) -> None:
    actions = json.loads(actions_file.read_text())
    served = {r["unit"]: [c["arxiv_id"] for c in r["cards"]] for r in read_jsonl(SERVED)
              if r["round"] == rnd and r["persona"] == persona}
    if set(actions) != set(served):
        raise SystemExit(f"units {sorted(actions)} != served {sorted(served)}")
    rows = []
    for unit, ids in sorted(served.items()):
        got = actions[unit]
        if set(got) != set(ids) or not set(got.values()) <= SIGNALS:
            raise SystemExit(f"{persona} {unit}: actions must cover exactly the 8 served cards with {sorted(SIGNALS)}")
        for arxiv_id in ids:
            http_json(f"{API}/api/feedback", {"user": f"U7r2-{persona}-{unit}", "arxiv_id": arxiv_id, "signal": got[arxiv_id]})
        rows.append({"round": rnd, "persona": persona, "unit": unit, "actions": {i: got[i] for i in ids},
                     "prompt_sha256": sha256_bytes((PROMPTS / f"{persona}.txt").read_bytes())})
    append_jsonl(ACTIONS, rows)
    print(f"{persona} round={rnd} units={len(rows)}")


def cmd_cards() -> None:
    """One file, one row per served card per persona per round: the whole input for the separate judge."""
    pool = {c.arxiv_id: c for c in pool_cards()}
    actions = {key(r): r for r in read_jsonl(ACTIONS)}
    out = []
    for s in read_jsonl(SERVED):
        a = actions.get(key(s))
        if a is None:
            continue
        for c in s["cards"]:
            card = pool[c["arxiv_id"]]
            out.append({"round": s["round"], "persona": s["persona"], "unit": s["unit"], "rank": c["rank"],
                        "slot": c["slot"], "arxiv_id": c["arxiv_id"], "title": card.title, "abstract": card.abstract,
                        "swipe": a["actions"][c["arxiv_id"]], "persona_prompt_sha256": a["prompt_sha256"]})
    out.sort(key=lambda r: (r["round"], r["persona"], r["unit"], r["rank"]))
    CARDS.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in out))
    print(f"rows={len(out)} path={CARDS.relative_to(ROOT)} sha256={sha256_bytes(CARDS.read_bytes())}")


def cmd_replay() -> int:
    store = PaperStore(":memory:")
    store.upsert(pool_cards())
    actions = {key(r): r["actions"] for r in read_jsonl(ACTIONS)}
    served = read_jsonl(SERVED)
    drift = 0
    for s in served:
        user = f"replay-{s['persona']}-{s['unit']}-r{s['round']}"
        for r in range(1, s["round"]):
            for arxiv_id, signal in actions[(r, s["persona"], s["unit"])].items():
                store.add_event(user, arxiv_id, signal)
        rebuilt = [c["arxiv_id"] for c in Feed(store, now=lambda: NOW, recommender=s["recommender"])
                   .slate(user, s["seed"])[:SERVED_K]]
        if rebuilt != [c["arxiv_id"] for c in s["cards"]]:
            drift += 1
            print(f"DRIFT {key(s)}")
    print(f"slates={len(served)} drift={drift} verdict={'PASS' if not drift else 'FAIL'}")
    return 1 if drift else 0


def bootstrap_lb(d: list[float]) -> float:
    rng = np.random.default_rng(BOOT_SEED)
    arr = np.asarray(d)
    return float(np.quantile(arr[rng.integers(0, len(arr), size=(BOOT_N, len(arr)))].mean(axis=1), 0.05))


def cmd_metrics() -> None:
    served = {key(r): r for r in read_jsonl(SERVED)}
    acted = read_jsonl(ACTIONS)
    rounds = sorted({r["round"] for r in acted})
    hits = {key(r): sum(v in HIT for v in r["actions"].values()) for r in acted}
    explore = {rnd: [0, 0] for rnd in rounds}
    for r in acted:
        for c in served[key(r)]["cards"]:
            if c["slot"] == "explore":
                explore[r["round"]][0] += r["actions"][c["arxiv_id"]] in HIT
                explore[r["round"]][1] += 1
    result = {
        "right_rate_by_round": {str(rr): round(sum(h for k, h in hits.items() if k[0] == rr)
                                               / (SERVED_K * sum(k[0] == rr for k in hits)), 4) for rr in rounds},
        "right_rate_by_persona_round": {p: {str(rr): round(sum(h for k, h in hits.items() if k[0] == rr and k[1] == p)
                                                           / (SERVED_K * RUN_SEEDS.__len__()), 4)
                                            for rr in rounds if any(k[0] == rr and k[1] == p for k in hits)}
                                        for p in PERSONAS},
        "explore_hits_by_round": {str(rr): f"{h}/{n}" for rr, (h, n) in explore.items()},
        "all_hit_every_round": [p for p in PERSONAS
                                if all(h == SERVED_K for k, h in hits.items() if k[1] == p) and any(k[1] == p for k in hits)],
    }
    if len(rounds) >= 2:
        first, last = rounds[0], rounds[-1]
        d = [(hits[(last, k[1], k[2])] - h) / SERVED_K for k, h in hits.items() if k[0] == first and (last, k[1], k[2]) in hits]
        result["last_minus_first"] = {"units": len(d), "mean_d": round(float(np.mean(d)), 4),
                                      "lb95_one_sided": round(bootstrap_lb(d), 4), "resamples": BOOT_N, "seed": BOOT_SEED}
    print(json.dumps(result, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("db", "cards", "replay", "metrics"):
        sub.add_parser(name)
    deal = sub.add_parser("deal")
    deal.add_argument("--round", type=int, required=True)
    deal.add_argument("--recommender", default="v2")
    deal.add_argument("--persona", action="append", choices=PERSONAS)
    deck = sub.add_parser("deck")
    deck.add_argument("--round", type=int, required=True)
    deck.add_argument("--persona", action="append", choices=PERSONAS)
    swipe = sub.add_parser("swipe")
    swipe.add_argument("--round", type=int, required=True)
    swipe.add_argument("--persona", required=True, choices=PERSONAS)
    swipe.add_argument("--actions", type=Path, required=True)
    args = ap.parse_args()
    if args.cmd == "deal":
        cmd_deal(args.round, args.persona or PERSONAS, args.recommender)
    elif args.cmd == "deck":
        cmd_deck(args.round, args.persona or PERSONAS)
    elif args.cmd == "swipe":
        cmd_swipe(args.round, args.persona, args.actions)
    elif args.cmd == "replay":
        return cmd_replay()
    else:
        {"db": cmd_db, "cards": cmd_cards, "metrics": cmd_metrics}[args.cmd]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
