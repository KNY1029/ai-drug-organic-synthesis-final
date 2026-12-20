"""Check that every number written in SKILL.md is backed by a real artifact.

The guide fixes values the report must carry -- model scores, temperatures,
font sizes, per-section prose lengths. Nothing used to verify them, so a number
could drift away from the pipeline it describes and quietly instruct the writing
model to state something false. check_numbers.py guards report.md; this guards
the guide itself.

Two kinds of number, checked differently:

  measured   A value produced by the pipeline (-0.8354, 16.49, 295.41) or set by
             the layout code (11.0pt, 0.35"). It must appear somewhere in
             results/, report/report.md or the scripts.

  reference  A per-section prose length written as 'ref. N'. It is the measured
             length of the frozen baseline (report/report.baseline.json), not of
             whatever report.md happens to hold right now. A freshly written
             report is a different text with different section lengths, and the
             guide itself says the ranges are not quotas; comparing ref. against
             new prose made every honest rewrite fail. The ranges are still
             enforced on the current report, so the budget keeps its teeth.

Exit code 0 when nothing is wrong, 1 otherwise.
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
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skill" / "synthesis-report" / "SKILL.md"
REPORT = ROOT / "report" / "report.md"
BASELINE = ROOT / "report" / "report.baseline.json"
RESULTS = ROOT / "results"
SCRIPTS = Path(__file__).resolve().parent

# A bare integer this small says nothing on its own: it is a step number, a
# count of figures, an ordinal. Matching it against the corpus would always
# succeed and prove nothing, so it is not treated as a measured value.
TRIVIAL_MAX = 100


def corpus() -> str:
    """Every text an assertion in the guide could legitimately come from."""
    parts: list[str] = []
    for path in [REPORT, *sorted(RESULTS.rglob("*")), *sorted(SCRIPTS.glob("*.py"))]:
        if not path.is_file() or path.suffix in {".png", ".pdf", ".docx"}:
            continue
        try:
            parts.append(path.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
    return "\n".join(parts)


# Sections are located by heading, in document order -- the structure of the
# report, not wording inside it. The references section ends the count: 5.1
# states its budget on body prose only.
#
# Heading level is not fixed: the same section may be written as ## or ###, and
# matching only one level silently dropped sections and paired every budget with
# the wrong neighbour. A number must be followed by whitespace or end-of-heading
# so that "6." cannot swallow "6.1.".
SECTION_HEADS = [
    (r"^#\s+", "도입 요약"),
    (r"^#{2,3}\s+1\.\s", "1. 후보 스크리닝"),
    (r"^#{2,3}\s+2\.1\.", "2.1. AiZynth"),
    (r"^#{2,3}\s+2\.2\.", "2.2. SynthEx"),
    (r"^#{2,3}\s+3\.\s", "3. 반응 조건"),
    (r"^#{2,3}\s+4\.\s", "4. 수율 예측"),
    (r"^#{2,3}\s+5\.1\.", "5.1. MOPAC"),
    (r"^#{2,3}\s+5\.2\.", "5.2. 상전이 물성"),
    (r"^#{2,3}\s+5\.3\.", "5.3. CPK"),
    (r"^#{2,3}\s+6\.\s", "6 도입"),
    (r"^#{2,3}\s+6\.1\.", "6.1. 종합 결론"),
    (r"^#{2,3}\s+6\.2\.", "6.2. 시행착오"),
    (r"^#{2,3}\s+6\.3\.", "6.3. 의의·한계"),
]
REFERENCES_HEAD = r"^#{2,3}\s+7\.\s"


def prose_lengths(report: Path = REPORT) -> list[tuple[str, int]]:
    """Characters of body prose per section, counted the way 5.1 counts them.

    Headings, table rows, figure lines, the italic subtitle and table/figure
    captions are layout, not prose, so they are skipped -- counting them was
    what made an earlier measurement disagree with the guide by 521 characters.
    """
    lengths: list[tuple[str, int]] = []
    current: str | None = None
    for line in report.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if re.match(REFERENCES_HEAD, s):
            break
        head = next((name for pat, name in SECTION_HEADS if re.match(pat, s)), None)
        if head is not None:
            lengths.append((head, 0))
            current = head
            continue
        if current is None:
            continue
        if (
            not s
            or s.startswith(("|", "![", ">", "#"))
            or (s.startswith("*") and s.endswith("*"))
            or re.match(r"^(표|그림)\s*\d+\.", s)
        ):
            continue
        lengths[-1] = (current, lengths[-1][1] + len(s))
    return lengths


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify the numbers in SKILL.md against the artifacts.")
    ap.add_argument("--report", type=Path, default=REPORT, help="Report whose section lengths are measured (default: report/report.md)")
    ap.add_argument(
        "--baseline",
        type=Path,
        default=None,
        help="Frozen section lengths (JSON) that the 'ref.' values are compared with. "
             "Default: report/report.baseline.json if it exists, otherwise the current report.",
    )
    ap.add_argument("--freeze", type=Path, default=None, help="Write the current report's section lengths as a baseline JSON and exit.")
    args = ap.parse_args()

    text = SKILL.read_text(encoding="utf-8")

    lengths = prose_lengths(args.report)
    total = sum(n for _, n in lengths)

    if args.freeze:
        baseline = {
            "source": args.report.name,
            "sections": {name: n for name, n in lengths},
            "total": total,
        }
        args.freeze.write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[freeze] {args.freeze} <- {args.report} ({len(lengths)} sections, {total:,} chars)")
        return 0

    hay = corpus()
    measured_bad: list[str] = []
    unchecked: list[str] = []
    seen: set[str] = set()

    # Only numbers the guide marks up as literals are claims about the
    # pipeline; a number in running prose is usually a count of something the
    # guide itself defines.
    for token in re.findall(r"`([^`\n]{1,80})`", text):
        for num in re.findall(r"\d[\d,]*\.?\d*", token):
            plain = num.replace(",", "")
            if plain in seen:
                continue
            seen.add(plain)
            try:
                value = float(plain)
            except ValueError:
                continue
            if value.is_integer() and value <= TRIVIAL_MAX and "." not in plain:
                continue
            if plain in hay or num in hay:
                continue
            # A thousands separator is a writing choice, so try it both ways
            # before calling the number unsupported.
            if f"{int(value):,}" in hay if value.is_integer() else False:
                continue
            (unchecked if value.is_integer() and value < 1000 else measured_bad).append(
                f"{num}  (in `{token}`)"
            )

    ref_bad: list[str] = []

    # Section 5.1 is the only place a prose budget may live. Section 6.3 used
    # to restate them per slot and drifted until the two disagreed for seven
    # sections at once, which 8.1 warns is how a model learns to ignore the
    # guide. The title row is exempt: 5.1 does not budget the title block.
    body = text[text.index("## 6.3.") :]
    body = body[: body.index("\n## ", 1)] if "\n## " in body[1:] else body
    duplicated = [
        row.strip("|").split("|")[0].strip().strip("*")[:40]
        for row in body.splitlines()
        if row.startswith("|") and row.count("|") >= 3 and "---" not in row
        and re.search(r"[\d,]+\s*[-–]\s*[\d,]+자", row.strip("|").split("|")[1])
    ]
    if duplicated:
        ref_bad.append(f"6.3 표가 분량을 다시 적고 있음 (5.1절에서만 관리): {duplicated}")

    # The 5.1 table is the only place ranges and ref values are declared, so
    # they are read from it in document order and matched to the sections in
    # document order. Each 'ref. N' is the length of that section in the frozen
    # baseline; each range is enforced on the report being checked now.
    baseline_path = args.baseline if args.baseline is not None else (BASELINE if BASELINE.exists() else None)
    baseline_sections: dict[str, int] | None = None
    baseline_total: int | None = None
    if baseline_path is not None and baseline_path.exists():
        data = json.loads(baseline_path.read_text(encoding="utf-8"))
        baseline_sections = data.get("sections", {})
        baseline_total = data.get("total")
    elif baseline_path is not None:
        ref_bad.append(f"기준본 파일을 찾을 수 없음: {baseline_path}")
    frozen = [baseline_sections.get(name) for name, _ in lengths] if baseline_sections is not None else None

    # One row can budget two sections (section 6's lead-in and its 6.1 cards),
    # so every range/ref pair in the table is collected in order rather than
    # one per row, then paired with the sections in order.
    budgets = [
        (int(lo.replace(",", "")), int(hi.replace(",", "")), int(ref.replace(",", "")))
        for lo, hi, ref in re.findall(
            r"([\d,]+)\s*[-–]\s*([\d,]+)자\s*\(`ref\.\s*([\d,]+)`\)", text
        )
    ]
    if len(budgets) != len(lengths):
        ref_bad.append(f"5.1 표의 예산 {len(budgets)}건과 보고서 절 {len(lengths)}개가 불일치")
    for i, ((lo_i, hi_i, ref_i), (name, actual)) in enumerate(zip(budgets, lengths)):
        expected_ref = frozen[i] if frozen is not None else actual
        if expected_ref is None:
            ref_bad.append(f"{name}: 기준본에 없는 절")
        elif ref_i != expected_ref:
            ref_bad.append(f"{name}: SKILL ref. {ref_i:,} != 기준본 {expected_ref:,}")
        if not lo_i <= actual <= hi_i:
            ref_bad.append(f"{name}: 실측 {actual:,}자가 범위 {lo_i:,}–{hi_i:,} 밖")

    stated_total = re.search(r"ref\.\s*([\d,]+)자`\*\*, 권장 총량 범위 \*\*`([\d,]+)[-–]([\d,]+)자`", text)
    if stated_total:
        ref_t, lo_t, hi_t = (int(v.replace(",", "")) for v in stated_total.groups())
        if baseline_total is not None:
            if ref_t != baseline_total:
                ref_bad.append(f"본문 합계 ref. {ref_t:,} != 기준본 {baseline_total:,}")
        elif ref_t != total:
            ref_bad.append(f"본문 합계 ref. {ref_t:,} -> 실측 {total:,}")
        if not lo_t <= total <= hi_t:
            ref_bad.append(f"본문 합계 {total:,}자가 권장 총량 {lo_t:,}–{hi_t:,} 밖")
        # These three are the guide's own budget, not pipeline output, and the
        # two lines above are what verifies them, so they are not looked for in
        # the artifacts.
        for v in (ref_t, lo_t, hi_t):
            measured_bad[:] = [b for b in measured_bad if not b.startswith(f"{v:,}")]

    print("=" * 72)
    print(
        f"SKILL.md 수치 검증 — 측정값 {len(seen)}개 토큰, 절 {len(lengths)}개, 본문 합계 {total:,}자 "
        f"(ref 기준: {baseline_path.name if baseline_path else '현재 보고서'})"
    )
    print("=" * 72)

    measured_bad.sort()
    if measured_bad:
        print(f"\n[FAIL] 산출물에서 근거를 찾지 못한 수치 {len(measured_bad)}개:")
        for item in measured_bad:
            print(f"   - {item}")
    if ref_bad:
        print(f"\n[FAIL] 실측과 어긋난 ref. 값 {len(ref_bad)}개:")
        for item in ref_bad:
            print(f"   - {item}")
    if unchecked:
        print(f"\n[INFO] 기계 검증 대상 아님 {len(unchecked)}개 (순번·개수 등):")
        for item in unchecked[:10]:
            print(f"   - {item}")

    if measured_bad or ref_bad:
        print(f"\nFAIL: 근거 없는 수치 {len(measured_bad)}개, 어긋난 ref. {len(ref_bad)}개")
        return 1
    print("\nPASS: SKILL.md의 모든 수치가 산출물과 일치합니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
