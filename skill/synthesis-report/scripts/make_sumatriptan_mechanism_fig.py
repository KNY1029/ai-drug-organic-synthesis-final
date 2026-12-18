#!/usr/bin/env python
"""Generate a clean, zero-overlap textbook curved-arrow electron-pushing
mechanism diagram for Sumatriptan's 2-step synthesis:
  - Panel A: Step 1 Nucleophilic addition (2 curved arrows) -> Hydrazone
  - Panel B: Step 2 Fischer indole [3,3]-sigmatropic rearrangement
             (3 simultaneous cyclic curved arrows) -> Sumatriptan
Uses only Matplotlib (100% reproducible, no LaTeX required).
"""
import os
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False


def draw_bond(ax, p1, p2, order=1, color="#1A1A1A", lw=2.2, sep=0.09):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    if L == 0:
        return
    nx, ny = -dy / L, dx / L
    if order == 1:
        ax.plot([x1, x2], [y1, y2], color=color, lw=lw, solid_capstyle="round", zorder=2)
    elif order == 2:
        for s in (-0.5, 0.5):
            ax.plot([x1 + s * sep * nx, x2 + s * sep * nx],
                    [y1 + s * sep * ny, y2 + s * sep * ny],
                    color=color, lw=lw, solid_capstyle="round", zorder=2)


def draw_atom(ax, p, text, color="#1A1A1A", fontsize=12.5, weight="bold", bg=True):
    bbox = dict(boxstyle="square,pad=0.12", facecolor="white", edgecolor="none") if bg else None
    ax.text(p[0], p[1], text, ha="center", va="center", fontsize=fontsize,
            fontweight=weight, color=color, bbox=bbox, zorder=5)


def curved_arrow(ax, p1, p2, rad=0.35, color="#D62728", lw=2.0):
    arr = FancyArrowPatch(
        p1, p2,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>,head_length=7.5,head_width=4.5",
        color=color, lw=lw, zorder=10
    )
    ax.add_patch(arr)


def main():
    out_path = r"C:\Users\DS\NY\ai-drug-organic-synthesis\ai-drug-organic-synthesis-final\report\figures\fig1b_sumatriptan_mechanism.png"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    fig, (axA, axB) = plt.subplots(2, 1, figsize=(13.5, 8.2), dpi=300, facecolor="white")

    # =========================================================================
    # PANEL A: Step 1 — Acid-Catalyzed Hydrazone Formation (2 curved arrows)
    # =========================================================================
    axA.set_xlim(0, 14)
    axA.set_ylim(0, 4.2)
    axA.axis("off")
    axA.set_title("A. 1단계 핵심 전자 이동: 히드라존 형성 (친핵성 첨가 → 탈수 축합)",
                  fontsize=12, fontweight="bold", loc="left", color="#1A1A1A", pad=4)

    # Reactant 1: Ar-NH-NH2 (left)
    p_ar = (1.1, 2.0)
    p_nh = (2.3, 2.0)
    p_nh2 = (3.5, 2.0)
    draw_bond(axA, p_ar, p_nh, 1)
    draw_bond(axA, p_nh, p_nh2, 1)
    draw_atom(axA, p_ar, "Ar", color="#1A1A1A")
    draw_atom(axA, p_nh, "NH", color="#0055AA")
    draw_atom(axA, p_nh2, "NH₂", color="#0055AA")
    # Lone pair dots above terminal N
    axA.plot([3.42, 3.58], [2.42, 2.42], "o", color="#D62728", markersize=3.5, zorder=6)

    # Plus sign
    axA.text(4.35, 2.0, "+", ha="center", va="center", fontsize=15, fontweight="bold")

    # Reactant 2: O=CH-R (middle-left)
    p_c = (5.4, 2.0)
    p_o = (5.4, 3.15)
    p_h = (5.4, 1.05)
    p_r = (6.65, 2.0)
    draw_bond(axA, p_c, p_o, 2)
    draw_bond(axA, p_c, p_h, 1)
    draw_bond(axA, p_c, p_r, 1)
    draw_atom(axA, p_c, "C", color="#1A1A1A")
    draw_atom(axA, p_o, "O", color="#CC2222")
    draw_atom(axA, p_h, "H", color="#555555", fontsize=11)
    draw_atom(axA, p_r, "R", color="#1A1A1A")

    # 2 clean non-overlapping curved arrows (outside bonds!)
    # Arrow 1: lone pair on NH2 -> carbonyl C (curving cleanly above)
    curved_arrow(axA, (3.55, 2.55), (5.15, 2.18), rad=-0.38)
    # Arrow 2: C=O pi bond -> O (curving cleanly to the right of C=O)
    curved_arrow(axA, (5.58, 2.62), (5.68, 3.22), rad=0.45)

    # Reaction arrow
    axA.annotate("", xy=(9.55, 2.0), xytext=(7.55, 2.0),
                 arrowprops=dict(arrowstyle="-|>,head_length=0.8,head_width=0.45", lw=2.2, color="#1A1A1A"))
    axA.text(8.55, 2.45, "EtOH, HCl (Parrot 1위)\n16.49 °C (ASKCOS 1위)", ha="center", va="bottom", fontsize=9.5, color="#333333")
    axA.text(8.55, 1.55, "양성자 이동 · -H₂O", ha="center", va="top", fontsize=9.5, color="#333333")

    # Product: Hydrazone Ar-NH-N=CH-R
    q_ar = (10.2, 2.0)
    q_nh = (11.15, 2.0)
    q_n = (12.05, 2.0)
    q_c = (12.95, 2.0)
    q_r = (13.75, 2.0)
    draw_bond(axA, q_ar, q_nh, 1)
    draw_bond(axA, q_nh, q_n, 1)
    draw_bond(axA, q_n, q_c, 2, color="#0072B2", lw=2.6)
    draw_bond(axA, q_c, q_r, 1)
    draw_atom(axA, q_ar, "Ar")
    draw_atom(axA, q_nh, "NH", color="#0055AA")
    draw_atom(axA, q_n, "N", color="#0072B2")
    draw_atom(axA, q_c, "CH", color="#0072B2")
    draw_atom(axA, q_r, "R")

    axA.text(7.0, 0.25,
             "약어:  Ar = 4-(CH3NHSO2CH2)C6H4- ,   R = -(CH2)3N(CH3)2    |    빨간 화살표(2개): ① -NH₂ 비공유전자쌍 → C=O 공격, ② C=O π전자 → O 이동",
             ha="center", va="center", fontsize=9.2, color="#444444",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F5F7FA", edgecolor="#CCCCCC"))

    # =========================================================================
    # PANEL B: Step 2 — Fischer Indole [3,3]-Sigmatropic Rearrangement (3 arrows)
    # =========================================================================
    axB.set_xlim(0, 14)
    axB.set_ylim(0, 4.4)
    axB.axis("off")
    axB.set_title("B. 2단계 핵심 전자 이동: Fischer 인돌 합성 (엔히드라진 [3,3]-시그마트로피 자리옮김 — 3중 동시 이동)",
                  fontsize=12, fontweight="bold", loc="left", color="#1A1A1A", pad=4)

    # Benzene ring (left) in exact hexagon geometry
    cx, cy, r_hex = 2.4, 2.15, 0.92
    # Vertices: 0=right-top (ortho), 1=top, 2=left-top, 3=left-bottom, 4=bottom, 5=right-bottom (ipso)
    angles = [30, 90, 150, 210, 270, 330]
    hex_pts = [(cx + r_hex * math.cos(math.radians(a)), cy + r_hex * math.sin(math.radians(a))) for a in angles]
    for i in range(6):
        order = 2 if i in (0, 2, 4) else 1
        # Make bond 5-0 (ipso-ortho) double bond so it participates in [3,3]!
        order = 2 if i in (5, 1, 3) else 1
        draw_bond(axB, hex_pts[i], hex_pts[(i + 1) % 6], order=order)

    # Para substituent (CH3NHSO2CH2-) on vertex 2 (left-top)
    p_sub = (hex_pts[2][0] - 0.95, hex_pts[2][1] + 0.35)
    draw_bond(axB, hex_pts[2], p_sub, 1)
    draw_atom(axB, p_sub, "R'", fontsize=11.5)

    # Enehydrazine chain attached to ipso (hex_pts[5]) going right & up toward ortho (hex_pts[0])
    p_ipso = hex_pts[5]
    p_ortho = hex_pts[0]
    p_n1 = (p_ipso[0] + 1.05, p_ipso[1] - 0.15)      # NH attached to aryl
    p_n2 = (p_n1[0] + 1.05, p_n1[1] + 0.25)          # NH (cleaved N-N)
    p_c1 = (p_n2[0] + 0.45, p_n2[1] + 0.95)          # =CH-
    p_c2 = (p_ortho[0] + 1.45, p_ortho[1] + 0.45)    # =CH(R'') facing ortho-C!
    p_r2 = (p_c2[0] + 0.95, p_c2[1] + 0.40)

    draw_bond(axB, p_ipso, p_n1, 1)
    draw_bond(axB, p_n1, p_n2, 1, color="#D62728", lw=2.3)  # N-N bond to cleave
    draw_bond(axB, p_n2, p_c1, 1)
    draw_bond(axB, p_c1, p_c2, 2)
    draw_bond(axB, p_c2, p_r2, 1)

    # Dashed line showing new C-C bond forming between p_c2 and p_ortho
    axB.plot([p_c2[0] - 0.18, p_ortho[0] + 0.15], [p_c2[1] - 0.08, p_ortho[1] + 0.05],
             ls=":", color="#0072B2", lw=2.0, zorder=3)

    draw_atom(axB, p_n1, "NH", color="#0055AA")
    draw_atom(axB, p_n2, "NH", color="#0055AA")
    draw_atom(axB, p_c1, "CH", fontsize=11)
    draw_atom(axB, p_c2, "C", fontsize=11.5)
    draw_atom(axB, p_r2, "R''", fontsize=11.5)

    # 3 COMPLETE simultaneous cyclic curved arrows (all curving cleanly OUTSIDE/ALONG bonds, zero overlap!)
    # Arrow 1: C=C (enehydrazine) -> ortho-C (new C-C bond formation)
    mid_cc = ((p_c1[0] + p_c2[0]) / 2, (p_c1[1] + p_c2[1]) / 2)
    curved_arrow(axB, (mid_cc[0], mid_cc[1] + 0.16), (p_ortho[0] + 0.12, p_ortho[1] + 0.25), rad=0.35)
    # Arrow 2: Aryl ipso=ortho pi bond -> ipso-N1 bond (forming C=N)
    mid_ar = ((p_ipso[0] + p_ortho[0]) / 2, (p_ipso[1] + p_ortho[1]) / 2)
    curved_arrow(axB, (mid_ar[0] + 0.12, mid_ar[1]), ((p_ipso[0] + p_n1[0]) / 2, p_ipso[1] + 0.18), rad=-0.35)
    # Arrow 3: N1-N2 sigma bond -> N2-C1 bond (cleaving N-N)
    mid_nn = ((p_n1[0] + p_n2[0]) / 2, (p_n1[1] + p_n2[1]) / 2)
    curved_arrow(axB, (mid_nn[0], mid_nn[1] - 0.16), (p_n2[0] + 0.35, p_n2[1] + 0.42), rad=0.40)

    # Reaction arrow
    axB.annotate("", xy=(9.45, 2.15), xytext=(7.25, 2.15),
                 arrowprops=dict(arrowstyle="-|>,head_length=0.8,head_width=0.45", lw=2.2, color="#1A1A1A"))
    axB.text(8.35, 2.60, "HCOOH / AcOH (Parrot 1·2위)\nZnCl₂, 56.03 °C (ASKCOS 3위)", ha="center", va="bottom", fontsize=9.5, color="#333333")
    axB.text(8.35, 1.70, "재방향족화 · 고리화 · -NH₃", ha="center", va="top", fontsize=9.5, color="#333333")

    # Product: Sumatriptan Indole core (right)
    px, py = 10.9, 2.15
    p_hex = [(px + 0.80 * math.cos(math.radians(a)), py + 0.80 * math.sin(math.radians(a))) for a in angles]
    for i in range(6):
        draw_bond(axB, p_hex[i], p_hex[(i + 1) % 6], order=2 if i in (0, 2, 4) else 1)
    # 5-membered pyrrole ring fused to p_hex[0] and p_hex[5]
    p_c3 = (p_hex[0][0] + 0.78, p_hex[0][1] + 0.22)
    p_c2i = (p_c3[0] + 0.48, py)
    p_nhi = (p_hex[5][0] + 0.78, p_hex[5][1] - 0.22)
    draw_bond(axB, p_hex[0], p_c3, 1, color="#D55E00", lw=2.5)
    draw_bond(axB, p_c3, p_c2i, 2, color="#D55E00", lw=2.5)
    draw_bond(axB, p_c2i, p_nhi, 1, color="#D55E00", lw=2.5)
    draw_bond(axB, p_nhi, p_hex[5], 1, color="#D55E00", lw=2.5)
    draw_atom(axB, p_nhi, "NH", color="#D55E00", fontsize=11.5)
    # Substituents R' and R''
    p_sub_p = (p_hex[2][0] - 0.75, p_hex[2][1] + 0.25)
    draw_bond(axB, p_hex[2], p_sub_p, 1)
    draw_atom(axB, p_sub_p, "R'", fontsize=11)
    p_r2_p = (p_c3[0] + 0.65, p_c3[1] + 0.55)
    draw_bond(axB, p_c3, p_r2_p, 1)
    draw_atom(axB, p_r2_p, "R''", fontsize=11)
    axB.text(11.6, 0.78, "수마트립탄 (Sumatriptan)\n신규 인돌 고리 완성", ha="center", va="center", fontsize=10, fontweight="bold", color="#D55E00")

    axB.text(7.0, 0.22,
             "약어:  R' = CH₃NHSO₂CH₂- ,   R'' = -CH₂CH₂N(CH₃)₂    |    빨간 화살표(3개): ① C=C → 오르토 C(신규 C-C), ② 방향족 π → C=N, ③ N-N 결합 절단",
             ha="center", va="center", fontsize=9.2, color="#444444",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F5F7FA", edgecolor="#CCCCCC"))

    plt.tight_layout(pad=1.0)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    print("SAVED CLEAN TEXTBOOK MECHANISM FIGURE:", out_path)


if __name__ == "__main__":
    main()
