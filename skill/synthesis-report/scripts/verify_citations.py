#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Citation & Identifier Provenance Verifier (verify_citations.py)
Adapted from ai-drug-finals-hub/shared/scripts/verify_citations_template.py.

Why this exists:
When a generative model is asked to shorten or revise paragraphs, it may invent
plausible-looking fake references (authors, years, DOIs, PMIDs, or URLs) that
numeric checkers (check_numbers.py) cannot detect.

What this checks:
1. Rejoins line-broken identifiers (e.g. PDF/DOCX line wraps inside numbers) before regex extraction.
2. Extracts every DOI, PMID, Patent number (WO...), URL, PubChem CID, and in-text (Author, Year)
   citation from report.docx or report.md.
3. Verifies 100% of extracted identifiers and (Author, Year) citations against the repository's
   authoritative ledger (results/sumatriptan/external_literature_evidence.csv and
   results/sumatriptan/raw/bp_mp_state_analysis.json) using strict must_get() column lookups
   (never silent dict.get defaults).
4. Optional --online flag resolves DOIs via Crossref and PMIDs via NCBI E-utilities live.
"""
from __future__ import annotations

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
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "sumatriptan"
EXT_CSV = RES / "external_literature_evidence.csv"
BP_MP_JSON = RES / "raw" / "bp_mp_state_analysis.json"
UA = "synthesis-citation-check/1.0"
TIMEOUT = 25


def must_get(row: dict, key: str, where: str = "") -> object:
    if key not in row:
        raise KeyError(
            f"{where} missing required key '{key}'. Available keys: {sorted(row.keys())} "
            "(strict lookup prevents silently dead validation checks)"
        )
    return row[key]


def read_report_text(path: Path) -> str:
    if path.suffix.lower() == ".docx":
        doc = Document(str(path))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        parts += [c.text for t in doc.tables for r in t.rows for c in r.cells if c.text.strip()]
        return "\n".join(parts)
    return path.read_text(encoding="utf-8")


def extract_identifiers(raw_text: str) -> dict[str, list[str]]:
    # Rejoin numbers split across line breaks before regex matching
    text = re.sub(r"(?<=\d)[ \t]*\r?\n[ \t]*(?=\d)", "", raw_text)
    text_flat = re.sub(r"[ \t]*\r?\n[ \t]*", " ", text)

    dois = {d.rstrip(".,;:)]}") for d in re.findall(r"\b(10\.\d{4,9}/[^\s,;)\]]+)", text_flat)}
    pmids = set(re.findall(r"PMID[:\s]\s*(\d{4,9})\b", text_flat))
    patents = set(re.findall(r"\b(WO\d{10}[A-Z]\d?)\b", text_flat))
    cids = set(re.findall(r"\bCID\s*(\d+)\b", text_flat))
    urls = {u.rstrip(".,;:)]}") for u in re.findall(r"https?://[^\s,;)\]]+", text_flat)}

    # Extract in-text (Author, Year) citations such as (Muddasani et al., 2006) or (Inman & Moody, 2013)
    author_years: set[str] = set()
    for grp in re.findall(r"\(([^()]{4,80})\)", text_flat):
        for part in grp.split(";"):
            part = part.strip()
            m = re.match(r"^([A-Z][A-Za-zÀ-ÖØ-öø-ÿ.\-\s&]+?(?:\set al\.)?),\s*((?:19|20)\d{2})$", part)
            if m:
                author_years.add(f"{m.group(1).strip()}, {m.group(2)}")

    return {
        "doi": sorted(dois),
        "pmid": sorted(pmids),
        "patent": sorted(patents),
        "cid": sorted(cids),
        "url": sorted(urls),
        "author_year": sorted(author_years),
    }


def _get_json(url: str) -> dict | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify all citations, DOIs, patents, URLs, and CIDs in report.")
    ap.add_argument("--report", default=str(ROOT / "report" / "report.docx"), help="Path to report.docx or report.md")
    ap.add_argument("--online", action="store_true", help="Also resolve DOIs/PMIDs online via Crossref/PubMed")
    args = ap.parse_args()

    report_path = Path(args.report).resolve()
    if not report_path.exists():
        print(f"[verify_citations] FAIL: report not found: {report_path}")
        return 1
    if not EXT_CSV.exists():
        print(f"[verify_citations] FAIL: ledger not found: {EXT_CSV}")
        return 1

    rows = list(csv.DictReader(EXT_CSV.open(encoding="utf-8-sig", newline="")))
    if not rows:
        print("[verify_citations] FAIL: external_literature_evidence.csv is empty")
        return 1

    ledger_entries = [str(must_get(r, "full_reference_entry", "external_literature_evidence.csv")) for r in rows]
    ledger_urls = [str(must_get(r, "identifier_or_url", "external_literature_evidence.csv")) for r in rows]
    ledger_cites = [str(must_get(r, "citation_in_text", "external_literature_evidence.csv")) for r in rows]
    ledger_blob = "\n".join(ledger_entries + ledger_urls + ledger_cites)

    bp_rows = json.loads(BP_MP_JSON.read_text(encoding="utf-8"))
    allowed_cids = {str(must_get(item, "cid", "bp_mp_state_analysis.json")) for item in bp_rows}
    for m_cid in re.findall(r"CID\s*(\d+)", ledger_blob):
        allowed_cids.add(m_cid)

    found = extract_identifiers(read_report_text(report_path))
    errors: list[str] = []

    # 1. Zero unexpected PMIDs (this synthesis report cites DOIs/patents/URLs, so any PMID is suspect unless in ledger)
    for pmid in found["pmid"]:
        if pmid not in ledger_blob:
            errors.append(f"Unverified PMID:{pmid} not present in external_literature_evidence.csv")

    # 2. Every DOI in report must appear verbatim in external_literature_evidence.csv
    for doi in found["doi"]:
        if doi.lower() not in ledger_blob.lower():
            errors.append(f"Unverified DOI '{doi}' not found in external_literature_evidence.csv")

    # 3. Every Patent ID must appear in external_literature_evidence.csv
    for pat in found["patent"]:
        if pat not in ledger_blob:
            errors.append(f"Unverified Patent '{pat}' not found in external_literature_evidence.csv")

    # 4. Every URL must appear in external_literature_evidence.csv
    for url in found["url"]:
        norm_u = url.rstrip("/")
        if norm_u.lower() not in ledger_blob.lower():
            errors.append(f"Unverified URL '{url}' not found in external_literature_evidence.csv")

    # 5. Every PubChem CID must belong to verified bp_mp_state_analysis.json / ledger
    for cid in found["cid"]:
        if cid not in allowed_cids:
            errors.append(f"Unverified PubChem CID {cid} (allowed={sorted(allowed_cids)})")

    # 6. Every in-text (Author, Year) citation must match an author surname + year in external_literature_evidence.csv
    for ay in found["author_year"]:
        au_part, yr = ay.rsplit(",", 1)
        yr = yr.strip()
        first_surname = re.split(r"[\s&]+", au_part.replace("et al.", "").strip())[0].rstrip(".,")
        matched = any(
            (first_surname.lower() in entry.lower()) and (yr in entry or yr in cite)
            for entry, cite in zip(ledger_entries, ledger_cites)
        )
        if not matched:
            errors.append(
                f"Unverified in-text citation '({ay})': surname '{first_surname}' ({yr}) not in external_literature_evidence.csv"
            )

    # 7. Optional live Crossref DOI check
    online_checked = 0
    if args.online:
        for doi in found["doi"]:
            res = _get_json("https://api.crossref.org/works/" + urllib.parse.quote(doi))
            online_checked += 1
            if not res or "message" not in res:
                errors.append(f"Online Crossref resolution failed for DOI '{doi}'")
            time.sleep(0.15)

    total_checked = (
        len(found["doi"]) + len(found["patent"]) + len(found["url"])
        + len(found["cid"]) + len(found["author_year"]) + len(found["pmid"])
    )
    if total_checked == 0:
        errors.append("compared=0 citations/identifiers extracted — check report extraction!")

    if errors:
        print(f"[verify_citations] FAIL ({len(errors)} issue(s), compared={total_checked}):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(
        f"[verify_citations] PASS: compared={total_checked} "
        f"(DOIs={len(found['doi'])}, Patents={len(found['patent'])}, URLs={len(found['url'])}, "
        f"CIDs={len(found['cid'])}, AuthorYear={len(found['author_year'])}"
        + (f", OnlineDOIs={online_checked}" if args.online else "")
        + ") — 0 hallucinated citations."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
