"""
공통 Markdown -> DOCX 변환 템플릿 (md_to_docx_template.py)

- 맑은 고딕(Malgun Gothic) 기본 적용
- --font-size 11 옵션으로 딥러닝기초 본문 11pt 고정 규칙 준수 가능
- 제목(#, ##, ###), 인용(>), 불릿(-), 번호 목록, 간단한 마크다운 표(|...|) 및 이미지(![alt](path)) 지원
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from docx import Document
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor


IMG_RE = re.compile(r"^!\[(.*?)\]\((.*?)\)$")


def set_font(run, name: str = "Malgun Gothic", size: float = 11.0, bold: bool = False, color=None):
    run.font.name = name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), name)
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_markdown_table(doc: Document, table_lines: list[str], font_size: float):
    rows = []
    for idx, line in enumerate(table_lines):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if idx == 1 and all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)
    if not rows:
        return
    cols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=cols)
    table.style = "Table Grid"
    for r_idx, row in enumerate(rows):
        for c_idx in range(cols):
            text = row[c_idx] if c_idx < len(row) else ""
            cell = table.cell(r_idx, c_idx)
            # Academic table style: light neutral gray header (#E8EAED) + pure white body rows
            if r_idx == 0:
                cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="E8EAED"/>'))
            p = cell.paragraphs[0]
            run = p.add_run(re.sub(r"\*\*(.*?)\*\*", r"\1", text))
            set_font(run, size=max(font_size - 1.0, 9.0), bold=(r_idx == 0), color=(26, 26, 26))


def convert(md_path: Path, docx_path: Path, body_size: float = 11.0):
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)

    lines = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("|") and s.endswith("|"):
            tbl = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl.append(lines[i])
                i += 1
            add_markdown_table(doc, tbl, body_size)
            continue
        i += 1

        if s in ("", "---"):
            continue
        m_img = IMG_RE.match(s)
        if m_img:
            alt, rel = m_img.groups()
            img_path = (md_path.parent / rel).resolve()
            if img_path.exists():
                p = doc.add_paragraph()
                p.add_run().add_picture(str(img_path), width=Inches(5.8))
                if alt:
                    cap = doc.add_paragraph()
                    set_font(cap.add_run(alt), size=9.5, color=(71, 85, 105))
            continue

        if s.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(8)
            set_font(p.add_run(s[2:].strip()), size=body_size + 5.0, bold=True, color=(27, 54, 93))
        elif s.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(4)
            set_font(p.add_run(s[3:].strip()), size=body_size + 2.5, bold=True, color=(44, 82, 130))
        elif s.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(3)
            set_font(p.add_run(s[4:].strip()), size=body_size + 1.0, bold=True, color=(30, 41, 59))
        elif s.startswith("- "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.first_line_indent = Inches(-0.15)
            p.paragraph_format.line_spacing = 1.2
            set_font(p.add_run("• " + re.sub(r"\*\*(.*?)\*\*", r"\1", s[2:])), size=body_size)
        else:
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.2
            set_font(p.add_run(re.sub(r"\*\*(.*?)\*\*", r"\1", s)), size=body_size)

    doc.save(docx_path)
    print(f"[md_to_docx] Saved {docx_path} (body={body_size}pt)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert Markdown report to DOCX.")
    parser.add_argument("input_md", type=Path)
    parser.add_argument("output_docx", type=Path)
    parser.add_argument("--font-size", type=float, default=11.0, help="Body font size in pt (default: 11.0)")
    args = parser.parse_args()
    convert(args.input_md, args.output_docx, args.font_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
