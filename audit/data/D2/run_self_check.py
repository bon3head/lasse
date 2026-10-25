"""D2 self-check: detection per fixture tree and render hashes per (package, agent, tree).

Run from the repo root: python3 audit/data/D2/run_self_check.py
Writes audit/data/D2/self_check.json and audit/data/D2/samples/<agent>.md.
Records data only; Verdict scores the bars.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CODE = ROOT / "mvp" / "meta-ai-v0"
sys.path.insert(0, str(CODE))

from impl.handoff import build_package  # noqa: E402
from impl.handoff.detect import detect_repo  # noqa: E402
from impl.handoff.package import canonical_json  # noqa: E402
from impl.handoff.render import AGENTS, TAGGED, render_prompt, tagged_blocks  # noqa: E402

OUT = Path(__file__).resolve().parent
D1 = CODE / "impl" / "handoff" / "tests" / "fixtures" / "d1"
REPOS = CODE / "impl" / "handoff" / "tests" / "fixtures" / "repos"
PACKAGE_KINDS = {"allow": ["allow"], "allow_flag": ["allow", "flag"], "block": ["block"], "none": []}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> None:
    load = lambda n: json.loads((D1 / n).read_text())
    repos = load("repos.json")
    pdf = (D1 / "fixture_paper.pdf").read_bytes()
    packages = {k: build_package(load("paper.json"), [repos[r] for r in v], pdf, load("repo_files.json"))
                for k, v in PACKAGE_KINDS.items()}
    trees = sorted(p.name for p in REPOS.iterdir() if p.is_dir())

    detection = {}
    for t in trees:
        got = detect_repo(REPOS / t)
        want = json.loads((REPOS / "{}.expected.json".format(t)).read_text())
        detection[t] = {"detection": got, "equals_expected": got == want}

    renders = {}
    for kind, pkg in packages.items():
        for tree in [None] + trees:
            det = detect_repo(REPOS / tree) if tree else None
            texts = {a: render_prompt(pkg, a, det)["text"] for a in AGENTS}
            again = {a: render_prompt(pkg, a, det)["text"] for a in AGENTS}
            blocks = {a: tagged_blocks(texts[a]) for a in AGENTS}
            renders["{}|{}".format(kind, tree or "none")] = {
                "package_sha256": pkg["package_sha256"],
                "text_sha256": {a: sha(texts[a].encode("utf-8")) for a in AGENTS},
                "second_render_identical": all(texts[a] == again[a] for a in AGENTS),
                "block_sha256": {tag: sorted({sha(blocks[a][tag].encode("utf-8")) for a in AGENTS}) for tag in TAGGED},
                "blocks_equal_canonical_json": all(blocks[a][tag].encode("utf-8") == canonical_json(pkg[tag])
                                                   for a in AGENTS for tag in TAGGED),
            }

    report = {
        "unit": "D2",
        "fixture_trees": len(trees),
        "detection": detection,
        "renders": renders,
        "summary": {
            "detections_equal_expected": sum(v["equals_expected"] for v in detection.values()),
            "render_cases": len(renders) * len(AGENTS),
            "second_render_identical": sum(v["second_render_identical"] for v in renders.values()),
            "tagged_blocks_one_hash_per_tag": sum(all(len(h) == 1 for h in v["block_sha256"].values())
                                                  for v in renders.values()),
            "cases": len(renders),
        },
    }
    (OUT / "self_check.json").write_bytes(canonical_json(report) + b"\n")

    samples = OUT / "samples"
    samples.mkdir(exist_ok=True)
    det = detect_repo(REPOS / "py_uv_pytest")
    for a in AGENTS:
        (samples / "{}.md".format(a)).write_bytes(render_prompt(packages["allow_flag"], a, det)["text"].encode("utf-8"))
    print(json.dumps(report["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
