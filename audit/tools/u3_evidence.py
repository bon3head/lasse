"""U3 evidence: recorded live snapshot, CI output, bandit, audit/data/U3.json, fleet-handoff/1.0 packet.

Usage (from the repo root):
  python3 audit/tools/u3_evidence.py record    # live ingest, saves every response it got (needs network)
  python3 audit/tools/u3_evidence.py tests     # default suites (snapshot, no live) both cwds + bandit; writes CI output
  python3 audit/tools/u3_evidence.py data      # audit/data/U3.json from the CI output
  python3 audit/tools/u3_evidence.py handoff   # fleet-handoff/1.0 JSON from the U3.json receipts + git
  python3 audit/tools/u3_evidence.py receipt "<fields>"   # timestamped line into the U3.json receipts array

U3 receipts live in audit/data/U3.json["receipts"]; audit/receipts.log on main only gets appends from merges.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MVP = ROOT / "mvp" / "meta-ai-v0"
DATA = ROOT / "audit" / "data"
SNAPSHOT = MVP / "impl" / "backend" / "tests" / "snapshots" / "live_ingest.json"
CI_OUTPUT = DATA / "U3_ci_output.txt"
UNIT_JSON = DATA / "U3.json"
RUNS = DATA / ".U3_runs.json"
RECORD_ARGS = {"arxiv_total": 20, "hf_limit": 10}
PYTEST = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-v", "-rs"]
BANDIT = [sys.executable, "-m", "bandit", "-r", "impl", "-x", "*/tests/*,*/test_*.py", "-f", "json", "-q"]
SUITES = [
    (MVP, ["impl/backend"]),
    (MVP / "impl" / "backend", []),
    (MVP, ["impl/poller", "impl/recommender", "impl/license_gate"]),
]
BUILDER_NOTES = [
    "No GITHUB_TOKEN on the build box, so every GitHub call was unauthenticated (REST core 60/hour). WindowLimiter "
    "counts calls in this process only and can't see quota spent elsewhere. When GitHub refuses, the card stays "
    "UNRESOLVED with no link. The manual boot at 06:17 PM ET showed this: 2610.12453 came back UNRESOLVED with "
    "8 of 60 calls left that hour. Set GITHUB_TOKEN for real runs.",
    "The live test makes about 13 GitHub calls. Run unauthenticated more than about 4 times in one hour, its "
    "Qwen2.5 -> QwenLM/Qwen3 LINKED assert fails on quota, not on code.",
    "Bandit 0 Medium relies on two nosec comments: B310 on the single urlopen site (poller.py Https.open, right "
    "after the https scheme check) and B405 on the ElementTree import (types only; parsing uses defusedxml). "
    "With --ignore-nosec bandit reports 1 Medium (that B310) and 2 Low.",
    "RECSYS_SPEC 5 calls the license gate a pass/fail filter applied before scoring, but no spec defines pass/fail "
    "for a paper that has no code or unresolved code. U3 attaches the gate decision (summarize_for_card) to LINKED "
    "cards and filters no papers out. This needs a spec ruling.",
    "Code status rules: a META_CLAIMS row with no repo, or an HF githubRepo of null, gives NO_CODE; a GitHub 404 gives "
    "NO_CODE; papers that arrive only from the arXiv poll get no per-paper HF lookup and stay UNRESOLVED; non-GitHub "
    "links stay UNRESOLVED.",
    "Issues semantic/hybrid search is never called, so it has no counter (PLAN L24 'if called'). GitHub search and "
    "code search counters exist and are tested, but the resolver only uses GET /repos (REST core).",
    "Cold start runs U2's 7-day recency filter, so the 2023-2025 seed papers never appear in a cold-start slate; they "
    "enter once the user gives feedback. Semantic Scholar is not wired (optional per SCOPE), so velocities are 0 and "
    "cold-start order is ingest order.",
    "SCOPE.md cuts 'a DB' and 'the GitHub search client'. PLAN U3 names a sqlite store and live repo resolution, and "
    "the plan was followed. No GitHub search client is used.",
    "Before the pre-edit lock, 4 manual read-only curl GETs (arXiv, HF x2, GitHub) checked response shapes. Unit code "
    "made its first live call after QA-3b.",
    "Receipts were first appended to audit/receipts.log. After the 06:17 PM ET correction they moved verbatim into "
    "audit/data/U3.json, and the branch merged origin/main 7168e8f so receipts.log has zero diff against main. "
    "Commit SHAs cited in the receipts are unchanged (merge, not rebase).",
    "The recorded snapshot (impl/backend/tests/snapshots/live_ingest.json, about 339 KB) stores raw response bodies "
    "keyed by URL. Replay raises on any URL that wasn't recorded, so the snapshot test can't reach the network.",
]


class Evidence:
    @staticmethod
    def sha256(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    @staticmethod
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()

    @staticmethod
    def receipts() -> list[str]:
        return json.loads(UNIT_JSON.read_text())["receipts"] if UNIT_JSON.exists() else []

    @staticmethod
    def receipt() -> None:
        stamp = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET")
        unit = json.loads(UNIT_JSON.read_text()) if UNIT_JSON.exists() else {"unit": "U3", "receipts": []}
        unit["receipts"].append(f"{stamp} | unit=U3 | {sys.argv[2]}")
        UNIT_JSON.write_text(json.dumps(unit, indent=2) + "\n")
        print(unit["receipts"][-1])

    @staticmethod
    def record() -> None:
        sys.path.insert(0, str(MVP))
        from impl.backend.pipeline import Ingest, PaperStore, https_fetch

        responses = {}

        def fetch(url, headers=None):
            try:
                body = https_fetch(url, headers)
            except urllib.error.HTTPError as exc:
                responses[url] = {"status": exc.code, "body": ""}
                raise
            responses[url] = {"status": 200, "body": body.decode("utf-8")}
            return body

        recorded_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with tempfile.TemporaryDirectory() as tmp:
            summary = Ingest(PaperStore(str(Path(tmp) / "rec.sqlite3")), fetch=fetch,
                             token=os.environ.get("GITHUB_TOKEN")).run(**RECORD_ARGS)
        SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
        SNAPSHOT.write_text(json.dumps(
            {"recorded_at": recorded_at, "args": RECORD_ARGS, "summary": summary, "responses": responses},
            indent=1, ensure_ascii=False) + "\n")
        print(json.dumps(summary))
        print(f"wrote {SNAPSHOT.relative_to(ROOT)} ({len(responses)} responses) sha256={Evidence.sha256(SNAPSHOT)}")

    @staticmethod
    def run_pytest(cwd: Path, args: list[str]) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            junit = Path(tmp) / "junit.xml"
            started = time.monotonic()
            env = {k: v for k, v in os.environ.items() if k != "LASSE_LIVE"}
            proc = subprocess.run([*PYTEST, f"--junitxml={junit}", *args], cwd=cwd, env=env,
                                  capture_output=True, text=True, check=False)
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
            "cwd": str(cwd.relative_to(ROOT)), "args": args, "returncode": proc.returncode,
            "wall_seconds": round(elapsed, 3),
            **{k: sum(c["outcome"] == k for c in cases) for k in ("passed", "failed", "skipped")},
            "cases": cases, "output": proc.stdout + proc.stderr,
        }

    @staticmethod
    def tests() -> None:
        runs = [Evidence.run_pytest(cwd, args) for cwd, args in SUITES]
        bandit = subprocess.run(BANDIT, cwd=MVP, capture_output=True, text=True, check=False)
        issues = json.loads(bandit.stdout)["results"]
        severity = {s: sum(i["issue_severity"] == s for i in issues) for s in ("HIGH", "MEDIUM", "LOW")}
        blocks = [f"$ (cd {r['cwd']} && pytest -v -rs {' '.join(r['args'])})\n{r['output']}\nexit={r['returncode']}\n"
                  for r in runs]
        bandit_block = "$ (cd mvp/meta-ai-v0 && bandit -r impl -x '*/tests/*,*/test_*.py')\n" + "".join(
            f"{i['issue_severity']} {i['test_id']} {i['filename']}:{i['line_number']} {i['issue_text']}\n"
            for i in issues) + f"severity={json.dumps(severity)}\n"
        CI_OUTPUT.write_text(f"code_sha={Evidence.git('log', '-1', '--format=%H', '--', 'mvp')}\n\n"
                             + "\n".join(blocks) + "\n" + bandit_block)
        RUNS.write_text(json.dumps({"runs": [{k: v for k, v in r.items() if k != "output"} for r in runs],
                                    "bandit": {"severity": severity, "issues": issues}}))
        for r in runs:
            print(f"{r['cwd']} {' '.join(r['args'])}: {r['passed']} passed, {r['failed']} failed, "
                  f"{r['skipped']} skipped, exit={r['returncode']}")
        print(f"bandit {severity}")
        print(f"wrote {CI_OUTPUT.relative_to(ROOT)} sha256={Evidence.sha256(CI_OUTPUT)}")

    @staticmethod
    def data() -> None:
        recorded = json.loads(RUNS.read_text())
        runs, bandit = recorded["runs"], recorded["bandit"]
        snapshot = json.loads(SNAPSHOT.read_text())
        receipts = Evidence.receipts()
        lock = next(line for line in receipts if "unit=U3 | phase=pre-edit-lock" in line)
        backend = [c for r in runs[:2] for c in r["cases"]]
        failures = [{"run": r["cwd"], "test": c["id"]} for r in runs for c in r["cases"] if c["outcome"] == "failed"]
        skipped = sorted({c["id"] for r in runs for c in r["cases"] if c["outcome"] == "skipped"})
        payload = {
            "unit": "U3",
            "plan_sha256": re.search(r"plan_sha256=(\w+)", lock).group(1),
            "start_sha": re.search(r"start_sha=(\w+)", lock).group(1),
            "agent": re.search(r"agent=([\w-]+)", lock).group(1),
            "model": re.search(r"model=([\w.-]+)", lock).group(1),
            "code_sha": Evidence.git("log", "-1", "--format=%H", "--", "mvp"),
            "ci_output_sha256": Evidence.sha256(CI_OUTPUT),
            "snapshot": {"path": str(SNAPSHOT.relative_to(ROOT)), "sha256": Evidence.sha256(SNAPSHOT),
                         "recorded_at": snapshot["recorded_at"], "args": snapshot["args"],
                         "responses": len(snapshot["responses"]), "ingest_summary": snapshot["summary"]},
            "must_pass": {
                "snapshot_test_green_in_default_run": all(
                    c["outcome"] == "passed" for c in backend if "test_snapshot" in c["id"]) and any(
                    "test_snapshot" in c["id"] for c in backend),
                "live_test_present_and_skipped_offline": any(
                    "test_live" in c["id"] and c["outcome"] == "skipped" for c in backend),
                "rate_limit_tests_green": all(
                    c["outcome"] == "passed" for c in backend if "test_rate_limits_v12" in c["id"]),
                "bandit_medium": bandit["severity"]["MEDIUM"],
                "bandit_high": bandit["severity"]["HIGH"],
                "all_suites_exit_zero": all(r["returncode"] == 0 for r in runs),
            },
            "metrics": {
                "test_counts": {f"{r['cwd']} {' '.join(r['args'])}".strip(): {k: r[k] for k in ("passed", "failed", "skipped")}
                                for r in runs},
                "bandit_severity": bandit["severity"],
            },
            "timings_seconds": {f"{r['cwd']} {' '.join(r['args'])}".strip(): r["wall_seconds"] for r in runs},
            "failures": failures,
            "skipped": skipped,
            "findings": [{"kind": "builder_note", "note": note} for note in BUILDER_NOTES],
            "receipts": receipts,
        }
        UNIT_JSON.write_text(json.dumps(payload, indent=2) + "\n")
        RUNS.unlink()
        print(json.dumps(payload["must_pass"], indent=2))
        print(f"wrote {UNIT_JSON.relative_to(ROOT)} sha256={Evidence.sha256(UNIT_JSON)}")

    @staticmethod
    def handoff() -> None:
        unit_lines = [line for line in Evidence.receipts() if "fleet-handoff/1.0" not in line]
        lock = next(line for line in unit_lines if "phase=pre-edit-lock" in line)
        unit = json.loads(UNIT_JSON.read_text())
        open_findings = [{"source": "audit/data/U3.json", **f} for f in unit["findings"]] + [
            {"source": "audit/data/U3.json#receipts", "kind": kind, "line": line}
            for line in unit_lines
            for kind, marker in (("verdict_pending", "READY_FOR_VERDICT"), ("stall", "status=STALL"), ("block", "status=BLOCK"))
            if marker in line
        ]
        packet = {
            "schema": "fleet-handoff/1.0",
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "unit": "U3",
            "plan_sha": re.search(r"plan_sha256=(\w+)", lock).group(1),
            "branch": Evidence.git("rev-parse", "--abbrev-ref", "HEAD"),
            "head_sha": Evidence.git("rev-parse", "HEAD"),
            "ci_output_sha256": Evidence.sha256(CI_OUTPUT),
            "receipts": unit_lines,
            "open_findings": open_findings,
        }
        print(json.dumps(packet, separators=(",", ":"), ensure_ascii=False))


if __name__ == "__main__":
    commands = {"receipt": Evidence.receipt, "record": Evidence.record, "tests": Evidence.tests, "data": Evidence.data, "handoff": Evidence.handoff}
    if len(sys.argv) != (3 if sys.argv[1:2] == ["receipt"] else 2) or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
