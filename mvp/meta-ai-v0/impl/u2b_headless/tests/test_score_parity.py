"""QA-2b1: headless copy scores must match impl.recommender on the frozen snapshot."""

from impl.recommender.recommender import (
    Paper as RefPaper,
    TfidfPaperVectorizer as RefVectorizer,
    UserProfile as RefProfile,
    ranked_slate as ref_ranked_slate,
)
from impl.u2b_headless.scoring_loop import (
    Paper as CopyPaper,
    TfidfPaperVectorizer as CopyVectorizer,
    UserProfile as CopyProfile,
    ranked_slate as copy_ranked_slate,
)
from impl.u2b_headless.snapshot import (
    build_profile,
    candidates_for,
    load_frozen_snapshot,
    slate_rows,
)


def _run_pair(snapshot, scenario):
    ref_snap = load_frozen_snapshot(paper_cls=RefPaper)
    copy_snap = load_frozen_snapshot(paper_cls=CopyPaper)
    assert ref_snap.now == copy_snap.now

    ref_profile = build_profile(
        ref_snap,
        scenario,
        paper_cls=RefPaper,
        vectorizer_cls=RefVectorizer,
        user_profile_cls=RefProfile,
    )
    copy_profile = build_profile(
        copy_snap,
        scenario,
        paper_cls=CopyPaper,
        vectorizer_cls=CopyVectorizer,
        user_profile_cls=CopyProfile,
    )

    ref_by_id = ref_snap.paper_by_id()
    copy_by_id = copy_snap.paper_by_id()
    ref_candidates = candidates_for(ref_snap, scenario, paper_by_id=ref_by_id)
    copy_candidates = candidates_for(copy_snap, scenario, paper_by_id=copy_by_id)

    rows = []
    for seed in scenario.seeds:
        ref_slate = ref_ranked_slate(ref_profile, ref_candidates, seed, now=ref_snap.now)
        copy_slate = copy_ranked_slate(copy_profile, copy_candidates, seed, now=copy_snap.now)
        assert len(ref_slate) == 10
        assert len(copy_slate) == 10
        assert slate_rows(ref_slate) == slate_rows(copy_slate)
        rows.append({"seed": seed, "slate": slate_rows(ref_slate)})
    return rows


def test_score_parity_all_frozen_scenarios():
    snapshot = load_frozen_snapshot(paper_cls=RefPaper)
    assert snapshot.version == 1
    assert len(snapshot.papers) >= 25
    for scenario in snapshot.scenarios:
        _run_pair(snapshot, scenario)
