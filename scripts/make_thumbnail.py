#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make docs/thumbnail.png (1280x720) for Chroma Awards / YouTube."""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, "data", "snapshot.json"), encoding="utf-8"))
CAT = S["langs"]["ko"]["categories"]["services-restaurant-brands"]
FONT_HEAD = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
FONT_BODY = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
FONT_MONO = "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf"
STYLE = {1: ("#c43f1e", "#fff8e8"), 2: ("#d4741c", "#fff8e8"), 3: ("#d99a1e", "#1d1b17"), 4: ("#c99a2e", "#1d1b17"),
         5: ("#e0b143", "#1d1b17"), 6: ("#2c7a73", "#fff8e8"), 7: ("#35857c", "#fff8e8"), 8: ("#3e9085", "#fff8e8")}

W, H = 1280, 720
img = Image.new("RGB", (W, H), "#f3e9d6")
d = ImageDraw.Draw(img)
for x in range(0, W, 40):
    d.line([(x, 0), (x, H)], fill=(228, 217, 196), width=1)
for y in range(0, H, 40):
    d.line([(0, y), (W, y)], fill=(228, 217, 196), width=1)
d.rectangle([0, 0, W, 18], fill="#1d1b17")
d.rectangle([0, H - 14, W, H], fill="#1d1b17")

f_k = ImageFont.truetype(FONT_MONO, 26)
f_h1 = ImageFont.truetype(FONT_HEAD, 118)
f_h2 = ImageFont.truetype(FONT_HEAD, 54)
f_body = ImageFont.truetype(FONT_BODY, 30)
f_small = ImageFont.truetype(FONT_BODY, 24)
f_mono = ImageFont.truetype(FONT_MONO, 24)

d.text((64, 52), "RANK TOWER  ·  1-MINUTE WEB GAME", font=f_k, fill="#c43f1e")
d.text((60, 92), "RANK", font=f_h1, fill="#1d1b17")
d.text((430, 92), "TOWER", font=f_h1, fill="#c43f1e")
d.text((64, 250), "AI가 추천한 순위로", font=f_h2, fill="#1d1b17")
d.text((64, 318), "탑을 쌓는다", font=f_h2, fill="#1d1b17")
d.text((64, 410), "블록 너비 = 진짜 GenRank 점수", font=f_body, fill="#57503f")
d.text((64, 452), "8위부터 1위까지 · 3개 지수 · 3번 놓치면 끝", font=f_body, fill="#57503f")
d.text((64, 520), "Stack the brands AI recommends.", font=f_body, fill="#1d1b17")
d.text((64, 560), "Block width = the real GenRank score.", font=f_body, fill="#1d1b17")
d.text((64, H - 62), "출처: GenRank.com · 2026-52 · 2026-12-20", font=f_mono, fill="#1d1b17")

# tower: #8 at bottom ... #1 on top
top = CAT["rankings"][:8]
mx = top[0]["score"]
bx, by, bw, bh, gap = 790, 612, 420, 58, 12
for i, r in enumerate(sorted(top, key=lambda r: -r["rank"])):
    bg, fg = STYLE[r["rank"]]
    w = int(bw * (0.52 + 0.48 * (r["score"] / mx)))
    x1 = bx + (bw - w) // 2
    y1 = by - (i + 1) * (bh + gap) + gap
    d.rectangle([x1 + 9, y1 + 9, x1 + w + 9, y1 + bh + 9], fill="#d6c8ab")
    d.rectangle([x1, y1, x1 + w, y1 + bh], fill=bg, outline="#1d1b17", width=6)
    d.text((x1 + 16, y1 + 12), str(r["rank"]), font=f_mono, fill=fg)
    nm = r["name"] if len(r["name"]) <= 11 else r["name"][:10] + "…"
    d.text((x1 + 62, y1 + 10), nm, font=f_small, fill=fg)
    d.text((x1 + w - 82, y1 + 14), "%.1f" % r["score"], font=f_mono, fill=fg)
    if r["rank"] == 1:
        cx = x1 + w // 2
        d.polygon([(cx - 22, y1 - 8), (cx - 27, y1 - 32), (cx - 9, y1 - 19), (cx, y1 - 40), (cx + 9, y1 - 19), (cx + 27, y1 - 32), (cx + 22, y1 - 8)], fill="#d99a1e", outline="#1d1b17", width=4)
d.rectangle([bx - 14, by + gap, bx + bw + 14, by + gap + 22], fill="#1d1b17")

# stamp
st = "완벽"
d.rounded_rectangle([628, 520, 796, 600], radius=9, outline="#c43f1e", width=8)
d.rectangle([640, 532, 784, 588], outline="#c43f1e", width=2)
d.text((656, 530), st, font=f_h2, fill="#c43f1e")

out = os.path.join(ROOT, "docs", "thumbnail.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
img.save(out, "PNG")
print("wrote", out, img.size)
