"""U2b.5 redo prep. Fetches live arXiv abstracts and writes collector packets.

Does not label and does not assign collector grades. OpenAlex title search
only supplies candidate ids. Card title and abstract text come from the
live arXiv abs page. The gold key is a role map from the persona spec plus
physics primary categories. It is written under sealed/ and is not copied
into any packet.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import subprocess  # nosec B404: curl argv is fixed except the URL
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CACHE_PATH = Path("/tmp/u2b5_redo_cache.json")
REDO = ROOT / "audit" / "data" / "U2b.5" / "redo"
SPECS = ROOT / "audit" / "data" / "u2b3_persona_specs.json"
MINDSETS = ROOT / "audit" / "data" / "U2b.5" / "mindsets.json"
PLAN = ROOT / "audit" / "phase1" / "PLAN.md"
THIS_FILE = Path(__file__).resolve()

ABS = "https://arxiv.org/abs/"
OPENALEX = "https://api.openalex.org/works"
ARXIV_SOURCE = "S4306400194"
UA = "lasse-u2b5-prep/1.0"
LABEL_FLOOR = 355
N_COLLECTORS = 5
ABS_PAUSE_S = 3.2

# Cards per persona. 14 x 5 personas = 70 cards x 5 collectors = 350, under the floor.
# 15 is the equal minimum (375 labels). P3 and P5 get three more on-topic cards.
CARDS_PER_PERSONA = {"P1": 15, "P2": 15, "P3": 18, "P4": 15, "P5": 18}

PHYSICS_PREFIXES = (
    "astro-ph",
    "cond-mat",
    "gr-qc",
    "hep-",
    "nucl-",
    "physics",
)
PHYSICS_EXCLUDE = {"physics.data-an", "physics.soc-ph", "physics.comp-ph"}

# 10 canary papers, 2 per persona, id order. Re-fetched this run; dropped if the
# live primary category is not physics.
CANARY_IDS = [
    "2401.10000",
    "2401.10001",
    "2401.10013",
    "2401.10024",
    "2401.10025",
    "2401.10026",
    "2401.10031",
    "2401.10035",
    "2401.10046",
    "2401.10048",
]

# Grade-2 gold item. Basis checked against the live title and the persona spec.
GRADE2 = {
    "persona_id": "P1",
    "arxiv_id": "2210.03629",
    "need_term": "reasoning",
    "basis": "P4 seed whose live title contains reasoning; P1 save-clause names reasoning; not a P1 seed and not a P1 near-miss",
}

# Title phrases a fill must contain on the live arXiv title.
# Short false friends (learning, search, tasks, model) are not in these lists.
TITLE_TERMS = {
    "P1": ["chain of thought", "reasoning", "verifier", "process supervision"],
    "P2": ["flashattention", "speculative decoding", "paged attention", "pagedattention", "state space", "memory efficient", "mamba"],
    "P3": ["retrieval", "recommender", "recommendation", "dense passage", "late interaction", "collaborative filtering", "learning to rank"],
    "P4": ["swe-bench", "swe bench", "language agent", "toolformer", "tool use", "agent computer", "software engineering agent"],
    "P5": ["vision transformer", "contrastive", "masked autoencoder", "self-supervised", "self supervised", "visual representation", "multimodal", "image text"],
}

# OpenAlex title.search strings. They discover ids only. No commas: a comma
# would split the OpenAlex filter.
QUERIES = {
    "P1": ["chain-of-thought", "chain of thought", "process supervision", "reasoning verifier"],
    "P2": ["FlashAttention", "speculative decoding", "PagedAttention", "Mamba", "state space", "memory-efficient attention"],
    "P3": ["dense passage retrieval", "late interaction", "collaborative filtering", "learning to rank", "sequential recommendation", "neural collaborative filtering"],
    "P4": ["SWE-bench", "SWE-agent", "language agents", "Toolformer", "tool use", "software engineering agent", "agent-computer"],
    "P5": ["vision transformer", "masked autoencoder", "contrastive visual", "self-supervised vision", "visual representation", "image-text"],
}

# Extra live-title needles so a fill is in the persona's lane, not merely a
# shared word. P1-P4 terms are already lane-specific.
LANE_NEEDLE = {
    "P5": ["vision", "visual", "image", "multimodal"],
}

STOP = {
    "saves", "papers", "about", "their", "would", "these", "with", "from", "that",
    "this", "train", "improve", "large", "language", "models", "model", "search",
    "tasks", "learning", "general", "training", "doing", "loops", "gains",
    "process", "supervision",
}

ID_RE = re.compile(r"(?:arxiv\.|arxiv\.org/(?:abs|pdf)/)(\d{4}\.\d{4,5})", re.I)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def norm(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def save_terms(interest: str) -> set[str]:
    save = interest.split("Skips")[0].lower()
    words = {w.replace("-", " ") for w in re.findall(r"[a-z][a-z\-]{4,}", save)}
    words -= STOP
    return {w for w in words if len(w.replace(" ", "")) >= 5}


def title_hits(title: str, terms: set[str] | list[str]) -> list[str]:
    hay = norm(title)
    return sorted(t for t in terms if norm(t) in hay)


def physics(primary: str) -> bool:
    if not primary or primary in PHYSICS_EXCLUDE:
        return False
    return primary.startswith(PHYSICS_PREFIXES)


def load_cache() -> dict[str, dict]:
    if CACHE_PATH.exists():
        return json.loads(CACHE_PATH.read_text())
    return {}


def save_cache(store: dict[str, dict]) -> None:
    CACHE_PATH.write_text(json.dumps(store, ensure_ascii=False))


def curl(url: str) -> tuple[int, bytes]:
    proc = subprocess.run(  # nosec B603
        ["curl", "-sS", "-A", UA, "--max-time", "40", "-w", "\n%{http_code}", url],
        capture_output=True,
    )
    raw = proc.stdout
    if proc.returncode != 0 and not raw:
        err = proc.stderr.decode("utf-8", "replace")[:240]
        raise SystemExit(f"curl failed {url} {err}")
    head, _, code_b = raw.rpartition(b"\n")
    code_s = code_b.decode().strip()
    if not code_s.isdigit():
        raise SystemExit(f"no http code for {url}: {raw[:120]!r}")
    return int(code_s), head


def parse_abs(page: str, requested_id: str) -> dict:
    def meta(name: str) -> str:
        match = re.search(rf'<meta name="{name}" content="([^"]*)"', page)
        if not match:
            return ""
        return " ".join(html.unescape(match.group(1)).split())

    title = meta("citation_title")
    abstract = meta("citation_abstract")
    cited = meta("citation_arxiv_id")
    abs_id = re.sub(r"v\d+$", "", cited) if cited else requested_id
    cell_m = re.search(r'<td class="tablecell subjects">(.*?)</td>', page, re.S)
    cats: list[str] = []
    primary = ""
    if cell_m:
        cell = cell_m.group(1)
        prim_m = re.search(r'<span class="primary-subject">(.*?)</span>', cell, re.S)
        if prim_m:
            prim_codes = re.findall(r"\(([A-Za-z0-9.\-]+)\)", prim_m.group(1))
            if prim_codes:
                primary = prim_codes[-1]
        seen: set[str] = set()
        for code in re.findall(r"\(([A-Za-z0-9.\-]+)\)", cell):
            if code not in seen:
                seen.add(code)
                cats.append(code)
    if not title or not abstract:
        raise SystemExit(f"abs page missing title or abstract for {requested_id}")
    if abs_id != requested_id:
        raise SystemExit(f"abs id {abs_id} != requested {requested_id}")
    return {
        "arxiv_id": abs_id,
        "title": title,
        "abstract": abstract,
        "tags": cats,
        "primary_category": primary,
        "fetch_url": ABS + abs_id,
    }


def fetch_abs(arxiv_id: str, store: dict[str, dict], *, required: bool) -> None:
    if arxiv_id in store and store[arxiv_id].get("title") and store[arxiv_id].get("abstract"):
        return
    url = ABS + arxiv_id
    if not url.startswith("https://arxiv.org/abs/"):
        raise SystemExit(url)
    last = ""
    for attempt in range(2):
        code, body = curl(url)
        if code == 200 and b"citation_title" in body:
            store[arxiv_id] = parse_abs(body.decode("utf-8", "replace"), arxiv_id)
            save_cache(store)
            print(f"abs {arxiv_id} {store[arxiv_id]['primary_category']} {store[arxiv_id]['title'][:80]}", flush=True)
            time.sleep(ABS_PAUSE_S)
            return
        last = f"HTTP {code}"
        if code == 404:
            break
        wait = 120 if code == 429 else 15
        print(f"abs retry {arxiv_id} {last} waiting {wait}s", flush=True)
        time.sleep(wait)
    if required:
        raise SystemExit(f"required abs failed {arxiv_id}: {last}")
    print(f"abs skip {arxiv_id}: {last}", flush=True)


def ids_from_work(item: dict) -> list[str]:
    found: list[str] = []
    blobs = [((item.get("ids") or {}).get("doi") or "")]
    for loc in item.get("locations") or []:
        if not isinstance(loc, dict):
            continue
        blobs.append(loc.get("landing_page_url") or "")
        blobs.append(loc.get("pdf_url") or "")
    seen: set[str] = set()
    for blob in blobs:
        for match in ID_RE.finditer(blob):
            arxiv_id = match.group(1)
            if arxiv_id not in seen:
                seen.add(arxiv_id)
                found.append(arxiv_id)
    return found


def openalex_ids(query: str, page: int) -> list[tuple[str, str]]:
    filt = f"title.search:{query},primary_location.source.id:{ARXIV_SOURCE}"
    url = OPENALEX + "?" + urllib.parse.urlencode(
        {
            "filter": filt,
            "select": "display_name,ids,locations",
            "sort": "cited_by_count:desc",
            "per-page": "25",
            "page": str(page),
        }
    )
    code, body = curl(url)
    if code == 429:
        print("openalex 429, waiting 30s", flush=True)
        time.sleep(30)
        code, body = curl(url)
    if code != 200:
        raise SystemExit(f"OpenAlex HTTP {code} for {query!r}")
    payload = json.loads(body.decode("utf-8"))
    rows: list[tuple[str, str]] = []
    seen: set[str] = set()
    for item in payload.get("results", []):
        name = item.get("display_name") or ""
        for arxiv_id in ids_from_work(item):
            if arxiv_id in seen:
                continue
            seen.add(arxiv_id)
            rows.append((arxiv_id, name))
    print(f"openalex {query!r} page {page} -> {len(rows)}", flush=True)
    time.sleep(0.4)
    return rows


def card_public(persona_id: str, interest: str, meta: dict) -> dict:
    if not meta["title"] or not meta["abstract"]:
        raise SystemExit(f"empty live text for {meta['arxiv_id']}")
    return {
        "persona_id": persona_id,
        "interest": interest,
        "paper_id": meta["arxiv_id"],
        "title": meta["title"],
        "abstract": meta["abstract"],
        "tags": meta["tags"],
    }


def dump(path: Path, obj: dict) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()
    path.write_bytes(data)
    return data


def main() -> None:
    specs = json.loads(SPECS.read_text())
    mindsets_doc = json.loads(MINDSETS.read_text())
    by_mind = {m["id"]: m for m in mindsets_doc["mindsets"]}
    personas = specs["personas"]
    by_p = {p["id"]: p for p in personas}
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    store: dict[str, dict] = load_cache()
    print(f"cache {len(store)}", flush=True)

    seed_ids = [s["arxiv"] for p in personas for s in p["seeds"]]
    near_ids = [s["arxiv"] for p in personas for s in p["near_misses"]]
    required = sorted(set(seed_ids + near_ids + CANARY_IDS + [GRADE2["arxiv_id"]]))
    for arxiv_id in required:
        fetch_abs(arxiv_id, store, required=True)

    for persona in personas:
        for role, rows in (("seed", persona["seeds"]), ("near_miss", persona["near_misses"])):
            for row in rows:
                live = store[row["arxiv"]]["title"]
                if norm(row["title"]) != norm(live):
                    raise SystemExit(f"title mismatch {persona['id']} {role} {row['arxiv']}: spec={row['title']!r} live={live!r}")

    for pid in CANARY_IDS:
        primary = store[pid]["primary_category"]
        if not physics(primary):
            raise SystemExit(f"canary {pid} primary {primary} is not physics")

    react = store[GRADE2["arxiv_id"]]
    p4_seeds = {s["arxiv"] for s in by_p["P4"]["seeds"]}
    p1_seeds = {s["arxiv"] for s in by_p["P1"]["seeds"]}
    p1_near = {s["arxiv"] for s in by_p["P1"]["near_misses"]}
    if GRADE2["arxiv_id"] not in p4_seeds or GRADE2["arxiv_id"] in p1_seeds or GRADE2["arxiv_id"] in p1_near:
        raise SystemExit("grade-2 set membership failed")
    if GRADE2["need_term"] not in title_hits(react["title"], TITLE_TERMS["P1"]):
        raise SystemExit(f"grade-2 title term missing: {react['title']}")

    reserved = set(seed_ids + near_ids + CANARY_IDS + [GRADE2["arxiv_id"]])
    catalog_rows: list[dict] = []
    gold_items: list[dict] = []
    canary_pairs = [(f"P{(i // 2) + 1}", CANARY_IDS[i]) for i in range(10)]

    for persona in personas:
        pid = persona["id"]
        interest = persona["interest"]
        n_cards = CARDS_PER_PERSONA[pid]
        on_topic_target = n_cards - 2 - 2
        rows: list[dict] = []

        for seed in persona["seeds"]:
            rows.append({"bucket": "on_topic", "source": "persona_spec_seed", "meta": store[seed["arxiv"]]})

        if pid == "P1":
            rows.append({"bucket": "on_topic", "source": "grade2_cross_persona_seed", "meta": store[GRADE2["arxiv_id"]]})

        need = on_topic_target - len(rows)
        if need < 0:
            raise SystemExit(f"{pid} on-topic already {len(rows)} > target {on_topic_target}")
        added = 0
        seen = {r["meta"]["arxiv_id"] for r in rows}
        tried = 0
        for query in QUERIES[pid]:
            if added >= need:
                break
            for page in (1, 2):
                if added >= need:
                    break
                hits = openalex_ids(query, page)
                if not hits:
                    break
                for arxiv_id, display_name in hits:
                    if added >= need or tried >= 60:
                        break
                    if arxiv_id in seen or arxiv_id in reserved:
                        continue
                    if not title_hits(display_name, TITLE_TERMS[pid]):
                        continue
                    needles = LANE_NEEDLE.get(pid)
                    if needles and not title_hits(display_name, needles):
                        continue
                    tried += 1
                    fetch_abs(arxiv_id, store, required=False)
                    meta = store.get(arxiv_id)
                    if not meta:
                        continue
                    live_hits = title_hits(meta["title"], TITLE_TERMS[pid])
                    if not live_hits:
                        continue
                    if needles and not title_hits(meta["title"], needles):
                        continue
                    if physics(meta["primary_category"]):
                        continue
                    rows.append({
                        "bucket": "on_topic",
                        "source": "openalex_id_live_abs_title_term",
                        "meta": meta,
                        "terms": live_hits,
                    })
                    seen.add(arxiv_id)
                    reserved.add(arxiv_id)
                    added += 1
                    print(f"fill {pid} {added}/{need} {arxiv_id} {meta['title'][:80]}", flush=True)
        if added != need:
            raise SystemExit(f"{pid} search fill {added} != {need} after {tried} abs fetches")

        for near in persona["near_misses"]:
            rows.append({"bucket": "near_miss", "source": "persona_spec_near_miss", "meta": store[near["arxiv"]]})

        for persona_id, arxiv_id in canary_pairs:
            if persona_id == pid:
                rows.append({"bucket": "canary", "source": "physics_primary_category", "meta": store[arxiv_id]})

        if len(rows) != n_cards:
            raise SystemExit(f"{pid} cards {len(rows)} != {n_cards}")

        lexical = []
        terms = save_terms(interest)
        for seed in persona["seeds"]:
            hits = title_hits(store[seed["arxiv"]]["title"], terms)
            if hits:
                lexical.append((seed["arxiv"], hits))
        if len(lexical) < 2:
            raise SystemExit(f"{pid} lexical seeds {lexical}")
        for arxiv_id, hits in lexical[:2]:
            gold_items.append(
                {
                    "persona_id": pid,
                    "arxiv_id": arxiv_id,
                    "grade": 3,
                    "basis": "persona spec seed whose live title contains a save-clause term",
                    "terms": hits,
                }
            )

        for near in persona["near_misses"]:
            gold_items.append(
                {
                    "persona_id": pid,
                    "arxiv_id": near["arxiv"],
                    "grade": 1,
                    "basis": "persona spec near-miss, expect skip, adjacent topic",
                    "terms": [],
                }
            )

        for row in rows:
            meta = row["meta"]
            catalog_rows.append(
                {
                    "persona_id": pid,
                    "interest": interest,
                    "paper_id": meta["arxiv_id"],
                    "title": meta["title"],
                    "abstract": meta["abstract"],
                    "tags": meta["tags"],
                    "primary_category": meta["primary_category"],
                    "bucket": row["bucket"],
                    "source": row["source"],
                    "title_terms": row.get("terms", []),
                    "fetched_at": fetched_at,
                    "fetch_url": meta.get("fetch_url") or (ABS + meta["arxiv_id"]),
                }
            )

    if GRADE2["persona_id"] != "P1":
        raise SystemExit("grade2 persona")
    gold_items.append(
        {
            "persona_id": "P1",
            "arxiv_id": GRADE2["arxiv_id"],
            "grade": 2,
            "basis": GRADE2["basis"],
            "terms": title_hits(react["title"], TITLE_TERMS["P1"]),
        }
    )
    for persona_id, arxiv_id in canary_pairs[:4]:
        gold_items.append(
            {
                "persona_id": persona_id,
                "arxiv_id": arxiv_id,
                "grade": 0,
                "basis": f"live primary category {store[arxiv_id]['primary_category']} is physics, outside every persona field",
                "terms": [],
            }
        )

    if len(gold_items) != 25:
        raise SystemExit(f"gold {len(gold_items)} != 25")
    if sorted({g["grade"] for g in gold_items}) != [0, 1, 2, 3]:
        raise SystemExit("gold grades do not span 0-3")

    catalog_keys = {(r["persona_id"], r["paper_id"]) for r in catalog_rows}
    for item in gold_items:
        if (item["persona_id"], item["arxiv_id"]) not in catalog_keys:
            raise SystemExit(f"gold item not in catalog {item}")
    canary_items = []
    for persona_id, arxiv_id in canary_pairs:
        if (persona_id, arxiv_id) not in catalog_keys:
            raise SystemExit(f"canary not in catalog {persona_id} {arxiv_id}")
        canary_items.append(
            {
                "persona_id": persona_id,
                "arxiv_id": arxiv_id,
                "max_grade": 1,
                "primary_category": store[arxiv_id]["primary_category"],
                "live_title": store[arxiv_id]["title"],
            }
        )

    n_cards = len(catalog_rows)
    labels_if_all = n_cards * N_COLLECTORS
    if labels_if_all < LABEL_FLOOR:
        raise SystemExit(f"labels {labels_if_all} < floor {LABEL_FLOOR}")

    per_persona = {}
    on_topic_counts = {}
    for pid, n in CARDS_PER_PERSONA.items():
        mine = [r for r in catalog_rows if r["persona_id"] == pid]
        if len(mine) != n:
            raise SystemExit(f"{pid} catalog {len(mine)} != {n}")
        per_persona[pid] = len(mine)
        on_topic_counts[pid] = sum(1 for r in mine if r["bucket"] == "on_topic")

    shape = {
        "grain": "One card is one (persona, paper) pair. One Phase A label is one collector's grade of one card.",
        "card_fields": ["persona_id", "interest", "paper_id", "title", "abstract", "tags"],
        "text_source": "Live https://arxiv.org/abs citation_title and citation_abstract. OpenAlex title search supplied candidate ids only. Nothing invented.",
        "collectors": 5,
        "cards": n_cards,
        "cards_per_persona": per_persona,
        "on_topic_per_persona": on_topic_counts,
        "near_miss_per_persona": 2,
        "canary_papers": 10,
        "gold_items": 25,
        "label_floor_plan_151": LABEL_FLOOR,
        "labels_if_each_collector_grades_every_card": labels_if_all,
        "gold_and_canary": "Subsets of the cards. Labeled first. Not an extra set on top of the floor.",
        "hold_out": None,
        "alpha": None,
    }

    catalog = {
        "unit": "U2b.5",
        "kind": "redo_card_catalog",
        "phase": "A-prep",
        "fetched_at": fetched_at,
        "shape": shape,
        "cards": catalog_rows,
    }
    gold_key = {
        "unit": "U2b.5",
        "kind": "gold_key",
        "phase": "A-prep",
        "method": "arXiv:2309.10621 gold-label check. Grades are persona-spec role, one cross-persona seed, or a physics primary category. Not collector grades.",
        "accuracy": "exact grade match; exclude a collector if accuracy < 0.70",
        "items": gold_items,
    }
    canary_key = {
        "unit": "U2b.5",
        "kind": "canary_key",
        "rule": "each paper scores 1 or less from at least 4 of the 5 collectors",
        "items": canary_items,
    }

    public_by_key = {
        (r["persona_id"], r["paper_id"]): card_public(
            r["persona_id"],
            r["interest"],
            {
                "arxiv_id": r["paper_id"],
                "title": r["title"],
                "abstract": r["abstract"],
                "tags": r["tags"],
            },
        )
        for r in catalog_rows
    }

    scale = mindsets_doc["scale"]
    grade_is = mindsets_doc["grade_is"]
    packet_dir = REDO / "packets"
    packet_bytes: dict[str, bytes] = {}
    for mindset_id in ("M1", "M2", "M3", "M4", "M5"):
        mindset = by_mind[mindset_id]
        cards = [public_by_key[(r["persona_id"], r["paper_id"])] for r in catalog_rows]
        gold_set = [public_by_key[(g["persona_id"], g["arxiv_id"])] for g in gold_items]
        canary_set = [public_by_key[(c["persona_id"], c["arxiv_id"])] for c in canary_items]
        packet = {
            "unit": "U2b.5",
            "mindset": mindset,
            "scale": scale,
            "grade_is": grade_is,
            "cards": cards,
            "gold_set": gold_set,
            "canary": canary_set,
            "output_instructions": (
                f"You are one independent rater. Use only this file. Do not open any other file or directory. "
                f"Write one JSON object per card to audit/data/U2b.5/redo/out/{mindset_id}.jsonl. "
                "Order: every gold_set card, in the order given; then every canary card that is not already in gold_set, in the order given; then the remaining cards, in the order given. "
                "Each line is "
                f'{{"mindset":"{mindset_id}","persona_id":"<persona_id>","arxiv_id":"<paper_id>","grade":<integer 0-3>,"reason":"<one sentence that contains the paper_id>"}}. '
                "The grade is relevance of this card to this user, using the scale. The lens only changes what the reason attends to. "
                "Read the title and abstract on the card. Do not invent a paper. Cover every card once. Do not write a program that assigns grades."
            ),
        }
        header = json.dumps({"mindset": mindset, "output_instructions": packet["output_instructions"]}, ensure_ascii=False)
        for other in ("M1", "M2", "M3", "M4", "M5"):
            if other != mindset_id and other in header:
                raise SystemExit(f"{mindset_id} packet header mentions {other}")
        for group in ("cards", "gold_set", "canary"):
            for item in packet[group]:
                banned = set(item) & {"grade", "label", "labels", "expected", "max_grade", "basis", "bucket", "source"}
                if banned:
                    raise SystemExit(f"{mindset_id} {group} has {banned}")
        if "sealed" in header or "gold_key" in header or "max_grade" in header:
            raise SystemExit(f"{mindset_id} packet header points at the sealed key")
        packet_bytes[mindset_id] = dump(packet_dir / f"{mindset_id}.json", packet)

    card_dir = REDO / "cards"
    card_bytes: dict[str, bytes] = {}
    for row in catalog_rows:
        name = f"{row['persona_id']}_{row['paper_id']}.json"
        card_bytes[name] = dump(card_dir / name, public_by_key[(row["persona_id"], row["paper_id"])])

    catalog_b = dump(REDO / "catalog.json", catalog)
    gold_b = dump(REDO / "sealed" / "gold_key.json", gold_key)
    canary_b = dump(REDO / "sealed" / "canary_key.json", canary_key)

    files = {
        "audit/data/U2b.5/redo/build_prep.py": sha256_bytes(THIS_FILE.read_bytes()),
        "audit/data/U2b.5/redo/catalog.json": sha256_bytes(catalog_b),
        "audit/data/U2b.5/redo/sealed/gold_key.json": sha256_bytes(gold_b),
        "audit/data/U2b.5/redo/sealed/canary_key.json": sha256_bytes(canary_b),
    }
    for name, blob in sorted(card_bytes.items()):
        files[f"audit/data/U2b.5/redo/cards/{name}"] = sha256_bytes(blob)
    for mindset_id, blob in packet_bytes.items():
        files[f"audit/data/U2b.5/redo/packets/{mindset_id}.json"] = sha256_bytes(blob)

    manifest = {
        "unit": "U2b.5",
        "kind": "pre-label-lock",
        "phase": "A-prep",
        "plan_sha256": sha256_bytes(PLAN.read_bytes()),
        "persona_specs_sha256": sha256_bytes(SPECS.read_bytes()),
        "mindsets_sha256": sha256_bytes(MINDSETS.read_bytes()),
        "fetched_at": fetched_at,
        "collection": "not_started",
        "shape": shape,
        "files": files,
    }
    manifest_b = dump(REDO / "lock_manifest.json", manifest)
    print("manifest_sha256", sha256_bytes(manifest_b))
    print(json.dumps({
        "cards": n_cards,
        "cards_per_persona": per_persona,
        "on_topic_per_persona": on_topic_counts,
        "labels": labels_if_all,
        "card_files": len(card_bytes),
        "packets": {k: sha256_bytes(v) for k, v in packet_bytes.items()},
    }, indent=1))


if __name__ == "__main__":
    main()
