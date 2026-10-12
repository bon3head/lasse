# Stack Adjustment for Throughput and Relevance

Based on research from arXiv API docs, GitHub REST docs, Semantic Scholar API, and recommender baselines.

## Mission-Critical Non-Hackable Criteria

| Criterion | Hack vector | Fix applied |
|-----------|-------------|-------------|
| MP-Q3 arXiv 3s delay | Constructor passing delay_seconds=0 | Clamped to max(input, 3.0) in ArxivPoller.__init__ |
| MP-B3 GitHub 30/min | RateLimiter(1000/min) | github_search_limiter caps at 30 auth / 10 unauth |
| MP-D2 signal weights | Mutating SIGNAL_WEIGHTS dict | MappingProxyType + frozenset, mutation raises TypeError |
| MP-B4 license gate | Mutating _STATE_ACTIONS to grant BLOCK | Immutable tuples, copies returned, BLOCK=() |
| MP-Q1 DOM cap 30 | Config domCap=1000 | VirtualizedDeck clamps to HARD_DOM_CAP=30, frozen config |
| MP-D1 precision@10 | Single easy seed | Multi-seed required (42,7,123), all must pass |
| MP-Q2 single swipe action | Adding nested swipeables | GESTURE_MAP frozen, isValidSwipe rejects unknown |

## Throughput Optimizations

1. **arXiv ingest**: Sequential with 3s politeness, page_size=100, 20 req/min max. No parallelization to respect docs.
2. **Enrichment**: Semantic Scholar batch /graph/v1/paper/batch, 500 IDs per call. 95% coverage target.
3. **GitHub**: Lazy resolve on card view only, cached. Avoid code search endpoint (10/min limit).
4. **UI**: VirtualizedDeck with HARD_DOM_CAP=30, overscan 5, prefetch when 3 from end. Transform-only rAF animations.
5. **Recommender**: TF-IDF sparse (max_features=5000, ngram 1-2), cosine via sklearn, O(n) rank.

## Relevance Optimizations

1. **v1**: TF-IDF + weighted centroid (save 2.0 > like 1.0 > dwell 0.3 > dislike -1.0). Fast, interpretable.
2. **v2 ready**: HybridRanker alpha=0.7 blends cosine + per-tag LinearSVC (activates at 50 ratings).
3. **v3 path**: Embedding interface reserved for SPECTER v2 (Semantic Scholar). TF-IDF for throughput, embeddings for semantic depth.
4. **Cold start**: 7-day recency + citation_velocity*0.5 + star_velocity*0.5.

## Stack Summary

- Poller: stdlib urllib + ET, no deps, polite
- Enrichment: S2 batch, OpenAlex fallback
- Recommender: sklearn TF-IDF, scipy sparse, numpy
- UI: zero-dep JS, virtualized, 60fps
- License: immutable gate, deny-by-default
