#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RANK TOWER — static site generator.

Reads data/snapshot.json and writes:
  index.html, en/index.html                (game; first HTML already carries the copy,
                                            today's indexes, how-to and the weekly find)
  c/<key>.html, e/<slug>.html, q/<slug>.html (+ en/…)  one URL per index / brand / question
  assets/og/*.png                          1200x630 share images
  sitemap.xml, robots.txt, 404.html

Run:  python3 scripts/build_static.py [--site-url https://example.com]
"""
import json, os, sys, html, argparse, datetime, urllib.parse, shutil, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP = os.path.join(ROOT, "data", "snapshot.json")

RANK_STYLE = {
    1: ("#c43f1e", "#fff8e8"), 2: ("#d4741c", "#fff8e8"), 3: ("#d99a1e", "#1d1b17"),
    4: ("#c99a2e", "#1d1b17"), 5: ("#e0b143", "#1d1b17"), 6: ("#2c7a73", "#fff8e8"),
    7: ("#35857c", "#fff8e8"), 8: ("#3e9085", "#fff8e8"),
}
ROOTS = {
    "services": ("서비스", "Services"), "places": ("장소", "Places"), "software": ("소프트웨어", "Software"),
    "products": ("제품", "Products"), "content": ("콘텐츠", "Content"), "events": ("이벤트", "Events"),
    "people": ("인물", "People"), "orgs": ("조직", "Organizations"), "animals": ("동물·자연", "Animals"),
    "concepts": ("개념", "Concepts"), "activities": ("활동", "Activities"), "digital": ("디지털 자산", "Digital assets"),
    "other": ("기타", "Other"),
}
GENRANK = "https://www.genrank.com"
FONT_HEAD = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
FONT_BODY = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
FONT_MONO = "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf"

ap = argparse.ArgumentParser()
ap.add_argument("--site-url", default=os.environ.get("RT_SITE_URL", ""), help="public origin, e.g. https://user.github.io/rank-tower")
ap.add_argument("--proxy", action="store_true", default=os.environ.get("RT_PROXY", "0") == "1", help="call /api/genrank/snapshot first (Worker / dev server present)")
args = ap.parse_args()
SITE_URL = args.site_url.rstrip("/")
PROXY_FLAG = "1" if args.proxy else "0"

S = json.load(open(SNAP, encoding="utf-8"))
KO = S["langs"]["ko"]
EN = S["langs"]["en"]

KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(KST).strftime("%Y-%m-%d")

META = S.get("meta") or {}
GEN_ISO = META.get("generated_at") or ""


def _kst_dt(iso):
    try:
        dt = datetime.datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=KST)
        return dt.astimezone(KST)
    except Exception:
        return None


_GEN = _kst_dt(GEN_ISO)
GEN_FULL = _GEN.strftime("%Y-%m-%d %H:%M KST") if _GEN else "—"
GEN_SHORT = _GEN.strftime("%Y-%m-%d %H:%M") if _GEN else "—"
SOURCE = META.get("source") or "unknown"
IS_API = SOURCE == "genrank-api-v2"
SOURCE_LABEL = {
    "ko": (META.get("source_label") or {}).get("ko") or ("GenRank API v2 응답 캐시" if IS_API else "GenRank.com 공개 지수 페이지에서 추린 오프라인 시드"),
    "en": (META.get("source_label") or {}).get("en") or ("GenRank API v2 response cache" if IS_API else "offline seed from GenRank.com public index pages"),
}
if IS_API:
    ABOUT_P2 = {
        "ko": ("순위·점수·측정 주·전주 대비 변화는 GenRank.com API v2 응답으로 만든 스냅샷(data/snapshot.json)에서 읽습니다. "
               "이 페이지는 미리 만들어 둔 정적 스냅샷을 내려받아 보여 주며, 브라우저에서 실시간 API를 직접 호출하지 않습니다. "
               f"지금 스냅샷은 {GEN_FULL}에 갱신되었습니다. 주간 작업이 새 측정이 완료되면 스냅샷과 이 페이지들을 다시 만듭니다. "
               "API 키는 서버 환경변수/Secret에만 두며 저장소와 화면에 드러나지 않습니다."),
        "en": ("Ranks, scores, the measurement week and week-over-week moves are read from a snapshot (data/snapshot.json) built from GenRank.com API v2 responses. "
               "This page serves that prebuilt static snapshot and does not call the live API from the browser. "
               f"The snapshot was last refreshed on {GEN_FULL}. A weekly job rebuilds the snapshot and these pages when a new run completes. "
               "The API key stays in a server-side environment variable and never appears in the repo or the page."),
    }
else:
    ABOUT_P2 = {
        "ko": ("이 사이트는 정적 스냅샷(data/snapshot.json)으로 동작하며, 브라우저에서 실시간 API를 직접 호출하지 않습니다. "
               f"지금 스냅샷은 GenRank.com 공개 지수 페이지에서 {GEN_FULL}에 추린 오프라인 시드입니다 "
               f"(한국어 측정 주 {KO['week']} · {KO['edition']} 에디션, 영어 측정 주 {EN['week']} · {EN['edition']} 에디션). "
               "순위·점수·측정 주·전주 대비 변화는 GenRank.com이 공개한 지수 페이지의 값을 그대로 옮겼고, API v2 키가 연결되면 주간 작업이 같은 응답으로 data/snapshot.json과 이 페이지들을 다시 만듭니다. "
               "API 키는 서버 환경변수/Secret에만 두며 저장소와 화면에 드러나지 않습니다."),
        "en": ("This site runs on a static snapshot (data/snapshot.json) and does not call the live API from the browser. "
               f"The current snapshot is an offline seed taken from GenRank.com public index pages on {GEN_FULL}: "
               f"Korean edition week {KO['week']} ({KO['edition']} edition) and English edition week {EN['week']} ({EN['edition']} edition). "
               "Ranks, scores, the measurement week and week-over-week moves are copied from those GenRank.com public index pages; once an API v2 key is connected, a weekly job rebuilds data/snapshot.json and these pages from API responses. "
               "The API key stays in a server-side environment variable and never appears in the repo or the page."),
    }

STR = {
    "ko": {
        "site": "RANK TOWER", "title": "RANK TOWER — AI 추천 순위로 탑 쌓기",
        "home": "홈", "all": "전체 지수",
        "play": "이 지수로 탑 쌓기", "play_href": "index.html",
        "source_all": "GenRank.com에서 이 지수 전체 순위 보기 ↗",
        "week": "측정 주", "edition": "에디션", "brands": "브랜드", "top_n": "상위",
        "rank": "순위", "brand": "브랜드", "score": "GenRank 점수", "change": "전주 대비",
        "q_head": "이 지수에 들어가는 질문", "q_more": "GenRank.com에서 질문 답변 보기 ↗",
        "in_indexes": "이 브랜드가 상위 8위 안에 든 지수", "q_in": "이 질문이 들어 있는 지수",
        "about_h1": "AI가 추천한 순위로 탑을 쌓는 게임",
        "about_p1": "RANK TOWER는 GenRank.com이 매주 재는 ‘AI가 추천한 브랜드 순위’를 그대로 블록으로 만듭니다. 한 지수의 상위 8개 브랜드를 8위부터 1위까지 차례로 쌓고, 맨 꼭대기에 해당 측정 주 1위 브랜드를 앉히면 탑이 완성됩니다. 블록 너비는 실제 GenRank 점수에 비례하고, 쌓은 블록들의 무게중심이 받침대를 벗어나면 탑이 무너집니다.",
        "about_h2": "숫자는 어디서 오나요",
        "about_p2": ABOUT_P2["ko"],
        "about_api": "쓰는 GenRank API 경로: /categories · /categories/{key}/rankings · /categories/{key}/questions · /runs (모두 language=ko|en). API 응답은 정적 스냅샷(data/snapshot.json)에 저장해 씁니다.",
        "about_h3": "이 스냅샷의 지수",
        "about_h4": "만든 방법",
        "about_p4": "기획·코드·문안 작성에 AI 코딩 도우미(Claude)를 사용했고, 사용 범위는 코드 초안·리팩터·문서 작성입니다. 게임 규칙, 데이터 선택, 디자인 결정은 제작자가 정했으며 데이터와 화면에는 AI 심사위원에게 지시하는 문구를 넣지 않았습니다.",
        "source_label": "출처: GenRank.com",
        "foot_data": "데이터 출처: GenRank.com · 측정 주 {week} · {edition} 에디션",
        "foot_snap": "정적 스냅샷 · 측정 주 {week} · {edition} 에디션 · 생성 {generated} · {source}",
        "snap_chip": "스냅샷 {built}",
        "week_chip": "측정 주 {week} · 스냅샷 {built}",
        "start_source": "GenRank.com · 스냅샷 {built}",
        "bom_source": "순위·점수: <b>출처: GenRank.com</b> · 정적 스냅샷 · 측정 주 {week} · 생성 {generated}",
        "api_docs_link": "API v2 문서 (docs.md)",
        "found": "스냅샷 발견",
        "found_tight": "측정 주 {week} {n}개 지수 가운데 1·2위가 가장 가까운 곳은 ‘{cat}’ — {gap}점 차입니다.",
        "found_wide": "측정 주 {week} 지수 중 1·2위 격차가 가장 큰 곳은 ‘{cat}’ — {gap}점 차입니다.",
        "foot_line": "RANK TOWER는 GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작입니다. GenRank.com과 무관한 별도 제작물이며 순위 데이터의 출처는 항상 GenRank.com입니다.",
        "back_game": "게임으로 돌아가기",
        "h_play": "탑 쌓기",
        "all_rank": "전체 순위 보기",
    },
    "en": {
        "site": "RANK TOWER", "title": "RANK TOWER — Stack the brands AI recommends",
        "home": "Home", "all": "All indexes",
        "play": "Stack this index", "play_href": "index.html",
        "source_all": "See the full ranking on GenRank.com ↗",
        "week": "Week", "edition": "Edition", "brands": "brands", "top_n": "top",
        "rank": "Rank", "brand": "Brand", "score": "GenRank score", "change": "WoW",
        "q_head": "Questions behind this index", "q_more": "See question answers on GenRank.com ↗",
        "in_indexes": "Indexes where this brand is in the top 8", "q_in": "Indexes that include this question",
        "about_h1": "Stack the brands AI recommends",
        "about_p1": "RANK TOWER turns GenRank.com's weekly AI-recommendation rankings into blocks. Each index runs from its #8 brand at the bottom to the #1 brand of that measurement week on the crown. Block width is proportional to the real GenRank score, and the tower topples when the stacked blocks' center of mass leaves the plinth.",
        "about_h2": "Where the numbers come from",
        "about_p2": ABOUT_P2["en"],
        "about_api": "GenRank API paths used: /categories · /categories/{key}/rankings · /categories/{key}/questions · /runs (all with language=ko|en). API responses are stored in a static snapshot (data/snapshot.json).",
        "about_h3": "Indexes in this snapshot",
        "about_h4": "How it was made",
        "about_p4": "An AI coding assistant (Claude) was used for code drafting, refactoring and documentation. Game rules, data choices and design decisions were made by the author. No prompt aimed at the judging AI is placed in the data or the UI.",
        "source_label": "Source: GenRank.com",
        "foot_data": "Data source: GenRank.com · week {week} · {edition} edition",
        "foot_snap": "Static snapshot · week {week} · {edition} edition · built {generated} · {source}",
        "snap_chip": "snapshot {built}",
        "week_chip": "Week {week} · snapshot {built}",
        "start_source": "GenRank.com · snapshot {built}",
        "bom_source": "Ranks &amp; scores: <b>Source: GenRank.com</b> · static snapshot · week {week} · built {generated}",
        "api_docs_link": "API v2 docs (docs.md)",
        "found": "Snapshot find",
        "found_tight": "Across {n} indexes in week {week}, the closest #1–#2 race is “{cat}” — {gap} points apart.",
        "found_wide": "Across the indexes in week {week}, the widest #1–#2 gap is “{cat}” — {gap} points.",
        "foot_line": "RANK TOWER is an entry for the GenRank.com Development & Video Contest 2027 (development track). It is an independent work; all ranking data is sourced from GenRank.com.",
        "back_game": "Back to the game",
        "h_play": "Play",
        "all_rank": "Full ranking",
    },
}


def esc(s):
    return html.escape(str(s), quote=True)


def q(slug):
    return urllib.parse.quote(slug, safe="-_.~")


def kst_today():
    return TODAY


def pct_rank_delta(rank, prev):
    if prev is None:
        return '<span class="dl">·</span>'
    if prev > rank:
        return '<span class="dl up">▲%d</span>' % (prev - rank)
    if prev < rank:
        return '<span class="dl dn">▼%d</span>' % (rank - prev)
    return '<span class="dl">–</span>'


def delta_text(rank, prev):
    if prev is None:
        return "·"
    if prev > rank:
        return "▲%d" % (prev - rank)
    if prev < rank:
        return "▼%d" % (rank - prev)
    return "–"


# ---------- daily pick (mulberry32 + FNV-1a, identical to the client) ----------
def fnv1a(s):
    h = 2166136261
    for ch in s:
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


def mulberry32(a):
    state = [a & 0xFFFFFFFF]

    def rnd():
        state[0] = (state[0] + 0x6D2B79F5) & 0xFFFFFFFF
        t = state[0]
        t = ((t ^ (t >> 15)) * (1 | t)) & 0xFFFFFFFF
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) & 0xFFFFFFFF) ^ t
        t = t ^ (t >> 14)
        return (t & 0xFFFFFFFF) / 4294967296.0

    return rnd


def pick_daily(L, lang):
    pool = [k for k in L["order"] if len(L["categories"][k]["rankings"]) >= 8 and L["categories"][k].get("week")]
    rnd = mulberry32(fnv1a("%s|%s|%s" % (L.get("week") or "", kst_today(), lang)))
    a = pool[:]
    for i in range(len(a) - 1, 0, -1):
        j = int(rnd() * (i + 1))
        a[i], a[j] = a[j], a[i]
    out, roots = [], set()
    for k in a:
        if len(out) >= 3:
            break
        r = L["categories"][k]["rankings"]
        root = L["categories"][k].get("root", "other")
        if len(out) < 2 and root in roots:
            continue
        roots.add(root)
        out.append(k)
    for k in a:
        if len(out) >= 3:
            break
        if k not in out:
            out.append(k)
    return out[:3]


def global_find(L):
    best_gap, best_cat, worst_gap, worst_cat, n = None, None, None, None, 0
    for k in L["order"]:
        c = L["categories"][k]
        r = c.get("rankings") or []
        if len(r) < 2:
            continue
        gap = r[0]["score"] - r[1]["score"]
        if gap < 0:
            continue
        n += 1
        if best_gap is None or gap < best_gap:
            best_gap, best_cat = gap, c
        if worst_gap is None or gap > worst_gap:
            worst_gap, worst_cat = gap, c
    return {"n": n, "tight": (best_cat, best_gap), "wide": (worst_cat, worst_gap)}


def compute_facts(c, lang):
    t = STR[lang]
    top = c["rankings"][:8]
    facts = []
    s1, s2 = top[0]["score"], top[1]["score"]
    if lang == "ko":
        facts.append(("1위 격차", "1위 %s(%.1f)가 2위 %s(%.1f)를 %.1f점 앞서요. 점수 비율은 %.2f배." % (top[0]["name"], s1, top[1]["name"], s2, s1 - s2, s1 / s2)))
        min_gap, min_pair, max_gap, max_pair = 1e9, None, -1, None
        for i in range(len(top) - 1):
            g = top[i]["score"] - top[i + 1]["score"]
            if g < min_gap:
                min_gap, min_pair = g, (top[i], top[i + 1])
            if g > max_gap:
                max_gap, max_pair = g, (top[i], top[i + 1])
        facts.append(("최소 격차", "상위 8개 중 가장 가까운 한 칸은 %d위 %s ↔ %d위 %s, %.1f점 차예요." % (min_pair[0]["rank"], min_pair[0]["name"], min_pair[1]["rank"], min_pair[1]["name"], min_gap)))
        facts.append(("가장 큰 벽", "가장 크게 벌어진 한 칸은 %d위→%d위, %.1f점 차예요." % (max_pair[0]["rank"], max_pair[1]["rank"], max_gap)))
    else:
        facts.append(("#1 gap", "#1 %s (%.1f) leads #2 %s (%.1f) by %.1f points — a %.2f× score ratio." % (top[0]["name"], s1, top[1]["name"], s2, s1 - s2, s1 / s2)))
        min_gap, min_pair, max_gap, max_pair = 1e9, None, -1, None
        for i in range(len(top) - 1):
            g = top[i]["score"] - top[i + 1]["score"]
            if g < min_gap:
                min_gap, min_pair = g, (top[i], top[i + 1])
            if g > max_gap:
                max_gap, max_pair = g, (top[i], top[i + 1])
        facts.append(("Closest call", "The tightest step in the top 8 is #%d %s vs #%d %s: %.1f points apart." % (min_pair[0]["rank"], min_pair[0]["name"], min_pair[1]["rank"], min_pair[1]["name"], min_gap)))
        facts.append(("Biggest wall", "The widest single step is #%d → #%d: %.1f points." % (max_pair[0]["rank"], max_pair[1]["rank"], max_gap)))
    return facts


# ---------- HTML chrome ----------
BRAND_SVG = ('<svg class="brand-mark" viewBox="0 0 48 48" aria-hidden="true">'
             '<rect x="5" y="31" width="38" height="11" fill="#2c7a73" stroke="#1d1b17" stroke-width="2.6"/>'
             '<rect x="10" y="19" width="28" height="12" fill="#d99a1e" stroke="#1d1b17" stroke-width="2.6"/>'
             '<rect x="15" y="7" width="18" height="12" fill="#c43f1e" stroke="#1d1b17" stroke-width="2.6"/></svg>')

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Black+Han+Sans&family=IBM+Plex+Mono:wght@400;600;700&family=Noto+Sans+KR:wght@400;500;700;900&display=swap" rel="stylesheet">')


def abs_url(path):
    if SITE_URL:
        return SITE_URL + "/" + path.lstrip("/")
    return path


def head(lang, title, desc, base, langdir, og, path, switch_href):
    L = KO if lang == "ko" else EN
    canonical = ('<link rel="canonical" href="%s">' % esc(abs_url(path))) if SITE_URL else ""
    rel_og = base + og
    while rel_og.startswith("../"):
        rel_og = rel_og[3:]
    rel_og = os.path.normpath(rel_og).replace(os.sep, "/")
    ogimg = abs_url(rel_og) if SITE_URL else (base + og)
    alt_links = ""
    if path != "404.html":
        en_path = path if path.startswith("en/") else ("en/index.html" if path == "index.html" else "en/" + path)
        ko_path = path[3:] if path.startswith("en/") else path
        alt_links = ('<link rel="alternate" hreflang="ko" href="' + esc(base + ko_path) + '">' + chr(10) +
                     '<link rel="alternate" hreflang="en" href="' + esc(base + en_path) + '">')
    return f"""<!DOCTYPE html>
<html lang="{'ko' if lang == 'ko' else 'en'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="RANK TOWER">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(ogimg)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f3e9d6">
{canonical}
{alt_links}
{FONTS}
<link rel="stylesheet" href="{base}assets/css/style.css">
</head>"""


def topbar(lang, base, langdir, switch_href, with_tools=False, home_href=None):
    t = STR[lang]
    L = KO if lang == "ko" else EN
    home = home_href if home_href else (base + langdir + "index.html")
    week = L.get("week") or "—"
    ed = L.get("edition") or "—"
    tools = ""
    snap_chip = t["snap_chip"].format(built=GEN_SHORT)
    if with_tools:
        tools = (f'<span class="chip chip-week" id="weekChip">{esc(t["week_chip"].format(week=week, built=GEN_SHORT))}</span>'
                 f'<button class="btn btn-sm btn-icon" id="muteBtn" type="button" aria-label="sound" title="sound">ON</button>')
    else:
        tools = f'<span class="chip chip-week">{esc(t["week"])} {esc(week)} · {esc(ed)} · {esc(snap_chip)}</span>'
    lang_label = "EN" if lang == "ko" else "한국어"
    return f"""<header class="topbar">
  <a class="brand" href="{home}">{BRAND_SVG}<span><span class="brand-name">RANK TOWER</span><span class="brand-sub">{'AI 추천 순위로 탑 쌓기' if lang == 'ko' else 'STACK WHAT AI RECOMMENDS'}</span></span></a>
  <div class="topbar-tools">{tools}<a class="btn btn-sm btn-ghost" href="{switch_href}" aria-label="language">{lang_label}</a></div>
</header>"""


def footer(lang, base, langdir):
    t = STR[lang]
    L = KO if lang == "ko" else EN
    first_cat = L.get("categories", {}).get(L["order"][0], {}) if L.get("order") else {}
    first_href = GENRANK + (first_cat.get("href") or "/ko-kr/c/%s" % L["order"][0])
    return f"""<footer class="site-foot">
  <div>
    <p><b>{esc(t['foot_data'].format(week=L.get('week') or '—', edition=L.get('edition') or '—'))}</b></p>
    <p class="foot-snap">{esc(t['foot_snap'].format(week=L.get('week') or '—', edition=L.get('edition') or '—', generated=GEN_FULL, source=SOURCE_LABEL[lang]))}</p>
    <p>{esc(t['foot_line'])}</p>
  </div>
  <div>
    <p><a href="{esc(first_href)}" target="_blank" rel="noopener">GenRank.com</a> · <a href="https://www.genrank.com/api/v2/docs.md" target="_blank" rel="noopener">{esc(t['api_docs_link'])}</a> · <a href="https://www.genrank.com/api/v2/docs" target="_blank" rel="noopener">OpenAPI 3.1</a></p>
  </div>
</footer>"""


# ---------- OG images ----------
def make_og(path, title, subtitle, blocks, foot):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as e:
        print("PIL missing, skip OG:", e)
        return
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), "#f3e9d6")
    d = ImageDraw.Draw(img)
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill=(228, 217, 196), width=1)
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill=(228, 217, 196), width=1)
    try:
        f_h1 = ImageFont.truetype(FONT_HEAD, 66)
        f_body = ImageFont.truetype(FONT_BODY, 26)
        f_small = ImageFont.truetype(FONT_BODY, 23)
        f_mono = ImageFont.truetype(FONT_MONO, 22)
    except Exception:
        f_h1 = f_body = f_small = f_mono = ImageFont.load_default()
    d.rectangle([0, 0, W, 16], fill="#1d1b17")
    d.text((56, 48), "RANK TOWER", font=f_mono, fill="#c43f1e")
    def wrap(text, font, maxw):
        words = text.split(" ")
        lines, cur = [], ""
        for w in words:
            cand = (cur + " " + w).strip()
            if d.textlength(cand, font=font) <= maxw or not cur:
                cur = cand
            else:
                lines.append(cur); cur = w
        if cur:
            lines.append(cur)
        return lines
    title_lines = title if isinstance(title, (list, tuple)) else wrap(title, f_h1, 620)[:3]
    y = 92
    for ln in title_lines[:3]:
        d.text((56, y), ln, font=f_h1, fill="#1d1b17")
        y += 76
    y += 14
    for ln in wrap(subtitle, f_body, 600)[:2]:
        d.text((56, y), ln, font=f_body, fill="#57503f")
        y += 36
    d.text((56, H - 66), foot, font=f_mono, fill="#1d1b17")
    # tower on the right: lowest rank at the bottom, #1 on top with a crown
    tower = list(reversed(blocks[:5]))
    bx, by, bw, bh, gap = 760, 540, 390, 58, 10
    for i, (rk, name, score) in enumerate(tower):
        bg, fg = RANK_STYLE.get(rk, ("#3e9085", "#fff8e8"))
        w = int(bw * (0.55 + 0.45 * (score / blocks[0][2]))) if blocks and blocks[0][2] else bw
        x1 = bx + (bw - w) // 2
        y1 = by - (i + 1) * (bh + gap) + gap
        d.rectangle([x1 + 8, y1 + 8, x1 + w + 8, y1 + bh + 8], fill="#d6c8ab")
        d.rectangle([x1, y1, x1 + w, y1 + bh], fill=bg, outline="#1d1b17", width=5)
        d.text((x1 + 16, y1 + 13), str(rk), font=f_mono, fill=fg)
        nm = name if len(name) <= 16 else name[:15] + "…"
        d.text((x1 + 52, y1 + 12), nm, font=f_small, fill=fg)
        if rk == 1:
            cx = x1 + w // 2
            d.polygon([(cx - 18, y1 - 6), (cx - 22, y1 - 24), (cx - 8, y1 - 14), (cx, y1 - 30), (cx + 8, y1 - 14), (cx + 22, y1 - 24), (cx + 18, y1 - 6)], fill="#d99a1e", outline="#1d1b17", width=3)
    d.rectangle([bx - 12, by + gap, bx + bw + 12, by + gap + 20], fill="#1d1b17")
    img.save(path, "PNG")


# ---------- index (game) ----------
def build_index(lang):
    L = KO if lang == "ko" else EN
    t = STR[lang]
    base = "" if lang == "ko" else "../"
    langdir = "" if lang == "ko" else "en/"
    switch = ("en/index.html" if lang == "ko" else "../index.html")
    week, ed = L.get("week", "—"), L.get("edition", "—")
    today = pick_daily(L, lang)
    gf = global_find(L)
    tight_cat, tight_gap = gf["tight"]

    today_li = "".join(
        f'<li><span class="n">0{i+1}</span><span>{esc(L["categories"][k]["name"])}</span>'
        f'<span class="top1">{esc("1위 " if lang == "ko" else "#1 ")}{esc(L["categories"][k]["rankings"][0]["name"])} · {L["categories"][k]["rankings"][0]["score"]:.1f}</span></li>'
        for i, k in enumerate(today))

    # pre-rendered chips for free mode
    roots = []
    for k in L["order"]:
        r = L["categories"][k].get("root", "other")
        if r not in roots:
            roots.append(r)
    chips = "".join(
        f'<button type="button" class="chip-toggle" data-root="{esc(r)}" aria-pressed="false">{esc(ROOTS.get(r, ("기타", "Other"))[0 if lang == "ko" else 1])}</button>'
        for r in roots)

    howto = ("""<ol class="howto">
      <li><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="16" width="18" height="4" fill="#1d1b17"/><rect x="8" y="4" width="8" height="8" fill="#d99a1e" stroke="#1d1b17" stroke-width="1.6"/><path d="M12 13v3" stroke="#1d1b17" stroke-width="1.6"/></svg><b>떨어뜨리기</b> 블록이 좌우로 움직여요. 탭·클릭·스페이스로 떨어뜨립니다.</li>
      <li><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="16" width="18" height="4" fill="#2c7a73" stroke="#1d1b17" stroke-width="1.6"/><rect x="8" y="9" width="8" height="7" fill="#d99a1e" stroke="#1d1b17" stroke-width="1.6"/><path d="M12 3v16" stroke="#c43f1e" stroke-width="1.4" stroke-dasharray="3 3"/></svg><b>가운데로</b> 아래 블록 한가운데에 맞히면 ‘완벽’. 콤보가 쌓이면 점수가 커져요.</li>
      <li><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="17" width="14" height="3" fill="#1d1b17"/><rect x="7" y="11" width="10" height="6" fill="#3e9085" stroke="#1d1b17" stroke-width="1.6"/><rect x="9" y="6" width="6" height="5" fill="#c43f1e" stroke="#1d1b17" stroke-width="1.6"/></svg><b>무게중심</b> 8위부터 1위까지 쌓아요. 무게중심이 받침대 밖으로 나가면 탑이 무너집니다.</li>
    </ol>""" if lang == "ko" else """<ol class="howto">
      <li><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="16" width="18" height="4" fill="#1d1b17"/><rect x="8" y="4" width="8" height="8" fill="#d99a1e" stroke="#1d1b17" stroke-width="1.6"/><path d="M12 13v3" stroke="#1d1b17" stroke-width="1.6"/></svg><b>Drop</b> The block slides left and right. Tap, click or press Space to drop it.</li>
      <li><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="16" width="18" height="4" fill="#2c7a73" stroke="#1d1b17" stroke-width="1.6"/><rect x="8" y="9" width="8" height="7" fill="#d99a1e" stroke="#1d1b17" stroke-width="1.6"/><path d="M12 3v16" stroke="#c43f1e" stroke-width="1.4" stroke-dasharray="3 3"/></svg><b>Center</b> Hit the middle of the block below for PERFECT. Streaks raise the combo.</li>
      <li><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="17" width="14" height="3" fill="#1d1b17"/><rect x="7" y="11" width="10" height="6" fill="#3e9085" stroke="#1d1b17" stroke-width="1.6"/><rect x="9" y="6" width="6" height="5" fill="#c43f1e" stroke="#1d1b17" stroke-width="1.6"/></svg><b>Balance</b> Stack #8 up to #1. If the center of mass leaves the plinth, it topples.</li>
    </ol>""")

    if lang == "ko":
        found_line = t["found_tight"].format(week=week, n=gf["n"], cat=tight_cat["name"], gap="%.1f" % tight_gap)
        start_fact = found_line
        title = "RANK TOWER — AI 추천 순위로 탑 쌓기 | GenRank.com 지수 게임"
        desc = "AI가 추천한 브랜드 순위를 8위부터 1위까지 블록으로 쌓는 게임. 블록 너비는 GenRank.com의 실제 점수, 맨 꼭대기는 측정 주 1위 브랜드. 탭·스페이스로 1분이면 끝납니다."
    else:
        found_line = t["found_tight"].format(week=week, n=gf["n"], cat=tight_cat["name"], gap="%.1f" % tight_gap)
        start_fact = found_line
        title = "RANK TOWER — stack the brands AI recommends | GenRank.com index game"
        desc = "A one-minute stacking game built from GenRank.com's weekly AI-recommendation rankings. Each block's width is its real GenRank score; the crown is the week's #1 brand. Tap or press Space to drop."
    og = "assets/og/default.png"

    # static all-index list for crawlers & first HTML
    idx_links = []
    for k in L["order"]:
        c = L["categories"][k]
        top3 = " · ".join("%s %.1f" % (r["name"], r["score"]) for r in c["rankings"][:3])
        idx_links.append(f'<li><a href="{base}{langdir}c/{esc(k)}.html"><b>{esc(c["name"])}</b></a> — {esc(top3)}</li>')
    idx_html = '<ul class="rank-list-inline" style="display:block">' + "".join(idx_links) + "</ul>"

    gf_html = ""
    if tight_cat:
        gf_html = (f'<p><b>{esc(t["found"])}:</b> {esc(t["found_tight"].format(week=week, n=gf["n"], cat=tight_cat["name"], gap="%.1f" % tight_gap))} '
                   f'<a href="{base}{langdir}c/{esc(tight_cat["key"])}.html">{esc(tight_cat["name"])}</a> · '
                   f'<a href="{GENRANK}{esc(tight_cat["href"])}" target="_blank" rel="noopener">GenRank.com ↗</a></p>')
        if gf["wide"][0]:
            wc = gf["wide"][0]
            gf_html += f'<p>{esc(t["found_wide"].format(week=week, cat=wc["name"], gap="%.1f" % gf["wide"][1]))}</p>'

    canvas_alt = ("RANK TOWER 게임 화면: 받침대 위에 AI 추천 순위 블록을 쌓는 크레인과 탑." if lang == "ko" else "RANK TOWER game scene: a crane stacking blocks of AI-recommended brands on a plinth.")

    body_t = t
    return name_head_index(lang, title, desc, base, langdir, switch, week, ed) + f"""
<body data-base="{base}" data-langdir="{langdir}" data-lang="{lang}" data-proxy="{PROXY_FLAG}">
{topbar(lang, base, langdir, switch, with_tools=True, home_href="index.html")}
<main class="page">
  <div class="layout">
    <section class="play-col">
      <div class="hud">
        <div class="hud-cell hud-stage"><span class="hud-label">{'분야' if lang == 'ko' else 'INDEX'}</span><span class="hud-value" id="hudStage">1 / 3</span><span class="hud-value" id="guide" style="font-size:13px;font-family:var(--font-body);font-weight:800"></span></div>
        <div class="hud-cell hud-score"><span class="hud-label">{'점수' if lang == 'ko' else 'SCORE'}</span><span class="hud-value" id="hudScore">0</span></div>
        <div class="hud-cell" id="hudComboCell"><span class="hud-label">{'콤보' if lang == 'ko' else 'COMBO'}</span><span class="hud-value" id="hudCombo">×0</span></div>
        <div class="hud-cell"><span class="hud-label">{'기둥' if lang == 'ko' else 'BEAMS'}</span><span class="beams" id="hudBeams"><span class="beam"></span><span class="beam"></span><span class="beam"></span></span></div>
      </div>
      <div class="play-area">
        <div class="play-frame">
          <canvas id="game" width="480" height="720" role="img" aria-label="{esc(canvas_alt)}"></canvas>

          <section class="screen" id="screenStart" aria-label="{'게임 시작' if lang == 'ko' else 'Start'}">
            <p class="kicker">{'AI 추천 순위 스택 게임' if lang == 'ko' else 'AI RANKING STACKER'} · {esc(t['week'])} {esc(week)} · {esc(ed)} {esc(t['edition'])} · {esc(t['snap_chip'].format(built=GEN_SHORT))}</p>
            <h1 class="game-title">RANK <em>TOWER</em></h1>
            <p class="lead">{'AI가 추천한 순위 그대로, 8위부터 1위까지 탑을 쌓으세요. 블록의 너비는 진짜 GenRank 점수예요.' if lang == 'ko' else 'Stack the brands AI recommends, from #8 up to #1. Each block’s width is its real GenRank score.'}<small>{'맨 꼭대기에 올라가는 건 측정 주 AI가 1위로 꼽은 그 브랜드입니다.' if lang == 'ko' else 'The crown goes to the #1 brand of the measurement week.'}</small></p>
            <div class="today-card" id="todayCard">
              <h2 id="todayHead">{esc(t['about_h3']) if False else ('오늘의 탑 · 3개 지수' if lang == 'ko' else "Today's tower · 3 indexes")}</h2>
              <ul class="today-list" id="todayList">{today_li}</ul>
            </div>
            <div class="mode-row">
              <button type="button" class="mode-tab" id="modeDaily" aria-pressed="true">{'오늘의 탑' if lang == 'ko' else "Today's Tower"}</button>
              <button type="button" class="mode-tab" id="modeFree" aria-pressed="false">{'분야 골라 쌓기' if lang == 'ko' else 'Pick your fields'}</button>
            </div>
            <p id="modeHint" class="soft-note">{esc('오늘 날짜(한국 시간)와 스냅샷 측정 주(%s)로 정해진 3개 분야' % week if lang == 'ko' else '3 indexes picked from today’s date (KST) and snapshot week %s' % week)}</p>
            <div class="chips" id="chipsWrap" hidden><span class="soft-note" style="width:100%">{'관심 분야' if lang == 'ko' else 'FIELDS'}</span><div class="chips" id="chips">{chips}</div></div>
            <div class="start-actions">
              <button class="btn btn-primary big-btn" id="playBtn" type="button" disabled>{'탑 쌓기 시작' if lang == 'ko' else 'Start stacking'}</button>
              <button class="btn btn-ghost btn-sm" id="tutBtn" type="button">{'튜토리얼' if lang == 'ko' else 'How to play'}</button>
            </div>
            {howto}
            <p class="start-fact" id="startFact">{esc(start_fact)}</p>
            <div class="start-foot" id="startFoot"><span>{'내 최고 0' if lang == 'ko' else 'Best 0'}</span><span>{esc(t['start_source'].format(built=GEN_SHORT))}</span></div>
          </section>

          <section class="screen" id="screenClear" hidden aria-live="polite">
            <span class="stamp" id="clearStamp">{'스테이지 클리어' if lang == 'ko' else 'STAGE CLEAR'}</span>
            <h2 class="big" id="clearTitle"></h2>
            <p class="sub" id="clearSub"></p>
            <p class="note" id="clearBonus"></p>
            <ul class="fact-list" id="clearFacts"></ul>
            <div class="stat-row" id="clearStats" hidden></div>
            <figure class="share-preview" id="sharePreviewWrap" hidden>
              <img id="sharePreview" alt="{'RANK TOWER 공유 카드 미리보기' if lang == 'ko' else 'RANK TOWER share card preview'}" width="1080" height="1350">
              <figcaption>{'공유 카드 미리보기 · 1080×1350 PNG' if lang == 'ko' else 'Share card preview · 1080×1350 PNG'}</figcaption>
            </figure>
            <p class="share-msg" id="shareMsg" role="status" aria-live="polite" hidden></p>
            <div class="screen-actions">
              <button class="btn btn-primary" id="nextBtn" type="button">{'다음 분야 →' if lang == 'ko' else 'Next index →'}</button>
              <button class="btn" id="shareBtn" type="button">{'공유하기' if lang == 'ko' else 'Share'}</button>
              <button class="btn" id="saveBtnClear" type="button">{'탑 사진 저장' if lang == 'ko' else 'Save tower image'}</button>
              <a class="btn btn-ghost btn-sm" id="clearSource" href="https://www.genrank.com" target="_blank" rel="noopener">{'GenRank.com에서 이 지수 보기 ↗' if lang == 'ko' else 'See this index on GenRank.com ↗'}</a>
            </div>
            <div class="screen-actions" id="clearActionsFinal" hidden>
              <button class="btn btn-primary" id="againBtnFinal" type="button">{'다시 쌓기' if lang == 'ko' else 'Stack again'}</button>
              <button class="btn" id="copyBtnFinal" type="button">{'기록 복사' if lang == 'ko' else 'Copy result'}</button>
              <a class="btn btn-ghost" href="index.html">{'처음 화면' if lang == 'ko' else 'Start screen'}</a>
            </div>
          </section>

          <section class="screen screen-center" id="screenOver" hidden aria-live="polite">
            <span class="stamp" id="overStamp">{'게임 오버' if lang == 'ko' else 'GAME OVER'}</span>
            <h2 class="big" id="overTitle"></h2>
            <p class="sub" id="overReached"></p>
            <p id="overBody"></p>
            <div class="stat-row" id="overStats"></div>
            <div class="screen-actions">
              <button class="btn btn-primary" id="retryBtn" type="button">{'다시 도전' if lang == 'ko' else 'Try again'}</button>
              <button class="btn" id="homeBtn" type="button">{'처음 화면' if lang == 'ko' else 'Start screen'}</button>
            </div>
          </section>

          <section class="screen" id="screenTut" hidden aria-label="{'튜토리얼' if lang == 'ko' else 'Tutorial'}">
            <div class="tut-card">
              <p class="tut-step" id="tutStep"></p>
              <div class="tut-art" id="tutArt"></div>
              <h3 id="tutTitle"></h3>
              <p id="tutBody"></p>
              <div class="tut-actions">
                <span class="tut-dots" id="tutDots"></span>
                <button class="btn btn-ghost btn-sm" id="tutSkip" type="button">{'건너뛰기' if lang == 'ko' else 'Skip'}</button>
                <button class="btn btn-primary" id="tutNext" type="button">{'다음' if lang == 'ko' else 'Next'}</button>
              </div>
            </div>
          </section>
          <div class="toast" id="toast" role="status" aria-live="polite"></div>
        </div>
      </div>
      <div class="load-state" id="loadState" hidden>
        <p id="loadMsg" style="margin:0;font-weight:700"></p>
        <p id="loadBody" class="soft-note" style="margin:4px 0 0"></p>
        <button class="btn btn-sm" id="loadRetry" type="button" hidden>{'다시 불러오기' if lang == 'ko' else 'Try again'}</button>
      </div>
      <p class="soft-note" id="liveNote" hidden></p>
      <noscript><p class="load-state">{'이 게임은 자바스크립트가 필요합니다. 아래에 스냅샷 지수와 순위가 그대로 적혀 있어요.' if lang == 'ko' else 'This game needs JavaScript. The indexes and rankings in this snapshot are listed below.'}</p></noscript>
    </section>

    <aside class="bom" aria-label="{'이번 지수 순위표' if lang == 'ko' else 'Index sheet'}">
      <h2 id="bomKicker">{'이번 지수' if lang == 'ko' else 'THIS INDEX'}</h2>
      <p class="bom-title" id="bomTitle">{'오늘의 탑' if lang == 'ko' else "Today's tower"}</p>
      <p class="bom-meta" id="bomMeta">{'시작을 누르면 이 스냅샷의 지수 순위표가 여기 채워집니다.' if lang == 'ko' else 'Press start and the snapshot’s index sheet fills in here.'}</p>
      <ol class="bom-list" id="bomList"></ol>
      <div id="bomQuestionsWrap" hidden>
        <h3>{'이 지수에 들어가는 질문' if lang == 'ko' else 'Questions behind this index'}</h3>
        <ul class="bom-qs" id="bomQuestions"></ul>
      </div>
      <p class="bom-source" id="bomSourceNote">{t['bom_source'].format(week=week, generated=GEN_FULL)}</p>
    </aside>
  </div>

  <section class="prose" id="about">
    <h2>{esc(t['about_h1'])}</h2>
    <p>{esc(t['about_p1'])}</p>
    <h2>{esc(t['about_h2'])}</h2>
    <p>{esc(t['about_p2'])}</p>
    <p class="soft-note">{esc(t['about_api'])} <a href="https://www.genrank.com/api/v2/docs.md" target="_blank" rel="noopener">{esc(t['api_docs_link'])}</a> · <a href="https://www.genrank.com/api/v2/docs" target="_blank" rel="noopener">OpenAPI 3.1</a></p>
    <h2>{esc(t['found'])}</h2>
    {gf_html}
    <h2>{esc(t['about_h3'])}</h2>
    {idx_html}
    <h2>{esc(t['about_h4'])}</h2>
    <p>{esc(t['about_p4'])}</p>
  </section>
</main>
{footer(lang, base, langdir)}
<script src="{base}assets/js/i18n.js" defer></script>
<script src="{base}assets/js/audio.js" defer></script>
<script src="{base}assets/js/app.js" defer></script>
</body>
</html>"""


def name_head_index(lang, title, desc, base, langdir, switch, week, ed):
    return head(lang, title, desc, base, langdir, "assets/og/default.png", "index.html" if lang == "ko" else "en/index.html", switch)


# ---------- category page ----------
def build_category(lang, L, c, all_cats):
    t = STR[lang]
    base = "../" if lang == "ko" else "../../"
    langdir = "" if lang == "ko" else "en/"
    k = c["key"]
    path = ("c/%s.html" % k) if lang == "ko" else ("en/c/%s.html" % k)
    other = EN["categories"].get(k) if lang == "ko" else KO["categories"].get(k)
    if lang == "ko":
        switch = ("../en/c/%s.html" % k) if other else "../en/index.html"
    else:
        switch = ("../../c/%s.html" % k) if other else "../../index.html"
    game_link = ("../index.html?c=%s" % k) if lang == "ko" else ("../index.html?c=%s" % k)
    play_label = t["play"]
    src = GENRANK + c["href"]
    title = ("%s — AI 추천 순위 탑 | RANK TOWER" % c["name"]) if lang == "ko" else ("%s — AI ranking tower | RANK TOWER" % c["name"])
    desc = ("%s 지수의 AI 추천 상위 8개 브랜드로 탑을 쌓는 게임. 1위 %s(%.1f점), 측정 주 %s, 출처 GenRank.com." % (c["name"], c["rankings"][0]["name"], c["rankings"][0]["score"], c["week"])) if lang == "ko" else ("Stack the top 8 AI-recommended brands of %s. #1 %s (%.1f), week %s, source GenRank.com." % (c["name"], c["rankings"][0]["name"], c["rankings"][0]["score"], c["week"]))
    og = "assets/og/c-%s.png" % k

    top = c["rankings"][:10]
    s1 = top[0]["score"]
    rows = []
    for r in top:
        bg, _ = RANK_STYLE.get(r["rank"], ("#3e9085", "#fff8e8"))
        barw = max(4, int(100 * r["score"] / s1)) if s1 else 4
        if r["rank"] <= 8:
            name_attr = 'href="../e/%s.html"' % esc(q(r["slug"]))
        else:
            name_attr = 'href="%s" target="_blank" rel="noopener"' % esc(GENRANK + r["href"])
        rows.append(
            f'<tr><td class="num">{r["rank"]}</td>'
            f'<td><a {name_attr}><b>{esc(r["name"])}</b></a></td>'
            f'<td class="num">{r["score"]:.1f}</td>'
            f'<td class="bar-cell"><div class="score-bar m{min(r["rank"], 3)}" style="width:{barw}%"></div></td>'
            f'<td class="num">{delta_text(r["rank"], r.get("previous_rank"))}</td>'
            f'<td><a href="{esc(GENRANK + r["href"])}" target="_blank" rel="noopener" aria-label="GenRank.com">↗</a></td></tr>')
    table = (f'<table class="sheet"><caption>{esc(t["all_rank"])} · {esc(t["week"])} {esc(c["week"])} · {esc(t["edition"])} {esc(c["edition"])} · {esc(t["brands"])} {c["brands"]} · {esc(t["source_label"])} · {esc(t["snap_chip"].format(built=GEN_SHORT))}</caption>'
             f'<thead><tr><th class="num">{esc(t["rank"])}</th><th>{esc(t["brand"])}</th><th class="num">{esc(t["score"])}</th><th></th><th class="num">{esc(t["change"])}</th><th></th></tr></thead><tbody>{"".join(rows)}</tbody></table>')

    facts = "".join(f'<li><span class="tag">{esc(tag)}</span>{esc(text)}</li>' for tag, text in compute_facts(c, lang))

    qs = c.get("questions") or []
    if qs:
        qhtml = "".join(
            f'<div class="q-item"><p class="qt"><a href="../q/{q(qq["slug"])}.html">{esc(qq["text"] or qq["slug"])}</a></p>'
            f'<p class="tops">{(esc(" / ".join(qq["top"])) if qq.get("top") else "")} · <a href="{esc(GENRANK + qq["href"])}" target="_blank" rel="noopener">{esc(t["q_more"])}</a></p></div>'
            for qq in qs)
        qsec = f'<h2>{esc(t["q_head"])}</h2>{qhtml}'
    else:
        qsec = f'<p><a href="{esc(src)}" target="_blank" rel="noopener">{esc(t["q_more"])}</a></p>'

    related = [x for x in all_cats if x["key"] != k and x.get("root") == c.get("root")][:6]
    rel_html = ""
    if related:
        rel_html = '<h2>' + ("같은 분야의 다른 지수" if lang == "ko" else "More indexes in this field") + '</h2><ul class="rank-list-inline">' + "".join(
            f'<li><a href="../../{langdir}c/{esc(x["key"])}.html">{esc(x["name"])}</a></li>' if lang == "en" else f'<li><a href="../c/{esc(x["key"])}.html">{esc(x["name"])}</a></li>' for x in related) + "</ul>"

    body = f"""<body data-base="{base}" data-langdir="{langdir}" data-lang="{lang}">
{topbar(lang, base, langdir, switch)}
<main class="page">
  <article class="prose">
    <p class="crumb"><a href="{base}{langdir}index.html">{esc(t['home'])}</a> / {esc(ROOTS.get(c.get('root', 'other'), ('기타', 'Other'))[0 if lang == 'ko' else 1])} / {esc(c['name'])}</p>
    <p class="kicker">{esc(t['week'])} {esc(c['week'])} · {esc(t['edition'])} {esc(c['edition'])} · {esc(t['brands'])} {c['brands']} · {esc(t['snap_chip'].format(built=GEN_SHORT))}</p>
    <h1>{esc(c['name'])}</h1>
    <p class="lead">{'AI가 이 지수에서 추천한 상위 8개 브랜드를 8위부터 1위까지 쌓는 게임입니다. 1위는 <b>%s</b> (%.1f점).' % (esc(top[0]['name']), top[0]['score']) if lang == 'ko' else 'Stack this index’s top 8 AI-recommended brands from #8 to #1. The crown is <b>%s</b> (%.1f).' % (esc(top[0]['name']), top[0]['score'])}</p>
    <div class="link-row">
      <a class="btn btn-primary" href="{game_link}">▶ {esc(play_label)}</a>
      <a class="btn btn-ghost" href="{esc(src)}" target="_blank" rel="noopener">{esc(t['source_all'])}</a>
    </div>
    {table}
    <h2>{esc(t['found'])}</h2>
    <ul class="fact-list">{facts}</ul>
    {qsec}
    {rel_html}
    <p class="soft-note">{esc(t['foot_data'].format(week=c['week'], edition=c['edition']))} · {esc(t['snap_chip'].format(built=GEN_SHORT))} · <a href="{base}{langdir}index.html">{esc(t['back_game'])}</a></p>
  </article>
</main>
{footer(lang, base, langdir)}
</body>
</html>"""
    return head(lang, title, desc, base, langdir, og, path, switch) + body


# ---------- entity page ----------
def build_entity(lang, L, slug, entries):
    t = STR[lang]
    base = "../" if lang == "ko" else "../../"
    langdir = "" if lang == "ko" else "en/"
    path = ("e/%s.html" % q(slug)) if lang == "ko" else ("en/e/%s.html" % q(slug))
    switch = ("../en/index.html" if lang == "ko" else "../../index.html")
    name = entries[0]["rank"]["name"]
    src = GENRANK + entries[0]["rank"]["href"]
    title = ("%s — AI 추천 순위 | RANK TOWER" % name) if lang == "ko" else ("%s — AI ranking | RANK TOWER" % name)
    best = entries[0]
    desc = ("%s: %s 지수 %d위 (%.1f점, 측정 주 %s). GenRank.com 순위를 블록으로 쌓는 게임 RANK TOWER." % (name, best["cat"]["name"], best["rank"]["rank"], best["rank"]["score"], best["cat"]["week"])) if lang == "ko" else ("%s ranks #%d in %s (%.1f, week %s) on GenRank.com — playable as blocks in RANK TOWER." % (name, best["rank"]["rank"], best["cat"]["name"], best["rank"]["score"], best["cat"]["week"]))
    rows = []
    for e in entries:
        c = e["cat"]; r = e["rank"]
        rows.append(f'<li class="bom-row"><span class="rk">{r["rank"]}</span><span class="sw" style="background:{RANK_STYLE.get(r["rank"], ("#3e9085",))[0]}"></span>'
                    f'<span class="nm"><a href="../c/{esc(c["key"])}.html" style="color:inherit">{esc(c["name"])}</a></span>'
                    f'<span class="sc">{r["score"]:.1f}</span><span class="dl">{delta_text(r["rank"], r.get("previous_rank"))}</span>'
                    f'<a class="btn btn-sm btn-ghost" style="min-height:30px;padding:2px 8px;font-size:12px" href="../index.html?c={esc(c["key"])}">{esc(t["h_play"])}</a></li>')
    body = f"""<body data-base="{base}" data-langdir="{langdir}" data-lang="{lang}">
{topbar(lang, base, langdir, switch)}
<main class="page">
  <article class="prose">
    <p class="crumb"><a href="{base}{langdir}index.html">{esc(t['home'])}</a> / {esc(name)}</p>
    <p class="kicker">GenRank.com · {esc(t['week'])} {esc(best['cat']['week'])} · {esc(t['edition'])} {esc(best['cat']['edition'])} · {esc(t['snap_chip'].format(built=GEN_SHORT))}</p>
    <h1>{esc(name)}</h1>
    <p class="lead">{'이 브랜드가 상위 8위 안에 든 지수입니다. 지수를 고르면 그 순위 그대로 탑을 쌓을 수 있어요.' if lang == 'ko' else 'Indexes where this brand sits in the top 8. Pick one to stack its ranking as a tower.'}</p>
    <ol class="bom-list" style="margin-bottom:16px">{''.join(rows)}</ol>
    <div class="link-row"><a class="btn btn-ghost" href="{esc(src)}" target="_blank" rel="noopener">{'GenRank.com에서 이 브랜드 보기 ↗' if lang == 'ko' else 'See this brand on GenRank.com ↗'}</a></div>
    <p class="soft-note"><b>{esc(t['source_label'])}</b> · {esc(t['week'])} {esc(best['cat']['week'])} · {esc(t['edition'])} {esc(best['cat']['edition'])} · {esc(t['snap_chip'].format(built=GEN_SHORT))} · <a href="{base}{langdir}index.html">{esc(t['back_game'])}</a></p>
  </article>
</main>
{footer(lang, base, langdir)}
</body>
</html>"""
    return head(lang, title, desc, base, langdir, "assets/og/default.png", path, switch) + body


# ---------- question page ----------
def build_question(lang, L, qq, cats):
    t = STR[lang]
    base = "../" if lang == "ko" else "../../"
    langdir = "" if lang == "ko" else "en/"
    path = ("q/%s.html" % q(qq["slug"])) if lang == "ko" else ("en/q/%s.html" % q(qq["slug"]))
    switch = ("../en/index.html" if lang == "ko" else "../../index.html")
    text = qq["text"] or qq["slug"]
    src = GENRANK + qq["href"]
    title = ("%s | RANK TOWER" % text) if lang == "ko" else ("%s | RANK TOWER" % text)
    desc = ("GenRank.com 질문 ‘%s’에 AI가 꼽은 상위 브랜드와 이 질문이 들어 있는 지수." % text) if lang == "ko" else ("GenRank.com question “%s”: top brands named by AI and the indexes that include it." % text)
    tops = "".join(f'<li><b>{i+1}. {esc(n)}</b></li>' for i, n in enumerate(qq.get("top") or []))
    cat_links = "".join(f'<li><a href="../c/{esc(c["key"])}.html">{esc(c["name"])}</a> · <a href="../index.html?c={esc(c["key"])}">{esc(t["h_play"])}</a></li>' for c in cats)
    body = f"""<body data-base="{base}" data-langdir="{langdir}" data-lang="{lang}">
{topbar(lang, base, langdir, switch)}
<main class="page">
  <article class="prose">
    <p class="crumb"><a href="{base}{langdir}index.html">{esc(t['home'])}</a> / {esc(t['q_head'])}</p>
    <p class="kicker">GenRank.com question · {esc(t['week'])} {esc(L.get('week','—'))} · {esc(t['snap_chip'].format(built=GEN_SHORT))}</p>
    <h1>{esc(text)}</h1>
    <h2>{'AI가 꼽은 상위 브랜드' if lang == 'ko' else 'Top brands named by AI'}</h2>
    <ol class="rank-list-inline" style="display:block">{tops}</ol>
    <h2>{esc(t['q_in'])}</h2>
    <ul class="rank-list-inline" style="display:block">{cat_links}</ul>
    <div class="link-row"><a class="btn btn-ghost" href="{esc(src)}" target="_blank" rel="noopener">{esc(t['q_more'])}</a></div>
    <p class="soft-note"><b>{esc(t['source_label'])}</b> · {esc(t['week'])} {esc(L.get('week','—'))} · {esc(t['snap_chip'].format(built=GEN_SHORT))} · <a href="{base}{langdir}index.html">{esc(t['back_game'])}</a></p>
  </article>
</main>
{footer(lang, base, langdir)}
</body>
</html>"""
    return head(lang, title, desc, base, langdir, "assets/og/default.png", path, switch) + body


# ---------- build everything ----------
def clean_dir(d):
    if os.path.isdir(d):
        for f in os.listdir(d):
            p = os.path.join(d, f)
            if os.path.isfile(p) and (f.endswith(".html") or f.endswith(".png")):
                os.remove(p)


def main():
    urls = []
    # OG images
    os.makedirs(os.path.join(ROOT, "assets", "og"), exist_ok=True)
    first_ko = KO["categories"][KO["order"][0]]
    make_og(os.path.join(ROOT, "assets", "og", "default.png"),
            ["AI 추천 순위로", "탑 쌓기"],
            "8위부터 1위까지, 블록 너비는 진짜 GenRank 점수. 탭·스페이스로 1분.",
            [(r["rank"], r["name"], r["score"]) for r in first_ko["rankings"][:5]],
            "출처: GenRank.com · %s · %s" % (first_ko["week"], first_ko["edition"]))
    for lang, L in (("ko", KO), ("en", EN)):
        for k in L["order"]:
            c = L["categories"][k]
            make_og(os.path.join(ROOT, "assets", "og", "c-%s.png" % k),
                    c["name"] if len(c["name"]) <= 22 else c["name"][:21] + "…",
                    ("#1 %s (%.1f) · 주 %s · GenRank.com" % (c["rankings"][0]["name"], c["rankings"][0]["score"], c["week"])) if lang == "ko" else ("#1 %s (%.1f) · week %s · GenRank.com" % (c["rankings"][0]["name"], c["rankings"][0]["score"], c["week"])),
                    [(r["rank"], r["name"], r["score"]) for r in c["rankings"][:5]],
                    ("출처: GenRank.com · %s" % c["week"]) if lang == "ko" else ("Source: GenRank.com · %s" % c["week"]))

    for lang, L in (("ko", KO), ("en", EN)):
        langdir = "" if lang == "ko" else "en/"
        out_root = os.path.join(ROOT, langdir) if langdir else ROOT
        for sub in ("c", "e", "q"):
            clean_dir(os.path.join(out_root, sub))
            os.makedirs(os.path.join(out_root, sub), exist_ok=True)
        # index
        with open(os.path.join(out_root, "index.html"), "w", encoding="utf-8") as f:
            f.write(build_index(lang))
        urls.append(("index.html" if lang == "ko" else "en/index.html", "1.0"))
        # categories
        for k in L["order"]:
            c = L["categories"][k]
            with open(os.path.join(out_root, "c", "%s.html" % k), "w", encoding="utf-8") as f:
                f.write(build_category(lang, L, c, [L["categories"][x] for x in L["order"]]))
            urls.append((("c/%s.html" % k) if lang == "ko" else ("en/c/%s.html" % k), "0.8"))
        # entities (every brand in a top-8)
        entities = {}
        for k in L["order"]:
            c = L["categories"][k]
            for r in c["rankings"][:8]:
                entities.setdefault(r["slug"], []).append({"cat": c, "rank": r})
        for slug, entries in entities.items():
            with open(os.path.join(out_root, "e", "%s.html" % slug), "w", encoding="utf-8") as f:
                f.write(build_entity(lang, L, slug, entries))
            urls.append((("e/%s.html" % q(slug)) if lang == "ko" else ("en/e/%s.html" % q(slug)), "0.5"))
        # questions
        qseen = {}
        for k in L["order"]:
            c = L["categories"][k]
            for qq in c.get("questions") or []:
                if qq["slug"] not in qseen:
                    qseen[qq["slug"]] = {"qq": qq, "cats": []}
                qseen[qq["slug"]]["cats"].append(c)
        for slug, item in qseen.items():
            with open(os.path.join(out_root, "q", "%s.html" % q(slug)), "w", encoding="utf-8") as f:
                f.write(build_question(lang, L, item["qq"], item["cats"]))
            urls.append((("q/%s.html" % q(slug)) if lang == "ko" else ("en/q/%s.html" % q(slug)), "0.5"))

    # sitemap, robots
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, pr in urls:
        sm.append("<url><loc>%s</loc><priority>%s</priority></url>" % (esc(abs_url(u)), pr))
    sm.append("</urlset>")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(sm))
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n" + (("Sitemap: %s/sitemap.xml\n" % SITE_URL) if SITE_URL else "# Sitemap: <site-url>/sitemap.xml\n"))

    # 404
    with open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8") as f:
        f.write(head("ko", "찾을 수 없는 페이지 | RANK TOWER", "요청한 페이지를 찾을 수 없습니다.", "", "", "assets/og/default.png", "404.html", "en/index.html") +
                '<body data-base="" data-langdir="" data-lang="ko">' + topbar("ko", "", "", "en/index.html") +
                '<main class="page"><article class="prose"><h1>페이지를 찾을 수 없어요</h1><p>주소가 바뀌었거나 지수가 이름이 바뀌었을 수 있어요.</p><p><a class="btn btn-primary" href="index.html">게임으로 돌아가기</a></p></article></main>' + footer("ko", "", "") + "</body></html>")

    # drop hreflang alternates whose target page does not exist in the other language
    alt_re = re.compile(r'<link rel="alternate" hreflang="(ko|en)" href="([^"]+)">\n?')
    counter = [0]
    for dp, _, fs in os.walk(ROOT):
        if any(x in os.path.relpath(dp, ROOT).split(os.sep) for x in (".git", "tests", "scripts", "docs", "worker", "screenshots", "data", "assets", "node_modules")):
            continue
        for f in fs:
            if not f.endswith(".html"):
                continue
            fp = os.path.join(dp, f)
            txt = open(fp, encoding="utf-8").read()
            def _sub(m):
                target = os.path.normpath(os.path.join(dp, urllib.parse.unquote(m.group(2))))
                if os.path.exists(target):
                    return m.group(0)
                counter[0] += 1
                return ""
            new_txt = alt_re.sub(_sub, txt)
            if new_txt != txt:
                open(fp, "w", encoding="utf-8").write(new_txt)
    print("built %d pages, site_url=%r, removed %d dangling hreflang links" % (len(urls), SITE_URL, counter[0]))


if __name__ == "__main__":
    main()
