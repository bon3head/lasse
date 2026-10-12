"""Headless multi-persona feed simulation (U2b.2). Uses u2b_headless.scoring_loop only."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np

from impl.u2b_headless.scoring_loop import Paper, TfidfPaperVectorizer, UserProfile, ranked_slate
from impl.u2b_headless.snapshot import load_frozen_snapshot
from impl.u2b2.metrics import collapse_round, coverage, diversity, ndcg_at_k, sigma_d

PLAN_SHA256 = "e2ad59cf21d978ed94e33a8d09f3942f123ad0e3c51a359051b6f2a4dc4ea0b0"
QA_REPLAY_SEEDS: tuple[int, ...] = (42, 7, 123)

CATALOG_PATH = Path(__file__).resolve().parent / "persona_catalog.json"
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
NDCG_K = 8


@dataclass(frozen=True)
class PersonaSpec:
    persona_id: str
    kind: str
    categories: tuple[str, ...]
    preference_seed: int = 0
    topic_tag: str = ""
    target_age_days: float = 0.0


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
    # synthetic: stochastic but seed-stable via per-paper draw
    if _relevant_ids(paper, spec):
        return "save" if rng.random() < 0.65 else "like"
    return "dislike" if rng.random() < 0.35 else "skip"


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
    rng = np.random.default_rng(run_seed + spec.preference_seed + hash(spec.persona_id) % 10_000)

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

    ndcg_means = [row["ndcg_at_8"]["mean"] for row in persona_rows]
    aggregate = {
        "coverage": float(np.mean([row["coverage"] for row in persona_rows])),
        "diversity": float(np.mean([row["diversity"] for row in persona_rows])),
        "collapse_round": _median_int([row["collapse_round"] for row in persona_rows]),
        "ndcg_at_8": {
            "mean": float(np.mean(ndcg_means)),
            "std": float(np.std(ndcg_means)),
            "sigma_d": sigma_d(ndcg_means),
        },
    }

    body: dict[str, Any] = {
        "schema": "u2b2/summary/1",
        "plan_sha256": PLAN_SHA256,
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
        out_path.write_text(json.dumps(body, indent=2) + "\n")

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
