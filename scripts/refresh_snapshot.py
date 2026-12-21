#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RANK TOWER — refresh data/snapshot.json from the GenRank.com API v2.

The key is read from $GENRANK_API_KEY (or --key-file) and is never written to
disk.  Only the trimmed, public read responses below are stored, so the whole
site can be rebuilt from the snapshot each week.

API paths used (all GET, Bearer key, https://www.genrank.com/api/v2):
  /runs?language={lang}&weeks=1                     → which week is completed
  /categories?language={lang}&limit=1000            → category tree + leaders
  /categories/{key}/rankings?language={lang}&limit=10
  /categories/{key}/questions?language={lang}&limit=12   (featured indexes only)

Run:  GENRANK_API_KEY=grk_... python3 scripts/refresh_snapshot.py --lang ko --lang en
"""
import argparse, datetime, json, os, sys, time, urllib.parse, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP = os.path.join(ROOT, "data", "snapshot.json")
API = "https://www.genrank.com/api/v2"
KST = datetime.timezone(datetime.timedelta(hours=9))
LOCALES = {"ko": "ko-kr", "en": "en-us"}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


class Api:
    def __init__(self, key, base=API, min_gap=2.1, timeout=40):
        self.key = key
        self.base = base.rstrip("/")
        self.min_gap = min_gap
        self.timeout = timeout
        self.calls = 0
        self.last = 0.0

    def get(self, path, params, retries=4):
        qs = urllib.parse.urlencode(params)
        url = "%s/%s?%s" % (self.base, path.lstrip("/"), qs)
        for attempt in range(retries + 1):
            wait = self.min_gap - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            req = urllib.request.Request(url, headers={
                "Authorization": "Bearer " + self.key,
                "Accept": "application/json",
                "User-Agent": "RANK-TOWER-snapshot-refresh/1.0",
            })
            self.last = time.time()
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    self.calls += 1
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                body = ""
                try:
                    body = e.read().decode("utf-8", "ignore")[:400]
                except Exception:
                    pass
                if e.code == 429 and attempt < retries:
                    ra = 0
                    try:
                        ra = int(json.loads(body).get("retry_after_seconds", 0))
                    except Exception:
                        pass
                    sleep = min(max(ra, 5), 120) if ra else min(30 * (attempt + 1), 120)
                    log("  429 on %s — waiting %ss" % (path, sleep))
                    time.sleep(sleep)
                    continue
                if e.code == 503 and attempt < retries:
                    time.sleep(5 * (attempt + 1))
                    continue
                raise RuntimeError("GenRank API %s %s: %s %s" % (e.code, path, e.reason, body))
            except urllib.error.URLError as e:
                if attempt < retries:
                    time.sleep(4 * (attempt + 1))
                    continue
                raise RuntimeError("GenRank API network error on %s: %s" % (path, e))


def build_lang(api, lang, max_categories=200, with_questions=20):
    locale = LOCALES[lang]
    runs = api.get("runs", {"language": lang, "weeks": 8})
    completed = [r for r in runs.get("runs", []) if r.get("status") == "completed"]
    week = completed[0]["week_start"] if completed else (runs.get("runs", [{}])[0].get("week_start") if runs.get("runs") else None)
    weeks = [r["week_start"] for r in completed][:9][::-1] or ([week] if week else [])
    log("[%s] latest completed week: %s (runs checked: %d)" % (lang, week, len(runs.get("runs", []))))

    cats_resp = api.get("categories", {"language": lang, "limit": 1000})
    cats = cats_resp.get("categories", [])
    log("[%s] categories: %d (total %s)" % (lang, len(cats), cats_resp.get("total")))
    # keep leaf-ish indexes that have at least 8 ranked brands; largest first so a capped run still covers the rich ones
    leaves = [c for c in cats if (c.get("brands") or 0) >= 8]
    leaves.sort(key=lambda c: (-(c.get("questions") or 0), -(c.get("brands") or 0)))
    picked = leaves if not max_categories else leaves[:max_categories]
    picked.sort(key=lambda c: c.get("key", ""))
    log("[%s] fetching rankings for %d indexes (min gap %.2fs)" % (lang, len(picked), api.min_gap))

    out_cats, order, missing = {}, [], []
    for i, c in enumerate(picked):
        key = c["key"]
        try:
            rr = api.get("categories/%s/rankings" % urllib.parse.quote(key), {"language": lang, "limit": 10})
        except RuntimeError as e:
            log("  skip %s: %s" % (key, e)); missing.append(key); continue
        rankings = []
        for r in rr.get("rankings", []):
            slug = r.get("slug") or r.get("id") or r.get("name")
            rankings.append({
                "rank": r.get("rank"), "name": r.get("name"), "score": r.get("score"),
                "slug": slug, "href": "/%s/e/%s" % (locale, urllib.parse.quote(str(slug), safe="-_.~")),
                "previous_rank": r.get("previous_rank"),
            })
        if len(rankings) < 8:
            missing.append(key); continue
        cweek = rr.get("week_start") or c.get("week_start") or week
        cat = {
            "key": key,
            "name": c.get("name_ko") if lang == "ko" else (c.get("name_en") or c.get("name_ko")),
            "name_en": c.get("name_en") or c.get("name_ko"),
            "root": key.split("-")[0],
            "parent_key": c.get("parent_key"),
            "brands": c.get("brands") or 0,
            "questions_count": c.get("questions") or 0,
            "week": cweek,
            "edition": rr.get("meta", {}).get("edition") or cweek,
            "href": "/%s/c/%s" % (locale, key),
            "leaders": [[r["name"], r["score"]] for r in rankings[:3]],
            "rankings": rankings,
            "questions": [],
            "trend_weeks": weeks,
        }
        out_cats[key] = cat; order.append(key)
        if i < with_questions:
            try:
                qr = api.get("categories/%s/questions" % urllib.parse.quote(key), {"language": lang, "limit": 12})
                for qq in qr.get("questions", [])[:8]:
                    cat["questions"].append({
                        "slug": qq.get("slug"), "text": qq.get("text"), "top": [],
                        "href": "/%s/q/%s" % (locale, urllib.parse.quote(str(qq.get("slug")), safe="-_.~")),
                    })
            except RuntimeError as e:
                log("  questions skip %s: %s" % (key, e))
    log("[%s] kept %d indexes, skipped %d" % (lang, len(out_cats), len(missing)))
    order.sort()
    return {
        "locale": locale, "week": week, "weeks": weeks, "weekly": lang == "ko",
        "edition": (out_cats[order[0]]["edition"] if order else week),
        "order": order, "categories": out_cats,
    }, api.calls


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", action="append", choices=["ko", "en"], help="repeatable; default ko + en")
    ap.add_argument("--max-categories", type=int, default=int(os.environ.get("RT_MAX_CATEGORIES", "200")), help="0 = every index")
    ap.add_argument("--with-questions", type=int, default=int(os.environ.get("RT_WITH_QUESTIONS", "20")))
    ap.add_argument("--api-base", default=os.environ.get("GENRANK_API_BASE", API))
    ap.add_argument("--min-gap", type=float, default=float(os.environ.get("RT_MIN_GAP", "2.1")))
    ap.add_argument("--out", default=SNAP)
    ap.add_argument("--merge", action="store_true", default=True)
    args = ap.parse_args()
    langs = args.lang or ["ko", "en"]
    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key and "127.0.0.1" not in args.api_base and "localhost" not in args.api_base:
        log("ERROR: set GENRANK_API_KEY (a grk_… key from https://www.genrank.com/api-key). It is never stored."); sys.exit(2)
    if not key:
        key = "local-test-key"

    api = Api(key, args.api_base, args.min_gap)
    snap = {"meta": {}, "langs": {}}
    if os.path.exists(args.out):
        try:
            snap = json.load(open(args.out, encoding="utf-8"))
        except Exception:
            pass
    snap.setdefault("langs", {})
    t0 = time.time()
    for lang in langs:
        try:
            L, calls = build_lang(api, lang, args.max_categories, args.with_questions)
            snap["langs"][lang] = L
        except RuntimeError as e:
            log("ERROR [%s]: %s" % (lang, e))
            sys.exit(3 if "401" in str(e) or "403" in str(e) else 4)
    snap["meta"] = {
        "schema": 1, "game": "RANK TOWER",
        "generated_at": datetime.datetime.now(KST).isoformat(timespec="seconds"),
        "source": "genrank-api-v2",
        "source_label": {"ko": "GenRank API v2 응답 캐시", "en": "GenRank API v2 response cache"},
        "refresh": "scripts/refresh_snapshot.py · /categories, /categories/{key}/rankings, /categories/{key}/questions, /runs",
        "api_calls": api.calls,
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)
    os.replace(tmp, args.out)
    log("wrote %s (%d bytes) in %.1fs, %d API calls" % (args.out, os.path.getsize(args.out), time.time() - t0, api.calls))


if __name__ == "__main__":
    main()
