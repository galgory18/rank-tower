/* ==========================================================================
   RANK TOWER — game client
   Builds a tower from the top-8 of a GenRank.com index (rank #8 at the bottom
   up to #1 on the crown). Block widths are the real GenRank scores; the tower
   topples when the stacked blocks' center of mass leaves the plinth.
   Data: GenRank API v2 snapshot (see data/snapshot.json / README).
   ========================================================================== */
(function () {
  "use strict";

  var body = document.body;
  var BASE = body.dataset.base || "";         // "" at site root, "../" inside /en/
  var LANGDIR = body.dataset.langdir || "";   // "" for ko, "en/" for en
  var LANG = body.dataset.lang || "ko";
  var I18N = window.RT_I18N.make(LANG);
  var t = I18N.t;
  var Snd = window.RT_AUDIO;

  var GENRANK = "https://www.genrank.com";
  var W = 480, H = 720;
  var GROUND_Y = 668, BASE_Y = 652, PLINTH_X = 60, PLINTH_W = 360, PLINTH_CX = 240;
  var BLOCK_H = 46, HANG_Y = 116, RAIL_Y = 88, CRANE_MIN = 76, CRANE_MAX = 404;
  var COM_LIMIT = 96;
  var BODY_FONT = '"Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
  var MONO_FONT = '"IBM Plex Mono", ui-monospace, Menlo, Consolas, monospace';
  var DISPLAY_FONT = '"Black Han Sans", "Archivo Black", "Noto Sans KR", sans-serif';

  var RANK_STYLE = {
    1: { bg: "#c43f1e", fg: "#fff8e8" },
    2: { bg: "#d4741c", fg: "#fff8e8" },
    3: { bg: "#d99a1e", fg: "#1d1b17" },
    4: { bg: "#c99a2e", fg: "#1d1b17" },
    5: { bg: "#e0b143", fg: "#1d1b17" },
    6: { bg: "#2c7a73", fg: "#fff8e8" },
    7: { bg: "#35857c", fg: "#fff8e8" },
    8: { bg: "#3e9085", fg: "#fff8e8" }
  };
  var CONFETTI_COLORS = ["#c43f1e", "#d99a1e", "#1f6e68", "#1d1b17", "#fff8e8", "#d4741c"];

  /* ---------- DOM helpers ---------- */
  function $(sel) { return document.querySelector(sel); }
  function $all(sel) { return Array.prototype.slice.call(document.querySelectorAll(sel)); }
  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html !== undefined) e.innerHTML = html; return e; }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function fmt(n) { return Math.round(n).toLocaleString(LANG === "ko" ? "ko-KR" : "en-US"); }
  function fmtScore(n) { return Number(n).toFixed(1); }

  var dom = {
    canvas: $("#game"), playFrame: $(".play-frame"), playArea: $(".play-area"),
    playCol: $(".play-col"), hud: $(".hud"),
    hudStage: $("#hudStage"), hudScore: $("#hudScore"), hudCombo: $("#hudCombo"), hudBeams: $("#hudBeams"),
    hudComboCell: $("#hudComboCell"),
    screenStart: $("#screenStart"), screenClear: $("#screenClear"), screenOver: $("#screenOver"), screenTut: $("#screenTut"),
    todayCard: $("#todayCard"), todayList: $("#todayList"), modeDaily: $("#modeDaily"), modeFree: $("#modeFree"),
    chips: $("#chips"), chipsWrap: $("#chipsWrap"), playBtn: $("#playBtn"), tutBtn: $("#tutBtn"),
    modeHint: $("#modeHint"), startFoot: $("#startFoot"),
    bomTitle: $("#bomTitle"), bomMeta: $("#bomMeta"), bomList: $("#bomList"), bomQuestions: $("#bomQuestions"),
    bomQuestionsWrap: $("#bomQuestionsWrap"), bomSourceNote: $("#bomSourceNote"),
    toast: $("#toast"), muteBtn: $("#muteBtn"),
    loadState: $("#loadState"), loadMsg: $("#loadMsg"), loadRetry: $("#loadRetry"), loadBody: $("#loadBody"),
    liveNote: $("#liveNote"),
    // clear screen
    clearStamp: $("#clearStamp"), clearTitle: $("#clearTitle"), clearSub: $("#clearSub"), clearFacts: $("#clearFacts"),
    clearBonus: $("#clearBonus"), nextBtn: $("#nextBtn"), saveBtnClear: $("#saveBtnClear"), clearSource: $("#clearSource"),
    clearStats: $("#clearStats"), clearActionsFinal: $("#clearActionsFinal"), copyBtnFinal: $("#copyBtnFinal"), againBtnFinal: $("#againBtnFinal"),
    shareBtn: $("#shareBtn"), sharePreview: $("#sharePreview"), sharePreviewWrap: $("#sharePreviewWrap"), shareMsg: $("#shareMsg"),
    // over screen
    overTitle: $("#overTitle"), overBody: $("#overBody"), overStats: $("#overStats"), overReached: $("#overReached"),
    retryBtn: $("#retryBtn"), homeBtn: $("#homeBtn"),
    // tutorial
    tutArt: $("#tutArt"), tutStep: $("#tutStep"), tutTitle: $("#tutTitle"), tutBody: $("#tutBody"),
    tutDots: $("#tutDots"), tutNext: $("#tutNext"), tutSkip: $("#tutSkip")
  };

  /* ---------- state ---------- */
  var S = {
    snap: null, L: null, cats: {}, pool: [], roots: [],
    todayKeys: [], selectedKeys: [], stages: [], mode: "daily",
    stage: 0, blocks: [], blockIndex: 0, current: null, phase: "start",
    crane: { x: 150, dir: 1, speed: 150 },
    falling: null, debris: [], particles: [], floats: [], stamp: null,
    score: 0, combo: 0, bestCombo: 0, beams: 3, placedBlocks: 0, stageScore: 0,
    tilt: 0, targetTilt: 0, shake: 0, time: 0, lastTs: 0, raf: 0,
    runStart: 0, runTime: 0, maxRankReached: 8, source: "snapshot", live: false,
    genAt: "", genAtShort: "", metaSource: "",
    tutorialPending: false, busy: false
  };

  var best = { score: 0, combo: 0 };
  try { best = JSON.parse(localStorage.getItem("rt_best_v1") || "{}"); best.score = best.score || 0; best.combo = best.combo || 0; } catch (e) {}

  /* ---------- data loading ---------- */
  function fetchJSON(url, ms) {
    return new Promise(function (resolve, reject) {
      var ctl = typeof AbortController !== "undefined" ? new AbortController() : null;
      var done = false;
      var timer = setTimeout(function () { if (!done) { done = true; if (ctl) ctl.abort(); reject(new Error("timeout")); } }, ms || 8000);
      fetch(url, { signal: ctl ? ctl.signal : undefined, cache: "no-store" }).then(function (r) {
        if (!r.ok) throw new Error("http " + r.status);
        return r.json();
      }).then(function (j) { if (!done) { done = true; clearTimeout(timer); resolve(j); } })
        .catch(function (e) { if (!done) { done = true; clearTimeout(timer); reject(e); } });
    });
  }

  function kstFromIso(iso) {
    if (!iso) return "";
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "";
    return new Date(d.getTime() + 9 * 3600 * 1000).toISOString().slice(0, 16).replace("T", " ");
  }

  function normalizeSnapshot(snap, live) {
    if (!snap || !snap.langs) throw new Error("bad snapshot");
    var L = snap.langs[LANG] || snap.langs.ko;
    if (!L) throw new Error("no language data");
    S.snap = snap; S.L = L; S.cats = L.categories || {};
    var meta = snap.meta || {};
    S.metaSource = meta.source || "";
    S.genAtShort = kstFromIso(meta.generated_at || "");
    S.genAt = S.genAtShort ? S.genAtShort + " KST" : "—";
    S.live = !!(meta.source === "genrank-api-v2");
    S.source = S.live ? "api" : "snapshot";
    S.pool = (L.order || Object.keys(S.cats)).filter(function (k) {
      var c = S.cats[k]; return c && c.rankings && c.rankings.length >= 8 && c.week;
    });
    var counts = {};
    S.pool.forEach(function (k) { var r = S.cats[k].root || "other"; counts[r] = (counts[r] || 0) + 1; });
    S.roots = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a]; });
    return snap;
  }

  function showLoadError(err) {
    if (dom.loadState) {
      dom.loadState.hidden = false;
      if (dom.loadMsg) dom.loadMsg.textContent = t("error.load");
      if (dom.loadBody) dom.loadBody.textContent = t("error.loadBody") + (err ? " (" + err.message + ")" : "");
    }
    if (dom.playBtn) dom.playBtn.disabled = true;
  }

  function loadData() {
    if (dom.loadState) dom.loadState.hidden = false;
    if (dom.loadMsg) dom.loadMsg.textContent = t("note.loading");
    if (dom.loadBody) dom.loadBody.textContent = "";
    if (dom.loadRetry) dom.loadRetry.hidden = true;
    var slowTimer = setTimeout(function () { if (dom.loadMsg) dom.loadMsg.textContent = t("note.slow"); }, 3500);

    // 1) live proxy (/api/genrank/snapshot) when the site is served with the Worker / dev server, 2) saved snapshot.
    var useProxy = body.dataset.proxy === "1";
    var p = useProxy ? fetchJSON("/api/genrank/snapshot?language=" + LANG, 4500) : Promise.reject(new Error("proxy off"));
    p.then(function (live) { clearTimeout(slowTimer); return normalizeSnapshot(live, true); })
      .catch(function () {
        return fetchJSON(BASE + "data/snapshot.json", 9000).then(function (s) {
          clearTimeout(slowTimer);
          var n = normalizeSnapshot(s, false);
          if (dom.liveNote && useProxy) { dom.liveNote.hidden = false; dom.liveNote.textContent = t("note.fallback"); }
          return n;
        });
      })
      .then(function () {
        if (dom.loadState) dom.loadState.hidden = true;
        if (dom.playBtn) dom.playBtn.disabled = false;
        onDataReady();
      })
      .catch(function (err) { clearTimeout(slowTimer); showLoadError(err); if (dom.loadRetry) dom.loadRetry.hidden = false; });
  }

  /* ---------- seeded random ---------- */
  function hashStr(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function mulberry32(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var tt = Math.imul(a ^ a >>> 15, 1 | a); tt = tt + Math.imul(tt ^ tt >>> 7, 61 | tt) ^ tt; return ((tt ^ tt >>> 14) >>> 0) / 4294967296; }; }
  function shuffle(arr, rnd) { var a = arr.slice(); for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(rnd() * (i + 1)); var x = a[i]; a[i] = a[j]; a[j] = x; } return a; }
  function kstDate() { return new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10); }

  function pickDailyKeys() {
    var seed = (S.L.week || "") + "|" + kstDate() + "|" + LANG;
    var rnd = mulberry32(hashStr(seed));
    var shuffled = shuffle(S.pool, rnd);
    var out = [], roots = {};
    for (var i = 0; i < shuffled.length && out.length < 3; i++) {
      var r = S.cats[shuffled[i]].root;
      if (out.length < 2 && roots[r]) continue;
      roots[r] = true; out.push(shuffled[i]);
    }
    for (var j = 0; j < shuffled.length && out.length < 3; j++) if (out.indexOf(shuffled[j]) < 0) out.push(shuffled[j]);
    return out;
  }

  function pickFreeKeys() {
    var rnd = mulberry32(hashStr(kstDate() + "|" + Date.now() + "|" + LANG));
    var chosenRoots = $all(".chip-toggle[aria-pressed='true']").map(function (b) { return b.dataset.root; });
    var cands = S.pool.filter(function (k) { return !chosenRoots.length || chosenRoots.indexOf(S.cats[k].root) >= 0; });
    var shuffled = shuffle(cands.length ? cands : S.pool, rnd);
    var out = [];
    for (var i = 0; i < shuffled.length && out.length < 3; i++) {
      var r = S.cats[shuffled[i]].root;
      var dupRoot = out.some(function (k) { return S.cats[k].root === r; });
      if (dupRoot && out.length < 2 && cands.length >= 3) continue;
      out.push(shuffled[i]);
    }
    for (var j = 0; j < shuffled.length && out.length < 3; j++) if (out.indexOf(shuffled[j]) < 0) out.push(shuffled[j]);
    if (out.length < 3) { var rest = S.pool.filter(function (k) { return out.indexOf(k) < 0; }); out = out.concat(rest).slice(0, 3); }
    return out;
  }

  /* ---------- start screen rendering ---------- */
  function renderStart() {
    // week + snapshot chip
    var wc = $("#weekChip");
    if (wc) wc.textContent = t("week.chip", { week: S.L.week || "—", built: S.genAtShort || "—" });
    var wk = $("#weekChip"); if (wk) wk.hidden = !S.L.week;
    if (dom.startFoot) dom.startFoot.innerHTML = "<span>" + esc(t("best", { score: fmt(best.score) })) + "</span><span>" + esc(t("start.source", { built: S.genAtShort || "—" })) + "</span>";

    S.todayKeys = pickDailyKeys();
    renderTodayList();

    // chips
    if (dom.chips) {
      dom.chips.innerHTML = "";
      S.roots.forEach(function (root) {
        var b = el("button", "chip-toggle");
        b.type = "button"; b.dataset.root = root;
        b.setAttribute("aria-pressed", "false");
        b.textContent = t("roots." + root);
        b.addEventListener("click", function () {
          var on = b.getAttribute("aria-pressed") === "true";
          b.setAttribute("aria-pressed", on ? "false" : "true");
          Snd.click();
        });
        dom.chips.appendChild(b);
      });
    }
    setMode("daily", true);
  }

  function renderTodayList() {
    if (!dom.todayList) return;
    dom.todayList.innerHTML = "";
    S.todayKeys.forEach(function (key, i) {
      var c = S.cats[key]; if (!c) return;
      var li = el("li");
      li.innerHTML = '<span class="n">0' + (i + 1) + '</span><span>' + esc(c.name) + '</span><span class="top1">' + esc(t("top1", { name: c.rankings[0].name })) + ' · ' + fmtScore(c.rankings[0].score) + '</span>';
      dom.todayList.appendChild(li);
    });
  }

  function setMode(mode, silent) {
    S.mode = mode;
    if (dom.modeDaily) dom.modeDaily.setAttribute("aria-pressed", mode === "daily" ? "true" : "false");
    if (dom.modeFree) dom.modeFree.setAttribute("aria-pressed", mode === "free" ? "true" : "false");
    if (dom.chipsWrap) dom.chipsWrap.hidden = mode !== "free";
    if (dom.modeHint) dom.modeHint.textContent = mode === "daily" ? t("mode.dailyHint", { week: S.L.week || "—" }) : t("mode.freeHint");
    if (!silent) Snd.click();
  }

  /* ---------- run / stage setup ---------- */
  function blurFocus() {
    try {
      var el = document.activeElement;
      if (el && el !== document.body && el.blur) el.blur();
    } catch (e) {}
  }

  function scrollToBoard() {
    var target = dom.hud || dom.playFrame;
    if (!target || !target.scrollIntoView) return;
    var reduce = false;
    try { reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) {}
    try { target.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" }); }
    catch (e) { try { target.scrollIntoView(true); } catch (e2) {} }
  }

  function beginRun(forcedKeys) {
    Snd.resume(); Snd.start();
    var keys = forcedKeys && forcedKeys.length ? forcedKeys.slice() : (S.mode === "daily" ? pickDailyKeys() : pickFreeKeys());
    if (!keys.length) return;
    while (keys.length < 3) { var extra = S.pool.filter(function (k) { return keys.indexOf(k) < 0; }); if (!extra.length) break; keys.push(extra[Math.floor(Math.random() * extra.length)]); }
    S.stages = keys.slice(0, 3);
    S.stage = 0; S.score = 0; S.bestCombo = 0; S.beams = 3; S.placedBlocks = 0;
    S.phase = "playing"; S.debris = []; S.particles = []; S.floats = []; S.stamp = null;
    S.runStart = performance.now();
    dom.screenStart.hidden = true; dom.screenClear.hidden = true; dom.screenOver.hidden = true; dom.screenTut.hidden = true;
    setupStage();
    updateHud();
    blurFocus();
    if (!S.raf) { S.lastTs = 0; S.raf = requestAnimationFrame(loop); }
    if (typeof requestAnimationFrame !== "undefined") requestAnimationFrame(scrollToBoard); else scrollToBoard();
  }

  function stageCategory() { return S.cats[S.stages[S.stage]]; }

  function setupStage() {
    var cat = stageCategory();
    var top = cat.rankings.slice(0, 8);
    var max = top[0].score;
    S.blocks = [];
    S.blockIndex = 0;
    S.combo = 0; S.stageScore = 0; S.falling = null; S.debris = []; S.particles = []; S.floats = []; S.stamp = null;
    S.tilt = 0; S.targetTilt = 0; S.shake = 0;
    S.blockOrder = top.slice().sort(function (a, b) { return b.rank - a.rank; }).map(function (r) {
      var w = Math.round(96 + 156 * Math.pow(Math.max(0, r.score) / max, 1.2));
      var st = RANK_STYLE[r.rank] || RANK_STYLE[8];
      return { rank: r.rank, name: r.name, score: r.score, slug: r.slug, href: r.href, w: Math.min(w, 252), bg: st.bg, fg: st.fg };
    });
    S.crane.x = S.blockIndex % 2 === 0 ? 150 : 330;
    S.crane.dir = S.crane.x < PLINTH_CX ? 1 : -1;
    S.crane.speed = 148 + S.stage * 26;
    S.current = S.blockOrder[0];
    S.phase = "playing";
    S.maxRankReached = 8;
    renderBom(cat);
    renderGuide(cat);
    updateHud();
  }

  /* ---------- BOM / side panel ---------- */
  function renderGuide(cat) {
    var g = $("#guide"); if (!g) return;
    g.textContent = cat ? cat.name : "";
  }

  function entityStaticUrl(slug) { return BASE + LANGDIR + "e/" + encodeURIComponent(slug) + ".html"; }
  function categoryStaticUrl(key) { return BASE + LANGDIR + "c/" + key + ".html"; }
  function categorySourceUrl(cat) { return GENRANK + cat.href; }
  function entitySourceUrl(r) { return GENRANK + r.href; }

  function deltaHtml(rank, prev) {
    if (prev === null || prev === undefined) return '<span class="dl">·</span>';
    if (prev > rank) return '<span class="dl up" aria-label="up ' + (prev - rank) + '">▲' + (prev - rank) + '</span>';
    if (prev < rank) return '<span class="dl dn" aria-label="down ' + (rank - prev) + '">▼' + (rank - prev) + '</span>';
    return '<span class="dl">–</span>';
  }

  function renderBom(cat) {
    if (!dom.bomTitle || !cat) return;
    dom.bomTitle.textContent = cat.name;
    dom.bomMeta.innerHTML = esc(t("bom.meta", { week: cat.week || "—", edition: cat.edition || "—", brands: fmt(cat.brands || 0), n: 8 })) +
      ' · <a href="' + esc(categorySourceUrl(cat)) + '" target="_blank" rel="noopener">' + esc(t("play.source")) + "</a>";
    dom.bomList.innerHTML = "";
    cat.rankings.slice(0, 8).forEach(function (r) {
      var st = RANK_STYLE[r.rank] || RANK_STYLE[8];
      var li = el("li", "bom-row");
      li.dataset.rank = r.rank;
      li.innerHTML = '<span class="rk">' + r.rank + '</span>' +
        '<span class="sw" style="background:' + st.bg + '"></span>' +
        '<span class="nm"><a href="' + esc(entityStaticUrl(r.slug)) + '" style="color:inherit;text-decoration:none">' + esc(r.name) + '</a></span>' +
        '<span class="sc">' + fmtScore(r.score) + '</span>' + deltaHtml(r.rank, r.previous_rank) +
        '<a class="ext" href="' + esc(entitySourceUrl(r)) + '" target="_blank" rel="noopener" aria-label="GenRank.com">↗</a>';
      dom.bomList.appendChild(li);
    });
    var qs = cat.questions || [];
    if (qs.length) {
      dom.bomQuestionsWrap.hidden = false;
      dom.bomQuestions.innerHTML = "";
      qs.slice(0, 6).forEach(function (q) {
        var li = el("li");
        var href = BASE + LANGDIR + "q/" + encodeURIComponent(q.slug) + ".html";
        li.innerHTML = '<a href="' + esc(href) + '">' + esc(q.text || q.slug) + '</a>';
        dom.bomQuestions.appendChild(li);
      });
    } else if (dom.bomQuestionsWrap) {
      dom.bomQuestionsWrap.hidden = true;
    }
    if (dom.bomSourceNote) dom.bomSourceNote.innerHTML = t("bom.source", { week: cat.week || S.L.week || "—", generated: S.genAt || "—" });
  }

  function markBomProgress() {
    if (!dom.bomList) return;
    var placedRanks = {};
    S.blocks.forEach(function (b) { placedRanks[b.rank] = true; });
    Array.prototype.forEach.call(dom.bomList.querySelectorAll(".bom-row"), function (row) {
      var rk = Number(row.dataset.rank);
      row.classList.toggle("used", !!placedRanks[rk]);
      row.classList.toggle("current", !!(S.current && S.current.rank === rk));
    });
    // draw the current row to the top? no — keep stable order.
  }

  function updateHud() {
    var cat = S.stages.length ? stageCategory() : null;
    if (dom.hudStage) dom.hudStage.textContent = t("hud.stageOf", { a: Math.min(S.stage + 1, S.stages.length || 3), b: S.stages.length || 3 });
    if (dom.hudScore) dom.hudScore.textContent = fmt(S.score);
    if (dom.hudCombo) dom.hudCombo.textContent = "×" + S.combo;
    if (dom.hudComboCell) dom.hudComboCell.classList.toggle("hot", S.combo >= 3);
    if (dom.hudBeams) {
      dom.hudBeams.innerHTML = "";
      for (var i = 0; i < 3; i++) { var b = el("span", "beam" + (i < S.beams ? "" : " off")); dom.hudBeams.appendChild(b); }
    }
    var guide = $("#guide"); if (guide) guide.textContent = cat ? cat.name : "";
  }

  function toast(msg) {
    if (!dom.toast) return;
    dom.toast.textContent = msg;
    dom.toast.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { dom.toast.classList.remove("show"); }, 1500);
  }

  /* ---------- canvas / drawing ---------- */
  var c2d = dom.canvas ? dom.canvas.getContext("2d") : null;
  function resizeCanvas() {
    if (!dom.canvas) return;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    dom.canvas.width = Math.round(W * dpr);
    dom.canvas.height = Math.round(H * dpr);
    if (c2d) c2d.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function roundRect(c, x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    c.beginPath();
    c.moveTo(x + r, y); c.lineTo(x + w - r, y); c.quadraticCurveTo(x + w, y, x + w, y + r);
    c.lineTo(x + w, y + h - r); c.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    c.lineTo(x + r, y + h); c.quadraticCurveTo(x, y + h, x, y + h - r);
    c.lineTo(x, y + r); c.quadraticCurveTo(x, y, x + r, y); c.closePath();
  }

  function wrapName(c, text, maxW, sc) {
    var sizes = [15, 14, 13, 12.5, 12, 11.5, 11, 10.5, 10];
    var i, sz;
    for (i = 0; i < sizes.length; i++) {
      sz = sizes[i]; c.font = "700 " + (sz * sc) + "px " + BODY_FONT;
      if (c.measureText(text).width <= maxW) return { lines: [text], size: sz };
    }
    var words = text.split(/\s+/);
    for (sz = 13; sz >= 9.5; sz -= 0.5) {
      c.font = "700 " + (sz * sc) + "px " + BODY_FONT;
      var lines = [], cur = "";
      for (i = 0; i < words.length; i++) {
        var cand = cur ? cur + " " + words[i] : words[i];
        if (c.measureText(cand).width <= maxW || !cur) cur = cand;
        else { lines.push(cur); cur = words[i]; }
      }
      if (cur) lines.push(cur);
      var tooWide = lines.some(function (l) { return c.measureText(l).width > maxW; });
      if (!tooWide && lines.length <= 2) return { lines: lines, size: sz };
      if (tooWide && words.length === 1) {
        var chars = text.split(""), ln = [], cc = "";
        for (i = 0; i < chars.length; i++) {
          if (c.measureText(cc + chars[i]).width <= maxW || !cc) cc += chars[i];
          else { ln.push(cc); cc = chars[i]; }
        }
        if (cc) ln.push(cc);
        if (ln.length <= 2) return { lines: ln, size: sz };
      }
    }
    c.font = "700 " + (10 * sc) + "px " + BODY_FONT;
    var cut = text;
    while (cut.length > 1 && c.measureText(cut + "…").width > maxW) cut = cut.slice(0, -1);
    return { lines: [cut + "…"], size: 10 };
  }

  function drawCrown(c, cx, y, sc) {
    c.save();
    c.fillStyle = "#d99a1e"; c.strokeStyle = "#1d1b17"; c.lineWidth = 2.4 * sc; c.lineJoin = "round";
    c.beginPath();
    c.moveTo(cx - 15 * sc, y); c.lineTo(cx - 18 * sc, y - 13 * sc); c.lineTo(cx - 7 * sc, y - 6 * sc);
    c.lineTo(cx, y - 17 * sc); c.lineTo(cx + 7 * sc, y - 6 * sc); c.lineTo(cx + 18 * sc, y - 13 * sc); c.lineTo(cx + 15 * sc, y);
    c.closePath(); c.fill(); c.stroke();
    c.restore();
  }

  function drawBlock(c, x, y, w, h, blk, opt) {
    opt = opt || {};
    var sc = opt.scale || 1;
    c.save();
    if (opt.alpha !== undefined) c.globalAlpha = opt.alpha;
    if (opt.rot) { c.translate(x + w / 2, y + h / 2); c.rotate(opt.rot); c.translate(-(x + w / 2), -(y + h / 2)); }
    // hard shadow
    c.fillStyle = "rgba(29,27,23,0.22)";
    roundRect(c, x + 4 * sc, y + 4 * sc, w, h, 5 * sc); c.fill();
    // body
    c.fillStyle = blk.bg; roundRect(c, x, y, w, h, 5 * sc); c.fill();
    c.lineWidth = 3 * sc; c.strokeStyle = "#1d1b17"; c.stroke();
    // top highlight (print feel)
    c.strokeStyle = "rgba(255,248,232,0.38)"; c.lineWidth = 1.5 * sc;
    c.beginPath(); c.moveTo(x + 7 * sc, y + 4 * sc); c.lineTo(x + w - 7 * sc, y + 4 * sc); c.stroke();
    // rank badge
    var bs = 24 * sc, bx = x + 8 * sc, by = y + (h - bs) / 2;
    c.fillStyle = "#fff8e8"; roundRect(c, bx, by, bs, bs, 3 * sc); c.fill();
    c.strokeStyle = "#1d1b17"; c.lineWidth = 2 * sc; c.stroke();
    c.fillStyle = "#1d1b17"; c.font = "700 " + (14 * sc) + "px " + MONO_FONT; c.textAlign = "center"; c.textBaseline = "middle";
    c.fillText(String(blk.rank), bx + bs / 2, by + bs / 2 + 1 * sc);
    // name
    var tx = bx + bs + 7 * sc, maxW = (x + w - 7 * sc) - tx;
    if (maxW > 20 * sc) {
      var fit = wrapName(c, blk.name, maxW, sc);
      c.font = "700 " + (fit.size * sc) + "px " + BODY_FONT; c.fillStyle = blk.fg; c.textAlign = "left"; c.textBaseline = "middle";
      var lh = fit.size * sc * 1.18;
      var ty = y + h / 2 - (fit.lines.length - 1) * lh / 2 + 1 * sc;
      for (var i = 0; i < fit.lines.length; i++) c.fillText(fit.lines[i], tx, ty + i * lh);
    }
    // score
    if (opt.score !== false && w >= 138 * sc) {
      c.font = "600 " + (9.5 * sc) + "px " + MONO_FONT; c.textAlign = "right"; c.textBaseline = "bottom";
      c.fillStyle = blk.fg; c.globalAlpha = (opt.alpha !== undefined ? opt.alpha : 1) * 0.8;
      c.fillText(fmtScore(blk.score), x + w - 7 * sc, y + h - 5 * sc);
    }
    if (blk.rank === 1 && opt.crown !== false) drawCrown(c, x + w / 2, y - 4 * sc, sc);
    c.restore();
  }

  function currentCom() {
    if (!S.blocks.length) return PLINTH_CX;
    var sw = 0, sx = 0;
    S.blocks.forEach(function (b) { sw += b.w; sx += b.x * b.w; });
    return sx / sw;
  }

  function landingTop() { return BASE_Y - BLOCK_H * (S.blocks.length + 1); }
  function belowBlock() { return S.blocks.length ? S.blocks[S.blocks.length - 1] : null; }
  function wouldLand(bx, w) {
    var below = belowBlock();
    if (!below) {
      return (bx - w / 2 >= PLINTH_X + 6) && (bx + w / 2 <= PLINTH_X + PLINTH_W - 6);
    }
    var l1 = bx - w / 2, r1 = bx + w / 2, l2 = below.x - below.w / 2, r2 = below.x + below.w / 2;
    var ov = Math.max(0, Math.min(r1, r2) - Math.max(l1, l2));
    return ov >= Math.max(18, 0.3 * Math.min(w, below.w));
  }

  function drawScene(c) {
    // background
    c.fillStyle = "#e9dcc2"; c.fillRect(0, 0, W, H);
    c.strokeStyle = "rgba(29,27,23,0.055)"; c.lineWidth = 1;
    for (var gx = 24; gx < W; gx += 24) { c.beginPath(); c.moveTo(gx + 0.5, 0); c.lineTo(gx + 0.5, H); c.stroke(); }
    for (var gy = 24; gy < H; gy += 24) { c.beginPath(); c.moveTo(0, gy + 0.5); c.lineTo(W, gy + 0.5); c.stroke(); }
    // ruler ticks (top + left)
    c.strokeStyle = "rgba(29,27,23,0.4)"; c.lineWidth = 1.5;
    for (var rxp = 20; rxp < W; rxp += 20) { var long = rxp % 100 === 0; c.beginPath(); c.moveTo(rxp + 0.5, 0); c.lineTo(rxp + 0.5, long ? 14 : 8); c.stroke(); }
    for (var ryp = 20; ryp < H; ryp += 20) { var l2 = ryp % 100 === 0; c.beginPath(); c.moveTo(0, ryp + 0.5); c.lineTo(l2 ? 14 : 8, ryp + 0.5); c.stroke(); }
    // ground
    c.fillStyle = "#dccdb0"; c.fillRect(0, GROUND_Y, W, H - GROUND_Y);
    c.strokeStyle = "#1d1b17"; c.lineWidth = 2; c.beginPath(); c.moveTo(0, GROUND_Y); c.lineTo(W, GROUND_Y); c.stroke();
    c.strokeStyle = "rgba(29,27,23,0.25)"; c.lineWidth = 1;
    for (var hx = -10; hx < W; hx += 12) { c.beginPath(); c.moveTo(hx, GROUND_Y + 1); c.lineTo(hx + 12, H); c.stroke(); }

    // plinth
    c.fillStyle = "#1d1b17"; roundRect(c, PLINTH_X, BASE_Y, PLINTH_W, 16, 3); c.fill();
    c.fillStyle = "#fff8e8"; c.font = "600 9px " + MONO_FONT; c.textAlign = "center"; c.textBaseline = "middle";
    c.fillText((S.L && S.L.week ? S.L.week + " · " : "") + "SOURCE: GENRANK.COM", PLINTH_CX, BASE_Y + 8.5);
    // plinth center guides
    c.strokeStyle = "rgba(29,27,23,0.2)"; c.setLineDash([4, 5]); c.lineWidth = 1.5;
    c.beginPath(); c.moveTo(PLINTH_CX + 0.5, 150); c.lineTo(PLINTH_CX + 0.5, BASE_Y); c.stroke();
    // support limit ticks
    c.strokeStyle = "rgba(196,63,30,0.55)"; c.setLineDash([2, 4]);
    c.beginPath(); c.moveTo(PLINTH_CX - COM_LIMIT, 520); c.lineTo(PLINTH_CX - COM_LIMIT, BASE_Y); c.stroke();
    c.beginPath(); c.moveTo(PLINTH_CX + COM_LIMIT, 520); c.lineTo(PLINTH_CX + COM_LIMIT, BASE_Y); c.stroke();
    c.setLineDash([]);

    // crane rail
    c.fillStyle = "#1d1b17"; c.fillRect(44, RAIL_Y - 5, W - 88, 4);
    for (var tx = 52; tx < W - 44; tx += 26) { c.fillRect(tx, RAIL_Y - 7, 2, 8); }
    // trolley
    var cx = S.crane.x;
    c.fillStyle = "#1d1b17"; roundRect(c, cx - 22, RAIL_Y - 12, 44, 12, 2); c.fill();
    c.fillStyle = "#c43f1e"; roundRect(c, cx - 8, RAIL_Y - 9, 16, 6, 1); c.fill();

    // placed tower
    if (S.debris.length === 0 && S.blocks.length) {
      c.save();
      c.translate(PLINTH_CX, BASE_Y); c.rotate(S.tilt * Math.PI / 180); c.translate(-PLINTH_CX, -BASE_Y);
      S.blocks.forEach(function (b, i) {
        drawBlock(c, b.x - b.w / 2, BASE_Y - BLOCK_H * (i + 1), b.w, BLOCK_H, b, { scale: 1 });
      });
      c.restore();
      // center-of-mass plum bob
      var com = currentCom();
      var topY = BASE_Y - BLOCK_H * S.blocks.length;
      c.strokeStyle = "rgba(29,27,23,0.6)"; c.lineWidth = 1.5;
      c.beginPath(); c.moveTo(com, topY - 26); c.lineTo(com, topY - 8); c.stroke();
      c.fillStyle = (Math.abs(com - PLINTH_CX) > COM_LIMIT * 0.75) ? "#c43f1e" : "#1d1b17";
      c.beginPath(); c.arc(com, topY - 4, 4.5, 0, Math.PI * 2); c.fill();
    }
    // debris (topple)
    S.debris.forEach(function (d) {
      drawBlock(c, d.x - d.w / 2, d.y, d.w, BLOCK_H, d.blk, { rot: d.rot, scale: 1 });
    });

    // falling block
    if (S.falling) {
      var f = S.falling;
      drawBlock(c, f.x - f.w / 2, f.y, f.w, BLOCK_H, f.blk, { rot: f.rot || 0, scale: 1 });
    } else if (S.phase === "playing" && S.current) {
      // landing guide
      var ly = landingTop();
      var ok = wouldLand(cx, S.current.w);
      c.save();
      c.setLineDash([6, 5]); c.lineWidth = 2.5;
      c.strokeStyle = ok ? "rgba(255,248,232,0.9)" : "rgba(196,63,30,0.95)";
      roundRect(c, cx - S.current.w / 2, ly, S.current.w, BLOCK_H, 5); c.stroke();
      c.setLineDash([]);
      c.restore();
      // hanging block + cables
      c.strokeStyle = "#1d1b17"; c.lineWidth = 2;
      c.beginPath(); c.moveTo(cx - 16, RAIL_Y); c.lineTo(cx - S.current.w / 2 + 12, HANG_Y); c.stroke();
      c.beginPath(); c.moveTo(cx + 16, RAIL_Y); c.lineTo(cx + S.current.w / 2 - 12, HANG_Y); c.stroke();
      var sway = Math.sin(S.time * 4.2) * 0.012;
      drawBlock(c, cx - S.current.w / 2, HANG_Y, S.current.w, BLOCK_H, S.current, { rot: sway, scale: 1 });
    }

    // particles (confetti / dust)
    S.particles.forEach(function (p) {
      c.save(); c.globalAlpha = Math.max(0, Math.min(1, p.life / p.maxLife));
      if (p.type === "dust") { c.fillStyle = "rgba(29,27,23,0.25)"; c.beginPath(); c.arc(p.x, p.y, p.r, 0, Math.PI * 2); c.fill(); }
      else { c.fillStyle = p.color; c.translate(p.x, p.y); c.rotate(p.rot); c.fillRect(-p.w / 2, -p.h / 2, p.w, p.h); }
      c.restore();
    });

    // floating score texts
    S.floats.forEach(function (f) {
      var a = Math.max(0, Math.min(1, f.life / f.maxLife));
      c.save(); c.globalAlpha = a;
      c.font = "700 " + f.size + "px " + MONO_FONT; c.textAlign = "center"; c.textBaseline = "middle";
      c.lineWidth = 4; c.strokeStyle = "rgba(29,27,23,0.9)"; c.strokeText(f.text, f.x, f.y);
      c.fillStyle = f.color; c.fillText(f.text, f.x, f.y);
      c.restore();
    });

    // rubber stamp
    if (S.stamp) {
      var st = S.stamp; var p = Math.min(1, st.t / 0.22), fade = st.t > st.dur - 0.25 ? Math.max(0, (st.dur - st.t) / 0.25) : 1;
      var sc = 1 + (1 - p) * 0.6;
      c.save(); c.globalAlpha = fade; c.translate(W / 2, 300); c.rotate(-0.09); c.scale(sc, sc);
      c.font = "400 52px " + DISPLAY_FONT; c.textAlign = "center"; c.textBaseline = "middle";
      var tw = c.measureText(st.text).width;
      c.strokeStyle = "#c43f1e"; c.lineWidth = 5; roundRect(c, -tw / 2 - 18, -40, tw + 36, 80, 6); c.stroke();
      c.strokeStyle = "rgba(196,63,30,0.85)"; c.lineWidth = 2; roundRect(c, -tw / 2 - 11, -33, tw + 22, 66, 4); c.stroke();
      c.fillStyle = "#c43f1e"; c.fillText(st.text, 0, 2);
      c.restore();
    }

    // shake overlay handled by canvas transform in loop
  }

  /* ---------- particles & effects ---------- */
  function addFloat(x, y, text, color, size) { S.floats.push({ x: x, y: y, text: text, color: color || "#fff8e8", size: size || 20, life: 0.95, maxLife: 0.95 }); }
  function burstDust(x, y, n) {
    for (var i = 0; i < n; i++) {
      var a = Math.random() * Math.PI * 2, sp = 30 + Math.random() * 90;
      S.particles.push({ type: "dust", x: x, y: y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 20, r: 2 + Math.random() * 4, life: 0.4, maxLife: 0.4 });
    }
  }
  function burstConfetti(n) {
    for (var i = 0; i < n; i++) {
      S.particles.push({
        type: "confetti", x: 60 + Math.random() * 360, y: -20 - Math.random() * 160,
        vx: -40 + Math.random() * 80, vy: 120 + Math.random() * 180, rot: Math.random() * 6, vr: -6 + Math.random() * 12,
        w: 6 + Math.random() * 8, h: 10 + Math.random() * 10, color: CONFETTI_COLORS[Math.floor(Math.random() * CONFETTI_COLORS.length)],
        life: 2.6 + Math.random() * 0.8, maxLife: 2.6 + Math.random()
      });
    }
  }
  function setStamp(text) { S.stamp = { text: text, t: 0, dur: 0.9 }; }

  /* ---------- game logic ---------- */
  function drop() {
    if (S.phase !== "playing" || !S.current) return;
    Snd.drop();
    S.falling = { blk: S.current, x: S.crane.x, y: HANG_Y, w: S.current.w, vy: 0, rot: 0 };
    S.phase = "dropping";
  }

  function placed_rank_of(blk) { return blk && blk.rank ? blk.rank : 8; }

  function resolveLanding() {
    var f = S.falling; if (!f) return;
    var below = belowBlock();
    var ly = landingTop();
    if (!wouldLand(f.x, f.w)) {
      // miss: keep falling past the tower
      S.falling = null;
      S.beams -= 1; S.combo = 0; S.shake = 10;
      Snd.miss();
      burstDust(f.x, ly + 20, 10);
      toast(t("toast.miss"));
      updateHud();
      for (var i = 0; i < 6; i++) S.particles.push({ type: "dust", x: f.x + (Math.random() - 0.5) * 30, y: ly + 10, vx: (Math.random() - 0.5) * 160, vy: -30 - Math.random() * 80, r: 3 + Math.random() * 5, life: 0.5, maxLife: 0.5 });
      if (S.beams <= 0) {
        S.phase = "over-pending";
        setTimeout(function () { gameOver("miss"); }, 650);
        return;
      }
      // same block comes back on the crane from the other side
      S.phase = "playing";
      S.crane.dir *= -1;
      S.current = S.blockOrder[S.blockIndex];
      return;
    }
    // landed
    var dx = f.x - (below ? below.x : PLINTH_CX);
    var adx = Math.abs(dx);
    var kind = adx <= 6 ? "perfect" : adx <= 16 ? "good" : "ok";
    if (kind === "perfect") S.combo += 1; else S.combo = 0;
    S.bestCombo = Math.max(S.bestCombo, S.combo);
    var pts = kind === "perfect" ? 200 + 40 * Math.min(S.combo - 1, 8) : kind === "good" ? 100 : 40;
    S.score += pts; S.stageScore += pts; S.placedBlocks += 1; S.reachedRank = placed_rank_of(f.blk);
    var placed = { rank: f.blk.rank, name: f.blk.name, score: f.blk.score, slug: f.blk.slug, href: f.blk.href, w: f.w, x: f.x, bg: f.blk.bg, fg: f.blk.fg };
    S.blocks.push(placed);
    S.falling = null;
    S.shake = kind === "perfect" ? 4 : 7;
    burstDust(f.x, ly + BLOCK_H, kind === "perfect" ? 8 : 4);
    addFloat(f.x, ly - 6, "+" + pts, kind === "perfect" ? "#d99a1e" : "#fff8e8", kind === "perfect" ? 26 : 20);
    Snd.land(kind, S.combo);
    if (kind === "perfect") {
      setStamp(t("stamp.perfect")); Snd.stamp();
      if (S.combo >= 2) toast(t("toast.combo", { n: S.combo }));
    } else if (kind === "good") {
      toast(t("toast.good", { p: pts }));
    } else {
      toast(t("toast.ok", { p: pts }));
    }
    // center of mass
    var com = currentCom();
    var off = (com - PLINTH_CX) / COM_LIMIT;
    S.targetTilt = Math.max(-5.5, Math.min(5.5, off * 5.5));
    updateHud(); markBomProgress();
    if (Math.abs(com - PLINTH_CX) > COM_LIMIT) {
      startTopple();
      return;
    }
    if (placed.rank === 1) {
      S.phase = "clear-pending";
      setTimeout(stageClear, 520);
      return;
    }
    S.blockIndex += 1;
    S.current = S.blockOrder[S.blockIndex];
    S.crane.speed = 148 + S.stage * 26 + S.blockIndex * 4.5;
    S.crane.dir = f.x < PLINTH_CX ? 1 : -1;
    S.phase = "playing";
    markBomProgress();
  }

  function startTopple() {
    S.phase = "topple";
    Snd.topple(); S.shake = 22;
    S.debris = S.blocks.map(function (b, i) {
      var dir = (b.x >= PLINTH_CX ? 1 : -1);
      return { blk: b, w: b.w, x: b.x, y: BASE_Y - BLOCK_H * (i + 1), vx: dir * (40 + Math.random() * 150) - (currentCom() - PLINTH_CX) * 0.9, vy: -80 - Math.random() * 180, rot: 0, vr: (Math.random() - 0.5) * 4 };
    });
    S.blocks = []; S.current = null;
    setTimeout(function () { if (S.phase === "topple") gameOver("topple"); }, 1100);
  }

  /* ---------- facts ---------- */
  function computeFacts(cat) {
    var top = cat.rankings.slice(0, 8);
    var facts = [];
    var s1 = top[0].score, s2 = top[1].score;
    facts.push({ tag: t("fact.gap1.tag"), html: esc(t("fact.gap1", { a: top[0].name, sa: fmtScore(s1), b: top[1].name, sb: fmtScore(s2), d: fmtScore(s1 - s2), r: (s1 / s2).toFixed(2) })) });
    var minGap = Infinity, minPair = null, maxGap = -1, maxPair = null;
    for (var i = 0; i < top.length - 1; i++) {
      var g = top[i].score - top[i + 1].score;
      if (g < minGap) { minGap = g; minPair = [top[i], top[i + 1]]; }
      if (g < 0) g = 0;
      if (g > maxGap) { maxGap = g; maxPair = [top[i], top[i + 1]]; }
    }
    if (minPair) facts.push({ tag: t("fact.min.tag"), html: esc(t("fact.min", { a: minPair[0].rank, b: minPair[0].name, c: minPair[1].rank, d: minPair[1].name, g: fmtScore(minGap) })) });
    if (maxPair) facts.push({ tag: t("fact.cliff.tag"), html: esc(t("fact.cliff", { a: maxPair[0].rank, b: maxPair[1].rank, g: fmtScore(maxGap) })) });
    return facts;
  }

  function globalClosestRace() {
    var bestGap = Infinity, bestCat = null, n = 0;
    S.pool.forEach(function (k) {
      var c = S.cats[k]; if (!c || !c.rankings || c.rankings.length < 2) return;
      var g = c.rankings[0].score - c.rankings[1].score; if (g < 0) return;
      n += 1;
      if (g < bestGap) { bestGap = g; bestCat = c; }
    });
    return bestCat ? { cat: bestCat, gap: bestGap, n: n } : null;
  }

  /* ---------- screens ---------- */
  function stageClear() {
    S.phase = "clear";
    var cat = stageCategory();
    var top = cat.rankings.slice(0, 8);
    var gapPct = Math.max(0, Math.round(100 * (top[0].score - top[1].score) / top[0].score));
    var bonus = 400 + Math.round(gapPct * 5) + S.combo * 20;
    S.score += bonus;
    S.bestCombo = Math.max(S.bestCombo, S.combo);
    updateHud();
    var final = S.stage >= S.stages.length - 1;
    Snd.clear(); burstConfetti(final ? 90 : 48);
    if (final) setTimeout(function () { Snd.fanfare(); }, 350);
    setStamp(final ? t("stamp.final") : t("stamp.clear"));

    dom.clearStamp.textContent = final ? t("stamp.final") : t("stamp.clear");
    dom.clearTitle.textContent = cat.name;
    dom.clearSub.textContent = t("clear.sub", { a: S.stage + 1, b: S.stages.length, p: fmt(S.stageScore), c: S.bestCombo });
    dom.clearBonus.textContent = t("clear.bonus", { b: fmt(bonus), p: gapPct });
    dom.clearFacts.innerHTML = "";
    computeFacts(cat).forEach(function (f) {
      dom.clearFacts.appendChild(el("li", "", '<span class="tag">' + esc(f.tag) + "</span>" + f.html));
    });
    if (!final || S.stage === 0) {
      var gc = globalClosestRace();
      if (gc) dom.clearFacts.appendChild(el("li", "global", '<span class="tag">' + esc(t("fact.global.tag")) + "</span>" + esc(t("fact.global", { n: gc.n, cat: gc.cat.name, g: fmtScore(gc.gap), week: S.L.week || "—" }))));
    }
    dom.clearSource.href = categorySourceUrl(cat);
    dom.clearSource.textContent = t("play.source");
    dom.clearStats.hidden = !final;
    dom.clearActionsFinal.hidden = !final;
    dom.nextBtn.hidden = final;
    dom.saveBtnClear.hidden = false;
    if (final) {
      dom.clearStats.innerHTML =
        '<div class="stat-box"><span>' + esc(t("stat.score")) + '</span><b>' + fmt(S.score) + '</b></div>' +
        '<div class="stat-box"><span>' + esc(t("stat.combo")) + '</span><b>×' + S.bestCombo + '</b></div>' +
        '<div class="stat-box"><span>' + esc(t("stat.stages")) + '</span><b>' + S.stages.length + '/' + S.stages.length + '</b></div>' +
        '<div class="stat-box"><span>' + esc(t("stat.blocks")) + '</span><b>' + S.placedBlocks + '</b></div>';
    }
    saveBest();
    showShareMsg("");
    refreshShareCard();
    dom.screenClear.hidden = false;
    dom.screenClear.dataset.final = final ? "1" : "0";
  }

  function saveBest() {
    if (S.score > best.score) { best.score = S.score; best.combo = Math.max(best.combo, S.bestCombo); try { localStorage.setItem("rt_best_v1", JSON.stringify(best)); } catch (e) {} }
  }

  function gameOver(reason) {
    if (S.phase === "over") return;
    S.phase = "over";
    saveBest();
    Snd.over();
    dom.overTitle.textContent = reason === "topple" ? t("over.topple.title") : t("over.miss.title");
    dom.overBody.textContent = reason === "topple" ? t("over.topple.body") : t("over.miss.body");
    var cat = S.stages.length ? stageCategory() : null;
    dom.overReached.textContent = cat ? (t("over.reached", { cat: cat.name, rank: S.reachedRank || 8 }) + " · " + t("over.reachedStage", { a: S.stage + 1, b: S.stages.length })) : "";
    dom.overStats.innerHTML =
      '<div class="stat-box"><span>' + esc(t("stat.score")) + '</span><b>' + fmt(S.score) + '</b></div>' +
      '<div class="stat-box"><span>' + esc(t("stat.combo")) + '</span><b>×' + S.bestCombo + '</b></div>' +
      '<div class="stat-box"><span>' + esc(t("stat.stages")) + '</span><b>' + S.stage + '/' + S.stages.length + '</b></div>' +
      '<div class="stat-box"><span>' + esc(t("stat.blocks")) + '</span><b>' + S.placedBlocks + '</b></div>';
    dom.screenOver.hidden = false;
    dom.screenClear.hidden = true;
  }

  function nextStage() {
    if (S.stage >= S.stages.length - 1) return;
    S.stage += 1;
    dom.screenClear.hidden = true;
    Snd.click(); Snd.start();
    setupStage();
  }

  function goHome() {
    S.phase = "start"; S.blocks = []; S.debris = []; S.current = null; S.falling = null; S.stamp = null;
    S.stages = []; S.stage = 0; S.crane.x = 150; S.tilt = 0; S.targetTilt = 0;
    dom.screenClear.hidden = true; dom.screenOver.hidden = true; dom.screenTut.hidden = true; dom.screenStart.hidden = false;
    renderTodayList(); updateHud();
    if (dom.bomTitle) dom.bomTitle.textContent = t("mode.daily");
    if (dom.bomMeta) dom.bomMeta.textContent = t("bom.idle");
    if (dom.bomList) dom.bomList.innerHTML = "";
    if (dom.bomQuestionsWrap) dom.bomQuestionsWrap.hidden = true;
    var g = $("#guide"); if (g) g.innerHTML = "";
  }

  /* ---------- poster & share ---------- */
  function buildPoster() {
    var cat = stageCategory(); if (!cat) return null;
    var pw = 1080, ph = 1350;
    var cv = document.createElement("canvas"); cv.width = pw; cv.height = ph;
    var c = cv.getContext("2d");
    var k = 1.82, ox = (pw - W * k) / 2, oy = 40;
    // paper
    c.fillStyle = "#f3e9d6"; c.fillRect(0, 0, pw, ph);
    c.fillStyle = "#e9dcc2"; c.fillRect(ox, oy, W * k, H * k);
    c.strokeStyle = "rgba(29,27,23,0.06)"; c.lineWidth = 1;
    for (var gx = ox; gx < ox + W * k; gx += 24 * k) { c.beginPath(); c.moveTo(gx, oy); c.lineTo(gx, oy + H * k); c.stroke(); }
    for (var gy = oy; gy < oy + H * k; gy += 24 * k) { c.beginPath(); c.moveTo(ox, gy); c.lineTo(ox + W * k, gy); c.stroke(); }
    // scene (ground, plinth, tower) in logical coords
    c.save(); c.translate(ox, oy); c.scale(k, k);
    c.fillStyle = "#dccdb0"; c.fillRect(0, GROUND_Y, W, H - GROUND_Y);
    c.strokeStyle = "#1d1b17"; c.lineWidth = 2; c.beginPath(); c.moveTo(0, GROUND_Y); c.lineTo(W, GROUND_Y); c.stroke();
    c.fillStyle = "#1d1b17"; roundRect(c, PLINTH_X, BASE_Y, PLINTH_W, 16, 3); c.fill();
    c.fillStyle = "#fff8e8"; c.font = "600 9px " + MONO_FONT; c.textAlign = "center"; c.textBaseline = "middle";
    c.fillText((cat.week || "") + " · SOURCE: GENRANK.COM", PLINTH_CX, BASE_Y + 8.5);
    var blocks = S.blocks.length ? S.blocks : [];
    blocks.forEach(function (b, i) { drawBlock(c, b.x - b.w / 2, BASE_Y - BLOCK_H * (i + 1), b.w, BLOCK_H, b, { scale: 1 }); });
    c.restore();
    // frame
    c.strokeStyle = "#1d1b17"; c.lineWidth = 5; c.strokeRect(ox, oy, W * k, H * k);
    // headline (top space)
    c.fillStyle = "#c43f1e"; c.font = "700 26px " + MONO_FONT; c.textAlign = "left"; c.textBaseline = "top";
    c.fillText("RANK TOWER", ox, 64);
    c.fillStyle = "#1d1b17"; c.font = "400 54px " + DISPLAY_FONT;
    c.fillText(t("poster.headline"), ox, 100);
    c.font = "700 30px " + BODY_FONT; c.fillStyle = "#1d1b17";
    c.fillText(cat.name, ox, 172);
    c.font = "600 20px " + MONO_FONT; c.fillStyle = "#57503f";
    c.fillText(t("stat.score") + " " + fmt(S.score) + "  ·  " + t("comboBest", { c: S.bestCombo }) + "  ·  " + t("stagesClear", { n: S.stage + 1 }), ox, 218);
    // foot line
    c.fillStyle = "#1d1b17"; c.font = "600 20px " + MONO_FONT; c.textAlign = "center";
    c.fillText(t("poster.foot", { week: cat.week || "—", edition: cat.edition || "—" }), pw / 2, ph - 44);
    return cv;
  }

  function posterFileName() {
    return "rank-tower-" + (S.stages[S.stage] || "tower") + "-" + (S.L.week || "") + ".png";
  }

  var shareCardCanvas = null;

  function refreshShareCard() {
    var cv = buildPoster(); if (!cv) return;
    shareCardCanvas = cv;
    if (dom.sharePreview) {
      try { dom.sharePreview.src = cv.toDataURL("image/png"); dom.sharePreview.alt = t("share.previewAlt"); } catch (e) {}
    }
    if (dom.sharePreviewWrap) dom.sharePreviewWrap.hidden = false;
  }

  function savePoster() {
    var cv = shareCardCanvas || buildPoster(); if (!cv) return;
    Snd.stamp();
    try {
      cv.toBlob(function (blob) {
        if (!blob) return;
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url; a.download = posterFileName();
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
      }, "image/png");
    } catch (e) { /* ignore */ }
  }

  function shareUrl() {
    return location.origin === "null" ? "RANK TOWER" : location.origin + location.pathname;
  }

  function shareTextNow() {
    return t("share.text", { score: fmt(S.score), combo: S.bestCombo, stages: Math.min(S.stages.length, S.stage + 1), url: shareUrl() });
  }

  function legacyCopy(text) {
    var ta = document.createElement("textarea"); ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    ta.remove(); return ok;
  }

  function copyText(text) {
    return new Promise(function (resolve) {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { resolve(true); }, function () { resolve(legacyCopy(text)); });
      } else {
        resolve(legacyCopy(text));
      }
    });
  }

  function showShareMsg(msg) {
    if (dom.shareMsg) {
      dom.shareMsg.textContent = msg || "";
      dom.shareMsg.hidden = !msg;
    }
    if (msg) toast(msg);
  }

  function shareCard() {
    Snd.click();
    var text = shareTextNow();
    var title = "RANK TOWER — " + t("poster.headline");

    function fallback() {
      copyText(text).then(function (copied) {
        if (copied) { showShareMsg(t("share.fallbackCopied")); }
        else { showShareMsg(t("share.fallbackDownloaded")); savePoster(); }
      });
    }

    if (!navigator.share) { fallback(); return; }

    function shareWithBlob(blob) {
      var data = { title: title, text: text };
      var file = null;
      try { if (blob && typeof File !== "undefined") file = new File([blob], posterFileName(), { type: "image/png" }); } catch (e) { file = null; }
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) data.files = [file];
      if (location.origin !== "null") data.url = shareUrl();
      navigator.share(data).then(function () { showShareMsg(t("share.done")); }, function (err) {
        if (err && err.name === "AbortError") return;
        fallback();
      });
    }

    var cv = shareCardCanvas || buildPoster();
    if (cv && cv.toBlob) {
      try { cv.toBlob(function (blob) { shareWithBlob(blob); }, "image/png"); return; } catch (e) {}
    }
    shareWithBlob(null);
  }

  function copyResult() {
    var text = shareTextNow();
    function done() { Snd.click(); var b = dom.copyBtnFinal; if (b) { var old = b.textContent; b.textContent = t("play.copied"); setTimeout(function () { b.textContent = old; }, 1400); } }
    copyText(text).then(done);
  }

  /* ---------- tutorial ---------- */
  var TUT_STEPS = [
    { k: "1", art: '<svg viewBox="0 0 240 110" aria-hidden="true"><rect x="14" y="88" width="212" height="10" fill="#1d1b17"/><rect x="150" y="44" width="76" height="34" fill="#3e9085" stroke="#1d1b17" stroke-width="3"/><line x1="150" y1="8" x2="188" y2="44" stroke="#1d1b17" stroke-width="3"/><line x1="226" y1="8" x2="188" y2="44" stroke="#1d1b17" stroke-width="3"/><rect x="120" y="8" width="70" height="8" fill="#1d1b17"/><path d="M188 58 l0 18 m-7 -7 l7 7 l7 -7" stroke="#fff8e8" stroke-width="3" fill="none"/></svg>' },
    { k: "2", art: '<svg viewBox="0 0 240 110" aria-hidden="true"><rect x="14" y="88" width="212" height="10" fill="#1d1b17"/><rect x="60" y="50" width="120" height="38" fill="#2c7a73" stroke="#1d1b17" stroke-width="3"/><rect x="88" y="12" width="64" height="38" fill="#d99a1e" stroke="#1d1b17" stroke-width="3"/><line x1="120" y1="4" x2="120" y2="80" stroke="#c43f1e" stroke-width="2" stroke-dasharray="5 5"/><circle cx="120" cy="31" r="4" fill="#1d1b17"/></svg>' },
    { k: "3", art: '<svg viewBox="0 0 240 110" aria-hidden="true"><rect x="14" y="88" width="212" height="10" fill="#1d1b17"/><rect x="72" y="60" width="96" height="28" fill="#3e9085" stroke="#1d1b17" stroke-width="3"/><rect x="52" y="36" width="136" height="24" fill="#2c7a73" stroke="#1d1b17" stroke-width="3"/><rect x="84" y="14" width="72" height="22" fill="#c43f1e" stroke="#1d1b17" stroke-width="3"/><path d="M40 88 q20 -64 58 -70" stroke="#c43f1e" stroke-width="2.5" fill="none" stroke-dasharray="4 4"/><circle cx="120" cy="88" r="4" fill="#c43f1e"/></svg>' }
  ];
  var tutIndex = 0;
  function openTutorial(pendingStart) {
    S.tutorialPending = !!pendingStart;
    tutIndex = 0; renderTutorial();
    dom.screenTut.hidden = false;
    blurFocus();
    Snd.click();
  }
  function renderTutorial() {
    var st = TUT_STEPS[tutIndex];
    dom.tutArt.innerHTML = st.art;
    dom.tutStep.textContent = t("tut.step", { a: tutIndex + 1, b: TUT_STEPS.length });
    dom.tutTitle.textContent = t("tut." + st.k + ".t");
    dom.tutBody.textContent = t("tut." + st.k + ".b");
    dom.tutNext.textContent = tutIndex === TUT_STEPS.length - 1 ? t("play.tutStart") : t("play.tutNext");
    dom.tutDots.innerHTML = "";
    for (var i = 0; i < TUT_STEPS.length; i++) dom.tutDots.appendChild(el("i", i === tutIndex ? "on" : ""));
  }
  function closeTutorial(startNow) {
    dom.screenTut.hidden = true;
    try { localStorage.setItem("rt_tut_v1", "1"); } catch (e) {}
    blurFocus();
    if (startNow) { S.tutorialPending = false; beginRun(); }
    else scrollToBoard();
  }

  /* ---------- main loop ---------- */
  function update(dt) {
    S.time += dt;
    if (S.phase === "playing" && S.current) {
      S.crane.x += S.crane.dir * S.crane.speed * dt;
      if (S.crane.x > CRANE_MAX) { S.crane.x = CRANE_MAX; S.crane.dir = -1; }
      if (S.crane.x < CRANE_MIN) { S.crane.x = CRANE_MIN; S.crane.dir = 1; }
    }
    if (S.falling) {
      S.falling.vy += 3000 * dt;
      S.falling.y += S.falling.vy * dt;
      S.falling.rot = Math.sin(S.falling.y * 0.02) * 0.015;
      if (S.falling.y >= landingTop()) { resolveLanding(); }
    }
    // debris physics
    if (S.debris.length) {
      S.debris.forEach(function (d) {
        d.vy += 1700 * dt; d.x += d.vx * dt; d.y += d.vy * dt; d.rot += d.vr * dt;
      });
    }
    // particles
    for (var i = S.particles.length - 1; i >= 0; i--) {
      var p = S.particles[i];
      p.life -= dt;
      if (p.life <= 0) { S.particles.splice(i, 1); continue; }
      if (p.type === "dust") { p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 180 * dt; }
      else { p.x += (p.vx + Math.sin(S.time * 2 + p.rot) * 30) * dt; p.y += p.vy * dt; p.rot += p.vr * dt; }
    }
    for (var j = S.floats.length - 1; j >= 0; j--) { var f = S.floats[j]; f.life -= dt; f.y -= 42 * dt; if (f.life <= 0) S.floats.splice(j, 1); }
    if (S.stamp) { S.stamp.t += dt; if (S.stamp.t > S.stamp.dur) S.stamp = null; }
    // tilt easing
    S.tilt += (S.targetTilt - S.tilt) * Math.min(1, dt * 9);
    if (S.shake > 0) S.shake = Math.max(0, S.shake - dt * 42);
  }

  function draw() {
    if (!c2d) return;
    c2d.save();
    if (S.shake > 0.2) {
      var sx = (Math.random() - 0.5) * S.shake, sy = (Math.random() - 0.5) * S.shake;
      c2d.translate(sx, sy);
    }
    drawScene(c2d);
    c2d.restore();
  }

  function loop(ts) {
    if (!S.lastTs) S.lastTs = ts;
    var dt = Math.min(0.05, Math.max(0, (ts - S.lastTs) / 1000));
    S.lastTs = ts;
    update(dt); draw();
    S.raf = requestAnimationFrame(loop);
  }

  /* ---------- input ---------- */
  function bindInput() {
    if (dom.canvas) {
      dom.canvas.addEventListener("pointerdown", function (e) { e.preventDefault(); if (S.phase === "playing") drop(); });
    }
    document.addEventListener("keydown", function (e) {
      var el = document.activeElement || null;
      if (el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT" || el.isContentEditable)) return;
      var tutOpen = dom.screenTut && !dom.screenTut.hidden;
      var inPlay = S.phase === "playing" || S.phase === "dropping" || S.phase === "topple" || S.phase === "clear-pending" || S.phase === "over-pending";
      var scrollKey = e.code === "Space" || e.code === "ArrowDown" || e.code === "ArrowUp" || e.code === "ArrowLeft" || e.code === "ArrowRight";
      var buttonFocused = !!(el && el.tagName === "BUTTON" && el.offsetParent !== null);
      if ((inPlay || tutOpen) && scrollKey) {
        // Keep Space / arrow keys from scrolling the page while the tower is in play or the tutorial is open.
        // A focused button keeps Space for its own activation; Enter is never blocked.
        if (!(buttonFocused && e.code === "Space")) e.preventDefault();
      }
      if (S.phase === "playing" && !buttonFocused && (e.code === "Space" || e.code === "ArrowDown" || e.code === "Enter")) {
        drop();
      }
      if (e.code === "Escape" && !dom.screenTut.hidden) closeTutorial(false);
    });
    if (dom.muteBtn) dom.muteBtn.addEventListener("click", function () {
      Snd.setMuted(!Snd.isMuted()); syncMute(); if (!Snd.isMuted()) Snd.click();
    });
    if (dom.playBtn) dom.playBtn.addEventListener("click", function () {
      Snd.resume();
      var tutSeen = false; try { tutSeen = localStorage.getItem("rt_tut_v1") === "1"; } catch (e) {}
      if (!tutSeen) openTutorial(true); else beginRun();
    });
    if (dom.tutBtn) dom.tutBtn.addEventListener("click", function () { openTutorial(false); });
    if (dom.modeDaily) dom.modeDaily.addEventListener("click", function () { setMode("daily"); });
    if (dom.modeFree) dom.modeFree.addEventListener("click", function () { setMode("free"); });
    if (dom.tutNext) dom.tutNext.addEventListener("click", function () {
      Snd.click();
      if (tutIndex < TUT_STEPS.length - 1) { tutIndex += 1; renderTutorial(); }
      else closeTutorial(S.tutorialPending);
    });
    if (dom.tutSkip) dom.tutSkip.addEventListener("click", function () { closeTutorial(S.tutorialPending); });
    if (dom.nextBtn) dom.nextBtn.addEventListener("click", nextStage);
    if (dom.saveBtnClear) dom.saveBtnClear.addEventListener("click", savePoster);
    if (dom.shareBtn) dom.shareBtn.addEventListener("click", shareCard);
    if (dom.copyBtnFinal) dom.copyBtnFinal.addEventListener("click", copyResult);
    if (dom.againBtnFinal) dom.againBtnFinal.addEventListener("click", function () { dom.screenClear.hidden = true; beginRun(); });
    if (dom.retryBtn) dom.retryBtn.addEventListener("click", function () { dom.screenOver.hidden = true; beginRun(S.stages.slice()); });
    if (dom.homeBtn) dom.homeBtn.addEventListener("click", goHome);
    if (dom.loadRetry) dom.loadRetry.addEventListener("click", loadData);
    document.addEventListener("visibilitychange", function () { S.lastTs = 0; });
  }

  function syncMute() {
    if (!dom.muteBtn) return;
    dom.muteBtn.textContent = Snd.isMuted() ? "OFF" : "ON";
    dom.muteBtn.setAttribute("aria-pressed", Snd.isMuted() ? "true" : "false");
  }

  /* ---------- boot ---------- */
  var bound = false;
  function syncFrameScreen() {
    if (!dom.playFrame) return;
    var s = "play";
    if (dom.screenStart && !dom.screenStart.hidden) s = "start";
    else if ((dom.screenOver && !dom.screenOver.hidden) || (dom.screenClear && !dom.screenClear.hidden)) s = "overlay";
    dom.playFrame.dataset.screen = s;
  }
  function watchScreens() {
    if (typeof MutationObserver === "undefined") return;
    var mo = new MutationObserver(syncFrameScreen);
    [dom.screenStart, dom.screenClear, dom.screenOver, dom.screenTut].forEach(function (n) {
      if (n) mo.observe(n, { attributes: true, attributeFilter: ["hidden"] });
    });
    syncFrameScreen();
  }
  function onDataReady() {
    resizeCanvas();
    renderStart();
    updateHud();
    if (!bound) { bindInput(); bound = true; watchScreens(); }
    syncMute();
    // deep link: ?c=<category key> starts that index right away
    var params = new URLSearchParams(location.search);
    var cKey = params.get("c");
    if (cKey && S.pool.indexOf(cKey) >= 0) {
      var others = shuffle(S.pool.filter(function (k) { return k !== cKey; }), mulberry32(hashStr(cKey + Date.now())));
      var sameRoot = others.filter(function (k) { return S.cats[k].root === S.cats[cKey].root; });
      var keys = [cKey].concat(sameRoot.slice(0, 1)).concat(others.filter(function (k) { return sameRoot.indexOf(k) < 0; })).slice(0, 3);
      try { localStorage.setItem("rt_tut_v1", "1"); } catch (e) {}
      beginRun(keys);
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", loadData);
  else loadData();

  // test / debug hooks (used by tests/verify.py)
  window.__RT__ = { state: S, beginRun: beginRun, drop: drop, shareCard: shareCard, buildPoster: buildPoster, t: t };
})();
