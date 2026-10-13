"""Offline metrics for U2b.2 simulation summaries."""

from __future__ import annotations

import math
from collections import Counter
from typing import Sequence


def ndcg_at_k(ranked_ids: Sequence[str], relevant_ids: Sequence[str], k: int = 8) -> float:
    if k <= 0:
        raise ValueError("k must be positive.")
    relevant = set(relevant_ids)
    dcg = sum(
        1.0 / math.log2(i + 2)
        for i, pid in enumerate(list(ranked_ids)[:k])
        if pid in relevant
    )
    ideal = sum(1.0 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    return dcg / ideal if ideal > 0 else 0.0


def coverage(unique_shown: int, corpus_size: int) -> float:
    if corpus_size <= 0:
        return 0.0
    return unique_shown / corpus_size


def diversity(unique_shown: int, total_impressions: int) -> float:
    if total_impressions <= 0:
        return 0.0
    return unique_shown / total_impressions


def collapse_round(
    round_top_counts: list[Counter[str]],
    threshold: float,
) -> int | None:
    """First round (1-indexed) where top-3 papers hold >= threshold of impressions."""
    cumulative: Counter[str] = Counter()
    for idx, counts in enumerate(round_top_counts, start=1):
        cumulative.update(counts)
        total = sum(cumulative.values())
        if total == 0:
            continue
        top3 = sum(v for _, v in cumulative.most_common(3))
        if top3 / total >= threshold:
            return idx
    return None


def sigma_d(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    var = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
    return math.sqrt(var)
