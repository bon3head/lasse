"""B1 embedding cache: SPECTER2 (base + proximity adapter) vectors, cached with sha256.

Layout of a cache directory:
  vectors.f32  row-major little-endian float32, N x 768, rows in ascending paper id order
  index.json   {model, adapter, active_adapters, dim, ids, row_sha256, file_sha256,
                torch_version, threads, device, pool_sha256, license,
                base_revision, adapter_revision, base_weights_revision}

row_sha256[i] is the sha256 of row i's bytes and is the Paper's embedding_ref.
Serving (load/vector) is CPU-only and never imports torch. Mutation (ensure,
ensure_store) is gated by the default-off flag rec_v3.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Protocol, Sequence

import numpy as np

from impl.backend.store.flags import enabled as flag_enabled

LOG = logging.getLogger(__name__)

DIM = 768
THREADS = 4
FLAG = "rec_v3"
VECTORS_FILE = "vectors.f32"
INDEX_FILE = "index.json"

SPECTER2_BASE = "allenai/specter2_base"
SPECTER2_ADAPTER = "allenai/specter2"
SPECTER2_ADAPTER_NAME = "proximity"
SCINCL = "malteos/scincl"

SPECTER2_BASE_REVISION = "3447645e1def9117997203454fa4495937bfbd83"
SPECTER2_ADAPTER_REVISION = "2081559630a80fc5851d8f798a05ba81e9468089"
SPECTER2_LICENSE = "Apache-2.0"
SCINCL_LICENSE = "MIT"

_SNAPSHOT_RE = re.compile(r"loading (?:file|weights file|configuration file) (\S+) from cache at (\S+)")
_SNAPSHOT_DIR_RE = re.compile(r"/snapshots/([0-9a-f]{40})/")

_ROW_DTYPE = np.dtype("<f4")


class FlagOff(RuntimeError):
    """A mutating Embeddings call was made while rec_v3 is off."""


class CacheError(RuntimeError):
    """Cache files are missing, inconsistent, or fail their sha256 check."""


class Encoder(Protocol):
    """Maps one (title, abstract) to a 768-d vector; meta describes the model."""

    meta: Dict[str, Any]

    def encode(self, title: str, abstract: str) -> np.ndarray: ...


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def row_bytes(vec: np.ndarray) -> bytes:
    arr = np.asarray(vec, dtype=_ROW_DTYPE)
    if arr.shape != (DIM,):
        raise ValueError("vector must have shape ({},), got {}".format(DIM, arr.shape))
    return arr.tobytes()


def row_hash(vec: np.ndarray) -> str:
    return hashlib.sha256(row_bytes(vec)).hexdigest()


def _paper_fields(paper: Any) -> tuple[str, str, str]:
    if isinstance(paper, Mapping):
        pid = paper.get("id", paper.get("arxiv_id"))
        title = paper.get("title")
        abstract = paper.get("abstract")
    else:
        pid = getattr(paper, "id", None) or getattr(paper, "arxiv_id", None)
        title = getattr(paper, "title", None)
        abstract = getattr(paper, "abstract", None)
    if not pid:
        raise ValueError("paper has no id")
    return str(pid), title or "", abstract or ""


class Specter2Encoder:
    """Real encoder. CPU, batch size 1, deterministic algorithms, inference mode."""

    def __init__(self, model_name: str = SPECTER2_BASE, device: str = "cpu") -> None:
        import torch

        torch.set_num_threads(THREADS)
        torch.use_deterministic_algorithms(True)
        self._torch = torch
        self.device = device
        self.fallback_reason: Optional[str] = None
        try:
            self._load_specter2(model_name)
        except Exception as exc:  # noqa: BLE001 - any load failure triggers the documented fallback
            self.fallback_reason = "{}: {}".format(type(exc).__name__, exc)
            LOG.warning("SPECTER2 failed to load (%s); falling back to %s", self.fallback_reason, SCINCL)
            self._load_scincl()
        self.model.eval()
        self.model.to(device)
        self.meta = {
            "model": self.model_name,
            "adapter": self.adapter,
            "active_adapters": self.active_adapters,
            "dim": DIM,
            "torch_version": torch.__version__,
            "threads": THREADS,
            "device": device,
            "license": self.license,
            "base_revision": self.base_revision,
            "adapter_revision": self.adapter_revision,
            "base_weights_revision": self.base_weights_revision,
        }
        if self.fallback_reason is not None:
            self.meta["fallback_reason"] = self.fallback_reason

    def _load_specter2(self, model_name: str) -> None:
        from adapters import AutoAdapterModel
        from transformers import AutoTokenizer

        with _ResolvedFiles() as resolved:
            self.tokenizer = AutoTokenizer.from_pretrained(model_name, revision=SPECTER2_BASE_REVISION)
            self.model = AutoAdapterModel.from_pretrained(model_name, revision=SPECTER2_BASE_REVISION)
        self.model.load_adapter(
            SPECTER2_ADAPTER,
            source="hf",
            load_as=SPECTER2_ADAPTER_NAME,
            set_active=True,
            revision=SPECTER2_ADAPTER_REVISION,
        )
        self.model_name = model_name
        self.adapter = SPECTER2_ADAPTER
        active = self.model.active_adapters
        self.active_adapters = sorted(active.flatten()) if hasattr(active, "flatten") else sorted(active or [])
        self.resolved_files = {model_name + "/" + name: path for name, path in resolved.files.items()}
        self.resolved_files.update(_adapter_files(SPECTER2_ADAPTER, SPECTER2_ADAPTER_REVISION))
        for name, path in sorted(self.resolved_files.items()):
            LOG.info("resolved %s from snapshot %s (%s)", name, _snapshot_of(path), path)
        weights = [p for n, p in resolved.files.items() if n in ("model.safetensors", "pytorch_model.bin")]
        self.license = SPECTER2_LICENSE
        self.base_revision = SPECTER2_BASE_REVISION
        self.adapter_revision = SPECTER2_ADAPTER_REVISION
        self.base_weights_revision = _snapshot_of(weights[0]) if len(weights) == 1 else None

    def _load_scincl(self) -> None:
        from transformers import AutoModel, AutoTokenizer

        self.tokenizer = AutoTokenizer.from_pretrained(SCINCL)
        self.model = AutoModel.from_pretrained(SCINCL)
        self.model_name = SCINCL
        self.adapter = None
        self.active_adapters = []
        self.resolved_files = {}
        self.license = SCINCL_LICENSE
        self.base_revision = None
        self.adapter_revision = None
        self.base_weights_revision = None

    def encode(self, title: str, abstract: str) -> np.ndarray:
        text = (title or "") + self.tokenizer.sep_token + (abstract or "")
        inputs = self.tokenizer(
            [text],
            padding=True,
            truncation=True,
            return_token_type_ids=False,
            max_length=512,
            return_tensors="pt",
        ).to(self.device)
        with self._torch.inference_mode():
            out = self.model(**inputs)
        vec = out.last_hidden_state[:, 0, :][0].to("cpu").numpy().astype(_ROW_DTYPE)
        return vec


class _ResolvedFiles(logging.Handler):
    """Collects transformers' "loading ... from cache at <path>" records while loading a model."""

    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self.files: Dict[str, str] = {}
        self._logger = logging.getLogger("transformers")

    def emit(self, record: logging.LogRecord) -> None:
        m = _SNAPSHOT_RE.search(record.getMessage())
        if m and m.group(2) != "None":
            self.files[m.group(1)] = m.group(2)

    def __enter__(self) -> "_ResolvedFiles":
        self._saved = (self._logger.level, [(h, h.level) for h in self._logger.handlers])
        for h, level in self._saved[1]:
            h.setLevel(max(level, logging.WARNING))
        self._logger.setLevel(logging.INFO)
        self._logger.addHandler(self)
        return self

    def __exit__(self, *exc: Any) -> None:
        self._logger.removeHandler(self)
        self._logger.setLevel(self._saved[0])
        for h, level in self._saved[1]:
            h.setLevel(level)


def _snapshot_of(path: str) -> Optional[str]:
    m = _SNAPSHOT_DIR_RE.search(str(path).replace(os.sep, "/"))
    return m.group(1) if m else None


def _adapter_files(repo: str, revision: str) -> Dict[str, str]:
    from huggingface_hub import try_to_load_from_cache

    out: Dict[str, str] = {}
    for name in ("adapter_config.json", "pytorch_adapter.bin"):
        path = try_to_load_from_cache(repo, name, revision=revision)
        if isinstance(path, str):
            out[repo + "/" + name] = path
    return out


class Embeddings:
    """Read/serve a cache directory; embed misses with an injected encoder."""

    def __init__(
        self,
        directory: Path,
        ids: List[str],
        matrix: np.ndarray,
        index: Dict[str, Any],
        encoder: Optional[Encoder] = None,
    ) -> None:
        self.directory = Path(directory)
        self._ids = ids
        self._matrix = matrix
        self._index = index
        self._pos = {pid: i for i, pid in enumerate(ids)}
        self._encoder = encoder

    @classmethod
    def load(cls, directory: Any, encoder: Optional[Encoder] = None) -> "Embeddings":
        directory = Path(directory)
        index_path = directory / INDEX_FILE
        vec_path = directory / VECTORS_FILE
        if not index_path.is_file() or not vec_path.is_file():
            raise CacheError("missing {} or {} in {}".format(INDEX_FILE, VECTORS_FILE, directory))
        index = json.loads(index_path.read_text(encoding="utf-8"))
        cls._check_index(index)
        raw = vec_path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != index["file_sha256"]:
            raise CacheError("vectors.f32 sha256 does not match index.file_sha256")
        ids = list(index["ids"])
        if len(raw) != len(ids) * DIM * _ROW_DTYPE.itemsize:
            raise CacheError("vectors.f32 size does not match {} ids x {} dims".format(len(ids), DIM))
        matrix = np.frombuffer(raw, dtype=_ROW_DTYPE).reshape(len(ids), DIM)
        return cls(directory, ids, matrix, index, encoder)

    @staticmethod
    def _check_index(index: Mapping[str, Any]) -> None:
        for key in ("model", "adapter", "active_adapters", "dim", "ids", "row_sha256", "file_sha256"):
            if key not in index:
                raise CacheError("index.json missing key {}".format(key))
        if index["dim"] != DIM:
            raise CacheError("index.dim {} != {}".format(index["dim"], DIM))
        if len(index["ids"]) != len(index["row_sha256"]):
            raise CacheError("ids and row_sha256 differ in length")
        if list(index["ids"]) != sorted(index["ids"]) or len(set(index["ids"])) != len(index["ids"]):
            raise CacheError("ids must be unique and ascending")
        if index["model"] != SCINCL and not index["active_adapters"]:
            raise CacheError("index.active_adapters is empty: SPECTER2 adapter not active")

    @classmethod
    def empty(cls, directory: Any, encoder: Encoder, pool_sha256: Optional[str] = None) -> "Embeddings":
        """Start a cache with no rows; metadata comes from the encoder."""
        index = _index_for(encoder.meta, [], [], b"", pool_sha256)
        return cls(Path(directory), [], np.zeros((0, DIM), dtype=_ROW_DTYPE), index, encoder)

    @property
    def ids(self) -> List[str]:
        return list(self._ids)

    @property
    def index(self) -> Dict[str, Any]:
        return dict(self._index)

    def __contains__(self, paper_id: str) -> bool:
        return paper_id in self._pos

    def __len__(self) -> int:
        return len(self._ids)

    def vector(self, paper_id: str) -> np.ndarray:
        try:
            i = self._pos[paper_id]
        except KeyError:
            raise KeyError(paper_id) from None
        return np.array(self._matrix[i], dtype=np.float32)

    def row_sha256(self, paper_id: str) -> str:
        return self._index["row_sha256"][self._pos[paper_id]]

    def ensure(self, papers: Iterable[Any]) -> List[str]:
        """Embed papers not yet cached, rewrite the cache, return the new ids."""
        _require_flag()
        if self._encoder is None:
            raise CacheError("ensure() needs an encoder; load(dir, encoder=...)")
        misses: Dict[str, np.ndarray] = {}
        for paper in papers:
            pid, title, abstract = _paper_fields(paper)
            if pid in self._pos or pid in misses:
                continue
            misses[pid] = np.asarray(self._encoder.encode(title, abstract), dtype=_ROW_DTYPE)
        if not misses:
            return []
        rows = {pid: np.array(self._matrix[i]) for pid, i in self._pos.items()}
        rows.update(misses)
        self._write(rows)
        return sorted(misses)

    def ensure_store(self, store: Any) -> List[str]:
        """Embed any stored Paper missing from the cache and set embedding_ref on each."""
        _require_flag()
        papers = store.list("paper")
        self.ensure(papers)
        updated: List[str] = []
        for doc in papers:
            ref = self.row_sha256(doc["id"])
            if doc.get("embedding_ref") != ref:
                new_doc = dict(doc)
                new_doc["embedding_ref"] = ref
                store.put("paper", new_doc)
                updated.append(doc["id"])
        return updated

    def _write(self, rows: Mapping[str, np.ndarray]) -> None:
        ids = sorted(rows)
        raw = b"".join(row_bytes(rows[pid]) for pid in ids)
        row_hashes = [row_hash(rows[pid]) for pid in ids]
        meta = dict(self._encoder.meta) if self._encoder is not None else dict(self._index)
        index = _index_for(meta, ids, row_hashes, raw, self._index.get("pool_sha256"))
        self.directory.mkdir(parents=True, exist_ok=True)
        _atomic_write(self.directory / VECTORS_FILE, raw)
        _atomic_write(self.directory / INDEX_FILE, canonical_json(index) + b"\n")
        self._ids = ids
        self._pos = {pid: i for i, pid in enumerate(ids)}
        self._matrix = np.frombuffer(raw, dtype=_ROW_DTYPE).reshape(len(ids), DIM)
        self._index = index


def _require_flag() -> None:
    if not flag_enabled(FLAG):
        raise FlagOff("{} is off; set LASSE_FLAGS={}".format(FLAG, FLAG))


def _index_for(
    meta: Mapping[str, Any], ids: List[str], row_hashes: List[str], raw: bytes, pool_sha256: Optional[str]
) -> Dict[str, Any]:
    return {
        "model": meta["model"],
        "adapter": meta.get("adapter"),
        "active_adapters": list(meta.get("active_adapters") or []),
        "dim": DIM,
        "ids": ids,
        "row_sha256": row_hashes,
        "file_sha256": hashlib.sha256(raw).hexdigest(),
        "torch_version": meta.get("torch_version"),
        "threads": meta.get("threads"),
        "device": meta.get("device"),
        "pool_sha256": pool_sha256,
        "license": meta.get("license"),
        "base_revision": meta.get("base_revision"),
        "adapter_revision": meta.get("adapter_revision"),
        "base_weights_revision": meta.get("base_weights_revision"),
    }


def _atomic_write(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def build_pool_cache(
    pool_path: Path, out_dir: Path, expected_pool_sha256: str, encoder: Optional[Encoder] = None
) -> Embeddings:
    """Embed every card of the frozen pool from scratch into out_dir."""
    raw = Path(pool_path).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != expected_pool_sha256:
        raise CacheError("pool sha256 {} != expected {}".format(got, expected_pool_sha256))
    cards = json.loads(raw.decode("utf-8"))["cards"]
    encoder = encoder or Specter2Encoder()
    out_dir = Path(out_dir)
    for name in (VECTORS_FILE, INDEX_FILE):
        stale = out_dir / name
        if stale.exists():
            stale.unlink()
    cache = Embeddings.empty(out_dir, encoder, pool_sha256=got)
    cache.ensure(cards)
    return cache


def main(argv: Optional[Sequence[str]] = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Build the B1 pool embedding cache (needs LASSE_FLAGS=rec_v3).")
    parser.add_argument("--pool", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--pool-sha256", required=True)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(name)s %(levelname)s %(message)s")
    cache = build_pool_cache(Path(args.pool), Path(args.out), args.pool_sha256)
    print("rows={} file_sha256={}".format(len(cache), cache.index["file_sha256"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
