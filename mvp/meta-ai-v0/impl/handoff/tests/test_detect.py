"""D2 behavior tests for impl.handoff.detect (fixture trees under tests/fixtures/repos)."""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
from pathlib import Path

import pytest

from impl.handoff import detect as D
from impl.handoff.package import HandoffDisabled, canonical_json

REPOS = Path(__file__).resolve().parent / "fixtures" / "repos"
TREES = sorted(p.name for p in REPOS.iterdir() if p.is_dir())


def _expected(name):
    return json.loads((REPOS / "{}.expected.json".format(name)).read_text(encoding="utf-8"))


def _tree(tmp_path, files):
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return tmp_path


def test_fixture_set_covers_the_brief_minimum():
    expected = [_expected(t) for t in TREES]
    assert len(TREES) >= 6
    assert sum(e["language"] == "python" for e in expected) >= 2
    assert sum(e["language"] not in (None, "python") for e in expected) >= 2
    assert sum(e["test_runner"] is None and e["language"] is not None for e in expected) >= 2
    assert sorted(p.name[: -len(".expected.json")] for p in REPOS.glob("*.expected.json")) == TREES


@pytest.mark.parametrize("name", TREES)
def test_fixture_detection_equals_expected_json(name):
    assert D.detect_repo(REPOS / name) == _expected(name)


@pytest.mark.parametrize("name", TREES)
def test_gaps_are_exactly_the_null_fields_in_order(name):
    det = D.detect_repo(REPOS / name)
    assert det["gaps"] == [f for f in D.FIELDS if det[f] is None]
    assert det["deps"] == sorted(det["deps"])
    assert list(det) == ["language", "package_manager", "test_runner", "ci", "deps", "gaps"]


@pytest.mark.parametrize("name", [t for t in TREES if _expected(t)["test_runner"] is None])
def test_no_runner_tree_has_null_runner_and_gap(name):
    det = D.detect_repo(REPOS / name)
    assert det["test_runner"] is None
    assert "test_runner" in det["gaps"]


def test_same_tree_gives_byte_identical_detection():
    for name in TREES:
        assert canonical_json(D.detect_repo(REPOS / name)) == canonical_json(D.detect_repo(REPOS / name))


def test_toy_pyproject_plus_pytest_passes_and_removal_flips_to_null(tmp_path):
    tree = tmp_path / "toy"
    shutil.copytree(REPOS / "py_uv_pytest", tree)
    det = D.detect_repo(tree)
    assert (det["language"], det["test_runner"]) == ("python", "pytest")

    pyproject = tree / "pyproject.toml"
    pyproject.write_text(pyproject.read_text().replace('"pytest>=8", ', ""), encoding="utf-8")
    removed = D.detect_repo(tree)
    assert "pytest" not in removed["deps"]
    assert removed["test_runner"] is None, "detection still says pytest after pytest was removed: FAIL"
    assert removed["gaps"] == ["test_runner"]


def test_no_repo_gives_all_null_detection():
    assert D.detect_repo(None) == {
        "language": None, "package_manager": None, "test_runner": None, "ci": None,
        "deps": [], "gaps": ["language", "package_manager", "test_runner", "ci"],
    }


def test_missing_path_or_file_path_is_rejected(tmp_path):
    with pytest.raises(NotADirectoryError):
        D.detect_repo(tmp_path / "absent")
    f = tmp_path / "file.txt"
    f.write_text("x")
    with pytest.raises(NotADirectoryError):
        D.detect_repo(f)


def test_detection_runs_no_code_and_opens_no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("detection must not execute code or open sockets")

    monkeypatch.setattr(subprocess, "Popen", boom)
    monkeypatch.setattr(os, "system", boom)
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    for name in TREES:
        assert D.detect_repo(REPOS / name) == _expected(name)


@pytest.mark.parametrize("files", [
    {"pyproject.toml": "[project]\nname='x'\n\n[tool.pytest.ini_options]\naddopts='-q'\n"},
    {"setup.py": "from setuptools import setup\nsetup(name='x')\n", "pytest.ini": "[pytest]\n"},
    {"requirements.txt": "numpy\n", "setup.cfg": "[metadata]\nname = x\n\n[tool:pytest]\naddopts = -q\n"},
    {"requirements.txt": "numpy\n", "tox.ini": "[tox]\n\n[pytest]\naddopts = -q\n"},
    {"requirements.txt": "numpy\n", "conftest.py": ""},
    {"requirements-test.txt": "PyTest==8.0\n"},
    {"setup.cfg": "[options]\ninstall_requires =\n    pytest\n", "setup.py": "from setuptools import setup\nsetup()\n"},
])
def test_each_pytest_rule_detects_pytest(tmp_path, files):
    det = D.detect_repo(_tree(tmp_path, files))
    assert det["language"] == "python"
    assert det["test_runner"] == "pytest"


def test_conftest_inside_skipped_dirs_does_not_count(tmp_path):
    det = D.detect_repo(_tree(tmp_path, {"requirements.txt": "numpy\n", "node_modules/x/conftest.py": "",
                                          ".venv/lib/conftest.py": ""}))
    assert det["test_runner"] is None


@pytest.mark.parametrize("script,runner", [
    ("jest --coverage", "jest"),
    ("vitest", "vitest"),
    ("mocha 'test/**/*.js'", "mocha"),
    ("node --test", "node --test"),
    ("node --experimental-strip-types --test test/", "node --test"),
    ("npm run unit", "jest"),
    ("pnpm run unit", "jest"),
    ("react-scripts test", None),
    ("jest-junit-reporter", None),
    ("tap", None),
])
def test_package_json_test_script_rules(tmp_path, script, runner):
    pkg = {"name": "x", "scripts": {"test": script, "unit": "jest"}}
    det = D.detect_repo(_tree(tmp_path, {"package.json": json.dumps(pkg)}))
    assert det["test_runner"] == runner


def test_package_json_script_cycle_terminates(tmp_path):
    pkg = {"scripts": {"test": "npm run a", "a": "npm run test"}}
    assert D.detect_repo(_tree(tmp_path, {"package.json": json.dumps(pkg)}))["test_runner"] is None


@pytest.mark.parametrize("files,ci", [
    ({".github/workflows/a.yaml": "on: push\n"}, "github_actions"),
    ({".github/workflows/README.md": "x"}, None),
    ({".github/workflows/a.yml": "x", ".gitlab-ci.yml": "x"}, "github_actions"),
    ({".gitlab-ci.yml": "x", ".circleci/config.yml": "x"}, "gitlab"),
    ({".circleci/config.yml": "x"}, "circleci"),
    ({".circleci/config.yaml": "x"}, None),
])
def test_ci_rules_first_match_wins(tmp_path, files, ci):
    files = dict(files, **{"go.mod": "module x\n"})
    assert D.detect_repo(_tree(tmp_path, files))["ci"] == ci


@pytest.mark.parametrize("files,language,manager", [
    ({"setup.py": "", "package.json": "{}"}, "python", "pip"),
    ({"pyproject.toml": "", "uv.lock": "", "poetry.lock": "", "requirements.txt": ""}, "python", "uv"),
    ({"pyproject.toml": "", "poetry.lock": "", "requirements.txt": ""}, "python", "poetry"),
    ({"package.json": "{}", "tsconfig.json": "{}", "yarn.lock": "", "package-lock.json": "{}"}, "typescript", "yarn"),
    ({"package.json": "{}", "pnpm-lock.yaml": "", "yarn.lock": ""}, "javascript", "pnpm"),
    ({"package.json": "{}"}, "javascript", None),
    ({"Cargo.toml": "", "go.mod": ""}, "rust", "cargo"),
    ({"pom.xml": "<project/>", "build.gradle": ""}, "java", "maven"),
    ({"build.gradle": ""}, "java", "gradle"),
    ({"uv.lock": "", "yarn.lock": ""}, None, None),
])
def test_language_and_manager_first_match_wins(tmp_path, files, language, manager):
    det = D.detect_repo(_tree(tmp_path, files))
    assert (det["language"], det["package_manager"]) == (language, manager)


def test_malformed_manifests_do_not_raise(tmp_path):
    det = D.detect_repo(_tree(tmp_path, {"pyproject.toml": "[project\nbroken", "setup.py": "def (:\n",
                                          "setup.cfg": "no section header\n", "Pipfile": "[[[",
                                          "package.json": "[1, 2"}))
    assert det["language"] == "python"
    assert det["deps"] == []


def test_detect_is_gated_on_handoff_flag(monkeypatch):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    with pytest.raises(HandoffDisabled):
        D.detect(REPOS / "go_mod")
    monkeypatch.setenv("LASSE_FLAGS", "handoff")
    assert D.detect(REPOS / "go_mod") == _expected("go_mod")
