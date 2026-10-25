"""D1 bar-5 runner: builds a HandoffPackage for each pick in D1_ACCEPTANCE.json.

Usage (from mvp/meta-ai-v0): python3 ../../audit/data/D1/run_acceptance.py <checkouts_dir> <pdf_cache_dir>

PDFs are fetched with impl.handoff.package.fetch_pdf (1 request per 3 s) into
<pdf_cache_dir> (not committed). Repo files come from the pinned checkouts in
<checkouts_dir>. Repo records are built from the acceptance file, not from the Store.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACCEPTANCE_SHA256 = "1f46803362569e0f2cf67b49c69fb2ae4da2630a28c90fa559f1bc68f05c39b7"
MAX_FILE_BYTES = 200_000
TEXT_SUFFIXES = {".py", ".md", ".txt", ".toml", ".yml", ".yaml", ".cfg", ".sh", ".json", ".tex", ".ipynb", ".ini", ".rst", ""}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_repo_files(root: Path) -> dict:
    files = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if ".git/" in rel + "/" or not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES or path.stat().st_size > MAX_FILE_BYTES:
            continue
        try:
            files[rel] = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
    return files


def main() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mvp" / "meta-ai-v0"))
    from impl.handoff import package as P
    from impl.license_gate import resolve_state

    checkouts = Path(sys.argv[1])
    pdf_dir = Path(sys.argv[2])
    pdf_dir.mkdir(parents=True, exist_ok=True)

    acc_path = HERE / "D1_ACCEPTANCE.json"
    assert sha256_file(acc_path) == ACCEPTANCE_SHA256, "D1_ACCEPTANCE.json hash mismatch"
    picks = json.loads(acc_path.read_text())["picks"]
    assert len(picks) == 3

    (HERE / "packages").mkdir(exist_ok=True)
    events = []
    pdf_index = []

    def log(**kw):
        events.append(kw)

    for pick in picks:
        m = re.match(r"^(\d{4}\.\d{4,5})v(\d+)$", pick["arxiv"])
        paper = {"id": m.group(1), "version": int(m.group(2)), "title": pick["title"]}
        owner, name = pick["repo"].rstrip("/").split("/")[-2:]
        repo_id = "{}/{}".format(owner, name)
        spdx = None if pick["license"] == "UNKNOWN" else pick["license"]
        state = resolve_state(spdx).value if spdx else "block"
        repo = {"id": repo_id, "url": pick["repo"], "spdx": spdx, "license_state": state,
                "stars": 0, "default_branch": pick["commit"], "languages": [], "fetched_at": "1970-01-01T00:00:00+00:00"}

        t0 = time.time()
        pdf = P.fetch_pdf(paper)
        pdf_path = pdf_dir / "{}v{}.pdf".format(paper["id"], paper["version"])
        pdf_path.write_bytes(pdf)
        pages = P.extract_pages(pdf)
        pdf_sha = hashlib.sha256(pdf).hexdigest()
        pdf_index.append({"arxiv": pick["arxiv"], "pdf_url": P.PDF_URL_TEMPLATE.format(id=paper["id"], version=paper["version"]),
                          "pdf_sha256": pdf_sha, "bytes": len(pdf), "pages": len(pages)})
        log(step="fetch_pdf", arxiv=pick["arxiv"], url=pdf_index[-1]["pdf_url"], sha256=pdf_sha, bytes=len(pdf), pages=len(pages))

        files = read_repo_files(checkouts / name)
        log(step="repo_files", repo=repo_id, commit=pick["commit"], files=len(files),
            license_listed=pick["license"], spdx=spdx, license_state=state)

        pkg = P.build_package(paper, [repo], pdf, {repo_id: files})
        out = HERE / "packages" / "{}v{}.json".format(paper["id"], paper["version"])
        out.write_bytes(P.canonical_json(pkg) + b"\n")

        errors = P.validate_package(pkg)
        checks = {"schema_errors": errors}
        bad = []
        for t in pkg["eval_targets"]:
            text = pages[t["locator"]["page"] - 1]
            if not P.value_on_page(t["value"], text):
                bad.append(t)
        checks["eval_targets"] = len(pkg["eval_targets"])
        checks["eval_targets_not_on_page"] = len(bad)
        checks["claims"] = len(pkg["claims"])
        checks["claims_bad_locator"] = sum(1 for c in pkg["claims"] if not 1 <= c["locator"]["page"] <= len(pages) or not c["locator"]["anchor"])
        checks["code_reuse"] = pkg["provenance"]["code_reuse"]
        corpus = P._corpus({repo_id: files})
        body = {k: v for k, v in pkg.items() if k != "paper"}
        copied = []

        def walk(o):
            if isinstance(o, str):
                yield o
            elif isinstance(o, dict):
                for v in o.values():
                    yield from walk(v)
            elif isinstance(o, list):
                for v in o:
                    yield from walk(v)

        for s in walk(body):
            if "```" in s or P.copies_repo_text(s, corpus):
                copied.append(s[:80])
        checks["strings_with_fence_or_40char_repo_copy"] = len(copied)
        checks["package_sha256_recomputed_ok"] = P.package_hash(pkg) == pkg["package_sha256"]
        checks["gaps"] = len(pkg["gaps"])
        log(step="build_package", arxiv=pick["arxiv"], package=str(out.relative_to(HERE.parents[2])),
            package_sha256=pkg["package_sha256"], seconds=round(time.time() - t0, 1), **checks)

    (HERE / "pdf_index.json").write_text(json.dumps(pdf_index, indent=2, sort_keys=True) + "\n")
    with (HERE / "run_log.jsonl").open("w") as fh:
        for e in events:
            fh.write(json.dumps(e, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
