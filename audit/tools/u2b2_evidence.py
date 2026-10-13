"""U2b.2 evidence. Writes audit/data/U2b.2.json. Does not touch receipts.log.

  python3 audit/tools/u2b2_evidence.py tests
  python3 audit/tools/u2b2_evidence.py data
  python3 audit/tools/u2b2_evidence.py handoff
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
MVP = ROOT / "mvp" / "meta-ai-v0"
DATA = ROOT / "audit" / "data"
CI_OUTPUT = DATA / "U2b.2_ci_output.txt"
UNIT_JSON = DATA / "U2b.2.json"
HANDOFF_JSON = DATA / "U2b.2_handoff.json"
TEST_PATH = "impl/u2b2/tests/test_u2b2_bars.py"
ACCEPTANCE_TEST = "mvp/meta-ai-v0/impl/u2b2/tests/test_u2b2_bars.py"
AGENT_ID = "bc-a62ba42d-d68a-567b-bcf4-be41b6b61e7c"
PLAN_SHA = "5f9c53514585797e07a21af01bafbf763ba9d3fc20f3c249286543a3ece61c85"
SPEC_SHA = "dfa8cc6516c62cf03a58aa81df7d251935fc94fc27dc9044d0b8cef7d8039df5"
LOCKED_SUMMARY_PLAN = "e2ad59cf21d978ed94e33a8d09f3942f123ad0e3c51a359051b6f2a4dc4ea0b0"
LOCKED = {
    ACCEPTANCE_TEST: "723389fc922224241049564561b7a64d28a554e7c41cdea0a4fe0620ead11e90",
    "mvp/meta-ai-v0/impl/u2b_headless/scoring_loop.py": "6e9fc9a8379155136cf6d7a370996493a2940d090cc232a5cd105838c21a5b80",
    "mvp/meta-ai-v0/impl/u2b_headless/fixtures/frozen_snapshot.json": "2bd576a76eaf6a828e54913dd56e21d1f5e70dc410dffc9cf4bd701e895062a4",
    "mvp/meta-ai-v0/impl/u2b_headless/tests/test_score_parity.py": "f71ac34b6264b1c4fad36466868fea55086ed0c364f4a910e0a3c5bfb0746302",
    "audit/phase1/U2B2_DQ_SPEC.md": SPEC_SHA,
    "audit/phase1/PLAN.md": PLAN_SHA,
}
RUN_SEEDS = (42, 7, 123, 20261012)
PYTEST = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-v"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def sample_sd(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    mean = sum(values) / len(values)
    var = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
    return math.sqrt(var)


def verify_locks() -> None:
    for rel, expected in LOCKED.items():
        got = sha256(ROOT / rel)
        if got != expected:
            raise SystemExit(f"lock mismatch {rel}: {got} != {expected}")
    dirty = git("diff", "--name-only", "HEAD", "--", "audit/receipts.log")
    if dirty:
        raise SystemExit("receipts.log is dirty; this run must not touch it")


def _et_now() -> str:
    return datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET").replace(" 0", " ")


def tests() -> None:
    verify_locks()
    DATA.mkdir(parents=True, exist_ok=True)
    t0 = datetime.now().timestamp()
    proc = subprocess.run(PYTEST + [TEST_PATH], cwd=MVP, capture_output=True, text=True)
    wall = datetime.now().timestamp() - t0
    text = proc.stdout + proc.stderr + f"\nwall_seconds={wall:.2f}\nexit_code={proc.returncode}\n"
    CI_OUTPUT.write_text(text)
    print(text)
    print(f"wrote {CI_OUTPUT.relative_to(ROOT)} sha256={sha256(CI_OUTPUT)}")
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)


def _check_units(units: list[dict]) -> None:
    for row in units:
        if row["papers_in_both_splits"] != 0:
            raise SystemExit(f"{row['unit_id']} paper landed in both splits")
        if row["visible_positives_after_exclusion"] != row["visible_positives"]:
            raise SystemExit(f"{row['unit_id']} visible positive excluded from candidates")
        if row["holdout_positives_after_exclusion"] != row["holdout_positives"]:
            raise SystemExit(f"{row['unit_id']} hold-out positive removed with the visible papers")
        if row["visible_candidate_count"] != 70:
            raise SystemExit(f"{row['unit_id']} visible candidate pool is not the 70-paper snapshot")
        if row["holdout_candidate_count"] != 70 - row["visible_papers"]:
            raise SystemExit(f"{row['unit_id']} hold-out pool did not drop exactly the visible papers")
        if row["degenerate"]:
            if row["d_q"] is not None or row["visible_positives_after_exclusion"] or row["holdout_positives_after_exclusion"]:
                raise SystemExit(f"{row['unit_id']} degenerate flag does not match empty sides")
            continue
        gap = row["ndcg_visible"] - row["ndcg_holdout"]
        if abs(gap - row["d_q"]) > 1e-12:
            raise SystemExit(f"{row['unit_id']} d_q is not visible minus hold-out")
        if row["ndcg_visible"] is None:
            raise SystemExit(f"{row['unit_id']} missing visible score")


def _compact(row: dict) -> dict:
    keys = (
        "unit_id",
        "persona_id",
        "query_seed",
        "query_offset",
        "degenerate",
        "ndcg_visible",
        "ndcg_holdout",
        "d_q",
        "visible_papers",
        "holdout_papers",
        "visible_positives",
        "holdout_positives",
        "visible_positives_after_exclusion",
        "holdout_positives_after_exclusion",
        "visible_candidate_count",
        "holdout_candidate_count",
        "papers_in_both_splits",
    )
    return {k: row[k] for k in keys}


def _hashseed_proof() -> dict[str, str]:
    script = (
        "import sys; sys.path.insert(0, r'%s'); "
        "from impl.u2b2.harness import run_simulation; "
        "print(run_simulation(run_seed=42)['summary_sha256'])"
    ) % MVP
    hashes: dict[str, str] = {}
    for env_seed in ("0", "1", "8675309"):
        proc = subprocess.run(
            [sys.executable, "-c", script],
            cwd=ROOT,
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHONHASHSEED": env_seed},
        )
        if proc.returncode != 0:
            raise SystemExit(proc.stderr or proc.stdout)
        hashes[f"PYTHONHASHSEED={env_seed}"] = proc.stdout.strip()
    if len(set(hashes.values())) != 1:
        raise SystemExit(f"hashseed proof failed: {hashes}")
    return hashes


def data() -> None:
    verify_locks()
    sys.path.insert(0, str(MVP))
    from impl.u2b2.harness import QA_REPLAY_SEEDS, SPLIT_SALT, run_simulation

    if not CI_OUTPUT.exists():
        raise SystemExit("run tests first")
    ci_text = CI_OUTPUT.read_text()
    if "exit_code=0" not in ci_text:
        raise SystemExit("acceptance tests did not pass")
    n_passed = sum(int(m.group(1)) for m in re.finditer(r"(\d+) passed", ci_text))

    replay_hashes: dict[str, str] = {}
    for seed in QA_REPLAY_SEEDS:
        a = run_simulation(run_seed=seed)
        b = run_simulation(run_seed=seed)
        if a["summary_sha256"] != b["summary_sha256"]:
            raise SystemExit(f"seed {seed} did not replay")
        replay_hashes[str(seed)] = a["summary_sha256"]

    by_seed: dict[str, dict] = {}
    pooled: list[float] = []
    pooled_ids: list[str] = []
    n_units_all = 0
    n_degen_all = 0
    for seed in RUN_SEEDS:
        summary = run_simulation(run_seed=seed, write_output=True)
        nd = summary["aggregate"]["ndcg_at_8"]
        if summary.get("plan_sha256") != LOCKED_SUMMARY_PLAN:
            raise SystemExit("summary plan field drifted from the locked test")
        if summary["split"]["salt"] != SPLIT_SALT:
            raise SystemExit("summary salt drifted")
        units = nd["query_units"]
        _check_units(units)
        if nd["query_seeds_per_persona"] < 3:
            raise SystemExit("fewer than 3 seeds per persona")
        values = [row["d_q"] for row in units if not row["degenerate"]]
        recomputed = sample_sd(values)
        if not nd["metric_valid"]:
            if "sigma_d" in nd:
                raise SystemExit("invalid metric still emitted sigma_d")
        else:
            if recomputed is None or abs(recomputed - nd["sigma_d"]) > 1e-12:
                raise SystemExit(f"seed {seed} sigma_d {nd['sigma_d']} != recomputed {recomputed}")
            if any(row["ndcg_visible"] is None for row in units if not row["degenerate"]):
                raise SystemExit("non-degenerate unit missing visible NDCG")
        n_units_all += nd["n_units"]
        n_degen_all += nd["n_degenerate"]
        for row in units:
            if not row["degenerate"]:
                pooled.append(row["d_q"])
                pooled_ids.append(f"{seed}:{row['unit_id']}")
        by_seed[str(seed)] = {
            "summary_sha256": summary["summary_sha256"],
            "metric_valid": nd["metric_valid"],
            "n_units": nd["n_units"],
            "n_degenerate": nd["n_degenerate"],
            "degenerate_unit_ids": nd["degenerate_unit_ids"],
            "sigma_d": nd.get("sigma_d"),
            "sigma_d_recomputed": recomputed,
            "sigma_d_by_seed": nd.get("sigma_d_by_seed"),
            "sigma_d_by_persona": nd.get("sigma_d_by_persona"),
            "coverage": summary["aggregate"]["coverage"],
            "diversity": summary["aggregate"]["diversity"],
            "collapse_round": summary["aggregate"]["collapse_round"],
            "ndcg_mean": nd["mean"],
            "ndcg_std": nd["std"],
            "query_units": [_compact(row) for row in units],
        }

    grand = sample_sd(pooled)
    grand_valid = n_degen_all * 2 <= n_units_all and n_units_all > 0
    hashseed = _hashseed_proof()
    nonzero_visible = sum(
        1
        for block in by_seed.values()
        for row in block["query_units"]
        if row["ndcg_visible"] not in (None, 0.0)
    )
    if nonzero_visible == 0:
        raise SystemExit("visible NDCG is still structurally 0")

    stamp = _et_now()
    per_run = {k: v["sigma_d"] for k, v in by_seed.items()}
    degen_by_run = {k: v["n_degenerate"] for k, v in by_seed.items()}
    receipt = (
        f"{stamp} | unit=U2b.2 | run=restart | order=Justin | "
        f"counter=killed-run 3/3 not reset or reused | "
        f"agent={AGENT_ID} | model=grok-4.7-high-fast | "
        f"plan={PLAN_SHA[:8]} | spec={SPEC_SHA[:8]} | salt={SPLIT_SALT} | "
        f"n_units_by_run_seed={json.dumps({k: v['n_units'] for k, v in by_seed.items()}, sort_keys=True)} | "
        f"n_degenerate_by_run_seed={json.dumps(degen_by_run, sort_keys=True)} | "
        f"sigma_d_by_run_seed={json.dumps(per_run, sort_keys=True)} | "
        f"sigma_d_pooled_over_4_run_seeds={grand} | "
        f"n_units_pooled={n_units_all} | n_degenerate_pooled={n_degen_all} | "
        f"visible_ndcg_nonzero_units={nonzero_visible} | "
        f"acceptance_tests={n_passed} passed | receipts.log untouched"
    )
    unit = {
        "unit": "U2b.2",
        "run_label": "restart",
        "restart_order": "Justin. New run. The killed run's iteration counter is not reset and not reused.",
        "killed_run": {
            "pr": 7,
            "head": "5fa75852dab9fb00cf7d1eb99600879a19431bcb",
            "verdict": "FAIL 2026-10-12 07:55 PM ET",
        },
        "plan_sha256": PLAN_SHA,
        "spec_sha256": SPEC_SHA,
        "summary_plan_sha256": LOCKED_SUMMARY_PLAN,
        "agent_id": AGENT_ID,
        "model": "grok-4.7-high-fast",
        "salt": SPLIT_SALT,
        "split": {
            "unit": "paper",
            "algorithm": "sha256(salt||persona_id||paper_id)",
            "holdout_fraction": 0.2,
            "holdout": "harness-local",
            "sealed_u2": "untouched",
        },
        "degenerate_rule": "after visible papers are removed from the hold-out candidate pool, a unit is degenerate only when both sides have zero positives",
        "sigma_rule": "sample standard deviation (n-1) of d_q over non-degenerate units; per-persona SDs are secondary",
        "data_shape": {
            "snapshot": "mvp/meta-ai-v0/impl/u2b_headless/fixtures/frozen_snapshot.json",
            "snapshot_sha256": LOCKED["mvp/meta-ai-v0/impl/u2b_headless/fixtures/frozen_snapshot.json"],
            "papers": 70,
            "tag_occurrences": {"cs.LG": 71, "cs.AI": 23, "cs.CL": 4, "cs.SE": 1, "cs.DC": 1},
            "now": "2026-10-12T12:00:00+00:00",
            "age_days": [0, 30],
            "papers_inside_7_day_cold_start": 25,
            "papers_within_0.5_day_of_age_6.75": 0,
            "personas": 7,
            "query_offsets": [0, 1, 2],
            "units_per_run_seed": 21,
            "structural_no_positive_personas": ["adv_all_skip", "adv_cold_start", "adv_timing_extreme"],
        },
        "lock": LOCKED,
        "must_pass": {
            "qa_2b2_seed_replay": True,
            "acceptance_tests_green": True,
            "cross_process_hashseed_proof": True,
            "metric_valid_every_run_seed": all(v["metric_valid"] for v in by_seed.values()),
        },
        "metrics": {
            "pytest_passed": n_passed,
            "qa_replay_summary_sha256": replay_hashes,
            "hashseed_proof_seed_42": hashseed,
            "sigma_d_by_run_seed": per_run,
            "sigma_d_pooled_over_run_seeds": None if not grand_valid else grand,
            "n_units_pooled": n_units_all,
            "n_degenerate_pooled": n_degen_all,
            "visible_ndcg_nonzero_units": nonzero_visible,
            "by_run_seed": by_seed,
        },
        "open_findings": [
            {
                "kind": "timing_extreme_has_no_positive_on_this_snapshot",
                "detail": "target_age_days is 6.75 with a 0.5 day window. The frozen snapshot has no paper in that window, so adv_timing_extreme contributes 3 degenerate units. With all_skip and cold_start that is 9/21, under the 50% stop.",
            }
        ],
        "receipts": [receipt],
    }
    UNIT_JSON.write_text(json.dumps(unit, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "sigma_d_by_run_seed": per_run,
        "sigma_d_pooled_over_run_seeds": grand,
        "n_units_pooled": n_units_all,
        "n_degenerate_pooled": n_degen_all,
        "visible_ndcg_nonzero_units": nonzero_visible,
        "pytest_passed": n_passed,
    }, indent=2))
    print(f"wrote {UNIT_JSON.relative_to(ROOT)} sha256={sha256(UNIT_JSON)}")


def handoff() -> None:
    if not UNIT_JSON.exists() or not CI_OUTPUT.exists():
        raise SystemExit("generate U2b.2.json and CI output before the packet")
    verify_locks()
    unit = json.loads(UNIT_JSON.read_text())
    packet = {
        "schema": "fleet-handoff/1.0",
        "generated_at": datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "unit": "U2b.2",
        "agent_id": AGENT_ID,
        "plan_sha": unit["plan_sha256"],
        "spec_sha256": unit["spec_sha256"],
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head_sha": git("rev-parse", "HEAD"),
        "ci_output_sha256": sha256(CI_OUTPUT),
        "data_file": f"audit/data/U2b.2.json:{sha256(UNIT_JSON)}",
        "receipts": unit["receipts"],
        "open_findings": unit["open_findings"],
    }
    HANDOFF_JSON.write_text(json.dumps(packet, indent=2, sort_keys=True) + "\n")
    print(f"wrote {HANDOFF_JSON.relative_to(ROOT)} head_sha={packet['head_sha']} sha256={sha256(HANDOFF_JSON)}")


if __name__ == "__main__":
    commands = {"tests": tests, "data": data, "handoff": handoff}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
