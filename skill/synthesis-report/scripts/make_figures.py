#!/usr/bin/env python
"""summary.json 으로 보고서 그림 3개를 만든다. RDKit, Pillow, matplotlib 이 필요하다(수업 conda 환경에 있다).

  fig1_route.png        정방향 합성 경로: 단계마다 출발물질 → 생성물 구조와 이름, 재고 표기
  fig2_conditions.png   단계별 1위 조건 후보(ASKCOS, Parrot)의 성분 구조
  fig3_yieldbert.png    Yield-BERT의 학습 범위 안 대조 3건: 실측 대 예측 수율

사용: python make_figures.py --dir results/propranolol --out report/figures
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
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont
from rdkit import Chem
from rdkit.Chem import Draw

FONT_CANDIDATES = [r"C:\Windows\Fonts\malgun.ttf", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
                   "/System/Library/Fonts/AppleSDGothicNeo.ttc"]
FONT_BOLD_CANDIDATES = [r"C:\Windows\Fonts\malgunbd.ttf", "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"]
TEAL, NAVY, GRAY, PURPLE, RED = "#006D70", "#162B48", "#47596B", "#644D99", "#B3261E"


def font(size, bold=False):
    for path in (FONT_BOLD_CANDIDATES if bold else []) + FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    raise SystemExit("한글 글꼴을 찾지 못했다. FONT_CANDIDATES 에 글꼴 경로를 추가한다.")


def mol_image(smiles, size):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise SystemExit("SMILES를 읽지 못했다: %s" % smiles)
    return Draw.MolToImage(mol, size=size).convert("RGB")


def wrap(draw, text, fnt, max_w):
    """공백 기준으로 줄을 나눈다. 공백이 없는 긴 문자열은 그대로 둔다."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if cur and draw.textlength(trial, font=fnt) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    lines.append(cur)
    return lines


def centered_lines(draw, cx, y, text, fnt, fill, max_w, gap=4):
    """가운데 정렬로 여러 줄을 쓰고 다음 y 를 돌려준다."""
    for line in wrap(draw, text, fnt, max_w):
        draw.text((cx - draw.textlength(line, font=fnt) / 2, y), line, font=fnt, fill=fill)
        y += fnt.size + gap
    return y


def arrow(draw, x0, x1, y, color=NAVY):
    draw.line([(x0, y), (x1, y)], fill=color, width=4)
    draw.polygon([(x1, y), (x1 - 16, y - 9), (x1 - 16, y + 9)], fill=color)


# ---------------------------------------------------------------------------------------------
def fig_route(summary, out):
    steps = summary["route"]["steps"]
    f_name, f_small, f_head, f_big = font(28), font(22), font(28, True), font(40, True)
    cw, ch, plus_w, arrow_w, pad = 340, 230, 60, 140, 20
    head_h, cap_h = 50, 160
    row_h = head_h + ch + cap_h
    width = 2 * pad + 3 * cw + plus_w + arrow_w
    img = Image.new("RGB", (width, row_h * len(steps) + pad), "white")
    d = ImageDraw.Draw(img)
    for i, st in enumerate(steps):
        y0 = pad + i * row_h
        d.text((pad, y0), "%d단계" % st["forward_step"], font=f_head, fill=TEAL)
        d.text((pad + 110, y0 + 4), "AiZynthFinder 정책 확률 %.4f" % st["policy_probability"], font=f_small, fill=GRAY)
        ym = y0 + head_h
        x = pad
        for j, comp in enumerate(st["reactants"]):
            img.paste(mol_image(comp["smiles"], (cw, ch)), (x, ym))
            y = centered_lines(d, x + cw / 2, ym + ch + 2, comp["name_ko"] or comp["smiles"], f_name, NAVY, cw - 10)
            centered_lines(d, x + cw / 2, y + 2, comp["stock"], f_small, GRAY, cw - 10, gap=2)
            x += cw
            if j < len(st["reactants"]) - 1:
                d.text((x + plus_w / 2 - 12, ym + ch / 2 - 24), "+", font=f_big, fill=NAVY)
                x += plus_w
        arrow(d, x + 20, x + arrow_w - 15, ym + ch // 2)
        x += arrow_w
        prod = st["products"][0]
        img.paste(mol_image(prod["smiles"], (cw, ch)), (x, ym))
        y = centered_lines(d, x + cw / 2, ym + ch + 2, prod["name_ko"] or prod["smiles"], f_name, PURPLE, cw - 10)
        centered_lines(d, x + cw / 2, y + 2, st["reaction_class_ko"], f_small, GRAY, cw - 10, gap=2)
    img.save(out / "fig1_route.png")


def fig_conditions(summary, out):
    steps = summary["route"]["steps"]
    f_name, f_small, f_head, f_group = font(22), font(20), font(28, True), font(26, True)
    cell_w, cell_h = 200, 140
    ask_cols, par_cols, gap, pad = 3, 2, 70, 20
    width = 2 * pad + (ask_cols + par_cols) * cell_w + gap
    step_h = 430
    img = Image.new("RGB", (width, pad + step_h * len(steps)), "white")
    d = ImageDraw.Draw(img)
    for i, st in enumerate(steps):
        y0 = pad + i * step_h
        c = summary["conditions"][st["id"]]
        names = " + ".join(r["name_ko"] for r in st["reactants"]) + " → " + st["products"][0]["name_ko"]
        d.text((pad, y0), "%d단계  %s" % (st["forward_step"], names), font=f_head, fill=TEAL)
        a, p = c["askcos"][0], c["parrot"][0]
        groups = [
            (pad, "ASKCOS 1위", [(x["smiles"], x["name_ko"], "") for x in a["components"]],
             ["%.2f K (%.2f °C)" % (a["temperature_K"], a["temperature_C"]), "점수 %.5f" % a["score"]], a["review_flags"]),
            (pad + ask_cols * cell_w + gap, "Parrot 1위", [(v["smiles"], v["name_ko"], k) for k, v in p["slots"].items()],
             ["온도 예측 없음", "점수 %g" % p["score"]], []),
        ]
        for gx, title, comps, notes, flags in groups:
            d.text((gx, y0 + 52), title, font=f_group, fill=NAVY)
            for k, (smi, name, slot) in enumerate(comps):
                x = gx + k * cell_w
                img.paste(mol_image(smi, (cell_w, cell_h)), (x, y0 + 92))
                y = centered_lines(d, x + cell_w / 2, y0 + 92 + cell_h + 2, name, f_name, NAVY, cell_w - 8, gap=2)
                if slot:
                    centered_lines(d, x + cell_w / 2, y, slot, f_small, GRAY, cell_w - 8, gap=2)
            ny = y0 + 92 + cell_h + 80
            for line in notes:
                d.text((gx, ny), line, font=f_small, fill=GRAY)
                ny += 26
            if flags:
                d.text((gx, ny), "충돌: 물 + 수소화나트륨", font=f_small, fill=RED)
    img.save(out / "fig2_conditions.png")


def fig_yieldbert(summary, out):
    plt.rcParams["font.family"] = "Malgun Gothic"
    plt.rcParams["axes.unicode_minus"] = False
    ctr = summary["yields"]["checks"]["yieldbert"]["in_domain_controls"]
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    xs = range(len(ctr))
    ax.bar([x - 0.19 for x in xs], [c["true_percent"] for c in ctr], 0.36, color="#9BB0C1", label="실측 수율")
    ax.bar([x + 0.19 for x in xs], [c["predicted_percent"] for c in ctr], 0.36, color=TEAL, label="Yield-BERT 예측")
    for x, c in zip(xs, ctr):
        ax.text(x - 0.19, c["true_percent"] + 1.5, "%.2f" % c["true_percent"], ha="center", fontsize=9, color=NAVY)
        ax.text(x + 0.19, c["predicted_percent"] + 1.5, "%.2f" % c["predicted_percent"], ha="center", fontsize=9, color=NAVY)
    ax.set_xticks(list(xs))
    ax.set_xticklabels(["조합 %s\n절대 오차 %.2f %%p" % (c["label"], c["abs_error_pp"]) for c in ctr])
    for tick, c in zip(ax.get_xticklabels(), ctr):
        tick.set_color(RED if c["abs_error_pp"] > 20 else NAVY)
    ax.set_ylim(0, 100)
    ax.set_ylabel("수율 (%)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "fig3_yieldbert.png")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    summary = json.loads((args.dir / "summary.json").read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    fig_route(summary, args.out)
    fig_conditions(summary, args.out)
    fig_yieldbert(summary, args.out)
    print("그림 3개 저장:", args.out)


if __name__ == "__main__":
    main()
