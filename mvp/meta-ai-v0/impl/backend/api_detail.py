"""C4 paper detail route: GET /api/v2/papers/<id> (behind the ui_v2 flag, default off)."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple
from urllib.parse import unquote

from impl.backend.store import enabled
from impl.license_gate import (
    LicenseState,
    get_license_chip,
    render_clean_room_notice,
    resolve_license,
    resolve_state,
    summarize_for_card,
)

FLAG = "ui_v2"

BADGES = {
    LicenseState.ALLOW: "ALLOWED",
    LicenseState.FLAG: "RESTRICTED",
    LicenseState.BLOCK: "UNKNOWN",
}

SOURCE_ORDER = ("arxiv", "hf", "openalex", "s2")

_NOT_FOUND: Tuple[int, Dict[str, str]] = (404, {"error": "not found"})


def _repo_card(repo: Dict[str, Any], paper: Dict[str, Any]) -> Dict[str, Any]:
    spdx = repo.get("spdx")
    state = resolve_state(spdx)
    payload = {
        "full_name": repo["id"],
        "license": {"spdx_id": spdx, "name": spdx} if spdx else None,
    }
    summary = summarize_for_card(resolve_license(payload))
    if summary["state"] != state.value:
        raise RuntimeError("license gate disagrees with resolve_state for {!r}".format(spdx))
    chip = get_license_chip(state)
    notice = None
    if state == LicenseState.FLAG:
        owner, _, name = repo["id"].partition("/")
        notice = render_clean_room_notice(
            owner=owner,
            repo=name,
            license_name=spdx,
            spdx_id=spdx,
            paper_id=paper["id"],
            paper_title=paper["title"],
            state=state,
        )
    return {
        "repo": repo,
        "state": state.value,
        "badge": BADGES[state],
        "chip": {"label": chip.label, "tone": chip.tone, "icon": chip.icon, "tooltip": chip.tooltip},
        "code_actions": list(summary["code_actions"]),
        "clean_room_notice": notice,
    }


def _provenance(paper: Dict[str, Any]) -> List[Dict[str, str]]:
    sources = paper.get("sources") or {}
    out: List[Dict[str, str]] = []
    for name in SOURCE_ORDER:
        entry = sources.get(name)
        if entry is not None:
            out.append({"source": name, "url": entry["url"], "fetched_at": entry["fetched_at"]})
    return out


def get_paper_detail(req: Dict[str, Any]) -> Tuple[int, Any]:
    if not enabled(FLAG):
        return 404, {"error": "ui_v2 is off"}
    paper_id = unquote(req["match"].group("paper_id"))
    store = req["store"]
    paper = store.get("paper", paper_id)
    if paper is None:
        return _NOT_FOUND
    repos: List[Dict[str, Any]] = []
    for repo_id in paper["repo_ids"]:
        repo = store.get("repo", repo_id)
        if repo is not None:
            repos.append(_repo_card(repo, paper))
    return 200, {"paper": paper, "repos": repos, "provenance": _provenance(paper)}


ROUTES = (("GET", r"^/api/v2/papers/(?!search$)(?P<paper_id>[^?]+)$", get_paper_detail),)
