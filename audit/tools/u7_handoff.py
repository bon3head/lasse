"""Generate the U7 fleet-handoff/1.0 packet from git and audit/data/U7.json. Run last; never writes receipts.log.

  git fetch origin main && python3 audit/tools/u7_handoff.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess  # nosec B404: fixed git argv only
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "audit/data/U7.json"
ROUNDS = ROOT / "audit/data/U7_rounds.jsonl"
OUT = ROOT / "audit/data/U7/fleet_handoff.json"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()  # nosec B603 B607


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if git("status", "--porcelain", "--", "audit/data/U7.json", "audit/data/U7_rounds.jsonl", "audit/data/U7"):
        raise SystemExit("uncommitted U7 outputs; commit before generating the packet")
    data = json.loads(DATA.read_text())
    packet = {
        "schema": "fleet-handoff/1.0",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "unit": data["unit"],
        "plan_sha": data["plan_sha256"],
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head_sha": git("rev-parse", "HEAD"),
        "main_sha": git("rev-parse", "origin/main"),
        "data_file": f"audit/data/U7.json:{sha256(DATA)}",
        "rounds_file": f"audit/data/U7_rounds.jsonl:{sha256(ROUNDS)}",
        "agents": data["agents"],
        "receipts": data["receipts"],
        "open_findings": data["findings"] + data["limitations"],
    }
    OUT.write_text(json.dumps(packet, indent=1) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)} head_sha={packet['head_sha']} sha256={sha256(OUT)}")


if __name__ == "__main__":
    main()
