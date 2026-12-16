# Verdict independent re-implementation of RULINGS_12 item 2 (does not import gen_personas.py)
import hashlib, json, random, sys
from datetime import datetime
R = sys.argv[1]
canon = lambda x: json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
src_raw = open(R + "/audit/phase1/U2B2_PERSONAS_v2.json", "rb").read()
snp_raw = open(R + "/audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json", "rb").read()
assert hashlib.sha256(src_raw).hexdigest().startswith("451598de") and hashlib.sha256(snp_raw).hexdigest().startswith("2d1e802a")
src, snp = json.loads(src_raw), json.loads(snp_raw)
cnt = {}
for p in snp["papers"]:
    for t in set(p["tags"]): cnt[t] = cnt.get(t, 0) + 1
E = sorted(t for t, n in cnt.items() if n >= 20)
print("E", E, [cnt[t] for t in E])
NAMES = ["syn_cs_lg", "syn_cs_cl", "adv_all_save", "adv_single_topic", "adv_timing_extreme"]
def build(seedstr):
    rng = random.Random(int(hashlib.sha256(seedstr).hexdigest(), 16))
    first5 = [next(q for q in src["personas"] if q["persona_id"] == n) for n in NAMES]
    used = {q["preference_seed"] for q in first5 if "preference_seed" in q}; redraw = 0
    now = datetime.fromisoformat(src["snapshot"]["now"].replace("Z", "+00:00"))
    gen = []
    for i in range(145):
        kind = ["synthetic", "synthetic", "all_save", "single_topic", "timing_extreme"][i % 5]
        d = {"persona_id": f"g{i+1:03d}", "kind": kind}
        if kind == "synthetic":
            d["categories"] = [rng.choice(E)]; s = rng.randrange(1, 10**6)
            while s in used: s = rng.randrange(1, 10**6); redraw += 1
            used.add(s); d["preference_seed"] = s
        elif kind == "all_save":
            d["categories"] = sorted(rng.sample(E, 2))
        elif kind == "single_topic":
            t = rng.choice(E); d["categories"] = [t]; d["topic_tag"] = t
        else:
            p = rng.choice(snp["papers"])
            age = (now - datetime.fromisoformat(p["published_at"].replace("Z", "+00:00"))).total_seconds() / 86400
            d["target_age_days"] = round(age * 4) / 4
            f = [t for t in p["tags"] if t in E]
            d["categories"] = [f[0] if f else rng.choice(E)]
        gen.append(d)
    cat = {k: src[k] for k in ("schema", "rounds_per_persona", "collapse_share_threshold", "query_seed_offsets", "snapshot")}
    cat["variant"] = "B2R_PERSONAS v1 (RULINGS_12)"; cat["personas"] = first5 + gen
    return cat, redraw
cat, redraw = build(b"lasse-b2r-personas-v1")
mine = canon(cat)
com = open(R + "/audit/data/B2r_gen/B2R_PERSONAS.json", "rb").read()
print("independent == committed:", mine == com, hashlib.sha256(mine).hexdigest()[:8], "redraws", redraw)
alt, _ = build(b"lasse-b2r-personas-v2"); print("alt-seed sha", hashlib.sha256(canon(alt)).hexdigest())
c = json.loads(com)
print("canonical bytes (re-canon equal, no trailing NL):", canon(c) == com, not com.endswith(b"\n"))
ps = c["personas"]; from collections import Counter
print("n", len(ps), Counter(p["kind"] for p in ps))
print("ids unique", len({p["persona_id"] for p in ps}) == 150, "g ids ok", [p["persona_id"] for p in ps[5:]] == [f"g{i:03d}" for i in range(1, 146)])
print("entries1-5 canon identical", all(canon(ps[k]) == canon(next(q for q in src["personas"] if q["persona_id"] == n)) for k, n in enumerate(NAMES)))
print("all tags in E", all(t in E for p in ps for t in p.get("categories", []) + ([p["topic_tag"]] if "topic_tag" in p else [])))
seeds = [p["preference_seed"] for p in ps if "preference_seed" in p]; print("pref seeds", len(seeds), "unique", len(set(seeds)) == len(seeds), "range ok", all(1 <= s < 10**6 for s in seeds[2:]))
print("top keys", sorted(c), "kept fields equal", all(canon(c[k]) == canon(src[k]) for k in ("schema", "rounds_per_persona", "collapse_share_threshold", "query_seed_offsets", "snapshot")), "variant", c["variant"])
print("dropped vs 451598de top-level:", sorted(set(src) - set(c)))
q = [p["target_age_days"] for p in ps[5:] if p["kind"] == "timing_extreme"]; print("timing ages quarter-grid", all(abs(x * 4 - round(x * 4)) < 1e-12 for x in q), "min/max", min(q), max(q))
print("Q6 key sets == template", all(sorted(p) == sorted(next(t for t in ps[:5] if t["kind"] == p["kind"])) for p in ps[5:]))
