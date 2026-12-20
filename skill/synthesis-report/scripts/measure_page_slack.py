#!/usr/bin/env python
"""report.pdf 의 쪽마다 하단이 얼마나 비는지 재고, 그림 폭을 줄여 메울 수
있는 자리를 찾아 준다.

왜 필요한가
-----------
본문을 한 글자도 덜지 않고 쪽수를 줄일 수 있는 자리가 있다. 어떤 쪽은 아래가
2인치 비어 있는데, 바로 다음 쪽이 그 빈 자리보다 조금 더 큰 그림으로 시작하기
때문이다. 그림이 조금만 작았다면 앞 쪽으로 올라왔을 것이고, 뒤따르는 내용이
전부 당겨지면서 쪽수가 줄어든다.

눈으로 쪽을 넘겨 보며 고르면 사람마다 다른 답이 나오고 재현되지 않는다. 그래서
여기서 재고, 어떤 그림을 몇 인치로 줄이면 되는지 숫자로 내놓는다.

읽는 법
-------
`끝 여백`은 그 쪽 본문 영역 바닥과 마지막 내용 사이의 빈 높이다. 마지막 쪽은
원래 비는 것이 정상이므로 권고 대상에서 뺀다.

`권고`가 붙은 줄은 다음 쪽 머리의 그림을 그 폭으로 줄이면 앞 쪽으로 올라온다는
뜻이다. MIN_FIG_WIDTH_IN 보다 좁혀야 들어가는 그림은 권고하지 않는다. 분자
구조와 축 글자가 읽히지 않을 만큼 작아지면 가독성 점수를 잃고, 그것은 쪽수
하나보다 비싸다.

사용법
------
    python skill/synthesis-report/scripts/measure_page_slack.py
    python skill/synthesis-report/scripts/measure_page_slack.py report/report.pdf
"""

import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

try:
    import pymupdf
except ImportError:  # 구버전 설치본은 fitz 라는 이름만 가진다
    import fitz as pymupdf

# md_to_docx_shared.py 의 조판 상수와 같은 값이어야 한다.
PAGE_MARGIN_IN = 0.65
PAGE_HEIGHT_IN = 11.0

# 이보다 좁게는 권고하지 않는다. 다만 이것은 거친 안전선일 뿐이고, 실제 한계는
# SKILL.md 6.2 의 `4.0pt` 가독성 하한이다: 페이지 위 글자 크기는
# `matplotlib fontsize x (배치 폭 / 원본 캔버스 폭)` 이므로 그림마다 다르다.
# 가장 작은 라벨이 이미 4.0pt 근처인 그림은 여기서 권고가 나와도 폭을 줄이지
# 말고, 그림 생성 스크립트에서 캔버스를 좁히거나 fontsize 를 키워야 한다.
MIN_FIG_WIDTH_IN = 4.6
DEFAULT_FIG_WIDTH_IN = 6.25

# 캡션 한 줄과 문단 간격이 그림과 함께 따라 올라간다. 그림만 재면 모자란다.
CAPTION_ALLOWANCE_IN = 0.34

# 이보다 적게 비는 쪽은 손대 봐야 얻는 것이 없다.
SLACK_FLOOR_IN = 0.8


def page_content_bottom(page) -> float:
    """그 쪽에서 내용이 끝나는 가장 아래 y 좌표(pt). 꼬리말은 뺀다."""
    body_bottom_pt = (PAGE_HEIGHT_IN - PAGE_MARGIN_IN) * 72
    lowest = 0.0
    for block in page.get_text("blocks"):
        text, y1 = block[4], block[3]
        if text.strip() and y1 < body_bottom_pt + 20:
            lowest = max(lowest, y1)
    for image in page.get_image_info():
        lowest = max(lowest, image["bbox"][3])
    return lowest


def leading_figure(page):
    """그 쪽이 그림으로 시작하면 (높이in, 폭in), 아니면 None."""
    images = sorted(page.get_image_info(), key=lambda im: im["bbox"][1])
    if not images:
        return None
    bbox = images[0]["bbox"]
    if bbox[1] / 72 > PAGE_MARGIN_IN + 1.2:  # 글이 먼저 오면 그림이 머리가 아니다
        return None
    return (bbox[3] - bbox[1]) / 72, (bbox[2] - bbox[0]) / 72


def main() -> int:
    pdf_path = Path(sys.argv[1] if len(sys.argv) > 1 else "report/report.pdf")
    if not pdf_path.exists():
        print(f"FAIL: {pdf_path} 가 없다. 먼저 DOCX 를 만들고 PDF 로 내보내라.")
        return 1

    doc = pymupdf.open(str(pdf_path))
    body_bottom_pt = (PAGE_HEIGHT_IN - PAGE_MARGIN_IN) * 72
    body_height_in = PAGE_HEIGHT_IN - 2 * PAGE_MARGIN_IN

    slacks = [max(0.0, (body_bottom_pt - page_content_bottom(p)) / 72) for p in doc]

    print("=" * 72)
    print(f"쪽 하단 빈 공간 측정 — {pdf_path}  총 {doc.page_count}쪽")
    print("=" * 72)
    for i, slack in enumerate(slacks, 1):
        tail = " (마지막 쪽)" if i == doc.page_count else ""
        print(f"  {i:2d}쪽  끝 여백 {slack:5.2f}in  {'#' * int(slack * 6)}{tail}")

    # 마지막 쪽이 비는 것은 글이 끝났다는 뜻이지 낭비가 아니다.
    recoverable = sum(slacks[:-1])
    print(f"\n마지막 쪽을 뺀 하단 빈 공간 합계: {recoverable:.2f}in"
          f"  (한 쪽 본문 높이 {body_height_in:.2f}in)")

    advice = []
    for i in range(doc.page_count - 1):
        slack = slacks[i]
        if slack < SLACK_FLOOR_IN:
            continue
        fig = leading_figure(doc[i + 1])
        if fig is None:
            continue
        height_in, width_in = fig
        need = height_in + CAPTION_ALLOWANCE_IN
        if need <= slack:
            continue  # 이미 들어갈 크기인데 다른 이유로 밀렸다
        # 그림 높이를 slack 에 맞추려면 폭을 얼마로 줄여야 하는가
        target_h = slack - CAPTION_ALLOWANCE_IN
        if target_h <= 0:
            continue
        target_w = width_in * target_h / height_in
        if target_w >= MIN_FIG_WIDTH_IN:
            advice.append((i + 1, i + 2, width_in, target_w, slack))

    print()
    if advice:
        print("권고 — 다음 그림을 줄이면 앞 쪽으로 올라온다:")
        for prev, cur, now_w, new_w, slack in advice:
            print(f"  {cur}쪽 머리 그림: 폭 {now_w:.2f}in -> {new_w:.2f}in "
                  f"(앞 {prev}쪽에 {slack:.2f}in 비어 있음)")
        print(f"\n  마크다운에서 `![캡션](경로)` 뒤에 `{{width=N}}` 을 붙여 지정한다.")
        print(f"  줄이기 전에 그 그림의 가장 작은 라벨이 새 폭에서 `4.0pt` 위에")
        print(f"  남는지 확인한다(SKILL.md 6.2). 거기서 걸리면 폭 대신 그림 생성")
        print(f"  스크립트의 캔버스 폭이나 fontsize 를 고친다.")
    else:
        print(f"권고 없음 — 그림을 {MIN_FIG_WIDTH_IN}in 까지 줄여도 앞 쪽으로 "
              f"올라오는 그림이 없다.")
        print("  남은 빈 공간은 표가 쪼개지지 않아 생긴 것이거나, 줄여서 얻는 "
              "것보다 잃는 것이 큰 자리다.")

    print("\n" + "=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())
