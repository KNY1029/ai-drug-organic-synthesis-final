#!/usr/bin/env python3
"""
Markdown-to-DOCX compiler matching the exact typography, color palette,
paragraphing, strict bold-placement, and three-line booktabs table style of
datamining-final-project:
- Page margins: 0.65" all around (content width 7.20"), centered gray page-number footer
- Fonts: Calibri (ASCII/Latin/numbers) + Malgun Gothic (Korean), 11.0pt body text
- Title (# ): Centered 15.5pt Bold #1A1A1A; Subtitle (*...*): Centered 10.5pt Italic #2D3748
- H1 (## ): 13.5pt Bold #1A1A1A with subtle bottom border (#D1D5DB), keep_with_next
- H2 (### ): 10.8pt Bold #2D3748, keep_with_next
- Body paragraphs: 11.0pt Regular #1A1A1A, line_spacing 1.12, space_after 4pt, keep_together
- Topic / Section 6.1 Cards (- **Lead-in**: body): 11.0pt, left_indent 0.12", bold lead-in ONLY + regular body
- Table titles (표 N. ... / Table N. ...): 9.0pt Bold #2D3748, keep_with_next
- Tables: Three-line booktabs borders (no vertical lines), #E8EAED header, #FFFFFF body,
  8.5pt font, Col 0 bold + Col 1..n regular, explicit w:tcMar cell padding, w:tblHeader,
  w:cantSplit on EVERY row, proportional widths = 7.20"
- Figures (![caption](path)): Centered 6.25" width + centered 8.6pt Italic non-bold #4B5563 caption
- References (## 7. 참고문헌): 8.4pt Regular #1A1A1A, numbered 1..N with 0.20" hanging indent
"""

# --- UTF-8 console guard ---------------------------------------------------
# Reproduction runs must not die on a print(). Consoles whose default encoding
# is not UTF-8 (e.g. Korean Windows cp949) cannot encode characters such as the
# em dash, so stdout/stderr are re-encoded here before any output happens.
import sys as _sys

for _stream in (_sys.stdout, _sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):  # non-reconfigurable stream (e.g. piped buffer)
        pass
# ---------------------------------------------------------------------------

import argparse
import re
from pathlib import Path
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HEADER_BG = "E8EAED"
BODY_BG = "FFFFFF"
BORDER_COLOR = "D1D5DB"
HEADER_BOTTOM_BORDER = "9CA3AF"
TEXT_DARK = RGBColor(0x1A, 0x1A, 0x1A)
H2_COLOR = RGBColor(0x2D, 0x37, 0x48)
MUTED_GRAY = RGBColor(0x4B, 0x55, 0x63)

PAGE_MARGIN = Inches(0.65)
CONTENT_WIDTH_IN = 7.20
FIG_WIDTH = Inches(6.25)


def set_run_font(run, size_pt: float, bold: bool = False, italic: bool = False, color: RGBColor = TEXT_DARK):
    run.font.name = "Calibri"
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), "Calibri")
    rFonts.set(qn("w:hAnsi"), "Calibri")
    rFonts.set(qn("w:cs"), "Calibri")
    rFonts.set(qn("w:eastAsia"), "Malgun Gothic")


def add_formatted_runs(p, text: str, size_pt: float, base_bold: bool = False, base_italic: bool = False, color: RGBColor = TEXT_DARK, allow_inline_bold: bool = True):
    # Code spans are taken out of the text before emphasis is looked for, and
    # their contents are never scanned for `*`. Stripping the backticks first,
    # as this did, let the notation inside a span act as an emphasis marker:
    # `*Br` and `*Cl`, SynthEx's attachment points, became one italic span.
    for part in re.split(r"(`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("`") and part.endswith("`") and len(part) > 2:
            r = p.add_run(part[1:-1])
            set_run_font(r, size_pt, bold=base_bold, italic=base_italic, color=color)
            continue
        _add_emphasis_runs(p, part, size_pt, base_bold, base_italic, color, allow_inline_bold)


def _add_emphasis_runs(p, text: str, size_pt: float, base_bold: bool, base_italic: bool, color: RGBColor, allow_inline_bold: bool):
    # A `*` only opens emphasis when a non-space follows it, and only closes
    # emphasis when a non-space precedes it (CommonMark's flanking rule). The
    # plain `\*...\*` pattern that was here ignored that, so the two antibonding
    # orbitals in `C=O의 π* 오비탈 ... 인돌 π* 계에` were read as one pair of
    # emphasis markers and the whole sentence between them came out italic.
    tokens = re.split(r"(\*\*(?!\s).*?(?<!\s)\*\*|\*(?!\s)[^*]*?(?<!\s)\*)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            r = p.add_run(tok[2:-2])
            set_run_font(r, size_pt, bold=(True if allow_inline_bold else base_bold), italic=base_italic, color=color)
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            r = p.add_run(tok[1:-1])
            set_run_font(r, size_pt, bold=base_bold, italic=True, color=color)
        else:
            r = p.add_run(tok)
            set_run_font(r, size_pt, bold=base_bold, italic=base_italic, color=color)


def set_cell_bg(cell, color_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    tcPr.append(shd)


def set_cell_margins(cell, top=34, bottom=34, left=70, right=70):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, v in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side, val, sz, col in (
        ("top", "single", "6", HEADER_BOTTOM_BORDER),
        ("bottom", "single", "6", HEADER_BOTTOM_BORDER),
        ("insideH", "single", "4", BORDER_COLOR),
        ("left", "none", "0", "auto"),
        ("right", "none", "0", "auto"),
        ("insideV", "none", "0", "auto"),
    ):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), val)
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), col)
        borders.append(el)
    tblPr.append(borders)


def set_cell_bottom_border(cell, color_hex=HEADER_BOTTOM_BORDER, sz="8"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), sz)
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), color_hex)
    tcBorders.append(bottom)
    tcPr.append(tcBorders)


def set_row_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def add_footer(doc):
    for section in doc.sections:
        footer = section.footer
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p.add_run("AI신약 유기합성학 기말 프로젝트 — 수마트립탄(Sumatriptan) 합성 경로·조건·수율 분석  |  Page ")
        set_run_font(r1, 8.0, color=MUTED_GRAY)
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        p._p.append(fld)


def compute_col_widths(headers: list[str], rows: list[list[str]]) -> list[Inches]:
    n = len(headers)
    weights = []
    for c in range(n):
        max_len = max([len(headers[c])] + [len(r[c]) if c < len(r) else 1 for r in rows])
        w = max(0.75, min(2.8, (max_len ** 0.58) * 0.32))
        weights.append(w)
    total_w = sum(weights)
    return [Inches(CONTENT_WIDTH_IN * w / total_w) for w in weights]


def add_markdown_table(doc: Document, table_lines: list[str], table_font_pt: float = 8.5):
    parsed = []
    alignments = []
    for idx, line in enumerate(table_lines):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if idx == 1 and all(re.match(r"^:?-{2,}:?$", c) for c in cells):
            for c in cells:
                if c.startswith(":") and c.endswith(":"):
                    alignments.append(WD_ALIGN_PARAGRAPH.CENTER)
                elif c.endswith(":"):
                    alignments.append(WD_ALIGN_PARAGRAPH.RIGHT)
                else:
                    alignments.append(WD_ALIGN_PARAGRAPH.LEFT)
            continue
        parsed.append(cells)
    if not parsed:
        return
    headers = parsed[0]
    rows = parsed[1:]
    if not alignments:
        alignments = [WD_ALIGN_PARAGRAPH.LEFT] * len(headers)

    col_widths = compute_col_widths(headers, rows)
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    set_table_borders(table)

    hdr = table.rows[0]
    set_row_cant_split(hdr)
    set_row_header(hdr)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.width = col_widths[i]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_bg(cell, HEADER_BG)
        set_cell_margins(cell, top=46, bottom=46, left=70, right=70)
        set_cell_bottom_border(cell)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        if i < len(alignments):
            p.alignment = alignments[i]
        add_formatted_runs(p, h, table_font_pt, base_bold=True, color=TEXT_DARK, allow_inline_bold=True)

    keep_all = len(rows) <= 8
    for r_idx, r_data in enumerate(rows):
        row = table.add_row()
        set_row_cant_split(row)
        for i in range(len(headers)):
            val = r_data[i] if i < len(r_data) else ""
            cell = row.cells[i]
            cell.width = col_widths[i]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_bg(cell, BODY_BG)
            set_cell_margins(cell, top=34, bottom=34, left=70, right=70)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.04
            if keep_all and r_idx < len(rows) - 1:
                p.paragraph_format.keep_with_next = True
            if i < len(alignments):
                p.alignment = alignments[i]
            add_formatted_runs(
                p,
                val.replace("<br>", "\n"),
                table_font_pt,
                base_bold=(i == 0),
                color=TEXT_DARK,
                allow_inline_bold=(i == 0),
            )


def _warn_layout_traps(lines: list[str]) -> list[str]:
    """Name markdown that will not render the way the standard describes.

    Two shapes look right in markdown and come out wrong in the DOCX without
    any error: a figure caption written as its own paragraph (rendered as 11pt
    body text instead of the 8.6pt italic keep_together caption, so Gate 14
    fails), and a bullet whose lead-in is not bold or not separated the way the
    card rule expects (never becomes an indented card, so Gate 16 counts zero).
    Both wastes a review round guessing. Warnings only: the caller still builds.
    """
    traps: list[str] = []
    for no, raw in enumerate(lines, 1):
        s = raw.strip()
        if re.match(r"^(그림|Figure)\s*\d+\.", s) and not s.startswith("!["):
            traps.append(
                f"  line {no}: caption written as its own paragraph -> renders as 11pt body text, "
                "not an 8.6pt keep_together caption. Use ![그림 N. ...](figures/file.png){width=...}"
            )
        elif s.startswith(("- ", "* ", "• ")) and "**" in s and not re.match(
            r"^[-*•]\s+\*\*(.+?)\*\*(\s*[:：.]\s*)(.+)$", s
        ):
            traps.append(
                f"  line {no}: bullet with bold text is not a card -> '{s[:50]}...' "
                "must read '- **Lead**: body' to get the indented card layout"
            )
    if traps:
        print(f"[md_to_docx] {len(traps)} layout warning(s):")
        for t in traps:
            print(t)
    return traps


def convert(md_path: Path, docx_path: Path, body_size: float = 11.0, table_size: float = 8.5):
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(body_size)
    rPr = normal._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), "Calibri")
    rFonts.set(qn("w:hAnsi"), "Calibri")
    rFonts.set(qn("w:eastAsia"), "Malgun Gothic")

    for section in doc.sections:
        section.top_margin = PAGE_MARGIN
        section.bottom_margin = PAGE_MARGIN
        section.left_margin = PAGE_MARGIN
        section.right_margin = PAGE_MARGIN
        section.footer_distance = Inches(0.35)

    add_footer(doc)

    lines = md_path.read_text(encoding="utf-8").splitlines()
    _warn_layout_traps(lines)
    base_dir = md_path.parent
    i = 0
    seen_title = False
    in_references = False

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        # Markdown table block
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            tbl_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            add_markdown_table(doc, tbl_lines, table_font_pt=table_size)
            continue

        # Document Title (# ...)
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, stripped[2:].strip(), 15.5, base_bold=True, color=TEXT_DARK)
            seen_title = True
            i += 1
            continue

        # Centered subtitle immediately following title (*...*)
        if seen_title and stripped.startswith("*") and stripped.endswith("*") and not stripped.startswith("**"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(6)
            add_formatted_runs(p, stripped[1:-1].strip(), 10.5, base_bold=False, base_italic=True, color=H2_COLOR, allow_inline_bold=False)
            seen_title = False
            i += 1
            continue
        seen_title = False

        # H1 (## ...)
        if stripped.startswith("## "):
            h1_txt = stripped[3:].strip()
            in_references = ("참고문헌" in h1_txt) or ("reference" in h1_txt.lower())
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, h1_txt, 13.5, base_bold=True, color=TEXT_DARK)
            pPr = p._p.get_or_add_pPr()
            pBdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:space"), "2")
            bottom.set(qn("w:color"), BORDER_COLOR)
            pBdr.append(bottom)
            pPr.append(pBdr)
            i += 1
            continue

        # H2 (### ...)
        if stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(7)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, stripped[4:].strip(), 10.8, base_bold=True, color=H2_COLOR)
            i += 1
            continue

        # Figure (![caption](path) or ![caption](path){width=5.4})
        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)(?:\{width=([\d.]+)\})?(?:\{.*\})?$", stripped)
        if m_img:
            cap, rel_path, custom_w = m_img.group(1).strip(), m_img.group(2).strip(), m_img.group(3)
            img_path = (base_dir / rel_path).resolve()
            fig_w = Inches(float(custom_w)) if custom_w else FIG_WIDTH
            if img_path.exists():
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(4)
                p_img.paragraph_format.space_after = Pt(0)
                p_img.paragraph_format.keep_with_next = True
                p_img.add_run().add_picture(str(img_path), width=fig_w)
            if cap:
                p_cap = doc.add_paragraph()
                p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_cap.paragraph_format.space_before = Pt(2)
                p_cap.paragraph_format.space_after = Pt(6)
                p_cap.paragraph_format.keep_together = True
                add_formatted_runs(p_cap, cap, 8.6, base_bold=False, base_italic=True, color=MUTED_GRAY, allow_inline_bold=False)
            i += 1
            continue

        # Table title (표 N. ... or Table N. ...)
        if re.match(r"^(표|Table)\s*\d+[\.\:]", stripped):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, stripped, 9.0, base_bold=True, color=H2_COLOR)
            i += 1
            continue

        # Numbered reference item in Section 7 References (8.4pt Regular, 0.20" hanging indent)
        if in_references and re.match(r"^\d+\.\s+", stripped):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.left_indent = Inches(0.20)
            p.paragraph_format.first_line_indent = Inches(-0.20)
            add_formatted_runs(p, stripped, 8.5, base_bold=False, color=TEXT_DARK, allow_inline_bold=False)
            i += 1
            continue

        # Indented Topic / Section 6.1 Card (- **Lead-in**: body text)
        m_card = re.match(r"^[-*•]\s+\*\*(.+?)\*\*(\s*[:：.]\s*)(.+)$", stripped)
        if m_card:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.10
            p.paragraph_format.left_indent = Inches(0.12)
            p.paragraph_format.keep_together = True
            r_lead = p.add_run(m_card.group(1) + m_card.group(2).rstrip() + " ")
            set_run_font(r_lead, body_size, bold=True, color=TEXT_DARK)
            add_formatted_runs(p, m_card.group(3), body_size, base_bold=False, color=TEXT_DARK, allow_inline_bold=False)
            i += 1
            continue

        # Standard flowing academic body paragraph (11.0pt Regular, zero bold)
        #
        # No keep_together here. A body paragraph that refuses to break runs
        # whole to the next page the moment it does not fit, and the tail of
        # the page it left stays blank -- 2.1 in on one page of the reference
        # report, 2.8 in on another. Academic prose is expected to carry
        # across a page break, so the paragraph breaks and the widow/orphan
        # control below keeps at least two lines on each side of the break.
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.12
        p.paragraph_format.widow_control = True
        add_formatted_runs(p, stripped, body_size, base_bold=False, color=TEXT_DARK, allow_inline_bold=False)
        i += 1

    docx_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(docx_path))
    print(f"[md_to_docx_shared] Saved {docx_path} (Data Mining style, body={body_size}pt, table={table_size}pt)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_md", type=Path)
    ap.add_argument("output_docx", type=Path)
    ap.add_argument("--font-size", type=float, default=11.0)
    ap.add_argument("--table-font-size", type=float, default=8.5)
    args = ap.parse_args()
    convert(args.input_md, args.output_docx, body_size=args.font_size, table_size=args.table_font_size)


if __name__ == "__main__":
    main()
