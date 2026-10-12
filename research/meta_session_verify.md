# Meta.ai share claim check (0KExDymlbI)

- Checked: 2026-10-12 ~2:58 PM ET
- Source capture: `research/meta_session_raw.md` sha256 `1916bc12decdaf22e02a14b62c44a5404a6ca2917fcf571137ec4172186d1764`
- Rule: fold only VERIFIED items into the brief/spec. Do not reopen PLAN.md. Build continues.

## Engineering claims (vs Phase 0 FINDINGS + in-repo MVP)

| Claim (assistant Turn 13/15) | Verdict | Evidence |
|---|---|---|
| ArxivPoller(delay_seconds=0) clamps to 3.0 | VERIFIED | FINDINGS §1 MP-Q3 PASS; poller 32/32 |
| github_search_limiter 30/min auth, 10/min unauth | VERIFIED (code) | rate_limits helpers exist; no live GitHub client (FINDINGS §3) |
| SIGNAL_WEIGHTS MappingProxyType (mutation TypeError) | VERIFIED | FINDINGS §1 MP-D2 PASS |
| License BLOCK/FLAG grant zero code actions | VERIFIED (logic) | scratch license_gate 20/20; in-repo package name still broken (FINDINGS §1) |
| HARD_DOM_CAP=30 / VirtualizedDeck clamp | VERIFIED (snippet) | FINDINGS §1 MP-Q1 PASS; full swipe-ui suite 0/36 vs stub exports |
| Evaluation requires seeds 42, 7, 123 | VERIFIED | FINDINGS §1 evaluation MP-D1 PASS (synthetic corpus; P@10=1.0 claim is weak, SCOPE cut #6) |
| Poller → S2 → GitHub → UI end-to-end | REFUTED | FINDINGS §3: no glue, no UI fetch, no GitHub client |
| "All suites pass" / handoff expect PASS | REFUTED | license-gate in-repo ERROR; swipe-ui 0/36; recommender root-only |
| 15 must-pass criteria in loaded spec artifact | UNKNOWN | Spec artifact body did not load in public share; in-repo `paper-swipe-aggregator-spec.md` is the local copy |
| 33 files in impl/, no pycache | NEEDS_REVIEW | Local tree exists under `mvp/meta-ai-v0/impl/`; exact file count not re-hashed this pass |

## Paper / provenance claims (Turn 7)

| Claim | Verdict | Notes |
|---|---|---|
| 12 named "frontier" papers are real with arXiv IDs and verified code links | UNKNOWN | Share text names titles only; no arXiv IDs or URLs in the DOM capture. Do not invent IDs. |
| Authors, venues, dates shown as real | UNKNOWN | Not present in capture text |

Named titles only (no IDs to resolve this pass): DeepSeek-R1, DeepSeek-V3, AlphaFold 3, SWE-bench, Llama 3, Mamba, o1, Sora, FlashAttention-3, Qwen2.5, Platonic Representation Hypothesis, Let's Verify Step by Step.

## Product decisions already locked (do not re-open from this share)

- Paper-first + HF Papers bridge, clean-room not rip, TF-IDF v0 / SPECTER2 v1, widen license gate: already in brief/SCOPE/PLAN.
- Save weight 2.0 kept (PLAN open-not-blocking).

## Fold into brief? 

- None from this pass. VERIFIED engineering items already reflected in FINDINGS + SCOPE. UNKNOWN paper IDs stay out until Research Arbiter resolves live arXiv/S2 URLs.
- Capture gaps (collapsed thinking, unloaded artifacts, unavailable HANDOFF panel) stay documented in `meta_session_raw.md` only.

## Next (not blocking U1)

- Research Arbiter: if Justin wants those 12 titles resolved, look up live arXiv/S2 URLs and write a separate receipt. Optional.
