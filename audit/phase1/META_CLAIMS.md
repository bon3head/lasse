# META_CLAIMS — primary-source verification of Meta AI session claims

- Source: /workspace/paper-swipe/research/meta_session_raw.md
- Source sha256 checked: 1916bc12decdaf22e02a14b62c44a5404a6ca2917fcf571137ec4172186d1764 — **MATCH** (expected value)
- Checked: Mon Oct 12, 2026 03:00 PM ET
- Verified by Research Arbiter, ROLES #7
- Verdicts: VERIFIED / REFUTED / UNKNOWN. Every URL below was fetched live this session.

**Critical caveat:** the source capture states (lines 9, 181) that the page shows **no arXiv IDs, no repo URLs, no links**: "arXiv IDs and GitHub code links are claimed but not shown as URLs". The Meta assistant's per-paper IDs/repos sat in an artifact that did not load. So no specific ID or repo was *claimed in readable form*; the claim "verified code links" is unauditable. The canonical IDs/repos below are the Arbiter's own lookups, given as reference — they are NOT the Meta session's claims.

## (1) Seed papers — source claim (Turn 7, line 50–51)
> "12 real frontier papers — DeepSeek-R1, DeepSeek-V3, AlphaFold 3, SWE-bench, Llama 3, Mamba, o1, Sora, FlashAttention-3, Qwen2.5, Platonic Representation Hypothesis, Let's Verify Step by Step" / "Each with real authors, venue, date, arXiv ID, signal line, … and verified code links"

| Claim as stated | Verdict | Primary URL | Note |
|---|---|---|---|
| Session's specific arXiv IDs + "verified code links" for all 12 | UNKNOWN | — | Not present in capture (artifact body never loaded). Cannot verify or refute; must be re-derived. |
| "arXiv ID" exists for every one of the 12 | REFUTED | https://www.nature.com/articles/s41586-024-07487-w ; https://openai.com/index/video-generation-models-as-world-simulators/ | AlphaFold 3 is a Nature paper (no arXiv preprint found); Sora is an OpenAI web technical report, no arXiv entry found. |
| "verified code links" for every one of the 12 | REFUTED | https://openai.com/index/video-generation-models-as-world-simulators/ | Sora report: "Model and implementation details are not included in this report." No official code for Sora or o1. |
| DeepSeek-R1 is real | VERIFIED | https://arxiv.org/abs/2501.12948 ; https://github.com/deepseek-ai/DeepSeek-R1 | arXiv title matches; repo 200. |
| DeepSeek-V3 is real | VERIFIED | https://arxiv.org/abs/2412.19437 ; https://github.com/deepseek-ai/DeepSeek-V3 | "DeepSeek-V3 Technical Report"; repo 200. |
| AlphaFold 3 is real | VERIFIED | https://www.nature.com/articles/s41586-024-07487-w ; https://github.com/google-deepmind/alphafold3 | Nature, "Accurate structure prediction of biomolecular interactions with AlphaFold 3"; repo 200. No arXiv ID. |
| SWE-bench is real | VERIFIED | https://arxiv.org/abs/2310.06770 ; https://github.com/SWE-bench/SWE-bench | princeton-nlp/SWE-bench 301-redirects to SWE-bench/SWE-bench (current canonical). |
| Llama 3 is real | VERIFIED | https://arxiv.org/abs/2407.21783 ; https://github.com/meta-llama/llama3 | "The Llama 3 Herd of Models"; repo 200. |
| Mamba is real | VERIFIED | https://arxiv.org/abs/2312.00752 ; https://github.com/state-spaces/mamba | Title matches; repo 200. |
| o1 is real | VERIFIED | https://arxiv.org/abs/2412.16720 | **Brief's trap is wrong:** "OpenAI o1 System Card" IS on arXiv (2412.16720, author OpenAI). No official code repo. openai.com o1 page returned 403 to curl (not evidence of absence). |
| Sora is real | VERIFIED | https://openai.com/index/video-generation-models-as-world-simulators/ | OpenAI technical report (Feb 15, 2024). No arXiv, no code. |
| FlashAttention-3 is real | VERIFIED | https://arxiv.org/abs/2407.08608 ; https://github.com/Dao-AILab/flash-attention | Code lives in flash-attention repo (hopper/ dir), not a separate repo. |
| Qwen2.5 is real | VERIFIED | https://arxiv.org/abs/2412.15115 ; https://github.com/QwenLM/Qwen2.5 | "Qwen2.5 Technical Report". **github.com/QwenLM/Qwen2.5 now 301-redirects to QwenLM/Qwen3** — a link to Qwen2.5 lands on Qwen3. |
| Platonic Representation Hypothesis is real | VERIFIED | https://arxiv.org/abs/2405.07987 ; https://github.com/minyoungg/platonic-rep | Repo 200 (author repo; officialness inferred from author, not confirmed against paper text). |
| Let's Verify Step by Step is real | VERIFIED | https://arxiv.org/abs/2305.20050 ; https://github.com/openai/prm800k | prm800k is the dataset release, not training code. |

## (2) arXiv API etiquette — source claim (line 113, 183)
> "arXiv sequential, 3s delay, page 100" / "ArxivPoller(delay_seconds=0) now clamps to max(0, 3.0) — 3s politeness floor"

| Claim as stated | Verdict | Primary URL | Note |
|---|---|---|---|
| 3-second delay between calls | VERIFIED | https://info.arxiv.org/help/api/user-manual.html ; https://info.arxiv.org/help/api/tou.html | Manual: "we encourage you to play nice and incorporate a 3 second delay". ToU: "no more than one request every three seconds, and limit requests to a single connection". |
| Sequential polling | VERIFIED | https://info.arxiv.org/help/api/tou.html | Consistent with "single connection". |
| Page size 100 (as arXiv guidance) | UNKNOWN | https://info.arxiv.org/help/api/user-manual.html | arXiv does NOT state 100. Stated: max_results default 10; "limited to 30000 in slices of at most 2000 at a time"; >30,000 → HTTP 400; "refine queries which return more than 1,000 results, or at least request smaller slices". 100 is a compliant design choice, not a documented rule. |
| Code "max(0, 3.0)" enforces a 3s floor from delay_seconds | REFUTED (logic) | — | As written, max(0, 3.0) is always 3.0 and ignores the input; a floor is max(delay_seconds, 3.0). Wording-level only; impl not on box. |

## (3) Semantic Scholar batch — source claim (line 113, 183)
> "S2 batch 500 IDs/call"

| Claim as stated | Verdict | Primary URL | Note |
|---|---|---|---|
| POST /graph/v1/paper/batch takes 500 IDs per call | VERIFIED | https://api.semanticscholar.org/api-docs/graph | "Can only process 500 paper ids at a time." Also 10 MB / 9999 citations caps; accepts ARXIV:<id>. (Author batch is 1,000.) |

## (4) GitHub search — source claim (line 94, 113, 183)
> "github_search_limiter() caps at 30/min auth, 10/min unauth" / "lazy GitHub resolve (cached, no code-search endpoint)"

| Claim as stated | Verdict | Primary URL | Note |
|---|---|---|---|
| Search: 30 req/min authenticated | VERIFIED (qualified) | https://docs.github.com/en/rest/search/search | "up to 30 requests per minute for all search endpoints except for the Search code endpoint." |
| Search: 10 req/min unauthenticated | VERIFIED | https://docs.github.com/en/rest/search/search | "For unauthenticated requests, the rate limit allows you to make up to 10 requests per minute." |
| "no code-search endpoint" | REFUTED | https://docs.github.com/en/rest/search/search | GET /search/code exists: "requires you to authenticate and limits you to 10 requests per minute"; default branch only, files <384 KB. If meant as "our design doesn't use it", reword; as a fact about GitHub it is false. |
| Single 30/min auth cap is correct for all search | REFUTED | https://docs.github.com/en/rest/search/search | Code search is 10/min auth; issues semantic/hybrid search is also 10/min. A flat 30/min limiter would exceed these. |

## Summary
- VERIFIED: 17
- REFUTED: 5
- UNKNOWN: 2

## Must NOT reach the spec
1. Any arXiv ID or code link attributed to the Meta session (none were visible; re-derive from table above).
2. "All 12 papers have arXiv IDs" — AlphaFold 3 and Sora do not.
3. "All 12 have verified code links" — o1 and Sora have no official code.
4. "o1 has no arXiv paper" — false; 2412.16720 exists (correct the brief's assumption too).
5. github.com/QwenLM/Qwen2.5 as a stable link — redirects to Qwen3.
6. "no code-search endpoint" — GET /search/code exists (auth required, 10/min).
7. A flat "30/min authenticated" cap for all GitHub search — code search is 10/min.
8. "page size 100" cited as arXiv guidance — not stated; actual limits 2000/slice, 30000 total.
9. "max(0, 3.0)" as the delay-floor formula — use max(delay_seconds, 3.0).
