# Lassë context pack: start here

This folder holds the Lassë project context collected on the box on Dec 15, 2026, so a CLI agent can continue, iterate, and take stock. It is local only. Nothing was committed or pushed.

Read in this order:
1. CONTEXT.md: what Lassë is, timeline, unit status, where it stopped, blockers, open PRs, decisions waiting on Justin, sources, next steps.
2. The repo itself at origin/main (e31d1470): README.md, audit/phase1/PLAN_V2_TRACK.md (v2 plan), spec/SPEC_V2.md, audit/receipts.log, audit/phase1/U0_GATE_RULINGS*.md, spec/briefs/.
3. status/lasse_seq.txt: the last fleet state on Oct 26, 2026 (C6 errored, B2r prompt gate-passed).
4. handoffs/b2r/B2R_PROMPT.md: the gate-passed B2r launch prompt 301c5eff, not on main.
5. reviews/: Verdict end-check reports (REPORT.md files), review scripts, logs, PR bodies, and small screenshots.

Folders:
- plans/: v1-era load-balance drafts and pre-start receipts from /workspace/lasse.
- status/: receipts subset, Lingxi sequence log, C1 router test snapshot.
- reviews/<unit>/: review material per unit, with repo checkouts and fixtures removed.
- handoffs/: handoff envelopes, launch prompts, generator versions. handoffs/intake/ holds Lassë envelopes from the Dec 12 intake copy.
- github/: PR list (all states), issues, branches, main commits, and the four open PR bodies, read Dec 15, 2026.
- memory/: verbatim RecallMemory facts about Lassë.
- overview/: the "Lasse v2" section of the Dec 10 project overview.
- SCREENSHOTS_INDEX.tsv: every screenshot in this pack and its source.
- SKIPPED.tsv: every candidate file left out, with the reason.
- MANIFEST.json: source path, pack path, size, sha256, mtime for every file.

Secrets: pack copies were scrubbed. 33 GitHub download token values in reviews/c5-review/raw/auditdata_main.json were replaced with [REDACTED]. The secret-pattern grep on the pack is empty.
