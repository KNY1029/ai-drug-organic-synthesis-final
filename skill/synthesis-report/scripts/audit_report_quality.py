#!/usr/bin/env python3
"""
18-Point Automated Report Quality, Formatting, Evidence & Prose Gate
(modeled after datamining-final-project/experiment/audit_report_quality.py).

Exits 0 ONLY when ALL 18 gates PASS. Any single failure prints an exact
remediation target and exits 1 so the agent MUST repair and re-run.
"""
import re
import sys
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[3]
REPORT_MD = ROOT / "report" / "report.md"
REPORT_DOCX = ROOT / "report" / "report.docx"
SKILL_MD = ROOT / "skill" / "synthesis-report" / "SKILL.md"
RES_DIR = ROOT / "results" / "sumatriptan"
RAW_DIR = RES_DIR / "raw"
FIG_DIR = ROOT / "report" / "figures"

failures = []
passes = []


def gate(idx: int, name: str, ok: bool, detail: str = ""):
    tag = "PASS" if ok else "FAIL"
    msg = f"[{tag}] Gate {idx:02d} — {name}" + (f" ({detail})" if detail else "")
    print(msg)
    if ok:
        passes.append(idx)
    else:
        failures.append(msg)


def main():
    # Gate 01: report.docx exists
    gate(1, "report/report.docx exists", REPORT_DOCX.exists(), str(REPORT_DOCX))
    if not REPORT_DOCX.exists():
        sys.exit(1)

    doc = Document(str(REPORT_DOCX))
    paras = [p for p in doc.paragraphs if p.text.strip()]
    full_prose = "\n".join(p.text for p in paras)
    table_text = "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    all_text = full_prose + "\n" + table_text
    md_text = REPORT_MD.read_text(encoding="utf-8") if REPORT_MD.exists() else ""
    skill_text = SKILL_MD.read_text(encoding="utf-8") if SKILL_MD.exists() else ""

    # Gate 02: All required raw evidence files & attempt_log.md exist
    req_raw = [
        "candidate_screening.json", "aizynth_summary.json", "aizynth_route.json",
        "route_reactions.json", "askcos_raw.json", "parrot_raw.csv",
        "yieldbert_route_results.json", "drfp_route_results.json",
        "mopac_summary.json", "bp_mp_state_analysis.json", "model_versions.json",
        "synthex_full_8att_manifest.json", "synthex_agent_route.json",
    ]
    missing_raw = [f for f in req_raw if not (RAW_DIR / f).exists()]
    if not (RES_DIR / "attempt_log.md").exists():
        missing_raw.append("attempt_log.md")
    gate(2, "All required raw evidence files & attempt_log.md exist", not missing_raw, f"missing={missing_raw}")

    # Gate 03: All 7 figures exist
    req_figs = [
        "fig1_sumatriptan_route.png", "fig1b_sumatriptan_mechanism.png",
        "fig2_conditions_structures.png", "fig3_mopac_energy_profile.png",
        "fig4_bp_mp_phase_chart.png", "fig5_sumatriptan_homo_lumo.png",
        "fig6_3d_cpk_accessibility.png",
    ]
    missing_figs = [f for f in req_figs if not (FIG_DIR / f).exists()]
    gate(3, "All 7 PNG figures exist in report/figures/", not missing_figs, f"missing={missing_figs}")

    # Gate 04: Normal style explicitly 11.0pt
    n_pt = doc.styles["Normal"].font.size.pt if doc.styles["Normal"].font.size else None
    gate(4, "Normal style explicitly set to 11.0pt", n_pt == 11.0, f"actual={n_pt}pt")

    # Gate 05: All narrative body & bullet runs explicitly 11.0pt
    bad_runs = []
    for p in paras:
        txt = p.text.strip()
        if (re.match(r"^(표|그림)\s*\d+\.", txt) or re.match(r"^\d+(\.\d+)?\.?\s+", txt)
                or p.alignment == 1):
            continue
        for r in p.runs:
            if r.text.strip():
                sz = r.font.size.pt if r.font.size else None
                if sz != 11.0:
                    bad_runs.append((txt[:30], sz))
                    break
    gate(5, "All narrative body & card runs explicitly 11.0pt", not bad_runs, f"mismatched={bad_runs[:3]}")

    # Gate 06: Zero garbled encoding or raw LaTeX in report & SKILL.md
    bad_enc = []
    if "?? ??" in skill_text or "?? ??" in all_text:
        bad_enc.append("garbled '?? ??'")
    if "$" in md_text or "\\text{" in md_text:
        bad_enc.append("raw LaTeX '$' or '\\text{'")
    gate(6, "Zero garbled encoding or raw LaTeX math symbols", not bad_enc, f"issues={bad_enc}")

    # Gate 07: Zero course/assignment meta-commentary or inflated superlatives
    banned = ["100%", "완벽한", "수업 실습", "수업 예시", "가산점 항목", "기말 프로젝트 요구사항", "과제 루브릭", "Figure 0", "그림 0"]
    found_banned = [b for b in banned if b.lower() in all_text.lower()]
    gate(7, "Zero course/rubric meta-commentary or inflated superlatives", not found_banned, f"found={found_banned}")

    # Gate 08: Zero inline arrow chains (-> or →) in prose or table cells
    arrow_hits = [line[:45] for line in all_text.splitlines() if ("->" in line or "→" in line)]
    gate(8, "Zero inline arrow chains ('->' or '→') in prose/tables", not arrow_hits, f"found={arrow_hits[:3]}")

    # Gate 09: Self-contained Sections 1-5 (no CRLF/draft history leaked before Section 6)
    sec6_split = md_text.split("## 6.")[0] if "## 6." in md_text else md_text
    draft_leaks = [w for w in ["CRLF", "줄바꿈", "이전 초안", "폐기한", "160-worker"] if w in sec6_split]
    gate(9, "Sections 1-5 self-contained (trial-and-error confined to Sec 6 Table 7)", not draft_leaks, f"leaks={draft_leaks}")

    # Gate 10: Concise noun-phrase headings & trailing periods on H2 subsections
    h1s = re.findall(r"^##\s+(.+)$", md_text, flags=re.M)
    h2s = re.findall(r"^###\s+(.+)$", md_text, flags=re.M)
    bad_h2 = [h for h in h2s if not re.match(r"^\d+\.\d+\.\s+", h)]
    clause_h = [h for h in h1s + h2s if any(q in h for q in ["어떻게", "왜 ", "무엇을", "?"])]
    gate(10, "Noun-phrase headings & trailing periods on all H2 ('N.M.')", not bad_h2 and not clause_h, f"h1={len(h1s)}, h2={len(h2s)}, bad_h2={bad_h2}, clauses={clause_h}")

    # Gate 11: Top-level References & Significance/Limitations subsections present
    has_ref = any(h.startswith("7. 참고문헌") for h in h1s)
    has_sig = any("의의" in h and "한계" in h for h in h2s)
    gate(11, "Top-level '7. 참고문헌' and '6.1. 연구 의의 및 과학적 한계' present", has_ref and has_sig)

    # Gate 12: All tables <= 6 columns
    col_counts = [len(t.columns) for t in doc.tables]
    gate(12, "All tables have <= 6 columns (8 tables total)", len(doc.tables) == 8 and all(c <= 6 for c in col_counts), f"cols={col_counts}")

    # Gate 13: Booktabs academic table styling (#E8EAED header, #FFFFFF body, tblHeader)
    bad_tbl = []
    for ti, t in enumerate(doc.tables, 1):
        hdr_fills = {s.get(qn("w:fill")) for c in t.rows[0].cells for s in [c._tc.find(".//" + qn("w:shd"))] if s is not None}
        body_fills = {s.get(qn("w:fill")) for r in t.rows[1:] for c in r.cells for s in [c._tc.find(".//" + qn("w:shd"))] if s is not None}
        has_hdr = t.rows[0]._tr.find(".//" + qn("w:tblHeader")) is not None
        if hdr_fills != {"E8EAED"} or body_fills != {"FFFFFF"} or not has_hdr:
            bad_tbl.append(ti)
    gate(13, "Academic booktabs table styling (#E8EAED/#FFFFFF, tblHeader)", not bad_tbl, f"bad={bad_tbl}")

    # Gate 14: All summary/subset tables (표 1..표 8) carry source file pointers in captions
    tbl_caps = [p.text.strip() for p in paras if re.match(r"^표\s*\d+\.", p.text.strip())]
    missing_ptr = [c[:25] for c in tbl_caps if "results/sumatriptan/" not in c]
    gate(14, "All 8 table captions carry explicit source file pointers", len(tbl_caps) == 8 and not missing_ptr, f"caps={len(tbl_caps)}, missing_ptr={missing_ptr}")

    # Gate 15: All 7 figures embedded with 7 matching captions
    fig_caps = [p.text.strip() for p in paras if re.match(r"^그림\s*\d+\.", p.text.strip())]
    gate(15, "All 7 figures embedded with 7 matching captions", len(doc.inline_shapes) == 7 and len(fig_caps) == 7, f"imgs={len(doc.inline_shapes)}, caps={len(fig_caps)}")

    # Gate 16: Visual-prose rhythm (zero consecutive figures without connecting prose)
    md_blocks = [b.strip() for b in md_text.splitlines() if b.strip()]
    consec_figs = 0
    for a, b in zip(md_blocks, md_blocks[1:]):
        if a.startswith("![") and b.startswith("!["):
            consec_figs += 1
    gate(16, "Visual-prose rhythm (0 consecutive figures without connecting prose)", consec_figs == 0, f"consecutive_pairs={consec_figs}")

    # Gate 17: Humanizer check — minimal 'not-X-but-Y' ('~가 아니라') formulaic contrasts
    not_x_cnt = len(re.findall(r"아니라", full_prose))
    gate(17, "Humanizer check: restrained 'not-X-but-Y' contrasts (<= 2)", not_x_cnt <= 2, f"count={not_x_cnt}")

    # Gate 18: Estimated/verified length well within <= 20-page budget
    char_cnt = len(full_prose)
    gate(18, "Concise report volume within <= 20-page budget", 4500 <= char_cnt <= 14000, f"prose_chars={char_cnt}")

    print(f"\nSUMMARY: {len(passes)}/18 PASSED, {len(failures)} FAILED")
    if failures:
        print("ACTION REQUIRED: Fix EVERY failed gate above, regenerate report/report.docx, and re-run audit_report_quality.py.")
        sys.exit(1)
    print("ALL 18 AUTOMATED GATES PASSED!")


if __name__ == "__main__":
    main()
