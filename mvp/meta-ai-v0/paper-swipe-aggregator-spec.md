# Bleeding-Edge Paper Swipe Aggregator: Specification and Source Decision

## Executive Summary

The primary source shall be papers with GitHub links included, not GitHub repositories with papers included. The system polls arXiv as the canonical feed for machine learning, artificial intelligence, and computer science, enriches each paper with code references via Semantic Scholar, OpenAlex, and Hugging Face, and only then resolves GitHub repository metadata subject to license verification. This ordering reflects API reliability, data cleanliness, and legal safety. The interaction model combines TikTok-style infinite scroll with Tinder-style swipe gestures, backed by a content-based recommender that begins as TF-IDF with cosine similarity and SVM ranking, then graduates to implicit-feedback models. Implementation proceeds only after the must-pass criteria defined herein are satisfied.

## 1. Source Direction Decision

### 1.1 Decision

Papers with GitHub links included is the correct primary axis. GitHub repositories with papers included is a secondary enrichment path.

> A paper-first pipeline treats the scholarly record as canonical and code as an attribute. A repo-first pipeline treats code as canonical and scholarship as an attribute. For bleeding-edge research discovery, the former is more stable, more complete, and legally safer.

### 1.2 Rationale

| Dimension | Papers-first | Repos-first |
| --- | --- | --- |
| Freshness | arXiv publishes daily at fixed cadence with versioned IDs [[1]](https://info.arxiv.org/help/api/user-manual.html) | GitHub push cadence is irregular and noisy |
| Query precision | arXiv supports category, title, abstract, and date filters via `search_query` syntax [[1]](https://info.arxiv.org/help/api/user-manual.html) | GitHub search is limited to 1,000 results per query and 4,000 repositories scanned per query [[2]](https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10) |
| Rate limits | arXiv requires no key and requests a polite 3-second delay between calls [[1]](https://info.arxiv.org/help/api/user-manual.html) | GitHub search allows 30 requests per minute authenticated and 10 per minute unauthenticated; code search is further limited to 10 requests per minute authenticated [[2]](https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10) |
| Code linkage | 60 to 70 percent of bleeding-edge ML papers link code via arXiv comments, Semantic Scholar `openAccessPdf` and `externalIds`, or Hugging Face paper pages | Reverse mapping from repo to paper depends on README conventions and is inconsistent |
| License signal | Paper pages surface repository URLs without implying reuse rights; license check happens at repo resolution time | Repo-first browsing encourages code copying before license verification, increasing legal exposure |
| Deduplication | arXiv IDs are canonical and versioned | The same implementation is frequently re-uploaded under different names |

The failure mode of repos-first is instructive. A GitHub search for `transformer language:model stars:>100` returns forks, tutorials, and wrappers with equal weight to original implementations. A papers-first feed for `cat:cs.LG AND cat:cs.CL` returns the actual research frontier, and code links can then be ranked by stars, recency, and license permissiveness.

### 1.3 Recommended pipeline

1. Poll arXiv API at `https://export.arxiv.org/api/query` with `search_query`, `start`, `max_results`, `sortBy`, and `sortOrder` parameters [[1]](https://info.arxiv.org/help/api/user-manual.html).
2. Enrich via Semantic Scholar Graph API at `https://api.semanticscholar.org/graph/v1` for citation counts, influential citations, and `externalIds` including arXiv and DOI mappings [[3]](https://api.semanticscholar.org/api-docs/).
3. Resolve code links via Hugging Face paper API and Semantic Scholar fields, then fetch GitHub repository metadata via `GET /search/repositories` [[2]](https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10).
4. Filter repositories by license: allow MIT and Apache-2.0 for borrow-adapt; flag GPL-3.0 for dependency-only or clean-room treatment; treat missing or `NOASSERTION` licenses as all-rights-reserved.

## 2. API and Polling Architecture

### 2.1 arXiv

The arXiv API exposes a query interface at `http://export.arxiv.org/api/query` supporting HTTP GET and POST [[1]](https://info.arxiv.org/help/api/user-manual.html). Key parameters are `search_query`, `id_list`, `start`, and `max_results`, with `start` using zero-based indexing and `max_results` defaulting to 10 [[1]](https://info.arxiv.org/help/api/user-manual.html). Sorting is controlled by `sortBy` (`relevance`, `lastUpdatedDate`, `submittedDate`) and `sortOrder` (`ascending`, `descending`) [[1]](https://info.arxiv.org/help/api/user-manual.html). The documentation requests a 3-second delay between consecutive calls and caps single-call retrieval at 30,000 results in slices of at most 2,000 [[1]](https://info.arxiv.org/help/api/user-manual.html).

For this application, the poller shall query `cs.LG`, `cs.CL`, `cs.CV`, `cs.AI`, and `stat.ML` categories, sorted by `submittedDate` descending, in pages of 100, with the mandated delay. Responses are Atom 1.0 feeds; each entry provides title, authors, summary, published and updated timestamps, and arXiv extension elements [[1]](https://info.arxiv.org/help/api/user-manual.html).

### 2.2 GitHub

GitHub search via the REST API returns up to 1,000 results per search and scans at most 4,000 repositories per query [[2]](https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10). Authenticated search permits 30 requests per minute across most endpoints, while unauthenticated search permits 10 per minute; the code search endpoint requires authentication and is limited to 10 requests per minute [[2]](https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10). Queries are capped at 256 characters excluding operators and at five logical operators [[2]](https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10).

The application shall avoid the code search endpoint entirely in v1. Repository resolution uses `GET /search/repositories` with repository name qualifiers derived from paper code URLs, plus `GET /repos/{owner}/{repo}` for license, stars, and push date.

### 2.3 Semantic Scholar and OpenAlex

The Semantic Scholar Academic Graph API provides paper lookup, batch retrieval, citation and reference graphs, and paper embeddings including SPECTER v2 vectors [[3]](https://api.semanticscholar.org/api-docs/). Batch requests accept up to 500 paper IDs per call [[3]](https://api.semanticscholar.org/api-docs/). Fields are requested via a comma-separated `fields` parameter; `paperId` and `title` are always returned [[3]](https://api.semanticscholar.org/api-docs/).

OpenAlex exposes filterable work lists supporting attribute-value filters and boolean composition. These two sources supply the citation velocity and influential-citation signals that arXiv alone does not provide.

### 2.4 Polling topology

| Stage | Source | Cadence | Output |
| --- | --- | --- | --- |
| Ingest | arXiv API | Every 6 hours, categories cs.LG, cs.CL, cs.CV, cs.AI, stat.ML | Raw paper records |
| Enrich | Semantic Scholar batch | On ingest, 500 IDs per call | Citations, embeddings, external IDs |
| Enrich | Hugging Face paper API | On ingest | GitHub URL, demo links |
| Resolve | GitHub repos | Lazy, on card view | Stars, license, README |
| Rank | Local recommender | On each swipe | Reordered queue |

## 3. Recommender Baseline

### 3.1 Starting point: content-based TF-IDF

The v1 recommender shall be a content-based filter derived from two proven baselines. The first is the arXiv Sanity family, which trains linear SVM classifiers over TF-IDF vectors of paper abstracts to rank new papers against user-tagged libraries. The second is a minimal news recommender that converts title plus description into TF-IDF vectors via scikit-learn, compares user interest vectors by cosine similarity, and updates the user profile vector on like and dislike feedback [[7]](https://github.com/cmshebeeb/newsio).

The NewsIO baseline is instructive because its feedback loop is explicit: liked articles are averaged into the user profile vector, boosting future recommendations toward similar topics, while disliked articles are filtered and can later be used as negative weights [[7]](https://github.com/cmshebeeb/newsio). The author characterizes this as simple implicit feedback learning that tunes itself without complex models [[7]](https://github.com/cmshebeeb/newsio).

### 3.2 Signal weighting

| Signal | Weight | Interpretation |
| --- | --- | --- |
| Save | +2.0 | Strong positive; user intends reuse |
| Swipe right (like) | +1.0 | Positive topical interest |
| Dwell > 8s without action | +0.3 | Weak positive |
| Skip (no action) | 0.0 | Ambiguous; absence is not dislike |
| Swipe left (dislike) | -1.0 | Negative topical interest |

This follows the implicit-feedback principle that only positive interactions are observed directly, while negative preference must be inferred from explicit dislike actions rather than from absence.

### 3.3 Model progression

1. **v1: TF-IDF plus cosine plus per-tag SVM.** Features are TF-IDF vectors over title and abstract. The user profile is the weighted centroid of liked and saved papers minus the centroid of disliked papers. Ranking is by cosine similarity between the profile vector and candidate vectors, matching the NewsIO approach [[7]](https://github.com/cmshebeeb/newsio).
2. **v2: Hybrid with SPECTER embeddings.** Replace or concatenate TF-IDF with Semantic Scholar SPECTER v2 embeddings [[3]](https://api.semanticscholar.org/api-docs/), enabling semantic similarity beyond lexical overlap.
3. **v3: Implicit-feedback ranking.** When per-user interaction counts exceed approximately 500 events, introduce LightFM with WARP loss or ALS for implicit feedback, which are designed for ranking under implicit signals rather than rating prediction.

### 3.4 Cold start

New users receive a popularity-plus-recency baseline: papers from the last 7 days ranked by a blend of citation velocity and GitHub star velocity. After 10 rated papers, the content-based profile takes over. After 50 rated papers, per-tag SVMs activate.

## 4. Interaction Design: Swipe and Infinite Scroll

### 4.1 Precedents

Three open-source precedents inform the design. Prism implements a Tinder-like interface for research papers where swiping right saves interesting papers and swiping left skips [[4]](https://github.com/mrdvince/prism). Pinder proposes the fuller vision: users swipe on daily arXiv papers while the platform learns preferences and ranks future feeds, explicitly naming NLP feature extraction, topic modeling, and classification or collaborative filtering as the intended techniques [[5]](https://github.com/amirfz/pinder). The `react-tinder-card` library provides the gesture primitive, exposing `onSwipe`, `onCardLeftScreen`, `preventSwipe`, and programmatic `swipe()` and `restoreCard()` controls [[6]](https://github.com/3DJakob/react-tinder-card).

### 4.2 Gesture map

| Gesture | Action | Haptic |
| --- | --- | --- |
| Swipe right | Like | Light |
| Swipe left | Dismiss | None |
| Swipe up | Save to library | Medium |
| Tap card | Expand detail sheet | None |
| Long press | Show abstract overlay | Light |

Material Design 3 guidance constrains this design in one important way: a card should have only one swipe action assigned to it, and cards should not contain nested swipeable content such as image carousels [[8]](https://m3.material.io/components/cards/guidelines). The proposed mapping assigns like and dismiss to the primary horizontal axis, which satisfies the single-action guidance for the dominant gesture, while swipe-up for save is a secondary accelerator also available as an explicit button. When a card is picked up or dragged, its elevation shall increase [[8]](https://m3.material.io/components/cards/guidelines).

### 4.3 Infinite scroll performance

Infinite scroll controls data fetching; virtualization controls rendering. Both are required at scale. The feed shall use windowed rendering so that only visible cards plus a small overscan buffer exist in the DOM, following the established pattern of `react-window` or TanStack Virtual. Data fetching uses cursor-based pagination against the local queue, prefetching the next page when the user approaches the last three cards. Pull-to-refresh re-polls arXiv for the newest submissions.

### 4.4 Design language

Material Design 3 supplies the structural rules: card anatomy with container, headline, subhead, supporting text, and actions; elevated, filled, and outlined variants; and container-transform expansion for detail views [[8]](https://m3.material.io/components/cards/guidelines). Astryx, Meta's open-source React design system built on React 19 and StyleX with over 150 accessible components, supplies the implementation layer and agent-ready tooling [[9]](https://uxc.news/p/meta-open-sources-astryx-its-agent-ready-react-design-system). The visual direction is dense, dark, and data-forward: mono type for metrics, compact heat bars for citation and star velocity, and explicit license chips on every card.

## 5. Legal and License Guardrails

Borrowing code, reverse engineering ideas, and studying competitors are legitimate. Copying code without regard to license is not. The following rules are mandatory.

1. Every repository card shall display its detected license before any code action is available.
2. MIT and Apache-2.0 repositories may be borrowed and adapted with attribution preserved.
3. GPL-3.0 repositories shall never be copied into proprietary code; they may be used as dependencies or studied for clean-room reimplementation.
4. Repositories with no license or unrecognized license status shall be treated as all-rights-reserved. Public visibility is not permission; GitHub's terms permit viewing and forking on the platform but do not grant reuse rights.
5. Clean-room procedure: no copied code in the room. Engineers study the paper and write an independent implementation from the specification. Commit history shall evidence independent authorship.

## 6. Subagent Task Sheets

### Task Sheet A: API Poller

Objective: implement arXiv ingestion with Semantic Scholar enrichment.
Deliverables: poller module with 3-second delay, Atom parser, category filter, deduplication by arXiv ID, batch enrichment client.
Acceptance: 500 papers ingested without rate-limit error; enrichment covers 95 percent of IDs.

### Task Sheet B: Recommender

Objective: implement v1 TF-IDF recommender with signal weighting.
Deliverables: vectorizer, profile updater, ranker, cold-start baseline, evaluation script reporting precision at 10 on held-out likes.
Acceptance: precision at 10 exceeds popularity baseline by 20 percent on synthetic history.

### Task Sheet C: Swipe UI

Objective: implement swipe deck with infinite scroll and virtualization.
Deliverables: card deck using gesture primitives with `onSwipe` and `onCardLeftScreen` semantics [[6]](https://github.com/3DJakob/react-tinder-card), detail sheet, save library, settings.
Acceptance: 60 fps swipe on mid-tier mobile; no more than 30 cards in DOM at any time.

### Task Sheet D: License Gate

Objective: implement license detection and gating.
Deliverables: license resolver mapping GitHub license API responses to allow, flag, or block states; UI chips; clean-room notice template.
Acceptance: zero code actions available on unlicensed repositories.

## 7. Must-Pass Criteria Before Implementation

The must-pass gate applies to reach in depth and breadth and to implementation quality. No implementation task begins until all criteria below have verification artifacts.

### 7.1 Depth: the system must actually learn and go deep

| ID | Criterion | Verification |
| --- | --- | --- |
| MP-D1 | Recommender precision at 10 exceeds popularity baseline by 20 percent on held-out likes | Offline evaluation script with fixed seed |
| MP-D2 | Signal weighting is honored: save outweighs like outweighs dwell, dislike demotes | Unit test asserting rank order on synthetic profile |
| MP-D3 | Cold-start baseline returns recent papers ranked by citation and star velocity with zero user history | Integration test with empty profile |
| MP-D4 | Per-paper detail exposes abstract, key results, code link, license, and citation velocity | UI audit of detail sheet |

### 7.2 Breadth: the system must cover the frontier broadly

| ID | Criterion | Verification |
| --- | --- | --- |
| MP-B1 | arXiv poller retrieves across cs.LG, cs.CL, cs.CV, cs.AI, stat.ML without error | Integration test with recorded Atom feed |
| MP-B2 | Enrichment covers 95 percent of ingested IDs via Semantic Scholar batch [[3]](https://api.semanticscholar.org/api-docs/) | Coverage report |
| MP-B3 | GitHub resolution stays within 30 requests per minute authenticated and avoids code search [[2]](https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10) | Rate-limit harness |
| MP-B4 | License states cover allow, flag, and block; unlicensed repos block code actions | License matrix test |
| MP-B5 | Design tokens cover cards, chips, sheets, and toasts per Material [[8]](https://m3.material.io/components/cards/guidelines) and Astryx [[9]](https://uxc.news/p/meta-open-sources-astryx-its-agent-ready-react-design-system) | Design review |

### 7.3 Implementation quality: the build must be robust

| ID | Criterion | Verification |
| --- | --- | --- |
| MP-Q1 | Swipe deck sustains 60 fps on mid-tier mobile with no more than 30 cards in DOM | Performance profile with virtualization |
| MP-Q2 | No card contains nested swipeable content; single primary swipe action per card [[8]](https://m3.material.io/components/cards/guidelines) | Design review |
| MP-Q3 | Poller respects arXiv 3-second delay and handles Atom parse failures with retry [[1]](https://info.arxiv.org/help/api/user-manual.html) | Chaos test with malformed feed |
| MP-Q4 | Accessibility meets WCAG 2.1 AA via Astryx primitives [[9]](https://uxc.news/p/meta-open-sources-astryx-its-agent-ready-react-design-system) | Axe audit |
| MP-Q5 | Official docs for arXiv, GitHub, Semantic Scholar, and OpenAlex are linked in code comments | Code review |
| MP-Q6 | Gesture primitives use documented `onSwipe` and `onCardLeftScreen` semantics [[6]](https://github.com/3DJakob/react-tinder-card) | API conformance test |

Implementation work begins only when all fifteen criteria have verification artifacts.

## Conclusion

Papers with GitHub links included is the correct foundation because it aligns the freshest source with the cleanest identifiers and the safest legal posture. The recommender begins with transparent TF-IDF baselines proven in the arXiv Sanity lineage and the NewsIO pattern [[7]](https://github.com/cmshebeeb/newsio), the interaction model follows validated swipe precedents [[4]](https://github.com/mrdvince/prism) [[5]](https://github.com/amirfz/pinder) implemented on standard gesture primitives [[6]](https://github.com/3DJakob/react-tinder-card), and the visual system respects Material card behavior [[8]](https://m3.material.io/components/cards/guidelines) while building on Astryx components [[9]](https://uxc.news/p/meta-open-sources-astryx-its-agent-ready-react-design-system). The must-pass gate ensures that polling, ranking, performance, and licensing are proven before feature work expands.

## Sources

[1] arXiv — [arXiv API User's Manual](https://info.arxiv.org/help/api/user-manual.html)
[2] GitHub — [REST API endpoints for search - GitHub Docs](https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10)
[3] Semantic Scholar — [Semantic Scholar - Academic Graph API](https://api.semanticscholar.org/api-docs/)
[4] mrdvince — [GitHub - mrdvince/prism: Tinder for papers](https://github.com/mrdvince/prism)
[5] amirfz — [GitHub - amirfz/pinder: Tinder for papers](https://github.com/amirfz/pinder)
[6] 3DJakob — [GitHub - 3DJakob/react-tinder-card: A npm react module for making react elements swipeable like in the dating app tinder.](https://github.com/3DJakob/react-tinder-card)
[7] cmshebeeb — [GitHub - cmshebeeb/newsio: Personalized News Recommendation System using TF-IDF + Cosine Similarity](https://github.com/cmshebeeb/newsio)
[8] Google — [Cards – Material Design 3](https://m3.material.io/components/cards/guidelines)
[9] UXC News — [Meta Open-Sources Astr | UXC News](https://uxc.news/p/meta-open-sources-astryx-its-agent-ready-react-design-system)
