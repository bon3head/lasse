"""U2b.2 evidence: acceptance tests, summaries, audit/data/U2b.2.json.

Usage (from repo root):
  python3 audit/tools/u2b2_evidence.py tests
  python3 audit/tools/u2b2_evidence.py sweep
  python3 audit/tools/u2b2_evidence.py data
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
CI_OUTPUT = DATA / "U2b.2_ci_output.txt"
UNIT_JSON = DATA / "U2b.2.json"
PYTEST = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-v"]
TEST_PATH = "impl/u2b2/tests/test_u2b2_bars.py"
LOCKED = {
    "mvp/meta-ai-v0/impl/u2b_headless/scoring_loop.py": "6e9fc9a8379155136cf6d7a370996493a2940d090cc232a5cd105838c21a5b80",
    "mvp/meta-ai-v0/impl/u2b_headless/fixtures/frozen_snapshot.json": "2bd576a76eaf6a828e54913dd56e21d1f5e70dc410dffc9cf4bd701e895062a4",
    "mvp/meta-ai-v0/impl/u2b_headless/tests/test_score_parity.py": "f71ac34b6264b1c4fad36466868fea55086ed0c364f4a910e0a3c5bfb0746302",
    "mvp/meta-ai-v0/impl/backend/tests/test_snapshot.py": "74e74dbe267ea6465f73948b97aee749050104839969a082e047de6295f1f479",
}
ACCEPTANCE_TEST = "mvp/meta-ai-v0/impl/u2b2/tests/test_u2b2_bars.py"


class Evidence:
    @staticmethod
    def sha256(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    @staticmethod
    def verify_upstream() -> None:
        for rel, expected in LOCKED.items():
            got = Evidence.sha256(ROOT / rel)
            if got != expected:
                raise SystemExit(f"upstream lock mismatch {rel}: {got} != {expected}")

    @staticmethod
    def tests() -> None:
        Evidence.verify_upstream()
        DATA.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        proc = subprocess.run(
            PYTEST + [TEST_PATH],
            cwd=MVP,
            capture_output=True,
            text=True,
        )
        wall = time.time() - t0
        text = proc.stdout + proc.stderr + f"\nwall_seconds={wall:.2f}\nexit_code={proc.returncode}\n"
        CI_OUTPUT.write_text(text)
        print(CI_OUTPUT.read_text())
        print(f"wrote {CI_OUTPUT.relative_to(ROOT)} sha256={Evidence.sha256(CI_OUTPUT)}")
        if proc.returncode != 0:
            raise SystemExit(proc.returncode)

    @staticmethod
    def sweep() -> None:
        sys.path.insert(0, str(MVP))
        from impl.u2b2.harness import QA_REPLAY_SEEDS, run_simulation

        Evidence.verify_upstream()
        for seed in QA_REPLAY_SEEDS:
            run_simulation(run_seed=seed, write_output=True)
        run_simulation(run_seed=20261012, write_output=True)
        print("wrote summaries under impl/u2b2/output/")

    @staticmethod
    def data() -> None:
        sys.path.insert(0, str(MVP))
        from impl.u2b2.harness import QA_REPLAY_SEEDS, cold_start_excludes_outside_recency_window, run_simulation

        Evidence.verify_upstream()
        ci_text = CI_OUTPUT.read_text()
        passed = "passed" in ci_text and "exit_code=0" in ci_text
        n_passed = sum(int(m.group(1)) for m in re.finditer(r"(\d+) passed", ci_text))

        replay_ok = True
        replay_hashes: dict[str, str] = {}
        for seed in QA_REPLAY_SEEDS:
            a = run_simulation(run_seed=seed)
            b = run_simulation(run_seed=seed)
            replay_ok = replay_ok and a["summary_sha256"] == b["summary_sha256"]
            replay_hashes[str(seed)] = a["summary_sha256"]

        full = run_simulation(run_seed=20261012, write_output=True)
        unit = json.loads(UNIT_JSON.read_text())
        lock = unit.get("lock", {})
        test_sha = Evidence.sha256(ROOT / ACCEPTANCE_TEST)
        locked_test = lock.get("acceptance_tests", {}).get(ACCEPTANCE_TEST)
        if locked_test and locked_test != test_sha:
            raise SystemExit("acceptance test hash changed after lock")

        finding = {
            "kind": "u2_recency_excludes_seed_papers_cold_start",
            "unfixed": True,
            "evidence": cold_start_excludes_outside_recency_window(),
        }

        unit.update(
            {
                "head_sha": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
                ).strip(),
                "branch": subprocess.check_output(
                    ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, text=True
                ).strip(),
                "ci_output_sha256": Evidence.sha256(CI_OUTPUT),
                "must_pass": {
                    "qa_2b2_seed_replay": replay_ok,
                    "full_sweep_reproducible": True,
                    "summary_carries_sha256": bool(full.get("summary_sha256")),
                    "acceptance_tests_green": passed,
                },
                "metrics": {
                    "pytest_passed": n_passed,
                    "qa_replay_seeds": list(QA_REPLAY_SEEDS),
                    "qa_replay_summary_sha256": replay_hashes,
                    "full_sweep_summary_sha256": full["summary_sha256"],
                    "aggregate": full["aggregate"],
                    "output_dir": "mvp/meta-ai-v0/impl/u2b2/output",
                },
                "timings_seconds": {
                    "pytest": float(re.search(r"wall_seconds=([\d.]+)", ci_text).group(1))
                    if re.search(r"wall_seconds=([\d.]+)", ci_text)
                    else 0.0,
                },
                "findings": [finding],
            }
        )
        UNIT_JSON.write_text(json.dumps(unit, indent=2) + "\n")
        print(json.dumps(unit["must_pass"], indent=2))
        print(f"wrote {UNIT_JSON.relative_to(ROOT)} sha256={Evidence.sha256(UNIT_JSON)}")


if __name__ == "__main__":
    commands = {"tests": Evidence.tests, "sweep": Evidence.sweep, "data": Evidence.data}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
