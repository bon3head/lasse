# U0 gate rulings 5 (Plan Auditor, 2026-10-25 6:00 PM ET), D2 bar-3 repo source, at the D2 launch gate (prompt 3a53610c)
Log-only. spec/briefs/D2.md 0a44628d is not edited. Its bar 3 text ("R >= 6 distinct real repos that Verdict picks and labels") stays. Moving the pick to another lane would be a change to a locked bar.

1. Verdict picks and labels the bar-3 repos, as the locked brief says. This is a hold-out, the same kind Verdict seals for B2, not a self-grade: Verdict has no stake in D2's output, and the builder never sees the set. Unlike D1's papers, which the builder needed as inputs, these are scoring inputs only.
   - Blindness guard: before D2 posts RESULT, Verdict logs a receipts line with the set's sha256. The set is canonical JSON of [{url, commit_sha, expected Detection}] for R >= 6 repos: at least 2 Python, 2 non-Python, and 2 with no detectable test runner.
   - Verdict scores only that logged set. No repo or label may be added, dropped or relabeled after D2's head sha is posted.
   - The set is not given to D2, Lingxi or any builder.
   - Toy: a set hashed before D2's RESULT and scored as logged PASSES. A set logged after D2's RESULT, a label changed after the hash, or a set with fewer than 2 no-runner repos FAILS bar 3.
2. This file binds Verdict only. It puts no constraint on D2, so RULINGS_3 item 3 does not require D2 prompt 3a53610c to quote it.
