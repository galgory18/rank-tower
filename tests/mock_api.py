#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tiny mock of the GenRank.com API v2 (for offline tests of refresh_snapshot.py / dev_server.py live mode).

  python3 tests/mock_api.py --port 8799 --snapshot data/snapshot.json
  curl -H "Authorization: Bearer local-test-key" "http://127.0.0.1:8799/api/v2/categories?language=ko"
"""
import argparse, json, os, sys, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_state(snap):
    state = {}
    for lang in ("ko", "en"):
        L = snap["langs"].get(lang) or {}
        cats = []
        for key in L.get("order", []):
            c = L["categories"][key]
            cats.append({
                "key": key, "name_ko": c["name"], "name_en": c.get("name_en", c["name"]),
                "level": 1, "geo_mode": "country", "parent_key": c.get("root"),
                "questions": c.get("questions_count", 0), "regional_questions": 0,
                "brands": c.get("brands", 0),
                "leaders": [{"name": n, "score": s} for n, s in c.get("leaders", [])],
            })
        state[lang] = {"week": L.get("week"), "locale": L.get("locale"), "cats": cats, "by_key": L.get("categories", {})}
    return state


class Handler(BaseHTTPRequestHandler):
    state = None
    key = "local-test-key"

    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p = u.path
        qs = urllib.parse.parse_qs(u.query)
        if self.headers.get("Authorization") != "Bearer " + self.key:
            return self._send({"error": "no key", "code": "UNAUTHORIZED"}, 401)
        lang = qs.get("language", ["ko"])[0]
        S = self.state.get(lang)
        if S is None:
            return self._send({"error": "lang", "code": "NOT_FOUND"}, 404)
        if p == "/api/v2/runs":
            return self._send({"meta": {}, "runs": [{"week_start": S["week"], "status": "completed", "scope": "national", "language": lang}]})
        if p == "/api/v2/categories":
            return self._send({"meta": {}, "total": len(S["cats"]), "categories": S["cats"]})
        if p.startswith("/api/v2/categories/"):
            rest = p[len("/api/v2/categories/"):]
            if rest.endswith("/rankings"):
                key = urllib.parse.unquote(rest[:-len("/rankings")])
                c = S["by_key"].get(key)
                if not c:
                    return self._send({"error": "nf", "code": "NOT_FOUND"}, 404)
                limit = int(qs.get("limit", ["10"])[0])
                return self._send({"meta": {"edition": c.get("edition")}, "week_start": c.get("week"), "category": {"key": key},
                                   "rankings": [{"rank": r["rank"], "name": r["name"], "score": r["score"], "slug": r["slug"], "id": r["slug"],
                                                 "previous_rank": r.get("previous_rank")} for r in c["rankings"][:limit]]})
            if rest.endswith("/questions"):
                key = urllib.parse.unquote(rest[:-len("/questions")])
                c = S["by_key"].get(key)
                if not c:
                    return self._send({"error": "nf", "code": "NOT_FOUND"}, 404)
                return self._send({"meta": {}, "questions": [{"slug": x["slug"], "text": x["text"], "intent": "best"} for x in c.get("questions", [])]})
        return self._send({"error": "nf", "code": "NOT_FOUND"}, 404)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8799)
    ap.add_argument("--snapshot", default=os.path.join(ROOT, "data", "snapshot.json"))
    ap.add_argument("--key", default="local-test-key")
    args = ap.parse_args()
    Handler.state = make_state(json.load(open(args.snapshot, encoding="utf-8")))
    Handler.key = args.key
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("mock GenRank API on http://127.0.0.1:%d/api/v2 (key=%s)" % (args.port, args.key), flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
