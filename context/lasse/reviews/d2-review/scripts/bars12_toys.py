"""Verdict independent check of D2 bars 1-2, behavior tests and brief toys (read-only on head)."""
import copy, hashlib, json, os, sys, tempfile, pathlib
CODE = pathlib.Path(sys.argv[1]); sys.path.insert(0, str(CODE))
from impl.handoff import build_package
from impl.handoff.package import canonical_json, package_hash
from impl.handoff.detect import detect_repo, detect
from impl.handoff.render import AGENTS, render_prompt, tagged_blocks, render
H = lambda b: hashlib.sha256(b).hexdigest()
D1 = CODE / "impl/handoff/tests/fixtures/d1"; REPOS = CODE / "impl/handoff/tests/fixtures/repos"
L = lambda n: json.loads((D1 / n).read_text())
repos = L("repos.json"); pdf = (D1 / "fixture_paper.pdf").read_bytes()
pkg = build_package(L("paper.json"), [repos[k] for k in sorted(repos)][:1], pdf, L("repo_files.json"))
out = {}
trees = sorted(p.name for p in REPOS.iterdir() if p.is_dir())
out["fixtures_eq"] = sum(detect_repo(REPOS/t) == json.loads((REPOS/(t+".expected.json")).read_text()) for t in trees), len(trees)
# bar1 hashes (printed; compared across processes by caller)
out["bar1"] = {a + "|" + (t or "none"): H(render_prompt(pkg, a, detect_repo(REPOS/t) if t else None)["text"].encode()) for a in AGENTS for t in [None] + trees}
# bar2: tagged blocks byte-identical across agents and == canonical json
b2 = True
for t in [None] + trees:
    det = detect_repo(REPOS/t) if t else None
    bl = {a: tagged_blocks(render_prompt(pkg, a, det)["text"]) for a in AGENTS}
    for tag in ("claims", "eval_targets", "provenance"):
        vals = {bl[a].get(tag) for a in AGENTS}
        b2 &= len(vals) == 1 and vals.pop() == canonical_json(pkg[tag]).decode()
out["bar2"] = b2
# toy: differing eval_targets must be detected as differing
p2 = copy.deepcopy(pkg); p2["eval_targets"] = list(p2["eval_targets"]) + [copy.deepcopy(p2["eval_targets"][0])] if p2["eval_targets"] else [{"x": 1}]
p2.pop("package_sha256"); 
try:
    p2["package_sha256"] = package_hash(p2); tb = tagged_blocks(render_prompt(p2, "codex")["text"])["eval_targets"]
    out["toy_eval_targets_differ_detected"] = tb != tagged_blocks(render_prompt(pkg, "cursor")["text"])["eval_targets"]
except Exception as e:
    out["toy_eval_targets_differ_detected"] = "render rejected mutated pkg: %r" % e
# detection toys
with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d)
    (p/"pyproject.toml").write_text('[project]\nname="x"\ndependencies=["pytest>=7"]\n')
    a = detect_repo(p); (p/"pyproject.toml").write_text('[project]\nname="x"\ndependencies=["numpy"]\n'); b = detect_repo(p)
    out["toy_pytest"] = (a["language"], a["test_runner"]); out["toy_pytest_removed"] = (b["test_runner"], b["gaps"])
os.environ.pop("LASSE_FLAGS", None)
for fn, args in (("detect", (None,)), ("render", (pkg,))):
    try: (detect if fn == "detect" else render)(*args); out[fn + "_gated"] = False
    except Exception as e: out[fn + "_gated"] = type(e).__name__
print(json.dumps(out, sort_keys=True))
