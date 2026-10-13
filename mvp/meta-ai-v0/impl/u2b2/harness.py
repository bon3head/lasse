"""Headless multi-persona feed simulation (U2b.2). Uses u2b_headless.scoring_loop only.

Data shape the d_q split reads (frozen snapshot 2bd576a7, catalog u2b2/persona-catalog/1):
70 papers, each with paper_id, tags, published_at, and the ranker fields. Tag
occurrences: cs.LG 71, cs.AI 23, cs.CL 4, cs.SE 1, cs.DC 1. Snapshot now is
2026-10-12T12:00:00+00:00; ages run 0–30 days; 25 papers fall inside the 7-day
cold-start window; none fall within 0.5 day of age 6.75.

A unit q is (persona, query offset). The catalog has 7 personas and offsets
0,1,2, so 21 units per run seed. Each unit's ratings are the papers touched
across 15 slates. The same paper can show up in many events. The split is per
paper, not per event. Positive labels are save, like, and dwell. all_skip and
cold_start emit only skip. timing_extreme saves only inside ±0.5 day of age
6.75, which this snapshot does not contain, so that persona has no positive.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np

from impl.u2b_headless.scoring_loop import Paper, TfidfPaperVectorizer, UserProfile, ranked_slate
from impl.u2b_headless.snapshot import load_frozen_snapshot
from impl.u2b2.metrics import collapse_round, coverage, diversity, ndcg_at_k, sigma_d

# Locked acceptance test 723389fc asserts this summary field. Governing plan is v1.20.
PLAN_SHA256 = "e2ad59cf21d978ed94e33a8d09f3942f123ad0e3c51a359051b6f2a4dc4ea0b0"
QA_REPLAY_SEEDS: tuple[int, ...] = (42, 7, 123)
# Fixed harness-local salt. Recorded in audit/data/U2b.2.json. Not Python hash().
SPLIT_SALT = "u2b2-dq-restart-v120"
HOLDOUT_FRACTION_NUM = 20
HOLDOUT_FRACTION_DEN = 100

CATALOG_PATH = Path(__file__).resolve().parent / "persona_catalog.json"
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
NDCG_K = 8
_POSITIVE_SIGNALS = frozenset({"save", "like", "dwell"})


@dataclass(frozen=True)
class PersonaSpec:
    persona_id: str
    kind: str
    categories: tuple[str, ...]
    preference_seed: int = 0
    topic_tag: str = ""
    target_age_days: float = 0.0


@dataclass(frozen=True)
class InteractionEvent:
    paper_id: str
    signal: str
    round_idx: int


def _load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text())


def _personas_from_catalog(kinds: Iterable[str] | None = None) -> list[PersonaSpec]:
    raw = _load_catalog()["personas"]
    out: list[PersonaSpec] = []
    for row in raw:
        if kinds is not None and row["kind"] not in kinds:
            continue
        out.append(
            PersonaSpec(
                persona_id=row["persona_id"],
                kind=row["kind"],
                categories=tuple(row.get("categories", [])),
                preference_seed=int(row.get("preference_seed", 0)),
                topic_tag=str(row.get("topic_tag", "")),
                target_age_days=float(row.get("target_age_days", 0.0)),
            )
        )
    return out


def _slate_seed(run_seed: int, persona_id: str, round_idx: int) -> int:
    payload = f"{run_seed}:{persona_id}:{round_idx}".encode()
    return int(hashlib.sha256(payload).hexdigest()[:8], 16)


def _persona_rng_seed(run_seed: int, persona_id: str, preference_seed: int) -> int:
    """Stable across processes (never use hash() — PYTHONHASHSEED-dependent)."""
    payload = f"{run_seed}:{persona_id}:{preference_seed}".encode()
    return int(hashlib.sha256(payload).hexdigest()[:8], 16)


def _query_seed(run_seed: int, persona_id: str, offset: int) -> int:
    payload = f"query:{run_seed}:{persona_id}:{offset}".encode()
    return int(hashlib.sha256(payload).hexdigest()[:8], 16)


def _relevant_ids(paper: Paper, spec: PersonaSpec) -> bool:
    if spec.kind == "single_topic" and spec.topic_tag:
        return spec.topic_tag in paper.tags
    if spec.categories:
        return bool(set(spec.categories) & set(paper.tags))
    return False


def _signal_for_paper(
    paper: Paper,
    spec: PersonaSpec,
    rng: np.random.Generator,
    now: datetime,
) -> str:
    kind = spec.kind
    if kind == "all_skip":
        return "skip"
    if kind == "all_save":
        return "save"
    if kind == "cold_start":
        return "skip"
    if kind == "single_topic":
        return "save" if spec.topic_tag in paper.tags else "dislike"
    if kind == "timing_extreme":
        if paper.published_at is None:
            return "skip"
        age_days = (now - paper.published_at).total_seconds() / 86400.0
        if abs(age_days - spec.target_age_days) <= 0.5:
            return "save"
        return "skip"
    if _relevant_ids(paper, spec):
        return "save" if rng.random() < 0.65 else "like"
    return "dislike" if rng.random() < 0.35 else "skip"


def _collect_interactions(
    spec: PersonaSpec,
    run_seed: int,
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
    now: datetime,
    rounds: int,
) -> list[InteractionEvent]:
    dim = vectorizer.transform(papers[:1]).shape[1]
    profile = UserProfile(dim=dim, vectorizer=vectorizer, categories=spec.categories)
    rng = np.random.default_rng(_persona_rng_seed(run_seed, spec.persona_id, spec.preference_seed))
    events: list[InteractionEvent] = []
    for round_idx in range(rounds):
        seed = _slate_seed(run_seed, spec.persona_id, round_idx)
        slate = ranked_slate(profile, list(papers), seed, now=now)
        for paper, _score, _kind in slate:
            signal = _signal_for_paper(paper, spec, rng, now)
            profile.record(paper, signal)
            events.append(InteractionEvent(paper.paper_id, signal, round_idx))
    return events


def paper_is_holdout(persona_id: str, paper_id: str, salt: str = SPLIT_SALT) -> bool:
    """True when sha256(salt||persona_id||paper_id) falls in the bottom 20% of the hash space.

    The assignment is a function of that digest alone, so a paper cannot land in
    both splits and the sealed U2 set is never consulted.
    """
    payload = f"{salt}||{persona_id}||{paper_id}".encode()
    digest = int.from_bytes(hashlib.sha256(payload).digest(), "big")
    return digest < ((1 << 256) * HOLDOUT_FRACTION_NUM) // HOLDOUT_FRACTION_DEN


def _split_visible_holdout(
    events: Sequence[InteractionEvent],
    persona_id: str,
) -> tuple[list[InteractionEvent], list[InteractionEvent], set[str], set[str]]:
    """Split rated papers 80/20. Every event for a paper follows that paper."""
    visible_ids: set[str] = set()
    holdout_ids: set[str] = set()
    for event in events:
        if event.paper_id in visible_ids or event.paper_id in holdout_ids:
            continue
        if paper_is_holdout(persona_id, event.paper_id):
            holdout_ids.add(event.paper_id)
        else:
            visible_ids.add(event.paper_id)
    if visible_ids & holdout_ids:
        raise RuntimeError("paper assigned to both splits")
    visible = [event for event in events if event.paper_id in visible_ids]
    holdout = [event for event in events if event.paper_id in holdout_ids]
    return visible, holdout, visible_ids, holdout_ids


def _relevant_from_events(events: Sequence[InteractionEvent]) -> list[str]:
    return [e.paper_id for e in events if e.signal in _POSITIVE_SIGNALS]


def _profile_from_events(
    spec: PersonaSpec,
    events: Sequence[InteractionEvent],
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
) -> UserProfile:
    dim = vectorizer.transform(papers[:1]).shape[1]
    profile = UserProfile(dim=dim, vectorizer=vectorizer, categories=spec.categories)
    by_id = {p.paper_id: p for p in papers}
    for event in events:
        profile.record(by_id[event.paper_id], event.signal)
    return profile


def _ndcg_for_profile(
    profile: UserProfile,
    candidates: Sequence[Paper],
    relevant: Sequence[str],
    slate_seed: int,
    now: datetime,
) -> float:
    if not candidates:
        return 0.0
    slate = ranked_slate(profile, list(candidates), slate_seed, now=now)
    exploit_ids = [p.paper_id for p, _, kind in slate if kind == "exploit"]
    return ndcg_at_k(exploit_ids, relevant, k=NDCG_K)


def _query_unit_ndcg(
    spec: PersonaSpec,
    query_seed: int,
    query_offset: int,
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
    now: datetime,
    rounds: int,
) -> dict[str, Any]:
    """q = (persona, seed). Train on the visible papers only.

    Visible NDCG@8 keeps those papers in the candidate pool and scores visible
    labels. Hold-out NDCG@8 drops the visible papers and scores hold-out labels
    only. Degeneracy is the post-exclusion state: no positives left on either side.
    """
    events = _collect_interactions(spec, query_seed, papers, vectorizer, now, rounds)
    visible, holdout, visible_ids, holdout_ids = _split_visible_holdout(events, spec.persona_id)
    rel_visible = list(dict.fromkeys(_relevant_from_events(visible)))
    rel_holdout = list(dict.fromkeys(_relevant_from_events(holdout)))

    visible_candidates = list(papers)
    visible_candidate_ids = {p.paper_id for p in visible_candidates}
    holdout_candidates = [p for p in papers if p.paper_id not in visible_ids]
    holdout_candidate_ids = {p.paper_id for p in holdout_candidates}

    rel_visible_eval = [pid for pid in rel_visible if pid in visible_candidate_ids]
    rel_holdout_eval = [pid for pid in rel_holdout if pid in holdout_candidate_ids]
    if rel_visible_eval != rel_visible:
        raise RuntimeError("visible positive dropped from the visible candidate pool")
    if rel_holdout_eval != rel_holdout:
        raise RuntimeError("hold-out positive dropped while excluding visible papers")

    # Both sides empty after exclusion. A unit with positives on only one side stays in.
    degenerate = len(rel_visible_eval) == 0 and len(rel_holdout_eval) == 0
    unit_id = f"{spec.persona_id}:{query_offset}"
    slate_seed = _slate_seed(query_seed, spec.persona_id, 999)

    if degenerate:
        ndcg_visible = ndcg_holdout = None
        d_q = None
    else:
        profile = _profile_from_events(spec, visible, papers, vectorizer)
        ndcg_visible = _ndcg_for_profile(profile, visible_candidates, rel_visible_eval, slate_seed, now)
        ndcg_holdout = _ndcg_for_profile(profile, holdout_candidates, rel_holdout_eval, slate_seed, now)
        d_q = ndcg_visible - ndcg_holdout

    return {
        "unit_id": unit_id,
        "persona_id": spec.persona_id,
        "query_seed": query_seed,
        "query_offset": query_offset,
        "ndcg_visible": None if ndcg_visible is None else float(ndcg_visible),
        "ndcg_holdout": None if ndcg_holdout is None else float(ndcg_holdout),
        "d_q": None if d_q is None else float(d_q),
        "degenerate": degenerate,
        "visible_papers": len(visible_ids),
        "holdout_papers": len(holdout_ids),
        "visible_events": len(visible),
        "holdout_events": len(holdout),
        "visible_positives": len(rel_visible),
        "holdout_positives": len(rel_holdout),
        "visible_positives_after_exclusion": len(rel_visible_eval),
        "holdout_positives_after_exclusion": len(rel_holdout_eval),
        "visible_candidate_count": len(visible_candidates),
        "holdout_candidate_count": len(holdout_candidates),
        "papers_in_both_splits": len(visible_ids & holdout_ids),
    }


def _simulate_persona(
    spec: PersonaSpec,
    run_seed: int,
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
    now: datetime,
    rounds: int,
    collapse_threshold: float,
) -> dict[str, Any]:
    dim = vectorizer.transform(papers[:1]).shape[1]
    profile = UserProfile(dim=dim, vectorizer=vectorizer, categories=spec.categories)
    rng = np.random.default_rng(_persona_rng_seed(run_seed, spec.persona_id, spec.preference_seed))

    relevant_pool = [p.paper_id for p in papers if _relevant_ids(p, spec)]
    impressions: list[str] = []
    round_counts: list[Counter[str]] = []
    ndcg_scores: list[float] = []

    for round_idx in range(rounds):
        seed = _slate_seed(run_seed, spec.persona_id, round_idx)
        slate = ranked_slate(profile, list(papers), seed, now=now)
        exploit_ids = [p.paper_id for p, _, kind in slate if kind == "exploit"]
        ndcg_scores.append(ndcg_at_k(exploit_ids, relevant_pool, k=NDCG_K))

        round_counter: Counter[str] = Counter()
        for paper, _score, _kind in slate:
            signal = _signal_for_paper(paper, spec, rng, now)
            profile.record(paper, signal)
            impressions.append(paper.paper_id)
            round_counter[paper.paper_id] += 1
        round_counts.append(round_counter)

    unique = len(set(impressions))
    total = len(impressions)
    return {
        "persona_id": spec.persona_id,
        "kind": spec.kind,
        "rounds": rounds,
        "impressions": total,
        "unique_papers": unique,
        "coverage": coverage(unique, len(papers)),
        "diversity": diversity(unique, total),
        "collapse_round": collapse_round(round_counts, collapse_threshold),
        "ndcg_at_8": {
            "mean": float(np.mean(ndcg_scores)) if ndcg_scores else 0.0,
            "std": float(np.std(ndcg_scores)) if ndcg_scores else 0.0,
            "per_round": [float(x) for x in ndcg_scores],
        },
    }


def _sd_or_none(values: Sequence[float]) -> float | None:
    if len(values) < 2:
        return None
    return float(sigma_d(values))


def _compute_sigma_d_block(
    personas: Sequence[PersonaSpec],
    run_seed: int,
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
    now: datetime,
    rounds: int,
    query_offsets: Sequence[int],
) -> dict[str, Any]:
    if len(query_offsets) < 3:
        raise ValueError("sigma_d requires at least 3 query seeds per persona.")
    query_units: list[dict[str, Any]] = []
    per_persona_d: dict[str, list[float]] = defaultdict(list)
    per_offset_d: dict[str, list[float]] = defaultdict(list)
    for spec in personas:
        for offset in query_offsets:
            qs = _query_seed(run_seed, spec.persona_id, int(offset))
            row = _query_unit_ndcg(spec, qs, int(offset), papers, vectorizer, now, rounds)
            query_units.append(row)
            if not row["degenerate"]:
                per_persona_d[spec.persona_id].append(row["d_q"])
                per_offset_d[str(offset)].append(row["d_q"])
    n_units = len(query_units)
    degenerate_ids = [row["unit_id"] for row in query_units if row["degenerate"]]
    n_degenerate = len(degenerate_ids)
    block: dict[str, Any] = {
        "metric_valid": True,
        "n_units": n_units,
        "n_degenerate": n_degenerate,
        "degenerate_unit_ids": degenerate_ids,
        "query_units": query_units,
        "query_seeds_per_persona": len(query_offsets),
    }
    # More than half degenerate: the metric is invalid. Do not emit sigma_d.
    if n_units == 0 or n_degenerate * 2 > n_units:
        block["metric_valid"] = False
        block["invalid_reason"] = "more than 50% of units are degenerate"
        return block
    block["sigma_d"] = _sd_or_none([row["d_q"] for row in query_units if not row["degenerate"]])
    block["sigma_d_by_seed"] = {
        str(offset): _sd_or_none(per_offset_d.get(str(offset), []))
        for offset in query_offsets
    }
    block["sigma_d_by_persona"] = {
        spec.persona_id: {
            "n": len(per_persona_d.get(spec.persona_id, [])),
            "sigma_d": _sd_or_none(per_persona_d.get(spec.persona_id, [])),
        }
        for spec in personas
    }
    return block


def run_simulation(
    run_seed: int,
    persona_kinds: Iterable[str] | None = None,
    *,
    write_output: bool = False,
) -> dict[str, Any]:
    catalog = _load_catalog()
    personas = _personas_from_catalog(persona_kinds)
    if not personas:
        raise ValueError("persona_kinds filter left zero personas.")

    snapshot = load_frozen_snapshot(paper_cls=Paper)
    vectorizer = TfidfPaperVectorizer().fit(snapshot.papers)
    rounds = int(catalog["rounds_per_persona"])
    collapse_threshold = float(catalog["collapse_share_threshold"])
    query_offsets = tuple(int(x) for x in catalog.get("query_seed_offsets", [0, 1, 2]))

    persona_rows = [
        _simulate_persona(
            spec,
            run_seed,
            snapshot.papers,
            vectorizer,
            snapshot.now,
            rounds,
            collapse_threshold,
        )
        for spec in personas
    ]

    sigma_block = _compute_sigma_d_block(
        personas,
        run_seed,
        snapshot.papers,
        vectorizer,
        snapshot.now,
        rounds,
        query_offsets,
    )

    ndcg_means = [row["ndcg_at_8"]["mean"] for row in persona_rows]
    ndcg_block: dict[str, Any] = {
        "mean": float(np.mean(ndcg_means)),
        "std": float(np.std(ndcg_means)),
        "metric_valid": sigma_block["metric_valid"],
        "n_units": sigma_block["n_units"],
        "n_degenerate": sigma_block["n_degenerate"],
        "degenerate_unit_ids": sigma_block["degenerate_unit_ids"],
        "query_units": sigma_block["query_units"],
        "query_seeds_per_persona": sigma_block["query_seeds_per_persona"],
    }
    if sigma_block["metric_valid"]:
        ndcg_block["sigma_d"] = sigma_block["sigma_d"]
        ndcg_block["sigma_d_by_seed"] = sigma_block["sigma_d_by_seed"]
        ndcg_block["sigma_d_by_persona"] = sigma_block["sigma_d_by_persona"]
    else:
        ndcg_block["invalid_reason"] = sigma_block["invalid_reason"]
    aggregate = {
        "coverage": float(np.mean([row["coverage"] for row in persona_rows])),
        "diversity": float(np.mean([row["diversity"] for row in persona_rows])),
        "collapse_round": _median_int([row["collapse_round"] for row in persona_rows]),
        "ndcg_at_8": ndcg_block,
    }

    body: dict[str, Any] = {
        "schema": "u2b2/summary/1",
        "plan_sha256": PLAN_SHA256,
        "split": {
            "unit": "paper",
            "salt": SPLIT_SALT,
            "algorithm": "sha256(salt||persona_id||paper_id)",
            "holdout_fraction": HOLDOUT_FRACTION_NUM / HOLDOUT_FRACTION_DEN,
            "holdout": "harness-local",
        },
        "run_seed": run_seed,
        "snapshot_now": snapshot.now.isoformat(),
        "personas": persona_rows,
        "aggregate": aggregate,
    }
    digest = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    body["summary_sha256"] = digest

    if write_output:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_path = OUTPUT_DIR / f"run_{run_seed}.json"
        out_path.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n")

    return body


def _median_int(values: Sequence[int | None]) -> int | None:
    nums = [v for v in values if v is not None]
    if not nums:
        return None
    return int(np.median(nums))


def cold_start_excludes_outside_recency_window() -> dict[str, Any]:
    """Evidence for finding: U2 cold start never surfaces papers older than 7 days."""
    from impl.u2b_headless.scoring_loop import cold_start_rank

    snapshot = load_frozen_snapshot(paper_cls=Paper)
    now = snapshot.now
    cutoff = now - timedelta(days=7)
    meta_claims_seed_ids = sorted(p.paper_id for p in snapshot.papers[:12])
    cold_ids = {p.paper_id for p, _ in cold_start_rank(snapshot.papers, now=now)}
    stale = [
        p.paper_id
        for p in snapshot.papers
        if p.published_at and p.published_at < cutoff
    ]
    stale_excluded = [pid for pid in stale if pid not in cold_ids]
    return {
        "cutoff": cutoff.isoformat(),
        "meta_claims_arxiv_ids_in_snapshot": meta_claims_seed_ids,
        "papers_before_cutoff_count": len(stale),
        "papers_before_cutoff_excluded_from_cold_start": stale_excluded[:15],
        "cold_start_candidate_count": len(cold_ids),
        "note": (
            "cold_start_rank (scoring_loop.cold_start_rank, days=7) drops every paper with "
            "published_at before the cutoff. META_CLAIMS frontier seeds use real arXiv IDs whose "
            "publication years are 2023-2025, so in production ingest they are excluded from the "
            "zero-history feed until the user rates newer papers."
        ),
    }
