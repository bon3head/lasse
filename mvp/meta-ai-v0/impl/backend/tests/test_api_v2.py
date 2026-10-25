"""A1 behavior test 6 for impl.backend.api_v2."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import threading
import urllib.request
import pytest

from impl.backend.api_v2 import ApiV2, MODULES, _load_routes
from impl.backend.store import Store
from impl.backend.store import flags


def _request(port: int, path: str) -> tuple[int, dict]:
    with urllib.request.urlopen("http://127.0.0.1:{}{}".format(port, path)) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def test_behavior_6_api_v2_health_modules_and_fault_gating(monkeypatch):
    store = Store(":memory:")
    expected = [
        m for m in MODULES if importlib.util.find_spec("impl.backend." + m) is not None
    ]
    loaded, _routes = _load_routes()
    assert loaded == expected
    server = ApiV2.server(store, "127.0.0.1", 0)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, body = _request(port, "/api/v2/health")
        assert status == 200
        assert body["ok"] is True
        assert body["modules"] == expected

        status, flags_body = _request(port, "/api/v2/flags")
        assert status == 200
        assert set(flags_body) == set(flags.FLAG_NAMES)
        assert all(v is False for v in flags_body.values())

        monkeypatch.delenv("LASSE_QA", raising=False)
        status, _ = _request(port, "/api/v2/health?_fault=500")
        assert status == 200

        monkeypatch.setenv("LASSE_QA", "1")
        with pytest.raises(urllib.error.HTTPError) as exc_qa:
            urllib.request.urlopen("http://127.0.0.1:{}/api/v2/health?_fault=500".format(port))
        assert exc_qa.value.code == 500
        payload = json.loads(exc_qa.value.read().decode("utf-8"))
        assert payload == {"error": "injected"}
    finally:
        server.shutdown()


def test_behavior_6b_skip_and_list(monkeypatch):
    fake_modules = ("api_lasse_fake_present", "api_lasse_fake_missing")
    monkeypatch.setattr(
        "impl.backend.api_v2.MODULES",
        fake_modules,
    )
    stub = type(sys)("impl.backend.api_lasse_fake_present")
    stub.ROUTES = []
    monkeypatch.setitem(sys.modules, "impl.backend.api_lasse_fake_present", stub)
    loaded, _routes = _load_routes()
    assert loaded == ["api_lasse_fake_present"]


def test_modules_tuple_matches_spec():
    assert MODULES == (
        "api_profile",
        "api_feed",
        "api_library",
        "api_detail",
        "api_settings",
        "api_handoff",
        "api_outcome",
    )
