"""Load the U2b.1 frozen paper snapshot and build profiles for scoring."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Sequence, TypeVar

T = TypeVar("T")


FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "frozen_snapshot.json"


@dataclass(frozen=True)
class FeedbackEvent:
    paper_id: str
    signal: str


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    categories: tuple[str, ...]
    feedback: tuple[FeedbackEvent, ...]
    candidate_ids: tuple[str, ...]
    seeds: tuple[int, ...]


@dataclass(frozen=True)
class FrozenSnapshot:
    version: int
    now: datetime
    papers: tuple[Any, ...]
    scenarios: tuple[Scenario, ...]

    def paper_by_id(self) -> dict[str, Any]:
        return {p.paper_id: p for p in self.papers}


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _paper_from_dict(d: dict[str, Any], paper_cls: type[T]) -> T:
    return paper_cls(
        paper_id=d["paper_id"],
        title=d["title"],
        abstract=d["abstract"],
        tags=list(d.get("tags", [])),
        published_at=_parse_dt(d["published_at"]) if d.get("published_at") else None,
        citation_velocity=float(d.get("citation_velocity", 0.0)),
        star_velocity=float(d.get("star_velocity", 0.0)),
        code_url=d.get("code_url", ""),
        license=d.get("license", "NOASSERTION"),
        key_results=d.get("key_results", ""),
    )


def load_frozen_snapshot(
    path: Path | None = None,
    *,
    paper_cls: type[T],
) -> FrozenSnapshot:
    raw = json.loads((path or FIXTURE_PATH).read_text())
    papers = tuple(_paper_from_dict(p, paper_cls) for p in raw["papers"])
    scenarios = tuple(
        Scenario(
            scenario_id=s["scenario_id"],
            categories=tuple(s.get("categories", [])),
            feedback=tuple(FeedbackEvent(**fb) for fb in s.get("feedback", [])),
            candidate_ids=tuple(s["candidate_ids"]),
            seeds=tuple(s.get("seeds", [0])),
        )
        for s in raw["scenarios"]
    )
    return FrozenSnapshot(
        version=int(raw["version"]),
        now=_parse_dt(raw["now"]),
        papers=papers,
        scenarios=scenarios,
    )


def build_profile(
    snapshot: FrozenSnapshot,
    scenario: Scenario,
    *,
    paper_cls: type[T],
    vectorizer_cls: type,
    user_profile_cls: type,
) -> Any:
    vectorizer = vectorizer_cls().fit(snapshot.papers)
    dim = vectorizer.transform(snapshot.papers[:1]).shape[1]
    profile = user_profile_cls(dim=dim, vectorizer=vectorizer, categories=scenario.categories)
    by_id = snapshot.paper_by_id()
    for event in scenario.feedback:
        profile.record(by_id[event.paper_id], event.signal)
    return profile


def candidates_for(
    snapshot: FrozenSnapshot,
    scenario: Scenario,
    *,
    paper_by_id: dict[str, Any],
) -> list[Any]:
    return [paper_by_id[pid] for pid in scenario.candidate_ids]


def slate_rows(slate: Sequence[tuple[Any, float, str]]) -> list[tuple[str, float, str]]:
    return [(p.paper_id, float(score), kind) for p, score, kind in slate]
