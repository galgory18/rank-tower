#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docs/proposal_ko.md → docs/RANK_TOWER_기획서.pdf (single file, ready for 컴:온 upload)."""
import os, re
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, Preformatted

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs", "proposal_ko.md")
OUT = os.path.join(ROOT, "docs", "RANK_TOWER_기획서.pdf")

pdfmetrics.registerFont(TTFont("NotoKR", "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"))
pdfmetrics.registerFont(TTFont("NotoSerifKR", "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"))
pdfmetrics.registerFont(TTFont("NotoMonoKR", "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf"))

INK = colors.HexColor("#1d1b17"); VERM = colors.HexColor("#c43f1e"); PAPER = colors.HexColor("#f3e9d6"); MUT = colors.HexColor("#57503f")
styles = {
    "h1": ParagraphStyle("h1", fontName="NotoSerifKR", fontSize=22, leading=28, textColor=INK, spaceBefore=6, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="NotoSerifKR", fontSize=15, leading=20, textColor=VERM, spaceBefore=12, spaceAfter=5),
    "h3": ParagraphStyle("h3", fontName="NotoKR", fontSize=11.5, leading=16, textColor=INK, spaceBefore=8, spaceAfter=3),
    "p": ParagraphStyle("p", fontName="NotoKR", fontSize=9.6, leading=15, textColor=INK, spaceAfter=5),
    "li": ParagraphStyle("li", fontName="NotoKR", fontSize=9.6, leading=14.5, textColor=INK, leftIndent=12, bulletIndent=2, spaceAfter=2),
    "q": ParagraphStyle("q", fontName="NotoKR", fontSize=9.4, leading=14, textColor=MUT, leftIndent=10, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="NotoKR", fontSize=8.6, leading=12, textColor=INK),
    "cellh": ParagraphStyle("cellh", fontName="NotoKR", fontSize=8.6, leading=12, textColor=colors.white),
    "mono": ParagraphStyle("mono", fontName="NotoMonoKR", fontSize=8.4, leading=12, textColor=INK, backColor=colors.HexColor("#f7f1e3"), borderPadding=4, spaceAfter=5),
}


def inline(s):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r'<font name="NotoMonoKR" size="8.8">\1</font>', s)
    return s


def main():
    lines = open(SRC, encoding="utf-8").read().splitlines()
    flow = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j = i + 1
            buf = []
            while j < len(lines) and not lines[j].startswith("```"):
                buf.append(lines[j]); j += 1
            flow.append(Preformatted("\n".join(buf), styles["mono"]))
            i = j + 1; continue
        if ln.startswith("# "):
            flow.append(Paragraph(inline(ln[2:]), styles["h1"])); i += 1; continue
        if ln.startswith("## "):
            flow.append(HRFlowable(width="100%", thickness=0.8, color=INK, spaceBefore=6, spaceAfter=2))
            flow.append(Paragraph(inline(ln[3:]), styles["h2"])); i += 1; continue
        if ln.startswith("### "):
            flow.append(Paragraph(inline(ln[4:]), styles["h3"])); i += 1; continue
        if ln.startswith(">"):
            flow.append(Paragraph(inline(ln.lstrip("> ")), styles["q"])); i += 1; continue
        if ln.strip() == "---":
            flow.append(Spacer(1, 3)); i += 1; continue
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            rows = []
            def cells(r): return [c.strip() for c in r.strip().strip("|").split("|")]
            head = cells(ln); i += 2
            body = []
            while i < len(lines) and lines[i].startswith("|"):
                body.append(cells(lines[i])); i += 1
            data = [[Paragraph(inline(c), styles["cellh"]) for c in head]]
            for r in body:
                r = (r + [""] * len(head))[:len(head)]
                data.append([Paragraph(inline(c), styles["cell"]) for c in r])
            ncol = len(head)
            w = (A4[0] - 36 * mm) / ncol
            widths = [w * (1.25 if j == 0 else 1.0) for j in range(ncol)]
            tot = sum(widths); widths = [x * (A4[0] - 36 * mm) / tot for x in widths]
            t = Table(data, colWidths=widths, repeatRows=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b9ad95")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#fbf5e7")),
                ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]))
            flow.append(Spacer(1, 3)); flow.append(t); flow.append(Spacer(1, 6))
            continue
        if re.match(r"^\s*[-*] ", ln):
            flow.append(Paragraph(inline(re.sub(r"^\s*[-*] ", "", ln)), styles["li"], bulletText="•")); i += 1; continue
        if re.match(r"^\s*\d+\. ", ln):
            num = re.match(r"^\s*(\d+)\. ", ln).group(1)
            flow.append(Paragraph(inline(re.sub(r"^\s*\d+\. ", "", ln)), styles["li"], bulletText=num + ".")); i += 1; continue
        if ln.strip() == "":
            i += 1; continue
        flow.append(Paragraph(inline(ln.strip()), styles["p"])); i += 1

    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="RANK TOWER — 게임 기획서", author="문정우")

    def on_page(c, d):
        c.saveState(); c.setFillColor(MUT); c.setFont("NotoMonoKR", 7.5)
        c.drawString(18 * mm, 9 * mm, "RANK TOWER — 게임 기획서 v1.0 · 데이터 출처: GenRank.com")
        c.drawRightString(A4[0] - 18 * mm, 9 * mm, "%d" % d.page)
        c.restoreState()

    doc.build(flow, onFirstPage=on_page, onLaterPages=on_page)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
