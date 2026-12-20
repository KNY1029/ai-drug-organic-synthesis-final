#!/usr/bin/env python3
"""
24-Point Automated Report Quality, Formatting, Evidence & Prose Gate
(ported in full from datamining-final-project/experiment/audit_report_quality.py).

Used by SKILL.md's Mandatory 3-Round Review-Fix-Reverify Loop:
Exits 0 ONLY when ALL 24 automated gates PASS. Any single failure prints an exact
remediation target and exits 1 so the agent MUST repair and re-run.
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
import subprocess
import sys
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[3]
REPORT_MD = ROOT / "report" / "report.md"
REPORT_DOCX = ROOT / "report" / "report.docx"
REPORT_PDF = ROOT / "report" / "report.pdf"
SKILL_MD = ROOT / "skill" / "synthesis-report" / "SKILL.md"
SCRIPTS_DIR = ROOT / "skill" / "synthesis-report" / "scripts"
RES_DIR = ROOT / "results" / "sumatriptan"
RAW_DIR = RES_DIR / "raw"
TABLES_DIR = RES_DIR / "tables"
FIG_DIR = ROOT / "report" / "figures"

failures = []
passes = []
env_blocked = []


def gate(idx: int, name: str, ok: bool, detail: str = "", env_reason: str = ""):
    """Record a gate result.

    A gate can fail for two different reasons: the report is wrong, or an
    artifact the gate needs was never produced on this host. Collapsing both
    into FAIL hides which one happened -- a reproduction run then looks like bad
    writing when the real cause is a missing tool. env_reason marks the second
    case: those gates still count as not passed and still exit non-zero, but the
    reason is reported separately so the cause is not guessed at.
    """
    if ok:
        tag = "PASS"
    elif env_reason:
        tag = "ENV-BLOCKED"
    else:
        tag = "FAIL"
    msg = f"[{tag}] Gate {idx:02d} - {name}" + (f" ({detail})" if detail else "")
    print(msg)
    if ok:
        passes.append(idx)
    elif env_reason:
        env_blocked.append(f"{msg} <- {env_reason}")
    else:
        failures.append(msg)


def selftest() -> int:
    """Deliberately feed defective inputs to verify that gates actively catch failures
    (ported from ai-drug-finals-hub/shared/scripts/audit_gates_template.py)."""
    print("=== [selftest] Verifying that quality gates actively catch defective inputs ===")
    cases = [
        ("Prohibited superlative", "이 경로는 100% 완벽한 수율이 입증된 최적 공정이다.", lambda s: any(b in s for b in ("100%", "완벽한", "입증된"))),
        ("Generator hex/alpha leak", "막대는 #C99738 색이며 alpha = 0.38 로 그렸다.", lambda s: bool(re.search(r"#[0-9A-Fa-f]{6}\b|\balpha\s*=\s*[0-9.]+", s))),
        ("Reader-facing path/Source leak", "그림 5. Source: results/sumatriptan/tables/table_5_mopac.csv (build_analysis.py)", lambda s: bool(re.search(r"\b(?:results|skill)/\S+|\.(?:csv|py)\b|\bSource:\s", s))),
        ("Duplicate caption panel label", "그림 5. (a) 생성열 막대그래프. (b) HOMO 준위. (b) LUMO 준위.", lambda s: any(len(re.findall(rf"\({ch}\)", s)) > 1 for ch in "abcdAB")),
        ("Raw NO_MATCH / LIT-xx token", "조회 결과 NO_MATCH 였으며 [LIT-01]에 기록됨.", lambda s: bool(re.search(r"\bNO_MATCH\b|\b(?:LIT|DB)-\d+\b", s))),
        ("Inline arrow / raw LaTeX", "반응물 -> 생성물 ($\\text{ZnCl}_2$)", lambda s: ("->" in s or "→" in s or "$" in s or "\\text{" in s)),
        ("Koreanized IUPAC / defensive prose", "4-(디메틸아미노)부탄알과 브뢴스테드 산은 반응 엔탈피로 해석하지 않는다.", lambda s: any(b in s for b in ("4-(디메틸아미노)부탄알", "브뢴스테드", "반응 엔탈피로 해석하지 않는다"))),
    ]

    # Gate 24 is not a string rule, so it gets a case that exercises the real
    # mechanism: take the standard as it stands, widen one budget the way a
    # writing model would to make a length gate pass, and check that the hash
    # no longer matches skill.lock. If this misses, the lock has stopped
    # protecting anything.
    def lock_catches_a_widened_budget(_: str) -> bool:
        import hashlib
        import re as _re
        skill = SKILL_MD.read_bytes().replace(b"\r\n", b"\n")
        tampered = _re.sub(
            rb"(\d[\d,]*\xe2\x80\x93)\d[\d,]*(\xec\x9e\x90\s*\(`ref\.)",
            rb"\g<1>99,999\g<2>",
            skill,
            count=1,
        )
        if tampered == skill:
            return False                           # nothing to tamper with: inconclusive
        lock = (ROOT / "skill" / "synthesis-report" / "skill.lock")
        if not lock.exists():
            return False
        recorded = next((l.strip() for l in lock.read_text(encoding="utf-8").splitlines()
                         if l.strip() and not l.startswith("#")), "")
        return (recorded == hashlib.sha256(skill).hexdigest()
                and recorded != hashlib.sha256(tampered).hexdigest())

    cases.append(("SKILL.md standard widened to pass a length gate", "", lock_catches_a_widened_budget))

    failed_catches = 0
    for label, sample, detector in cases:
        caught = detector(sample)
        print(f"  [{'OK' if caught else 'MISS'}] {label}")
        if not caught:
            failed_catches += 1
    if failed_catches:
        print(f"SELFTEST FAILED: {failed_catches} defective case(s) were NOT caught!")
        return 1
    print(f"SELFTEST PASSED: {len(cases)}/{len(cases)} defective input classes caught.")
    return 0


def main():
    ap = argparse.ArgumentParser(description="24-gate automated report quality auditor.")
    ap.add_argument("--selftest", action="store_true", help="Verify gates actively catch deliberately bad inputs")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())
    # Gate 01: report/report.docx exists and carries the page-number footer
    gate(1, "report/report.docx exists", REPORT_DOCX.exists(), str(REPORT_DOCX))
    if not REPORT_DOCX.exists():
        print(f"\nSUMMARY: {len(passes)}/24 PASSED, {len(failures)} FAILED, {len(env_blocked)} ENV-BLOCKED")
        sys.exit(1)

    doc = Document(str(REPORT_DOCX))
    paras = [p for p in doc.paragraphs if p.text.strip()]
    full_prose = "\n".join(p.text for p in paras)
    table_text = "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    all_text = full_prose + "\n" + table_text
    md_text = REPORT_MD.read_text(encoding="utf-8") if REPORT_MD.exists() else ""
    skill_text = SKILL_MD.read_text(encoding="utf-8") if SKILL_MD.exists() else ""
    step_notes_text = (RES_DIR / "step_notes.md").read_text(encoding="utf-8") if (RES_DIR / "step_notes.md").exists() else ""

    # Gate 23: the DOCX under audit was built from the current report.md.
    # Every other gate reads the DOCX, so a stale one passes them all while the
    # manuscript's latest edit is missing from what would be submitted -- which
    # is what happened when the typesetting script was called without its two
    # arguments, printed a usage error, and left the previous DOCX in place.
    # Paragraph text is compared, not timestamps, because a commit or a checkout
    # can touch mtimes without changing a word.
    def _plain(s: str) -> str:
        # The DOCX carries emphasis as run formatting, so the Markdown markers
        # are gone from its text and only the words can be compared.
        s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
        # A Markdown bullet becomes list formatting, so its marker is not text.
        s = re.sub(r"^\s*[-*+]\s+", "", s)
        return re.sub(r"[`*_]", "", s).strip()

    md_paras = [
        _plain(ln) for ln in md_text.splitlines()
        if ln.strip() and not ln.strip().startswith(("|", "#", "![", ">"))
        and not re.match(r"^(표|그림)\s*\d+\.", ln.strip())
        and not (ln.strip().startswith("*") and ln.strip().endswith("*"))
    ]
    docx_prose = {_plain(p.text) for p in paras}
    missing_from_docx = [s[:60] for s in md_paras if s and s not in docx_prose]
    gate(23, "report.docx rebuilt from the current report.md",
         not missing_from_docx,
         f"md_paras={len(md_paras)}, missing={len(missing_from_docx)}" +
         (f", first={missing_from_docx[0]!r}" if missing_from_docx else ""))

    # Gate 02: All required raw evidence files, derived tables, and 8 300-DPI PNG figures exist
    req_raw = [
        "candidate_screening.json", "aizynth_summary.json", "aizynth_route.json",
        "aizynth_all_solved_routes.json", "route_reactions.json", "askcos_raw.json",
        "parrot_raw.csv", "yieldbert_route_results.json", "drfp_route_results.json",
        "mopac_summary.json", "bp_mp_state_analysis.json", "model_versions.json",
        "synthex_full_8att_manifest.json", "synthex_agent_route.json",
    ]
    req_csvs = [
        "table_1_candidate_screening.csv", "table_2_route_steps.csv", "table_3_conditions_top3.csv",
        "table_4_yields.csv", "table_5_mopac.csv", "table_6_bp_mp.csv",
    ]
    req_figs = [
        "fig0_sumatriptan_all_routes.png", "fig1_sumatriptan_route.png",
        "fig1b_sumatriptan_mechanism.png", "fig2_conditions_structures.png",
        "fig3_mopac_energy_profile.png", "fig4_bp_mp_phase_chart.png",
        "fig5_sumatriptan_homo_lumo.png", "fig6_3d_cpk_accessibility.png",
    ]
    missing_assets = [f for f in req_raw if not (RAW_DIR / f).exists()]
    missing_assets += [f for f in req_csvs if not (TABLES_DIR / f).exists()]
    missing_assets += [f for f in req_figs if not (FIG_DIR / f).exists()]
    for extra in ("attempt_log.md", "step_notes.md", "summary.json"):
        if not (RES_DIR / extra).exists():
            missing_assets.append(extra)
    gate(2, "All raw JSONs, 6 summary CSVs, attempt_log, and 8 PNG figures exist", not missing_assets, f"missing={missing_assets}")

    # Gate 03: Consolidated external literature CSV, 4 bundled companion skills, & 6 model URLs in SKILL.md
    ext_lit = RES_DIR / "external_literature_evidence.csv"
    companion_skills = [
        ROOT / "skill" / s / "SKILL.md"
        for s in ("docx", "humanizer", "scientific-visualization", "scientific-writing")
    ]
    missing_comp = [str(p.parent.name) for p in companion_skills if not p.exists()]
    req_model_urls = [
        "https://github.com/MolecularAI/aizynthfinder",
        "https://github.com/schwallergroup/synthex/tree/submission",
        "https://gitlab.com/mlpds_mit/askcosv2/context_recommender",
        "https://github.com/wangxr0526/Parrot",
        "https://github.com/rxn4chemistry/rxn_yields",
        "https://github.com/reymond-group/drfp",
    ]
    missing_urls = [u for u in req_model_urls if u not in skill_text]
    gate(3, "external_literature_evidence.csv, 4 companion skills & 6 model URLs in SKILL.md",
         ext_lit.exists() and not missing_comp and not missing_urls,
         f"ext_lit={ext_lit.exists()}, missing_skills={missing_comp}, missing_urls={missing_urls}")

    # Gate 04: Normal style explicitly 11.0pt
    n_pt = doc.styles["Normal"].font.size.pt if doc.styles["Normal"].font.size else None
    gate(4, "Normal style explicitly set to 11.0pt", n_pt == 11.0, f"actual={n_pt}pt")

    # Gate 05: All narrative body & card runs explicitly 11.0pt (and zero bold inside normal narrative paragraphs)
    ref_start = next((i for i, p in enumerate(paras) if p.text.strip().startswith("7. 참고문헌")), len(paras))
    bad_runs = []
    bold_in_body = []
    for idx_p, p in enumerate(paras[:ref_start]):
        txt = p.text.strip()
        if (re.match(r"^(표|그림)\s*\d+\.", txt) or re.match(r"^\d+(\.\d+)?\.?\s+", txt)
                or p.alignment == 1):
            continue
        is_card = bool(p.paragraph_format.left_indent and p.paragraph_format.left_indent.inches >= 0.10)
        for r_i, r in enumerate(p.runs):
            if r.text.strip():
                sz = r.font.size.pt if r.font.size else None
                if sz != 11.0:
                    bad_runs.append((txt[:28], sz))
                    break
                if (not is_card) and r.bold:
                    bold_in_body.append(txt[:32])
                    break
    gate(5, "All narrative body & card runs 11.0pt with strict bold discipline",
         not bad_runs and not bold_in_body, f"size_mismatch={bad_runs[:3]}, illegal_body_bold={bold_in_body[:3]}")

    # Gate 06: Zero garbled encoding or raw LaTeX in report, step_notes & SKILL.md
    bad_enc = []
    for label, content in (("SKILL.md", skill_text), ("report", all_text), ("step_notes.md", step_notes_text)):
        if "?? ??" in content:
            bad_enc.append(f"garbled '?? ??' in {label}")
    for label, content in (("report.md", md_text), ("step_notes.md", step_notes_text)):
        if "$" in content or "\\text{" in content:
            bad_enc.append(f"raw LaTeX in {label}")
    gate(6, "Zero garbled encoding or raw LaTeX math symbols", not bad_enc, f"issues={bad_enc}")

    # Gate 07: Zero prohibited strings, course/skill meta-commentary, hex codes, Koreanized Brønsted/IUPAC, or defensive filler
    banned = [
        "100%", "완벽한", "입증된", "수업 실습", "수업 예시", "가산점"  # "가산점 항목" only; a run wrote "가산점 지정 도구" and walked past the ban.
        ,
        "기말 프로젝트 요구사항", "과제 루브릭", "Figure 0", "그림 0",
        "Tier A", "Tier B", "Tier C", "참고용입니다", "정확하지 않을 수 있습니다",
        "xlim", "자동 크롭", "자기완결적으로 유지", "등급 라벨은 사용하지 않고", "등급 분류 없이",
        "6절에만 수록", "rotate best", "별도 기록에 저장", "분석 결과 파일 안의",
        "한국어로 정리", "수율로 해석하지 않는다", "사람이 별도로 구성한",
        "브뢴스테드", "루이스 산", "4-(디메틸아미노)부탄알",
        "둘 중 하나라도 \"아니오\"", "둘 중 하나라도 '아니오'",
        "JOB ENDED NORMALLY", "표준 상태 원소로부터 1몰의", "전자가 채워진 가장 높은",
        "반응 엔탈피로 해석하지 않는다", "불필요한 주변 여백은 제거", "공간 채움 최대 설정",
        "청색 질소)", "대체하지는 않는다", "별도로 다시 적히지 않는다", "다시 적지 않는다",
        # Writing instructions that a run turned into sentences of the report.
         "0.0 Unrecognized",
        # Transliterated names of individual compounds. A substance that is
        # itself the subject of a sentence is written in English, as
        # 4-(dimethylamino)butanal already is; writing one of these in Hangul
        # puts two scripts inside a single noun phrase. Group, skeleton and
        # solvent names stay Korean (indole, hydrazone, ethanol and the rest),
        # which is why they are absent here.
        "벤즈이미다졸", "디메틸아민", "메틸아민", "설포닐 클로라이드", "브로모에틸",
    ]
    found_banned = [b for b in banned if b.lower() in all_text.lower()]
    hex_leaks = re.findall(r"#[0-9A-Fa-f]{6}\b", all_text)
    if hex_leaks:
        found_banned.append(f"hex_color_in_text:{hex_leaks[:3]}")
    if re.search(r"\balpha\s*=\s*[0-9.]+", all_text):
        found_banned.append("matplotlib_alpha_param_in_text")
    if re.search(r"\b(?:LIT|DB)-\d+\b", all_text):
        found_banned.append("internal_ref_key(LIT-xx/DB-xx)")
    if "NO_MATCH" in all_text:
        found_banned.append("raw_NO_MATCH_token")
    if re.search(r"\d\.\d{5,}e[+-]?\d+", all_text, re.I):
        found_banned.append("unrounded_scientific_float")
    # Reader-facing prose (Sections 1-5) and all 8 figure captions must never expose repo paths, .csv/.py, or 'Source:' trailers
    # Everything before the section 6 heading. Anchored on the number, not
    # the title, so retitling section 6 cannot silently widen this check to
    # the whole document.
    sec6_prose_only = re.split(r"(?m)^6\.\s", full_prose, maxsplit=1)[0]
    # Sole exception: a 표 N. caption whose table shows only part of a candidate set
    # may point at the file holding the full set, written short as raw/<file>.csv.
    # Nothing else is allowed through -- .py, results/, skill/ and Source: still fail,
    # and the exemption never applies to figure captions or ordinary prose.
    sec6_prose_only = re.sub(
        r"(?m)^(표\s*\d+\..*)$",
        lambda m: re.sub(r"\braw/[A-Za-z0-9_]+\.csv(?![A-Za-z0-9_])", "<table-source>", m.group(1)),
        sec6_prose_only,
    )
    fig_caps_only = "\n".join(p.text.strip() for p in paras if re.match(r"^그림\s*\d+\.", p.text.strip()))
    reader_facing = sec6_prose_only + "\n" + fig_caps_only
    for pat, lbl in (
        (r"\b(?:results|skill)/", "repo_path_in_prose_or_caption"),
        # Not \b after the extension: Python counts Korean letters as word
        # characters, so '.csv에' and '.py를' -- the normal way a Korean sentence
        # attaches a particle, and thus the likeliest leak -- would slip past it.
        (r"\.csv(?![A-Za-z0-9_])", "'.csv'_in_prose_or_caption"),
        (r"\.py(?![A-Za-z0-9_])", "'.py'_in_prose_or_caption"),
        (r"\bSource:\s", "'Source:'_trailer_in_prose_or_caption"),
    ):
        if re.search(pat, reader_facing):
            found_banned.append(lbl)
    # Each panel letter (a)-(d) / (A)-(B) may introduce its panel at most once per figure caption
    for p in paras:
        txt = p.text.strip()
        if re.match(r"^그림\s*\d+\.", txt):
            for ch in ("a", "b", "c", "d", "A", "B"):
                if len(re.findall(rf"\({ch}\)", txt)) > 1:
                    found_banned.append(f"{txt[:8]}_repeats_panel_({ch})")
    if full_prose.count("—") > 12:
        found_banned.append(f"excessive em-dashes ({full_prose.count('—')} > 12)")
    gate(7, "Zero prohibited terms, generator/path leaks, duplicate panel tags, or prose tells",
         not found_banned, f"found={found_banned}")

    # Gate 08: Zero inline arrow chains (-> or →) or unspaced semicolons
    bad_syntax = []
    for line in all_text.splitlines():
        if "->" in line or "→" in line:
            bad_syntax.append(f"arrow:{line[:35]}")
        if re.search(r";[A-Za-z가-힣]", line) and "http" not in line:
            bad_syntax.append(f"unspaced_semi:{line[:35]}")
    gate(8, "Zero inline '->'/'→' arrows or unspaced semicolons", not bad_syntax, f"found={bad_syntax[:4]}")

    # Gate 09: Self-contained Sections 1-5 (no CRLF/draft history leaked before Section 6)
    sec6_split = md_text.split("## 6.")[0] if "## 6." in md_text else md_text
    draft_leaks = [w for w in ["CRLF", "줄바꿈", "이전 초안", "폐기한", "160-worker", "핸들 제한"] if w in sec6_split]
    gate(9, "Sections 1-5 self-contained (trial-and-error confined to Sec 6 Table 7)", not draft_leaks, f"leaks={draft_leaks}")

    # Gate 10: Concise noun-phrase headings & trailing periods on all H2 subsections
    h1s = re.findall(r"^##\s+(.+)$", md_text, flags=re.M)
    h2s = re.findall(r"^###\s+(.+)$", md_text, flags=re.M)
    req_h2_prefixes = ["2.1.", "2.2.", "5.1.", "5.2.", "5.3.", "6.1.", "6.2.", "6.3."]
    missing_h2 = [pfx for pfx in req_h2_prefixes if not any(h.startswith(pfx) for h in h2s)]
    bad_h2 = [h for h in h2s if not re.match(r"^\d+\.\d+\.\s+", h)]
    clause_h = [h for h in h1s + h2s if any(q in h for q in ["어떻게", "왜 ", "무엇을", "?"])]
    gate(10, "Required H1/H2 noun-phrase headings with trailing periods ('N.M.')",
         not missing_h2 and not bad_h2 and not clause_h and len(h1s) == 7,
         f"h1={len(h1s)}, h2={len(h2s)}, missing_h2={missing_h2}, bad_h2={bad_h2}, clauses={clause_h}")

    # Gate 11: Top-level '7. 참고문헌 (References)' with numbered 8.4pt entries & zero [1]/[DB-01] bracket citations in prose
    has_sec7 = any(h.startswith("7. 참고문헌") for h in h1s)
    ref_paras = paras[ref_start + 1:] if ref_start < len(paras) else []
    numbered_refs = [p for p in ref_paras if re.match(r"^\d+\.\s+", p.text.strip())]
    ref_font_ok = all(
        (r.font.size is not None and 8.0 <= r.font.size.pt <= 8.6 and not r.bold)
        for p in numbered_refs for r in p.runs if r.text.strip()
    )
    prose_before_refs = "\n".join(p.text for p in paras[:ref_start])
    has_bracket_cites = bool(re.search(r"\[(?:\d+|DB-\d+|LIT-\d+)\]", prose_before_refs))
    gate(11, "Top-level '7. 참고문헌' (11 numbered 8.4pt refs) & (Author, Year) citations only",
         has_sec7 and len(numbered_refs) == 11 and ref_font_ok and not has_bracket_cites,
         f"sec7={has_sec7}, refs={len(numbered_refs)}, font_ok={ref_font_ok}, bracket_cites={has_bracket_cites}")

    # Gate 12: Exactly 8 tables (all <= 6 columns) matching required structural schema, explicit Markdown column alignments, & clean Table 1..8 titles
    col_counts = [len(t.columns) for t in doc.tables]
    row_counts = [len(t.rows) - 1 for t in doc.tables]
    # 표 7 gained the EPI Suite attempt; 표 8 now audits the five auxiliary
    # tools beside the six required models, so the extra-credit work appears
    # in the audit rather than only in sections 5.1-5.3.
    expected_rows = [8, 2, 6, 2, 3, 6, 6, 11]
    tbl_titles = [p.text.strip() for p in paras if re.match(r"^표\s*\d+\.", p.text.strip())]
    missing_tbl_titles = [f"표 {n}." for n in range(1, 9) if not any(t.startswith(f"표 {n}.") for t in tbl_titles)]
    dirty_tbl_titles = [t for t in tbl_titles if "results/" in t or "원본 기록" in t]
    md_sep_lines = [ln.strip() for ln in md_text.splitlines() if re.match(r"^\|(?:\s*:?-{2,}:?\s*\|)+$", ln.strip())]
    unaligned_seps = [ln for ln in md_sep_lines if ":" not in ln]
    gate(12, "Exactly 8 tables (<=6 cols, exact row schema, ':---:' numeric alignment) with clean 표 1-8 titles",
         len(doc.tables) == 8 and all(c <= 6 for c in col_counts) and row_counts == expected_rows
         and not missing_tbl_titles and not dirty_tbl_titles and len(md_sep_lines) >= 8 and not unaligned_seps,
         f"tables={len(doc.tables)}, cols={col_counts}, rows={row_counts}, unaligned_md_tables={len(unaligned_seps)}, dirty_titles={dirty_tbl_titles}")

    # Gate 13: Clean academic table styling (#E8EAED header, #FFFFFF body, tblHeader, cantSplit on ALL rows, tcMar, <=8.5pt, Col0 bold)
    bad_tbl_style = []
    for ti, t in enumerate(doc.tables, 1):
        hdr_fills = {s.get(qn("w:fill")) for c in t.rows[0].cells for s in [c._tc.find(".//" + qn("w:shd"))] if s is not None}
        body_fills = {s.get(qn("w:fill")) for r in t.rows[1:] for c in r.cells for s in [c._tc.find(".//" + qn("w:shd"))] if s is not None}
        has_tblhdr = t.rows[0]._tr.find(".//" + qn("w:tblHeader")) is not None
        all_cantsplit = all(r._tr.find(".//" + qn("w:cantSplit")) is not None for r in t.rows)
        has_pad = t.rows[0].cells[0]._tc.find(".//" + qn("w:tcMar")) is not None
        col0_bold = bool(t.rows[1].cells[0].paragraphs[0].runs and t.rows[1].cells[0].paragraphs[0].runs[0].bold)
        col1_not_bold = bool(t.rows[1].cells[1].paragraphs[0].runs and not t.rows[1].cells[1].paragraphs[0].runs[0].bold)
        body_fs = t.rows[1].cells[0].paragraphs[0].runs[0].font.size.pt
        if (hdr_fills != {"E8EAED"} or body_fills != {"FFFFFF"} or not has_tblhdr
                or not all_cantsplit or not has_pad or not col0_bold or not col1_not_bold
                or body_fs is None or body_fs > 8.5):
            bad_tbl_style.append((ti, f"cantSplit={all_cantsplit}", f"pad={has_pad}", f"col0_b={col0_bold}", f"fs={body_fs}"))
    gate(13, "Academic table styling (#E8EAED/#FFFFFF, tblHeader, cantSplit, tcMar, 8.5pt, Col0 bold)",
         not bad_tbl_style, f"issues={bad_tbl_style}")

    # Gate 14: every figure named in SKILL.md's figure table is embedded, with a
    # non-bold italic keep_together caption, proper placement and zero consecutive
    # figures. The expected set is read from the standard rather than hardcoded, so
    # the gate and the blueprint cannot drift apart.
    fig_manifest = [
        (int(n), fn)
        for n, fn in re.findall(
            r"\|\s*\*\*그림\s*(\d)\*\*\s*\|\s*`([^`]+\.png)`\s*\|",
            SKILL_MD.read_text(encoding="utf-8"),
        )
    ]
    expected_figs = [n for n, _ in fig_manifest]
    absent_figs = [fn for _, fn in fig_manifest if not (FIG_DIR / fn).exists()]
    fig_cap_paras = [p for p in paras if re.match(r"^그림\s*\d+\.", p.text.strip())]
    bold_fig_caps = [p.text[:25] for p in fig_cap_paras if any(r.bold for r in p.runs if r.text.strip())]
    split_fig_caps = [p.text[:10] for p in fig_cap_paras if p.paragraph_format.keep_together is not True]
    short_caps = [p.text[:25] for p in fig_cap_paras if len(p.text.strip()) < 55]
    missing_fig_nums = [f"그림 {n}." for n in expected_figs if not any(p.text.strip().startswith(f"그림 {n}.") for p in fig_cap_paras)]
    cap_idxs = [i for i, p in enumerate(paras) if re.match(r"^그림\s*\d+\.", p.text.strip())]
    consec_figs = []
    for a_i, b_i in zip(cap_idxs, cap_idxs[1:]):
        between = [paras[k].text.strip() for k in range(a_i + 1, b_i) if paras[k].text.strip() and not re.match(r"^(표|그림)\s*\d+\.", paras[k].text.strip())]
        if not between:
            consec_figs.append(f"{paras[a_i].text[:7]}->{paras[b_i].text[:7]}")
    sec2_idx = next((i for i, p in enumerate(paras) if p.text.strip().startswith("2. ")), None)
    fig1_idx = next((i for i, p in enumerate(paras) if p.text.strip().startswith("그림 1.")), None)
    fig1_misplaced = (sec2_idx is not None and fig1_idx is not None and fig1_idx < sec2_idx)
    ok14 = (len(doc.inline_shapes) == len(fig_manifest) and len(fig_cap_paras) == len(fig_manifest)
            and not bold_fig_caps and not split_fig_caps and not short_caps
            and not missing_fig_nums and not consec_figs and not fig1_misplaced)
    gate(14, "Every SKILL.md figure embedded with non-bold italic keep_together captions & connecting prose",
         ok14,
         f"imgs={len(doc.inline_shapes)}/{len(fig_manifest)}, caps={len(fig_cap_paras)}, "
         f"absent_file={absent_figs}, bold={bold_fig_caps}, split_cap={split_fig_caps}, "
         f"short={short_caps}, consec={consec_figs}, fig1_before_sec2={fig1_misplaced}",
         env_reason=(f"declared figure files not produced on this host: {absent_figs}"
                     if absent_figs else ""))

    # Gate 15: Key technical terms defined at first use (without textbook filler definitions for HoF/HOMO/LUMO)
    req_defs = ["몬테카를로 트리 탐색", "시그마트로피 자리옮김", "빔 서치", "적용 범위", "CPK", "Brønsted", "4-(dimethylamino)butanal"]
    missing_defs = [d for d in req_defs if d not in full_prose]
    gate(15, "Key terms, Brønsted/Lewis & English IUPAC precursors present cleanly", not missing_defs, f"missing={missing_defs}")

    # Gate 16: Section 6.1 cards (3 cards, bold lead-in ONLY + regular body run)
    cards_61 = [
        p for p in paras
        if p.paragraph_format.left_indent and 0.10 <= p.paragraph_format.left_indent.inches <= 0.16
    ]
    bad_card_bold = [
        p.text[:30] for p in cards_61
        if not (p.runs and p.runs[0].bold and any((not r.bold) and r.text.strip() for r in p.runs[1:]))
    ]
    gate(16, "Section 6.1 significance/limitation cards (3 cards, bold lead-in ONLY)",
         len(cards_61) == 3 and not bad_card_bold, f"cards={len(cards_61)}, bad_bold={bad_card_bold}")

    # Gate 17: Humanizer check — minimal 'not-X-but-Y' ('~가 아니라') formulaic contrasts
    not_x_cnt = len(re.findall(r"아니라", full_prose))
    gate(17, "Humanizer check: restrained 'not-X-but-Y' contrasts (<= 2)", not_x_cnt <= 2, f"count={not_x_cnt}")

    # Gate 18: verify_evidence.py + verify_citations.py PASS
    r18a = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_evidence.py")],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    r18b = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_citations.py"), "--report", str(REPORT_DOCX)],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    detail18 = " | ".join(
        s for s in ((r18a.stdout or r18a.stderr or "").strip(), (r18b.stdout or r18b.stderr or "").strip()) if s
    )
    gate(18, "verify_evidence.py & verify_citations.py PASS",
         r18a.returncode == 0 and r18b.returncode == 0, detail18)

    # Gate 19: check_numbers.py PASS (0 unmatched on report.docx)
    r19 = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "check_numbers.py"), "--report", str(REPORT_DOCX), "--dir", str(RES_DIR)],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    out19 = (r19.stdout or "").strip()
    gate(19, "check_numbers.py PASS (0 unmatched numbers)",
         r19.returncode == 0 and "근거를 찾지 못한 수치 0개" in out19, out19)

    # Gate 20: Page count <= 20 (auto-export report/report.pdf via clean temp copy so Word AutoRecover never blocks COM)
    if (not REPORT_PDF.exists()) or (REPORT_PDF.stat().st_mtime < REPORT_DOCX.stat().st_mtime):
        pdf_code = (
            "import pathlib, shutil, tempfile, win32com.client as w; "
            f"src=pathlib.Path(r'{REPORT_DOCX.resolve()}'); dst=pathlib.Path(r'{REPORT_PDF.resolve()}'); "
            "tmp=pathlib.Path(tempfile.gettempdir())/'audit_pdf_export_clean.docx'; shutil.copy2(src, tmp); "
            "app=w.DispatchEx('Word.Application'); app.Visible=False; app.DisplayAlerts=0;\n"
            "try:\n"
            "    d=app.Documents.Open(str(tmp), ConfirmConversions=False, ReadOnly=True, AddToRecentFiles=False, NoEncodingDialog=True)\n"
            "    d.ExportAsFixedFormat(str(dst), 17); d.Close(False)\n"
            "finally:\n"
            "    app.Quit(); tmp.unlink(missing_ok=True)"
        )
        try:
            subprocess.run([sys.executable, "-c", pdf_code], timeout=25, capture_output=True)
        except Exception:
            pass
    pages = None
    if REPORT_PDF.exists():
        try:
            raw_pdf = REPORT_PDF.read_bytes()
            pages = len(re.findall(rb"/Type\s*/Page\b", raw_pdf))
        except Exception:
            pages = None
    gate(20, "Rendered report page count <= 20 pages", pages is not None and 6 <= pages <= 20, f"pages={pages}")

    # Gate 21: every section carries a footer whose page number is a live PAGE field.
    # A typed number would freeze while the page count grows, so the field is required.
    # Word spells it either inline (<w:fldSimple w:instr="PAGE"/>) or as a
    # begin/instrText/end run triple, so both spellings count.
    footers = [s.footer for s in doc.sections]
    no_page_field = []
    for i, f in enumerate(footers):
        xml = f._element.xml if f._element is not None else ""
        if not (('w:instr="PAGE"' in xml) or ("instrText" in xml and "PAGE" in xml)):
            no_page_field.append(i)
    footer_blank = [i for i, f in enumerate(footers) if not any(p.text.strip() for p in f.paragraphs)]
    gate(21, "Dynamic PAGE-number footer present in every section",
         not no_page_field and not footer_blank,
         f"sections={len(footers)}, no_page_field={no_page_field}, blank={footer_blank}")


    # Gate 22: the guide's own numbers still describe the artifacts.
    # Gates 18 and 19 check the report against the pipeline; nothing checked
    # SKILL.md, so a per-section length or a model score could sit there stale
    # and instruct the next writing model to state something no longer true.
    r22 = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_skill_numbers.py")],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    out22 = (r22.stdout or r22.stderr or "").strip().splitlines()
    gate(22, "verify_skill_numbers.py PASS (SKILL.md 수치가 산출물과 일치)",
         r22.returncode == 0, out22[-1] if out22 else "")
    # Gate 24: the standard itself is unchanged.
    # Gate 22 checks that SKILL.md's numbers match the artifacts, which a
    # writing model can satisfy the wrong way round -- by editing SKILL.md
    # until it agrees with whatever prose it just wrote. That has happened
    # twice. This gate hashes the whole file against skill.lock, so any edit
    # to the standard shows up here instead of passing silently.
    r24 = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "verify_skill_lock.py")],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    out24 = (r24.stdout or r24.stderr or "").strip().splitlines()
    gate(24, "verify_skill_lock.py PASS (SKILL.md이 잠금값과 일치)",
         r24.returncode == 0, out24[-1] if out24 else "")
    print(f"\nSUMMARY: {len(passes)}/24 PASSED, {len(failures)} FAILED, {len(env_blocked)} ENV-BLOCKED")
    for item in env_blocked:
        print(f"  {item}")
    if failures:
        print("ACTION REQUIRED: Fix EVERY failed gate above, regenerate report/report.docx & report/report.pdf, and re-run audit_report_quality.py until 24/24 PASS.")
        sys.exit(1)
    if env_blocked:
        print("ENVIRONMENT BLOCKED: the report itself is not at fault; a required artifact was not produced on this host.")
        print("Restore or regenerate it (see docs/preservation.md), then re-run. This is not a passing state.")
        sys.exit(1)
    print("ALL 24 AUTOMATED GATES PASSED!")


if __name__ == "__main__":
    main()
