"""Headless multi-persona feed simulation (U2b.2 v2). Uses u2b_headless.scoring_loop only.

Data shape the split reads (locked fixtures, never edited):
Snapshot audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json sha256 2d1e802a… is 217
papers. Each paper has paper_id, title, abstract, tags, published_at, and neutral
citation_velocity, star_velocity, code_url, license, key_results. scenarios is
empty. now is 2026-10-15T18:00:00+00:00. Published dates run
2026-10-06T14:48:53+00:00 through 2026-10-09T17:59:56+00:00 (none undated, none
after snapshot now). Tag occurrences: cs.AI 83, cs.CL 72, cs.LG 72, cs.IR 50,
cs.SE 50, plus smaller cross-tags.

Personas audit/phase1/U2B2_PERSONAS_v2.json sha256 451598de…, schema
u2b2/persona-catalog/1: 7 personas, query offsets 0,1,2, 15 rounds. A unit q
is (persona, query offset) inside one run seed. Positive labels are save, like,
and dwell. The split is per paper, sha256(salt||persona_id||paper_id), bottom
20 percent hold-out. The sealed U2 hold-out is not read.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np

from impl.u2b_headless.scoring_loop import Paper, TfidfPaperVectorizer, UserProfile, ranked_slate
from impl.u2b_headless.snapshot import load_frozen_snapshot
from impl.u2b2.metrics import collapse_round, coverage, diversity, ndcg_at_k, sigma_d

# Locked acceptance test 723389fc asserts this summary field.
PLAN_SHA256 = "e2ad59cf21d978ed94e33a8d09f3942f123ad0e3c51a359051b6f2a4dc4ea0b0"
GOVERNING_PLAN_SHA256 = "8796ef4f0b48e04e77a2dfdcafc252449f7d40915531cb01f8fff19856aa9fa7"
SPEC_SHA256 = "dfa8cc6516c62cf03a58aa81df7d251935fc94fc27dc9044d0b8cef7d8039df5"
SNAPSHOT_SHA256 = "2d1e802ae71a47b45b010e7ef20454eea80330f46c290b0132859889d92aefcb"
PERSONAS_SHA256 = "451598de86b272ae48eade45338572dca95efaa0fc6f3ab532e402d87d21e918"

QA_REPLAY_SEEDS: tuple[int, ...] = (42, 7, 123)
FULL_SWEEP_SEED = 20261012
# Fixed harness-local salt. Recorded in audit/data/U2b.2.json. Not Python hash().
SPLIT_SALT = "u2b2-v2-v122b"
HOLDOUT_FRACTION_NUM = 20
HOLDOUT_FRACTION_DEN = 100
# Wall clock of this run's order (2026-10-13 15:18 UTC). Used only to compare
# the future-dated snapshot now. Scoring uses the snapshot clock.
WALL_NOW = datetime(2026, 10, 13, 15, 18, tzinfo=timezone.utc)

_REPO = Path(__file__).resolve().parents[4]
PERSONAS_PATH = _REPO / "audit" / "phase1" / "U2B2_PERSONAS_v2.json"
SNAPSHOT_PATH = _REPO / "audit" / "phase1" / "U2B2_SNAPSHOT_v2.u2b2-only.json"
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


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assert_locked_fixtures() -> None:
    """Refuse to score if a locked fixture byte changed."""
    snap = _sha256_file(SNAPSHOT_PATH)
    personas = _sha256_file(PERSONAS_PATH)
    if snap != SNAPSHOT_SHA256 or personas != PERSONAS_SHA256:
        raise RuntimeError(
            f"locked fixture mismatch snapshot={snap} personas={personas}"
        )


def is_degenerate(visible_positives: int, holdout_positives: int) -> bool:
    """EITHER side empty after exclusion. visible=2, hold-out=0 is degenerate."""
    return visible_positives == 0 or holdout_positives == 0


def degeneracy_share_stops(n_units: int, n_degenerate: int) -> bool:
    """Stop, and emit no sigma_d, when the degenerate share is above 40%.

    Exactly 40% does not stop (10 units, 4 degenerate is a pass). Above 50%
    is the spec invalid rule and is included, because it is also above 40%.
    """
    if n_units <= 0:
        return True
    return n_degenerate * 100 > n_units * 40


def paper_is_holdout(persona_id: str, paper_id: str, salt: str = SPLIT_SALT) -> bool:
    """True when sha256(salt||persona_id||paper_id) is in the bottom 20% of the hash space.

    The bit is a function of that digest alone. Snapshot now is not an input.
    """
    payload = f"{salt}||{persona_id}||{paper_id}".encode()
    digest = int.from_bytes(hashlib.sha256(payload).digest(), "big")
    return digest < ((1 << 256) * HOLDOUT_FRACTION_NUM) // HOLDOUT_FRACTION_DEN


def _load_catalog() -> dict[str, Any]:
    assert_locked_fixtures()
    return json.loads(PERSONAS_PATH.read_text())


def _personas_from_catalog(kinds: Iterable[str] | None = None) -> list[PersonaSpec]:
    raw = _load_catalog()["personas"]
    out: list[PersonaSpec] = []
    allowed = set(kinds) if kinds is not None else None
    for row in raw:
        if allowed is not None and row["kind"] not in allowed:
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
) -> list[tuple[str, str, int]]:
    dim = vectorizer.transform(papers[:1]).shape[1]
    profile = UserProfile(dim=dim, vectorizer=vectorizer, categories=spec.categories)
    rng = np.random.default_rng(_persona_rng_seed(run_seed, spec.persona_id, spec.preference_seed))
    events: list[tuple[str, str, int]] = []
    for round_idx in range(rounds):
        seed = _slate_seed(run_seed, spec.persona_id, round_idx)
        slate = ranked_slate(profile, list(papers), seed, now=now)
        for paper, _score, _kind in slate:
            signal = _signal_for_paper(paper, spec, rng, now)
            profile.record(paper, signal)
            events.append((paper.paper_id, signal, round_idx))
    return events


def _split_events(
    events: Sequence[tuple[str, str, int]],
    persona_id: str,
) -> tuple[list[tuple[str, str, int]], list[tuple[str, str, int]], set[str], set[str]]:
    visible_ids: set[str] = set()
    holdout_ids: set[str] = set()
    for paper_id, _signal, _round_idx in events:
        if paper_id in visible_ids or paper_id in holdout_ids:
            continue
        if paper_is_holdout(persona_id, paper_id):
            holdout_ids.add(paper_id)
        else:
            visible_ids.add(paper_id)
    if visible_ids & holdout_ids:
        raise RuntimeError("paper assigned to both splits")
    visible = [event for event in events if event[0] in visible_ids]
    holdout = [event for event in events if event[0] in holdout_ids]
    return visible, holdout, visible_ids, holdout_ids


def _positive_ids(events: Sequence[tuple[str, str, int]]) -> list[str]:
    return list(dict.fromkeys(paper_id for paper_id, signal, _round in events if signal in _POSITIVE_SIGNALS))


def _prepare_unit(
    spec: PersonaSpec,
    query_seed: int,
    query_offset: int,
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
    now: datetime,
    rounds: int,
) -> dict[str, Any]:
    """Count positives after exclusion. Does not compute NDCG."""
    events = _collect_interactions(spec, query_seed, papers, vectorizer, now, rounds)
    visible, holdout, visible_ids, holdout_ids = _split_events(events, spec.persona_id)
    rel_visible = _positive_ids(visible)
    rel_holdout = _positive_ids(holdout)
    visible_candidate_ids = {p.paper_id for p in papers}
    holdout_candidate_ids = visible_candidate_ids - visible_ids
    rel_visible_eval = [pid for pid in rel_visible if pid in visible_candidate_ids]
    rel_holdout_eval = [pid for pid in rel_holdout if pid in holdout_candidate_ids]
    if rel_visible_eval != rel_visible:
        raise RuntimeError("visible positive dropped from the visible candidate pool")
    if rel_holdout_eval != rel_holdout:
        raise RuntimeError("hold-out positive dropped while excluding visible papers")
    n_vis = len(rel_visible_eval)
    n_ho = len(rel_holdout_eval)
    return {
        "unit_id": f"{spec.persona_id}:{query_offset}",
        "persona_id": spec.persona_id,
        "kind": spec.kind,
        "query_seed": query_seed,
        "query_offset": query_offset,
        "degenerate": is_degenerate(n_vis, n_ho),
        "visible_papers": len(visible_ids),
        "holdout_papers": len(holdout_ids),
        "visible_events": len(visible),
        "holdout_events": len(holdout),
        "visible_positives_after_exclusion": n_vis,
        "holdout_positives_after_exclusion": n_ho,
        "papers_in_both_splits": len(visible_ids & holdout_ids),
        "visible_ids": sorted(visible_ids),
        "holdout_ids": sorted(holdout_ids),
        "rel_visible_eval": rel_visible_eval,
        "rel_holdout_eval": rel_holdout_eval,
        "_visible_events": visible,
        "_holdout_events": holdout,
    }


def _profile_from_events(
    spec: PersonaSpec,
    events: Sequence[tuple[str, str, int]],
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
) -> UserProfile:
    dim = vectorizer.transform(papers[:1]).shape[1]
    profile = UserProfile(dim=dim, vectorizer=vectorizer, categories=spec.categories)
    by_id = {p.paper_id: p for p in papers}
    for paper_id, signal, _round_idx in events:
        profile.record(by_id[paper_id], signal)
    return profile


def _ndcg_for_profile(
    profile: UserProfile,
    candidates: Sequence[Paper],
    relevant: Sequence[str],
    slate_seed: int,
    now: datetime,
) -> float:
    if not candidates or not relevant:
        return 0.0
    slate = ranked_slate(profile, list(candidates), slate_seed, now=now)
    exploit_ids = [p.paper_id for p, _, kind in slate if kind == "exploit"]
    return ndcg_at_k(exploit_ids, relevant, k=NDCG_K)


def _attach_ndcg(
    unit: dict[str, Any],
    spec: PersonaSpec,
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
    now: datetime,
) -> dict[str, Any]:
    """Score a prepared unit. Call only after the degeneracy gate has passed."""
    visible_events = unit["_visible_events"]
    n_vis = unit["visible_positives_after_exclusion"]
    n_ho = unit["holdout_positives_after_exclusion"]
    visible_ids = set(unit["visible_ids"])
    slate_seed = _slate_seed(unit["query_seed"], spec.persona_id, 999)
    trained_ids: list[str] = []
    ndcg_visible = None
    ndcg_holdout = None
    d_q = None
    if n_vis > 0 or n_ho > 0:
        profile = _profile_from_events(spec, visible_events, papers, vectorizer)
        trained_ids = sorted({paper_id for paper_id, _signal, _weight in profile.history})
        if n_vis > 0:
            ndcg_visible = float(
                _ndcg_for_profile(profile, papers, unit["rel_visible_eval"], slate_seed, now)
            )
        if n_ho > 0:
            holdout_candidates = [p for p in papers if p.paper_id not in visible_ids]
            ndcg_holdout = float(
                _ndcg_for_profile(
                    profile, holdout_candidates, unit["rel_holdout_eval"], slate_seed, now
                )
            )
        if not unit["degenerate"]:
            d_q = float(ndcg_visible - ndcg_holdout)
    scored = {
        k: v
        for k, v in unit.items()
        if not k.startswith("_") and k not in {"rel_visible_eval", "rel_holdout_eval"}
    }
    scored["trained_ids"] = trained_ids
    scored["ndcg_visible"] = ndcg_visible
    scored["ndcg_holdout"] = ndcg_holdout
    scored["d_q"] = d_q
    return scored


def _public_unit(unit: dict[str, Any]) -> dict[str, Any]:
    """Dry-run row: counts only, no NDCG fields and no event payloads."""
    return {
        "unit_id": unit["unit_id"],
        "persona_id": unit["persona_id"],
        "kind": unit["kind"],
        "query_seed": unit["query_seed"],
        "query_offset": unit["query_offset"],
        "degenerate": unit["degenerate"],
        "visible_papers": unit["visible_papers"],
        "holdout_papers": unit["holdout_papers"],
        "visible_positives_after_exclusion": unit["visible_positives_after_exclusion"],
        "holdout_positives_after_exclusion": unit["holdout_positives_after_exclusion"],
        "papers_in_both_splits": unit["papers_in_both_splits"],
    }


def _load_papers() -> tuple[Any, TfidfPaperVectorizer]:
    assert_locked_fixtures()
    snapshot = load_frozen_snapshot(SNAPSHOT_PATH, paper_cls=Paper)
    vectorizer = TfidfPaperVectorizer().fit(snapshot.papers)
    return snapshot, vectorizer


def _units_for_seed(
    run_seed: int,
    personas: Sequence[PersonaSpec],
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
    now: datetime,
    rounds: int,
    query_offsets: Sequence[int],
) -> list[dict[str, Any]]:
    units: list[dict[str, Any]] = []
    for spec in personas:
        for offset in query_offsets:
            qs = _query_seed(run_seed, spec.persona_id, int(offset))
            units.append(_prepare_unit(spec, qs, int(offset), papers, vectorizer, now, rounds))
    return units


def _share_block(units: Sequence[dict[str, Any]]) -> dict[str, Any]:
    n_units = len(units)
    degenerate_ids = [unit["unit_id"] for unit in units if unit["degenerate"]]
    n_degenerate = len(degenerate_ids)
    share = (n_degenerate / n_units) if n_units else 1.0
    return {
        "n_units": n_units,
        "n_degenerate": n_degenerate,
        "share": share,
        "stops": degeneracy_share_stops(n_units, n_degenerate),
        "degenerate_unit_ids": degenerate_ids,
    }


def _window_counts(papers: Sequence[Paper], now: datetime) -> dict[str, int]:
    cutoff = now - timedelta(days=7)
    in_window = 0
    timing = 0
    timing_lg = 0
    for paper in papers:
        if paper.published_at is None:
            continue
        age_days = (now - paper.published_at).total_seconds() / 86400.0
        if paper.published_at >= cutoff:
            in_window += 1
        if abs(age_days - 6.75) <= 0.5:
            timing += 1
            if "cs.LG" in paper.tags:
                timing_lg += 1
    return {
        "cold_start_window_papers": in_window,
        "timing_band_papers": timing,
        "timing_band_cs_LG": timing_lg,
    }


def _freshness(paper: Paper, now: datetime) -> float:
    age_days = max((now - paper.published_at).total_seconds() / 86400.0, 0.0)
    return 2.0 ** (-age_days / 14.0)


def _now_effect(
    papers: Sequence[Paper],
    snapshot_now: datetime,
    personas: Sequence[PersonaSpec],
    vectorizer: TfidfPaperVectorizer,
    rounds: int,
) -> dict[str, Any]:
    """Does the future snapshot now change the split or the recency weight?

    The hold-out bit does not read now. Recency does: the 7-day cold-start
    filter and the 14-day freshness half-life both subtract published_at from now.
    """
    oldest = min(papers, key=lambda p: p.published_at)
    persona_id = personas[0].persona_id
    bits_a = [paper_is_holdout(persona_id, p.paper_id) for p in papers]
    bits_b = [paper_is_holdout(persona_id, p.paper_id) for p in papers]
    rated_split_changed = []
    for spec in personas:
        if spec.persona_id not in {"adv_timing_extreme", "syn_cs_lg", "adv_single_topic"}:
            continue
        qs = _query_seed(42, spec.persona_id, 0)
        at_snap = _prepare_unit(spec, qs, 0, papers, vectorizer, snapshot_now, rounds)
        at_wall = _prepare_unit(spec, qs, 0, papers, vectorizer, WALL_NOW, rounds)
        rated_split_changed.append(
            {
                "persona_id": spec.persona_id,
                "offset": 0,
                "run_seed": 42,
                "visible_ids_changed": at_snap["visible_ids"] != at_wall["visible_ids"],
                "holdout_ids_changed": at_snap["holdout_ids"] != at_wall["holdout_ids"],
                "snapshot_holdout_positives": at_snap["holdout_positives_after_exclusion"],
                "wall_holdout_positives": at_wall["holdout_positives_after_exclusion"],
            }
        )
    return {
        "snapshot_now": snapshot_now.isoformat(),
        "wall_now": WALL_NOW.isoformat(),
        "split_function_reads_now": False,
        "split_bit_flip_when_recomputed": bits_a != bits_b,
        "holdout_papers_for_first_persona": sum(1 for bit in bits_a if bit),
        "corpus_papers": len(papers),
        "snapshot_clock": _window_counts(papers, snapshot_now),
        "wall_clock": _window_counts(papers, WALL_NOW),
        "oldest_paper_id": oldest.paper_id,
        "freshness_oldest_at_snapshot_now": _freshness(oldest, snapshot_now),
        "freshness_oldest_at_wall_now": _freshness(oldest, WALL_NOW),
        "rated_split_at_seed_42_offset_0": rated_split_changed,
    }


def degeneracy_dry_run(run_seeds: Sequence[int] = QA_REPLAY_SEEDS) -> dict[str, Any]:
    """Count degenerate units. Does not compute NDCG and does not emit sigma_d."""
    catalog = _load_catalog()
    personas = _personas_from_catalog()
    snapshot, vectorizer = _load_papers()
    rounds = int(catalog["rounds_per_persona"])
    offsets = tuple(int(x) for x in catalog["query_seed_offsets"])
    per_seed = []
    all_units: list[dict[str, Any]] = []
    for run_seed in run_seeds:
        units = _units_for_seed(
            int(run_seed), personas, snapshot.papers, vectorizer, snapshot.now, rounds, offsets
        )
        block = _share_block(units)
        block["run_seed"] = int(run_seed)
        block["units"] = [_public_unit(unit) for unit in units]
        per_seed.append(block)
        all_units.extend(block["units"])
    pooled = _share_block(all_units)
    single = [unit for unit in all_units if unit["persona_id"] == "adv_single_topic"]
    return {
        "schema": "u2b2/degeneracy-dry-run/1",
        "salt": SPLIT_SALT,
        "rule": "either-side-empty-after-exclusion",
        "run_seeds": [int(s) for s in run_seeds],
        "n_units": pooled["n_units"],
        "n_degenerate": pooled["n_degenerate"],
        "share": pooled["share"],
        "stops": pooled["stops"],
        "degenerate_unit_ids": pooled["degenerate_unit_ids"],
        "per_seed": [
            {
                "run_seed": block["run_seed"],
                "n_units": block["n_units"],
                "n_degenerate": block["n_degenerate"],
                "share": block["share"],
                "stops": block["stops"],
                "degenerate_unit_ids": block["degenerate_unit_ids"],
            }
            for block in per_seed
        ],
        "units": all_units,
        "adv_single_topic_holdout_positives": [
            {
                "unit_id": unit["unit_id"],
                "query_seed": unit["query_seed"],
                "query_offset": unit["query_offset"],
                "holdout_positives_after_exclusion": unit["holdout_positives_after_exclusion"],
                "visible_positives_after_exclusion": unit["visible_positives_after_exclusion"],
                "degenerate": unit["degenerate"],
            }
            for unit in single
        ],
        "now_effect": _now_effect(snapshot.papers, snapshot.now, personas, vectorizer, rounds),
    }


def _sd_or_none(values: Sequence[float]) -> float | None:
    if len(values) < 2:
        return None
    return float(sigma_d(values))


def _simulate_persona(
    spec: PersonaSpec,
    run_seed: int,
    papers: Sequence[Paper],
    vectorizer: TfidfPaperVectorizer,
    now: datetime,
    rounds: int,
    collapse_threshold: float,
) -> dict[str, Any]:
    from collections import Counter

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


def _median_int(values: Sequence[int | None]) -> int | None:
    nums = [v for v in values if v is not None]
    if not nums:
        return None
    return int(np.median(nums))


def _sigma_fields(
    scored: Sequence[dict[str, Any]],
    personas: Sequence[PersonaSpec],
    offsets: Sequence[int],
) -> dict[str, Any]:
    per_persona: dict[str, list[float]] = defaultdict(list)
    per_offset: dict[str, list[float]] = defaultdict(list)
    kept: list[float] = []
    for row in scored:
        if row["degenerate"] or row["d_q"] is None:
            continue
        kept.append(row["d_q"])
        per_persona[row["persona_id"]].append(row["d_q"])
        per_offset[str(row["query_offset"])].append(row["d_q"])
    return {
        "sigma_d": _sd_or_none(kept),
        "sigma_d_by_seed": {str(offset): _sd_or_none(per_offset.get(str(offset), [])) for offset in offsets},
        "sigma_d_by_persona": {
            spec.persona_id: {
                "n": len(per_persona.get(spec.persona_id, [])),
                "sigma_d": _sd_or_none(per_persona.get(spec.persona_id, [])),
            }
            for spec in personas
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
    snapshot, vectorizer = _load_papers()
    rounds = int(catalog["rounds_per_persona"])
    collapse_threshold = float(catalog["collapse_share_threshold"])
    offsets = tuple(int(x) for x in catalog.get("query_seed_offsets", [0, 1, 2]))
    if len(offsets) < 3:
        raise ValueError("sigma_d requires at least 3 query seeds per persona.")

    prepared = _units_for_seed(
        run_seed, personas, snapshot.papers, vectorizer, snapshot.now, rounds, offsets
    )
    share = _share_block(prepared)
    by_id = {spec.persona_id: spec for spec in personas}

    ndcg_block: dict[str, Any] = {
        "metric_valid": not share["stops"],
        "n_units": share["n_units"],
        "n_degenerate": share["n_degenerate"],
        "degenerate_share": share["share"],
        "degenerate_unit_ids": share["degenerate_unit_ids"],
        "query_seeds_per_persona": len(offsets),
    }

    if share["stops"]:
        ndcg_block["invalid_reason"] = "degenerate share above 40%"
        ndcg_block["query_units"] = [_public_unit(unit) for unit in prepared]
        persona_rows = [
            {
                "persona_id": spec.persona_id,
                "kind": spec.kind,
                "rounds": rounds,
                "impressions": 0,
                "unique_papers": 0,
                "coverage": 0.0,
                "diversity": 0.0,
                "collapse_round": None,
                "ndcg_at_8": {"mean": 0.0, "std": 0.0, "per_round": []},
            }
            for spec in personas
        ]
    else:
        scored = [
            _attach_ndcg(unit, by_id[unit["persona_id"]], snapshot.papers, vectorizer, snapshot.now)
            for unit in prepared
        ]
        ndcg_block["query_units"] = scored
        ndcg_block.update(_sigma_fields(scored, personas, offsets))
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
    ndcg_block["mean"] = float(np.mean(ndcg_means)) if ndcg_means else 0.0
    ndcg_block["std"] = float(np.std(ndcg_means)) if ndcg_means else 0.0
    aggregate = {
        "coverage": float(np.mean([row["coverage"] for row in persona_rows])) if persona_rows else 0.0,
        "diversity": float(np.mean([row["diversity"] for row in persona_rows])) if persona_rows else 0.0,
        "collapse_round": _median_int([row["collapse_round"] for row in persona_rows]),
        "ndcg_at_8": ndcg_block,
    }
    body: dict[str, Any] = {
        "schema": "u2b2/summary/1",
        "plan_sha256": PLAN_SHA256,
        "governing_plan_sha256": GOVERNING_PLAN_SHA256,
        "spec_sha256": SPEC_SHA256,
        "snapshot_sha256": SNAPSHOT_SHA256,
        "personas_sha256": PERSONAS_SHA256,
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
        (OUTPUT_DIR / f"run_{run_seed}.json").write_text(json.dumps(body, indent=2, sort_keys=True) + "\n")
    return body
