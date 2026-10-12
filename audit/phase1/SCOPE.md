# Phase 1 Scope — Lassë live-data MVP (keep/cut)
- **Author:** Jolt (product cut), 2026-10-12 ~2:55 PM ET
- **Input:** `audit/phase0/FINDINGS.md` sha256 `550dcfaaa7ae0da3a2e8c63920133508443435b37edd0624960dca425978d5d1` (verified)
- **Goal:** one real paper fetched live from arXiv, ranked, swiped in the UI, with tests that assert on that path.
- **Rule:** keep it only if the live path breaks without it. Everything else waits until the first live swipe works.

## KEEP (must ship in Phase 1)
1. **E2E poller → recommender → UI path (#1).** KEEP, P0. This is the MVP; FINDINGS §3 says the path does not exist. Done means one thin backend endpoint (poller → recommender → JSON) plus a UI fetch, with one E2E test against a recorded live arXiv response and one opt-in live smoke test.
2. **swipe-ui 0/36 (#2).** KEEP, P0, reduced. Get the gesture, deck, and virtualization tests green against real exports. Tests that only cover design tokens or a11y polish are deferred, not deleted.
3. **license-gate unimportable (#3).** KEEP, P0, cheap. Rename `license-gate` to `license_gate` and fix the relative import. The logic already passes 20/20 and kills 5/5 mutants (FINDINGS §1, §5), so this is a rename, not a rewrite.
4. **Root-only imports (#7).** KEEP, P0, cheap. One `pyproject`/conftest so every suite runs from any directory. Unattended E2E runs depend on it.
5. **Hybrid rec weakly tested, 3/6 mutants survived (#5).** KEEP, P1. Add asserts that kill RC3, RC5, and RC6. Live ranking is the product, and 50% mutation coverage means it can silently go wrong.
6. **Synthetic P@10=1.0 (#6).** KEEP, P1, reframed. Precision of 1.0 on a synthetic corpus proves nothing. Replace it with a frozen snapshot of a real arXiv pull plus a held-out preference fixture, and report the real number even if it's ugly. Delete the 1.0 claim from any docs.
7. **Bandit XML/urlopen (#8).** KEEP, P1, partial. Swap `ET.fromstring` for `defusedxml` because the live feed is untrusted input. The `urlopen` hits (B310) are accepted risk on fixed https arXiv/S2 URLs; add a scheme assert and close them.
8. **No `type:module` (#9).** KEEP, P0, one line. It's trivial and it removes noise from E2E runs.

## CUT (deferred out of Phase 1)
9. **Multi-artifact strictest-wins gate (#4).** CUT. A live MVP over arXiv papers doesn't need multi-artifact license arbitration yet. The single-artifact gate is enough. Revisit when GitHub repo resolution exists, since FINDINGS §3 says there's no GitHub client today.
10. **Tokens/a11y incomplete (#10).** CUT from the Phase 1 gate. Keep a minimum of keyboard swipe plus one live-region announcement. Full `sheet`/`toast` tokens and `a11yPairs` move to Phase 2. Their tests stay in place and are marked skip with a reason, not deleted.

## Also out of scope
- OpenAlex (docs only), the GitHub search client, a DB, and accounts. Semantic Scholar enrichment is optional on the live path and must fail open.

## Phase 1 exit (all required)
- One command boots the backend and UI and shows real arXiv cards fetched in that run.
- The E2E test passes on a recorded live response. Live smoke passes when `LASSE_LIVE=1` is set.
- All Python suites pass from the repo root and from their own directories. The kept swipe-ui tests are green.
- Recommender mutants RC3, RC5, and RC6 are killed.
- No synthetic metric appears in the README.
