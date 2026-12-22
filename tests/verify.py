#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RANK TOWER — end-to-end check with headless Chromium (Playwright).

  python3 tests/verify.py --base http://127.0.0.1:8765 --out screenshots

Plays a full 3-index run, saves every screen (start / tutorial / play / clear /
final / game over / topple / mobile / English), records console errors and
failed requests, and writes screenshots/report.json.
"""
import argparse, json, os, sys, time, urllib.parse

from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8765")
ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screenshots"))
args = ap.parse_args()
BASE = args.base.rstrip("/")
OUT = args.out
os.makedirs(OUT, exist_ok=True)

report = {"console": [], "pageerrors": [], "failed_requests": [], "checks": {}, "screens": []}


def shot(page, name, full=False):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=full)
    report["screens"].append(name)
    return path


AUTO_DROP = """async ([tol, offset, maxMs]) => {
  const rt = window.__RT__, st = rt.state;
  const t0 = performance.now();
  while (performance.now() - t0 < (maxMs || 12000)) {
    if (st.phase !== 'playing') return st.phase;
    const below = st.blocks.length ? st.blocks[st.blocks.length - 1] : null;
    let target = (below ? below.x : 240) + (offset || 0);
    target = Math.max(76, Math.min(404, target));
    if (Math.abs(st.crane.x - target) <= tol) { rt.drop(); return 'dropped'; }
    await new Promise(r => requestAnimationFrame(r));
  }
  return 'timeout';
}"""


def phase(page):
    return page.evaluate("window.__RT__.state.phase")


def snapshot(page):
    return page.evaluate("""(() => { const s = window.__RT__.state; return {
        phase: s.phase, stage: s.stage, score: s.score, combo: s.combo, beams: s.beams,
        placed: s.blocks.length, blocks: s.blocks.map(b => ({rank: b.rank, name: b.name, x: Math.round(b.x), w: b.w})),
        current: s.current ? {rank: s.current.rank, name: s.current.name} : null,
        stages: s.stages.slice(), phaseTexts: {
          clearHidden: document.querySelector('#screenClear').hidden,
          overHidden: document.querySelector('#screenOver').hidden,
          startHidden: document.querySelector('#screenStart').hidden
        } }; })()""")


def wait_phase(page, want, timeout=15000):
    page.wait_for_function("(w) => window.__RT__.state.phase === w", arg=want, timeout=timeout)


def play_stage(page, per_block_offsets=None, stop_after=None, tol=4):
    """Play until phase becomes clear / over; returns snapshots list."""
    snaps = []
    guard = 0
    while guard < 40:
        guard += 1
        ph = phase(page)
        if ph in ("clear", "over", "topple"):
            break
        if ph == "over-pending" or ph == "clear-pending":
            page.wait_for_timeout(150)
            continue
        if ph == "playing":
            st = snapshot(page)
            idx = st["placed"]
            off = 0
            if per_block_offsets:
                off = per_block_offsets[idx] if idx < len(per_block_offsets) else 0
            page.evaluate(AUTO_DROP, [tol, off, 12000])
            page.wait_for_timeout(420)
            st2 = snapshot(page)
            snaps.append(st2)
            if stop_after is not None and st2["placed"] >= stop_after and st2["phase"] == "playing":
                return snaps
        else:
            page.wait_for_timeout(120)
    return snaps


def attach(page, tag):
    page.on("console", lambda m: report["console"].append({"page": tag, "type": m.type, "text": m.text}) if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: report["pageerrors"].append({"page": tag, "error": str(e)}))
    page.on("requestfailed", lambda r: report["failed_requests"].append({"page": tag, "url": r.url, "failure": r.failure}))
    page.on("response", lambda r: report["failed_requests"].append({"page": tag, "url": r.url, "status": r.status}) if r.status >= 400 else None)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--autoplay-policy=no-user-gesture-required", "--font-render-hinting=none"])
        # ---------------- desktop (ko) ----------------
        ctx = browser.new_context(viewport={"width": 1366, "height": 940}, device_scale_factor=1, locale="ko-KR", accept_downloads=True)
        page = ctx.new_page()
        attach(page, "desktop-ko")
        page.goto(BASE + "/", wait_until="domcontentloaded")
        page.wait_for_function("!document.querySelector('#playBtn').disabled", timeout=15000)
        page.wait_for_timeout(900)
        report["checks"]["title"] = page.title()
        report["checks"]["h1"] = page.inner_text("h1")
        report["checks"]["preHtmlToday"] = page.evaluate("document.querySelectorAll('#todayList li').length")
        report["checks"]["koFooter"] = page.inner_text("footer")
        report["checks"]["koWeekChip"] = page.inner_text("#weekChip")
        report["checks"]["koBomSource"] = page.inner_text("#bomSourceNote")
        report["checks"]["docLinks"] = page.evaluate("Array.from(document.querySelectorAll('a[href*=\"docs.md\"], a[href*=\"api/v2/docs\"]')).map(a => a.href)")
        shot(page, "01_start_ko.png")

        # tutorial (first visit: pressing Start opens the tutorial, finishing it starts the run)
        page.evaluate("window.scrollTo(0, 900)")
        page.wait_for_timeout(150)
        page.click("#playBtn")
        page.wait_for_timeout(300)
        shot(page, "02_tutorial_ko.png")
        report["checks"]["tutTitle"] = page.inner_text("#tutTitle")
        # keys during the tutorial must not scroll the page
        page.evaluate("document.activeElement && document.activeElement.blur && document.activeElement.blur()")
        page.evaluate("window.scrollTo(0, 900)")
        page.wait_for_timeout(120)
        ty0 = page.evaluate("window.scrollY")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Space")
        page.wait_for_timeout(150)
        ty1 = page.evaluate("window.scrollY")
        report["checks"]["tutKeyScrollDelta"] = ty1 - ty0
        # finish the 3 tutorial steps via DOM clicks (no Playwright auto-scroll), last click = 시작! → beginRun
        for _ in range(2):
            page.evaluate("document.querySelector('#tutNext').click()")
            page.wait_for_timeout(120)
        page.evaluate("document.querySelector('#tutNext').click()")
        wait_phase(page, "playing")
        page.wait_for_timeout(1000)
        report["checks"]["afterTutHudTop"] = page.evaluate("Math.round(document.querySelector('.hud').getBoundingClientRect().top)")
        report["checks"]["afterTutScrollY"] = page.evaluate("window.scrollY")
        page.wait_for_timeout(200)
        st = snapshot(page)
        report["checks"]["runStages"] = st["stages"]
        report["checks"]["bomRows"] = page.evaluate("document.querySelectorAll('#bomList .bom-row').length")

        # real input check: keyboard Space drops the block and does not scroll the page
        page.evaluate("document.activeElement && document.activeElement.blur()")
        # wait until the crane is near the plinth centre so the first real keyboard drop lands safely
        page.wait_for_function("window.__RT__.state.phase === 'playing' && Math.abs(window.__RT__.state.crane.x - 240) < 24", timeout=10000)
        sy0 = page.evaluate("window.scrollY")
        page.keyboard.press("Space")
        page.wait_for_timeout(100)
        report["checks"]["spaceStartsDrop"] = phase(page) in ("dropping",)
        for _ in range(3):
            page.keyboard.press("ArrowDown")
            page.keyboard.press("Space")
            page.wait_for_timeout(40)
        page.wait_for_timeout(120)
        sy1 = page.evaluate("window.scrollY")
        report["checks"]["playKeyScrollDelta"] = sy1 - sy0
        page.wait_for_timeout(700)

        # play stage 1 with steady perfects until 4 blocks placed → screenshot mid-play
        play_stage(page, stop_after=4, tol=4)
        page.wait_for_timeout(250)
        shot(page, "03_play_ko.png")
        report["checks"]["midPlay"] = snapshot(page)

        # finish stage 1
        play_stage(page, tol=4)
        page.wait_for_timeout(700)
        report["checks"]["afterStage1"] = snapshot(page)
        report["checks"]["clearText"] = page.inner_text("#clearFacts")
        shot(page, "04_clear_ko.png")

        # share card preview + Web Share button (fallback path in headless Linux)
        try:
            page.wait_for_function("document.querySelector('#sharePreview') && document.querySelector('#sharePreview').complete && document.querySelector('#sharePreview').naturalWidth > 0", timeout=6000)
            report["checks"]["sharePreview"] = page.evaluate("(() => { const i = document.querySelector('#sharePreview'); return { naturalWidth: i.naturalWidth, naturalHeight: i.naturalHeight, srcPrefix: i.src.slice(0, 22), visible: !document.querySelector('#sharePreviewWrap').hidden }; })()")
        except Exception as e:
            report["checks"]["sharePreview"] = "error: " + str(e)[:120]
        report["checks"]["shareBtnVisible"] = page.is_visible("#shareBtn")
        report["checks"]["hasWebShare"] = page.evaluate("typeof navigator.share === 'function'")
        page.click("#shareBtn")
        page.wait_for_timeout(500)
        report["checks"]["shareMsgVisible"] = page.is_visible("#shareMsg")
        report["checks"]["shareMsg"] = page.inner_text("#shareMsg") if page.is_visible("#shareMsg") else ""

        # save poster (download)
        try:
            with page.expect_download(timeout=8000) as dl:
                page.click("#saveBtnClear")
            dl.value.save_as(os.path.join(OUT, "poster_sample.png"))
            report["checks"]["posterDownloaded"] = os.path.getsize(os.path.join(OUT, "poster_sample.png")) > 5000
        except Exception as e:
            report["checks"]["posterDownloaded"] = "error: " + str(e)[:120]

        # stage 2 & 3
        page.click("#nextBtn")
        wait_phase(page, "playing")
        page.wait_for_timeout(200)
        play_stage(page, tol=4)
        page.wait_for_timeout(600)
        shot(page, "05_clear2_ko.png")
        page.click("#nextBtn")
        wait_phase(page, "playing")
        page.wait_for_timeout(200)
        play_stage(page, tol=4)
        page.wait_for_timeout(800)
        report["checks"]["final"] = snapshot(page)
        report["checks"]["finalStats"] = page.inner_text("#clearStats")
        report["checks"]["finalSharePreview"] = page.evaluate("(() => { const i = document.querySelector('#sharePreview'); return { naturalWidth: i.naturalWidth, naturalHeight: i.naturalHeight }; })()")
        shot(page, "06_final_ko.png")
        page.evaluate("var sc = document.querySelector('#screenClear'); sc.scrollTop = sc.scrollHeight;")
        page.wait_for_timeout(150)
        shot(page, "06b_final_share_ko.png")

        # copy result
        page.click("#copyBtnFinal")
        page.wait_for_timeout(300)
        report["checks"]["copyLabel"] = page.inner_text("#copyBtnFinal")

        # ---------------- game over by misses ----------------
        page.click("#againBtnFinal")
        wait_phase(page, "playing")
        page.wait_for_timeout(200)
        # drop when crane is far from the target (offset +200 unreachable → crane never aligned; so drop at extreme)
        for i in range(3):
            page.evaluate("""async () => { const rt = window.__RT__, st = rt.state;
                while (Math.abs(st.crane.x - 240) < 120) { await new Promise(r => requestAnimationFrame(r)); }
                rt.drop(); }""")
            page.wait_for_timeout(900)
        page.wait_for_timeout(900)
        report["checks"]["overAfterMisses"] = snapshot(page)
        report["checks"]["overTitle"] = page.inner_text("#overTitle")
        shot(page, "07_over_miss_ko.png")

        # ---------------- game over by topple ----------------
        page.click("#retryBtn")
        wait_phase(page, "playing")
        page.wait_for_timeout(200)
        # stack progressively off-centre to push the center of mass past the limit
        offs = [0, 40, 40, 40, 40, 40, 40, 40]
        play_stage(page, per_block_offsets=offs, tol=5)
        page.wait_for_timeout(1300)
        st = snapshot(page)
        report["checks"]["topple"] = {"phase": st["phase"], "placed": [b["x"] for b in st["blocks"]], "title": page.inner_text("#overTitle") if st["phaseTexts"]["overHidden"] is False else None}
        shot(page, "08_over_topple_ko.png")
        ctx.close()

        # ---------------- static pages ----------------
        ctx = browser.new_context(viewport={"width": 1366, "height": 940}, locale="ko-KR")
        page = ctx.new_page()
        attach(page, "static-ko")
        page.goto(BASE + "/c/services-restaurant-brands.html", wait_until="load")
        page.wait_for_timeout(500)
        report["checks"]["catTitle"] = page.inner_text("h1")
        shot(page, "09_category_ko.png")
        q = page.get_attribute("a.btn-primary", "href")
        report["checks"]["catPlayHref"] = q
        ent_href = page.get_attribute("table.sheet tbody a", "href")
        page.goto(urllib.parse.urljoin(BASE + "/c/", ent_href), wait_until="load")
        page.wait_for_timeout(300)
        report["checks"]["entityH1"] = page.inner_text("h1")
        page.goto(BASE + "/q/restaurant-brands-best-general.html", wait_until="load")
        page.wait_for_timeout(300)
        report["checks"]["questionH1"] = page.inner_text("h1")
        # deep link ?c=
        page.goto(BASE + "/?c=software-entertainment-videostreaming", wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        report["checks"]["deepLink"] = snapshot(page)["stages"]
        page.wait_for_timeout(600)
        shot(page, "10_deeplink_play_ko.png")
        ctx.close()

        # ---------------- mobile (ko) ----------------
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('rt_tut_v1','1')}catch(e){}")
        page = ctx.new_page()
        attach(page, "mobile-ko")
        page.goto(BASE + "/", wait_until="domcontentloaded")
        page.wait_for_function("!document.querySelector('#playBtn').disabled", timeout=15000)
        page.wait_for_timeout(800)
        report["checks"]["mobileOverflow"] = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        shot(page, "11_mobile_start_ko.png")
        page.tap("#playBtn")
        wait_phase(page, "playing")
        page.wait_for_timeout(400)
        # real tap on canvas drops
        box = page.locator("#game").bounding_box()
        page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.wait_for_timeout(150)
        report["checks"]["mobileTapDrops"] = phase(page) in ("dropping",)
        page.wait_for_timeout(900)
        play_stage(page, stop_after=3, tol=5)
        page.wait_for_timeout(300)
        report["checks"]["mobileOverflowPlay"] = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        shot(page, "12_mobile_play_ko.png")
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(300)
        shot(page, "13_mobile_bom_ko.png")
        ctx.close()

        # ---------------- desktop English ----------------
        ctx = browser.new_context(viewport={"width": 1366, "height": 940}, locale="en-US")
        ctx.add_init_script("try{localStorage.setItem('rt_tut_v1','1')}catch(e){}")
        page = ctx.new_page()
        attach(page, "desktop-en")
        page.goto(BASE + "/en/", wait_until="domcontentloaded")
        page.wait_for_function("!document.querySelector('#playBtn').disabled", timeout=15000)
        page.wait_for_timeout(900)
        report["checks"]["enTitle"] = page.title()
        report["checks"]["enH1"] = page.inner_text("h1")
        report["checks"]["enFooter"] = page.inner_text("footer")
        report["checks"]["enWeekChip"] = page.inner_text("#weekChip")
        report["checks"]["enBomSource"] = page.inner_text("#bomSourceNote")
        report["checks"]["enOgImage"] = page.get_attribute('meta[property="og:image"]', "content")
        report["checks"]["enHasKoreanSourceWord"] = "출처" in page.inner_text("body")
        shot(page, "14_start_en.png")
        page.click("#playBtn")
        wait_phase(page, "playing")
        page.wait_for_timeout(300)
        play_stage(page, stop_after=4, tol=4)
        page.wait_for_timeout(250)
        shot(page, "15_play_en.png")
        play_stage(page, tol=4)
        page.wait_for_timeout(700)
        report["checks"]["enClear"] = page.inner_text("#clearFacts")
        shot(page, "16_clear_en.png")
        page.goto(BASE + "/en/c/software-creative-uidesign.html", wait_until="load")
        page.wait_for_timeout(400)
        report["checks"]["enCategoryHasKoreanSourceWord"] = "출처" in page.inner_text("body")
        report["checks"]["enCategoryOg"] = page.get_attribute('meta[property="og:image"]', "content")
        shot(page, "17_category_en.png")
        ctx.close()

        browser.close()

    report["console_errors"] = [c for c in report["console"] if c["type"] == "error"]
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps({"screens": len(report["screens"]), "pageerrors": report["pageerrors"], "console_errors": report["console_errors"],
                      "failed_requests": report["failed_requests"], "checks": list(report["checks"].keys())}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
