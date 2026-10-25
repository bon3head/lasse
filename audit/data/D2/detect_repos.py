"""Print D2 Detection as canonical JSON for each local repo path given (for bar 3 scoring).

Usage, from the repo root: python3 audit/data/D2/detect_repos.py <repo_dir> [<repo_dir> ...]
One line per path: {"detection": {...}, "path": "<as given>"}. Reads files only.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mvp" / "meta-ai-v0"))

from impl.handoff.detect import detect_repo  # noqa: E402
from impl.handoff.package import canonical_json  # noqa: E402


def main(argv):
    for path in argv:
        sys.stdout.write(canonical_json({"path": path, "detection": detect_repo(path)}).decode("utf-8") + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
