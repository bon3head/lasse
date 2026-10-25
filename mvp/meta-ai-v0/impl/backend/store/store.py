"""SQLite store for v2 core shapes with JSON Schema validation."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from jsonschema import Draft202012Validator

_REPO_ROOT = Path(__file__).resolve().parents[5]
_SCHEMA_DIR = _REPO_ROOT / "spec" / "schemas"

_SCHEMA_SHA256: Dict[str, str] = {
    "paper": "6f71b04809937b2f7ae7df9d0a29257898da8369c2a22be9f7ee0971e7ad02e0",
    "repo": "676ab3184d6bb870fcbbadd1525d0f0480ce0722bbbd3f52591d9f2769469186",
    "user_profile": "150991666d450962b82121a4aa4f0ec7404a9e885f56cee65271751740f258b6",
    "swipe_event": "a5f41aad2fdefba904f76610caa7c1db546f6e839c6a3d897fd7994d6116c66c",
    "feed": "e04c6df5c29af22659e765ff07d5a745a7376d3383bcfbb93103da88c3b1156b",
    "handoff_package": "751446a4f49f779bbe4ceda66edcfe6f1457e8817d5dba8e5f72e343c3236c7a",
    "handoff_outcome": "05563062af644477cc21c52d9fe05b0ecca8491230c2aa94aa0ac09a94403c97",
}

_KIND_TO_SCHEMA = {
    "paper": "paper.schema.json",
    "repo": "repo.schema.json",
    "user_profile": "user_profile.schema.json",
    "swipe_event": "swipe_event.schema.json",
    "feed": "feed.schema.json",
    "handoff_package": "handoff_package.schema.json",
    "handoff_outcome": "handoff_outcome.schema.json",
}

_MIGRATION = Path(__file__).resolve().parents[1] / "migrations" / "0001_init.sql"


class ValidationError(Exception):
    """Document failed JSON Schema validation."""


class UnknownPaper(Exception):
    """Referenced paper id is not in the store."""


class DuplicateOutcome(Exception):
    """handoff_outcome already exists for (package_sha256, user_id)."""


def canonical_json(obj: Mapping[str, Any]) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _load_validators() -> Dict[str, Draft202012Validator]:
    validators: Dict[str, Draft202012Validator] = {}
    for kind, filename in _KIND_TO_SCHEMA.items():
        path = _SCHEMA_DIR / filename
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        expected = _SCHEMA_SHA256[kind]
        if digest != expected:
            raise ValueError("schema {} hash mismatch: got {}".format(filename, digest))
        schema = json.loads(raw.decode("utf-8"))
        validators[kind] = Draft202012Validator(schema)
    return validators


_VALIDATORS: Optional[Dict[str, Draft202012Validator]] = None


def _validators() -> Dict[str, Draft202012Validator]:
    global _VALIDATORS
    if _VALIDATORS is None:
        _VALIDATORS = _load_validators()
    return _VALIDATORS


def _validate(kind: str, obj: Mapping[str, Any]) -> None:
    validator = _validators()[kind]
    errors = sorted(validator.iter_errors(obj), key=lambda e: e.path)
    if errors:
        raise ValidationError(errors[0].message)


def _sha256_canonical(obj: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_json(obj)).hexdigest()


class Store:
    def __init__(self, path: str) -> None:
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self._migrate()

    def _migrate(self) -> None:
        sql = _MIGRATION.read_text(encoding="utf-8")
        self.db.executescript(sql)
        self.db.commit()

    def put(self, kind: str, obj: dict) -> None:
        if kind not in _KIND_TO_SCHEMA:
            raise ValueError("unknown kind: {}".format(kind))
        _validate(kind, obj)
        doc = canonical_json(obj)
        if kind == "handoff_package":
            body = dict(obj)
            declared = body.pop("package_sha256", None)
            expected = _sha256_canonical(body)
            if declared != expected:
                raise ValidationError("package_sha256 mismatch")
        self._check_papers(kind, obj)
        if kind == "swipe_event":
            self._append_swipe(doc)
            return
        if kind == "handoff_outcome":
            self._insert_outcome(obj, doc)
            return
        self._upsert(kind, obj, doc)

    def _check_papers(self, kind: str, obj: Mapping[str, Any]) -> None:
        if kind == "swipe_event":
            if self.get("paper", obj["paper_id"]) is None:
                raise UnknownPaper(obj["paper_id"])
        elif kind == "feed":
            for item in obj["items"]:
                if self.get("paper", item["paper_id"]) is None:
                    raise UnknownPaper(item["paper_id"])
        elif kind == "handoff_package":
            paper_id = obj["paper"]["id"]
            if self.get("paper", paper_id) is None:
                raise UnknownPaper(paper_id)

    def _upsert(self, kind: str, obj: Mapping[str, Any], doc: bytes) -> None:
        if kind == "paper":
            key = obj["id"]
            sql = "INSERT INTO papers (id, doc) VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET doc = excluded.doc"
            args = (key, doc)
        elif kind == "repo":
            key = obj["id"]
            sql = "INSERT INTO repos (id, doc) VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET doc = excluded.doc"
            args = (key, doc)
        elif kind == "user_profile":
            key = obj["user_id"]
            sql = (
                "INSERT INTO user_profiles (user_id, doc) VALUES (?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET doc = excluded.doc"
            )
            args = (key, doc)
        elif kind == "feed":
            key = obj["feed_id"]
            sql = "INSERT INTO feeds (feed_id, doc) VALUES (?, ?) ON CONFLICT(feed_id) DO UPDATE SET doc = excluded.doc"
            args = (key, doc)
        elif kind == "handoff_package":
            key = obj["package_sha256"]
            sql = (
                "INSERT INTO handoff_packages (package_sha256, doc) VALUES (?, ?) "
                "ON CONFLICT(package_sha256) DO UPDATE SET doc = excluded.doc"
            )
            args = (key, doc)
        else:
            raise ValueError("unsupported upsert kind: {}".format(kind))
        with self.db:
            self.db.execute(sql, args)

    def _append_swipe(self, doc: bytes) -> None:
        with self.db:
            self.db.execute("INSERT INTO swipe_events (doc) VALUES (?)", (doc,))

    def _insert_outcome(self, obj: Mapping[str, Any], doc: bytes) -> None:
        package_sha256 = obj["package_sha256"]
        user_id = obj["user_id"]
        existing = self.db.execute(
            "SELECT 1 FROM handoff_outcomes WHERE package_sha256 = ? AND user_id = ?",
            (package_sha256, user_id),
        ).fetchone()
        if existing:
            raise DuplicateOutcome((package_sha256, user_id))
        with self.db:
            self.db.execute(
                "INSERT INTO handoff_outcomes (package_sha256, user_id, doc) VALUES (?, ?, ?)",
                (package_sha256, user_id, doc),
            )

    def get(self, kind: str, key: str) -> Optional[dict]:
        raw = self.raw(kind, key)
        if raw is None:
            return None
        return json.loads(raw.decode("utf-8"))

    def raw(self, kind: str, key: str) -> Optional[bytes]:
        row = self._fetch_row(kind, key)
        if row is None:
            return None
        return bytes(row["doc"])

    def _fetch_row(self, kind: str, key: str) -> Optional[sqlite3.Row]:
        if kind == "paper":
            return self.db.execute("SELECT doc FROM papers WHERE id = ?", (key,)).fetchone()
        if kind == "repo":
            return self.db.execute("SELECT doc FROM repos WHERE id = ?", (key,)).fetchone()
        if kind == "user_profile":
            return self.db.execute("SELECT doc FROM user_profiles WHERE user_id = ?", (key,)).fetchone()
        if kind == "swipe_event":
            return self.db.execute("SELECT doc FROM swipe_events WHERE id = ?", (int(key),)).fetchone()
        if kind == "feed":
            return self.db.execute("SELECT doc FROM feeds WHERE feed_id = ?", (key,)).fetchone()
        if kind == "handoff_package":
            return self.db.execute(
                "SELECT doc FROM handoff_packages WHERE package_sha256 = ?", (key,)
            ).fetchone()
        if kind == "handoff_outcome":
            parts = key.split("\0", 1)
            if len(parts) != 2:
                return None
            return self.db.execute(
                "SELECT doc FROM handoff_outcomes WHERE package_sha256 = ? AND user_id = ?",
                (parts[0], parts[1]),
            ).fetchone()
        raise ValueError("unknown kind: {}".format(kind))

    @staticmethod
    def outcome_key(package_sha256: str, user_id: str) -> str:
        return package_sha256 + "\0" + user_id

    def list(self, kind: str, **equals: Any) -> List[dict]:
        table, order = self._list_source(kind)
        rows = self.db.execute("SELECT doc FROM {} ORDER BY {}".format(table, order)).fetchall()
        out: List[dict] = []
        for row in rows:
            doc = json.loads(bytes(row["doc"]).decode("utf-8"))
            if all(doc.get(field) == value for field, value in equals.items()):
                out.append(doc)
        return out

    def _list_source(self, kind: str) -> tuple[str, str]:
        mapping = {
            "paper": ("papers", "rowid"),
            "repo": ("repos", "rowid"),
            "user_profile": ("user_profiles", "rowid"),
            "swipe_event": ("swipe_events", "id"),
            "feed": ("feeds", "rowid"),
            "handoff_package": ("handoff_packages", "rowid"),
            "handoff_outcome": ("handoff_outcomes", "rowid"),
        }
        if kind not in mapping:
            raise ValueError("unknown kind: {}".format(kind))
        return mapping[kind]

    def swipe_event_count(self) -> int:
        row = self.db.execute("SELECT COUNT(*) AS n FROM swipe_events").fetchone()
        return int(row["n"])

    def delete_user(self, user_id: str) -> None:
        with self.db:
            self.db.execute("DELETE FROM user_profiles WHERE user_id = ?", (user_id,))
            swipe_ids = [
                row["id"]
                for row in self.db.execute("SELECT id, doc FROM swipe_events").fetchall()
                if json.loads(bytes(row["doc"]).decode("utf-8")).get("user_id") == user_id
            ]
            for sid in swipe_ids:
                self.db.execute("DELETE FROM swipe_events WHERE id = ?", (sid,))
            feed_ids = [
                row["feed_id"]
                for row in self.db.execute("SELECT feed_id, doc FROM feeds").fetchall()
                if json.loads(bytes(row["doc"]).decode("utf-8")).get("user_id") == user_id
            ]
            for fid in feed_ids:
                self.db.execute("DELETE FROM feeds WHERE feed_id = ?", (fid,))
            self.db.execute("DELETE FROM handoff_outcomes WHERE user_id = ?", (user_id,))

    def set_meta(self, paper_id: str, key: str, value_json: str) -> None:
        with self.db:
            self.db.execute(
                "INSERT INTO meta (paper_id, key, value_json) VALUES (?, ?, ?) "
                "ON CONFLICT(paper_id, key) DO UPDATE SET value_json = excluded.value_json",
                (paper_id, key, value_json),
            )

    def get_meta(self, paper_id: str, key: str) -> Optional[str]:
        row = self.db.execute(
            "SELECT value_json FROM meta WHERE paper_id = ? AND key = ?", (paper_id, key)
        ).fetchone()
        return None if row is None else str(row["value_json"])
