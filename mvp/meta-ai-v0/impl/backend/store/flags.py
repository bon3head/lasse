"""Feature flags from LASSE_FLAGS (comma-separated); all default off."""

from __future__ import annotations

import os

FLAG_NAMES = ("ingest_v2", "rec_v3", "rec_v3_outcome", "ui_v2", "handoff")


def enabled(name: str) -> bool:
    if name not in FLAG_NAMES:
        raise ValueError("unknown flag: {}".format(name))
    raw = os.environ.get("LASSE_FLAGS", "")
    active = {part.strip() for part in raw.split(",") if part.strip()}
    return name in active


def all_flags() -> dict[str, bool]:
    return {name: enabled(name) for name in FLAG_NAMES}
