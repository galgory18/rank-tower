#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static checks: every internal href/src resolves, every page has title/description/og:image,
no API key-looking strings, no noindex, sitemap covers all pages."""
import os, re, sys, urllib.parse, json, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors, warnings = [], []
pages = []
SKIP = {".git", "node_modules", "screenshots", "tests", "scripts", "docs"}
for dirpath, _, files in os.walk(ROOT):
    parts = set(os.path.relpath(dirpath, ROOT).split(os.sep))
    if parts & SKIP:
        continue
    for f in files:
        if f.endswith(".html"):
            pages.append(os.path.join(dirpath, f))

href_re = re.compile(r'(?:href|src)="([^"]+)"')
og_re = re.compile(r'<meta property="og:image" content="([^"]+)"')
title_re = re.compile(r"<title>([^<]+)</title>")
desc_re = re.compile(r'<meta name="description" content="([^"]+)"')

for page in pages:
    rel = os.path.relpath(page, ROOT)
    txt = open(page, encoding="utf-8").read()
    if not title_re.search(txt): errors.append((rel, "missing title"))
    if not desc_re.search(txt): errors.append((rel, "missing description"))
    m = og_re.search(txt)
    if not m:
        errors.append((rel, "missing og:image"))
    else:
        ogp = os.path.normpath(os.path.join(os.path.dirname(page), m.group(1)))
        if not os.path.exists(ogp):
            errors.append((rel, "og:image missing file: " + m.group(1)))
    if "noindex" in txt: errors.append((rel, "noindex present"))
    if re.search(r"grk_[A-Za-z0-9]{8,}", txt): errors.append((rel, "API key-looking string in page"))
    base = os.path.dirname(page)
    for h in href_re.findall(txt):
        h = html.unescape(h)
        if h.startswith(("http://", "https://", "mailto:", "#", "data:", "javascript:")):
            continue
        path = h.split("#")[0].split("?")[0]
        if not path:
            continue
        target = os.path.normpath(os.path.join(base, urllib.parse.unquote(path)))
        if not os.path.exists(target):
            errors.append((rel, "broken link: " + h + " -> " + os.path.relpath(target, ROOT)))

# sitemap coverage
sm = open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()
locs = re.findall(r"<loc>([^<]+)</loc>", sm)
listed = set(urllib.parse.unquote(u) for u in locs)
for page in pages:
    rel = os.path.relpath(page, ROOT)
    if rel == "404.html":
        continue
    if rel not in listed:
        warnings.append((rel, "not in sitemap"))

robots = open(os.path.join(ROOT, "robots.txt"), encoding="utf-8").read()
if "Disallow: /\n" in robots: errors.append(("robots.txt", "blocks everything"))

print(json.dumps({"pages": len(pages), "sitemap_urls": len(locs), "errors": errors[:40], "error_count": len(errors),
                  "warnings": warnings[:10], "warning_count": len(warnings)}, ensure_ascii=False, indent=1))
sys.exit(1 if errors else 0)
