"""v2 HTTP route registry (stdlib); optional impl.backend.api_* modules plug in here."""

from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlsplit

from impl.backend.store import Store, all_flags
MODULES = (
    "api_profile",
    "api_feed",
    "api_library",
    "api_detail",
    "api_settings",
    "api_handoff",
    "api_outcome",
)

Route = Tuple[str, re.Pattern[str], Callable[[Dict[str, Any]], Tuple[int, Any]]]


def _load_routes() -> Tuple[List[str], List[Route]]:
    loaded: List[str] = []
    routes: List[Route] = []
    for name in MODULES:
        try:
            mod = importlib.import_module("impl.backend." + name)
        except ImportError:
            continue
        loaded.append(name)
        for method, path_regex, handler in getattr(mod, "ROUTES", ()):
            routes.append((method.upper(), re.compile(path_regex), handler))
    return loaded, routes


def _builtin_routes() -> List[Route]:
    def health(_req: Dict[str, Any]) -> Tuple[int, dict]:
        return 200, {"ok": True, "modules": _req["loaded_modules"]}

    def flags(_req: Dict[str, Any]) -> Tuple[int, dict]:
        return 200, all_flags()

    return [
        ("GET", re.compile(r"^/api/v2/health$"), health),
        ("GET", re.compile(r"^/api/v2/flags$"), flags),
    ]


class ApiV2:
    @staticmethod
    def handler(store: Store, loaded_modules: List[str], routes: List[Route]) -> type:
        class Handler(BaseHTTPRequestHandler):
            def do_OPTIONS(self) -> None:
                self._respond(204, None)

            def do_GET(self) -> None:
                self._dispatch("GET")

            def do_POST(self) -> None:
                self._dispatch("POST")

            def do_PUT(self) -> None:
                self._dispatch("PUT")

            def do_DELETE(self) -> None:
                self._dispatch("DELETE")

            def _dispatch(self, method: str) -> None:
                url = urlsplit(self.path)
                query = {k: v[0] for k, v in parse_qs(url.query).items()}
                qa = os.environ.get("LASSE_QA") == "1"
                fault = query.get("_fault") if qa else None
                if fault == "500":
                    return self._respond(500, {"error": "injected"})
                active_store = store
                if fault == "empty":
                    active_store = Store(":memory:")
                body: Any = None
                if method in ("POST", "PUT", "DELETE"):
                    length = int(self.headers.get("Content-Length", 0))
                    raw = self.rfile.read(length) if length else b""
                    if raw:
                        try:
                            body = json.loads(raw.decode("utf-8"))
                        except ValueError:
                            return self._respond(400, {"error": "invalid JSON"})
                    else:
                        body = {}
                if fault == "slow":
                    time.sleep(3)
                for route_method, pattern, handler in routes:
                    if route_method != method:
                        continue
                    match = pattern.match(url.path)
                    if not match:
                        continue
                    req = {
                        "method": method,
                        "path": url.path,
                        "match": match,
                        "query": query,
                        "body": body,
                        "store": active_store,
                        "loaded_modules": loaded_modules,
                    }
                    status, payload = handler(req)
                    return self._respond(status, payload)
                self._respond(404, {"error": "not found"})

            def _respond(self, status: int, payload: Any) -> None:
                if payload is None:
                    body = b""
                elif isinstance(payload, (bytes, bytearray)):
                    body = bytes(payload)
                else:
                    body = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                if payload is not None:
                    self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        return Handler

    @staticmethod
    def server(store: Store, host: str = "127.0.0.1", port: int = 8001) -> HTTPServer:
        loaded, module_routes = _load_routes()
        routes = _builtin_routes() + module_routes
        return HTTPServer((host, port), ApiV2.handler(store, loaded, routes))

    @staticmethod
    def main(argv: Optional[List[str]] = None) -> None:
        parser = argparse.ArgumentParser(prog="python -m impl.backend.api_v2")
        parser.add_argument("--db", required=True)
        parser.add_argument("--host", default="127.0.0.1")
        parser.add_argument("--port", type=int, default=8001)
        args = parser.parse_args(argv)
        store = Store(args.db)
        server = ApiV2.server(store, args.host, args.port)
        print("serving v2 on http://{}:{}".format(args.host, server.server_port))
        server.serve_forever()


if __name__ == "__main__":
    ApiV2.main()
