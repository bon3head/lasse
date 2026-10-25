#!/usr/bin/env python3
"""Deterministic fleet-handoff/1.0 generator (PLAN v1.7: from receipts.log + git, never hand-written).

Usage:
  gen_handoff.py --receipts RECEIPTS.log --unit-token U2b.2v2 --unit U2b.2 \
    --head SHA --evidence SHA --base SHA --branch NAME --agent-id ID \
    --unit-json U2b.2.json --ci-output U2b.2_ci_output.txt --findings findings.json \
    --generated-at ISO8601Z --receipts-ref main@SHA --out OUT.json
Output is a pure function of the inputs (fixed key order, no clock read).
"""
import argparse, hashlib, json, re, sys

def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

def main():
    a = argparse.ArgumentParser()
    for k in ("receipts", "unit-token", "unit", "head", "evidence", "base", "branch", "agent-id",
              "unit-json", "ci-output", "findings", "generated-at", "receipts-ref", "out"):
        a.add_argument("--" + k, required=True)
    o = a.parse_args()
    for k in ("head", "evidence", "base"):
        if not re.fullmatch(r"[0-9a-f]{40}", getattr(o, k)):
            sys.exit(f"--{k} must be a full 40-hex git sha")
    lines = open(o.receipts, encoding="utf-8").read().split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    tok = re.compile(r"(?<![\w.])" + re.escape(o.unit_token) + r"(?![\w.])")
    picked = {i for i, l in enumerate(lines) if tok.search(l)}
    lock = [lines[i] for i in sorted(picked) if "phase=test-lock" in lines[i]]
    ev = [lines[i] for i in sorted(picked) if "phase=evidence" in lines[i]]
    if len(lock) != 1 or len(ev) != 1:
        sys.exit(f"need exactly 1 test-lock and 1 evidence line for {o.unit_token}, got {len(lock)}/{len(ev)}")
    lock, ev = lock[0], ev[0]

    def field(line, key):
        m = re.search(r"\| " + re.escape(key) + r"=([^|]*?) ?(?:\||$)", line)
        return m.group(1).strip() if m else None

    def full_plan(prefix):  # resolve a plan prefix to the first PLAN.md receipt defining it
        hit = None
        for i, l in enumerate(lines):
            m = re.search(r"PLAN\.md v[\w.]+ sha256=(" + prefix + r"[0-9a-f]{56})", l)
            if m and re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d [AP]M ET (PLAN\.md|CORRECTION)", l):
                hit = (i, m.group(1))
                break
        if not hit:
            sys.exit(f"no PLAN.md receipt for {prefix}")
        picked.add(hit[0])
        return hit[1]

    plan_prefix, ran_prefix = re.match(r"([0-9a-f]{8}) \(.*?(?:ran on v[\w.]+ )([0-9a-f]{8})\)", field(lock, "plan")).groups()
    plan_sha, unit_plan_sha = full_plan(plan_prefix), full_plan(ran_prefix)

    ci_sha = sha256(o.ci_output)
    ci_cited = field(ev, "ci_output").rsplit(":", 1)[1]
    if ci_sha != ci_cited:
        sys.exit(f"ci_output sha {ci_sha} != receipt {ci_cited}")
    uj_sha = sha256(o.unit_json)
    if uj_sha != field(ev, o.unit + ".json"):
        sys.exit("unit json sha does not match evidence receipt")
    if not o.head.startswith(field(ev, "head").split()[0]) or not o.evidence.startswith(field(ev, "evidence_commit")):
        sys.exit("head/evidence args do not match evidence receipt")
    if not o.base.startswith(field(lock, "base")):
        sys.exit("base arg does not match lock receipt")

    u = json.load(open(o.unit_json, encoding="utf-8"))
    tp, tf = map(int, re.match(r"(\d+) passed (\d+) failed", field(ev, "tests")).groups())
    if (tp, tf) != (u["tests"]["passed"], u["tests"]["failed"]):
        sys.exit("tests in receipt != unit json")
    dry = u["degeneracy_dry_run"]
    tests_locked = {p: s for p, s in (t.rsplit(":", 1) for t in re.findall(r"\| test=([^|]+?) (?=\|)", lock))}
    order = sorted(picked)
    packet = {
        "schema": "fleet-handoff/1.0",
        "generated_at": o.generated_at,
        "generated_by": "gen_handoff.py (orchestrator)",
        "unit": o.unit,
        "run": o.unit_token,
        "plan_sha": plan_sha,
        "unit_plan_sha": unit_plan_sha,
        "spec_sha": u["spec_sha256"],
        "branch": o.branch,
        "head_sha": o.head,
        "evidence_sha": o.evidence,
        "base_sha": o.base,
        "agent_id": o.agent_id,
        "agent_count": int(field(ev, "agents")),
        "test_command": u["test_command"],
        "tests_passed": tp,
        "tests_failed": tf,
        "ci_output_sha256": ci_sha,
        "unit_json_sha256": uj_sha,
        "locked_tests": tests_locked,
        "split_salt": field(lock, "salt").split()[0],
        "degeneracy": {"rule": u["degeneracy_rule"], "n_units": dry["n_units"],
                       "n_degenerate": dry["n_degenerate"], "share": dry["share"],
                       "stops": dry["stops"], "dry_run_before_ndcg": dry["before_ndcg"]},
        "sigma_d_pooled": u["sigma_d"]["pooled_4_run_seeds"],
        "ndcg_at_8": u["ndcg_at_8_kept_units"]["all_4_seeds"],
        "receipts": [lines[i] for i in order],
        "receipts_source": "audit/receipts.log@%s lines %s" % (o.receipts_ref, ",".join(str(i + 1) for i in order)),
        "open_findings": json.load(open(o.findings, encoding="utf-8")),
    }
    if float(field(ev, "sigma_d").split()[0]) != packet["sigma_d_pooled"]:
        sys.exit("sigma_d receipt != unit json")
    with open(o.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(packet, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")

if __name__ == "__main__":
    main()
