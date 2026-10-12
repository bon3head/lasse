"""
License Gate — Task Sheet D implementation.

Clean-room implementation: written independently from the spec in
/mnt/data/paper-swipe-aggregator-spec.md. No code copied from GPL
repositories. Permissive-license (MIT / Apache-2.0) API patterns were
consulted only as interface references, with attribution in README.

Spec references:
  - Task Sheet D (sec 6): license resolver mapping GitHub license API
    responses to allow / flag / block states; UI chips; clean-room notice.
  - Sec 5 (Legal and License Guardrails): allow MIT/Apache-2.0 borrow-adapt,
    flag GPL-3.0 dependency-only / clean-room, block unlicensed as
    all-rights-reserved.
  - MP-B4: license states cover allow, flag, block; unlicensed repos block
    code actions (verified by test_license_gate.py::TestLicenseMatrix).
  - MP-Q5: official docs linked in code comments (see DOCS below).

Official docs (MP-Q5):
  - arXiv API user's manual:
    https://info.arxiv.org/help/api/user-manual.html
  - GitHub REST API — search endpoints (rate limits, 1000-result cap):
    https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10
  - GitHub REST API — licenses (GET /repos/{owner}/{repo}, license object):
    https://docs.github.com/en/rest/licenses?apiVersion=2026-03-10
  - Semantic Scholar Academic Graph API:
    https://api.semanticscholar.org/api-docs/
  - OpenAlex API documentation:
    https://docs.openalex.org/
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Official documentation index (MP-Q5 — docs linked in code comments).
# ---------------------------------------------------------------------------
DOCS: Dict[str, str] = {
    # Polling cadence / categories for the paper-first pipeline; license gate
    # runs at the "Resolve" stage (lazy, on card view) per spec sec 2.4.
    # https://info.arxiv.org/help/api/user-manual.html
    "arxiv": "https://info.arxiv.org/help/api/user-manual.html",
    # Repository resolution uses GET /search/repositories (NOT code search)
    # and GET /repos/{owner}/{repo} for the `license` object; search caps at
    # 1,000 results / 30 req-min authenticated.
    # https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10
    "github_search": "https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10",
    # License payload shape: `license: { key, name, spdx_id, url, node_id }`
    # or `license: null` when unlicensed; also GET /repos/{owner}/{repo}/license.
    # https://docs.github.com/en/rest/licenses?apiVersion=2026-03-10
    "github_licenses": "https://docs.github.com/en/rest/licenses?apiVersion=2026-03-10",
    # Enrichment stage that precedes license resolution in the pipeline.
    # https://api.semanticscholar.org/api-docs/
    "semantic_scholar": "https://api.semanticscholar.org/api-docs/",
    # Second enrichment source for citation signals.
    # https://docs.openalex.org/
    "openalex": "https://docs.openalex.org/",
}


class LicenseState(str, Enum):
    """Gate decision for a repository (spec sec 5, Task Sheet D)."""

    ALLOW = "allow"  # Permissive: borrow / adapt with attribution.
    FLAG = "flag"    # Copyleft / weak-copyleft: dependency-only or clean-room.
    BLOCK = "block"  # Unlicensed / NOASSERTION / unknown: all-rights-reserved.


# ---------------------------------------------------------------------------
# SPDX matrix. Keys are normalized lower-case SPDX IDs from the GitHub
# license object (`license.spdx_id`). GitHub docs:
# https://docs.github.com/en/rest/licenses?apiVersion=2026-03-10
# ---------------------------------------------------------------------------

# Permissive licenses — may be borrowed and adapted with attribution (sec 5.2).
_ALLOW_SPDX: frozenset = frozenset({
    "mit",
    "apache-2.0",
    "bsd-2-clause",
    "bsd-3-clause",
    "isc",
    "unlicense",
    "cc0-1.0",
    "zlib",
    "bsl-1.0",
    "artistic-2.0",
})

# Copyleft / weak-copyleft — never copy into proprietary code; dependency-only
# or clean-room reimplementation (sec 5.3).
_FLAG_SPDX: frozenset = frozenset({
    "gpl-3.0",
    "gpl-2.0",
    "agpl-3.0",
    "agpl-1.0",
    "lgpl-3.0",
    "lgpl-2.1",
    "lgpl-2.0",
    "mpl-2.0",
    "epl-2.0",
    "epl-1.0",
    "cddl-1.0",
    "osl-3.0",
})

# Sentinel SPDX values GitHub uses when no license could be asserted.
# Treated as all-rights-reserved per spec sec 5.4.
_BLOCK_SENTINELS: frozenset = frozenset({
    "",
    "noassertion",
    "none",
    "other",
    "unlicensed",
})


def normalize_spdx_id(raw: Optional[str]) -> str:
    """Normalize a raw SPDX id / license key to lower-case for matrix lookup."""
    if raw is None:
        return ""
    return raw.strip().lower()


def resolve_state(spdx_id: Optional[str], license_key: Optional[str] = None) -> LicenseState:
    """
    Map a GitHub license API response to a gate state.

    Precedence:
      1. spdx_id or license_key in allow set -> ALLOW.
      2. spdx_id or license_key in flag set -> FLAG.
      3. Anything else (missing / null / NOASSERTION / unknown) -> BLOCK
         (all-rights-reserved, sec 5.4).

    The GitHub `license` object comes from GET /repos/{owner}/{repo}; see
    https://docs.github.com/en/rest/licenses?apiVersion=2026-03-10
    """
    spdx = normalize_spdx_id(spdx_id)
    key = normalize_spdx_id(license_key)
    if spdx in _ALLOW_SPDX or key in _ALLOW_SPDX:
        return LicenseState.ALLOW
    if spdx in _FLAG_SPDX or key in _FLAG_SPDX:
        return LicenseState.FLAG
    # Missing / null / sentinel / unknown -> conservative BLOCK
    # (all-rights-reserved, spec sec 5.4).
    return LicenseState.BLOCK


# Code actions gated by this module. Any action that would copy, reuse, or
# extract repository code must pass through `assert_code_action_allowed`.
CODE_ACTIONS: List[str] = [
    "copy_code",
    "borrow_adapt",
    "download_zip",
    "open_raw_file",
    "copy_snippet",
]

# Per-state allow-list. MISSION-CRITICAL: not hackable.
# BLOCK grants ZERO code actions (Task Sheet D acceptance).
# Stored as immutable tuples; resolve_license() returns copies.
# Any attempt to mutate to grant BLOCK actions requires code change, not runtime config.
_STATE_ACTIONS_IMMUTABLE: Dict[LicenseState, tuple] = {
    LicenseState.ALLOW: tuple(CODE_ACTIONS),
    # FLAG: dependency or clean-room only, no copy actions
    LicenseState.FLAG: (),
    LicenseState.BLOCK: (),
}
# Backwards-compat alias - do not mutate; use _STATE_ACTIONS_IMMUTABLE
_STATE_ACTIONS = _STATE_ACTIONS_IMMUTABLE


@dataclass(frozen=True)
class LicenseChip:
    """UI chip descriptor for a license state (Material 3 / Astryx tokens)."""

    label: str
    tone: str  # "positive" | "warning" | "critical"
    icon: str  # icon name in the design system
    tooltip: str
    state: LicenseState


_CHIPS: Dict[LicenseState, LicenseChip] = {
    LicenseState.ALLOW: LicenseChip(
        label="Permissive license",
        tone="positive",
        icon="check_circle",
        tooltip="MIT / Apache-2.0 style license — borrow and adapt with attribution.",
        state=LicenseState.ALLOW,
    ),
    LicenseState.FLAG: LicenseChip(
        label="Copyleft — use with care",
        tone="warning",
        icon="warning",
        tooltip="Copyleft license — do not copy into proprietary code. Dependency or clean-room only.",
        state=LicenseState.FLAG,
    ),
    LicenseState.BLOCK: LicenseChip(
        label="No license — all rights reserved",
        tone="critical",
        icon="block",
        tooltip="No license detected. Public visibility is not permission — code actions are disabled.",
        state=LicenseState.BLOCK,
    ),
}


def get_license_chip(state: LicenseState) -> LicenseChip:
    """Return the UI chip descriptor for a gate state (Task Sheet D)."""
    return _CHIPS[state]


# ---------------------------------------------------------------------------
# Clean-room notice template (Task Sheet D deliverable, spec sec 5.5).
# ---------------------------------------------------------------------------
CLEAN_ROOM_NOTICE_TEMPLATE: str = """\
## Clean-room implementation notice

Repository **{owner}/{repo}** is licensed under **{license_name}**
(SPDX: `{spdx_id}`), which is flagged as copyleft. To stay compliant:

1. **Do not copy** any source, comments, tests, or assets from this
   repository into proprietary code.
2. You may use it as a **dependency** (package manager, container image),
   or study its behavior to write an **independent implementation** from
   the paper specification.
3. **Clean-room procedure:** no copied code in the room. Engineers study
   the paper ({paper_id}) and write the implementation from the spec.
   Commit history must evidence independent authorship.
4. If you reimplement, do not retain notes containing copied expressions;
   document the specification you implemented from.

Paper: {paper_id} — {paper_title}
Detected license: {license_name} ({spdx_id})
Gate state: {state}
"""


def render_clean_room_notice(
    owner: str,
    repo: str,
    license_name: str,
    spdx_id: str,
    paper_id: str = "n/a",
    paper_title: str = "n/a",
    state: LicenseState = LicenseState.FLAG,
) -> str:
    """Render the clean-room notice for a flagged repository."""
    return CLEAN_ROOM_NOTICE_TEMPLATE.format(
        owner=owner,
        repo=repo,
        license_name=license_name,
        spdx_id=spdx_id,
        paper_id=paper_id,
        paper_title=paper_title,
        state=state.value,
    )


@dataclass
class LicenseResult:
    """Full resolver output for one GitHub repository."""

    spdx_id: str
    license_key: str
    license_name: str
    state: LicenseState
    chip: LicenseChip
    allowed_actions: List[str] = field(default_factory=list)
    clean_room_notice: Optional[str] = None

    @property
    def code_actions_enabled(self) -> bool:
        """True when at least one code action is available."""
        return len(self.allowed_actions) > 0


def resolve_license(github_api_payload: Optional[Dict[str, Any]]) -> LicenseResult:
    """
    Resolve a GitHub repository payload to a gate decision.

    Args:
        github_api_payload: parsed JSON from GET /repos/{owner}/{repo}
            (https://docs.github.com/en/rest/licenses?apiVersion=2026-03-10).
            The `license` key is either null or an object with
            `key`, `name`, `spdx_id`. `None` payload -> BLOCK.

    Returns:
        LicenseResult with state, chip, allowed actions, and (for FLAG) a
        rendered clean-room notice.
    """
    if not github_api_payload:
        lic: Optional[Dict[str, Any]] = None
    else:
        lic = github_api_payload.get("license")

    if not lic:
        spdx_id, license_key, license_name = "", "", "No license detected"
        state = LicenseState.BLOCK
    else:
        spdx_id = str(lic.get("spdx_id") or "")
        license_key = str(lic.get("key") or "")
        license_name = str(lic.get("name") or "Unknown license")
        state = resolve_state(spdx_id, license_key)

    chip = get_license_chip(state)
    # Copy from immutable source - callers get a fresh list, cannot mutate gate
    allowed_actions = list(_STATE_ACTIONS_IMMUTABLE[state])

    notice: Optional[str] = None
    if state == LicenseState.FLAG:
        owner_repo = ""
        if github_api_payload:
            owner_repo = str(github_api_payload.get("full_name") or "")
        owner, _, repo = owner_repo.partition("/")
        notice = render_clean_room_notice(
            owner=owner or "unknown",
            repo=repo or "unknown",
            license_name=license_name,
            spdx_id=spdx_id or "unknown",
            state=state,
        )

    return LicenseResult(
        spdx_id=spdx_id,
        license_key=license_key,
        license_name=license_name,
        state=state,
        chip=chip,
        allowed_actions=allowed_actions,
        clean_room_notice=notice,
    )


def allowed_code_actions(result: LicenseResult) -> List[str]:
    """Return the code actions enabled for a resolved license (BLOCK -> [])."""
    return list(result.allowed_actions)


def is_code_action_allowed(result: LicenseResult, action: str) -> bool:
    """Check whether a single code action is permitted under the gate."""
    return action in result.allowed_actions


def assert_code_action_allowed(result: LicenseResult, action: str) -> None:
    """
    Guard any code-touching operation.

    Raises:
        PermissionError: if the action is not allowed (always raised for
        BLOCK / FLAG states since their allow-lists are empty — this is how
        "zero code actions on unlicensed repos" is enforced).
    """
    if not is_code_action_allowed(result, action):
        raise PermissionError(
            f"Code action '{action}' is not allowed: license "
            f"'{result.license_name}' (SPDX: '{result.spdx_id or 'none'}') "
            f"resolved to state '{result.state.value}'. "
            + (
                "Unlicensed repositories are all-rights-reserved; "
                "no code actions are available."
                if result.state == LicenseState.BLOCK
                else "Copyleft license: use as dependency or clean-room only."
            )
        )


def summarize_for_card(result: LicenseResult) -> Dict[str, Any]:
    """
    Compact card-ready summary: license must be displayed BEFORE any code
    action affordance (spec sec 5.1).
    """
    return {
        "spdx_id": result.spdx_id or "NOASSERTION",
        "license_name": result.license_name,
        "state": result.state.value,
        "chip": {
            "label": result.chip.label,
            "tone": result.chip.tone,
            "icon": result.chip.icon,
            "tooltip": result.chip.tooltip,
        },
        "code_actions": result.allowed_actions,
        "code_actions_enabled": result.code_actions_enabled,
        "clean_room_notice_required": result.state == LicenseState.FLAG,
    }
