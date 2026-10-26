#!/usr/bin/env python3
"""B2r SIZING PILOT (Verdict), RULINGS_11 item 3. NOT a B2 score: no bar, no PASS/FAIL, no bootstrap.
Usage: pilot.py --toys-only | pilot.py <seal_prereg_path> <head_root> <emb_dir> <tree_json> <out_json>
Design = seal PREREG 88a24f42 Phase 1 + rec-v3/random arms, code revision d17082f3 (rec_v3.py only differs).
Reads the seal's private salt/seed list in memory only. Never prints or stores per-persona values,
persona names, seeds, paper ids or labels. Output = aggregates + hashes only."""
import datetime as dt, hashlib, json, math, os, random, sys
import numpy as np

K, M, J = 8, 6, 5
Z, GAP = 2.4866, 0.05
RAND_SALT = "u2b2-v2-v122b"        # pinned random arm b0047741
SEAL_PREREG_SHA256 = "88a24f425bbc0f2a02c5578f90285efc482acb3b5a59f928e91733d0b64e8750"
TREE_JSON_SHA256 = "53a18446a101cc734cd08da1402f505c6eb393510acf56a229dd9f0cf8b6aab4"
EXPECTED = {
    "B1/index.json": "b3aae6ee8a9f059b8674d47e75a50bdd554b996650b46ac3efde867b8c750145",
    "B1/vectors.f32": "7669804a234e04397c39380e45c6fca99746cc39cb6cb585ae192b98d4986a42",
    "embeddings.py": "33a3ed4cfc17f42028563c48a371a1fc9f1a703ace38066a80b2256ce9e7c95d",
    "harness.py": "d9f34835e0ee9ad4b6948e3a7d433526cbabd072a4fa4854913228d83cb75e9a",
    "personas": "451598de86b272ae48eade45338572dca95efaa0fc6f3ab532e402d87d21e918",
    "rec_v3.py": "f8506d3888dcb01a0581cc6384ee69d7758d8e0f6f57c4feb9207ab66cf15aec",
    "recommender.py": "5038aec8eaefce9782f8e1e2c4eb7cfd84acc27a05a7bc0eda8f79e6947519b5",
    "scoring_loop.py": "6e9fc9a8379155136cf6d7a370996493a2940d090cc232a5cd105838c21a5b80",
    "seal_emb/index.json": "fad2bd19d0bd2af3d106cca78e0005952d48b3d363bc3e939ffd67982b397036",
    "seal_emb/vectors.f32": "a8ea6e466353cb20ba90f2299f567556507dedc01eaf060dcc84664611b1c8fb",
    "snapshot": "2d1e802ae71a47b45b010e7ef20454eea80330f46c290b0132859889d92aefcb",
    "swipe_event.schema.json": "a5f41aad2fdefba904f76610caa7c1db546f6e839c6a3d897fd7994d6116c66c"
}
PERSONAS = ["syn_cs_lg", "syn_cs_cl", "adv_all_save", "adv_single_topic", "adv_timing_extreme"]  # seal catalog order


def ndcg(ranked, rel, k=K):     # identical to seal.py / b0047741
    rel = set(rel)
    dcg = sum(1 / math.log2(i + 2) for i, p in enumerate(ranked[:k]) if p in rel)
    idcg = sum(1 / math.log2(i + 2) for i in range(min(len(rel), k)))
    return dcg / idcg if idcg else 0.0


def icc1(groups):
    """One-way ANOVA ICC(1), k0 = (N - sum n_i^2 / N) / (J - 1) (not floored). Returns (rho, k0)."""
    groups = [np.asarray(g, dtype=float) for g in groups]
    j = len(groups); n = np.array([len(g) for g in groups]); N = n.sum()
    gm = np.concatenate(groups).mean()
    ssb = sum(len(g) * (g.mean() - gm) ** 2 for g in groups); ssw = sum(((g - g.mean()) ** 2).sum() for g in groups)
    msb = ssb / (j - 1); msw = ssw / (N - j)
    k0 = (N - (n ** 2).sum() / N) / (j - 1)
    return float((msb - msw) / (msb + (k0 - 1) * msw)), float(k0)


def j_star(sigma_p):
    return math.ceil((Z * sigma_p / GAP) ** 2)


def toys():
    r = {}
    assert ndcg(["a", "b", "c"], ["a"]) == 1.0 and ndcg(list("abcdefghij"), ["j"]) == 0.0
    rho, k0 = icc1([[0.0], [1.0, 1.0, 2.0]]); r["icc_unequal_0_112"] = [rho, k0]
    assert k0 == 1.5 and round(rho, 4) == 0.6667          # Axiom METRIC-OK L303 toy
    rho, k0 = icc1([[1, 1, 1], [2, 2, 2]]); assert k0 == 3 and rho == 1.0
    rho, k0 = icc1([[1, 2, 3], [1, 2, 3]]); assert rho == -0.5   # = -1/(k0-1), floors to 0
    assert j_star(0.040) == 4 and j_star(0.050) == 7      # RULINGS_11 toys
    assert j_star(0.04496) == 5 and j_star(0.04497) == 6
    r["jstar_040_050"] = [j_star(0.040), j_star(0.050)]
    return r


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def blob(p):
    b = open(p, "rb").read(); return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def main():
    if sys.argv[1:] == ["--toys-only"]:
        print(json.dumps({"toys": toys()})); return 0
    prereg_path, head, emb_dir, tree_json, out_path = sys.argv[1:6]
    t0 = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    raw = open(prereg_path, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == SEAL_PREREG_SHA256, "seal PREREG hash mismatch"
    assert sha(tree_json) == TREE_JSON_SHA256, "tree json hash mismatch"
    tree = {e["path"]: e["sha"] for e in json.load(open(tree_json))["tree"] if e["type"] == "blob"}
    sec = json.loads(raw.decode().split("<!--PRIVATE-JSON")[1].split("PRIVATE-JSON-->")[0])
    split_salt, seed_list = sec["split_salt"], [int(s) for s in sec["seed_list"]]
    out = {"schema": "lasse/B2r-sizing-pilot/1", "started": t0, "seal_prereg_sha256": SEAL_PREREG_SHA256,
           "code_revision": "d17082f3f70b7f57a9cf2f3d80d88fa8e601dc98", "toys": toys(),
           "NOT_A_B2_SCORE": "sizing data only (RULINGS_11 item 3); no bar computed"}
    root = head + "/mvp/meta-ai-v0"
    sys.path.insert(0, root)
    os.environ.pop("LASSE_FLAGS", None)
    import impl.u2b2.harness as H
    from impl.recommender.rec_v3 import RecV3
    from impl.recommender.embeddings import Embeddings
    import jsonschema
    inputs = {k: head + "/" + v for k, v in {
        "snapshot": "audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json", "personas": "audit/phase1/U2B2_PERSONAS_v2.json",
        "harness.py": "mvp/meta-ai-v0/impl/u2b2/harness.py", "rec_v3.py": "mvp/meta-ai-v0/impl/recommender/rec_v3.py",
        "embeddings.py": "mvp/meta-ai-v0/impl/recommender/embeddings.py",
        "recommender.py": "mvp/meta-ai-v0/impl/recommender/recommender.py",
        "scoring_loop.py": "mvp/meta-ai-v0/impl/u2b_headless/scoring_loop.py",
        "swipe_event.schema.json": "spec/schemas/swipe_event.schema.json",
        "B1/vectors.f32": "audit/data/B1/vectors.f32", "B1/index.json": "audit/data/B1/index.json"}.items()}
    inputs["seal_emb/index.json"] = emb_dir + "/index.json"; inputs["seal_emb/vectors.f32"] = emb_dir + "/vectors.f32"
    got = {k: sha(v) for k, v in inputs.items()}
    bad = sorted(k for k in EXPECTED if EXPECTED[k] != got.get(k))
    assert not bad and set(got) == set(EXPECTED), ("input hash mismatch", bad)
    out["inputs_sha256"] = got
    out["pilot.py_sha256"] = sha(os.path.abspath(__file__))
    schema = json.load(open(inputs["swipe_event.schema.json"]))
    orig = H.paper_is_holdout
    H.paper_is_holdout = lambda persona_id, paper_id, salt=split_salt: orig(persona_id, paper_id, salt=salt)
    catalog = H._load_catalog()
    specs = {s.persona_id: s for s in H._personas_from_catalog()}
    snapshot, vec = H._load_papers()                 # asserts locked fixtures 2d1e802a / 451598de
    papers, now, rounds = snapshot.papers, snapshot.now, int(catalog["rounds_per_persona"])
    all_ids = sorted(p.paper_id for p in papers)
    cats = {p.paper_id: list(p.tags) for p in papers}
    emb = Embeddings.load(emb_dir)
    assert all(pid in emb for pid in all_ids), "embedding coverage"
    # every repo module actually loaded must match the d17082f3 tree blob
    hr = os.path.realpath(head) + "/"; mods = 0
    for mname, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None)
        if f and os.path.realpath(f).startswith(hr):
            rel = os.path.realpath(f)[len(hr):]
            assert tree.get(rel) == blob(f), ("module blob mismatch", rel); mods += 1
    out["repo_modules_blob_verified"] = mods
    # Phase 1: seal replacement rule (counts only)
    sel = {}; n_ex = n_deg = 0
    for p in PERSONAS:
        sel[p] = []
        for s in seed_list:
            if len(sel[p]) == M:
                break
            u = H._prepare_unit(specs[p], H._query_seed(s, p, 0), 0, papers, vec, now, rounds)
            n_ex += 1; n_deg += bool(u["degenerate"])
            if not u["degenerate"]:
                sel[p].append((s, u))
        if len(sel[p]) < M:
            out["STOP"] = "a persona exhausted the pre-registered seed list"; break
    out["selection"] = dict(examined_units=n_ex, degenerate_replaced=n_deg, scored_units=sum(len(v) for v in sel.values()))
    if "STOP" not in out and H.degeneracy_share_stops(n_ex, n_deg):
        out["STOP"] = "degenerate share above 40%"
    if "STOP" in out:
        return finish(out, out_path)
    # Phase 2: rec-v3 and random arms only (v1 arm not needed for D)
    base = dt.datetime(2026, 10, 15, 0, 0, tzinfo=dt.timezone.utc)
    D = {}
    for p in PERSONAS:
        spec = specs[p]; D[p] = []
        for s, u in sel[p]:
            vis = set(u["visible_ids"]); rel = u["rel_holdout_eval"]
            cands = [x for x in all_ids if x not in vis]
            rseed = int(hashlib.sha256(f"{RAND_SALT}||{p}||{s}||rand".encode()).hexdigest()[:8], 16)
            order = cands[:]; random.Random(rseed).shuffle(order)
            events, rank_in_round, last_round = [], 0, None
            for i, (pid, sig, rnd) in enumerate(u["_visible_events"]):
                assert sig in ("save", "like", "dislike", "skip"), sig
                rank_in_round = rank_in_round + 1 if rnd == last_round else 1; last_round = rnd
                e = {"user_id": p, "paper_id": pid, "action": sig,
                     "ts": (base + dt.timedelta(seconds=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "feed_id": f"u2b2-r{rnd}", "rank": rank_in_round, "rec_version": "v1"}
                jsonschema.validate(e, schema); events.append(e)
            profile = {"user_id": p, "onboarding": {"topics": list(spec.categories), "seed_paper_ids": []},
                       "settings": {"default_agent": "generic", "exploration_on": False, "feed_size": K, "sources_on": ["arxiv"]}}
            model = RecV3(emb, u["query_seed"], categories=cats).fit(profile, events, store=None)
            sc = model.score(cands)
            top = [cands[i] for i in sorted(range(len(cands)), key=lambda i: (-sc[i], cands[i]))[:K]]
            D[p].append(ndcg(top, rel) - ndcg(order, rel))
    groups = [D[p] for p in PERSONAS]
    assert [len(g) for g in groups] == [M] * J
    pm = np.array([np.mean(g) for g in groups]); allD = np.concatenate([np.asarray(g, float) for g in groups])
    sigma_p = float(np.std(pm, ddof=1)); sigma_u = float(np.std(allD, ddof=1))
    rho, k0 = icc1(groups)
    out["aggregates"] = dict(J=J, m=M, n_units=int(allD.size), sigma_P_ddof1=sigma_p, sigma_unit_ddof1=sigma_u,
                             icc1_rho_raw=rho, icc1_rho_floored=max(0.0, rho), k0=k0,
                             J_star_reference=j_star(sigma_p), J_star_formula="ceil((2.4866*sigma_P/0.05)^2)")
    return finish(out, out_path)


def finish(out, out_path):
    out["finished"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    b = (json.dumps(out, sort_keys=True, indent=1) + "\n").encode()
    fd = os.open(out_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, b); os.close(fd)
    print(b.decode())
    print("OUTPUT_SHA256", hashlib.sha256(b).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
