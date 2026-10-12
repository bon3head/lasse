"""
Tests for the License Gate (Task Sheet D).

Verifies MP-B4: license states cover allow, flag, and block; unlicensed
repos block code actions. MP-Q5 (docs links) is verified by code review of
license_gate.py module docstring / DOCS table.

Run: python -m unittest test_license_gate -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from license_gate import (  # noqa: E402
    CLEAN_ROOM_NOTICE_TEMPLATE,
    CODE_ACTIONS,
    LicenseResult,
    LicenseState,
    allowed_code_actions,
    assert_code_action_allowed,
    get_license_chip,
    is_code_action_allowed,
    render_clean_room_notice,
    resolve_license,
    resolve_state,
    summarize_for_card,
)


def _payload(spdx_id=None, key=None, name=None, full_name="owner/repo"):
    """Build a minimal GET /repos/{owner}/{repo} payload."""
    # GitHub license object per
    # https://docs.github.com/en/rest/licenses?apiVersion=2026-03-10
    if spdx_id is None and key is None and name is None:
        lic = None
    else:
        lic = {"spdx_id": spdx_id, "key": key, "name": name}
    return {"license": lic, "full_name": full_name}


class TestLicenseMatrix(unittest.TestCase):
    """MP-B4: allow / flag / block matrix."""

    def test_allow_mit(self):
        r = resolve_license(_payload("MIT", "mit", "MIT License"))
        self.assertEqual(r.state, LicenseState.ALLOW)
        self.assertTrue(r.code_actions_enabled)
        self.assertEqual(set(r.allowed_actions), set(CODE_ACTIONS))

    def test_allow_apache(self):
        r = resolve_license(_payload("Apache-2.0", "apache-2.0", "Apache License 2.0"))
        self.assertEqual(r.state, LicenseState.ALLOW)

    def test_allow_bsd_variants(self):
        for spdx in ("BSD-2-Clause", "BSD-3-Clause", "ISC", "Unlicense", "CC0-1.0"):
            with self.subTest(spdx=spdx):
                self.assertEqual(resolve_state(spdx), LicenseState.ALLOW)

    def test_flag_gpl3(self):
        r = resolve_license(_payload("GPL-3.0", "gpl-3.0", "GNU General Public License v3.0"))
        self.assertEqual(r.state, LicenseState.FLAG)
        # Flagged repos: zero copy-like code actions by default.
        self.assertEqual(r.allowed_actions, [])
        self.assertFalse(r.code_actions_enabled)
        self.assertIsNotNone(r.clean_room_notice)
        self.assertIn("Clean-room", r.clean_room_notice)

    def test_flag_copyleft_family(self):
        for spdx in ("GPL-2.0", "AGPL-3.0", "LGPL-3.0", "MPL-2.0", "EPL-2.0"):
            with self.subTest(spdx=spdx):
                self.assertEqual(resolve_state(spdx), LicenseState.FLAG)

    def test_block_null_license(self):
        """Unlicensed repo (license: null) -> BLOCK with zero code actions."""
        r = resolve_license(_payload())
        self.assertEqual(r.state, LicenseState.BLOCK)
        self.assertEqual(r.allowed_actions, [])
        self.assertFalse(r.code_actions_enabled)

    def test_block_noassertion_sentinel(self):
        for sentinel in ("NOASSERTION", "none", "other", "", None):
            with self.subTest(sentinel=sentinel):
                self.assertEqual(resolve_state(sentinel), LicenseState.BLOCK)

    def test_block_none_payload(self):
        r = resolve_license(None)
        self.assertEqual(r.state, LicenseState.BLOCK)
        self.assertEqual(allowed_code_actions(r), [])

    def test_block_unknown_spdx_is_conservative(self):
        r = resolve_license(_payload("WTFPL-9.9", "wtfpl-9.9", "Made-up License"))
        self.assertEqual(r.state, LicenseState.BLOCK)

    def test_key_fallback(self):
        # spdx missing but key present — resolver falls back to key.
        self.assertEqual(resolve_state("", "mit"), LicenseState.ALLOW)
        self.assertEqual(resolve_state(None, "gpl-3.0"), LicenseState.FLAG)

    def test_normalization_case_whitespace(self):
        self.assertEqual(resolve_state("  mit "), LicenseState.ALLOW)
        self.assertEqual(resolve_state("Apache-2.0"), LicenseState.ALLOW)


class TestZeroCodeActionsOnUnlicensed(unittest.TestCase):
    """Task Sheet D acceptance: zero code actions on unlicensed repositories."""

    def test_every_code_action_blocked_when_unlicensed(self):
        r = resolve_license(_payload())  # license: null
        for action in CODE_ACTIONS:
            with self.subTest(action=action):
                self.assertFalse(is_code_action_allowed(r, action))
                with self.assertRaises(PermissionError):
                    assert_code_action_allowed(r, action)

    def test_every_code_action_blocked_when_flagged(self):
        r = resolve_license(_payload("GPL-3.0", "gpl-3.0", "GNU GPL v3.0"))
        for action in CODE_ACTIONS:
            with self.subTest(action=action):
                with self.assertRaises(PermissionError):
                    assert_code_action_allowed(r, action)

    def test_allow_permits_actions(self):
        r = resolve_license(_payload("MIT", "mit", "MIT License"))
        for action in CODE_ACTIONS:
            with self.subTest(action=action):
                self.assertTrue(is_code_action_allowed(r, action))
                assert_code_action_allowed(r, action)  # must not raise


class TestChips(unittest.TestCase):
    """Task Sheet D: UI chips per state."""

    def test_chip_tones(self):
        self.assertEqual(get_license_chip(LicenseState.ALLOW).tone, "positive")
        self.assertEqual(get_license_chip(LicenseState.FLAG).tone, "warning")
        self.assertEqual(get_license_chip(LicenseState.BLOCK).tone, "critical")

    def test_block_chip_labels_no_permission(self):
        chip = get_license_chip(LicenseState.BLOCK)
        self.assertIn("No license", chip.label)
        self.assertIn("not permission", chip.tooltip.lower())

    def test_summarize_for_card_shows_license_first(self):
        r = resolve_license(_payload("MIT", "mit", "MIT License"))
        s = summarize_for_card(r)
        self.assertEqual(s["state"], "allow")
        self.assertIn("chip", s)
        self.assertIn("code_actions", s)
        # Card contract: license fields present before actions are reachable.
        self.assertTrue(s["chip"]["label"])


class TestCleanRoomNotice(unittest.TestCase):
    """Task Sheet D: clean-room notice template."""

    def test_template_has_required_sections(self):
        notice = render_clean_room_notice("octo", "ml-repo", "GNU GPL v3.0", "GPL-3.0",
                                          paper_id="arXiv:2401.00001", paper_title="Demo")
        for needle in ("Do not copy", "dependency", "Clean-room procedure",
                       "octo/ml-repo", "arXiv:2401.00001"):
            self.assertIn(needle, notice)

    def test_template_constant_documented(self):
        self.assertIn("Clean-room", CLEAN_ROOM_NOTICE_TEMPLATE)

    def test_flag_result_carries_notice(self):
        r: LicenseResult = resolve_license(
            _payload("GPL-3.0", "gpl-3.0", "GNU General Public License v3.0",
                     full_name="acme/transformer"))
        assert r.clean_room_notice is not None
        self.assertIn("acme/transformer", r.clean_room_notice)


if __name__ == "__main__":
    unittest.main()
