"""License Gate package — Task Sheet D. Clean-room implementation."""

from .license_gate import (
    CLEAN_ROOM_NOTICE_TEMPLATE,
    CODE_ACTIONS,
    DOCS,
    LicenseChip,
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

__all__ = [
    "CLEAN_ROOM_NOTICE_TEMPLATE",
    "CODE_ACTIONS",
    "DOCS",
    "LicenseChip",
    "LicenseResult",
    "LicenseState",
    "allowed_code_actions",
    "assert_code_action_allowed",
    "get_license_chip",
    "is_code_action_allowed",
    "render_clean_room_notice",
    "resolve_license",
    "resolve_state",
    "summarize_for_card",
]
