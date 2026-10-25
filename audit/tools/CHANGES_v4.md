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
