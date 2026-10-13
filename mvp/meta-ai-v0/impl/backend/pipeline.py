"""U3 ingest: live arXiv + HF Papers -> live GitHub repo resolution -> sqlite store.

Sources:
- arXiv API: https://info.arxiv.org/help/api/user-manual.html
- HF Papers API (daily papers, ``githubRepo`` field): https://huggingface.co/docs/hub/en/api
- GitHub repository API (license object, redirects on rename): https://docs.github.com/en/rest/repos/repos
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
import urllib.error
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from impl.license_gate import resolve_license, summarize_for_card
from impl.poller.poller import ArxivPoller, Https, Paper as ArxivPaper
from impl.poller.rate_limits import GithubRateLimits
from impl.recommender.recommender import (DEFAULT_RECOMMENDER, RECOMMENDERS, Paper, TfidfPaperVectorizer,
                                          UserProfile)

META_CLAIMS = Path(__file__).resolve().parents[4] / "audit" / "phase1" / "META_CLAIMS.md"
META_CLAIMS_SHA256 = "a923c0e834ab1204a597481d71de6c12c29f435f4242428326094b7e6bfda1c9"
HF_DAILY_PAPERS_URL = "https://huggingface.co/api/daily_papers"
GITHUB_API_URL = "https://api.github.com"
ARXIV_ID = re.compile(r"^\d{4}\.\d{4,5}$")

# fetch(url, headers=None) -> body bytes; raises urllib.error.HTTPError on a non-2xx status.
Fetch = Callable[..., bytes]


def https_fetch(url: str, headers: Optional[Mapping[str, str]] = None) -> bytes:
    return Https.open(url, headers=headers)


@dataclass
class Card:
    arxiv_id: str
    title: str
    abstract: str
    authors: List[str]
    published: str
    categories: List[str]
    source: str                      # "seed" | "hf" | "arxiv"
    code_status: str = "UNRESOLVED"  # "LINKED" | "NO_CODE" | "UNRESOLVED"; only LINKED carries a URL
    code_url: str = ""
    repo: str = ""
    license: Optional[dict] = None   # license_gate.summarize_for_card output, LINKED only
    abs_url: str = field(init=False)

    def __post_init__(self) -> None:
        self.abs_url = "https://arxiv.org/abs/" + self.arxiv_id

    @staticmethod
    def from_arxiv(paper: ArxivPaper, source: str) -> "Card":
        return Card(paper.base_id, paper.title, paper.summary, paper.authors, paper.published,
                    paper.categories, source)

    @staticmethod
    def from_json(blob: str) -> "Card":
        data = json.loads(blob)
        data.pop("abs_url")
        return Card(**data)


class SeedPapers:
    """Seed arXiv IDs and candidate repos, read from META_CLAIMS section (1) VERIFIED rows."""

    _VERIFIED_ROW = re.compile(r"^\|[^|]*\| VERIFIED \|([^|]*)\|", re.M)

    @staticmethod
    def load(path: Path = META_CLAIMS) -> List[Tuple[str, str]]:
        """[(arxiv_id, candidate repo URL or "" when META_CLAIMS lists no code)]."""
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != META_CLAIMS_SHA256:
            raise ValueError("META_CLAIMS.md does not match the sha256 pinned in PLAN v1.2")
        section = raw.decode("utf-8").split("## (1)", 1)[1].split("\n## ", 1)[0]
        seeds = []
        for urls in SeedPapers._VERIFIED_ROW.findall(section):
            arxiv = re.search(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", urls)
            if arxiv is None:
                continue  # no arXiv ID (Nature paper, web report): dropped, never fabricated
            repo = re.search(r"https://github\.com/[\w.-]+/[\w.-]+", urls)
            seeds.append((arxiv.group(1), repo.group(0) if repo else ""))
        return seeds


class HfPapers:
    @staticmethod
    def daily(fetch: Fetch, limit: int) -> List[Tuple[Card, str]]:
        """[(card, githubRepo or "")] for HF daily papers that carry an arXiv ID."""
        out = []
        for item in json.loads(fetch("{}?limit={}".format(HF_DAILY_PAPERS_URL, limit))):
            paper = item["paper"]
            if not ARXIV_ID.match(paper.get("id", "")):
                continue
            card = Card(
                arxiv_id=paper["id"],
                title=" ".join(paper["title"].split()),
                abstract=" ".join((paper.get("summary") or "").split()),
                authors=[a["name"] for a in paper.get("authors", []) if a.get("name")],
                published=paper.get("publishedAt", ""),
                categories=[],
                source="hf",
            )
            out.append((card, paper.get("githubRepo") or ""))
        return out


class RepoResolver:
    """Resolves a candidate GitHub link live; the candidate itself is never served."""

    _GITHUB_REPO = re.compile(r"^https?://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/.*)?$")

    def __init__(self, fetch: Fetch, token: Optional[str], limits: GithubRateLimits) -> None:
        self.fetch = fetch
        self.token = token
        self.limits = limits

    def resolve(self, card: Card, candidate: Optional[str]) -> None:
        """None = unknown (stays UNRESOLVED); "" = source lists no code (NO_CODE); URL = GET /repos live."""
        if candidate == "":
            card.code_status = "NO_CODE"
            return
        match = self._GITHUB_REPO.match(candidate.strip()) if candidate else None
        if match is None:
            return
        path = "/repos/{}/{}".format(*match.groups())
        headers = {"Accept": "application/vnd.github+json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        self.limits.for_path(path).wait()
        try:
            payload = json.loads(self.fetch(GITHUB_API_URL + path, headers))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                card.code_status = "NO_CODE"
            return
        except (OSError, ValueError):
            return
        # urllib follows GitHub's 301 for renamed/moved repos, so full_name/html_url are the current repo.
        card.code_status = "LINKED"
        card.code_url = payload["html_url"]
        card.repo = payload["full_name"]
        card.license = summarize_for_card(resolve_license(payload))


class PaperStore:
    _SCHEMA = """
    CREATE TABLE IF NOT EXISTS papers (
        arxiv_id TEXT PRIMARY KEY, card TEXT NOT NULL, ingested_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL,
        arxiv_id TEXT NOT NULL REFERENCES papers(arxiv_id), signal TEXT NOT NULL, at TEXT NOT NULL);
    """

    def __init__(self, path: str) -> None:
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(self._SCHEMA)

    def upsert(self, cards: Sequence[Card]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.db:
            self.db.executemany(
                "INSERT INTO papers VALUES (?, ?, ?) ON CONFLICT(arxiv_id) "
                "DO UPDATE SET card = excluded.card, ingested_at = excluded.ingested_at",
                [(c.arxiv_id, json.dumps(asdict(c)), now) for c in cards])

    def cards(self) -> List[Card]:
        return [Card.from_json(row[0]) for row in self.db.execute("SELECT card FROM papers ORDER BY rowid")]

    def card(self, arxiv_id: str) -> Optional[Card]:
        row = self.db.execute("SELECT card FROM papers WHERE arxiv_id = ?", (arxiv_id,)).fetchone()
        return Card.from_json(row[0]) if row else None

    def add_event(self, user_id: str, arxiv_id: str, signal: str) -> None:
        with self.db:
            self.db.execute("INSERT INTO events (user_id, arxiv_id, signal, at) VALUES (?, ?, ?, ?)",
                            (user_id, arxiv_id, signal, datetime.now(timezone.utc).isoformat()))

    def events(self, user_id: str) -> List[Tuple[str, str]]:
        return list(self.db.execute(
            "SELECT arxiv_id, signal FROM events WHERE user_id = ? ORDER BY id", (user_id,)))


class Ingest:
    def __init__(self, store: PaperStore, fetch: Fetch = https_fetch, token: Optional[str] = None,
                 clock: Callable[[], float] = time.monotonic,
                 sleeper: Callable[[float], None] = time.sleep) -> None:
        self.store = store
        self.fetch = fetch
        self.token = token
        self.clock = clock
        self.sleeper = sleeper

    def run(self, arxiv_total: int = 100, hf_limit: int = 50) -> Dict[str, object]:
        """Seeds, then HF daily papers, then the newest arXiv papers; first source wins per arXiv ID."""
        poller = ArxivPoller(fetcher=self.fetch, clock=self.clock, sleeper=self.sleeper)
        resolver = RepoResolver(self.fetch, self.token,
                                GithubRateLimits(bool(self.token), clock=self.clock, sleeper=self.sleeper))
        seeds = dict(SeedPapers.load())
        found: Dict[str, Tuple[Card, Optional[str]]] = {}
        for paper in poller.fetch_ids(list(seeds)):
            found[paper.base_id] = (Card.from_arxiv(paper, "seed"), seeds[paper.base_id])
        hf_error = None
        try:
            for card, repo in HfPapers.daily(self.fetch, hf_limit):
                found.setdefault(card.arxiv_id, (card, repo))
        except (OSError, ValueError, KeyError) as exc:  # HF is a secondary source and fails open
            hf_error = repr(exc)
        for paper in poller.poll(arxiv_total):
            found.setdefault(paper.base_id, (Card.from_arxiv(paper, "arxiv"), None))
        for card, candidate in found.values():
            resolver.resolve(card, candidate)
        cards = [card for card, _ in found.values()]
        self.store.upsert(cards)
        return {
            "papers": len(cards),
            "by_source": {s: sum(c.source == s for c in cards) for s in ("seed", "hf", "arxiv")},
            "by_code_status": {s: sum(c.code_status == s for c in cards) for s in ("LINKED", "NO_CODE", "UNRESOLVED")},
            "hf_error": hf_error,
        }


class Feed:
    """Store -> U2 recommender. Replays the user's stored events, then slates the papers they haven't rated."""

    def __init__(self, store: PaperStore, now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
                 recommender: str = DEFAULT_RECOMMENDER) -> None:
        if recommender not in RECOMMENDERS:
            raise ValueError("recommender must be one of " + ", ".join(RECOMMENDERS))
        self.store = store
        self.now = now
        self.recommender = recommender

    @staticmethod
    def to_paper(card: Card) -> Paper:
        published = datetime.fromisoformat(card.published.replace("Z", "+00:00")) if card.published else None
        return Paper(paper_id=card.arxiv_id, title=card.title, abstract=card.abstract,
                     tags=list(card.categories), published_at=published)

    @staticmethod
    def passes_license_gate(card: Card) -> bool:
        """RECSYS_SPEC L54: only a BLOCK license fails; FLAG, ALLOW and cards without code pass."""
        return not card.license or card.license["state"] != "block"

    def slate(self, user_id: str, seed: int, categories: Sequence[str] = ()) -> List[dict]:
        cards = {c.arxiv_id: c for c in self.store.cards() if Feed.passes_license_gate(c)}
        events = [(arxiv_id, signal) for arxiv_id, signal in self.store.events(user_id) if arxiv_id in cards]
        rated = {arxiv_id for arxiv_id, _ in events}
        if not cards.keys() - rated:
            return []
        papers = {arxiv_id: Feed.to_paper(c) for arxiv_id, c in cards.items()}
        vectorizer = TfidfPaperVectorizer().fit(list(papers.values()))
        dim = vectorizer.transform(list(papers.values())[:1]).shape[1]
        profile = UserProfile(dim, vectorizer=vectorizer, categories=categories)
        for arxiv_id, signal in events:
            profile.record(papers[arxiv_id], signal)
        candidates = [p for arxiv_id, p in papers.items() if arxiv_id not in rated]
        return [
            {**asdict(cards[p.paper_id]), "score": round(score, 6), "slot": slot}
            for p, score, slot in RECOMMENDERS[self.recommender](profile, candidates, seed=seed, now=self.now())
        ]
