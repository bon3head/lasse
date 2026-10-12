"""U2 evidence: mutation receipt, CI output, audit/data/U2.json, fleet-handoff/1.0 packet.

Usage (from the repo root):
  python3 audit/tools/u2_evidence.py mutants   # QA-2b, A6 deselected
  python3 audit/tools/u2_evidence.py tests     # full suites, both cwds; writes CI output
  python3 audit/tools/u2_evidence.py data      # audit/data/U2.json from the two files above
  python3 audit/tools/u2_evidence.py handoff   # fleet-handoff/1.0 JSON from receipts.log + git
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MVP = ROOT / "mvp" / "meta-ai-v0"
DATA = ROOT / "audit" / "data"
RECEIPTS = ROOT / "audit" / "receipts.log"
MUTATION_JSON = DATA / "U2_mutation.json"
CI_OUTPUT = DATA / "U2_ci_output.txt"
UNIT_JSON = DATA / "U2.json"
REC_SRC = "impl/recommender/recommender.py"
PYTEST = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"]

# (id, description, exact original text, replacement). Each original must occur exactly once.
MUTANTS = [
    ("RC1", "save weight 2.0 -> 0.05", '"save": 2.0,', '"save": 0.05,'),
    ("RC2", "dislike weight -1.0 -> +1.0", '"dislike": -1.0,', '"dislike": 1.0,'),
    ("RC3", "HybridRanker alpha default 0.7 -> 0.0", "alpha: float = 0.7,", "alpha: float = 0.0,"),
    ("RC4", "CosineRanker.score negated", "return np.asarray(sims).ravel()", "return -np.asarray(sims).ravel()"),
    (
        "RC5",
        "skip early return removed (zero-weight event falls through to the update path)",
        "            self.history.append((paper_id, signal, weight))\n            return\n",
        "            self.history.append((paper_id, signal, weight))\n",
    ),
    (
        "RC5-branch",
        "whole skip branch deleted (equivalence probe: w(skip)=0 makes the fall-through arithmetic identical)",
        (
            "        if weight == 0.0:\n"
            "            # Skip: ambiguous, absence is not dislike (spec 3.2). No update.\n"
            "            self.history.append((paper_id, signal, weight))\n"
            "            return\n"
        ),
        "",
    ),
    (
        "RC6",
        "blend coefficients swapped",
        "self.alpha * self._minmax(cosine_scores) + (1 - self.alpha) * self._minmax(svm_scores)",
        "(1 - self.alpha) * self._minmax(cosine_scores) + self.alpha * self._minmax(svm_scores)",
    ),
]
REQUIRED_KILLS = ("RC3", "RC5", "RC6")
A6_LINE = re.compile(r"A6 NDCG@8 hybrid=(?P<hybrid>[\d.]+) popularity=(?P<popularity>[\d.]+) delta=(?P<delta>-?[\d.]+)")
SPEC_IDS = ("a1", "a2", "a3", "a4", "a5", "a6", "a7")
BUILDER_NOTES = [
    "A1-A7 tests (test_recsys_spec.py) did not exist at start_sha; the builder wrote them from RECSYS_SPEC section 8 "
    "and hash-locked them (phase=test-lock) before any impl change. Verdict should diff them against the spec text.",
    "RECSYS_SPEC A3 says removing the skip early return changes _weighted_sum; with w(skip)=0 it cannot. RC5 "
    "(return deleted) is killed via the history-length assert; deleting the whole branch is an equivalent mutant.",
    "A6 prints its NDCG@8 line via print(); pytest captures stdout by default, so run with -s or -rP to see it "
    "(the CI output here uses -s).",
    "ranked_slate assumes candidates already passed the license gate (RECSYS_SPEC 5: filter before scoring); "
    "wiring the gate is U3's API layer.",
    "audit/receipts.log on this branch appends after e9e0873; origin/main has since appended 5 lines, so the merge "
    "needs a lossless append-only union of receipts.log.",
    "ruff with the ambient extended ruleset reports pre-existing style debt in recommender.py (typing.Dict/List, "
    "timezone.utc, unused scipy vstack import); left for U5's touched-files pass.",
]


class Evidence:
    @staticmethod
    def sha256(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    @staticmethod
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()

    @staticmethod
    def code_sha() -> str:
        return Evidence.git("log", "-1", "--format=%H", "--", "mvp")

    @staticmethod
    def run_pytest(cwd: Path, args: list[str]) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            junit = Path(tmp) / "junit.xml"
            started = time.monotonic()
            proc = subprocess.run(
                [*PYTEST, "-v", "-s", f"--junitxml={junit}", *args], cwd=cwd, capture_output=True, text=True, check=False
            )
            elapsed = time.monotonic() - started
            cases = [
                {
                    "id": f"{c.get('classname')}::{c.get('name')}",
                    "seconds": float(c.get("time", 0.0)),
                    "outcome": "failed" if c.find("failure") is not None or c.find("error") is not None
                    else "skipped" if c.find("skipped") is not None else "passed",
                }
                for c in ET.parse(junit).getroot().iter("testcase")
            ] if junit.exists() else []
        return {
            "cwd": str(cwd.relative_to(ROOT)) if cwd.is_relative_to(ROOT) else "<mutant copy of mvp/meta-ai-v0>",
            "args": args,
            "returncode": proc.returncode,
            "wall_seconds": round(elapsed, 3),
            "passed": sum(c["outcome"] == "passed" for c in cases),
            "failed": sum(c["outcome"] == "failed" for c in cases),
            "skipped": sum(c["outcome"] == "skipped" for c in cases),
            "cases": cases,
            "output": proc.stdout + proc.stderr,
        }

    @staticmethod
    def mutants() -> None:
        results = []
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "meta-ai-v0"
            shutil.copytree(MVP, work, ignore=shutil.ignore_patterns("__pycache__"))
            src = work / REC_SRC
            pristine = src.read_text()
            args = ["impl/recommender", "-k", "not test_a6"]
            for mid, desc, old, new in [("BASELINE", "unmutated control", "", "")] + MUTANTS:
                if mid != "BASELINE" and pristine.count(old) != 1:
                    raise SystemExit(f"{mid}: pattern occurs {pristine.count(old)} times, expected 1")
                src.write_text(pristine.replace(old, new, 1) if old else pristine)
                run = Evidence.run_pytest(work, args)
                failed = [c["id"] for c in run["cases"] if c["outcome"] == "failed"]
                status = "KILLED" if run["failed"] else "SURVIVED" if run["returncode"] == 0 else "ERROR"
                results.append({
                    "id": mid, "description": desc, "status": status,
                    "passed": run["passed"], "failed": run["failed"], "failed_tests": failed,
                })
                print(f"[{status}] {mid}: {desc} | {run['failed']} failed, {run['passed']} passed")
            src.write_text(pristine)
        required = {r["id"]: r["status"] for r in results if r["id"] in REQUIRED_KILLS}
        scored = [r for r in results if r["id"] in {"RC1", "RC2", "RC3", "RC4", "RC5", "RC6"}]
        payload = {
            "unit": "U2",
            "checkpoint": "QA-2b (written before the A6 NDCG run; A6 deselected)",
            "code_sha": Evidence.code_sha(),
            "recommender_sha256": Evidence.sha256(MVP / REC_SRC),
            "tests_sha256": {p.name: Evidence.sha256(p) for p in sorted((MVP / "impl/recommender/tests").glob("test_*.py"))},
            "pytest_args": args,
            "baseline_passes": results[0]["status"] == "SURVIVED" and results[0]["failed"] == 0,
            "required_kills": required,
            "required_kills_ok": all(s == "KILLED" for s in required.values()),
            "mutation_score": f"{sum(r['status'] == 'KILLED' for r in scored)}/{len(scored)}",
            "mutants": results,
        }
        DATA.mkdir(parents=True, exist_ok=True)
        MUTATION_JSON.write_text(json.dumps(payload, indent=2) + "\n")
        print(f"wrote {MUTATION_JSON.relative_to(ROOT)} sha256={Evidence.sha256(MUTATION_JSON)}")

    @staticmethod
    def tests() -> None:
        runs = [
            Evidence.run_pytest(MVP, ["impl/recommender"]),
            Evidence.run_pytest(MVP / "impl/recommender", []),
            Evidence.run_pytest(MVP, ["impl/poller", "impl/license_gate"]),
        ]
        blocks = [f"$ (cd {r['cwd']} && pytest -v -s {' '.join(r['args'])})\n{r['output']}\nexit={r['returncode']}\n" for r in runs]
        DATA.mkdir(parents=True, exist_ok=True)
        CI_OUTPUT.write_text(f"code_sha={Evidence.code_sha()}\n\n" + "\n".join(blocks))
        (DATA / ".U2_runs.json").write_text(json.dumps([{k: v for k, v in r.items() if k != "output"} for r in runs]))
        for r in runs:
            print(f"{r['cwd']} {' '.join(r['args'])}: {r['passed']} passed, {r['failed']} failed, exit={r['returncode']}")
        for m in A6_LINE.finditer(CI_OUTPUT.read_text()):
            print(m.group(0))
        print(f"wrote {CI_OUTPUT.relative_to(ROOT)} sha256={Evidence.sha256(CI_OUTPUT)}")

    @staticmethod
    def spec_results(cases: list[dict]) -> dict:
        out = {}
        for spec_id in SPEC_IDS:
            mine = [c for c in cases if f"test_{spec_id}_" in c["id"]]
            out[spec_id.upper()] = {
                "tests": len(mine),
                "passed": sum(c["outcome"] == "passed" for c in mine),
                "status": "green" if mine and all(c["outcome"] == "passed" for c in mine) else "red",
            }
        return out

    @staticmethod
    def data() -> None:
        runs_path = DATA / ".U2_runs.json"
        runs = json.loads(runs_path.read_text())
        mutation = json.loads(MUTATION_JSON.read_text())
        ci_text = CI_OUTPUT.read_text()
        a6 = [{k: float(v) for k, v in m.groupdict().items()} for m in A6_LINE.finditer(ci_text)]
        lock = next(line for line in RECEIPTS.read_text().splitlines() if "unit=U2 | phase=pre-edit-lock" in line)
        failures = [
            {"run": r["cwd"], "test": c["id"]} for r in runs for c in r["cases"] if c["outcome"] != "passed"
        ]
        survived = [m for m in mutation["mutants"] if m["status"] == "SURVIVED" and m["id"] != "BASELINE"]
        findings = [
            {"kind": "mutant_survived", "id": m["id"], "description": m["description"]} for m in survived
        ] + [{"kind": "test_failure", **f} for f in failures] + [
            {"kind": "builder_note", "note": note} for note in BUILDER_NOTES
        ]
        rec_runs = runs[:2]
        payload = {
            "unit": "U2",
            "plan_sha256": re.search(r"plan_sha256=(\w+)", lock).group(1),
            "bars_sha256": re.search(r"bars_sha256=(\w+)", lock).group(1),
            "start_sha": re.search(r"start_sha=(\w+)", lock).group(1),
            "agent": re.search(r"agent=([\w-]+)", lock).group(1),
            "code_sha": Evidence.code_sha(),
            "ci_output_sha256": Evidence.sha256(CI_OUTPUT),
            "mutation_receipt_sha256": Evidence.sha256(MUTATION_JSON),
            "must_pass": {
                "A1_A7_green_both_cwds": all(
                    all(v["status"] == "green" for v in Evidence.spec_results(r["cases"]).values()) for r in rec_runs
                ),
                "spec_tests": {r["cwd"]: Evidence.spec_results(r["cases"]) for r in rec_runs},
                "mutants_RC3_RC5_RC6_killed": mutation["required_kills_ok"],
                "required_kills": mutation["required_kills"],
                "A6_hybrid_ge_popularity_plus_0.05": bool(a6) and all(x["hybrid"] >= x["popularity"] + 0.05 for x in a6),
                "A6_hybrid_lt_0.98": bool(a6) and all(x["hybrid"] < 0.98 for x in a6),
            },
            "metrics": {
                "A6_ndcg_at_8": a6[0] if a6 else None,
                "A6_reproduced_identically_across_cwds": len({json.dumps(x, sort_keys=True) for x in a6}) == 1,
                "mutation_score": mutation["mutation_score"],
                "test_counts": {f"{r['cwd']} {' '.join(r['args'])}".strip(): {k: r[k] for k in ("passed", "failed", "skipped")} for r in runs},
            },
            "timings_seconds": {
                "runs": {f"{r['cwd']} {' '.join(r['args'])}".strip(): r["wall_seconds"] for r in runs},
                "slowest_cases": sorted(
                    ({"id": c["id"], "seconds": c["seconds"]} for c in rec_runs[0]["cases"]),
                    key=lambda c: -c["seconds"],
                )[:5],
            },
            "failures": failures,
            "mutants": mutation["mutants"],
            "findings": findings,
        }
        UNIT_JSON.write_text(json.dumps(payload, indent=2) + "\n")
        runs_path.unlink()
        print(json.dumps(payload["must_pass"], indent=2))
        print(f"wrote {UNIT_JSON.relative_to(ROOT)} sha256={Evidence.sha256(UNIT_JSON)}")

    @staticmethod
    def handoff() -> None:
        lines = RECEIPTS.read_text().splitlines()
        unit_lines = [
            line for line in lines
            if ("unit=U2 " in line or "unit=U2|" in line) and "fleet-handoff/1.0" not in line
        ]
        lock = next(line for line in unit_lines if "phase=pre-edit-lock" in line)
        unit = json.loads(UNIT_JSON.read_text())
        open_findings = [{"source": "audit/data/U2.json", **f} for f in unit["findings"]] + [
            {"source": "receipts.log", "kind": "verdict_pending", "line": line}
            for line in unit_lines if "READY_FOR_VERDICT" in line
        ] + [
            {"source": "receipts.log", "kind": "verdict_fail", "line": line}
            for line in lines if "review U2" in line and "verdict=FAIL" in line
        ] + [
            {"source": "receipts.log", "kind": "stall", "line": line}
            for line in unit_lines if "status=STALL" in line
        ]
        packet = {
            "schema": "fleet-handoff/1.0",
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "unit": "U2",
            "plan_sha": re.search(r"plan_sha256=(\w+)", lock).group(1),
            "branch": Evidence.git("rev-parse", "--abbrev-ref", "HEAD"),
            "head_sha": Evidence.git("rev-parse", "HEAD"),
            "ci_output_sha256": Evidence.sha256(CI_OUTPUT),
            "receipts": unit_lines,
            "open_findings": open_findings,
        }
        print(json.dumps(packet, separators=(",", ":"), ensure_ascii=False))


if __name__ == "__main__":
    commands = {"mutants": Evidence.mutants, "tests": Evidence.tests, "data": Evidence.data, "handoff": Evidence.handoff}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
