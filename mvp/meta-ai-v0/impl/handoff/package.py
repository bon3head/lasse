"""Deterministic HandoffPackage generator (D1).

``build_package`` is pure: the same (paper, repos, pdf_bytes, repo_files) always
gives the same package and the same ``package_sha256``. Network access lives in
``fetch_pdf`` / ``fetch_repo_files``; persistence lives in ``generate_package``,
which is the only entry point gated on the ``handoff`` flag.

Extraction favours precision over recall: a claim always carries a locator, and
an eval target is emitted only if its value string occurs verbatim on the page
named by its locator.
"""

from __future__ import annotations

import bisect
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.json"
SCHEMA_SHA256 = "751446a4f49f779bbe4ceda66edcfe6f1457e8817d5dba8e5f72e343c3236c7a"

PDF_URL_TEMPLATE = "https://arxiv.org/pdf/{id}v{version}"
PDF_MIN_INTERVAL_SECONDS = 3.0
COPY_WINDOW = 40
MAX_CLAIMS = 12
MAX_TARGETS = 40
USER_AGENT = "lasse-d1-handoff/0.1 (research handoff; contact via repo)"

NEURIPS_SOURCE = "neurips_paper_checklist_2026_page"
PINEAU_SOURCE = "pineau_ml_repro_checklist_v2.0"
PWC_SOURCE = "pwc_ml_code_completeness"

NEURIPS_CITE = "NeurIPS Paper Checklist, 2026 page, retrieved 2026-10-25"
PINEAU_CITE = "Pineau ML Reproducibility Checklist v2.0 (Apr 7 2020)"
PWC_CITE = "PwC ML Code Completeness Checklist"

_STATE_RANK = {"allow": 0, "flag": 1, "block": 2}


class HandoffDisabled(RuntimeError):
    """Raised by generate_package when flag ``handoff`` is off."""


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def package_hash(package: Mapping[str, Any]) -> str:
    body = {k: v for k, v in package.items() if k != "package_sha256"}
    return sha256_hex(canonical_json(body))


def norm(v: str) -> str:
    """Remove all whitespace and ``%``; if a ``.`` remains, strip trailing zeros then a trailing ``.``."""
    s = re.sub(r"\s+", "", v).replace("%", "")
    if "." in s:
        s = s.rstrip("0")
        if s.endswith("."):
            s = s[:-1]
    return s


# ---------------------------------------------------------------------------
# PDF text, sections and sentences
# ---------------------------------------------------------------------------

def extract_pages(pdf_bytes: bytes) -> List[str]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(pdf_bytes))
    return [(page.extract_text() or "") for page in reader.pages]


_NUMBERED_HEADING = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){0,2})\.?\s+([A-Z][A-Za-z][^\n]{0,70})$")
_APPENDIX_HEADING = re.compile(r"^(?:Appendix|APPENDIX)\s+([A-Z])\b")
_NAMED_HEADINGS = (
    "Introduction", "Related Work", "Background", "Method", "Methods", "Experiments", "Results",
    "Conclusion", "Conclusions", "Discussion", "Limitations", "Broader Impact", "Broader Impacts",
    "Acknowledgements", "Acknowledgments", "References",
)
_ABSTRACT_LINE = re.compile(r"^(?:Abstract|ABSTRACT)\b")
_BARE_NUMBERS = re.compile(r"^[\d.,%\s\-\u2212+]+$")
_CAPTION = re.compile(r"^(Table|Figure|Fig\.)\s+(\d+)\s*[:.]")


def _heading_anchor(line: str) -> Optional[str]:
    s = line.strip()
    if not s:
        return None
    if _ABSTRACT_LINE.match(s) and len(s) < 120:
        return "Abstract"
    if s in _NAMED_HEADINGS:
        return s
    if s.isupper() and s.title() in _NAMED_HEADINGS:
        return s.title()
    if s.isupper() and s.title() == "Abstract":
        return "Abstract"
    m = _APPENDIX_HEADING.match(s)
    if m and len(s) < 60:
        return "Appendix " + m.group(1)
    m = _NUMBERED_HEADING.match(s)
    if m and not s.endswith(".") and not re.search(r"\d\s*$", s) and not _CAPTION.match(s):
        return "Section " + m.group(1)
    return None


class _Page:
    """One page: joined text, per-line anchors and a char-offset -> anchor map."""

    def __init__(self, number: int, raw: str, carry_anchor: str) -> None:
        self.number = number
        self.raw = raw
        self.lines = [ln.rstrip() for ln in raw.splitlines()]
        self.line_anchor: List[str] = []
        anchor = carry_anchor
        for ln in self.lines:
            found = _heading_anchor(ln)
            if found:
                anchor = found
            self.line_anchor.append(anchor)
        self.end_anchor = anchor
        parts: List[str] = []
        self.offsets: List[int] = []
        self.offset_anchor: List[str] = []
        pos = 0
        prev_hard = False
        for ln, anc in zip(self.lines, self.line_anchor):
            text = ln.strip()
            if not text:
                continue
            hard = bool(_heading_anchor(text) or _CAPTION.match(text) or _ROW.match(text) or _BARE_NUMBERS.match(text))
            if parts and (hard or prev_hard):
                joiner = "\n"
            elif parts and parts[-1].endswith("-"):
                joiner = ""
            else:
                joiner = " " if parts else ""
            prev_hard = hard
            pos += len(joiner)
            self.offsets.append(pos)
            self.offset_anchor.append(anc)
            parts.append(joiner + text)
            pos += len(text)
        self.joined = "".join(parts)

    def anchor_at(self, offset: int) -> str:
        i = bisect.bisect_right(self.offsets, offset) - 1
        if i < 0:
            return self.offset_anchor[0] if self.offset_anchor else "Page {}".format(self.number)
        return self.offset_anchor[i]


def _build_pages(texts: Sequence[str]) -> List[_Page]:
    pages: List[_Page] = []
    carry = ""
    for i, raw in enumerate(texts, start=1):
        page = _Page(i, raw, carry or "Page {}".format(i))
        pages.append(page)
        carry = page.end_anchor if not page.end_anchor.startswith("Page ") else ""
    return pages


_ABBREV = ("et al.", "e.g.", "i.e.", "Fig.", "Figs.", "Eq.", "Eqs.", "vs.", "cf.", "Tab.", "Sec.", "No.", "approx.", "Dr.")


def _split_sentences(text: str) -> List[Tuple[int, str]]:
    out: List[Tuple[int, str]] = []
    base = 0
    for paragraph in text.split("\n"):
        out.extend((base + o, sent) for o, sent in _split_paragraph(paragraph))
        base += len(paragraph) + 1
    return out


def _split_paragraph(text: str) -> List[Tuple[int, str]]:
    masked = text
    for ab in _ABBREV:
        masked = masked.replace(ab, ab.replace(".", "\x00"))
    out: List[Tuple[int, str]] = []
    start = 0
    for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z\"(])", masked):
        out.append((start, text[start:m.start()]))
        start = m.end()
    if start < len(text):
        out.append((start, text[start:]))
    return [(o, s.strip()) for o, s in out if s.strip()]


def _body_pages(pages: Sequence[_Page]) -> List[_Page]:
    """Pages up to (and excluding text after) a References heading."""
    kept: List[_Page] = []
    for page in pages:
        kept.append(page)
        if any(ln.strip() == "References" for ln in page.lines):
            break
    return kept


# ---------------------------------------------------------------------------
# Claims
# ---------------------------------------------------------------------------

_CLAIM_CUE = re.compile(
    r"\b(we (?:propose|introduce|present|show|demonstrate|find|achieve|obtain|prove|develop|study|release)|"
    r"our (?:method|model|approach|results|framework|system)|outperform\w*|state[- ]of[- ]the[- ]art|"
    r"results show|experiments show|achieves?|improves?)\b",
    re.IGNORECASE,
)


def extract_claims(pages: Sequence[_Page]) -> List[Dict[str, Any]]:
    claims: List[Dict[str, Any]] = []
    seen = set()
    for page in _body_pages(pages):
        for offset, sentence in _split_sentences(page.joined):
            if not (30 <= len(sentence) <= 400) or not _CLAIM_CUE.search(sentence):
                continue
            if _CAPTION.match(sentence) or sentence in seen:
                continue
            seen.add(sentence)
            claims.append({
                "text": sentence,
                "locator": {"page": page.number, "anchor": page.anchor_at(offset)},
            })
            if len(claims) >= MAX_CLAIMS:
                return claims
    return claims


# ---------------------------------------------------------------------------
# Eval targets
# ---------------------------------------------------------------------------

_METRIC = (
    r"top-?[15]\s+accuracy|top-?[15]\s+error|top-?[15]|accuracy|F1(?:\s+score)?|BLEU|ROUGE-?[L12]?|perplexity|"
    r"mAP|AUROC|ROC-?AUC|AUC|exact match|WER|CER|mIoU|IoU|recall|precision|error rate|PSNR|SSIM|FID|CIDEr|METEOR|MRR|"
    r"NDCG(?:@\d+)?|Hits@\d+|win rates?|fitness|log-?loss|bits per (?:byte|symbol)"
)
_NUM = r"\d+\.\d+|\d+"
_VALUE = r"(?<![\w.\-+])(?P<v>(?:{n})(?:\s?%)?)(?![\w])(?!\.\d)".format(n=_NUM)
_METRIC_RE = re.compile(r"(?<![\w-])(?:{})(?![\w])".format(_METRIC), re.IGNORECASE)
_METRIC_THEN_VALUE = re.compile(
    r"(?P<m>(?<![\w-])(?:{m})(?![\w]))(?P<gap>[^0-9\n;()]{{0,40}}?)".format(m=_METRIC) + _VALUE, re.IGNORECASE)
_VALUE_THEN_METRIC = re.compile(
    _VALUE + r"\s(?P<m>(?<![\w-])(?:{m})(?![\w]))".format(m=_METRIC), re.IGNORECASE)
_DELTA_WORDS = re.compile(r"\b(by|over|than|gain|gains|improv\w*|reduc\w*|drop\w*|increas\w*|decreas\w*|from|relative|points?)\b|\+", re.IGNORECASE)
_P_VALUE_BEFORE = re.compile(r"\bp\s*[<=>\u2264\u2265]\s*$", re.IGNORECASE)
_TABLE_REF = re.compile(r"\bTable\s+(\d+)\b")


def _value_ok(v: str) -> bool:
    return "." in v or "%" in v


def _skip_context(sentence: str, start: int) -> bool:
    before = sentence[max(0, start - 12):start]
    return bool(_DELTA_WORDS.search(before) or _P_VALUE_BEFORE.search(before))


def _clean_metric(m: str) -> str:
    return re.sub(r"\s+", " ", m).strip()


def _sentence_targets(sentence: str, section_anchor: str, page: int) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    used = set()
    table = _TABLE_REF.search(sentence)
    anchor = "Table " + table.group(1) if table else section_anchor

    def add(metric: str, value: str) -> None:
        out.append({"metric": _clean_metric(metric), "value": value,
                    "locator": {"page": page, "anchor": anchor}, "tolerance": "UNSPECIFIED"})

    for m in _METRIC_THEN_VALUE.finditer(sentence):
        v = m.group("v")
        if not _value_ok(v) or _DELTA_WORDS.search(m.group("gap")):
            continue
        if _skip_context(sentence, m.start("v")):
            continue
        if m.start("v") in used:
            continue
        used.add(m.start("v"))
        add(m.group("m"), v)
    for m in _VALUE_THEN_METRIC.finditer(sentence):
        v = m.group("v")
        if not _value_ok(v) or m.start("v") in used:
            continue
        if _skip_context(sentence, m.start("v")):
            continue
        used.add(m.start("v"))
        add(m.group("m"), v)
    return out


_ROW = re.compile(r"^(?P<label>[A-Za-z][\w\-\.\(\)\+/ ]*?)\s+(?P<cells>(?:\d+\.\d+\s?%?\s+)*\d+\.\d+\s?%?)$")


def _table_targets(page: _Page) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    lines = [ln.strip() for ln in page.lines]
    for i, line in enumerate(lines):
        cap = re.match(r"^Table\s+(\d+)\s*[:.]", line)
        if not cap:
            continue
        rows: List[Tuple[int, str, List[str]]] = []
        for j in range(i + 1, min(i + 25, len(lines))):
            m = _ROW.match(lines[j])
            if m:
                cells = re.findall(r"\d+\.\d+\s?%?", m.group("cells"))
                rows.append((j, m.group("label").strip(), [c.strip() for c in cells]))
        if not rows:
            continue
        header_text = "\n".join(lines[i:rows[0][0]])
        header_metrics = [_clean_metric(x.group(0)) for x in _METRIC_RE.finditer(header_text)]
        if not header_metrics:
            continue
        for _, label, cells in rows:
            if len(cells) != len(header_metrics):
                continue
            for metric, cell in zip(header_metrics, cells):
                out.append({"metric": "{} [{}]".format(metric, label), "value": cell,
                            "locator": {"page": page.number, "anchor": "Table " + cap.group(1)},
                            "tolerance": "UNSPECIFIED"})
    return out


def value_on_page(value: str, page_text: str) -> bool:
    """True iff ``value`` occurs verbatim on the page as a whole number token."""
    if not value:
        return False
    pattern = r"(?<![\w.])" + re.escape(value) + r"(?![\w])(?!\.\d)"
    return re.search(pattern, page_text) is not None


def filter_targets(candidates: Iterable[Mapping[str, Any]], page_texts: Sequence[str]) -> List[Dict[str, Any]]:
    """Drop every target whose value is not verbatim on its locator's page."""
    kept: List[Dict[str, Any]] = []
    for t in candidates:
        page_no = t["locator"]["page"]
        if not (1 <= page_no <= len(page_texts)):
            continue
        if not value_on_page(t["value"], page_texts[page_no - 1]):
            continue
        kept.append(dict(t))
    return kept


def extract_eval_targets(pages: Sequence[_Page], page_texts: Sequence[str]) -> List[Dict[str, Any]]:
    candidates: List[Dict[str, Any]] = []
    for page in _body_pages(pages):
        for offset, sentence in _split_sentences(page.joined):
            candidates.extend(_sentence_targets(sentence, page.anchor_at(offset), page.number))
        candidates.extend(_table_targets(page))
    seen = set()
    unique: List[Dict[str, Any]] = []
    for t in candidates:
        key = (t["metric"].lower(), t["value"], t["locator"]["page"], t["locator"]["anchor"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(t)
    return filter_targets(unique, page_texts)[:MAX_TARGETS]


# ---------------------------------------------------------------------------
# Datasets, compute
# ---------------------------------------------------------------------------

_DATASET = re.compile(
    r"(?:on|using|with|of|across)\s+(?:the\s+)?(?P<n>[A-Z][A-Za-z0-9\-]*(?:\s[A-Z0-9][A-Za-z0-9\-]*)?)\s+"
    r"(?:dataset|benchmark|corpus|data set)")
_STOP_DATASET = {"The", "This", "That", "Our", "Each", "Both", "Several", "Many", "Other"}


def extract_datasets(pages: Sequence[_Page]) -> List[str]:
    names: List[str] = []
    for page in _body_pages(pages):
        for m in _DATASET.finditer(page.joined):
            n = m.group("n").strip()
            if n in _STOP_DATASET or n in names:
                continue
            names.append(n)
    return names


def extract_compute(pages: Sequence[_Page]) -> Dict[str, Any]:
    text = " ".join(p.joined for p in _body_pages(pages))
    has_gpu = re.search(r"\b(GPUs?|TPUs?|A100|V100|H100|RTX\s?\d+|Titan)\b", text) is not None
    has_cpu_only = re.search(r"\b(?:on|using|with)\s+(?:a\s+)?(?:single\s+)?CPUs?(?:\s+only)?\b", text) is not None
    if has_gpu:
        kind = "gpu"
    elif has_cpu_only:
        kind = "cpu"
    else:
        kind = "UNSPECIFIED"
    vram = None
    m = re.search(r"(\d+\s?GB)\s+(?:of\s+)?(?:GPU\s+)?(?:memory|VRAM)|(?:GPU|VRAM)[^.]{0,30}?(\d+\s?GB)", text)
    if m:
        vram = (m.group(1) or m.group(2)).strip()
    est = "UNSPECIFIED"
    m = re.search(r"(?:train\w*|takes?|took|requires?)[^.]{0,60}?(\d+(?:\.\d+)?\s?(?:GPU[- ])?(?:hours?|hrs?|days?|minutes?))", text, re.IGNORECASE)
    if m:
        est = m.group(1).strip()
    return {"cpu_or_gpu": kind, "vram": vram, "est_time": est}


# ---------------------------------------------------------------------------
# Licenses and code reuse
# ---------------------------------------------------------------------------

def effective_state(repo: Mapping[str, Any]) -> str:
    """Stricter of the stored license_state and the license gate's reading of spdx."""
    from impl.license_gate import resolve_state

    stored = repo.get("license_state")
    stored = stored if stored in _STATE_RANK else "block"
    spdx = repo.get("spdx")
    gate = resolve_state(spdx).value if spdx else "block"
    return max(stored, gate, key=lambda s: _STATE_RANK[s])


def decide_code_reuse(repos: Sequence[Mapping[str, Any]]) -> str:
    states = [effective_state(r) for r in repos]
    if not states or "block" in states:
        return "NO_CODE_REUSE"
    if "flag" in states:
        return "DEPENDENCY_OR_CLEAN_ROOM"
    return "ALLOWED_WITH_ATTRIBUTION"


_NO_REUSE_TEXT = (
    "No code reuse. Do not open, copy or adapt any repository source, comments, tests or assets. "
    "Implement only from the paper text; keep notes in your own words."
)
_ALLOWED_TEXT = (
    "Code reuse allowed with attribution. Keep each repository's copyright notice and license text, "
    "and credit the repository and paper in the README and source headers."
)


def clean_room_rules(repos: Sequence[Mapping[str, Any]], code_reuse: str, paper: Mapping[str, Any]) -> str:
    from impl.license_gate import LicenseState, render_clean_room_notice

    if code_reuse == "ALLOWED_WITH_ATTRIBUTION":
        return _ALLOWED_TEXT
    parts = [_NO_REUSE_TEXT] if code_reuse == "NO_CODE_REUSE" else []
    for repo in sorted(repos, key=lambda r: r["id"]):
        state = effective_state(repo)
        if state == "allow":
            continue
        owner, _, name = repo["id"].partition("/")
        spdx = repo.get("spdx") or "UNKNOWN"
        parts.append(render_clean_room_notice(
            owner, name, spdx, spdx, paper_id=paper["id"], state=LicenseState(state)).strip())
    return "\n\n".join(parts) if parts else _NO_REUSE_TEXT


# ---------------------------------------------------------------------------
# Repo file inspection and min experiment
# ---------------------------------------------------------------------------

_DEP_FILES = ("requirements.txt", "environment.yml", "environment.yaml", "setup.py", "pyproject.toml", "pipfile", "dockerfile", "conda.yaml")


def _paths(files: Mapping[str, str]) -> List[str]:
    return sorted(files)


def _find(files: Mapping[str, str], predicate: Callable[[str], bool]) -> Optional[str]:
    for path in _paths(files):
        if predicate(path.lower()):
            return path
    return None


def _repo_evidence(repos: Sequence[Mapping[str, Any]], repo_files: Mapping[str, Mapping[str, str]]) -> Dict[str, Optional[str]]:
    """Map PwC item name -> 'repo_id:path' evidence, or None."""
    found: Dict[str, Optional[str]] = {k: None for k in ("deps", "train", "eval", "models", "readme_results")}
    for repo in sorted(repos, key=lambda r: r["id"]):
        files = repo_files.get(repo["id"]) or {}
        rid = repo["id"]

        def ev(path: Optional[str]) -> Optional[str]:
            return "{}:{}".format(rid, path) if path else None

        base = lambda p: p.rsplit("/", 1)[-1]
        found["deps"] = found["deps"] or ev(_find(files, lambda p: base(p) in _DEP_FILES))
        found["train"] = found["train"] or ev(_find(files, lambda p: base(p).startswith("train") and p.endswith((".py", ".sh", ".ipynb"))))
        found["eval"] = found["eval"] or ev(_find(files, lambda p: re.match(r"(eval|test|benchmark)", base(p)) is not None and p.endswith((".py", ".sh", ".ipynb"))))
        readme = _find(files, lambda p: base(p).startswith("readme"))
        if readme:
            text = files[readme].lower()
            if re.search(r"pre-?trained|checkpoint|model weights", text):
                found["models"] = found["models"] or ev(readme)
            if re.search(r"^\s*\|[\s:\-|]+\|\s*$", files[readme], re.MULTILINE) and "```" in files[readme]:
                found["readme_results"] = found["readme_results"] or ev(readme)
    return found


def build_min_experiment(
    code_reuse: str,
    repos: Sequence[Mapping[str, Any]],
    repo_files: Mapping[str, Mapping[str, str]],
    targets: Sequence[Mapping[str, Any]],
    datasets: Sequence[str],
    gaps: List[str],
) -> Dict[str, Any]:
    if targets:
        t = targets[0]
        loc = t["locator"]
        goal = "Reproduce {} = {} reported on page {} ({}).".format(t["metric"], t["value"], loc["page"], loc["anchor"])
        expected = "{} = {} (as printed on page {}, {}).".format(t["metric"], t["value"], loc["page"], loc["anchor"])
    else:
        goal = "UNSPECIFIED"
        expected = "UNSPECIFIED"
        gaps.append("min_experiment.goal UNSPECIFIED: no eval target found")
        gaps.append("min_experiment.expected_output UNSPECIFIED: no eval target found")

    steps: List[str] = []
    if code_reuse == "NO_CODE_REUSE":
        steps.append("Implement the method from the paper text only; do not open or copy repository code.")
    elif code_reuse == "DEPENDENCY_OR_CLEAN_ROOM":
        for repo in sorted(repos, key=lambda r: r["id"]):
            steps.append("Use {} only as an installed dependency or study its behavior; do not copy its source.".format(repo["id"]))
    else:
        for repo in sorted(repos, key=lambda r: r["id"]):
            files = repo_files.get(repo["id"]) or {}
            steps.append("Clone {} and keep its license and notices.".format(repo["url"]))
            dep = _find(files, lambda p: p.rsplit("/", 1)[-1] in _DEP_FILES)
            if dep:
                steps.append("Install dependencies from {} in {}.".format(dep, repo["id"]))
            ev = _find(files, lambda p: re.match(r"(eval|test|benchmark)", p.rsplit("/", 1)[-1]) is not None and p.endswith((".py", ".sh")))
            if ev:
                steps.append("Run the evaluation entry point {} in {}.".format(ev, repo["id"]))
    if datasets:
        steps.append("Obtain the dataset(s) named in the paper: {}.".format(", ".join(datasets)))
    if targets:
        steps.append("Compare the measured result with the eval_targets.")
    if not steps:
        gaps.append("min_experiment.steps UNSPECIFIED: no repo files or datasets found")
    return {"goal": goal, "steps": steps, "expected_output": expected}


# ---------------------------------------------------------------------------
# Reproducibility checklist
# ---------------------------------------------------------------------------

_NEURIPS_ITEMS: Tuple[Tuple[str, str], ...] = (
    ("1 Claims", ""),
    ("2 Limitations", r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?Limitations?\b"),
    ("3 Theory, Assumptions and Proofs", r"^\s*(?:Proof|Theorem \d|Lemma \d|Proposition \d|Assumption \d)"),
    ("4 Experimental Result Reproducibility", r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?Reproducibility"),
    ("5 Open Access to Data and Code", r"github\.com/[\w.\-]+/[\w.\-]+"),
    ("6 Experimental Setting/ Details", r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?(?:Experimental (?:Setup|Setting|Settings|Details)|Implementation Details|Hyperparameters|Training Details)"),
    ("7 Experiment Statistical Significance", r"standard deviation|standard error|error bars|confidence interval"),
    ("8 Experiments Compute Resource", r"\b\d+(?:\.\d+)?\s?(?:GPU[- ])?hours\b|\b(?:A100|V100|H100)\b"),
    ("9 Code Of Ethics", r"Code of Ethics"),
    ("10 Broader Impacts", r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?Broader Impacts?"),
    ("11 Safeguards", r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?Safeguards"),
    ("12 Licenses", r"\blicen[sc]e[sd]?\b"),
    ("13 Assets", r"^\s*(?:\d+(?:\.\d+)*\.?\s+)?Assets"),
    ("14 Crowdsourcing and Research with Human Subjects", r"crowdsourc\w*|human subjects"),
    ("15 IRB Approvals", r"\bIRB\b|institutional review board"),
    ("16 Declaration of LLM usage", r"LLM usage|use of (?:large language models|LLMs)"),
)

_PINEAU_ITEMS: Tuple[Tuple[str, str], ...] = (
    ("models and algorithms", r"^\s*Algorithm \d"),
    ("theoretical claims", r"^\s*(?:Theorem|Lemma|Proposition) \d"),
    ("datasets", r"\bdatasets?\b"),
    ("shared code", ""),
    ("experimental results", r"^\s*Table \d+\s*[:.]"),
)

_PWC_ITEMS: Tuple[Tuple[str, str], ...] = (
    ("Specification of dependencies", "deps"),
    ("Training code", "train"),
    ("Evaluation code", "eval"),
    ("Pre-trained models", "models"),
    ("README file including table of results accompanied by precise commands to run/produce those results", "readme_results"),
)


def _find_locator(pages: Sequence[_Page], pattern: str) -> Optional[Dict[str, Any]]:
    regex = re.compile(pattern, re.MULTILINE | re.IGNORECASE)
    for page in _body_pages(pages):
        for idx, line in enumerate(page.lines):
            if regex.search(line):
                return {"page": page.number, "anchor": page.line_anchor[idx]}
        m = regex.search(page.joined)
        if m:
            return {"page": page.number, "anchor": page.anchor_at(m.start())}
    return None


def build_checklist(
    pages: Sequence[_Page],
    claims: Sequence[Mapping[str, Any]],
    repos: Sequence[Mapping[str, Any]],
    repo_files: Mapping[str, Mapping[str, str]],
) -> List[Dict[str, Any]]:
    """Status ``yes`` only with evidence (a locator, or a repo file path in the item text)."""
    items: List[Dict[str, Any]] = []
    evidence = _repo_evidence(repos, repo_files)

    for name, pattern in _NEURIPS_ITEMS:
        locator = None
        if name == "1 Claims":
            locator = dict(claims[0]["locator"]) if claims else None
        else:
            locator = _find_locator(pages, pattern)
        items.append({
            "source": NEURIPS_SOURCE,
            "item": "{}: {}".format(NEURIPS_CITE, name),
            "status": "yes" if locator else "unknown",
            "locator": locator,
        })

    any_shared = next((v for k, v in evidence.items() if v), None)
    for name, pattern in _PINEAU_ITEMS:
        locator = None
        text = "{}: {}".format(PINEAU_CITE, name)
        if name == "shared code":
            status = "yes" if any_shared else "unknown"
            if any_shared:
                text += " (evidence: {})".format(any_shared)
        else:
            locator = _find_locator(pages, pattern)
            status = "yes" if locator else "unknown"
        items.append({"source": PINEAU_SOURCE, "item": text, "status": status, "locator": locator})

    for name, key in _PWC_ITEMS:
        ev = evidence[key]
        text = "{}: {}".format(PWC_CITE, name)
        if ev:
            text += " (evidence: {})".format(ev)
        items.append({"source": PWC_SOURCE, "item": text, "status": "yes" if ev else "unknown", "locator": None})
    return items


# ---------------------------------------------------------------------------
# Copy guard
# ---------------------------------------------------------------------------

def _collapse(s: str) -> str:
    return re.sub(r"\s+", " ", s)


def _corpus(repo_files: Mapping[str, Mapping[str, str]]) -> List[str]:
    out: List[str] = []
    for rid in sorted(repo_files):
        for path in sorted(repo_files[rid]):
            text = repo_files[rid][path]
            out.append(text)
            out.append(_collapse(text))
    return out


def copies_repo_text(s: str, corpus: Sequence[str], window: int = COPY_WINDOW) -> bool:
    """True if any ``window``-char substring of ``s`` occurs in a repo file (raw or whitespace-collapsed)."""
    if len(s) < window:
        return False
    variants = {s, _collapse(s)}
    for v in variants:
        for i in range(0, len(v) - window + 1):
            chunk = v[i:i + window]
            for text in corpus:
                if chunk in text:
                    return True
    return False


def _sanitize(package: Dict[str, Any], corpus: Sequence[str], gaps: List[str]) -> None:
    """Remove fenced code and 40+ char repo copies from free-text fields (NO_CODE_REUSE / DEPENDENCY_OR_CLEAN_ROOM)."""
    def bad(s: str) -> bool:
        return "```" in s or copies_repo_text(s, corpus)

    kept_claims = [c for c in package["claims"] if not bad(c["text"])]
    dropped = len(package["claims"]) - len(kept_claims)
    package["claims"] = kept_claims
    if dropped:
        gaps.append("claims: {} sentence(s) dropped because they match repo text or contain fenced code".format(dropped))

    exp = package["min_experiment"]
    exp["steps"] = [s for s in exp["steps"] if not bad(s)]
    for key in ("goal", "expected_output"):
        if bad(exp[key]):
            exp[key] = "UNSPECIFIED"
            gaps.append("min_experiment.{} UNSPECIFIED: matched repo text".format(key))
    package["eval_targets"] = [t for t in package["eval_targets"] if not bad(t["metric"])]
    package["data"] = [d for d in package["data"] if not bad(d["name"])]
    package["repro_checklist"] = [i for i in package["repro_checklist"] if not bad(i["item"])]


# ---------------------------------------------------------------------------
# build_package
# ---------------------------------------------------------------------------

_VALIDATOR: Optional[Draft202012Validator] = None


def _validator() -> Draft202012Validator:
    global _VALIDATOR
    if _VALIDATOR is None:
        raw = SCHEMA_PATH.read_bytes()
        if sha256_hex(raw) != SCHEMA_SHA256:
            raise ValueError("handoff schema hash mismatch")
        _VALIDATOR = Draft202012Validator(json.loads(raw.decode("utf-8")))
    return _VALIDATOR


def validate_package(package: Mapping[str, Any]) -> List[str]:
    return [e.message for e in sorted(_validator().iter_errors(package), key=lambda e: list(e.path))]


def build_package(
    paper: Mapping[str, Any],
    repos: Sequence[Mapping[str, Any]],
    pdf_bytes: bytes,
    repo_files: Mapping[str, Mapping[str, str]],
) -> Dict[str, Any]:
    texts = extract_pages(pdf_bytes)
    pages = _build_pages(texts)
    repos = sorted(repos, key=lambda r: r["id"])
    gaps: List[str] = []

    claims = extract_claims(pages)
    targets = extract_eval_targets(pages, texts)
    code_reuse = decide_code_reuse(repos)
    datasets = extract_datasets(pages)
    compute = extract_compute(pages)

    if not claims:
        gaps.append("claims: none found in the PDF text")
    if not repos:
        gaps.append("provenance.licenses: no repo linked; code_reuse is NO_CODE_REUSE")
    for i, t in enumerate(targets):
        gaps.append("eval_targets[{}].tolerance UNSPECIFIED ({} {})".format(i, t["metric"], t["value"]))
    if not targets:
        gaps.append("eval_targets: none found")
    if compute["cpu_or_gpu"] == "UNSPECIFIED":
        gaps.append("compute.cpu_or_gpu UNSPECIFIED")
    if compute["vram"] is None:
        gaps.append("compute.vram UNSPECIFIED")
    if compute["est_time"] == "UNSPECIFIED":
        gaps.append("compute.est_time UNSPECIFIED")

    data = []
    for name in datasets:
        data.append({"name": name, "size": "UNSPECIFIED", "license": None, "access": "UNSPECIFIED"})
        gaps.append("data[{}].size UNSPECIFIED".format(name))
        gaps.append("data[{}].license UNSPECIFIED".format(name))
        gaps.append("data[{}].access UNSPECIFIED".format(name))
    if not data:
        gaps.append("data: no dataset named in the PDF text")

    min_experiment = build_min_experiment(code_reuse, repos, repo_files, targets, datasets, gaps)

    package: Dict[str, Any] = {
        "paper": {
            "id": paper["id"],
            "title": paper["title"],
            "version": paper["version"],
            "url": PDF_URL_TEMPLATE.format(id=paper["id"], version=paper["version"]),
            "pdf_sha256": sha256_hex(pdf_bytes),
        },
        "claims": claims,
        "min_experiment": min_experiment,
        "data": data,
        "compute": compute,
        "eval_targets": targets,
        "provenance": {
            "licenses": [{"spdx": r.get("spdx"), "source_url": r["url"]} for r in repos],
            "code_reuse": code_reuse,
            "clean_room_rules": clean_room_rules(repos, code_reuse, paper),
        },
        "repro_checklist": build_checklist(pages, claims, repos, repo_files),
        "gaps": gaps,
    }

    if code_reuse in ("NO_CODE_REUSE", "DEPENDENCY_OR_CLEAN_ROOM"):
        _sanitize(package, _corpus(repo_files), gaps)

    seen = set()
    package["gaps"] = [g for g in gaps if not (g in seen or seen.add(g))]
    package["package_sha256"] = package_hash(package)
    errors = validate_package(package)
    if errors:
        raise ValueError("package fails schema 751446a4: {}".format(errors[0]))
    return package


# ---------------------------------------------------------------------------
# Network and persistence
# ---------------------------------------------------------------------------

class _Pacer:
    def __init__(self, interval: float, clock: Callable[[], float], sleeper: Callable[[float], None]) -> None:
        self.interval = interval
        self.clock = clock
        self.sleeper = sleeper
        self.last: Optional[float] = None

    def wait(self) -> None:
        if self.last is not None:
            remaining = self.interval - (self.clock() - self.last)
            if remaining > 0:
                self.sleeper(remaining)
        self.last = self.clock()


_PDF_PACER = _Pacer(PDF_MIN_INTERVAL_SECONDS, time.monotonic, time.sleep)


def _http_get(url: str, headers: Optional[Mapping[str, str]] = None, timeout: float = 60.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_pdf(
    paper: Mapping[str, Any],
    http_get: Callable[[str], bytes] = _http_get,
    pacer: Optional[_Pacer] = None,
) -> bytes:
    """GET https://arxiv.org/pdf/<id>v<version>, at most 1 request per 3 s."""
    (pacer or _PDF_PACER).wait()
    return http_get(PDF_URL_TEMPLATE.format(id=paper["id"], version=paper["version"]))


_GH_PACER = _Pacer(1.0, time.monotonic, time.sleep)
_TEXT_SUFFIXES = (".py", ".sh", ".md", ".txt", ".toml", ".yml", ".yaml", ".cfg", ".ipynb", ".json")
_MAX_FILE_BYTES = 200_000
_MAX_FILES = 40


def fetch_repo_files(
    repo: Mapping[str, Any],
    http_get: Callable[..., bytes] = _http_get,
    token: Optional[str] = None,
) -> Dict[str, str]:
    """Fetch the tree paths of a repo's default branch and the text of key files (read only)."""
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "Bearer " + token

    def get(url: str) -> bytes:
        _GH_PACER.wait()
        try:
            return http_get(url, headers)
        except urllib.error.URLError:
            return b""

    tree_raw = get("https://api.github.com/repos/{}/git/trees/{}?recursive=1".format(repo["id"], repo["default_branch"]))
    if not tree_raw:
        return {}
    entries = [e for e in json.loads(tree_raw.decode("utf-8")).get("tree", []) if e.get("type") == "blob"]
    paths = sorted(e["path"] for e in entries)
    wanted = [p for p in paths if re.search(r"(^|/)(readme|requirements|environment|setup|pyproject|train|eval|test|benchmark)", p.lower())
              and p.lower().endswith(_TEXT_SUFFIXES) and "/" not in p.strip("/")][:_MAX_FILES]
    files: Dict[str, str] = {p: "" for p in paths[:2000]}
    for p in wanted:
        raw = get("https://raw.githubusercontent.com/{}/{}/{}".format(repo["id"], repo["default_branch"], p))
        if raw and len(raw) <= _MAX_FILE_BYTES:
            files[p] = raw.decode("utf-8", errors="replace")
    return files


def generate_package(
    store: Any,
    paper_id: str,
    pdf_fetcher: Callable[[Mapping[str, Any]], bytes] = fetch_pdf,
    files_fetcher: Callable[[Mapping[str, Any]], Dict[str, str]] = fetch_repo_files,
) -> Dict[str, Any]:
    """Build and store the package for ``paper_id``. Gated on flag ``handoff`` (default off)."""
    from impl.backend.store import enabled

    if not enabled("handoff"):
        raise HandoffDisabled("flag handoff is off")
    paper = store.get("paper", paper_id)
    if paper is None:
        raise KeyError(paper_id)
    repos = [r for r in (store.get("repo", rid) for rid in paper["repo_ids"]) if r is not None]
    pdf = pdf_fetcher(paper)
    repo_files = {r["id"]: files_fetcher(r) for r in repos}
    package = build_package(paper, repos, pdf, repo_files)
    store.put("handoff_package", package)
    return package
