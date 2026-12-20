#!/usr/bin/env python3
"""
Semantic & Evidence Consistency Verifier for Sumatriptan Synthesis Report
(modeled after datamining-final-project/experiment/verify_evidence.py).

Verifies that report/report.docx (and report/report.md) accurately binds every
model score, converted Celsius temperature, applicability-domain judgment,
MOPAC PM7 quantum metric, BP/MP physical constant, and external citation to
the archived files in results/sumatriptan/.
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

import csv
import json
import re
import sys
from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "sumatriptan"
RAW = RES / "raw"
REPORT_DOCX = ROOT / "report" / "report.docx"


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def must_get(row: dict, key: str, where: str = ""):
    """Strict key lookup so key/column typos never silently disable a check."""
    if key not in row:
        raise KeyError(
            f"{where} missing required key '{key}'. Actual keys: {sorted(row.keys())} "
            "(SKILL.md Section 7.2: never use silent dict.get defaults in validators)"
        )
    return row[key]


def main() -> int:
    errors = []
    if not REPORT_DOCX.exists():
        print("[verify_evidence] FAIL: report/report.docx not found")
        return 1

    doc = Document(str(REPORT_DOCX))
    prose = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    tables_txt = "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    full_txt = prose + "\n" + tables_txt

    inp = read_json(RES / "input.json")
    target_smi = must_get(inp, "smiles", "input.json")
    if target_smi not in full_txt:
        errors.append(f"Target SMILES {target_smi} missing from report (SKILL.md Section 5.3 #1)")
    if "103628-46-2" not in full_txt or "295.41" not in full_txt:
        errors.append("Sumatriptan CAS 103628-46-2 or MW 295.41 missing")

    # 1. AiZynthFinder semantic checks (7 solved routes out of 9 total; never claim 9 solved routes)
    for tok in ("0.9940", "0.9232", "0.0142"):
        if tok not in full_txt:
            errors.append(f"AiZynthFinder metric {tok} missing")
    if "9개의 해결 경로" in full_txt or "9개 해결 경로" in full_txt:
        errors.append("Factual slip: total generated routes is 9, but solved routes is 7 (do not write '9개 해결 경로')")

    # 1b. No fabricated sublimation claim, no raw Parrot slot variable names in Table 3, no raw repo paths in Sec 1-5 prose
    if "승화" in full_txt:
        errors.append("Unverified claim: Sumatriptan BP is unreported ('-' / 미보고), NOT a subliming ('승화') substance")
    if "solvent1=" in tables_txt or "reagent1=" in tables_txt:
        errors.append("Raw CSV variable prefix ('solvent1=' / 'reagent1=') in Table 3; use clean Korean '용매 / 시약' format")
    # Everything before the section 6 heading. Anchored on the number, not
    # the title, so retitling section 6 cannot silently widen this check to
    # the whole document.
    sec6_before = re.split(r"(?m)^6\.\s", prose, maxsplit=1)[0]
    for leak_path in ("results/sumatriptan", "step_notes.md", "strategies.json", "manifest.json", "candidate_screening.json"):
        if leak_path in sec6_before:
            errors.append(f"Repository filename/path '{leak_path}' leaked into narrative prose before Section 6")

    # 1c. Prose & chemistry precision checks (intermolecular vs intramolecular, single definition, clean Table 6 & Table 4)
    if "분자 내 위치선택" in prose or "분자 내 공격" in prose:
        errors.append("Chemical slip: Step 1 hydrazine + aldehyde attack is intermolecular (write '위치선택적으로' or '분자 간', NOT '분자 내')")
    if prose.count("-NH-N=CH-CH₂-") > 1 or prose.count("엔히드라진 호변이성질화란") > 1:
        errors.append("Duplicate definition: define enehydrazine tautomerization ('-NH-N=CH-CH₂-' -> '-NH-NH-CH=CH-') only ONCE, do not repeat verbatim in both Sec 2.1 and Sec 3")
    if "<<" in tables_txt or "< bp" in tables_txt or "< 반응온도" in tables_txt:
        errors.append("Shorthand inequality ('<<', '< bp', '< 반응온도') in Table 6; write natural Korean descriptions instead")
    if re.search(r"\b(?:bp|mp)\s*[-+]?\d", full_txt):
        errors.append("English shorthand 'bp'/'mp' mixed with Korean in Section 5.2 / Table 6; use Korean '끓는점'/'녹는점' consistently")
    if "[3,3]-시그마트로피 자리옮김이란" in prose:
        errors.append("Post-hoc trailing definition '[3,3]-시그마트로피 자리옮김이란...'; define '[3,3]-시그마트로피 자리옮김' inline in parentheses right at its first occurrence")
    if "메탄올" in prose and "그림 4" in prose:
        # Check whether prose around Figure 4 falsely claims methanol is drawn in Figure 4 (Figure 4 shows 6 compounds: ethanol, HCl, acetonitrile, formic acid, acetic acid, ZnCl2)
        for para_line in prose.splitlines():
            if "그림 4" in para_line and "메탄올" in para_line:
                errors.append("Figure 4 mismatch: Figure 4 displays 6 condition structures (에탄올, 염산, 아세토니트릴, 포름산, 아세트산, 염화아연) — do NOT list 메탄올 as a panel in Figure 4")
    if "어느 쪽도 완결된" in prose or "완결된 합성 경로에는 이르지 못했다" in prose:
        errors.append("Misleading SynthEx framing: emphasize that while 42-call LLM planning exposed [13,14]/aromatic limits, the 2-step side-chain edit RouteJSON SUCCEEDED in validating/rendering the edit-operator engine (with stock completion unlinked, hence solved: false)")
    if not any(k in prose for k in ("보호기 도입", "탈보호", "단계 경제성", "단계를 거치지", "직접 축합")):
        errors.append("Missing balanced advantage in Sec 2.1 patent comparison: note the step-economy / protection-free direct condensation advantage of free 4-(dimethylamino)butanal alongside its self-condensation caution")
    if not ("적색" in prose and "청색" in prose):
        errors.append("Section 5.3 CPK analysis should explicitly reference CPK element colors (e.g., 산소 적색, 질소 청색) clearly without misnaming '-NH₂' itself as '청색 질소'")
    if "34.91%" in tables_txt or "28.67%" in tables_txt:
        errors.append("Redundant '%' inside Table 4 cells ('34.91%', '28.67%') when column header already specifies '(%)'; write '34.91' and '28.67'")
    # 2. SynthEx semantic checks (both unconstrained 42-call failure & 2-step exocyclic RouteJSON)
    for tok in ("42", "13", "14", "C15–N16", "S3–N2", "routejson-1.0"):
        if tok not in full_txt:
            errors.append(f"SynthEx evidence token '{tok}' missing")

    # 3. ASKCOS converted temperatures (K - 273.15) & scores
    ask = read_json(RAW / "askcos_raw.json")
    compared_askcos = 0
    for sk in ("step_1", "step_2"):
        step_obj = must_get(ask, sk, "askcos_raw.json")
        for cand in must_get(step_obj, "response", f"askcos_raw.json[{sk}]")[:3]:
            tc = f"{must_get(cand, 'temperature', sk) - 273.15:.2f}"
            sc = f"{must_get(cand, 'score', sk):.4f}"
            compared_askcos += 1
            if tc not in tables_txt:
                errors.append(f"ASKCOS {sk} converted temperature {tc} °C missing from Table 3")
            if sc not in tables_txt:
                errors.append(f"ASKCOS {sk} score {sc} missing from Table 3")

    # 4. Parrot top-3 scores
    for p_sc in ("-0.8354", "-1.8322", "-3.1367", "-1.2470", "-3.1380", "-3.8402"):
        if p_sc not in tables_txt:
            errors.append(f"Parrot top-3 score {p_sc} missing from Table 3")

    # 5. Yield-BERT & DRFP applicability-domain discipline
    for y_tok in ("+0.080859", "-0.148704", "34.91", "28.67", "35 / 2048", "69 / 2048", "미평가"):
        if y_tok not in tables_txt:
            errors.append(f"Yield/AD token '{y_tok}' missing from Table 4")

    # 6. MOPAC PM7 heats of formation, HOMO/LUMO, and .arc dipoles (ensure no stale hallucinated dipoles)
    mop = read_json(RAW / "mopac_summary.json")
    compared_mopac = 0
    for key in ("reactant1_aldehyde", "reactant2_hydrazine", "sumatriptan"):
        m = must_get(mop, key, "mopac_summary.json")
        for expected in (
            f"{must_get(m, 'heat_of_formation_kcal_mol', key):.2f}",
            f"{must_get(m, 'homo_eV', key):.3f}",
            f"{must_get(m, 'homo_lumo_gap_eV', key):.3f}",
            f"{must_get(m, 'dipole_debye', key):.2f}",
        ):
            compared_mopac += 1
            if expected not in tables_txt:
                errors.append(f"MOPAC {key} value {expected} missing from Table 5")
    for stale_dip in ("2.66", "4.86", "4.94"):
        if stale_dip in tables_txt:
            errors.append(f"Stale unverified dipole {stale_dip} still present in Table 5")

    # 7. BP/MP physical constants & PubChem CIDs
    for cid in ("CID 702", "CID 313", "CID 6342", "CID 284", "CID 176", "CID 5358"):
        if cid not in tables_txt:
            errors.append(f"PubChem identifier '{cid}' missing from Table 6")

    # 8. Consolidated external_literature_evidence.csv alignment
    ext_csv = RES / "external_literature_evidence.csv"
    if not ext_csv.exists():
        errors.append("results/sumatriptan/external_literature_evidence.csv missing")
    else:
        rows = list(csv.DictReader(ext_csv.open(encoding="utf-8-sig", newline="")))
        if len(rows) != 11:
            errors.append(f"Expected 11 verified references in external_literature_evidence.csv, found {len(rows)}")
        for cite in ("Muddasani et al., 2006", "Inman & Moody, 2013", "Stewart, 2013", "Rumble, 2023"):
            if cite not in prose:
                errors.append(f"In-text author-year citation '({cite})' missing from prose (check exact case)")
        if "Schwaller, G." in prose:
            errors.append("Section 7 Ref 2 slip: 'Schwaller Group' is a research group, NOT 'Schwaller, G.'")
        all_11_ref_keys = (
            "Genheden, S., Thakkar",
            "Schwaller Group",
            "Gao, H., Struble",
            "Wang, X., Hsieh",
            "Schwaller, P., Vaucher",
            "Probst, D., Schwaller",
            "Stewart, J. J. P.",
            "National Center for Biotechnology Information",
            "Muddasani, P. R., Konakanchi",
            "something old, something new",
            "CRC Handbook of Chemistry and Physics",
        )
        for ref_must in all_11_ref_keys:
            if ref_must not in prose:
                errors.append(f"Section 7 Reference bibliographic mismatch: '{ref_must}' missing (copy exact full_reference_entry from external_literature_evidence.csv for ALL 11 items)")

    if errors:
        print(f"[verify_evidence] FAIL ({len(errors)} issues):")
        for e in errors:
            print("  -", e)
        return 1

    print(
        f"[verify_evidence] PASS: All 6 models, ASKCOS temps (compared={compared_askcos}), "
        f"MOPAC .arc metrics (compared={compared_mopac}), BP/MP CIDs (compared=6), and 11 references verified."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
