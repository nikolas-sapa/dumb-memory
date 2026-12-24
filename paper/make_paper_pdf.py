#!/usr/bin/env python3
"""Render paper/paper.md to an arXiv-style PDF (ReportLab, stdlib)."""
import os, re, subprocess, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "paper", "paper.md")
PDF = os.path.join(ROOT, "paper", "paper.pdf")
sys.path.insert(0, ROOT)

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, HRFlowable, Image)

INK = HexColor("#111111"); SOFT = HexColor("#555555"); HAIR = HexColor("#cccccc")
ACC = HexColor("#7a1f1f")

def build_styles():
    def st(n, **kw):
        base = dict(fontName="Times-Roman", fontSize=10, leading=13.8, textColor=INK, spaceAfter=5)
        base.update(kw); return ParagraphStyle(n, **base)
    return {
        "title": st("title", fontName="Times-Bold", fontSize=17, leading=21, spaceAfter=8),
        "author": st("author", fontName="Times-Italic", fontSize=9.5, leading=12.5, spaceAfter=10),
        "h2": st("h2", fontName="Times-Bold", fontSize=12.5, leading=15, spaceBefore=13, spaceAfter=5),
        "h3": st("h3", fontName="Times-Bold", fontSize=10.5, leading=13, spaceBefore=9, spaceAfter=3),
        "p": st("p"),
        "cell": st("cell", fontSize=8.4, leading=10.8, spaceAfter=0),
        "cellh": st("cellh", fontSize=8.4, leading=10.8, spaceAfter=0),
        "code": st("code", fontName="Courier", fontSize=7.8, leading=10.2, spaceAfter=0),
        "bib": st("bib", fontSize=9, leading=12.4, spaceAfter=3),
    }

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r"<font face='Courier' size='8.2'>\1</font>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<link href="\2" color="#7a1f1f"><u>\1</u></link>', t)
    t = re.sub(r"(?<![\"'>=\w])(https?://[^\s<>)]+)", r'<link href="\1" color="#7a1f1f"><u>\1</u></link>', t)
    return t

def hf(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 6.6); canvas.setFillColor(SOFT)
    canvas.drawString(20*mm, A4[1]-12*mm, "BM25 BEATS THE EMBEDDINGS — dumb-memory study DUMB-MEMORY-V1")
    canvas.drawCentredString(A4[0]/2, 9*mm, str(doc.page))
    canvas.restoreState()

def make_table(rows, S, width):
    data = [[Paragraph(f"<b>{inline(c)}</b>", S["cellh"]) for c in rows[0]]]
    for r in rows[1:]:
        data.append([Paragraph(inline(c), S["cell"]) for c in r])
    n = len(rows[0])
    t = Table(data, colWidths=[width/n]*n, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("LINEBELOW", (0,0), (-1,0), 0.7, INK),
        ("LINEBELOW", (0,-1), (-1,-1), 0.7, INK),
        ("LINEBELOW", (0,0), (-1,1), 0, INK),
        ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 3), ("VALIGN", (0,0), (-1,-1), "TOP"),
    ]))
    return t

def generate_tables():
    """Generate MAIN_TABLE / PAIRED / PER_TYPE markdown from committed artifacts."""
    import json
    from collections import defaultdict
    results = os.path.join(ROOT, "results")
    arms, order = {}, ["lastk", "grep", "fts5", "vec", "fullctx"]
    for arm in order:
        p = os.path.join(results, f"final_{arm}.jsonl")
        if os.path.exists(p):
            arms[arm] = [json.loads(l) for l in open(p)]
    main = ["| arm | n | accuracy | tokens/question | $/question | p50/p95 latency |",
            "|---|---|---|---|---|---|"]
    for arm in order:
        if arm not in arms: continue
        rs = arms[arm]; n = len(rs)
        acc = sum(1 for r in rs if r["verdict"] == "C") / n
        tok = sum(r["in_tokens"] + r["out_tokens"] for r in rs) / n
        cost = sum(r["answer_cost"] + r["judge_cost"] for r in rs) / n
        lat = sorted(r["answer_latency_s"] for r in rs)
        main.append(f"| `{arm}` | {n} | {acc:.3f} | {tok:,.0f} | ${cost:.4f} | "
                    f"{lat[n//2]:.1f}s / {lat[int(n*0.95)-1]:.1f}s |")
    paired = ["| comparison | delta (accuracy) | 95% bootstrap CI | sign test p | n |",
              "|---|---|---|---|---|"]
    from src.dumbmemory import stats as st
    base = {r["qid"]: r["verdict"] == "C" for r in arms["grep"]}
    for arm in order:
        if arm == "grep" or arm not in arms: continue
        b = {r["qid"]: r["verdict"] == "C" for r in arms[arm]}
        common = sorted(set(base) & set(b))
        res = st.analyze({q: (b[q], base[q]) for q in common})
        paired.append(f"| `{arm}` vs `grep` | {res['observed_delta']:+.3f} | "
                      f"[{res['ci95'][0]:+.3f}, {res['ci95'][1]:+.3f}] | {res['p_value']:.4f} | {res['n']} |")
    types = defaultdict(dict)
    for arm, rs in arms.items():
        for r in rs:
            types[r["qtype"]].setdefault(r["qid"], {})[arm] = r["verdict"] == "C"
    per = ["| question type | " + " | ".join(f"`{a}`" for a in arms) + " | n |",
           "|---|" + "---|" * (len(arms) + 1)]
    for tname, qs in sorted(types.items()):
        row = [f"{tname}"]
        for arm in arms:
            vals = [q[arm] for q in qs.values() if arm in q]
            row.append(f"{sum(vals)/len(vals):.2f}" if vals else "—")
        row.append(str(len(qs)))
        per.append("| " + " | ".join(row) + " |")
    return "\n".join(main), "\n".join(paired), "\n".join(per)

def main():
    md = open(MD).read()
    main_t, paired_t, per_t = generate_tables()
    md = md.replace("{{MAIN_TABLE}}", main_t).replace("{{PAIRED}}", paired_t).replace("{{PER_TYPE}}", per_t)
    lines = md.splitlines()
    S = build_styles()
    doc = BaseDocTemplate(PDF, pagesize=A4, leftMargin=22*mm, rightMargin=22*mm,
                          topMargin=20*mm, bottomMargin=20*mm,
                          title="Grep beats the haystack", author="dumb-memory")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
    doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=hf)])
    story, i = [], 0
    in_code = False; code_buf = []
    while i < len(lines):
        s = lines[i].rstrip()
        if s.startswith("```"):
            if in_code:
                story.append(Table([[Paragraph("<br/>".join(html.escape(l) for l in code_buf), S["code"])]],
                                   colWidths=[doc.width-8*mm],
                                   style=TableStyle([("BACKGROUND",(0,0),(-1,-1),HexColor("#f5f5f2")),
                                                     ("BOX",(0,0),(-1,-1),0.4,HAIR),
                                                     ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
                                                     ("LEFTPADDING",(0,0),(-1,-1),8)])))
                story.append(Spacer(1,6)); code_buf = []
            in_code = not in_code; i += 1; continue
        if in_code:
            code_buf.append(s); i += 1; continue
        if not s.strip():
            i += 1; continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in row):
                    rows.append(row)
                i += 1
            story.append(make_table(rows, S, doc.width)); story.append(Spacer(1, 8))
            continue
        m_fig = re.match(r"!\[([^\]]*)\]\((figs/[^)]+)\)", s)
        if m_fig:
            from reportlab.lib.utils import ImageReader
            fp = os.path.join(ROOT, "paper", m_fig.group(2))
            if os.path.exists(fp):
                ir = ImageReader(fp); iw, ih = ir.getSize()
                w = doc.width * 0.92; h = ih * w / iw
                story.append(Spacer(1, 6))
                story.append(Image(fp, width=w, height=h))
                story.append(Paragraph(f"<i>{m_fig.group(1)}</i>",
                             ParagraphStyle('cap', parent=S['p'], fontSize=8, textColor=SOFT, alignment=1)))
                story.append(Spacer(1, 6))
            i += 1; continue
        if s.startswith("# "):
            story.append(Paragraph(inline(s[2:]), S["title"])); i += 1; continue
        if s.startswith("## "):
            story.append(Paragraph(inline(s[3:]), S["h2"]))
            story.append(HRFlowable(width="100%", thickness=0.4, color=HAIR, spaceAfter=5))
            i += 1; continue
        if s.startswith("### "):
            story.append(Paragraph(inline(s[4:]), S["h3"])); i += 1; continue
        if s.startswith("---") and set(s) <= {"-"}:
            i += 1; continue
        if s.startswith("*") and s.endswith("*") and "Author:" in s:
            story.append(Paragraph(inline(s.strip("*")), S["author"])); i += 1; continue
        buf, i = [s.strip()], i + 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("#", "|", "```")) or (nxt.startswith("---") and set(nxt) <= {"-"}):
                break
            buf.append(nxt); i += 1
        story.append(Paragraph(inline(" ".join(buf)), S["p"]))
    doc.build(story)
    print("paper PDF:", PDF)

if __name__ == "__main__":
    main()
