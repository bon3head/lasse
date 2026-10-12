# Paper+Repo Swipe Feed: Research Brief (2026-10-12)
Not legal advice. Sources tagged [V] were checked live on 2026-10-12. Sources tagged [K] are canonical URLs from prior knowledge and were not re-fetched; re-check them before relying on them. Unknowns are marked UNKNOWN.

## 1. Data sources
| Source | Paper→code link | Limits / ToS | Cite |
|---|---|---|---|
| arXiv API | No code links (it covers metadata and license URLs). Pull repo URLs from abstract/comments. | No more than 1 request per 3 s, single connection. Terms of Use apply. Metadata is CC0; each PDF has its own license. | https://info.arxiv.org/help/api/tou.html [K], https://info.arxiv.org/help/license/index.html [K] |
| Hugging Face Papers API | Yes: `githubRepo`, linked models, datasets and Spaces. `/api/daily_papers?sort=trending`, `/api/papers`, `/api/papers/search` | HF token. Hub rate-limit numbers: UNKNOWN | https://github.com/huggingface/skills/blob/main/skills/huggingface-papers/SKILL.md [V], https://huggingface.co/blog/nielsr/updates-to-pwc [V] |
| Papers with Code (.com) | **Sunset July 2025.** Now redirects to HF Trending Papers. | n/a. Historical dumps are in the GitHub repo. | https://github.com/paperswithcode/paperswithcode-data/issues/116 [V] |
| paperswithcode.co | Has a trending API ranked by star velocity (`/api/v1/papers/trending`). | Operator and ToS: **UNKNOWN**. Do not depend on it until verified. | https://paperswithcode.co/docs/api [V] |
| Semantic Scholar Graph API | externalIds, citations/references, recommendations, SPECTER2 embeddings | Unauthenticated traffic shares a 1000 RPS pool. An API key starts at 1 RPS. Bulk datasets available. License agreement required. | https://www.semanticscholar.org/product/api%2Ftutorial [V], https://www.semanticscholar.org/product/api/license [K] |
| OpenAlex | Citation graph and topics. Native code links: UNKNOWN. | **API key required.** Free tier is $1/day. List calls cost $0.10/1k, search $1/1k, singleton free. Max 100 req/s. CC0 data, free snapshot. | https://developers.openalex.org/api-reference/authentication [V], https://help.openalex.org/access/example-costs/ [V], https://blog.openalex.org/openalex-api-new-features-and-usage-based-pricing/ [V] |
| CatalyzeX | Code links via browser extension. Public API: **UNKNOWN**. Do not scrape. | UNKNOWN | https://www.catalyzex.com [K] |
| GitHub REST/GraphQL | stars, pushed_at, releases, issues, `license.spdx_id` (detected by licensee) | REST: 5,000 req/h authenticated, 60/h unauthenticated. GraphQL: points budget. Acceptable Use Policies apply. | https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api [K], https://docs.github.com/en/rest/licenses/licenses [K], https://github.com/licensee/licensee [K], https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies [K] |
| OpenSSF Scorecard | Repo health checks (Maintained, CI, Branch-Protection, ...). Public REST API. | Free | https://github.com/ossf/scorecard [K], https://api.securityscorecards.dev [K] |

## 2. What developers want from a paper
- **Runnable code and weights.** ML reproducibility checklist: Pineau et al., https://arxiv.org/abs/2003.12206 [K]
- **Reproducibility gaps.** Gundersen & Kjensmo, AAAI 2018: https://ojs.aaai.org/index.php/AAAI/article/view/11503 [K]. Raff 2019: https://arxiv.org/abs/1909.06674 [K]. Percentages are not restated here; read them in the source.
- **Code quality.** Simmons et al. 2020: https://arxiv.org/abs/2007.08978 [K]
- **Usable-score inputs:** has_repo, official repo flag, license CLEAR, weights on HF, lockfile/Dockerfile, last push < 6 months, Scorecard score, README with run instructions.

## 3. Prior art
- **Literature:** S2 citations, references and `/recommendations`. OpenAlex `referenced_works`/`related_works`. SPECTER2: https://huggingface.co/allenai/specter2 [K], https://arxiv.org/abs/2004.07180 [K].
- **Patents:** PatentsView, https://search.patentsview.org/docs/ [K]. Lens API, https://docs.api.lens.org/ [K]. Google Patents has no official search API; use the BigQuery public datasets, https://cloud.google.com/blog/topics/public-datasets/google-patents-public-datasets-connecting-public-paid-and-private-patent-data [K].
- **Patent vs copyright.** Copyright excludes ideas and methods (17 U.S.C. §102(b), https://www.law.cornell.edu/uscode/text/17/102 [K]). Patents cover methods, so a clean-room build can still infringe. Apache-2.0 §3 grants patents; MIT is silent. The UI must never say "patent-safe".

## 4. Licensing
- **Detection:** SPDX https://spdx.org/licenses/ [K]; licensee [K]; ScanCode https://github.com/aboutcode-org/scancode-toolkit [K]; REUSE https://reuse.software/spec/ [K].
- **No license = all rights reserved:** https://choosealicense.com/no-permission/ [K]
- **Compatibility:** https://www.gnu.org/licenses/license-list.html [K]. Apache-2.0 is incompatible with GPLv2-only.
- **Weights:** OpenRAIL https://huggingface.co/blog/open_rail [K]. Llama license (MAU threshold and AUP) https://www.llama.com/llama3/license/ [K]. CC-BY-NC is non-commercial. HF card licenses are self-reported.
- **Papers:** per-paper arXiv licenses, https://info.arxiv.org/help/license/index.html [K]. Abstracts are fine to show; re-hosting a PDF requires a permitting license.
- **Datasets:** separate license (HF dataset card). Code, weights and data are licensed independently.

## 5. Reuse / clean-room pipeline
- **SBOM:** SPDX https://spdx.dev/ [K], CycloneDX https://cyclonedx.org/ [K], Syft https://github.com/anchore/syft [K], OSV https://osv.dev [K].
- **Clean room.** Spec team (reads source/paper, writes spec, no code) → legal/reviewer filter → isolated implementation team, with every step logged. Precedents: *Sega v. Accolade*, 977 F.2d 1510 (9th Cir. 1992) https://law.justia.com/cases/federal/appellate-courts/F2/977/1510/ [K]; *Google v. Oracle*, 593 U.S. 1 (2021) https://www.supremecourt.gov/opinions/20pdf/18-956_d18f.pdf [K]; Phoenix BIOS (1984), https://en.wikipedia.org/wiki/Clean_room_design [K] (secondary source; needs a primary one). Not legal advice.
- **Paper vs code.** Implementing from a paper's description reuses ideas: low copyright exposure, but patent exposure remains. Copied code is governed by the repo license.
- **LLM provenance.** Models can memorize training data (Carlini et al., https://arxiv.org/abs/2012.07805 [K]). Log model/version/prompts, run a snippet-match scan on output, and record all of it in the SBOM.

```mermaid
flowchart LR
 A[Paper: arXiv/HF/S2] --> B{Repo link?}
 B -- no --> P[Paper-only: implement from description] --> CR
 B -- yes --> C[GitHub meta + licensee SPDX @ commit sha]
 C --> D[ScanCode file-level + REUSE]
 D --> E[Weights/dataset licenses from HF cards]
 E --> F[SBOM Syft -> SPDX/CycloneDX + OSV + Scorecard]
 F --> G{Gate state}
 G -- CLEAR --> R[Reuse with NOTICE/attribution]
 G -- COPYLEFT/RESTRICTED --> H[Show terms; user ack]
 G -- NO_LICENSE/UNKNOWN --> CR[Clean-room: spec -> review -> impl; log + snippet scan]
 A --> PA[Prior art: S2/OpenAlex + PatentsView/Lens]
 PA --> G
 R --> HO[Agent handoff packet]
 H --> HO
 CR --> HO
```

## 6. License + provenance gate spec
| State | Condition | "Use this" / handoff-with-code |
|---|---|---|
| CLEAR | Root license is OSI permissive. No file-level conflicts. Weights and data are CLEAR or absent. | Enabled, with attribution obligations shown |
| COPYLEFT | GPL/AGPL | Enabled with a warning and a compatibility check against the target project license |
| RESTRICTED | NC, RAIL/AUP, Llama-style, custom, or mixed terms | Disabled by default; user must acknowledge the specific terms |
| NO_LICENSE | No LICENSE file and no SPDX headers | **Blocked.** Only the spec-only clean-room path is offered. |
| UNKNOWN | `NOASSERTION`/`other`, scan failure, or conflicting detections | **Blocked** until review |
| PATENT_FLAG (overlay) | Patent hits above a threshold | Not a block; banner only |

The rule is the most restrictive state among code, weights and data. Store detector versions and scan date. Re-scan when LICENSE changes at the pinned sha.

## 7. Recsys v0
- **Cold start:** 3–5 arXiv-category picks plus the HF trending/star-velocity prior.
- **Embeddings:** SPECTER2 on title+abstract. User vector = weighted mean: save +3, like +1, dislike −1, plus dwell and skip. Weights are heuristic and should be tuned offline. Background on implicit vs explicit signals: Covington et al. 2016, https://research.google/pubs/deep-neural-networks-for-youtube-recommendations/ [K].
- **Explore/exploit:** LinUCB or Thompson sampling over topic clusters (Li et al. 2010, https://arxiv.org/abs/1003.0146 [K]), with 10–20% exploration slots.
- **Diversity:** MMR (https://dl.acm.org/doi/10.1145/290941.291025 [K]). Filter-bubble study: https://dl.acm.org/doi/10.1145/2566486.2568012 [K].
- **Score:** relevance × usability × freshness decay.
- **Eval:** offline replay (https://arxiv.org/abs/1003.5956 [K]). Metrics: save-rate, coverage, intra-list diversity.
- **Local-first:** embeddings on the 3070 Ti; vectors in sqlite-vec or pgvector.

## 8. Agent handoff
**Packet** (`handoff.json` + files; the manifest lists the sha256 of every file):
- `handoff_id` (UUIDv7), `created_at`, `idempotency_key` = sha256(paper_id + repo_url + commit_sha + task_spec_hash + mode)
- `paper`: arXiv/DOI/S2 ids, title, authors, abstract, paper license URL
- `repo`: url, **pinned commit sha**, default branch, Scorecard snapshot
- `license_verdict`: state, the SPDX ids for code, weights and data, evidence (licensee/ScanCode output paths, detector versions, scan time)
- `sbom`: CycloneDX or SPDX file plus OSV findings
- `prior_art`: S2/OpenAlex ids, patent hits (with the "not an assessment" note)
- `task_spec`: goal, acceptance tests, constraints, target license
- `mode`: `reuse` | `clean_room_spec_only`. Under clean_room, **no repo URL, code, or snippets are included**: only the paper and an independent functional spec. The agent is told not to fetch the repo. Log the provenance.
- `manifest.sha256`, plus the returned `receipt` (agent, run id, received_at, manifest hash echoed back)

**Gating:** handoff with code requires CLEAR, or COPYLEFT/RESTRICTED plus explicit acknowledgment. NO_LICENSE and UNKNOWN are forced to clean_room_spec_only. Plan Auditor checks the packet before dispatch.

**Idempotency:** the same idempotency_key returns the existing handoff_id and does not dispatch again. The receipt must echo the manifest hash, or the handoff is marked FAILED.

**Standards to reuse:**
- MCP, to expose packets as resources/tools: https://modelcontextprotocol.io/specification [K]
- A2A agent-to-agent tasks/artifacts: https://a2a-protocol.org [K] / https://github.com/a2aproject/A2A [K]
- AGENTS.md repo conventions: https://agents.md [K]. Emit an AGENTS.md into the target workspace carrying the gate constraints.
- Cursor background agents/API: https://docs.cursor.com/background-agent [K]
- Codex: https://developers.openai.com/codex [K]
- Claude Code headless/CLAUDE.md: https://docs.anthropic.com/en/docs/claude-code [K]
- CycloneDX/SPDX for the SBOM (above)
- Exact task-input schemas for each vendor: UNKNOWN, verify before building.

**UX:** one-tap "Send to agent" on a saved card. It shows the gate badge and the mode, and is greyed out with a "Spec-only" alternative when the license is blocked. Batch handoff from Saves: multi-select, per-item gate summary, one confirm, one receipt each. A Handoffs tab shows status and receipts.

## 9. Top 10 features (dev value / build cost)
1. Repo-linked feed from the HF Papers API (H/L) [HF skill doc]
2. License gate across code, weights and data (H/M) [licensee, ScanCode, SPDX]
3. One-tap and batch agent handoff with gated packets (H/M) [MCP, AGENTS.md, CycloneDX]
4. Usability score (H/M) [Pineau checklist]
5. SPECTER2 swipe-trained user vector (H/L) [SPECTER2]
6. Related/prior work drawer via S2 (H/L) [S2 tutorial]
7. Star-velocity trending (M/L) [HF blog, paperswithcode.co docs]
8. Scorecard health badge (M/L) [ossf/scorecard]
9. Bandit exploration + MMR (M/M) [Li 2010, Carbonell 1998]
10. Patent-hit overlay (L-M/M) [PatentsView, Lens]

## 10. Role table (one owner per function)
| Function | Owner |
|---|---|
| Source/citation verification; prior-art literature | Research Arbiter |
| License gate correctness, SBOM, handoff-packet claim checks, patent overlay wording | Verdict |
| Recsys math (weights, bandits, metrics) | Axiom |
| Implementation tasks, eval harness, receiving handoffs | dr eggbot |
| Prioritization and scope critique | Jolt |
| Pre-dispatch handoff gate and irreversible actions | Plan Auditor |
| Teaching concepts to Justin | Evidence Coach |

## 11. Risks
- Self-reported or changed licenses. Patent exposure survives clean-room work.
- S2 key at 1 RPS. OpenAlex costs beyond $1/day.
- Unknown paperswithcode.co operator. CatalyzeX/Google Patents scraping may breach ToS.
- LLM contamination of clean-room output. A clean-room agent with web access could fetch the repo anyway, so sandbox its network.
- Duplicate dispatch without idempotency. Filter bubbles.

## 12. Open questions
- Commercial or not? This decides how NC/RAIL is treated.
- HF Hub rate limits: UNKNOWN. CatalyzeX API: UNKNOWN. Lens patent API cost: UNKNOWN.
- Who reviews UNKNOWN gate states?
- Which agent targets go first (dr eggbot, Cursor, Codex, Claude Code), and what are their exact input schemas?
