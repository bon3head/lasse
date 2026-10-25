"""D2 behavior tests for impl.handoff.render (packages built by D1 build_package from its fixtures)."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from impl.handoff import build_package
from impl.handoff import render as R
from impl.handoff.detect import detect_repo
from impl.handoff.package import HandoffDisabled, canonical_json, package_hash

HERE = Path(__file__).resolve().parent
D1 = HERE / "fixtures" / "d1"
REPOS = HERE / "fixtures" / "repos"
TREES = sorted(p.name for p in REPOS.iterdir() if p.is_dir())
ROOT = HERE.parents[2]


def _load(name):
    return json.loads((D1 / name).read_text())


def _build(kinds):
    repos = _load("repos.json")
    return build_package(_load("paper.json"), [repos[k] for k in kinds], (D1 / "fixture_paper.pdf").read_bytes(),
                         _load("repo_files.json"))


PACKAGE_KINDS = {"allow": ["allow"], "allow_flag": ["allow", "flag"], "block": ["block"], "none": []}


@pytest.fixture(scope="module")
def packages():
    return {k: _build(v) for k, v in PACKAGE_KINDS.items()}


def _with_body(package, **changes):
    p = copy.deepcopy(package)
    p.update(changes)
    p["package_sha256"] = package_hash(p)
    return p


@pytest.mark.parametrize("agent", R.AGENTS)
@pytest.mark.parametrize("tree", [None] + TREES)
def test_two_renders_are_byte_identical(packages, agent, tree):
    det = detect_repo(REPOS / tree) if tree else None
    for pkg in packages.values():
        a = R.render_prompt(pkg, agent, det)
        b = R.render_prompt(copy.deepcopy(pkg), agent, copy.deepcopy(det))
        assert a["text"].encode("utf-8") == b["text"].encode("utf-8")
        assert canonical_json(a) == canonical_json(b)


def test_render_is_identical_across_processes_and_hash_seeds(packages):
    script = (
        "import json,sys; from pathlib import Path; sys.path.insert(0, {root!r});"
        "from impl.handoff.tests.test_render import _build;"
        "from impl.handoff.render import render_prompt, AGENTS;"
        "from impl.handoff.detect import detect_repo;"
        "p=_build(['allow','flag']); d=detect_repo(Path({tree!r}));"
        "print(json.dumps([render_prompt(p,a,d)['text_sha256'] for a in AGENTS]))"
    ).format(root=str(ROOT), tree=str(REPOS / "py_uv_pytest"))
    outs = set()
    for seed in ("0", "1", "12345"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        outs.add(subprocess.run([sys.executable, "-c", script], env=env, check=True, capture_output=True,
                                text=True, cwd=str(ROOT)).stdout)
    det = detect_repo(REPOS / "py_uv_pytest")
    here = json.dumps([R.render_prompt(packages["allow_flag"], a, det)["text_sha256"] for a in R.AGENTS]) + "\n"
    assert outs == {here}


@pytest.mark.parametrize("tree", [None] + TREES)
def test_tagged_blocks_byte_identical_across_the_four_agents(packages, tree):
    det = detect_repo(REPOS / tree) if tree else None
    for pkg in packages.values():
        blocks = {a: R.tagged_blocks(R.render_prompt(pkg, a, det)["text"]) for a in R.AGENTS}
        for tag in R.TAGGED:
            payloads = {blocks[a][tag].encode("utf-8") for a in R.AGENTS}
            assert payloads == {canonical_json(pkg[tag])}
        assert all(sorted(b) == sorted(R.TAGGED) for b in blocks.values())


def _blocks_agree(texts):
    parsed = [R.tagged_blocks(t) for t in texts]
    return all(p.get(tag) == parsed[0].get(tag) for p in parsed for tag in R.TAGGED)


def test_toy_agent_prompts_with_differing_eval_targets_fail(packages):
    pkg = packages["allow"]
    texts = [R.render_prompt(pkg, a)["text"] for a in R.AGENTS]
    assert _blocks_agree(texts)
    assert pkg["eval_targets"], "fixture package must have eval targets"
    altered = _with_body(pkg, eval_targets=pkg["eval_targets"][1:])
    texts[2] = R.render_prompt(altered, R.AGENTS[2])["text"]
    assert not _blocks_agree(texts), "prompts with differing eval_targets must FAIL the cross-agent check"


def test_only_agent_instructions_differ_between_agents(packages):
    det = detect_repo(REPOS / "ts_pnpm_vitest")
    heads = set()
    tails = set()
    for agent in R.AGENTS:
        text = R.render_prompt(packages["allow_flag"], agent, det)["text"]
        head, sep, tail = text.partition("\n## Agent instructions\n")
        assert sep
        heads.add(head)
        tails.add(tail)
    assert len(heads) == 1
    assert len(tails) == len(R.AGENTS)


def test_templates_share_everything_above_agent_instructions():
    heads = {R.load_template(a).partition("\n## Agent instructions\n")[0] for a in R.AGENTS}
    assert len(heads) == 1


@pytest.mark.parametrize("agent", R.AGENTS)
def test_fixed_section_order_and_header(packages, agent):
    pkg = packages["allow_flag"]
    out = R.render_prompt(pkg, agent, detect_repo(REPOS / "rust_cargo"))
    text = out["text"]
    assert tuple(re.findall(r"^#{1,2} .+$", text, re.MULTILINE)) == R.SECTIONS
    assert text.splitlines()[2] == "package_sha256: " + pkg["package_sha256"]
    assert text.endswith("\n") and not text.endswith("\n\n")
    assert "{{" not in text


def test_rendered_prompt_shape_and_hashes(packages):
    pkg = packages["allow"]
    det = detect_repo(REPOS / "go_mod")
    out = R.render_prompt(pkg, "cursor", det)
    assert sorted(out) == ["agent", "detection", "package_sha256", "text", "text_sha256"]
    assert out["package_sha256"] == pkg["package_sha256"] == package_hash(pkg)
    assert out["agent"] == "cursor"
    assert out["detection"] == det and out["detection"] is not det
    assert out["text_sha256"] == hashlib.sha256(out["text"].encode("utf-8")).hexdigest()


def test_default_agent_is_generic(packages):
    assert R.DEFAULT_AGENT == "generic"
    assert R.render_prompt(packages["allow"])["agent"] == "generic"
    assert R.render_prompt(packages["allow"]) == R.render_prompt(packages["allow"], "generic", None)


def test_unknown_agent_is_rejected(packages):
    with pytest.raises(ValueError):
        R.render_prompt(packages["allow"], "copilot")


def test_tampered_or_invalid_package_is_rejected(packages):
    pkg = copy.deepcopy(packages["allow"])
    pkg["claims"] = pkg["claims"][:1]
    with pytest.raises(ValueError, match="package_sha256"):
        R.render_prompt(pkg, "generic")
    bad = copy.deepcopy(packages["allow"])
    del bad["provenance"]
    with pytest.raises(ValueError, match="schema"):
        R.render_prompt(bad, "generic")


@pytest.mark.parametrize("mutate", [
    lambda d: d.pop("ci"),
    lambda d: d.update(language=3),
    lambda d: d.update(deps=["b", "a"]),
    lambda d: d.update(gaps=[]),
])
def test_malformed_detection_is_rejected(packages, mutate):
    det = detect_repo(REPOS / "docs_only")
    mutate(det)
    with pytest.raises(ValueError):
        R.render_prompt(packages["allow"], "generic", det)


def test_environment_section_shows_detection_and_gaps(packages):
    text = R.render_prompt(packages["allow"], "codex", detect_repo(REPOS / "java_maven"))["text"]
    env = text.split("## Environment\n", 1)[1].split("\n## Agent instructions\n", 1)[0]
    assert "- Language: java" in env
    assert "- Package manager: maven" in env
    assert "- Test runner: null (not detected)" in env
    assert "- CI: null (not detected)" in env
    assert "com.google.guava:guava, org.junit.jupiter:junit-jupiter" in env
    assert "Detection gaps: test_runner, ci" in env


def test_backticks_in_payload_cannot_close_the_fence(packages):
    pkg = packages["allow"]
    claims = copy.deepcopy(pkg["claims"])
    claims[0]["text"] = "We show ```` fenced ``` text and a line\nbreak."
    altered = _with_body(pkg, claims=claims)
    text = R.render_prompt(altered, "claude_code")["text"]
    assert R.tagged_blocks(text)["claims"].encode("utf-8") == canonical_json(claims)
    assert "`````lasse:claims\n" in text


def test_no_timestamps_randomness_cli_or_deep_link_strings(packages):
    sources = [R.load_template(a) for a in R.AGENTS]
    sources += [R.render_prompt(p, a, detect_repo(REPOS / "py_pip_unittest"))["text"]
                for p in packages.values() for a in R.AGENTS]
    forbidden = [r"cursor://", r"cursor\.com/link", r"\bagent\s+-p\b", r"\bclaude\s+(-p\b|\")", r"\bcodex\s+exec\b",
                 r"\$\(cat", r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", r"\b\d{1,2}:\d{2}\s?(AM|PM)\b"]
    for text in sources:
        for pattern in forbidden:
            assert not re.search(pattern, text), pattern
    render_src = (HERE.parent / "render.py").read_text() + (HERE.parent / "detect.py").read_text()
    for name in ("random", "datetime", "time", "uuid", "subprocess", "socket", "urllib"):
        assert not re.search(r"^\s*(import|from)\s+{}\b".format(name), render_src, re.MULTILINE), name


def test_template_validation_rejects_placeholders_in_agent_block(monkeypatch, tmp_path):
    for agent in R.AGENTS:
        (tmp_path / "{}.md".format(agent)).write_bytes((R.TEMPLATES_DIR / "{}.md".format(agent)).read_bytes())
    p = tmp_path / "codex.md"
    p.write_text(p.read_text(encoding="utf-8") + "{{eval_targets}}\n", encoding="utf-8")
    monkeypatch.setattr(R, "TEMPLATES_DIR", tmp_path)
    R.load_template("cursor")
    with pytest.raises(ValueError, match="Agent instructions"):
        R.load_template("codex")


def test_crlf_template_renders_the_same_bytes(packages, monkeypatch, tmp_path):
    want = R.render_prompt(packages["allow"], "generic")["text"]
    raw = (R.TEMPLATES_DIR / "generic.md").read_bytes().replace(b"\n", b"\r\n")
    (tmp_path / "generic.md").write_bytes(raw)
    monkeypatch.setattr(R, "TEMPLATES_DIR", tmp_path)
    assert R.render_prompt(packages["allow"], "generic")["text"] == want


def test_render_is_gated_on_handoff_flag(packages, monkeypatch):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    with pytest.raises(HandoffDisabled):
        R.render(packages["allow"], "cursor", REPOS / "go_mod")
    monkeypatch.setenv("LASSE_FLAGS", "handoff")
    out = R.render(packages["allow"], "cursor", REPOS / "go_mod")
    assert out == R.render_prompt(packages["allow"], "cursor", detect_repo(REPOS / "go_mod"))
    assert R.render(packages["allow"])["detection"]["gaps"] == ["language", "package_manager", "test_runner", "ci"]
