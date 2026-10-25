"""A2b: link stored papers to GitHub repos and fill metadata from OpenAlex and Semantic Scholar.

Behind flag ``ingest_v2`` (default off). Papers with Code is not live (V0), so repo candidates come
from HF Papers ``githubRepo`` and from ``github.com/<owner>/<name>`` links in the arXiv abstract or
comment. Each candidate costs one ``GET /repos/{owner}/{repo}``; the payload goes through
``license_gate.resolve_license`` and the result is stored as a Repo.

Limits (V0): GitHub REST core 5,000/h authenticated, 60/h unauthenticated (VERIFIED, enforced by
``GithubRateLimits``). OpenAlex, HF Papers and Semantic Scholar caps are ASSUMPTIONs and are written
into the run log's ``assumptions[]``.

Run: ``python -m impl.poller.links --db PATH --github-max-requests N --openalex-max-requests N
--s2-max-requests N --hf-max-requests N``
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from impl.backend.store import Store, ValidationError, canonical_json, enabled
from impl.license_gate import LicenseResult, allowed_code_actions, resolve_license
from impl.poller.enrichment import BATCH_SIZE, RequestRefused, SemanticScholarClient
from impl.poller.openalex import (
    OPENALEX_ASSUMPTIONS,
    OPENALEX_MAX_REQUESTS,
    OPENALEX_MIN_INTERVAL_S,
    BudgetedFetcher,
    Fetch,
    OpenAlexClient,
    RequestBudget,
    authors_if_empty,
    https_fetch,
)
from impl.poller.poller import Https
from impl.poller.rate_limits import (
    GITHUB_AUTH_CORE_PER_HOUR,
    GITHUB_UNAUTH_CORE_PER_HOUR,
    GithubRateLimits,
    RateLimiter,
)

GITHUB_API_URL = "https://api.github.com"
HF_PAPER_URL = "https://huggingface.co/api/papers/"
HF_MAX_REQUESTS = 100
HF_MIN_INTERVAL_S = 3.0
S2_MAX_REQUESTS = 100
S2_MIN_INTERVAL_S = 1.0

SOURCES = ("hf", "github", "openalex", "s2")

_COUNT_NOTE = (
    "papers_new counts papers this source changed in this run; papers_dup counts papers it "
    "considered that needed no change (already linked or enriched, or no record at the source)"
)

_REPO_ID = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_GITHUB_LINK = re.compile(
    r"(?<![\w.-])(?:https?://)?(?:www\.)?github\.com/"
    r"([A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)/([A-Za-z0-9_.-]+)",
    re.IGNORECASE,
)
_RESERVED_OWNERS = frozenset({
    "about", "apps", "collections", "enterprise", "events", "explore", "features", "issues",
    "login", "marketplace", "notifications", "orgs", "organizations", "pricing", "pulls",
    "search", "security", "settings", "site", "sponsors", "topics", "trending", "users",
})


class FlagOff(RuntimeError):
    """Flag ``ingest_v2`` is off, so the run refuses to start."""


def github_run_cap_default(authenticated: bool) -> int:
    """Half the hourly core quota: leaves room for the redirect hop a renamed repo costs."""
    return (GITHUB_AUTH_CORE_PER_HOUR if authenticated else GITHUB_UNAUTH_CORE_PER_HOUR) // 2


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ingest_sha256(paper: Mapping[str, Any]) -> str:
    body = {k: v for k, v in paper.items() if k not in ("ingest_sha256", "embedding_ref")}
    return sha256_hex(canonical_json(body))


def lasse_home() -> Path:
    return Path(os.environ.get("LASSE_HOME", "~/.lasse")).expanduser()


def normalize_repo_ref(value: Optional[str]) -> Optional[str]:
    """``owner/name`` from a GitHub URL or an ``owner/name`` string; None if neither."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    found = extract_github_candidates(text)
    if found:
        return found[0]
    if _REPO_ID.match(text) and not text.endswith("/"):
        owner, name = text.split("/", 1)
        name = _clean_name(name)
        if name:
            return "{}/{}".format(owner, name)
    return None


def _clean_name(name: str) -> str:
    name = name.rstrip(".")
    if name.lower().endswith(".git"):
        name = name[:-4]
    return "" if name in ("", ".", "..") else name


def extract_github_candidates(text: Optional[str]) -> List[str]:
    """Distinct ``owner/name`` repos linked in free text, in order of appearance."""
    out: List[str] = []
    seen = set()
    for owner, name in _GITHUB_LINK.findall(text or ""):
        name = _clean_name(name)
        if not name or owner.lower() in _RESERVED_OWNERS:
            continue
        repo = "{}/{}".format(owner, name)
        if repo.lower() not in seen:
            seen.add(repo.lower())
            out.append(repo)
    return out


# --- GitHub ----------------------------------------------------------------------------------

def build_repo(payload: Mapping[str, Any], fetched_at: str) -> Tuple[Dict[str, Any], LicenseResult]:
    """The Repo record and its gate decision for a ``GET /repos/{owner}/{repo}`` payload.

    ``spdx`` is GitHub's ``license.spdx_id`` as returned (None when there is no license object);
    ``license_state`` comes from ``resolve_license``. ``languages`` holds only the primary language
    because that endpoint reports nothing more.
    """
    result = resolve_license(dict(payload))
    lic = payload.get("license")
    spdx = lic.get("spdx_id") if isinstance(lic, dict) else None
    stars = payload.get("stargazers_count")
    language = payload.get("language")
    record = {
        "id": payload.get("full_name"),
        "url": payload.get("html_url"),
        "spdx": spdx if isinstance(spdx, str) else None,
        "license_state": result.state.value,
        "stars": stars if isinstance(stars, int) and not isinstance(stars, bool) and stars >= 0 else 0,
        "default_branch": payload.get("default_branch"),
        "languages": [language] if isinstance(language, str) and language else [],
        "fetched_at": fetched_at,
    }
    return record, result


@dataclass
class Resolution:
    status: str  # ok | not_found | rate_limited | budget | error
    candidate: str
    repo: Optional[Dict[str, Any]] = None
    renamed: bool = False
    code_actions: List[str] = field(default_factory=list)


class GithubResolver:
    """One ``GET /repos/{owner}/{repo}`` per candidate.

    GitHub answers a renamed repo with a 301 that ``Https.open`` follows; the payload's
    ``full_name`` is then the new owner/name and is the id stored. The hop is not counted against
    the per-run cap but is charged to the core rate limiter.
    """

    def __init__(self, fetch: Callable[[str, Optional[Mapping[str, str]]], bytes],
                 token: Optional[str], limits: GithubRateLimits,
                 now: Callable[[], datetime] = now_utc) -> None:
        self.fetch = fetch
        self.token = token
        self.limits = limits
        self.now = now
        self.rate_limited = False

    def resolve(self, candidate: str) -> Resolution:
        if self.rate_limited:
            return Resolution("rate_limited", candidate)
        path = "/repos/" + candidate
        headers = {"Accept": "application/vnd.github+json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        try:
            raw = self.fetch(GITHUB_API_URL + path, headers)
        except RequestRefused:
            return Resolution("budget", candidate)
        except urllib.error.HTTPError as exc:
            if exc.code in (404, 410):
                return Resolution("not_found", candidate)
            if exc.code in (403, 429):
                self.rate_limited = True
                return Resolution("rate_limited", candidate)
            return Resolution("error", candidate)
        except (OSError, ValueError):
            return Resolution("error", candidate)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except ValueError:
            return Resolution("error", candidate)
        if not isinstance(payload, dict) or not isinstance(payload.get("full_name"), str):
            return Resolution("error", candidate)
        record, result = build_repo(payload, iso(self.now()))
        if not _REPO_ID.match(record["id"]) or not isinstance(record["url"], str) \
                or not isinstance(record["default_branch"], str) or not record["default_branch"]:
            return Resolution("error", candidate)
        renamed = record["id"].lower() != candidate.lower()
        if renamed:
            self.limits.for_path(path).wait()
        return Resolution("ok", candidate, record, renamed, allowed_code_actions(result))


# --- HF Papers -------------------------------------------------------------------------------

class HfPaperLinks:
    """``githubRepo`` for one arXiv id from HF Papers."""

    def __init__(self, fetch: Callable[[str, Optional[Mapping[str, str]]], bytes]) -> None:
        self.fetch = fetch

    def github_repo(self, arxiv_id: str) -> Optional[str]:
        url = HF_PAPER_URL + urllib.parse.quote(arxiv_id, safe="/")
        try:
            raw = self.fetch(url, {"Accept": "application/json"})
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            raise
        doc = json.loads(raw.decode("utf-8"))
        return normalize_repo_ref(doc.get("githubRepo")) if isinstance(doc, dict) else None


# --- run log ---------------------------------------------------------------------------------

@dataclass
class SourceRun:
    source: str
    budget: RequestBudget
    min_interval_s: float
    assumptions: List[str]
    started_at: str = ""
    finished_at: str = ""
    papers_new: int = 0
    papers_dup: int = 0
    errors: int = 0
    notes: List[str] = field(default_factory=list)

    def line(self, run_id: str) -> Dict[str, Any]:
        return {
            "run_id": run_id,
            "source": self.source,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "requests": self.budget.used,
            "request_cap": self.budget.cap,
            "min_interval_s": self.min_interval_s,
            "stopped_by_budget": self.budget.stopped_by_budget,
            "papers_new": self.papers_new,
            "papers_dup": self.papers_dup,
            "assumptions": list(self.assumptions),
        }


def append_run_log(lines: Iterable[Mapping[str, Any]], path: Optional[Path] = None) -> Path:
    target = path or (lasse_home() / "ingest_runs.jsonl")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        for line in lines:
            handle.write(json.dumps(line, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")
    return target


# --- orchestration ---------------------------------------------------------------------------

def merge_repo_ids(existing: Sequence[str], links: Sequence[Tuple[str, str]]) -> List[str]:
    """``existing`` plus each linked canonical id; a renamed or re-cased candidate is replaced."""
    repo_ids = list(existing)
    for cand, canonical in links:
        drop = {cand.lower(), canonical.lower()}
        repo_ids = [r for r in repo_ids if r.lower() not in drop or r == canonical]
        if canonical not in repo_ids:
            repo_ids.append(canonical)
    return repo_ids


def _meta_json(value: Any) -> str:
    return canonical_json(value).decode("utf-8")


def _lower_index(ids: Iterable[str]) -> Dict[str, str]:
    return {i.lower(): i for i in ids}


def run_a2b(
    store: Store,
    *,
    github_cap: Optional[int] = None,
    openalex_cap: int = OPENALEX_MAX_REQUESTS,
    s2_cap: int = S2_MAX_REQUESTS,
    hf_cap: int = HF_MAX_REQUESTS,
    token: Optional[str] = None,
    github_fetch: Fetch = https_fetch,
    openalex_fetch: Fetch = https_fetch,
    hf_fetch: Fetch = https_fetch,
    s2_post: Optional[Callable[[str, bytes], bytes]] = None,
    paper_ids: Optional[Sequence[str]] = None,
    comments: Optional[Mapping[str, str]] = None,
    refresh_repos: bool = False,
    run_id: Optional[str] = None,
    log_path: Optional[Path] = None,
    clock: Callable[[], float] = time.monotonic,
    sleeper: Callable[[float], None] = time.sleep,
    now: Callable[[], datetime] = now_utc,
) -> Dict[str, Any]:
    if not enabled("ingest_v2"):
        raise FlagOff("flag ingest_v2 is off; set LASSE_FLAGS=ingest_v2 to run A2b")

    run_id = run_id or uuid.uuid4().hex
    authenticated = bool(token)
    limits = GithubRateLimits(authenticated, clock=clock, sleeper=sleeper)
    quota = GITHUB_AUTH_CORE_PER_HOUR if authenticated else GITHUB_UNAUTH_CORE_PER_HOUR
    if github_cap is None:
        github_cap = github_run_cap_default(authenticated)
    github_cap = min(github_cap, quota // 2)
    openalex_cap = min(openalex_cap, OPENALEX_MAX_REQUESTS)
    hf_cap = min(hf_cap, HF_MAX_REQUESTS)
    s2_cap = min(s2_cap, S2_MAX_REQUESTS)

    hf_limiter = RateLimiter(60.0 / HF_MIN_INTERVAL_S, clock=clock, sleeper=sleeper)
    openalex_limiter = RateLimiter(60.0 / OPENALEX_MIN_INTERVAL_S, clock=clock, sleeper=sleeper)
    s2_limiter = RateLimiter(60.0 / S2_MIN_INTERVAL_S, clock=clock, sleeper=sleeper)

    runs = {
        "hf": SourceRun("hf", RequestBudget(hf_cap), HF_MIN_INTERVAL_S, [
            "HF Papers limits are UNVERIFIED (V0): ASSUMPTION cap of 1 request per 3 s and at most "
            "100 requests per run",
            "per-paper lookup GET https://huggingface.co/api/papers/{id} (field githubRepo) was "
            "observed live, not V0-verified; asked only for papers with no sources.hf",
            _COUNT_NOTE,
        ]),
        "github": SourceRun("github", RequestBudget(github_cap), 3600.0 / quota, [
            "GitHub REST core 5,000/h authenticated and 60/h unauthenticated are VERIFIED (V0) and "
            "enforced by GithubRateLimits.core ({})".format("authenticated" if authenticated else "unauthenticated"),
            "per-run cap {} is at most half the hourly quota (ASSUMPTION): a renamed repo's 301 hop is "
            "followed inside Https.open, charged to the core limiter and not counted in requests".format(github_cap),
            "languages holds only GET /repos `language`; /languages is not called (ASSUMPTION)",
            "quota used by other processes or earlier runs is not visible to this limiter",
            _COUNT_NOTE,
        ]),
        "openalex": SourceRun("openalex", RequestBudget(openalex_cap), OPENALEX_MIN_INTERVAL_S,
                              list(OPENALEX_ASSUMPTIONS) + [_COUNT_NOTE]),
        "s2": SourceRun("s2", RequestBudget(s2_cap), S2_MIN_INTERVAL_S, [
            "Semantic Scholar keyless limits are UNVERIFIED (V0): ASSUMPTION cap of 1 request per 1 s "
            "and at most 100 requests per run (up to 500 ids per request)",
            _COUNT_NOTE,
        ]),
    }

    if paper_ids is None:
        papers = store.list("paper")
    else:
        papers = [p for p in (store.get("paper", pid) for pid in paper_ids) if p is not None]
    by_id = {p["id"]: p for p in papers}
    ordered_ids = [p["id"] for p in papers]

    candidates: Dict[str, List[str]] = {pid: [] for pid in ordered_ids}
    summary: Dict[str, Any] = {
        "run_id": run_id, "papers": len(papers), "repos_stored": 0, "papers_updated": 0,
        "invalid": [], "errors": {s: 0 for s in SOURCES}, "notes": [],
    }

    # HF Papers: githubRepo for papers A2a did not already merge HF data into.
    run = runs["hf"]
    run.started_at = iso(now())
    hf = HfPaperLinks(BudgetedFetcher(hf_fetch, run.budget, wait=lambda _u: hf_limiter.wait()))
    for pid in ordered_ids:
        if by_id[pid]["sources"].get("hf") is not None:
            run.papers_dup += 1
            continue
        try:
            repo = hf.github_repo(pid)
        except RequestRefused:
            break
        except (OSError, ValueError):
            run.errors += 1
            continue
        if repo and repo.lower() not in {r.lower() for r in by_id[pid]["repo_ids"]}:
            candidates[pid].append(repo)
            run.papers_new += 1
        else:
            run.papers_dup += 1
    run.finished_at = iso(now())

    # Abstract and comment text.
    for pid in ordered_ids:
        text = "\n".join([by_id[pid].get("abstract") or "", (comments or {}).get(pid, "")])
        candidates[pid].extend(extract_github_candidates(text))

    # GitHub: one GET per unseen candidate.
    run = runs["github"]
    run.started_at = iso(now())
    resolver = GithubResolver(
        BudgetedFetcher(github_fetch, run.budget,
                        wait=lambda url: limits.for_path(urllib.parse.urlsplit(url).path).wait()),
        token, limits, now)
    known = _lower_index(r["id"] for r in store.list("repo"))
    repos_to_put: Dict[str, Dict[str, Any]] = {}
    resolved: Dict[str, Optional[str]] = {}
    renames: Dict[str, str] = {}
    paper_links: Dict[str, List[Tuple[str, str]]] = {pid: [] for pid in ordered_ids}
    stop_github = False
    for pid in ordered_ids:
        seen_for_paper = set()
        stored_ids = _lower_index(by_id[pid]["repo_ids"])
        for cand in list(dict.fromkeys(stored_ids.values())) + candidates[pid]:
            key = cand.lower()
            if key in seen_for_paper:
                continue
            seen_for_paper.add(key)
            alias = store.get_meta(pid, "repo_alias:" + key)
            if alias is not None:
                target = json.loads(alias).get("repo_id")
                if isinstance(target, str):
                    paper_links[pid].append((cand, target))
                    continue
            if key in resolved:
                canonical = resolved[key]
            elif key in known and not refresh_repos:
                canonical = known[key]
                resolved[key] = canonical
            elif stop_github:
                continue
            else:
                outcome = resolver.resolve(cand)
                if outcome.status == "ok":
                    record = outcome.repo
                    canonical = record["id"]
                    repos_to_put[canonical] = record
                    known[canonical.lower()] = canonical
                    resolved[canonical.lower()] = canonical
                    resolved[key] = canonical
                    if outcome.renamed:
                        renames[key] = canonical
                else:
                    if outcome.status in ("budget", "rate_limited"):
                        stop_github = True
                        if outcome.status == "rate_limited":
                            run.notes.append("GitHub refused the request (403/429); stopped")
                    elif outcome.status == "error":
                        run.errors += 1
                    else:
                        resolved[key] = None
                    continue
            if canonical is None:
                continue
            paper_links[pid].append((cand, canonical))
        if merge_repo_ids(by_id[pid]["repo_ids"], paper_links[pid]) != by_id[pid]["repo_ids"]:
            run.papers_new += 1
        else:
            run.papers_dup += 1
    run.finished_at = iso(now())

    # OpenAlex: authors (only when empty), source entry, citation count.
    run = runs["openalex"]
    run.started_at = iso(now())
    oa = OpenAlexClient(BudgetedFetcher(openalex_fetch, run.budget, wait=lambda _u: openalex_limiter.wait()),
                        mailto=os.environ.get("OPENALEX_MAILTO") or None)
    oa_updates: Dict[str, Any] = {}
    for pid in ordered_ids:
        if by_id[pid]["sources"].get("openalex") is not None:
            run.papers_dup += 1
            continue
        try:
            work = oa.work(pid)
        except RequestRefused:
            break
        except (OSError, ValueError):
            run.errors += 1
            continue
        if work is None:
            run.papers_dup += 1
        else:
            oa_updates[pid] = work
            run.papers_new += 1
    run.finished_at = iso(now())

    # Semantic Scholar: source entry and citation count, one batch request per 500 ids.
    run = runs["s2"]
    run.started_at = iso(now())
    real_post = s2_post or (lambda url, payload: Https.open(
        url, data=payload, headers={"Content-Type": "application/json"}))

    def budgeted_post(url: str, payload: bytes) -> bytes:
        run.budget.acquire()
        s2_limiter.wait()
        return real_post(url, payload)

    s2_client = SemanticScholarClient(post=budgeted_post, sleeper=sleeper)
    s2_ids = []
    for pid in ordered_ids:
        if by_id[pid]["sources"].get("s2") is not None:
            run.papers_dup += 1
        else:
            s2_ids.append(pid)
    s2_updates: Dict[str, Any] = {}
    for start in range(0, len(s2_ids), BATCH_SIZE):
        chunk = s2_ids[start:start + BATCH_SIZE]
        try:
            found = s2_client.enrich(chunk)
        except RequestRefused:
            break
        except (RuntimeError, ValueError):
            run.errors += 1
            break
        s2_updates.update(found)
        run.papers_new += len(found)
        run.papers_dup += len(chunk) - len(found)
    run.finished_at = iso(now())

    # Apply: Repos first, then one Paper update each, then store meta.
    for repo_id, record in repos_to_put.items():
        try:
            store.put("repo", record)
            summary["repos_stored"] += 1
        except ValidationError as exc:
            summary["invalid"].append({"kind": "repo", "id": repo_id, "error": str(exc)})
            for links in paper_links.values():
                links[:] = [(c, r) for c, r in links if r != repo_id]

    fetched_at = iso(now())
    for pid in ordered_ids:
        original = by_id[pid]
        paper = json.loads(json.dumps(original))
        paper["repo_ids"] = merge_repo_ids(paper["repo_ids"], paper_links[pid])
        meta: Dict[str, str] = {}
        work = oa_updates.get(pid)
        if work is not None:
            paper["sources"]["openalex"] = {"url": work.work_url, "fetched_at": fetched_at}
            paper["authors"] = authors_if_empty(paper["authors"], work.authors)
            if work.cited_by_count is not None:
                meta["openalex.cited_by_count"] = _meta_json(work.cited_by_count)
        enr = s2_updates.get(pid)
        if enr is not None:
            s2_url = enr.s2_url or "https://api.semanticscholar.org/graph/v1/paper/arXiv:" + pid
            paper["sources"]["s2"] = {"url": s2_url, "fetched_at": fetched_at}
            meta["s2.citation_count"] = _meta_json(enr.citation_count)
        for cand, canonical in paper_links[pid]:
            if cand.lower() in renames and renames[cand.lower()] == canonical:
                meta["repo_alias:" + cand.lower()] = _meta_json({"repo_id": canonical})
        if paper != original:
            paper["ingest_sha256"] = ingest_sha256(paper)
            try:
                store.put("paper", paper)
                summary["papers_updated"] += 1
            except ValidationError as exc:
                summary["invalid"].append({"kind": "paper", "id": pid, "error": str(exc)})
                continue
        for key, value in meta.items():
            store.set_meta(pid, key, value)

    lines = [runs[s].line(run_id) for s in SOURCES]
    summary["log_path"] = str(append_run_log(lines, log_path))
    summary["run_log"] = lines
    for name, source_run in runs.items():
        summary["errors"][name] = source_run.errors
        summary["notes"].extend("{}: {}".format(name, n) for n in source_run.notes)
    return summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m impl.poller.links", description=__doc__.split("\n\n")[0])
    parser.add_argument("--db", required=True, help="path to the A1 store")
    parser.add_argument("--github-max-requests", type=int, default=None)
    parser.add_argument("--openalex-max-requests", type=int, default=OPENALEX_MAX_REQUESTS)
    parser.add_argument("--s2-max-requests", type=int, default=S2_MAX_REQUESTS)
    parser.add_argument("--hf-max-requests", type=int, default=HF_MAX_REQUESTS)
    parser.add_argument("--paper-id", action="append", default=None, help="limit the run to these papers")
    args = parser.parse_args(argv)
    if not enabled("ingest_v2"):
        print("flag ingest_v2 is off; set LASSE_FLAGS=ingest_v2 to run A2b", file=sys.stderr)
        return 2
    store = Store(args.db)
    summary = run_a2b(
        store,
        github_cap=args.github_max_requests,
        openalex_cap=args.openalex_max_requests,
        s2_cap=args.s2_max_requests,
        hf_cap=args.hf_max_requests,
        token=os.environ.get("GITHUB_TOKEN") or None,
        paper_ids=args.paper_id,
    )
    print(json.dumps(summary, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
