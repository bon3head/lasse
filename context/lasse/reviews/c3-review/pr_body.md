<!-- CURSOR_AGENT_PR_BODY_BEGIN -->
[LASSE] 2026-10-26 10:33 AM ET | RESULT | from=C3 builder | to=Lingxi | unit=C3 | ref=4bedee8e

This replaces the earlier RESULT (ref eb76f76d). Only the C1 test edit, the toy, the re-run output and the file table changed.

## Head and base

- Head: `4bedee8e9c0dd1f57ab1e68bd860741a79d2fc72` (branch `cursor/v2-c3-saved-library`, three normal commits, no rewrite; previous head `eb76f76d5053ec2a5d10fc72e1e035d829d8b739`)
- Base: `4f349f96595ac2c4b042592a09eb778160d8c5aa`
- Launch checks: prompt hashed to `1a33e92d63c089290b4e29526c3268cc57f2bf88b924031c3f6b32aa827765ec` (matches); `spec/briefs/C3.md` on main hashed to `a399efecbb37bdda089dbffcf4998c26a36d3e328b97d9f98fb49ed7508568d2`, git blob `d1af05640d292622526cd597a599a5d15de4acdf` (matches).
- Scope: only write-list paths changed (the list now includes `c1_router.test.mjs` per Plan Auditor's 10:32 AM ET brief change). No agents spawned. `audit/receipts.log`, main, `app.js`, `index.html`, `test_api_v2.py` and every other unit's files untouched. `rec_v3` stays off, `LASSE_FLAGS` unset in every run, nothing imports `impl.recommender.rec_v3`, and I did not read B2 or PR #30 material.
- Branch name: used exactly as the launch prompt says, with no automation suffix.

## The C1 test edit

`mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c1_router.test.mjs` was `4354037ad893139259ea8aeebd4f6783c8e9b126efffa963c8b98ff7bae73272` before the edit (matches the `4354037a` Plan Auditor logged). One edit, on line 118 only:

```diff
-  const loc = { hash: '#/library' };
+  const loc = { hash: '#/handoff/2401.00001' };
```

- `git diff --numstat 4f349f96..HEAD` on that file: `1 1` (exactly one line changed). No assertion changed. Lines 150 and 168 are untouched (they inject `importModule`).
- Full v2 UI suite: `# tests 163`, `# pass 163`, `# fail 0`.
- Toy (`audit/data/C3/toy_c1_retry.txt`): a temporary copy of `impl/swipe-ui` in `/tmp` where the router's Retry does not re-fetch (`app.js` line 209: `render({ force: true })` replaced by `return`). The edited test FAILS against that mutant (`not ok 14 - profile API 500 shows an error with Retry, and Retry recovers`; the root still shows "Something went wrong" instead of "Coming soon"; file result 17 pass, 1 fail). It PASSES on this head (18 of 18). The mutant was never in the repo and was not committed; `app.js` is unchanged.

## Changed files (sha256 of raw bytes, git blob), base 4f349f96 to head 4bedee8e

| path | sha256 | git blob |
|---|---|---|
| `audit/data/C3/capture.mjs` | `0ab84ae7f1e4bacec08eb71a7d26e3893dab62eed304533eb4de5486d4e6787e` | `f58c703a07bba47b522a91b6610bf1c21587cd21` |
| `audit/data/C3/mutation_run.py` | `7e935c2d85ffb6ad2240c33c799d1c45ee01e0b969c4d7e16e247ce6512617e2` | `17878fb525813041199fdd1a4d5373ba9134b054` |
| `audit/data/C3/screens/SHA256SUMS` | `fedf8904bfa7121ac81c6766281162ad273dc14de254618b561dce5ac6a55062` | `e5443ffa32c3e0fdb78c1a39fa2e1b1d2954927b` |
| `audit/data/C3/screens/library-empty__1280x800.png` | `dd4b8c80f7ea962188562397382ff5ee7664ab408f7352bfad74e5a3688bb93e` | `3b9a53b852986a34eda7bc77646a6446f8a96502` |
| `audit/data/C3/screens/library-empty__1280x800.png.b64` | `91dd8b754ebea1e35c6cd80e3eedbcf5bca835ca8204e46bf0c50cdf9225fc90` | `2e4945ffdb30ceefc44c0e5380bd3b050489184d` |
| `audit/data/C3/screens/library-empty__390x844.png` | `46f3972d82c421add72670ce24ae190ba6668942ddc77d4adde6b65b783d74f9` | `6a80ad0c08802b977b8c1b2d72f765dd35b03583` |
| `audit/data/C3/screens/library-empty__390x844.png.b64` | `fdcb393120b597a3263d48a32b76b4180bf9094edf1dd7df6e9ab7f57dcbe8b2` | `535767ab7ff825b2fc2142a699e1136fb7b824b7` |
| `audit/data/C3/screens/library-error__1280x800.png` | `22e718a5743d681e6bdb413f22e9d51d73d1634a7c6880e046f0fcf79036ba1e` | `87757a2ee85993839544be94ed2caf53915949f7` |
| `audit/data/C3/screens/library-error__1280x800.png.b64` | `5002e4463702cd7060c44476db57afebdd667585fdd2317d00a474e2f8639fd1` | `d9baeee3982f422d164dd6d52c3be7cf7a100b5c` |
| `audit/data/C3/screens/library-error__390x844.png` | `888c83d43a02cc722d447e9ef12657e546988a73ae2b21cc9f220fbe2bd912cf` | `7ca4175fb2343f398f0ca88255abd1bf6a4fe401` |
| `audit/data/C3/screens/library-error__390x844.png.b64` | `2e395f57c8fd32590de61efe041be5e14077de1a8186d1cd04f284015c5074f2` | `e8b16e087d3e4656e5251dd1e8bb7e745d20f6fc` |
| `audit/data/C3/screens/library-normal__1280x800.png` | `05bcd9eb20aa20f0b5a592be931c023e599fb64006d42e86e7bbbed23a5a2522` | `f74a09d990cb64301e31ad64bbe02862abf475bd` |
| `audit/data/C3/screens/library-normal__1280x800.png.b64` | `7af9dca25ad7be6392ac7dd1f05d2802e8f2a5e7127fc0fef27faf974cc9d80c` | `d81694f95f30fc1fa0942ac6a626c24435440d96` |
| `audit/data/C3/screens/library-normal__390x844.png` | `b397c8e85c0580d618fb8150c6f2ac0046acb252d23e57b929930d3140f2fb46` | `1d45804ef1175d3385c1f87bd92861814559b6f2` |
| `audit/data/C3/screens/library-normal__390x844.png.b64` | `01e55897d99a617505857c3b9714c22be5bfa1eda1534dfed74e65e447851cff` | `23d0c05cc6d0b1019e7cb95854eaaa52ce7d981a` |
| `audit/data/C3/screens/manifest.json` | `675e7de1e1a06837a61792520c42a3baf6ac1c9b8eca802b9ce898b657f3505c` | `4d0d05d8d6c995ca1655c1a4c7780e8b0c92f166` |
| `audit/data/C3/seed_fixture.py` | `f9536e5c44a68cc31abfdc45f3be958ee1f5e969feef12c56606c326537f3e87` | `77998e19dbef0727f8358629cc5654bded9a0c42` |
| `audit/data/C3/test_output.txt` | `82dfcaebf38e006d99f3b6f3b288952b99f47c1608fafddc99fb03886860cfc6` | `6c3cf69539b3a445dbf601e31679b37b9d120bcf` |
| `audit/data/C3/toy_c1_retry.txt` | `d38180b502d0ed73bf32b1d7258b88080d8f3b3feb4f3d5c3b768da2183e1392` | `dcc38ed45ce85d2852a0f12f68c3a3f3de3b37fc` |
| `mvp/meta-ai-v0/impl/backend/api_library.py` | `11d622ba7ad49ef94c11a6fbf03c94defc15df7e0a47f7fbe6a6553a52c6db01` | `08b428a935cad554866c500e7b44f26239d93c62` |
| `mvp/meta-ai-v0/impl/backend/tests/test_api_library.py` | `500ba28e0eb2b115597a269a4582fac913ceafbfb3b27614aa38945af1b676f6` | `8f6c46ace5856486e39bb878a4b191185b5b3852` |
| `mvp/meta-ai-v0/impl/swipe-ui/src/library/harness.html` | `9a3dd4652f8c4b3c41ee4f1e6b550c1fdc971d758f1bcb0940231324b6a6b1f0` | `6bc4018b1f6a34a8aa3f864bba5c444e317c1bb1` |
| `mvp/meta-ai-v0/impl/swipe-ui/src/library/index.js` | `15c0ce836a1135ab111e1d075158eb2967154d1195585c3ba79acb4407729d35` | `7a0320412dccde7732b5e9425a080e545fe9cd27` |
| `mvp/meta-ai-v0/impl/swipe-ui/src/library/model.js` | `bcb1e06d15b3269c52809db2d3f8c9162bb988105eea19e4cb8f7a00736830bc` | `732b2b67165f54375acc5bc256bdf2330ce010ce` |
| `mvp/meta-ai-v0/impl/swipe-ui/src/library/render.js` | `cc14cc31e78892071c1b3fcd8dddb8108f031ca1678683ec55a77c9fa8c6c834` | `8550c68475fcbe48e851e962ded7d5eda0e4363c` |
| `mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c1_router.test.mjs` | `1d43853007ce958191a01448cbedb867b4479c6f668f3a15276242f752aed0b9` | `b6fe8b44f1e53b03826e91363deffdd6885c1f2b` |
| `mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c3_library.test.mjs` | `adf2cf2cbe26e6cdc3b3ac67eb10d0393504f72186f46f797804fa12ffa6f84e` | `c6819b009d1bcb8fcd48546356ffa76e0a752e66` |
| `mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c3_live.test.mjs` | `ea18eb0c3e8effd24f67ee63f3049994c5f86f61b7304761a0c1a9c1cb5a1476` | `a378204ac67884daf4e760f32ac1ab57b57cf77f` |
| `mvp/meta-ai-v0/impl/swipe-ui/tests/v2/c3_support.test.mjs` | `4a6a4f25ef0aa94f5425ad8cdfa3b6cb7202ad69fe3d62576ff622ce9d5dc662` | `7e1b9fa22a103b304d5fc3803cb9e31055fa0557` |

## Test results

`LASSE_FLAGS` is unset for all of these. Node v22.23.4, Python 3.12.3. The full output, including the complete verbatim c3 TAP run (lines 20 to 235), is in `audit/data/C3/test_output.txt` (re-run on this head; it replaces the earlier file). Backend and v1 results are unchanged from the earlier head.

- `python3 -m pytest impl/backend/tests/test_api_library.py`: `============================== 56 passed in 1.85s ==============================`
- `python3 -m pytest impl/backend/tests/test_api_v2.py`: `============================== 3 passed in 0.57s ===============================`
- `python3 -m pytest impl/backend` (from `mvp/meta-ai-v0/`): `======================== 210 passed, 1 skipped in 8.22s ========================`
- `node tests/run-tests.cjs`: `36 passed, 0 failed`
- `node --test "tests/v2/*.test.mjs"`: `# tests 163`, `# pass 163`, `# fail 0`
- `node --test "tests/v2/c3_*.test.mjs"`: `# tests 34`, `# pass 34`, `# fail 0`, `# cancelled 0`, `# skipped 0`, `# todo 0`. Of the 34, 22 are screen tests and 6 are live tests. The other 6 are the `support:` self-tests that each of the three files re-registers (C3's own, plus C2's, imported read-only).

## Toy and behavior tests

Toy, save then unsave leaves the library empty: PASS in three places.
- `test_toy_save_then_unsave_leaves_the_library_empty` (backend)
- `test_toy_through_the_real_feed_routes_save_then_library_unsave`, which saves through C2's real `post_event` and then unsaves through the library route
- `the toy: unsaving every saved paper leaves the empty state` (screen) and `live: the toy...` (real api_v2 process, C2's route to write the save, the click on Unsave, then a read of the stored events)

The fire-the-other-way side: `audit/data/C3/mutation_run.py` mutates `api_library.py` 15 ways and runs the backend tests. Output: `caught 15 of 15`. Mutant 1 makes unsave write no event, so the item persists, and the toy FAILS as the brief says. The other mutants cover inverted order, a filter that ignores authors, a case-sensitive filter, like clearing saved, other users' events counting, and `saved_at` moving on a repeated save.

Brief behavior tests:
- A save appears: `test_a_save_appears_with_paper_and_saved_at`, screen `a saved paper appears: ...`, live toy. PASS.
- An unsave removes it: `test_unsave_removes_only_that_paper`, screen `an unsave removes the paper...`, live toy. PASS.
- Both sorts order correctly: `test_both_sorts_in_both_orders` (4 cases), `test_saved_at_sort_compares_instants_not_strings`, `test_ties_break_by_paper_id_in_both_orders`, screen `the sort and order controls re-query...`, live `saved_at order follows save order...`. PASS.
- The filter matches title, abstract and author: `test_filter_matches_title_abstract_and_author_case_insensitively` (10 cases), screen `the text filter sends q...`. PASS.
- Generate handoff navigates to `#/handoff/<paper_id>`: screen `Generate handoff navigates to #/handoff/<paper_id>, URI-encoded`, the router test (`#/library` mounted through the real `app.js`, then the click sets the hash), live test. PASS.

Duplicate and re-save `saved_at` cases (all PASS):
- save T1, save T2, save T3: `saved_at` is T1 (`test_duplicate_saves_do_not_move_saved_at`)
- save T1, unsave T2, unsave T3, save T4, save T5: unsaved after T3, then `saved_at` is T4 (`test_duplicate_unsaves_leave_it_unsaved_and_resave_uses_the_first_save_after`)
- save T1, unsave T2, save T3: `saved_at` is T3 (`test_resave_after_unsave_sets_a_new_saved_at`)
- unsave T1, save T2: `saved_at` is T2
- `test_events_are_never_deduped_or_deleted`: stored events are untouched.
- Also tested: events across different `feed_id`s, like/dislike/skip never change saved, other users' events are ignored, and a C2 undo of a save leaves the library.

## Open questions and defaults

1. Unsave of a paper that isn't saved returns 404 `{"error": "paper is not saved"}`. Unsave of an unknown paper returns 404 `{"error": "unknown paper"}`. Both write no SwipeEvent (tested, including through a live server). A bad body returns 400. The screen treats a 404 as "already unsaved" and just re-reads the list. Default followed, no ruling arrived.
2. `saved_at` is the first save after the newest unsave, or the first save ever. A repeated save does not move it. The unsave route's `rec_version` comes from that same save. Default followed.
3. No RULINGS item names C3, per the prompt. B2 is off and unused.

Other design choices not in the brief:
- Library response: `{"items": [{"paper", "saved_at"}], "count": n}`. Defaults are `sort=saved_at`, `order=desc`. A bad `sort` or `order` returns 400.
- Ties sort by paper id ascending in both orders.
- Sort compares parsed instants, not strings.
- `q` is not trimmed on the server. The screen trims before sending.
- Unsave writes exactly one `store.put("swipe_event")` and no meta rows (a spy test pins that).
- `?_fault=500` and `?_fault=empty` give the 500 and empty states.

## Screens

Real running app: `src/library/harness.html` over `api_v2` with `LASSE_QA=1` and `LASSE_FLAGS=ui_v2`, driven by `audit/data/C3/capture.mjs` and seeded by `audit/data/C3/seed_fixture.py`. This follows C4's harness pattern, because the router's profile check would hide the library error state. Normal, empty and error at 390x844 and 1280x800 (6 PNGs, each with a `.b64` beside it). `sha256sum -c SHA256SUMS`, the manifest, the decoded `.b64` bytes and the git blobs agree. The screens are unchanged by this update.

- `manifest.json` sha256: `675e7de1e1a06837a61792520c42a3baf6ac1c9b8eca802b9ce898b657f3505c`
- `SHA256SUMS` sha256: `fedf8904bfa7121ac81c6766281162ad273dc14de254618b561dce5ac6a55062`

```text
dd4b8c80f7ea962188562397382ff5ee7664ab408f7352bfad74e5a3688bb93e  library-empty__1280x800.png
46f3972d82c421add72670ce24ae190ba6668942ddc77d4adde6b65b783d74f9  library-empty__390x844.png
22e718a5743d681e6bdb413f22e9d51d73d1634a7c6880e046f0fcf79036ba1e  library-error__1280x800.png
888c83d43a02cc722d447e9ef12657e546988a73ae2b21cc9f220fbe2bd912cf  library-error__390x844.png
05bcd9eb20aa20f0b5a592be931c023e599fb64006d42e86e7bbbed23a5a2522  library-normal__1280x800.png
b397c8e85c0580d618fb8150c6f2ac0046acb252d23e57b929930d3140f2fb46  library-normal__390x844.png
```

## Carry-forwards

- `api_v2._load_routes` swallows ImportError, so `test_module_imports_directly_and_registers_after_api_feed` imports `impl.backend.api_library` directly as well as through the registry.
- I did not use or touch the dead export `v2GestureSemanticsTable` or the seam.

## Budget

about 15 of 45 agent-min, model claude-sonnet-5-5 (Tier B).

<!-- CURSOR_AGENT_PR_BODY_END -->

<div><a href="https://cursor.com/agents/bc-d31bc680-6473-59bb-9ff2-d626e63ae878?cursor_ref=pr_footer&cursor_cta=open_in_web"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-web-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-web-light.png"><img alt="Open in Web" width="114" height="28" src="https://cursor.com/assets/images/open-in-web-dark.png"></picture></a>&nbsp;<a href="https://cursor.com/background-agent?bcId=bc-d31bc680-6473-59bb-9ff2-d626e63ae878&cursor_ref=pr_footer&cursor_cta=open_in_cursor"><picture><source media="(prefers-color-scheme: dark)" srcset="https://cursor.com/assets/images/open-in-cursor-dark.png"><source media="(prefers-color-scheme: light)" srcset="https://cursor.com/assets/images/open-in-cursor-light.png"><img alt="Open in Cursor" width="131" height="28" src="https://cursor.com/assets/images/open-in-cursor-dark.png"></picture></a>&nbsp;</div>

