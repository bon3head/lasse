"""Deterministic target-environment detection from a local repo's files (D2).

Reads files only: no network, no subprocess, no import or exec of repo code
(``setup.py`` is parsed with ``ast``, never run). Each field is decided by the
first matching rule in the D2 brief's order. ``package_manager``, ``test_runner``
and ``deps`` are read from the detected language's own manifests, so a Python
repo that ships a docs ``package-lock.json`` is still ``pip``/``uv``/``poetry``.

Detection = {language, package_manager, test_runner, ci, deps[], gaps[]}; every
null field adds its name to ``gaps`` in field order. ``detect`` is gated on the
``handoff`` flag (default off); ``detect_repo`` is the ungated pure core.
"""

from __future__ import annotations

import ast
import configparser
import fnmatch
import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Union

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib  # type: ignore[no-redef]

from .package import HandoffDisabled

FIELDS = ("language", "package_manager", "test_runner", "ci")
MAX_FILE_BYTES = 2_000_000
_SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "env", "site-packages", "__pycache__", ".tox", ".nox", "dist", "build", "target", "vendor"}
_PY_LANG_FILES = ("pyproject.toml", "setup.py")
_JS_RUNNERS = (("jest", r"(?<![\w-])jest(?![\w-])"), ("vitest", r"(?<![\w-])vitest(?![\w-])"),
               ("mocha", r"(?<![\w-])mocha(?![\w-])"), ("node --test", r"(?<![\w-])node(?:\s+--?[\w-]+(?:=\S+)?)*\s+--test(?![\w-])"))
_RUN_SCRIPT = re.compile(r"^\s*(?:npm\s+(?:run|run-script)|yarn(?:\s+run)?|pnpm(?:\s+run)?)\s+([\w:.\-]+)\s*$")
_REQ_NAME = re.compile(r"^\s*([A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)")

PathLike = Union[str, "os.PathLike[str]"]


def _read(path: Path) -> Optional[str]:
    try:
        if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
            return None
        return path.read_bytes().decode("utf-8", errors="replace")
    except OSError:
        return None


def _toml(path: Path) -> Dict[str, Any]:
    text = _read(path)
    if text is None:
        return {}
    try:
        return tomllib.loads(text)
    except (tomllib.TOMLDecodeError, ValueError):
        return {}


def _json(path: Path) -> Dict[str, Any]:
    text = _read(path)
    if text is None:
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _root_files(root: Path) -> List[str]:
    try:
        return sorted(e.name for e in os.scandir(root) if e.is_file())
    except OSError:
        return []


def _requirements_files(names: Iterable[str]) -> List[str]:
    return [n for n in names if n.startswith("requirements") and n.endswith(".txt")]


def _gradle_files(names: Iterable[str]) -> List[str]:
    return [n for n in names if n.startswith("build.gradle")]


def _dicts(*values: Any) -> List[Dict[str, Any]]:
    return [v for v in values if isinstance(v, dict)]


def pep503(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _req_name(spec: Any) -> Optional[str]:
    if not isinstance(spec, str):
        return None
    m = _REQ_NAME.match(spec)
    return pep503(m.group(1)) if m else None


# ---------------------------------------------------------------------------
# Language and package manager
# ---------------------------------------------------------------------------

def _language(root: Path, names: List[str]) -> Optional[str]:
    present = set(names)
    if present & set(_PY_LANG_FILES) or _requirements_files(names):
        return "python"
    if "package.json" in present:
        return "typescript" if "tsconfig.json" in present else "javascript"
    if "Cargo.toml" in present:
        return "rust"
    if "go.mod" in present:
        return "go"
    if "pom.xml" in present or _gradle_files(names):
        return "java"
    return None


def _package_manager(language: Optional[str], names: List[str]) -> Optional[str]:
    present = set(names)
    if language == "python":
        if "uv.lock" in present:
            return "uv"
        if "poetry.lock" in present:
            return "poetry"
        if _requirements_files(names) or "setup.py" in present:
            return "pip"
    elif language in ("javascript", "typescript"):
        if "pnpm-lock.yaml" in present:
            return "pnpm"
        if "yarn.lock" in present:
            return "yarn"
        if "package-lock.json" in present:
            return "npm"
    elif language == "rust":
        return "cargo"
    elif language == "go":
        return "go"
    elif language == "java":
        if "pom.xml" in present:
            return "maven"
        if _gradle_files(names):
            return "gradle"
    return None


# ---------------------------------------------------------------------------
# Declared dependencies (direct only, all declared groups)
# ---------------------------------------------------------------------------

def _python_deps(root: Path, names: List[str]) -> Set[str]:
    deps: Set[str] = set()
    pyproject = _toml(root / "pyproject.toml") if "pyproject.toml" in names else {}
    project = pyproject.get("project") if isinstance(pyproject.get("project"), dict) else {}
    specs: List[Any] = list(project.get("dependencies") or []) if isinstance(project.get("dependencies"), list) else []
    for group in _dicts(project.get("optional-dependencies")):
        for v in group.values():
            if isinstance(v, list):
                specs.extend(v)
    for group in _dicts(pyproject.get("dependency-groups")):
        for v in group.values():
            if isinstance(v, list):
                specs.extend(v)
    poetry = (pyproject.get("tool") or {}).get("poetry") if isinstance(pyproject.get("tool"), dict) else None
    if isinstance(poetry, dict):
        tables = _dicts(poetry.get("dependencies"), poetry.get("dev-dependencies"))
        for g in _dicts(poetry.get("group")):
            for grp in g.values():
                if isinstance(grp, dict):
                    tables.extend(_dicts(grp.get("dependencies")))
        for t in tables:
            deps.update(pep503(k) for k in t if k.lower() != "python")

    for n in _requirements_files(names):
        for line in (_read(root / n) or "").splitlines():
            line = line.split(" #", 1)[0].strip()
            if not line or line.startswith(("#", "-", "git+", "http:", "https:", "file:", ".", "/")):
                continue
            specs.append(line)

    if "setup.py" in names:
        specs.extend(_setup_py_specs(_read(root / "setup.py") or ""))
    if "setup.cfg" in names:
        specs.extend(_setup_cfg_specs(_read(root / "setup.cfg") or ""))
    if "Pipfile" in names:
        pipfile = _toml(root / "Pipfile")
        for t in _dicts(pipfile.get("packages"), pipfile.get("dev-packages")):
            deps.update(pep503(k) for k in t)

    deps.update(n for n in (_req_name(s) for s in specs) if n)
    own = project.get("name")
    if isinstance(own, str):
        deps.discard(pep503(own))
    return deps


def _spec_strings(value: Any) -> List[str]:
    if isinstance(value, str):
        return value.splitlines()
    if isinstance(value, (list, tuple)):
        return [v for v in value if isinstance(v, str)]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _spec_strings(v)]
    return []


def _literal(node: ast.AST, names: Dict[str, ast.AST]) -> Any:
    if isinstance(node, ast.Name) and node.id in names:
        node = names[node.id]
    try:
        return ast.literal_eval(node)
    except (ValueError, SyntaxError, TypeError, RecursionError):
        return None


def _setup_py_specs(text: str) -> List[str]:
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return []
    assigned: Dict[str, ast.AST] = {}
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            assigned[stmt.targets[0].id] = stmt.value
    out: List[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        name = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else ""
        if name != "setup":
            continue
        for kw in node.keywords:
            if kw.arg in ("install_requires", "extras_require", "tests_require", "setup_requires"):
                out.extend(_spec_strings(_literal(kw.value, assigned)))
    return out


def _setup_cfg_specs(text: str) -> List[str]:
    cfg = configparser.ConfigParser(interpolation=None)
    try:
        cfg.read_string(text)
    except configparser.Error:
        return []
    out: List[str] = []
    if cfg.has_option("options", "install_requires"):
        out.extend(cfg.get("options", "install_requires").splitlines())
    if cfg.has_option("options", "tests_require"):
        out.extend(cfg.get("options", "tests_require").splitlines())
    if cfg.has_section("options.extras_require"):
        for _, v in cfg.items("options.extras_require"):
            out.extend(v.splitlines())
    return [s.strip() for s in out if s.strip() and not s.strip().startswith("#")]


def _js_deps(root: Path) -> Set[str]:
    pkg = _json(root / "package.json")
    deps: Set[str] = set()
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        for t in _dicts(pkg.get(key)):
            deps.update(k for k in t if isinstance(k, str))
    return deps


def _rust_deps(root: Path) -> Set[str]:
    cargo = _toml(root / "Cargo.toml")
    deps: Set[str] = set()
    workspace = cargo.get("workspace") if isinstance(cargo.get("workspace"), dict) else {}
    for t in _dicts(cargo.get("dependencies"), cargo.get("dev-dependencies"), cargo.get("build-dependencies"),
                    workspace.get("dependencies")):
        deps.update(t)
    return deps


def _go_deps(root: Path) -> Set[str]:
    deps: Set[str] = set()
    in_block = False
    for raw in (_read(root / "go.mod") or "").splitlines():
        line = raw.strip()
        if in_block:
            if line.startswith(")"):
                in_block = False
                continue
            entry = line
        elif line.startswith("require") and line.rstrip().endswith("("):
            in_block = True
            continue
        elif line.startswith("require "):
            entry = line[len("require "):].strip()
        else:
            continue
        if not entry or entry.startswith("//") or "// indirect" in entry:
            continue
        deps.add(entry.split()[0])
    return deps


_GRADLE_DEP = re.compile(
    r"\b(?:implementation|api|compileOnly|runtimeOnly|annotationProcessor|kapt|ksp|compile|runtime|"
    r"testImplementation|testCompileOnly|testRuntimeOnly|testCompile|androidTestImplementation)"
    r"\s*\(?\s*['\"]([\w.\-]+):([\w.\-]+)(?::[^'\"]*)?['\"]")


def _java_deps(root: Path, names: List[str]) -> Set[str]:
    deps: Set[str] = set()
    pom = _read(root / "pom.xml") if "pom.xml" in names else None
    if pom:
        try:
            project = ET.fromstring(pom)
        except ET.ParseError:
            project = None
        if project is not None:
            for child in project:
                if child.tag.rsplit("}", 1)[-1] != "dependencies":
                    continue
                for dep in child:
                    fields = {c.tag.rsplit("}", 1)[-1]: (c.text or "").strip() for c in dep}
                    if fields.get("groupId") and fields.get("artifactId"):
                        deps.add("{}:{}".format(fields["groupId"], fields["artifactId"]))
    for n in _gradle_files(names):
        text = re.sub(r"/\*.*?\*/", "", _read(root / n) or "", flags=re.DOTALL)
        text = re.sub(r"(?m)^\s*//.*$", "", text)
        for m in _GRADLE_DEP.finditer(text):
            deps.add("{}:{}".format(m.group(1), m.group(2)))
    return deps


def _deps(language: Optional[str], root: Path, names: List[str]) -> List[str]:
    if language == "python":
        found = _python_deps(root, names)
    elif language in ("javascript", "typescript"):
        found = _js_deps(root)
    elif language == "rust":
        found = _rust_deps(root)
    elif language == "go":
        found = _go_deps(root)
    elif language == "java":
        found = _java_deps(root, names)
    else:
        found = set()
    return sorted(found)


# ---------------------------------------------------------------------------
# Test runner and CI
# ---------------------------------------------------------------------------

def _has_file_named(root: Path, filename: str) -> bool:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DIRS and not d.startswith("."))
        if filename in filenames:
            return True
    return False


def _pytest_configured(root: Path, names: List[str]) -> bool:
    if "pyproject.toml" in names:
        tool = _toml(root / "pyproject.toml").get("tool")
        if isinstance(tool, dict) and any(k == "pytest" or k.startswith("pytest") for k in tool):
            return True
    if "pytest.ini" in names:
        return True
    if "setup.cfg" in names and re.search(r"^\[tool:pytest\]", _read(root / "setup.cfg") or "", re.MULTILINE):
        return True
    if "tox.ini" in names and re.search(r"^\[pytest\]", _read(root / "tox.ini") or "", re.MULTILINE):
        return True
    return _has_file_named(root, "conftest.py")


def _js_test_command(root: Path) -> str:
    scripts = _json(root / "package.json").get("scripts")
    if not isinstance(scripts, dict):
        return ""
    parts: List[str] = []
    seen: Set[str] = set()
    pending = ["test"]
    while pending and len(seen) < 8:
        name = pending.pop(0)
        if name in seen or not isinstance(scripts.get(name), str):
            continue
        seen.add(name)
        cmd = scripts[name]
        parts.append(cmd)
        for piece in re.split(r"&&|\|\||;", cmd):
            m = _RUN_SCRIPT.match(piece)
            if m:
                pending.append(m.group(1))
    return "\n".join(parts)


def _test_runner(language: Optional[str], root: Path, names: List[str], deps: List[str]) -> Optional[str]:
    if language == "python":
        if "pytest" in deps or _pytest_configured(root, names):
            return "pytest"
    elif language in ("javascript", "typescript"):
        cmd = _js_test_command(root)
        for runner, pattern in _JS_RUNNERS:
            if re.search(pattern, cmd):
                return runner
    elif language == "rust":
        return "cargo test"
    elif language == "go":
        return "go test"
    return None


def _ci(root: Path) -> Optional[str]:
    workflows = root / ".github" / "workflows"
    try:
        if workflows.is_dir() and any(e.is_file() and fnmatch.fnmatchcase(e.name, "*.y*ml") for e in os.scandir(workflows)):
            return "github_actions"
    except OSError:
        pass
    if (root / ".gitlab-ci.yml").is_file():
        return "gitlab"
    if (root / ".circleci" / "config.yml").is_file():
        return "circleci"
    return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def empty_detection() -> Dict[str, Any]:
    return {"language": None, "package_manager": None, "test_runner": None, "ci": None,
            "deps": [], "gaps": list(FIELDS)}


def detect_repo(repo_path: Optional[PathLike]) -> Dict[str, Any]:
    """Detection for ``repo_path`` (an existing directory) or, for None, all-null detection."""
    if repo_path is None:
        return empty_detection()
    root = Path(repo_path)
    if not root.is_dir():
        raise NotADirectoryError(str(repo_path))
    names = _root_files(root)
    language = _language(root, names)
    deps = _deps(language, root, names)
    out: Dict[str, Any] = {
        "language": language,
        "package_manager": _package_manager(language, names),
        "test_runner": _test_runner(language, root, names, deps),
        "ci": _ci(root),
        "deps": deps,
    }
    out["gaps"] = [f for f in FIELDS if out[f] is None]
    return out


def detect(repo_path: Optional[PathLike] = None) -> Dict[str, Any]:
    """Gated entry point: raises ``HandoffDisabled`` unless flag ``handoff`` is on."""
    from impl.backend.store import enabled

    if not enabled("handoff"):
        raise HandoffDisabled("flag handoff is off")
    return detect_repo(repo_path)
