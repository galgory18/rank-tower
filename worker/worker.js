/**
 * RANK TOWER — optional Cloudflare Worker proxy for GenRank API v2.
 *
 *   GET /api/genrank/health              → { ok, live }
 *   GET /api/genrank/snapshot?language=ko|en
 *        serves the KV-cached snapshot ({ meta, langs: { <lang>: … } }).
 *        Every 10 minutes it checks GET /runs; when a newer week is completed it
 *        starts a rebuild in the background (ctx.waitUntil) and keeps serving the
 *        previous snapshot until the new one is stored.
 *   scheduled() (cron)                   → checks /runs and rebuilds when a new week completed
 *
 * Secrets / vars (wrangler.toml):
 *   GENRANK_API_KEY   secret — never put it in the repo or the page
 *   RT_KV             KV namespace binding (stores snap:{lang} and snapmeta:{lang})
 *   RT_MAX_CATEGORIES var, default 24 (with a 2.1 s gap this is ~50 s per rebuild;
 *                     raise it on a paid plan — the GitHub Action does the full refresh)
 *   RT_LANGS          var, default "ko,en"
 *
 * The site works without this Worker too (GitHub Pages + weekly Action refresh);
 * the Worker just answers /api/genrank/snapshot so the page can pick up a new
 * week without a rebuild.
 */
const API = "https://www.genrank.com/api/v2";
const LOCALE = { ko: "ko-kr", en: "en-us" };
const enc = encodeURIComponent;

function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

async function apiGet(env, path, params) {
  const qs = new URLSearchParams(params).toString();
  const res = await fetch(`${API}/${path}?${qs}`, {
    headers: { Authorization: `Bearer ${env.GENRANK_API_KEY}`, Accept: "application/json" },
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    const err = new Error(`GenRank API ${res.status} on ${path}: ${body.slice(0, 200)}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

async function latestWeek(env, lang) {
  const runs = await apiGet(env, "runs", { language: lang, weeks: 2 });
  const done = (runs.runs || []).filter((r) => r.status === "completed");
  return done.length ? done[0].week_start : null;
}

async function buildLang(env, lang, gapMs) {
  const locale = LOCALE[lang] || "ko-kr";
  const max = parseInt(env.RT_MAX_CATEGORIES || "24", 10) || 24;
  const catsResp = await apiGet(env, "categories", { language: lang, limit: 1000 });
  const cats = (catsResp.categories || []).filter((c) => (c.brands || 0) >= 8);
  cats.sort((a, b) => (b.questions || 0) - (a.questions || 0) || (b.brands || 0) - (a.brands || 0));
  const picked = cats.slice(0, max).sort((a, b) => a.key.localeCompare(b.key));
  const out = {}, order = [];
  let gap = 0;
  for (const c of picked) {
    if (gap > 0) await sleep(gap);
    gap = gapMs;
    let rr;
    try {
      rr = await apiGet(env, `categories/${enc(c.key)}/rankings`, { language: lang, limit: 10 });
    } catch (e) {
      continue;
    }
    const rankings = (rr.rankings || []).map((r) => {
      const slug = r.slug || r.id || r.name;
      return {
        rank: r.rank, name: r.name, score: r.score, slug,
        href: `/${locale}/e/${enc(String(slug))}`,
        previous_rank: r.previous_rank ?? null,
      };
    });
    if (rankings.length < 8) continue;
    const week = rr.week_start || c.week_start || null;
    out[c.key] = {
      key: c.key,
      name: lang === "ko" ? c.name_ko : (c.name_en || c.name_ko),
      name_en: c.name_en || c.name_ko,
      root: c.key.split("-")[0],
      parent_key: c.parent_key || null,
      brands: c.brands || 0,
      questions_count: c.questions || 0,
      week,
      edition: (rr.meta && rr.meta.edition) || week,
      href: `/${locale}/c/${c.key}`,
      leaders: rankings.slice(0, 3).map((r) => [r.name, r.score]),
      rankings,
      questions: [],
      trend_weeks: week ? [week] : [],
    };
    order.push(c.key);
  }
  order.sort();
  return { locale, week: out[order[0]] ? out[order[0]].week : null, weeks: [], weekly: lang === "ko",
           edition: out[order[0]] ? out[order[0]].edition : null, order, categories: out };
}

async function rebuild(env, lang) {
  const gapMs = parseInt(env.RT_GAP_MS || "2100", 10) || 2100;
  const L = await buildLang(env, lang, gapMs);
  const snap = {
    meta: {
      schema: 1, game: "RANK TOWER", source: "genrank-api-v2",
      generated_at: new Date().toISOString(),
      refresh: "Cloudflare Worker: /runs → /categories → /categories/{key}/rankings",
    },
    langs: { [lang]: L },
  };
  await env.RT_KV.put(`snap:${lang}`, JSON.stringify(snap));
  await env.RT_KV.put(`snapmeta:${lang}`, JSON.stringify({ week: L.week, built_at: Date.now(), checked_at: Date.now() }));
  return snap;
}

async function maybeRefresh(env, lang, meta) {
  if (meta && Date.now() - (meta.checked_at || 0) < 600000) return false;
  let week = null;
  try { week = await latestWeek(env, lang); } catch (e) { return false; }
  if (meta) { meta.checked_at = Date.now(); await env.RT_KV.put(`snapmeta:${lang}`, JSON.stringify(meta)); }
  if (week && (!meta || meta.week !== week)) return true;
  return false;
}

function json(obj, status, extra) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...(extra || {}) },
  });
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === "/api/genrank/health") {
      return json({ ok: true, live: !!env.GENRANK_API_KEY, source: env.GENRANK_API_KEY ? "api" : "none" });
    }
    if (url.pathname !== "/api/genrank/snapshot") return json({ error: "not found", code: "NOT_FOUND" }, 404);
    if (!env.GENRANK_API_KEY || !env.RT_KV) return json({ error: "proxy not configured", code: "NOT_CONFIGURED" }, 503);
    const lang = url.searchParams.get("language") === "en" ? "en" : "ko";
    try {
      const [snapRaw, metaRaw] = await Promise.all([env.RT_KV.get(`snap:${lang}`), env.RT_KV.get(`snapmeta:${lang}`)]);
      let meta = metaRaw ? JSON.parse(metaRaw) : null;
      if (snapRaw) {
        const needs = await maybeRefresh(env, lang, meta);
        if (needs) ctx.waitUntil(rebuild(env, lang).catch(() => {}));
        return new Response(snapRaw, {
          headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-RT-Source": "kv-cache" },
        });
      }
      const snap = await rebuild(env, lang);
      return json(snap, 200, { "X-RT-Source": "rebuilt" });
    } catch (e) {
      return json({ error: String(e && e.message ? e.message : e), code: "UPSTREAM" }, 503);
    }
  },

  async scheduled(event, env, ctx) {
    const langs = (env.RT_LANGS || "ko,en").split(",").map((s) => s.trim()).filter((s) => LOCALE[s]);
    for (const lang of langs) {
      ctx.waitUntil((async () => {
        try {
          const metaRaw = await env.RT_KV.get(`snapmeta:${lang}`);
          const meta = metaRaw ? JSON.parse(metaRaw) : null;
          const week = await latestWeek(env, lang);
          if (!meta || meta.week !== week) await rebuild(env, lang);
          else await env.RT_KV.put(`snapmeta:${lang}`, JSON.stringify({ ...meta, checked_at: Date.now() }));
        } catch (e) { /* keep the previous snapshot */ }
      })());
    }
  },
};
