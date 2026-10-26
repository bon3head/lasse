"""D3 handoff routes: build a package, render a prompt, and serve the two downloads.

POST /api/v2/handoff/package {paper_id}                              builds and stores (cached by paper id and version)
POST /api/v2/handoff/render {package_sha256, agent, repo_path|null}  returns the D2 RenderedPrompt
GET  /api/v2/handoff/download/<package_sha256>.json                  the package's hash body (no package_sha256)
GET  /api/v2/handoff/download/<package_sha256>.md?agent=&repo_path=  the rendered prompt bytes

Every route answers 403 while flag ``handoff`` is off and then calls nothing in ``impl.handoff``.
Packages are read and written through Store's public API only. No meta rows are written: the package
cache is a scan of ``store.list("handoff_package")``. The network lives in D1's default fetchers;
``PDF_FETCHER`` and ``FILES_FETCHER`` are the seam that tests and offline runs replace.
"""

from __future__ import annotations

import hashlib
import os
import re
from typing import Any, Callable, Dict, Mapping, Optional, Tuple

from impl.backend.store import Store, enabled, canonical_json

FLAG = "handoff"
PDF_FETCHER: Optional[Callable[[Mapping[str, Any]], bytes]] = None
FILES_FETCHER: Optional[Callable[[Mapping[str, Any]], Dict[str, str]]] = None

Response = Tuple[int, Any]

_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _error(status: int, message: str) -> Response:
    return status, {"error": message}


def _off() -> Response:
    return _error(403, "flag handoff is off")


def _repo_path(value: Any) -> Tuple[Optional[str], Optional[Response]]:
    """Validated repo_path: None for null or an empty string, else an existing local directory."""
    if value is None or value == "":
        return None, None
    if not isinstance(value, str):
        return None, _error(400, "repo_path must be a string or null")
    if not os.path.exists(value):
        return None, _error(400, "repo_path does not exist: {}".format(value))
    if not os.path.isdir(value):
        return None, _error(400, "repo_path is not a directory: {}".format(value))
    return value, None


def _agent(value: Any) -> Tuple[Optional[str], Optional[Response]]:
    from impl.handoff.render import AGENTS

    if not isinstance(value, str) or value not in AGENTS:
        return None, _error(400, "agent must be one of {}".format(", ".join(AGENTS)))
    return value, None


def _cached(store: Store, paper: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
    hit = None
    for package in store.list("handoff_package"):
        info = package["paper"]
        if info["id"] == paper["id"] and info["version"] == paper["version"]:
            hit = package
    return hit


def post_package(req: Dict[str, Any]) -> Response:
    if not enabled(FLAG):
        return _off()
    body = req["body"]
    paper_id = body.get("paper_id") if isinstance(body, dict) else None
    if not isinstance(paper_id, str) or not paper_id:
        return _error(400, "paper_id must be a non-empty string")
    store: Store = req["store"]
    paper = store.get("paper", paper_id)
    if paper is None:
        return _error(404, "unknown paper: {}".format(paper_id))
    cached = _cached(store, paper)
    if cached is not None:
        return 200, cached
    from impl.handoff import package as D1

    try:
        built = D1.generate_package(
            store,
            paper_id,
            pdf_fetcher=PDF_FETCHER or D1.fetch_pdf,
            files_fetcher=FILES_FETCHER or D1.fetch_repo_files,
        )
    except KeyError:
        return _error(404, "unknown paper: {}".format(paper_id))
    except Exception as exc:  # a fetcher or build failure is reported, never cached
        return _error(500, "could not build the package: {}".format(exc))
    return 200, built


def post_render(req: Dict[str, Any]) -> Response:
    if not enabled(FLAG):
        return _off()
    body = req["body"]
    if not isinstance(body, dict):
        return _error(400, "body must be a JSON object")
    sha = body.get("package_sha256")
    if not isinstance(sha, str) or not sha:
        return _error(400, "package_sha256 must be a non-empty string")
    agent, bad = _agent(body.get("agent"))
    if bad:
        return bad
    path, bad = _repo_path(body.get("repo_path"))
    if bad:
        return bad
    return _render(req["store"], sha, agent, path)


def _render(store: Store, sha: str, agent: Optional[str], path: Optional[str]) -> Response:
    package = store.get("handoff_package", sha)
    if package is None:
        return _error(404, "unknown package: {}".format(sha))
    from impl.handoff.render import render

    try:
        return 200, render(package, agent or "generic", path)
    except (FileNotFoundError, NotADirectoryError, PermissionError) as exc:
        return _error(400, "repo_path cannot be read: {}: {}".format(path, exc))
    except Exception as exc:
        return _error(500, "could not render the prompt: {}".format(exc))


def get_download_json(req: Dict[str, Any]) -> Response:
    if not enabled(FLAG):
        return _off()
    sha = req["match"].group("sha")
    package = store_package(req["store"], sha)
    if package is None:
        return _error(404, "unknown package: {}".format(sha))
    body = canonical_json({k: v for k, v in package.items() if k != "package_sha256"})
    if hashlib.sha256(body).hexdigest() != package["package_sha256"]:
        return _error(500, "stored package does not match its package_sha256")
    return 200, body


def store_package(store: Store, sha: str) -> Optional[Dict[str, Any]]:
    return store.get("handoff_package", sha) if _HEX64.match(sha) else None


def get_download_md(req: Dict[str, Any]) -> Response:
    if not enabled(FLAG):
        return _off()
    sha = req["match"].group("sha")
    query = req["query"]
    agent, bad = _agent(query.get("agent"))
    if bad:
        return bad
    path, bad = _repo_path(query.get("repo_path"))
    if bad:
        return bad
    if store_package(req["store"], sha) is None:
        return _error(404, "unknown package: {}".format(sha))
    status, payload = _render(req["store"], sha, agent, path)
    if status != 200:
        return status, payload
    return 200, payload["text"].encode("utf-8")


ROUTES = (
    ("POST", r"^/api/v2/handoff/package$", post_package),
    ("POST", r"^/api/v2/handoff/render$", post_render),
    ("GET", r"^/api/v2/handoff/download/(?P<sha>[^/.]+)\.json$", get_download_json),
    ("GET", r"^/api/v2/handoff/download/(?P<sha>[^/.]+)\.md$", get_download_md),
)
