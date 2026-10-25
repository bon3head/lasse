"""Generate the U2b.5 fleet-handoff/1.0 packet from git and audit/data/U2b.5.json.

receipts.log is read from origin/main and never written. Branch receipts come
from U2b.5.json. Run this after the label commit, then commit the packet.

  python3 audit/data/U2b.5/fleet_handoff.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess  # nosec B404: fixed git argv only
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "audit" / "data" / "U2b.5.json"
CI_CANDIDATES = (HERE / "redo" / "ci_output.txt", HERE / "ci_output.txt")
OUT = HERE / "fleet_handoff.json"


def git(*args: str) -> str:
    return subprocess.run(  # nosec B603 B607
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    dirty = git("status", "--porcelain", "--", "audit/data/U2b.5.json", "audit/data/u2b5_labels.json", "audit/data/U2b.5")
    dirty_lines = [line for line in dirty.splitlines() if not line.endswith("fleet_handoff.json")]
    if dirty_lines:
        raise SystemExit("uncommitted U2b.5 outputs; commit before generating the packet:\n" + "\n".join(dirty_lines))
    data = json.loads(DATA.read_text())
    ci_output = next((path for path in CI_CANDIDATES if path.exists()), None)
    if ci_output is None:
        raise SystemExit("no ci output file")
    main_log = git("show", "origin/main:audit/receipts.log").splitlines()
    main_receipts = [line for line in main_log if "U2b.5" in line or "U2B5" in line]
    receipts = main_receipts + list(data["receipts"])
    open_findings = [
        {"source": "audit/data/U2b.5.json", "kind": "phase_b", "line": data["phase_b"]}
    ]
    for kind, key in (("finding", "findings"), ("limitation", "limitations")):
        for line in data[key]:
            open_findings.append({"source": "audit/data/U2b.5.json", "kind": kind, "line": line})
    agents = data.get("redo_prep", {}).get("agents") or data["agents"]
    packet = {
        "schema": "fleet-handoff/1.0",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "unit": data["unit"],
        "plan_sha": data["plan_sha256"],
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head_sha": git("rev-parse", "HEAD"),
        "ci_output_sha256": sha256(ci_output),
        "ci_output_path": str(ci_output.relative_to(ROOT)),
        "receipts": receipts,
        "open_findings": open_findings,
        "agent_count": agents["count"],
        "agent_ids": agents["ids"],
    }
    OUT.write_text(json.dumps(packet, indent=1) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)} head_sha={packet['head_sha']} sha256={sha256(OUT)}")


if __name__ == "__main__":
    main()
