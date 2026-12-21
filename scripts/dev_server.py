#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RANK TOWER — local dev server.

  python3 scripts/dev_server.py            # http://127.0.0.1:8765/
  GENRANK_API_KEY=grk_… python3 scripts/dev_server.py   # also serves /api/genrank/snapshot from live API

Routes:
  /                      static files from the project root (index.html, c/, e/, q/, en/…)
  /api/genrank/health    {"ok":true,"live":true|false,"source":"api"|"snapshot"}
  /api/genrank/snapshot?language=ko|en
        live mode : checks /runs (cached 10 min) and rebuilds the language snapshot from API v2
                    into data/cache/live-{lang}.json when a new week completed; serves the cache otherwise
        seed mode : serves the language block of data/snapshot.json (source stays genrank-public-web)
"""
import argparse, json, os, sys, threading, time, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import refresh_snapshot as RS

STATE = {"lock": threading.Lock(), "checked": {}, "cache": {}, "live": False, "error": None}


def load_seed():
    with open(os.path.join(ROOT, "data", "snapshot.json"), encoding="utf-8") as f:
        return json.load(f)


def live_lang(lang, key, api_base, min_gap):
    """Return a language block built from API v2 (cached on disk per week)."""
    cache_dir = os.path.join(ROOT, "data", "cache")
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, "live-%s.json" % lang)
    cached = None
    if os.path.exists(cache_path):
        try:
            cached = json.load(open(cache_path, encoding="utf-8"))
        except Exception:
            cached = None
    # check the run status at most once per 10 minutes
    now = time.time()
    last = STATE["checked"].get(lang, 0)
    if cached and now - last < 600:
        return cached
    api = RS.Api(key, api_base, min_gap)
    try:
        runs = api.get("runs", {"language": lang, "weeks": 2})
        done = [r for r in runs.get("runs", []) if r.get("status") == "completed"]
        latest = done[0]["week_start"] if done else None
        STATE["checked"][lang] = now
        if cached and cached.get("week") == latest:
            return cached
    except Exception as e:
        STATE["error"] = str(e)
        if cached:
            return cached
        raise
    L, calls = RS.build_lang(api, lang, int(os.environ.get("RT_MAX_CATEGORIES", "60")), int(os.environ.get("RT_WITH_QUESTIONS", "8")))
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(L, f, ensure_ascii=False, indent=1)
    return L


def snapshot_response(lang):
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if key:
        api_base = os.environ.get("GENRANK_API_BASE", RS.API)
        try:
            with STATE["lock"]:
                L = live_lang(lang, key, api_base, float(os.environ.get("RT_MIN_GAP", "2.1")))
            return {
                "meta": {"schema": 1, "game": "RANK TOWER", "source": "genrank-api-v2",
                         "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                         "refresh": "dev_server live proxy (cached per week)"},
                "langs": {lang: L},
            }
        except Exception as e:
            STATE["error"] = str(e)
            sys.stderr.write("live API failed, serving seed snapshot: %s\n" % e)
    seed = load_seed()
    return {"meta": seed.get("meta", {}), "langs": {lang: seed.get("langs", {}).get(lang)}}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def end_headers(self):
        p = self.path.split("?")[0]
        if p.startswith("/api/") or p.endswith(".json") or p in ("/", "/index.html") or p.endswith(".html"):
            self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        p = parsed.path
        if p == "/api/genrank/health":
            live = bool(os.environ.get("GENRANK_API_KEY", "").strip())
            return self._json({"ok": True, "live": live, "source": "api" if live else "snapshot", "error": STATE["error"]})
        if p == "/api/genrank/snapshot":
            qs = urllib.parse.parse_qs(parsed.query)
            lang = (qs.get("language") or ["ko"])[0]
            if lang not in ("ko", "en"):
                lang = "ko"
            try:
                data = snapshot_response(lang)
                if not data.get("langs", {}).get(lang):
                    return self._json({"error": "no snapshot for language", "code": "NO_DATA"}, 503)
                return self._json(data)
            except Exception as e:
                return self._json({"error": str(e), "code": "UPSTREAM"}, 503)
        if p.endswith("/"):
            p = p + "index.html"
            self.path = p
        if p.endswith(".html"):
            fp = os.path.normpath(os.path.join(ROOT, urllib.parse.unquote(p.lstrip("/"))))
            if os.path.isfile(fp):
                data = open(fp, "rb").read().replace(b'data-proxy="0"', b'data-proxy="1"')
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
        return super().do_GET()

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    live = "LIVE API" if os.environ.get("GENRANK_API_KEY", "").strip() else "seed snapshot"
    print("RANK TOWER dev server on http://%s:%d/  (%s)" % (args.host, args.port, live), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
