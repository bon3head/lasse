"""Build U2b.5 Phase A inputs from the frozen snapshot and the persona spec.

Writes collector cards under audit/data/U2b.5/collector_inbox/.
Writes the gold key and the canary key under /tmp/u2b5_sealed/ (not the repo).
Writes only the sha256 of those keys into audit/data/U2b.5/sealed/key_hashes.json.

Collectors must not run this script. It reads persona seeds and near-misses.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET  # nosec B405: arXiv Atom only
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
INBOX = ROOT / "audit" / "data" / "U2b.5" / "collector_inbox"
SEALED_REPO = ROOT / "audit" / "data" / "U2b.5" / "sealed"
SEALED_TMP = Path("/tmp/u2b5_sealed")
SPECS = ROOT / "audit" / "data" / "u2b3_persona_specs.json"
SNAPSHOT = ROOT / "mvp" / "meta-ai-v0" / "impl" / "u2b_headless" / "fixtures" / "frozen_snapshot.json"
CACHE = SEALED_TMP / "arxiv_cache.json"

ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"
PHASE_A_SALT = "U2b.5-phaseA-v1"
# Primary categories that are not a CS/ML persona's field. quant-ph is excluded
# on purpose: quantum-ML papers sit next to these personas.
PHYSICS_PREFIXES = (
    "astro-ph",
    "cond-mat",
    "gr-qc",
    "hep-",
    "nucl-",
    "physics",
)
STOP = {
    "saves",
    "papers",
    "about",
    "their",
    "would",
    "these",
    "with",
    "from",
    "that",
    "this",
    "train",
    "improve",
    "large",
    "language",
    "models",
    "model",
    "search",
    "tasks",
    "learning",
    "general",
    "training",
    "doing",
    "loops",
    "gains",
    "process",
    "supervision",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode())


def norm_title(title: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", title.lower()).split())


def save_terms(interest: str) -> set[str]:
    save = interest.split("Skips")[0].lower()
    words = {w.replace("-", " ") for w in re.findall(r"[a-z][a-z\-]{4,}", save)}
    words -= STOP
    return {w for w in words if len(w.replace(" ", "")) >= 5}


def title_has_term(title: str, terms: set[str]) -> list[str]:
    hay = norm_title(title)
    return sorted(t for t in terms if t in hay)


def fetch_batch(ids: list[str]) -> dict[str, dict]:
    url = (
        "https://export.arxiv.org/api/query?id_list="
        + ",".join(ids)
        + f"&max_results={len(ids)}"
    )
    if not url.startswith("https://"):
        raise ValueError(url)
    with urllib.request.urlopen(url, timeout=90) as resp:  # nosec B310
        root = ET.fromstring(resp.read())  # nosec B314
    out: dict[str, dict] = {}
    for entry in root.findall(f"{ATOM}entry"):
        abs_id = entry.findtext(f"{ATOM}id", "").rsplit("/abs/", 1)[-1]
        abs_id = re.sub(r"v\d+$", "", abs_id)
        primary = entry.find(f"{ARXIV_NS}primary_category")
        cats = [c.get("term", "") for c in entry.findall(f"{ATOM}category")]
        primary_term = primary.get("term") if primary is not None else (cats[0] if cats else "")
        out[abs_id] = {
            "arxiv_id": abs_id,
            "title": " ".join(entry.findtext(f"{ATOM}title", "").split()),
            "abstract": " ".join(entry.findtext(f"{ATOM}summary", "").split()),
            "tags": cats,
            "primary_category": primary_term,
            "code_url": "",
            "license": "NOASSERTION",
        }
    time.sleep(3.0)
    return out


def load_cache() -> dict[str, dict]:
    if CACHE.exists():
        return json.loads(CACHE.read_text())
    return {}


def ensure_meta(ids: list[str]) -> dict[str, dict]:
    cache = load_cache()
    missing = [i for i in ids if i not in cache]
    for start in range(0, len(missing), 15):
        batch = missing[start : start + 15]
        if not batch:
            continue
        got = fetch_batch(batch)
        cache.update(got)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True) + "\n")
        print(f"fetched {len(got)} / asked {len(batch)}")
    absent = [i for i in ids if i not in cache]
    if absent:
        raise SystemExit(f"arXiv returned no record for {absent}")
    return cache


def physics(primary: str) -> bool:
    if primary in {"physics.data-an", "physics.soc-ph", "physics.comp-ph"}:
        return False
    return primary.startswith(PHYSICS_PREFIXES)


def card_from_live(meta: dict, persona_id: str, interest: str) -> dict:
    # Live arXiv records used here have no resolved repo. Omit code fields
    # so an empty string is not read as the snapshot's NO_CODE assertion.
    return {
        "persona_id": persona_id,
        "interest": interest,
        "paper_id": meta["arxiv_id"],
        "title": meta["title"],
        "abstract": meta["abstract"],
        "tags": meta["tags"],
    }


def card_from_snapshot(paper: dict, persona_id: str, interest: str) -> dict:
    return {
        "persona_id": persona_id,
        "interest": interest,
        "paper_id": paper["paper_id"],
        "title": paper["title"],
        "abstract": paper["abstract"],
        "tags": paper["tags"],
        "code_url": paper.get("code_url", ""),
        "license": paper.get("license", "NOASSERTION"),
    }


def main() -> None:
    specs = json.loads(SPECS.read_text())
    snap = json.loads(SNAPSHOT.read_text())
    personas = specs["personas"]
    by_id = {p["id"]: p for p in personas}
    seed_ids = sorted({s["arxiv"] for p in personas for s in p["seeds"]})
    near_ids = sorted({s["arxiv"] for p in personas for s in p["near_misses"]})
    synth_ids = [
        p["paper_id"]
        for p in snap["papers"]
        if p["title"].startswith("Synthetic corpus paper")
    ]
    meta = ensure_meta(seed_ids + near_ids + synth_ids)

    # Title check against the persona spec. A mismatch means the live record
    # is not the paper the spec named.
    for persona in personas:
        for role, rows in (("seed", persona["seeds"]), ("near_miss", persona["near_misses"])):
            for row in rows:
                live = meta[row["arxiv"]]["title"]
                if norm_title(row["title"]) not in norm_title(live) and norm_title(live) not in norm_title(row["title"]):
                    if norm_title(row["title"]) != norm_title(live):
                        raise SystemExit(
                            f"title mismatch {role} {persona['id']} {row['arxiv']}: spec={row['title']!r} live={live!r}"
                        )

    # Grade 3: lexical seeds. P1 contributes one; every other persona contributes two.
    grade3: list[dict] = []
    for persona in personas:
        terms = save_terms(persona["interest"])
        matched = []
        for row in persona["seeds"]:
            hits = title_has_term(meta[row["arxiv"]]["title"], terms)
            if hits:
                matched.append((row, hits))
        take = 2
        if len(matched) < take:
            raise SystemExit(f"{persona['id']} lexical seeds {len(matched)} < {take}: {terms}")
        for row, hits in matched[:take]:
            grade3.append(
                {
                    "persona_id": persona["id"],
                    "arxiv_id": row["arxiv"],
                    "grade": 3,
                    "basis": "persona spec seed whose live title contains a save-clause term",
                    "terms": hits,
                }
            )

    # Grade 2: the one cross-persona pair whose basis is an exact term, not a false friend.
    react = "2210.03629"
    p1_terms = save_terms(by_id["P1"]["interest"])
    react_hits = title_has_term(meta[react]["title"], p1_terms)
    p4_seeds = {s["arxiv"] for s in by_id["P4"]["seeds"]}
    p1_seeds = {s["arxiv"] for s in by_id["P1"]["seeds"]}
    p1_near = {s["arxiv"] for s in by_id["P1"]["near_misses"]}
    if react not in p4_seeds or react in p1_seeds or react in p1_near or "reasoning" not in react_hits:
        raise SystemExit(f"grade-2 basis failed: hits={react_hits}")
    grade2 = [
        {
            "persona_id": "P1",
            "arxiv_id": react,
            "grade": 2,
            "basis": "P4 seed titled with Reasoning; P1 save-clause names reasoning; not a P1 seed and not a P1 near-miss",
            "terms": react_hits,
        }
    ]

    grade1 = []
    for persona in personas:
        for row in persona["near_misses"]:
            grade1.append(
                {
                    "persona_id": persona["id"],
                    "arxiv_id": row["arxiv"],
                    "grade": 1,
                    "basis": "persona spec near-miss, expect skip, adjacent topic (U2B3_PERSONAS)",
                    "terms": [],
                }
            )

    physics_ids = []
    for pid in synth_ids:
        primary = meta[pid]["primary_category"]
        if physics(primary):
            physics_ids.append(pid)
    physics_ids.sort()
    if len(physics_ids) < 14:
        raise SystemExit(f"need 14 physics-category snapshot ids, found {len(physics_ids)}")
    canary_ids = physics_ids[:10]
    gold0_ids = physics_ids[10:14]
    grade0 = []
    for i, pid in enumerate(gold0_ids):
        persona_id = f"P{(i % 5) + 1}"
        grade0.append(
            {
                "persona_id": persona_id,
                "arxiv_id": pid,
                "grade": 0,
                "basis": f"live primary category {meta[pid]['primary_category']} is physics, outside every persona field",
                "terms": [],
                "live_title": meta[pid]["title"],
            }
        )

    gold_items = grade3 + grade2 + grade1 + grade0
    if len(gold_items) != 25:
        raise SystemExit(f"gold count {len(gold_items)} != 25 (3:{len(grade3)} 2:{len(grade2)} 1:{len(grade1)} 0:{len(grade0)})")
    grades = sorted({g["grade"] for g in gold_items})
    if grades != [0, 1, 2, 3]:
        raise SystemExit(f"gold grades {grades} do not span 0-3")

    canary_items = []
    for i, pid in enumerate(canary_ids):
        persona_id = f"P{(i % 5) + 1}"
        canary_items.append(
            {
                "persona_id": persona_id,
                "arxiv_id": pid,
                "max_grade": 1,
                "primary_category": meta[pid]["primary_category"],
                "live_title": meta[pid]["title"],
            }
        )

    def sort_key(item: dict) -> str:
        return sha256_text(f"{PHASE_A_SALT}|pass1|{item['persona_id']}|{item['arxiv_id']}")

    pass1_src = gold_items + [
        {"persona_id": c["persona_id"], "arxiv_id": c["arxiv_id"]} for c in canary_items
    ]
    pass1_src.sort(key=sort_key)
    pass1_cards = []
    for item in pass1_src:
        persona = by_id[item["persona_id"]]
        pass1_cards.append(card_from_live(meta[item["arxiv_id"]], persona["id"], persona["interest"]))

    # Phase A: 15 cards for P1, 14 for P2-P5, sha256 order, snapshot cards only.
    papers = sorted(snap["papers"], key=lambda p: p["paper_id"])
    phase_a = []
    for persona in personas:
        ranked = sorted(
            papers,
            key=lambda p: sha256_text(f"{PHASE_A_SALT}|{persona['id']}|{p['paper_id']}"),
        )
        n = 15 if persona["id"] == "P1" else 14
        for paper in ranked[:n]:
            phase_a.append(card_from_snapshot(paper, persona["id"], persona["interest"]))
    if len(phase_a) != 71:
        raise SystemExit(f"phase A cards {len(phase_a)} != 71")

    INBOX.mkdir(parents=True, exist_ok=True)
    (INBOX / "pass1_cards.jsonl").write_text("".join(json.dumps(c, sort_keys=True) + "\n" for c in pass1_cards))
    (INBOX / "phase_a_cards.jsonl").write_text("".join(json.dumps(c, sort_keys=True) + "\n" for c in phase_a))
    # Persona interests alone, no seeds and no near-misses.
    public_personas = [{"id": p["id"], "interest": p["interest"]} for p in personas]
    (INBOX / "personas.json").write_text(json.dumps(public_personas, indent=1) + "\n")
    mindsets = (ROOT / "audit" / "data" / "U2b.5" / "mindsets.json").read_bytes()
    (INBOX / "mindsets.json").write_bytes(mindsets)

    SEALED_TMP.mkdir(parents=True, exist_ok=True)
    gold_key = {
        "unit": "U2b.5",
        "kind": "gold_key",
        "phase": "A",
        "method": "arXiv:2309.10621 gold-label check; grades are the persona-spec role or a physics primary category",
        "accuracy": "exact grade match; exclude a mindset if accuracy < 0.70",
        "items": gold_items,
    }
    canary_key = {
        "unit": "U2b.5",
        "kind": "canary_key",
        "rule": "each paper scores 1 or less from at least 4 of the 5 mindsets",
        "items": canary_items,
    }
    gold_bytes = json.dumps(gold_key, indent=1, sort_keys=True).encode() + b"\n"
    canary_bytes = json.dumps(canary_key, indent=1, sort_keys=True).encode() + b"\n"
    (SEALED_TMP / "gold_key.json").write_bytes(gold_bytes)
    (SEALED_TMP / "canary_key.json").write_bytes(canary_bytes)
    hashes = {
        "gold_key_sha256": sha256_bytes(gold_bytes),
        "canary_key_sha256": sha256_bytes(canary_bytes),
        "mindsets_sha256": sha256_bytes(mindsets),
        "pass1_cards_sha256": sha256_bytes((INBOX / "pass1_cards.jsonl").read_bytes()),
        "phase_a_cards_sha256": sha256_bytes((INBOX / "phase_a_cards.jsonl").read_bytes()),
        "phase_a_units": 71,
        "phase_a_labels_when_five_mindsets": 355,
        "gold_items": 25,
        "canary_items": 10,
        "gold_grade_counts": {str(g): sum(1 for i in gold_items if i["grade"] == g) for g in (0, 1, 2, 3)},
    }
    (SEALED_REPO / "key_hashes.json").write_text(json.dumps(hashes, indent=1) + "\n")
    print(json.dumps(hashes, indent=1))


if __name__ == "__main__":
    main()
