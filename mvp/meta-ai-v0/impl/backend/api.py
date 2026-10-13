"""JSON HTTP API over the store and the U2 recommender.

GET  /api/feed?user=<id>&seed=<int>[&categories=cs.LG,cs.CL]  -> {"user", "seed", "cards": [card + score + slot]}
POST /api/feedback {"user", "arxiv_id", "signal"}             -> 201 {"ok": true}
GET  /api/papers/<arxiv_id>                                    -> card
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

from impl.backend.pipeline import Feed, Ingest, PaperStore
from impl.recommender.recommender import DEFAULT_RECOMMENDER, RECOMMENDERS, SIGNAL_WEIGHTS


class Api:
    @staticmethod
    def handler(feed: Feed) -> type:
        class Handler(BaseHTTPRequestHandler):
            def do_OPTIONS(self) -> None:
                self._send(204, None)

            def do_GET(self) -> None:
                url = urlsplit(self.path)
                query = {k: v[0] for k, v in parse_qs(url.query).items()}
                if url.path == "/api/feed":
                    if not query.get("user"):
                        return self._send(400, {"error": "user is required"})
                    try:
                        seed = int(query.get("seed", "0"))
                    except ValueError:
                        return self._send(400, {"error": "seed must be an integer"})
                    categories = [c for c in query.get("categories", "").split(",") if c]
                    cards = feed.slate(query["user"], seed, categories)
                    return self._send(200, {"user": query["user"], "seed": seed, "cards": cards})
                if url.path.startswith("/api/papers/"):
                    card = feed.store.card(url.path[len("/api/papers/"):])
                    return self._send(200, asdict(card)) if card else self._send(404, {"error": "unknown paper"})
                self._send(404, {"error": "not found"})

            def do_POST(self) -> None:
                if urlsplit(self.path).path != "/api/feedback":
                    return self._send(404, {"error": "not found"})
                try:
                    body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                    user, arxiv_id, signal = body["user"], body["arxiv_id"], body["signal"]
                except (ValueError, KeyError, TypeError):
                    return self._send(400, {"error": "body must be JSON with user, arxiv_id, signal"})
                if signal not in SIGNAL_WEIGHTS or not user:
                    return self._send(400, {"error": "signal must be one of " + ", ".join(SIGNAL_WEIGHTS)})
                if feed.store.card(arxiv_id) is None:
                    return self._send(404, {"error": "unknown paper"})
                feed.store.add_event(user, arxiv_id, signal)
                self._send(201, {"ok": True})

            def _send(self, status: int, payload) -> None:
                body = b"" if payload is None else json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                if payload is not None:
                    self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        return Handler

    @staticmethod
    def server(feed: Feed, host: str = "127.0.0.1", port: int = 8000) -> HTTPServer:
        return HTTPServer((host, port), Api.handler(feed))

    @staticmethod
    def main(argv=None) -> None:
        parser = argparse.ArgumentParser(prog="python -m impl.backend",
                                         description="Ingest live arXiv + HF Papers, then serve the JSON API.")
        parser.add_argument("--db", default="lasse.sqlite3")
        parser.add_argument("--host", default="127.0.0.1")
        parser.add_argument("--port", type=int, default=8000)
        parser.add_argument("--arxiv", type=int, default=100, help="newest arXiv papers to poll")
        parser.add_argument("--hf", type=int, default=50, help="HF daily papers to pull")
        parser.add_argument("--skip-ingest", action="store_true", help="serve the existing store as is")
        parser.add_argument("--recommender", choices=sorted(RECOMMENDERS), default=DEFAULT_RECOMMENDER)
        parser.add_argument("--now", type=datetime.fromisoformat, default=None,
                            help="pin the feed clock (ISO 8601 with offset) so slates replay exactly")
        args = parser.parse_args(argv)
        store = PaperStore(args.db)
        if not args.skip_ingest:
            try:
                print(json.dumps(Ingest(store, token=os.environ.get("GITHUB_TOKEN")).run(args.arxiv, args.hf)))
            except Exception as exc:  # serve whatever live data an earlier run stored
                print("ingest failed, serving the existing store: {!r}".format(exc), file=sys.stderr)
        feed = Feed(store, recommender=args.recommender) if args.now is None else \
            Feed(store, now=lambda: args.now, recommender=args.recommender)
        server = Api.server(feed, args.host, args.port)
        print("serving on http://{}:{}".format(args.host, server.server_port))
        server.serve_forever()
