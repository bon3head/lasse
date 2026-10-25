#!/usr/bin/env python3
"""Verdict recompute of U2B2_DQ_SPEC_v2 (cf865861) items 3-6 from hashed U2b.2v2 outputs at d71b642.

No builder rerun: reads only run_{42,7,123,20261012}.json (verified vs evidence commit 04afbd60)
and the locked snapshot fixture (2d1e802a) for the post-exclusion candidate ids.

Conventions the spec leaves open (recorded, not tuned):
- sigma_h: sample SD (divisor n-1) over all non-degenerate units pooled across 4 run seeds
  (same convention as sigma_d / U2b.2.json). Per-persona SDs secondary.
- Random-ranking seed: int(sha256(f"{salt}||{persona}||{run_seed}||rand").hexdigest()[:8], 16)
  (harness '||' payload + 8-hex seed convention); random.Random(seed).shuffle over sorted candidates.
  Spec seeds by (persona, seed) only, so the 3 query offsets share the stream (different candidate sets).
- Candidates = snapshot papers minus the unit's visible_ids (harness _attach_ndcg hold-out pool).
- Outputs do not record WHICH hold-out papers are positive, only the count n_ho; a uniform shuffle is
  exchangeable, so relevance is assigned to the first n_ho of sorted(holdout_ids). Distribution is exact;
  the analytic expectation E[NDCG@8 | N, n_ho] is reported as a cross-check.
- Bootstrap: paired over units, 10,000 resamples of unit indices, numpy default_rng(BOOT_SEED),
  BOOT_SEED = int(sha256(f"{salt}||bootstrap").hexdigest()[:8], 16); one-sided 95% LB = 5th percentile.
"""
import hashlib, json, math, random, statistics, sys
import numpy as np

SALT = "u2b2-v2-v122b"
K = 8
Z = 1.96 + 0.8416
GAP = 0.05
NB = 10_000
BOOT_SEED = int(hashlib.sha256(f"{SALT}||bootstrap".encode()).hexdigest()[:8], 16)
ROOT = "/workspace/verdict-u2b2v2-d71b642"
OUT = ROOT + "/mvp/meta-ai-v0/impl/u2b2/output/run_%s.json"
SNAP = ROOT + "/audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json"
SEEDS = ["42", "7", "123", "20261012"]
EXPECT = {  # git blob sha at evidence commit 04afbd60 (== d71b642)
    "42": "c9e0f443cbe4591f72e9cc42c3c1bd1d00f1bb9e", "7": "06a7fcfbc89ef0a1943ab2495712373c9ff06462",
    "123": "5c048a97de8ff003e0555626d938988b7d3ec87b", "20261012": "a0b58ad461a4ab497058de9efdb5f3390d97c456"}
SNAP_SHA = "2d1e802ae71a47b45b010e7ef20454eea80330f46c290b0132859889d92aefcb"


def ndcg(ranked, rel, k=K):
    rel = set(rel)
    dcg = sum(1 / math.log2(i + 2) for i, p in enumerate(ranked[:k]) if p in rel)
    idcg = sum(1 / math.log2(i + 2) for i in range(min(len(rel), k)))
    return dcg / idcg if idcg else 0.0


def expected_random_ndcg(N, r, k=K):
    disc = sum(1 / math.log2(i + 2) for i in range(min(k, N)))
    idcg = sum(1 / math.log2(i + 2) for i in range(min(r, k)))
    return (r / N) * disc / idcg


def lb95(diffs):
    d = np.asarray(diffs, dtype=float)
    rng = np.random.default_rng(BOOT_SEED)
    idx = rng.integers(0, len(d), size=(NB, len(d)))
    return float(np.quantile(d[idx].mean(axis=1), 0.05))


def verdict(diffs):
    lb = lb95(diffs)
    return lb, ("INFORMATIVE" if lb > 0 else "AT_CHANCE")


def n_u(sigma):
    return math.ceil((Z * sigma / GAP) ** 2)


def toy():
    res = {}
    ho = [0.10, 0.20, 0.30, 0.40]; rnd = [0.03] * 4
    sh = statistics.stdev(ho); lb, v = verdict([a - b for a, b in zip(ho, rnd)])
    res["informative"] = dict(sigma_h=round(sh, 4), n_u=n_u(round(sh, 4)), n_u_unrounded=n_u(sh), lb=lb, verdict=v)
    assert round(sh, 4) == 0.1291 and n_u(round(sh, 4)) == 53 and v == "INFORMATIVE", res
    ho = [0.04, 0.02, 0.03, 0.03]
    lb, v = verdict([a - b for a, b in zip(ho, rnd)])
    res["at_chance"] = dict(mean_diff=statistics.mean([a - 0.03 for a in ho]), lb=lb, verdict=v)
    assert v == "AT_CHANCE", res
    # known-by-construction: perfect ranking -> 1, reversed with 1 rel at bottom -> 0; MC random == analytic
    assert ndcg(["a", "b", "c"], ["a"]) == 1.0 and ndcg(list("abcdefghij"), ["j"]) == 0.0
    r = random.Random(1); cands = [str(i) for i in range(150)]; rel = cands[:3]; acc = 0.0
    for _ in range(20000):
        c = cands[:]; r.shuffle(c); acc += ndcg(c, rel)
    mc, an = acc / 20000, expected_random_ndcg(150, 3)
    assert abs(mc - an) < 0.004, (mc, an)
    res["random_baseline_mc_vs_analytic"] = dict(N=150, r=3, mc=mc, analytic=an)
    return res


def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    out = {"spec": "U2B2_DQ_SPEC_v2 cf865861", "plan": "PLAN v1.22c 1eb24e14", "boot_seed": BOOT_SEED,
           "n_boot": NB, "toy": toy(), "inputs": {}}
    sb = open(SNAP, "rb").read()
    assert hashlib.sha256(sb).hexdigest() == SNAP_SHA
    snap = json.loads(sb); all_ids = sorted(p["paper_id"] for p in snap["papers"])
    out["inputs"]["snapshot"] = dict(sha256=SNAP_SHA, papers=len(all_ids))
    units = []
    for s in SEEDS:
        b = open(OUT % s, "rb").read()
        blob = hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
        assert blob == EXPECT[s], (s, blob)
        out["inputs"]["run_" + s] = dict(git_blob=blob, sha256=hashlib.sha256(b).hexdigest())
        d = json.loads(b)
        for u in d["aggregate"]["ndcg_at_8"]["query_units"]:
            if u["degenerate"]:
                continue
            vis = set(u["visible_ids"]); cands = [p for p in all_ids if p not in vis]
            n_ho = u["holdout_positives_after_exclusion"]
            assert set(u["holdout_ids"]) <= set(cands) and n_ho >= 1 and u["ndcg_holdout"] is not None
            rel = sorted(u["holdout_ids"])[:n_ho]
            seed = int(hashlib.sha256(f"{SALT}||{u['persona_id']}||{s}||rand".encode()).hexdigest()[:8], 16)
            order = cands[:]; random.Random(seed).shuffle(order)
            units.append(dict(run_seed=int(s), unit_id=u["unit_id"], persona=u["persona_id"], N=len(cands),
                              n_ho=n_ho, rel_identity_exact=(n_ho == len(u["holdout_ids"])),
                              holdout=u["ndcg_holdout"], random=ndcg(order, rel), rand_seed=seed,
                              random_expected=expected_random_ndcg(len(cands), n_ho)))
    ho = [u["holdout"] for u in units]; rd = [u["random"] for u in units]; ex = [u["random_expected"] for u in units]
    sigma_h = statistics.stdev(ho)
    personas = sorted({u["persona"] for u in units})
    per_p = {p: dict(n=sum(1 for u in units if u["persona"] == p),
                     seeds=len({u["run_seed"] for u in units if u["persona"] == p}),
                     sd=(statistics.stdev([u["holdout"] for u in units if u["persona"] == p])
                         if sum(1 for u in units if u["persona"] == p) > 1 else None),
                     mean=statistics.mean([u["holdout"] for u in units if u["persona"] == p])) for p in personas}
    lb, v = verdict([a - b for a, b in zip(ho, rd)])
    lb_e, v_e = verdict([a - b for a, b in zip(ho, ex)])
    out["result"] = dict(
        n_units=len(units), holdout_mean=statistics.mean(ho), sigma_h=sigma_h,
        min_seeds_per_persona=min(x["seeds"] for x in per_p.values()), per_persona=per_p,
        random_mean_seeded=statistics.mean(rd), random_mean_expected=statistics.mean(ex),
        diff_mean_seeded=statistics.mean(ho) - statistics.mean(rd), lb95_seeded=lb, verdict=v,
        sensitivity_expected_baseline=dict(diff_mean=statistics.mean(ho) - statistics.mean(ex), lb95=lb_e, verdict=v_e),
        units_with_exact_rel_identity=sum(u["rel_identity_exact"] for u in units),
        n_u=n_u(sigma_h), phase_b_floor=355,
        note_n="labels implied by n_u need the v1.20 per-unit label conversion, which PLAN 1eb24e14 does not define")
    out["units"] = units
    json.dump(out, sys.stdout, indent=1, sort_keys=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
