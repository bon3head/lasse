"""B1 behavior tests for impl.recommender.embeddings."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

_REPO_ROOT = Path(__file__).resolve().parents[5]
_CODE_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_REPO_ROOT / "audit" / "data" / "A1"))

from fixtures import paper as fixture_paper  # noqa: E402
from impl.backend.store import Store  # noqa: E402
from impl.recommender.embeddings import (  # noqa: E402
    DIM,
    SCINCL,
    SPECTER2_ADAPTER,
    SPECTER2_ADAPTER_REVISION,
    SPECTER2_BASE,
    SPECTER2_BASE_REVISION,
    CacheError,
    Embeddings,
    FlagOff,
    Specter2Encoder,
    build_pool_cache,
    row_hash,
)

B1_DIR = _REPO_ROOT / "audit" / "data" / "B1"
POOL_SHA256 = "427d83730aeeb114ed01049016fe75dfbec954fff6df70386e1f5e092d4e37fa"


class FakeEncoder:
    """Deterministic: vector derived from sha256 of the input text."""

    def __init__(self, active_adapters=("proximity",)) -> None:
        self.calls = 0
        self.meta = {
            "model": "fake/specter2",
            "adapter": "fake/adapter",
            "active_adapters": list(active_adapters),
            "dim": DIM,
            "torch_version": "fake",
            "threads": 4,
            "device": "cpu",
        }

    def encode(self, title: str, abstract: str) -> np.ndarray:
        self.calls += 1
        seed = int.from_bytes(hashlib.sha256((title + "\x00" + abstract).encode("utf-8")).digest()[:8], "big")
        return np.random.default_rng(seed).standard_normal(DIM).astype(np.float32)


def _papers(*ids):
    return [{"id": i, "title": "Title " + i, "abstract": "Abstract of " + i} for i in ids]


@pytest.fixture
def flag_on(monkeypatch):
    monkeypatch.setenv("LASSE_FLAGS", "rec_v3")


@pytest.fixture
def cache(tmp_path, flag_on):
    enc = FakeEncoder()
    return Embeddings.empty(tmp_path / "cache", enc), enc


def test_miss_costs_one_encoder_call_and_hit_costs_zero(cache):
    emb, enc = cache
    new = emb.ensure(_papers("2401.00002"))
    assert new == ["2401.00002"]
    assert enc.calls == 1
    assert emb.ensure(_papers("2401.00002")) == []
    assert enc.calls == 1
    assert emb.ensure(_papers("2401.00002", "2401.00003")) == ["2401.00003"]
    assert enc.calls == 2


def test_hit_after_reload_costs_zero_encoder_calls(cache):
    emb, enc = cache
    emb.ensure(_papers("2401.00002", "2401.00001"))
    enc2 = FakeEncoder()
    reloaded = Embeddings.load(emb.directory, encoder=enc2)
    assert reloaded.ensure(_papers("2401.00001", "2401.00002")) == []
    assert enc2.calls == 0
    assert reloaded.ids == ["2401.00001", "2401.00002"]


def test_same_input_gives_same_row_hash(tmp_path, flag_on):
    a = Embeddings.empty(tmp_path / "a", FakeEncoder())
    b = Embeddings.empty(tmp_path / "b", FakeEncoder())
    a.ensure(_papers("2401.00001", "2401.00002"))
    b.ensure(_papers("2401.00002", "2401.00001"))
    assert a.index["row_sha256"] == b.index["row_sha256"]
    assert (tmp_path / "a" / "vectors.f32").read_bytes() == (tmp_path / "b" / "vectors.f32").read_bytes()
    assert a.row_sha256("2401.00001") == row_hash(a.vector("2401.00001"))


def test_files_are_sorted_little_endian_f32_with_matching_hashes(cache):
    emb, _ = cache
    emb.ensure(_papers("2401.00009", "2401.00001", "2401.00005"))
    raw = (emb.directory / "vectors.f32").read_bytes()
    index = json.loads((emb.directory / "index.json").read_text(encoding="utf-8"))
    assert index["ids"] == ["2401.00001", "2401.00005", "2401.00009"]
    assert len(raw) == 3 * DIM * 4
    assert index["file_sha256"] == hashlib.sha256(raw).hexdigest()
    for i, pid in enumerate(index["ids"]):
        row = raw[i * DIM * 4 : (i + 1) * DIM * 4]
        assert index["row_sha256"][i] == hashlib.sha256(row).hexdigest()
        assert np.frombuffer(row, dtype="<f4").tolist() == emb.vector(pid).tolist()
    assert set(index) == {
        "model", "adapter", "active_adapters", "dim", "ids", "row_sha256",
        "file_sha256", "torch_version", "threads", "device", "pool_sha256",
        "license", "base_revision", "adapter_revision", "base_weights_revision",
    }


def test_ensure_is_gated_by_rec_v3(tmp_path, monkeypatch):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    emb = Embeddings.empty(tmp_path / "c", FakeEncoder())
    with pytest.raises(FlagOff):
        emb.ensure(_papers("2401.00001"))
    assert not (tmp_path / "c").exists()


def test_load_rejects_empty_active_adapters(tmp_path, flag_on):
    emb = Embeddings.empty(tmp_path / "c", FakeEncoder(active_adapters=()))
    emb.ensure(_papers("2401.00001"))
    with pytest.raises(CacheError):
        Embeddings.load(tmp_path / "c")


def _specter2_index(**overrides):
    index = json.loads((B1_DIR / "index.json").read_text(encoding="utf-8"))
    index.update(overrides)
    return index


def test_specter2_index_with_empty_active_adapters_raises_cache_error():
    with pytest.raises(CacheError):
        Embeddings._check_index(_specter2_index(active_adapters=[]))
    Embeddings._check_index(_specter2_index())
    Embeddings._check_index(_specter2_index(model=SCINCL, adapter=None, active_adapters=[], license="MIT"))


def test_empty_active_adapters_check_holds_under_python_O(tmp_path):
    bad = tmp_path / "index.json"
    bad.write_text(json.dumps(_specter2_index(active_adapters=[])), encoding="utf-8")
    code = (
        "import json, sys; sys.path.insert(0, {root!r});"
        "from impl.recommender.embeddings import CacheError, Embeddings;"
        "idx = json.load(open({p!r}));"
        "\ntry:\n    Embeddings._check_index(idx)\nexcept CacheError:\n    print('CacheError')"
    ).format(root=str(_CODE_ROOT), p=str(bad))
    out = subprocess.run([sys.executable, "-O", "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "CacheError"


def test_load_rejects_tampered_vectors(cache):
    emb, _ = cache
    emb.ensure(_papers("2401.00001"))
    path = emb.directory / "vectors.f32"
    raw = bytearray(path.read_bytes())
    raw[0] ^= 1
    path.write_bytes(bytes(raw))
    with pytest.raises(CacheError):
        Embeddings.load(emb.directory)


def test_vector_unknown_id_raises_keyerror(cache):
    emb, _ = cache
    emb.ensure(_papers("2401.00001"))
    with pytest.raises(KeyError):
        emb.vector("2401.99999")


def test_ensure_store_sets_embedding_ref(tmp_path, flag_on):
    store = Store(str(tmp_path / "s.db"))
    p = fixture_paper()
    store.put("paper", p)
    emb = Embeddings.empty(tmp_path / "c", FakeEncoder())
    assert emb.ensure_store(store) == [p["id"]]
    stored = store.get("paper", p["id"])
    assert stored["embedding_ref"] == emb.row_sha256(p["id"])
    assert stored["embedding_ref"] == row_hash(emb.vector(p["id"]))
    untouched = {k: v for k, v in stored.items() if k != "embedding_ref"}
    assert untouched == {k: v for k, v in p.items() if k != "embedding_ref"}
    enc = emb._encoder
    calls = enc.calls
    assert emb.ensure_store(store) == []
    assert enc.calls == calls


def test_ensure_store_gated_by_flag(tmp_path, monkeypatch):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    store = Store(str(tmp_path / "s.db"))
    store.put("paper", fixture_paper())
    emb = Embeddings.empty(tmp_path / "c", FakeEncoder())
    with pytest.raises(FlagOff):
        emb.ensure_store(store)
    assert store.get("paper", "2401.00001")["embedding_ref"] is None


def test_build_pool_cache_rejects_wrong_pool_hash(tmp_path, flag_on):
    pool = tmp_path / "pool.json"
    pool.write_bytes(b'{"cards": []}')
    with pytest.raises(CacheError):
        build_pool_cache(pool, tmp_path / "out", POOL_SHA256, encoder=FakeEncoder())


def test_build_pool_cache_from_scratch_is_reproducible(tmp_path, flag_on):
    pool = B1_DIR / "pool.json"
    a = build_pool_cache(pool, tmp_path / "a", POOL_SHA256, encoder=FakeEncoder())
    b = build_pool_cache(pool, tmp_path / "b", POOL_SHA256, encoder=FakeEncoder())
    assert a.index["file_sha256"] == b.index["file_sha256"]
    assert len(a) == 356


def test_committed_cache_coverage_adapter_and_hashes():
    pool = json.loads((B1_DIR / "pool.json").read_text(encoding="utf-8"))
    assert hashlib.sha256((B1_DIR / "pool.json").read_bytes()).hexdigest() == POOL_SHA256
    index = json.loads((B1_DIR / "index.json").read_text(encoding="utf-8"))
    assert index["ids"] == sorted(c["arxiv_id"] for c in pool["cards"])
    assert len(index["ids"]) == 356
    assert index["active_adapters"]
    assert index["pool_sha256"] == POOL_SHA256
    assert index["dim"] == 768 and index["device"] == "cpu"
    assert hashlib.sha256((B1_DIR / "vectors.f32").read_bytes()).hexdigest() == index["file_sha256"]


def test_committed_index_pins_revisions_and_license():
    index = json.loads((B1_DIR / "index.json").read_text(encoding="utf-8"))
    assert index["model"] == SPECTER2_BASE and index["adapter"] == SPECTER2_ADAPTER
    assert index["license"] == "Apache-2.0"
    assert index["base_revision"] == SPECTER2_BASE_REVISION == "3447645e1def9117997203454fa4495937bfbd83"
    assert index["adapter_revision"] == SPECTER2_ADAPTER_REVISION == "2081559630a80fc5851d8f798a05ba81e9468089"
    assert index["base_weights_revision"] == "3447645e1def9117997203454fa4495937bfbd83"
    assert index["file_sha256"] == "7669804a234e04397c39380e45c6fca99746cc39cb6cb585ae192b98d4986a42"


def test_index_license_and_revisions_come_from_encoder_meta(cache):
    emb, enc = cache
    enc.meta.update(license="Apache-2.0", base_revision="b" * 40, adapter_revision="a" * 40,
                    base_weights_revision="c" * 40)
    emb.ensure(_papers("2401.00001"))
    index = json.loads((emb.directory / "index.json").read_text(encoding="utf-8"))
    assert (index["license"], index["base_revision"], index["adapter_revision"], index["base_weights_revision"]) == (
        "Apache-2.0", "b" * 40, "a" * 40, "c" * 40)
    assert Embeddings.load(emb.directory).index == index


def test_cpu_serve_with_cuda_hidden():
    code = (
        "import sys; sys.path.insert(0, {root!r});"
        "from impl.recommender.embeddings import Embeddings;"
        "e = Embeddings.load({d!r});"
        "v = e.vector(e.ids[0]);"
        "assert v.shape == (768,) and v.dtype.name == 'float32';"
        "assert 'torch' not in sys.modules;"
        "print('ok', len(e))"
    ).format(root=str(_CODE_ROOT), d=str(B1_DIR))
    env = dict(os.environ, CUDA_VISIBLE_DEVICES="")
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "ok 356"


def committed_weights_revision():
    return json.loads((B1_DIR / "index.json").read_text(encoding="utf-8"))["base_weights_revision"]


@pytest.mark.slow
def test_real_model_two_loads_give_identical_row_hashes(tmp_path, flag_on):
    pytest.importorskip("torch")
    pytest.importorskip("transformers")
    pytest.importorskip("adapters")
    papers = [
        {"id": c["arxiv_id"], "title": c["title"], "abstract": c["abstract"]}
        for c in json.loads((B1_DIR / "pool.json").read_text(encoding="utf-8"))["cards"][:3]
    ]
    hashes = []
    for run in ("one", "two"):
        enc = Specter2Encoder()
        assert enc.meta["active_adapters"]
        assert enc.fallback_reason is None
        assert enc.meta["base_revision"] == SPECTER2_BASE_REVISION
        assert enc.meta["adapter_revision"] == SPECTER2_ADAPTER_REVISION
        assert enc.meta["base_weights_revision"] == committed_weights_revision()
        assert enc.meta["license"] == "Apache-2.0"
        emb = Embeddings.empty(tmp_path / run, enc)
        emb.ensure(copy.deepcopy(papers))
        assert emb.index["active_adapters"]
        hashes.append(emb.index["row_sha256"])
        del enc, emb
    assert hashes[0] == hashes[1]
    assert len(hashes[0]) == 3
    committed = json.loads((B1_DIR / "index.json").read_text(encoding="utf-8"))
    for pid, h in zip(sorted(p["id"] for p in papers), hashes[0]):
        assert committed["row_sha256"][committed["ids"].index(pid)] == h
