import copy
import hashlib
import json
import random
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PERSONAS_PATH = ROOT / "audit/phase1/U2B2_PERSONAS_v2.json"
SNAPSHOT_PATH = ROOT / "audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json"
OUT_PATH = ROOT / "audit/data/B2r_gen/B2R_PERSONAS.json"
SELFTEST_PATH = ROOT / "audit/data/B2r_gen/SELFTEST.txt"

PERSONAS_SHA = "451598de86b272ae48eade45338572dca95efaa0fc6f3ab532e402d87d21e918"
SNAPSHOT_SHA = "2d1e802ae71a47b45b010e7ef20454eea80330f46c290b0132859889d92aefcb"
SEED_STRING = "lasse-b2r-personas-v1"
ALT_SEED_STRING = "lasse-b2r-personas-v2"
VARIANT = "B2R_PERSONAS v1 (RULINGS_12)"
EXPECTED_E = ["cs.AI", "cs.CL", "cs.IR", "cs.LG", "cs.SE"]
COPIED_IDS = ["syn_cs_lg", "syn_cs_cl", "adv_all_save", "adv_single_topic", "adv_timing_extreme"]
KIND_CYCLE = ["synthetic", "synthetic", "all_save", "single_topic", "timing_extreme"]
N_GENERATED = 145
EXPECTED_KIND_COUNTS = {"synthetic": 60, "all_save": 30, "single_topic": 30, "timing_extreme": 30}
KEPT_TOP_LEVEL = ["schema", "rounds_per_persona", "collapse_share_threshold", "query_seed_offsets", "snapshot"]


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_pinned(path, expected):
    raw = path.read_bytes()
    got = sha(raw)
    if got != expected:
        sys.exit("STALL: sha256 mismatch for %s: %s != %s" % (path.name, got, expected))
    return json.loads(raw.decode("utf-8")), got


def tag_counts(snapshot):
    counts = {}
    for p in snapshot["papers"]:
        for t in set(p["tags"]):
            counts[t] = counts.get(t, 0) + 1
    return counts


def parse_ts(s):
    d = datetime.fromisoformat(s)
    if d.tzinfo is None:
        sys.exit("STALL: naive timestamp %s" % s)
    return d


def compute_e(snapshot):
    counts = tag_counts(snapshot)
    return sorted(t for t, n in counts.items() if n >= 20)


def generate(seed_string, source, snapshot):
    E = compute_e(snapshot)
    assert E == EXPECTED_E, "E mismatch: %r" % (E,)
    by_id = {p["persona_id"]: p for p in source["personas"]}
    copied = [copy.deepcopy(by_id[i]) for i in COPIED_IDS]
    rng = random.Random(int(hashlib.sha256(seed_string.encode("utf-8")).hexdigest(), 16))
    seeds = {p["preference_seed"] for p in copied if "preference_seed" in p}
    now = parse_ts(source["snapshot"]["now"])
    papers = snapshot["papers"]
    redraws = 0
    out = list(copied)
    for i in range(1, N_GENERATED + 1):
        kind = KIND_CYCLE[(i - 1) % len(KIND_CYCLE)]
        persona = {"persona_id": "g%03d" % i, "kind": kind}
        if kind == "synthetic":
            persona["categories"] = [rng.choice(E)]
            seed = rng.randrange(1, 10**6)
            while seed in seeds:
                redraws += 1
                seed = rng.randrange(1, 10**6)
            seeds.add(seed)
            persona["preference_seed"] = seed
        elif kind == "all_save":
            persona["categories"] = sorted(rng.sample(E, 2))
        elif kind == "single_topic":
            t = rng.choice(E)
            persona["categories"] = [t]
            persona["topic_tag"] = t
        else:
            p = rng.choice(papers)
            days = (now - parse_ts(p["published_at"])).total_seconds() / 86400
            persona["target_age_days"] = round(days * 4) / 4
            first = next((t for t in p["tags"] if t in E), None)
            persona["categories"] = [first if first is not None else rng.choice(E)]
        out.append(persona)
    catalog = {k: copy.deepcopy(source[k]) for k in KEPT_TOP_LEVEL}
    catalog["variant"] = VARIANT
    catalog["personas"] = out
    return catalog, redraws


def validate(catalog, source, E):
    problems = []
    for k in KEPT_TOP_LEVEL:
        if canon(catalog.get(k)) != canon(source[k]):
            problems.append("top-level field differs: %s" % k)
    if catalog.get("variant") != VARIANT:
        problems.append("variant differs")
    ps = catalog.get("personas", [])
    ids = [p.get("persona_id") for p in ps]
    if len(set(ids)) != len(ids):
        problems.append("duplicate persona_id")
    for p in ps:
        for t in list(p.get("categories", [])) + ([p["topic_tag"]] if "topic_tag" in p else []):
            if t not in E:
                problems.append("tag outside E: %s in %s" % (t, p["persona_id"]))
    by_id = {p["persona_id"]: p for p in source["personas"]}
    if [p.get("persona_id") for p in ps[:5]] != COPIED_IDS:
        problems.append("entries 1-5 ids differ")
    for k, pid in enumerate(COPIED_IDS):
        if k < len(ps) and canon(ps[k]) != canon(by_id[pid]):
            problems.append("entry %d differs from %s" % (k + 1, PERSONAS_SHA[:8]))
    return problems


def check_mix(catalog):
    ps = catalog["personas"]
    problems = []
    if len(ps) != 150:
        problems.append("entry count %d != 150" % len(ps))
    counts = {}
    for p in ps:
        counts[p["kind"]] = counts.get(p["kind"], 0) + 1
    if counts != EXPECTED_KIND_COUNTS:
        problems.append("kind counts %r" % (counts,))
    return problems


def main():
    source, psha = read_pinned(PERSONAS_PATH, PERSONAS_SHA)
    snapshot, ssha = read_pinned(SNAPSHOT_PATH, SNAPSHOT_SHA)
    E = compute_e(snapshot)
    assert E == EXPECTED_E, "E mismatch: %r" % (E,)
    counts = tag_counts(snapshot)

    catalog, redraws = generate(SEED_STRING, source, snapshot)
    out_bytes = canon(catalog)
    out_sha = sha(out_bytes)

    lines = []
    results = []

    def record(toy, case, expect, ok_condition, detail=""):
        outcome = "PASS" if ok_condition else "FAIL"
        good = outcome == expect
        results.append((expect, good))
        lines.append("%s %s: expected %s, got %s -> %s%s" % (
            toy, case, expect, outcome, "ok" if good else "WRONG", (" (%s)" % detail) if detail else ""))

    lines.append("input personas sha256 %s" % psha)
    lines.append("input snapshot sha256 %s" % ssha)
    lines.append("E = %r counts %r" % (E, [counts[t] for t in E]))
    lines.append("variant = %s" % catalog["variant"])
    lines.append("preference_seed redraws = %d" % redraws)

    again, _ = generate(SEED_STRING, source, snapshot)
    again_sha = sha(canon(again))
    record("T1", "determinism, same seed string", "PASS", again_sha == out_sha, "%s vs %s" % (out_sha, again_sha))
    alt, _ = generate(ALT_SEED_STRING, source, snapshot)
    alt_sha = sha(canon(alt))
    record("T1", "equality claim with seed string %s" % ALT_SEED_STRING, "FAIL", alt_sha == out_sha,
           "%s vs %s" % (out_sha, alt_sha))

    record("T2", "generated catalog validates", "PASS", not validate(catalog, source, E),
           "; ".join(validate(catalog, source, E)))
    dup = copy.deepcopy(catalog)
    dup["personas"][10]["persona_id"] = dup["personas"][9]["persona_id"]
    p = validate(dup, source, E)
    record("T2", "duplicate persona_id", "FAIL", not p, "; ".join(p))
    bad = copy.deepcopy(catalog)
    bad["personas"][10]["categories"] = ["cs.CV"]
    p = validate(bad, source, E)
    record("T2", "tag outside E", "FAIL", not p, "; ".join(p))
    alt2 = copy.deepcopy(catalog)
    alt2["personas"][1]["preference_seed"] = alt2["personas"][1]["preference_seed"] + 1
    p = validate(alt2, source, E)
    record("T2", "entry 2 altered", "FAIL", not p, "; ".join(p))

    p = check_mix(catalog)
    record("T3", "150 entries and kind counts", "PASS", not p, "; ".join(p))
    short = copy.deepcopy(catalog)
    short["personas"].pop()
    p = check_mix(short)
    record("T3", "149 entries", "FAIL", not p, "; ".join(p))

    n_pass = sum(1 for e, g in results if e == "PASS" and g)
    t_pass = sum(1 for e, g in results if e == "PASS")
    n_fail = sum(1 for e, g in results if e == "FAIL" and g)
    t_fail = sum(1 for e, g in results if e == "FAIL")
    lines.append("expected PASS %d/%d, expected FAIL %d/%d" % (n_pass, t_pass, n_fail, t_fail))
    lines.append("catalog entries %d, kind counts %r" % (len(catalog["personas"]), check_mix_counts(catalog)))
    lines.append("B2R_PERSONAS.json sha256 %s" % out_sha)
    text = "\n".join(lines) + "\n"

    OUT_PATH.write_bytes(out_bytes)
    SELFTEST_PATH.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    if n_pass != t_pass or n_fail != t_fail:
        sys.exit(1)


def check_mix_counts(catalog):
    counts = {}
    for p in catalog["personas"]:
        counts[p["kind"]] = counts.get(p["kind"], 0) + 1
    return counts


if __name__ == "__main__":
    main()
