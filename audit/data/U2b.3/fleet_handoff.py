"""Generate the U2b.3 fleet-handoff/1.0 packet from git, main's receipts.log and audit/data/U2b.3.json.

receipts.log is read from the fetched origin/main ref and never written. The packet
describes HEAD at generation time; committing the packet makes one more commit on top.

  git fetch origin main && python3 audit/data/U2b.3/fleet_handoff.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess  # nosec B404: fixed git argv only
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "audit/data/U2b.3.json"
CI_OUTPUT = HERE / "blind/ci_output.txt"
OUT = HERE / "fleet_handoff.json"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()  # nosec B603 B607


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if git("status", "--porcelain", "--", "audit/data/U2b.3.json", "audit/data/U2b.3/blind"):
        raise SystemExit("uncommitted U2b.3 outputs; commit before generating the packet")
    data = json.loads(DATA.read_text())
    it3 = data["iteration_3"]
    main_log = git("show", "origin/main:audit/receipts.log").splitlines()
    receipts = [line for line in main_log if "U2b.3" in line]
    open_findings = [{"source": "receipts.log", "kind": "verdict_fail", "line": line} for line in receipts if "verdict=FAIL" in line]
    open_findings += [{"source": "audit/data/U2b.3.json", "kind": kind, "line": line}
                      for kind, key in (("failure", "failures"), ("finding", "findings"), ("limitation", "limitations"))
                      for line in (json.dumps(x, sort_keys=True) if isinstance(x, dict) else x for x in it3[key])]
    packet = {
        "schema": "fleet-handoff/1.0",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "unit": data["unit"],
        "plan_sha": data["plan_sha256"],
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head_sha": git("rev-parse", "HEAD"),
        "main_sha": git("rev-parse", "origin/main"),
        "ci_output_sha256": sha256(CI_OUTPUT),
        "data_file": f"audit/data/U2b.3.json:{sha256(DATA)}",
        "agent_count": it3["agents"]["count_this_iteration"],
        "agents_by_persona": {p: v["agent"] for p, v in sorted(it3["agents_by_persona"].items())},
        "receipts": receipts,
        "open_findings": open_findings,
    }
    OUT.write_text(json.dumps(packet, indent=1) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)} head_sha={packet['head_sha']} sha256={sha256(OUT)}")


if __name__ == "__main__":
    main()
