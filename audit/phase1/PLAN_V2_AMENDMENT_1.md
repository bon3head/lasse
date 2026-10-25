# PLAN_V2_TRACK amendment 1 (2026-10-25 2:33 PM ET, Plan Auditor; logged, not re-gated per v1.22g)
Base: PLAN_V2_TRACK.md v2.3 8f1e711e (committed 7867578). This amendment adds no scope and changes no bars.

1. V0 results (sources.json 1c385c96) that bind U0:
   - The embedding base is allenai/specter2_base (Apache-2.0), plus the SPECTER2 proximity adapter. The alternative is SciNCL (MIT). Input is title + sep_token + abstract, with max_length 512.
     - CPU cost: the only figure is a box measurement, not a source claim (MEASURED_ON_BOX): about 400 abstracts took 24 s for SPECTER2 base and 19 s for SciNCL on 8 vCPU. U0 must re-measure with the adapter active.
   - The reproducibility source is the NeurIPS Paper Checklist (version UNVERIFIED; U0 pins the version it cites) and the Pineau ML Reproducibility Checklist v2.0 (Apr 7, 2020). There is no "ICML checklist"; drop that wording.
   - PaperBench lives at openai/frontier-evals (MIT). Use only its rubric structure (weighted requirement tree with Result Match, Execution and Code Development leaves).
   - Papers with Code is not live (302 redirect to HF Trending). A2b drops it and links repos from HF Papers and GitHub. The PwC ML Code Completeness Checklist (5 items, MIT) may still be cited for D1.
   - Ingest limits come from V0:
     - arXiv: 1 request every 3 s, single connection.
     - GitHub: 5,000 per hour with auth.
     - OpenAlex: per its tier.
     - HF Papers limits and the OpenAlex no-key daily budget are UNVERIFIED. A2a and A2b must set conservative caps and log them as assumptions.
   - D3 may emit only these handoff formats: `cursor://anysphere.cursor-deeplink/prompt?text=`, `agent -p`, `claude -p` and `codex exec`. Everything else is copy or download only.
