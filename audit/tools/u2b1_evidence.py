"""U2b.1 evidence: parity tests, audit/data/U2b.1.json, fleet-handoff/1.0 packet.

Usage (from repo root):
  python3 audit/tools/u2b1_evidence.py tests
  python3 audit/tools/u2b1_evidence.py data
  python3 audit/tools/u2b1_evidence.py handoff
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MVP = ROOT / "mvp" / "meta-ai-v0"
DATA = ROOT / "audit" / "data"
RECEIPTS = ROOT / "audit" / "receipts.log"
CI_OUTPUT = DATA / "U2b.1_ci_output.txt"
UNIT_JSON = DATA / "U2b.1.json"
SNAPSHOT = MVP / "impl" / "u2b_headless" / "fixtures" / "frozen_snapshot.json"
PYTEST = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-v"]


class Evidence:
    @staticmethod
    def sha256(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    @staticmethod
    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    @staticmethod
    def tests() -> None:
        DATA.mkdir(parents=True, exist_ok=True)
        lines = []
        t0 = time.time()
        proc = subprocess.run(
            PYTEST + ["impl/u2b_headless/tests/test_score_parity.py"],
            cwd=MVP,
            capture_output=True,
            text=True,
        )
        wall = time.time() - t0
        lines.append(proc.stdout)
        lines.append(proc.stderr)
        lines.append(f"\nexit_code={proc.returncode} wall_seconds={wall:.2f}\n")
        CI_OUTPUT.write_text("".join(lines))
        print(CI_OUTPUT.read_text())
        print(f"wrote {CI_OUTPUT.relative_to(ROOT)} sha256={Evidence.sha256(CI_OUTPUT)}")
        if proc.returncode != 0:
            raise SystemExit(proc.returncode)

    @staticmethod
    def data() -> None:
        ci_text = CI_OUTPUT.read_text()
        passed = " passed" in ci_text and "failed" not in ci_text.split("passed")[0]
        m = re.search(r"(\d+) passed", ci_text)
        n_passed = int(m.group(1)) if m else 0
        lock = next(
            line for line in RECEIPTS.read_text().splitlines() if "unit=U2b.1" in line and "pre-edit-lock" in line
        )
        payload = {
            "unit": "U2b.1",
            "plan_sha256": re.search(r"plan_sha256=(\w+)", lock).group(1),
            "recommender_pin_sha256": re.search(r"recommender_sha256=(\w+)", lock).group(1),
            "frozen_snapshot_sha256": Evidence.sha256(SNAPSHOT),
            "agent": re.search(r"agent=([\w-]+)", lock).group(1),
            "model": re.search(r"model=([^\s|]+)", lock).group(1),
            "ci_output_sha256": Evidence.sha256(CI_OUTPUT),
            "must_pass": {
                "score_parity_on_frozen_snapshot": passed and n_passed >= 1,
                "qa_2b1_parity_check": passed and n_passed >= 1,
            },
            "metrics": {
                "parity_tests_passed": n_passed,
                "snapshot_paper_count": len(json.loads(SNAPSHOT.read_text())["papers"]),
                "scenario_count": len(json.loads(SNAPSHOT.read_text())["scenarios"]),
            },
            "timings_seconds": {"parity_pytest": float(re.search(r"wall_seconds=([\d.]+)", ci_text).group(1))},
            "failures": [] if passed else [{"kind": "pytest", "detail": "parity suite not green"}],
            "findings": [],
        }
        UNIT_JSON.write_text(json.dumps(payload, indent=2) + "\n")
        print(json.dumps(payload["must_pass"], indent=2))
        print(f"wrote {UNIT_JSON.relative_to(ROOT)} sha256={Evidence.sha256(UNIT_JSON)}")

    @staticmethod
    def handoff() -> None:
        lines = RECEIPTS.read_text().splitlines()
        unit_lines = [
            line
            for line in lines
            if "unit=U2b.1" in line and "fleet-handoff/1.0" not in line
        ]
        lock = next(line for line in unit_lines if "pre-edit-lock" in line)
        unit = json.loads(UNIT_JSON.read_text())
        open_findings = [
            {"source": "audit/data/U2b.1.json", **f} for f in unit.get("findings", [])
        ] + [
            {"source": "receipts.log", "kind": "verdict_pending", "line": line}
            for line in unit_lines
            if "READY_FOR_VERDICT" in line
        ]
        packet = {
            "schema": "fleet-handoff/1.0",
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "unit": "U2b.1",
            "plan_sha": re.search(r"plan_sha256=(\w+)", lock).group(1),
            "branch": Evidence.git("rev-parse", "--abbrev-ref", "HEAD"),
            "head_sha": Evidence.git("rev-parse", "HEAD"),
            "ci_output_sha256": Evidence.sha256(CI_OUTPUT),
            "receipts": unit_lines,
            "open_findings": open_findings,
        }
        print(json.dumps(packet, separators=(",", ":"), ensure_ascii=False))


if __name__ == "__main__":
    commands = {"tests": Evidence.tests, "data": Evidence.data, "handoff": Evidence.handoff}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
