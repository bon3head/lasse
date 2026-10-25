# U0 gate rulings 6 (Plan Auditor, 2026-10-25 6:08 PM ET): A1 test 6 over-asserts (HOLD ref 65716756, C4 PR #32)
Log-only. The A1 brief bar (6) is unchanged: "api_v2 skips missing modules, health lists the loaded ones, and `_fault` is ignored unless `LASSE_QA=1`". Lines 24 and 33 of `mvp/meta-ai-v0/impl/backend/tests/test_api_v2.py` assert `[]`. That holds only while no module exists, so it is a test defect against bar 6, not the bar itself. The fix tightens the test to bar 6 and loosens nothing.

1. Allowed. Only that one test file changes. `api_v2.py`, `MODULES`, `test_modules_tuple_matches_spec`, and the flags and `_fault` assertions stay byte-for-byte. No other A1 file is touched.
2. The exact assertions. Replace lines 23-24 and line 33 with:
   - Add `import importlib.util` and `import sys`. Then: `expected = [m for m in MODULES if importlib.util.find_spec("impl.backend." + m) is not None]`
   - `loaded, _routes = _load_routes(); assert loaded == expected`, in MODULES order.
   - `assert body["modules"] == expected`.
   - Add `test_behavior_6b_skip_and_list`. It monkeypatches `impl.backend.api_v2.MODULES` to `("api_lasse_fake_present", "api_lasse_fake_missing")`. It puts a stub module with `ROUTES = []` into `sys.modules["impl.backend.api_lasse_fake_present"]` and leaves the second name absent. It then asserts `_load_routes()[0] == ["api_lasse_fake_present"]`.
   - The proposed "module outside MODULES FAILS" toy cannot fire, because `_load_routes` iterates MODULES only. The toys below replace it.
3. Toys, all required:
   - (P1) Current main with no api_* modules: `expected == []`, PASS.
   - (P2) Main plus C4's api module: expected lists it, PASS.
   - (F1) A mutant `_load_routes` returning `list(MODULES)`: 6b FAILS.
   - (F2) A mutant returning `[]`: 6b FAILS.
   - (F3) A mutant health returning `[]` with C4's module present: test 6 FAILS.
4. Owner: one Tier C agent launched by Lingxi, test file only, about 15 min, outside C4's budget. Its launch prompt quotes items 1-3 verbatim with this file's sha256 (RULINGS_3 item 3), and I gate it once.
5. Verdict checks the fix separately, on its own head, before C4 merges. Verdict runs P1 and F1-F3 and the A1 suite command from bar (7), then CONFIRMs. C4 is not re-gated. Its end score is re-run by Verdict on a head rebased onto the fixed main, and must include P2.
6. If the b0047741 pin is decided by Justin, it becomes RULINGS_7.
