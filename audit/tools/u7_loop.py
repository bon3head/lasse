"""U7 persona loop (PLAN v1.22a f3c7c8c3) over the running Lasse API.

  python3 audit/tools/u7_loop.py pool                  # live HF Papers pull -> audit/data/U7/pool.json (frozen)
  python3 audit/tools/u7_loop.py db                    # pool.json -> /tmp/u7/app.sqlite3, the app DB
  python3 -m impl.backend --skip-ingest --db /tmp/u7/app.sqlite3 --port 8077 --recommender v2 --now 2026-10-13T00:00:00+00:00
  python3 audit/tools/u7_loop.py prompts               # lock persona prompts -> audit/data/U7/prompts/*.txt
  python3 audit/tools/u7_loop.py deal --round R        # GET /api/feed per unit, top 8 -> served.jsonl, persona decks
  python3 audit/tools/u7_loop.py swipe --round R --persona P --actions FILE   # POST /api/feedback per action
  python3 audit/tools/u7_loop.py rounds                # served + actions (+ relayed judge marks) -> U7_rounds.jsonl
  python3 audit/tools/u7_loop.py replay                # rebuild every served slate in-process; exit 1 on drift
  python3 audit/tools/u7_loop.py metrics               # right rate, bootstrap LB, ordering check, harness numbers

Every persona seed (all 6 per persona) is kept out of the pool, so no sealed hold-out paper can be served
whichever 2 Verdict seals. Seeds are not recorded as prior saves either: the builder cannot strip H_p, so the
profile is the swipe log alone and Verdict can inject H_p at evaluation.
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
APP = ROOT / "mvp/meta-ai-v0"
sys.path.insert(0, str(APP))

from impl.backend.pipeline import Card, Feed, HfPapers, PaperStore, https_fetch  # noqa: E402
from impl.recommender.recommender import (  # noqa: E402
    RECOMMENDERS, RankingMetrics, TfidfPaperVectorizer, UserProfile,
)

DATA = ROOT / "audit/data/U7"
POOL = DATA / "pool.json"
SERVED = DATA / "served.jsonl"
ACTIONS = DATA / "actions.jsonl"
JUDGE = DATA / "judge_marks.jsonl"
PROMPTS = DATA / "prompts"
ROUNDS = ROOT / "audit/data/U7_rounds.jsonl"
PERSONAS_MD = ROOT / "audit/phase1/U2B3_PERSONAS.builder.md"
WORK = Path("/tmp/u7")
DB = WORK / "app.sqlite3"
API = "http://127.0.0.1:8077"

POOL_DATES = [f"2026-10-{d:02d}" for d in range(6, 13)]
NOW = datetime(2026, 10, 13, tzinfo=timezone.utc)
PERSONAS = ["P1", "P2", "P3", "P4", "P5"]
RUN_SEEDS = [1, 2, 3]
SERVED_K = 8
SIGNALS = {"like", "save", "dislike"}
HIT = {"like", "save"}
BOOT_SEED = 20261013
BOOT_N = 10_000

INSTRUCTIONS = """You are the researcher described below, using Lasse, a paper-swipe app.

{persona}

Each round you get one or more decks of 8 paper cards, one deck per independent session (s1, s2, s3).
Swipe every card the way this researcher naturally would: "save" (want to keep and reuse it),
"like" (interesting, swipe right) or "dislike" (not for me, swipe left). Decide on the card text alone.
Do not open files, run commands or use any tool. Reply with JSON only, shaped
{{"s1": {{"<arxiv_id>": "like|save|dislike", ...}}, "s2": {{...}}, "s3": {{...}}}}
"""


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def append_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as out:
        for row in rows:
            out.write(json.dumps(row, sort_keys=True) + "\n")


def persona_sections() -> dict[str, str]:
    text = PERSONAS_MD.read_text()
    return {m.group(1): m.group(0).strip() for m in re.finditer(r"^## (P\d) .*?(?=^## |\Z)", text, re.M | re.S)}


def persona_seed_ids() -> set[str]:
    return set(re.findall(r"^\| (\d{4}\.\d{4,5}) \|", PERSONAS_MD.read_text(), re.M))


def unit_user(persona: str, s: int) -> str:
    return f"U7-{persona}-s{s}"


def slate_seed(persona: str, s: int, rnd: int) -> int:
    return 1000 * s + 10 * int(persona[1:]) + rnd


def pool_cards() -> list[Card]:
    return [Card.from_json(json.dumps(c)) for c in json.loads(POOL.read_text())["cards"]]


def cmd_pool() -> None:
    seeds = persona_seed_ids()
    found: dict[str, Card] = {}
    for date in POOL_DATES:
        fetch = lambda url, headers=None, d=date: https_fetch(url.replace("?limit=", f"?date={d}&limit="), headers)  # noqa: E731
        for card, _ in HfPapers.daily(fetch, 100):
            if card.arxiv_id not in seeds and card.abstract:
                found.setdefault(card.arxiv_id, card)
    cards = [found[k].__dict__ | {"abs_url": found[k].abs_url} for k in sorted(found)]
    payload = {"source": "https://huggingface.co/api/daily_papers", "dates": POOL_DATES,
               "pulled_at": datetime.now(timezone.utc).isoformat(), "excluded_persona_seeds": len(seeds), "cards": cards}
    DATA.mkdir(parents=True, exist_ok=True)
    POOL.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    print(f"pool={len(cards)} sha256={sha256_bytes(POOL.read_bytes())}")


def cmd_db() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    DB.unlink(missing_ok=True)
    PaperStore(str(DB)).upsert(pool_cards())
    print(f"db={DB} papers={len(pool_cards())}")


def prompt_text(persona: str) -> str:
    return INSTRUCTIONS.format(persona=persona_sections()[persona])


def cmd_prompts() -> None:
    PROMPTS.mkdir(parents=True, exist_ok=True)
    for p in PERSONAS:
        path = PROMPTS / f"{p}.txt"
        if path.exists() and path.read_text() != prompt_text(p):
            raise SystemExit(f"VOID: locked prompt {path} would change")
        path.write_text(prompt_text(p))
        print(f"{p} sha256={sha256_bytes(path.read_bytes())}")


def http_json(url: str, body: dict | None = None) -> dict:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:  # nosec B310: fixed local http API
        return json.loads(resp.read())


def cmd_deal(rnd: int, recommender: str, personas: list[str]) -> None:
    seeds = persona_seed_ids()
    served = read_jsonl(SERVED)
    acted = {(r["round"], r["persona"]) for r in read_jsonl(ACTIONS)}
    for p in personas:
        if any(r["round"] == rnd and r["persona"] == p for r in served):
            raise SystemExit(f"{p} round {rnd} already dealt")
        if rnd > 1 and (rnd - 1, p) not in acted:
            raise SystemExit(f"{p} round {rnd - 1} has no swipes yet")
    rows = []
    for p in personas:
        deck = {}
        for s in RUN_SEEDS:
            feed = http_json(f"{API}/api/feed?user={unit_user(p, s)}&seed={slate_seed(p, s, rnd)}")
            cards = feed["cards"][:SERVED_K]
            if seeds & {c["arxiv_id"] for c in cards}:
                raise SystemExit("VOID: a persona seed was served")
            rows.append({"round": rnd, "persona": p, "unit": f"s{s}", "seed": slate_seed(p, s, rnd),
                         "recommender": recommender,
                         "cards": [{"rank": i + 1, "arxiv_id": c["arxiv_id"], "slot": c["slot"], "score": c["score"]}
                                   for i, c in enumerate(cards)]})
            deck[f"s{s}"] = [{"arxiv_id": c["arxiv_id"], "title": c["title"], "abstract": c["abstract"]} for c in cards]
        (WORK / f"persona_{p}_r{rnd}.txt").write_text(
            (PROMPTS / f"{p}.txt").read_text() + f"\nRound {rnd} decks:\n" + json.dumps(deck, indent=1) + "\n")
    append_jsonl(SERVED, rows)
    print(f"round={rnd} personas={','.join(personas)} served_units={len(rows)}")


def cmd_swipe(rnd: int, persona: str, actions_file: Path) -> None:
    if (PROMPTS / f"{persona}.txt").read_text() != prompt_text(persona):
        raise SystemExit("VOID: persona prompt changed")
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
        user = f"U7-{persona}-{unit}"
        for arxiv_id in ids:
            http_json(f"{API}/api/feedback", {"user": user, "arxiv_id": arxiv_id, "signal": got[arxiv_id]})
        rows.append({"round": rnd, "persona": persona, "unit": unit, "actions": {i: got[i] for i in ids},
                     "prompt_sha256": sha256_bytes((PROMPTS / f"{persona}.txt").read_bytes())})
    append_jsonl(ACTIONS, rows)
    print(f"{persona} round={rnd} units={len(rows)}")


def key(r: dict) -> tuple:
    return r["round"], r["persona"], r["unit"]


def cmd_rounds() -> None:
    actions = {key(r): r for r in read_jsonl(ACTIONS)}
    marks = {key(r): r for r in read_jsonl(JUDGE)}
    out = []
    for s in read_jsonl(SERVED):
        a = actions.get(key(s))
        if a is None:
            continue
        log = json.dumps(a["actions"], sort_keys=True).encode()
        hits = sum(v in HIT for v in a["actions"].values())
        judge = marks.get(key(s))
        out.append({**{k: s[k] for k in ("round", "persona", "unit", "seed", "recommender")},
                    "served_cards": s["cards"], "persona_actions": a["actions"],
                    "prompt_sha256": a["prompt_sha256"], "swipe_log_sha256": sha256_bytes(log),
                    "hits": hits, "right_rate": hits / SERVED_K,
                    "judge": judge["judge"] if judge else {"status": "pending relay"}})
    ROUNDS.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in out))
    print(f"rows={len(out)} sha256={sha256_bytes(ROUNDS.read_bytes())}")


def profile_for(papers: dict, events: list[tuple[str, str]]) -> tuple[UserProfile, set[str]]:
    vectorizer = TfidfPaperVectorizer().fit(list(papers.values()))
    profile = UserProfile(vectorizer.transform(list(papers.values())[:1]).shape[1], vectorizer=vectorizer)
    for arxiv_id, signal in events:
        profile.record(papers[arxiv_id], signal)
    return profile, {a for a, _ in events}


def cmd_replay() -> int:
    store = PaperStore(":memory:")
    store.upsert(pool_cards())
    actions = {key(r): r["actions"] for r in read_jsonl(ACTIONS)}
    drift = 0
    served = read_jsonl(SERVED)
    for s in served:
        user = f"replay-{s['persona']}-{s['unit']}-r{s['round']}"
        for r in range(1, s["round"]):
            for arxiv_id, signal in actions[(r, s["persona"], s["unit"])].items():
                store.add_event(user, arxiv_id, signal)
        feed = Feed(store, now=lambda: NOW, recommender=s["recommender"])
        rebuilt = [c["arxiv_id"] for c in feed.slate(user, s["seed"])[:SERVED_K]]
        if rebuilt != [c["arxiv_id"] for c in s["cards"]]:
            drift += 1
            print(f"DRIFT {key(s)}")
    print(f"slates={len(served)} drift={drift} verdict={'PASS' if not drift else 'FAIL'}")
    return 1 if drift else 0


def bootstrap_lb(d: list[float]) -> float:
    rng = np.random.default_rng(BOOT_SEED)
    arr = np.asarray(d)
    means = arr[rng.integers(0, len(arr), size=(BOOT_N, len(arr)))].mean(axis=1)
    return float(np.quantile(means, 0.05))


def ordering_ndcg(rows: list[dict], papers: dict) -> dict:
    """Harness-local split: train on rounds < R, re-rank round R's 8 served cards, relevance = round-R hits."""
    by_unit: dict[tuple, dict[int, dict]] = {}
    for r in rows:
        by_unit.setdefault((r["persona"], r["unit"]), {})[r["round"]] = r
    out = {v: [] for v in RECOMMENDERS}
    degenerate = 0
    for rounds in by_unit.values():
        last = max(rounds)
        if last < 2:
            continue
        events = [(a, sig) for rr in sorted(rounds) if rr < last for a, sig in rounds[rr]["persona_actions"].items()]
        held = rounds[last]
        relevant = [a for a, sig in held["persona_actions"].items() if sig in HIT]
        if not relevant or len(relevant) == SERVED_K:
            degenerate += 1
            continue
        profile, _ = profile_for(papers, events)
        candidates = [papers[c["arxiv_id"]] for c in held["served_cards"]]
        for v, fn in RECOMMENDERS.items():
            ranked = [p.paper_id for p, _, slot in fn(profile, candidates, seed=held["seed"], now=NOW)]
            out[v].append(RankingMetrics.ndcg_at_k(ranked, relevant, k=SERVED_K))
    return {"units": len(out["v1"]), "degenerate": degenerate,
            **{f"mean_ndcg8_{v}": round(float(np.mean(x)), 4) if x else None for v, x in out.items()}}


def harness_u2b3() -> dict:
    """U2b.1 frozen snapshot + U2b.3 persona swipes: hold out each persona's U2b.3 saves, rank the snapshot."""
    from impl.u2b_headless.scoring_loop import Paper as HPaper
    from impl.u2b_headless.snapshot import load_frozen_snapshot
    snap = load_frozen_snapshot(paper_cls=HPaper)
    seeds_md = {p: re.findall(r"^\| (\d{4}\.\d{4,5}) \| (.+?) \|$", sec, re.M) for p, sec in persona_sections().items()}
    judgments = read_jsonl(ROOT / "audit/data/U2b.3/judgments.jsonl")
    from impl.recommender.recommender import Paper
    papers = {p.paper_id: Paper(p.paper_id, p.title, p.abstract, list(p.tags), p.published_at) for p in snap.papers}
    out = {v: {} for v in RECOMMENDERS}
    for persona, seeds in sorted(seeds_md.items()):
        relevant = [j["paper_id"] for j in judgments if j["persona"] == persona and j["decision"] == "save"]
        if not relevant:
            continue
        extra = {pid: Paper(pid, title, "") for pid, title in seeds if pid not in papers}
        corpus = papers | extra
        events = [(pid, "save") for pid, _ in seeds]
        events += [(j["paper_id"], j["decision"]) for j in judgments
                   if j["persona"] == persona and j["paper_id"] not in relevant]
        profile, rated = profile_for(corpus, events)
        candidates = [p for pid, p in papers.items() if pid not in rated]
        for v, fn in RECOMMENDERS.items():
            ranked = [p.paper_id for p, _, _ in fn(profile, candidates, seed=0, now=snap.now)]
            out[v][persona] = round(RankingMetrics.ndcg_at_k(ranked, relevant, k=8), 4)
    dislikes = sum(j["decision"] == "dislike" for j in judgments)
    return {"ndcg8_by_persona": out, "u2b3_dislikes": dislikes, "u2b3_judgments": len(judgments)}


def cmd_metrics() -> None:
    rows = read_jsonl(ROUNDS)
    papers = {c.arxiv_id: Feed.to_paper(c) for c in pool_cards()}
    rounds = sorted({r["round"] for r in rows})
    per = {p: {rr: [r["hits"] for r in rows if r["persona"] == p and r["round"] == rr] for rr in rounds} for p in PERSONAS}
    pooled = {rr: sum(r["hits"] for r in rows if r["round"] == rr) / (SERVED_K * sum(r["round"] == rr for r in rows))
              for rr in rounds}
    result = {"right_rate_pooled_by_round": {str(k): round(v, 4) for k, v in pooled.items()},
              "right_rate_by_persona_round": {p: {str(rr): round(sum(h) / (SERVED_K * len(h)), 4) for rr, h in v.items() if h}
                                              for p, v in per.items()},
              "all_hit_every_round": [p for p in PERSONAS if any(per[p].values())
                                      and all(h and min(h) == SERVED_K for h in per[p].values())]}
    if len(rounds) >= 2:
        first, last = rounds[0], rounds[-1]
        rr = {key(r)[1:]: r for r in rows if r["round"] == first}
        d = [(r["hits"] - rr[key(r)[1:]]["hits"]) / SERVED_K for r in rows if r["round"] == last]
        result["keep_rule_i"] = {"units": len(d), "mean_d": round(float(np.mean(d)), 4),
                                 "lb95_one_sided": round(bootstrap_lb(d), 4), "resamples": BOOT_N, "seed": BOOT_SEED}
        result["ordering_ndcg8_last_round"] = ordering_ndcg(rows, papers)
    result["harness_u2b1_u2b3"] = harness_u2b3()
    print(json.dumps(result, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("pool", "db", "prompts", "rounds", "replay", "metrics"):
        sub.add_parser(name)
    deal = sub.add_parser("deal")
    deal.add_argument("--round", type=int, required=True)
    deal.add_argument("--recommender", default="v2")
    deal.add_argument("--persona", action="append", choices=PERSONAS)
    swipe = sub.add_parser("swipe")
    swipe.add_argument("--round", type=int, required=True)
    swipe.add_argument("--persona", required=True)
    swipe.add_argument("--actions", type=Path, required=True)
    args = ap.parse_args()
    if args.cmd == "deal":
        cmd_deal(args.round, args.recommender, args.persona or PERSONAS)
    elif args.cmd == "swipe":
        cmd_swipe(args.round, args.persona, args.actions)
    elif args.cmd == "replay":
        return cmd_replay()
    else:
        {"pool": cmd_pool, "db": cmd_db, "prompts": cmd_prompts, "rounds": cmd_rounds, "metrics": cmd_metrics}[args.cmd]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
