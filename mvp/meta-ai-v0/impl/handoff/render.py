"""Deterministic agent prompt rendering from a HandoffPackage (D2).

``render_prompt`` is pure: the same (package, agent, detection) always gives the
same bytes. Templates live in ``templates/<agent>.md``; every template has the
same section order, and only the text under ``## Agent instructions`` differs.
That block may hold no placeholders, so package data reaches the prompt only
through the shared sections. ``render`` is the entry point gated on the
``handoff`` flag (default off).

The ``lasse:claims``, ``lasse:eval_targets`` and ``lasse:provenance`` blocks hold
the package fields as canonical JSON on one line. The fence is three backticks,
or one more than the longest backtick run in the payload, so a payload can never
close its own fence.

RenderedPrompt = {package_sha256, agent, detection, text, text_sha256};
``text_sha256`` is sha256 over ``text.encode("utf-8")``, the .md file bytes.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from .detect import FIELDS, PathLike, detect_repo, empty_detection
from .package import HandoffDisabled, canonical_json, package_hash, sha256_hex, validate_package

AGENTS = ("cursor", "claude_code", "codex", "generic")
DEFAULT_AGENT = "generic"
TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
TAGGED = ("claims", "eval_targets", "provenance")
SECTIONS = ("# Lassë handoff prompt", "## Paper", "## Claims", "## Eval targets", "## Provenance",
            "## Minimal experiment", "## Environment", "## Agent instructions")
PLACEHOLDERS = ("package_sha256", "paper", "claims", "eval_targets", "provenance", "min_experiment", "environment")

_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
_HEADING = re.compile(r"^#{1,2} .+$", re.MULTILINE)
_BLOCK = re.compile(r"^(`{3,})lasse:(\w+)\n(.*)\n\1$", re.MULTILINE)


def load_template(agent: str) -> str:
    """Template text with ``\\r\\n`` normalised, after checking section order and placeholders."""
    if agent not in AGENTS:
        raise ValueError("unknown agent: {!r}; expected one of {}".format(agent, ", ".join(AGENTS)))
    text = (TEMPLATES_DIR / "{}.md".format(agent)).read_bytes().decode("utf-8").replace("\r\n", "\n")
    headings = tuple(_HEADING.findall(text))
    if headings != SECTIONS:
        raise ValueError("template {} sections {} != {}".format(agent, headings, SECTIONS))
    head, _, instructions = text.partition("\n## Agent instructions\n")
    if tuple(_PLACEHOLDER.findall(head)) != PLACEHOLDERS:
        raise ValueError("template {} placeholders out of order".format(agent))
    if _PLACEHOLDER.search(instructions):
        raise ValueError("template {}: Agent instructions may not hold placeholders".format(agent))
    return text


def fenced(tag: str, payload: str) -> str:
    longest = max((len(m) for m in re.findall(r"`+", payload)), default=0)
    fence = "`" * max(3, longest + 1)
    return "{f}lasse:{t}\n{p}\n{f}".format(f=fence, t=tag, p=payload)


def tagged_blocks(text: str) -> Dict[str, str]:
    """Map tag -> payload for every ``lasse:<tag>`` fenced block in a rendered prompt."""
    return {m.group(2): m.group(3) for m in _BLOCK.finditer(text)}


def _value(v: Any) -> str:
    return "null (not detected)" if v is None else str(v)


def _paper_section(paper: Mapping[str, Any]) -> str:
    return "\n".join([
        "- Title: {}".format(paper["title"]),
        "- arXiv id: {} (version {})".format(paper["id"], paper["version"]),
        "- PDF: {}".format(paper["url"]),
        "- PDF sha256: {}".format(paper["pdf_sha256"]),
    ])


def _min_experiment_section(package: Mapping[str, Any]) -> str:
    exp = package["min_experiment"]
    lines = ["Goal: {}".format(exp["goal"]), "", "Steps:"]
    if exp["steps"]:
        lines.extend("{}. {}".format(i, s) for i, s in enumerate(exp["steps"], start=1))
    else:
        lines.append("(none in the package)")
    lines += ["", "Expected output: {}".format(exp["expected_output"]), "", "Data:"]
    if package["data"]:
        lines.extend("- {} (size: {}; license: {}; access: {})".format(
            d["name"], d["size"], d["license"] if d["license"] is not None else "UNSPECIFIED", d["access"])
            for d in package["data"])
    else:
        lines.append("- none named in the paper")
    c = package["compute"]
    lines += ["", "Compute: {}; VRAM: {}; estimated time: {}".format(
        c["cpu_or_gpu"], c["vram"] if c["vram"] is not None else "UNSPECIFIED", c["est_time"]), "", "Package gaps:"]
    lines.extend("- {}".format(g) for g in package["gaps"])
    if not package["gaps"]:
        lines.append("- none")
    return "\n".join(lines)


def _environment_section(detection: Mapping[str, Any]) -> str:
    lines = [
        "- Language: {}".format(_value(detection["language"])),
        "- Package manager: {}".format(_value(detection["package_manager"])),
        "- Test runner: {}".format(_value(detection["test_runner"])),
        "- CI: {}".format(_value(detection["ci"])),
        "- Declared dependencies: {}".format(", ".join(detection["deps"]) if detection["deps"] else "none found"),
        "",
        "Detection gaps: {}".format(", ".join(detection["gaps"]) if detection["gaps"] else "none"),
    ]
    return "\n".join(lines)


def check_detection(detection: Mapping[str, Any]) -> None:
    keys = set(FIELDS) | {"deps", "gaps"}
    if set(detection) != keys:
        raise ValueError("detection keys {} != {}".format(sorted(detection), sorted(keys)))
    for f in FIELDS:
        if detection[f] is not None and not isinstance(detection[f], str):
            raise ValueError("detection.{} must be a string or null".format(f))
    deps = detection["deps"]
    if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps) or deps != sorted(deps):
        raise ValueError("detection.deps must be a sorted list of strings")
    if list(detection["gaps"]) != [f for f in FIELDS if detection[f] is None]:
        raise ValueError("detection.gaps must list exactly the null fields, in field order")


def _check_package(package: Mapping[str, Any]) -> None:
    errors = validate_package(package)
    if errors:
        raise ValueError("package fails schema 751446a4: {}".format(errors[0]))
    if package_hash(package) != package["package_sha256"]:
        raise ValueError("package_sha256 does not match the package body")


def render_text(package: Mapping[str, Any], agent: str, detection: Mapping[str, Any]) -> str:
    template = load_template(agent)
    values: Dict[str, str] = {
        "package_sha256": package["package_sha256"],
        "paper": _paper_section(package["paper"]),
        "min_experiment": _min_experiment_section(package),
        "environment": _environment_section(detection),
    }
    for tag in TAGGED:
        values[tag] = fenced(tag, canonical_json(package[tag]).decode("utf-8"))
    return _PLACEHOLDER.sub(lambda m: values[m.group(1)], template)


def render_prompt(
    package: Mapping[str, Any],
    agent: str = DEFAULT_AGENT,
    detection: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Ungated pure core: RenderedPrompt for a validated package and a Detection (None = no repo)."""
    _check_package(package)
    det = copy.deepcopy(dict(detection)) if detection is not None else empty_detection()
    check_detection(det)
    text = render_text(package, agent, det)
    return {
        "package_sha256": package["package_sha256"],
        "agent": agent,
        "detection": det,
        "text": text,
        "text_sha256": sha256_hex(text.encode("utf-8")),
    }


def render(
    package: Mapping[str, Any],
    agent: str = DEFAULT_AGENT,
    repo_path: Optional[PathLike] = None,
) -> Dict[str, Any]:
    """Gated entry point: detect ``repo_path`` (or none) and render for ``agent``."""
    from impl.backend.store import enabled

    if not enabled("handoff"):
        raise HandoffDisabled("flag handoff is off")
    return render_prompt(package, agent, detect_repo(repo_path))


__all__: List[str] = [
    "AGENTS", "DEFAULT_AGENT", "check_detection", "fenced", "load_template", "render", "render_prompt",
    "render_text", "tagged_blocks",
]
