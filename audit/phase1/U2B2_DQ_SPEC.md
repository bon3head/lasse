# U2b.2 d_q metric spec (brief-level; plan e2ad59cf; Plan Auditor gate)
Supersedes the 07:08 PM ET d_q wording for computation only. PLAN L31 bars and locks 723389fc, b456338a unchanged.
1. Split: per persona, rated papers split per PAPER 80/20 by sha256(salt || persona_id || paper_id), salt fixed and recorded in U2b.2.json. Never Python hash().
2. Train on the visible split only.
3. Visible score: NDCG@8 with visible papers left in the candidates, relevance from visible labels (in-sample fit reference).
4. Hold-out score: NDCG@8 over candidates with visible papers excluded, relevance from hold-out labels only.
5. d_q = visible - hold-out per unit q = (persona, seed). Degeneracy is checked AFTER exclusion: a unit with no positives on either side is degenerate, reported with its id, and excluded from sigma_d.
6. Validity stop: if more than 50% of units are degenerate, the metric is invalid; stop and report, no sigma_d emitted.
7. sigma_d = pooled SD of d_q over non-degenerate units, >=3 seeds per persona; per-persona SDs reported as secondary. Report n_units, n_degenerate.
8. Hold-out here is harness-local, never the sealed U2 set (seal 94fb621c untouched).
9. Restart is a new run by Justin's order, logged as such; the killed run's counter is not reset or reused.
