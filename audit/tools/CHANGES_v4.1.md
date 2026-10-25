# handoff generator v4.1 (audit/tools/gen_handoff.py)

Base: v4 93151aa8895729dcf0dfec586aa97f5bc5422a2635fb26187efed7a2730a6686. Full diff: reports/v4_93151aa8_to_v4.1.diff.
Why: a PR head merged or rebased onto main after launch (C4 9f6e58e3 = merge of main 59449452; D3, C6 next) fails
the v4 compare check (merge base must equal the launch base). Fixed in the generator, not per unit.

1. Optional units-entry field `updated_base` (full 40-hex sha, not equal to `base`). `base` stays the launch base.
   Absent -> every v4.1 branch is skipped; the packet bytes equal v4's except generator_sha256 (checked: D2 at
   GENERATED_AT 2026-10-25T22:33:25Z with the v4 units reproduces 29848287 after substituting generator_sha256 only).
   updated_base with redo, or on a v1 unit, exits 2 (not supported).
2. With updated_base:
   - the launch line is still checked for base=<base8> (375c27fd for C4);
   - <UNIT>/compare.json must be compare/<updated_base>...<head>: base_commit == merge base == updated_base,
     behind_by 0, ahead_by == the number of commits the compare lists, and those commits == the PR commits
     (the merge commit included). The changed-file list, off-brief and brief checks use this comparison;
   - a picked receipts line `| unit=<UNIT> | phase=result |` with head=<head8> and base=<updated_base8> is required
     (else exit 2), and it must be the latest picked phase=result line for the unit (else exit 2);
   - merge head: its parents must include updated_base, the other parents must be PR commits, and the result
     line's merge_parents= must equal the parents in order (hex prefixes) (else exit 2). One-parent head
     (rebase): a result line that names merge_parents= exits 2;
   - new backed claim verified.bases {launch_base, updated_base, merge_parents, head, launch/result receipt lines,
     compare, ahead_by, behind_by}; packet fields launch_base_sha, updated_base_sha, merge_parents,
     result_receipt_line; pr.merge_base = updated_base plus pr.launch_base / updated_base / merge_parents /
     pr_base_sha; file_list_check.compare_from = updated_base;
   - base content (base_tree_<updated_base8>.json, <UNIT>/base/<repo path>, base_contains / base_regex_absent /
     json_keys_added / blob_unchanged / allowance checks) is read at updated_base. A finding whose base_contains or
     base_regex_absent check does not hold there is emitted as a discrepancy (finding_text, launch_base,
     updated_base, unbacked_checks), backed by new passing checks (`not_contains`, or `regex` for a failed
     regex_absent, or the tree lacking the path) plus the finding's other checks; never a crash.
3. Minutes with updated_base: "about N of M agent-min" on that result line is the source (preferred over the PR
   body; recorded in verified.agent_minutes.source and agent_minutes.source). N and M must equal the units entry and
   M the launch budget. A PR-body minutes form that differs is a backed discrepancy (new check `not_equals`). If the
   result line has no minutes, the v4 PR-body path is used and the source says so.
4. v4 compare-check failure (no updated_base) now appends a hint: merge base, behind, ahead, PR commits, head
   parents, "a head merged or rebased onto main needs updated_base in the units entry". stderr only.
5. Tests: tests/fixtures/inputs-c4-eb60f469 (main eb60f469, head 9f6e58e3, compare from 59449452, base at 59449452)
   is a new copy; the old inputs-c4-b848cab0 fixture is unchanged. The 5 C4 tests use the new fixture. New tests
   (each fails on v4 93151aa8): merged head passes with updated_base; fails exit 2 without it; missing result line
   exits 2; wrong merge parent exits 2. 31 pass (reports/pytest_v41_output.txt; on v4: reports/pytest_v41_tests_against_v4_93151aa8.txt).
6. Units: make_units_v4.py C4 entry: head 9f6e58e3, updated_base 59449452, pick + `\| unit=C4 \| phase=result \|`,
   minutes [7, 60]; model_and_tier field agent_minutes_self_reported renamed agent_minutes_in_pr_body (6, still
   checked against the body). SHA256SUMS regenerated (was stale).

# handoff generator v4 (audit/tools/gen_handoff.py)

Base: v3 fc8ca66a97fdc23e1eeddfaa3b35258b641e8160722191205b106ba9f0fab78a. Full diff: reports/v3_fc8ca66a_to_v4.diff.
Units: audit/tools/handoff_units.json 43668529… = main's 36201ca2 entries unchanged + C4 entry + code_root_prefixes
(built by audit/tools/make_units_v4.py; it rebuilds the same bytes).

These v3 guards are kept and still tested: the refusal under -O, exit 2 when the blind list is missing or empty,
exit 3 for an unbacked claim, exit 2 for a stale main without --allow-stale-main, and no clock reads
(GENERATED_AT is an argument).

## Changes
1. Minutes. The units entry `minutes` [N, M] is the source. The PR body must match one of these forms, tried in order:
   `about N of [the] M` / `about N ... against the M-minute budget` / `N of M agent-min`.
   N and M must equal the units entry, and the launch receipt's budget= must equal M. The new claim
   verified.agent_minutes is backed by 4 evidence entries (body_form, self_reported, budget_in_body, launch_budget).
   If no form matches, or a value differs, the generator exits 3 with a message. It never crashes with a traceback.
2. Binary and non-UTF-8 files. A file is blob-only if it has a binary extension (.png .jpg .jpeg .gif .webp .ico .f32
   .npy .gz .zip .woff .woff2), or if its returned bytes do not match the head-tree blob and contain U+FFFD (lossy
   decode). Every file's blob is checked against the head tree. A units entry may list `binary_manifests`. For a file
   listed there, sha256 is the manifest value with `sha256_source: "manifest"`. It is backed by evidence that the
   file's git blob matches, that the manifest text contains the sha, and that the manifest covers exactly the PR's
   files in its directory (claim verified.binary_files_by_manifest).
3. code_root_prefixes. The reserved top-level key in the units file holds `{root: [prefixes]}`. A brief entry that
   starts with a listed prefix resolves to root+entry. The default when the key is absent is
   {"mvp/meta-ai-v0/": ["impl/"]}, which is the v3 rule. The repo units add the impl/ root for
   swipe-ui/ backend/ recommender/ handoff/ poller/. The packet records the setting in
   file_list_check.code_root_prefixes.
4. A missing gate or launch receipt line now exits 2 with a message. v3 hit an IndexError.
5. units_file is "audit/tools/handoff_units.json" whenever the units file is at a path ending with that suffix.
   Any other path needs --units-path-override. The packet then records the absolute path, adds units_file_override
   {flag, path, note}, and generator_args includes the flag. Without the flag, exit 2.
6. Tests use fixtures (tests/fixtures/, copies of the recorded input sets, byte-identical) and temporary
   directories. No /workspace paths. All 18 v3 tests are kept. 9 new tests cover changes 1-5 and 7.
   tests/conftest.py stops pytest from collecting the fixtures' own test_*.py files.
7. No `assert` statements remain. Every control-flow check is need()/grab()/die() with exit 2 (bad input) or
   exit 3 (unbacked claim). Late review also added explicit checks for an empty prcommits.json (exit 2) and for a
   prompt blob that is in no main tree entry (exit 3). Both were IndexErrors in v3.

## Judgment calls (review these)
- The spec said "non-UTF-8 files are blob-only". Applied literally, that rule dropped real sha256 values for
  D1's fixture_paper.pdf and words_only.pdf: their bytes are non-UTF-8 but match the git blob exactly. v4 hashes any
  bytes that match the blob, whatever the encoding. A file is blob-only only when its bytes are lossy (mismatch +
  U+FFFD) or its extension is binary. .pdf is deliberately not in the binary list.
- Any units file whose path ends with audit/tools/handoff_units.json counts as the repo file. This covers a checkout
  and the test temp dirs.
- The default HANDOFF_INPUTS and HANDOFF_BLIND_PATTERNS paths in the generator are unchanged (/workspace/handoff-gen/…).
  Env vars override them. Only the tests were required to drop /workspace paths.
- verified.agent_minutes is a new claim, so v3 packets regenerated under v4 gain 1 claim and 4 evidence entries.

## Evidence
- reports/pytest_v4_output.txt: 27 passed.
- reports/v3_cross_check.txt: the 9 new tests run against v3 fc8ca66a: 9 failed. The C4-based tests (2 and 3)
  fail on v3 at the minutes crash, before reaching the PNG and brief logic.
- reports/*_diff_*.txt: B2 and D1 regenerated from their recorded inputs. The frozen packets are not modified.
- reports/C4_PREVIEW_NOT_OFFICIAL/: a C4 dry run on the b848cab0 inputs. It is not a deliverable. C4 is rebuilt on
  the post-A1fix head.
