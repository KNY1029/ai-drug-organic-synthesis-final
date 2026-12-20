#!/usr/bin/env python
"""Generate a tight, Word-width (7.6 in) enlarged reaction-center curved-arrow
mechanism diagram with:
  - Standard 120-degree hexagonal & zig-zag chemical bond geometry (no squishing!)
  - Perpendicular sinusoidal wavy cut lines (〰) marking attachment points to
    the rest of the molecule (IUPAC/ChemDraw truncation convention)
  - Crisp, large readable labels when embedded at 6.25 in in Word.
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

import math
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
import numpy as np

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

L = 0.88  # Uniform standard bond length across both panels!


def pt_at(origin, angle_deg, dist=L):
    rad = math.radians(angle_deg)
    return (origin[0] + dist * math.cos(rad), origin[1] + dist * math.sin(rad))


def draw_bond(ax, p1, p2, order=1, color="#1A1A1A", lw=2.1, sep=0.085):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy)
    if d == 0:
        return
    nx, ny = -dy / d, dx / d
    if order == 1:
        ax.plot([x1, x2], [y1, y2], color=color, lw=lw, solid_capstyle="round", zorder=2)
    elif order == 2:
        for s in (-0.5, 0.5):
            ax.plot([x1 + s * sep * nx, x2 + s * sep * nx],
                    [y1 + s * sep * ny, y2 + s * sep * ny],
                    color=color, lw=lw, solid_capstyle="round", zorder=2)


def draw_wavy_cut(ax, p_inner, p_cut, amp=0.08, waves=2.5, half_len=0.23, color="#6B7280", lw=1.7):
    """Draw the stub bond from p_inner to p_cut and a perpendicular wavy
    truncation line across p_cut (standard organic chemistry fragment cut mark).
    """
    draw_bond(ax, p_inner, p_cut, order=1, color="#1A1A1A", lw=2.1)
    dx, dy = p_cut[0] - p_inner[0], p_cut[1] - p_inner[1]
    d = math.hypot(dx, dy)
    ux, uy = dx / d, dy / d          # along bond
    px, py = -uy, ux                 # perpendicular to bond
    ts = np.linspace(-half_len, half_len, 80)
    xs = p_cut[0] + ts * px + amp * np.sin(ts / half_len * waves * math.pi) * ux
    ys = p_cut[1] + ts * py + amp * np.sin(ts / half_len * waves * math.pi) * uy
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", zorder=6)


def draw_atom(ax, p, text, color="#1A1A1A", fontsize=10.5, weight="bold"):
    ax.text(p[0], p[1], text, ha="center", va="center", fontsize=fontsize,
            fontweight=weight, color=color,
            bbox=dict(boxstyle="square,pad=0.10", facecolor="white", edgecolor="none"),
            zorder=5)


def curved_arrow(ax, p1, p2, rad=0.35, color="#D62728", lw=1.85):
    ax.add_patch(FancyArrowPatch(
        p1, p2, connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>,head_length=4.0,head_width=2.5",
        color=color, lw=lw, zorder=10
    ))


def main():
    # Resolved from this file's own location so the figure lands in the repo
    # that is being reproduced, on whatever machine it was cloned to.
    out_path = str(Path(__file__).resolve().parents[3] / "report" / "figures" / "fig1b_sumatriptan_mechanism.png")

    # Word-matched 7.8 x 5.2 in canvas -> almost 1:1 scale in Word (no shrunk tiny text!)
    fig, (axA, axB) = plt.subplots(2, 1, figsize=(7.8, 5.3), dpi=300, facecolor="white")
    for ax in (axA, axB):
        ax.set_aspect("equal")
        ax.axis("off")

    # =========================================================================
    # PANEL A: Step 1 — 120-degree zig-zag Hydrazone Formation + Wavy Cuts
    # =========================================================================
    axA.set_xlim(-0.3, 11.4)
    axA.set_ylim(-0.35, 3.05)
    axA.text(-0.2, 2.85, "A. 1단계 반응 중심 확대: 히드라존 축합 (물결선 = 나머지 분자 골격 연결부)",
             fontsize=10.2, fontweight="bold", color="#1A1A1A")

    # Reactant 1: [wavy]-C(ar) — NH — NH2 in true 120° zig-zag!
    p_nh = (1.35, 1.05)
    p_cut_ar = pt_at(p_nh, 210, L * 0.85)
    p_nh2 = pt_at(p_nh, 30, L)
    draw_wavy_cut(axA, p_nh, p_cut_ar)
    draw_bond(axA, p_nh, p_nh2, 1)
    draw_atom(axA, p_nh, "NH", color="#0055AA")
    draw_atom(axA, p_nh2, "NH₂", color="#0055AA")
    # Lone pair dots above NH2
    axA.plot([p_nh2[0] - 0.08, p_nh2[0] + 0.08], [p_nh2[1] + 0.34, p_nh2[1] + 0.34],
             "o", color="#D62728", markersize=3.2, zorder=7)

    axA.text(2.85, 1.35, "+", ha="center", va="center", fontsize=13, fontweight="bold")

    # Reactant 2: Aldehyde H-C(=O)-CH2-[wavy] in exact 120° trigonal planar geometry!
    p_c = (3.85, 1.25)
    p_o = pt_at(p_c, 90, L)
    p_h = pt_at(p_c, 210, L * 0.88)
    p_ch2 = pt_at(p_c, -30, L)
    p_cut_r = pt_at(p_ch2, 30, L * 0.78)
    draw_bond(axA, p_c, p_o, 2)
    draw_bond(axA, p_c, p_h, 1)
    draw_bond(axA, p_c, p_ch2, 1)
    draw_wavy_cut(axA, p_ch2, p_cut_r)
    draw_atom(axA, p_c, "C")
    draw_atom(axA, p_o, "O", color="#CC2222")
    draw_atom(axA, p_h, "H", color="#555555", fontsize=9.5)

    # 2 curved arrows (tight & non-overlapping)
    curved_arrow(axA, (p_nh2[0] + 0.05, p_nh2[1] + 0.42), (p_c[0] - 0.14, p_c[1] + 0.14), rad=-0.38)
    # Beside the C=O line, close enough to read as belonging to it. Pushed far
    # enough out to clear the double bond, the arrow floated free of the
    # structure instead; this offset is about a sixth of a bond length.
    curved_arrow(axA, (p_c[0] + 0.15, (p_c[1] + p_o[1]) / 2 - 0.02), (p_o[0] + 0.13, p_o[1] - 0.07), rad=0.34)

    # Reaction arrow
    axA.annotate("", xy=(7.35, 1.35), xytext=(5.65, 1.35),
                 arrowprops=dict(arrowstyle="-|>,head_length=0.65,head_width=0.38", lw=2.0, color="#1A1A1A"))
    axA.text(6.50, 1.52, "EtOH, HCl\n15.70 °C", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#1A1A1A")
    axA.text(6.50, 1.18, "양성자 이동\n- H₂O", ha="center", va="top", fontsize=8.5, color="#374151")

    # Product: Hydrazone in exact 120° zig-zag + wavy cuts on both ends!
    q_nh = (8.35, 1.10)
    q_cut_ar = pt_at(q_nh, 210, L * 0.82)
    q_n = pt_at(q_nh, 30, L)
    q_ch = pt_at(q_n, -30, L)
    q_ch2 = pt_at(q_ch, 30, L)
    q_cut_r = pt_at(q_ch2, -30, L * 0.78)
    draw_wavy_cut(axA, q_nh, q_cut_ar)
    draw_bond(axA, q_nh, q_n, 1)
    draw_bond(axA, q_n, q_ch, 2, color="#0072B2", lw=2.5)
    draw_bond(axA, q_ch, q_ch2, 1)
    draw_wavy_cut(axA, q_ch2, q_cut_r)
    draw_atom(axA, q_nh, "NH", color="#0055AA")
    draw_atom(axA, q_n, "N", color="#0072B2")
    draw_atom(axA, q_ch, "CH", color="#0072B2")

    # =========================================================================
    # PANEL B: Step 2 — Exact 120° Hexagon [3,3]-Sigmatropic Transition Geometry
    # =========================================================================
    # Panel B title shifted slightly higher so upper wavy cut has plenty of breathing room
    axB.set_xlim(-0.3, 11.4)
    axB.set_ylim(-0.35, 3.42)
    axB.text(-0.2, 3.18, "B. 2단계 반응 중심 확대: 엔히드라진 [3,3]-시그마트로피 자리옮김 (3중 동시 전자 이동)",
             fontsize=10.2, fontweight="bold", color="#1A1A1A")

    # Left benzene hexagon (regular 120° angles, radius = L)
    cx, cy = 1.65, 1.35
    angs = [30, 90, 150, 210, 270, 330]
    h1 = [(cx + L * math.cos(math.radians(a)), cy + L * math.sin(math.radians(a))) for a in angs]
    for i in range(6):
        draw_bond(axB, h1[i], h1[(i + 1) % 6], order=2 if i in (5, 1, 3) else 1)
    # Wavy cut at para position (vertex 2 = 150°)
    draw_wavy_cut(axB, h1[2], pt_at(h1[2], 150, L * 0.78))

    # Adjacent 6-membered cyclic [3,3] transition ring sharing bond h1[5]-h1[0] (regular 120° hexagon!)
    # Center of right hexagon is shifted by sqrt(3)*L along 0°!
    cx2 = cx + math.sqrt(3) * L
    # Right hexagon vertices:
    # 210° = h1[5] (ipso-C), 150° = h1[0] (ortho-C)
    # 270° = N1 (NH attached to ipso), 330° = N2 (NH), 30° = C1 (=CH), 90° = C2 (=CH-R'')
    p_ipso = h1[5]
    p_ortho = h1[0]
    p_n1 = (cx2 + L * math.cos(math.radians(270)), cy + L * math.sin(math.radians(270)))
    p_n2 = (cx2 + L * math.cos(math.radians(330)), cy + L * math.sin(math.radians(330)))
    p_c1 = (cx2 + L * math.cos(math.radians(30)), cy + L * math.sin(math.radians(30)))
    p_c2 = (cx2 + L * math.cos(math.radians(90)), cy + L * math.sin(math.radians(90)))

    draw_bond(axB, p_ipso, p_n1, 1)
    draw_bond(axB, p_n1, p_n2, 1, color="#D62728", lw=2.2)  # N-N cleaving bond
    draw_bond(axB, p_n2, p_c1, 1)
    draw_bond(axB, p_c1, p_c2, 2)
    # Dotted new C-C bond forming along exact 120° hexagon edge p_c2 -- p_ortho!
    axB.plot([p_c2[0], p_ortho[0]], [p_c2[1], p_ortho[1]], ls=":", color="#0072B2", lw=2.1, zorder=2)
    # Wavy cut on C2 substituent (pointing 90° up-right at 60° = exact 120° from ring edges!)
    draw_wavy_cut(axB, p_c2, pt_at(p_c2, 60, L * 0.78))

    draw_atom(axB, p_n1, "NH", color="#0055AA", fontsize=9.8)
    draw_atom(axB, p_n2, "NH", color="#0055AA", fontsize=9.8)

    # 3 simultaneous cyclic curved arrows around the regular 6-membered transition
    # ring. Each runs between bond midpoints pulled toward the ring centre, so the
    # arrow sits inside the ring instead of lying on the bonds it describes --
    # drawn on the bonds, the heads covered the very lines the reader must see.
    ring = [p_n1, p_n2, p_c1, p_c2, p_ortho, p_ipso]
    cx = sum(q[0] for q in ring) / 6.0
    cy = sum(q[1] for q in ring) / 6.0

    def inside(a, b, pull=0.07):
        """Midpoint of bond a-b, moved `pull` of the way toward the ring centre.

        Barely moved: an arrow that pushes electrons out of a bond starts on
        that bond, and at a larger offset the arrows floated in the middle of
        the ring touching nothing. The clearance that the earlier, larger pull
        was buying is now provided by the arc bending outward instead.
        """
        mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
        return (mx + (cx - mx) * pull, my + (cy - my) * pull)

    def ring_arrow(a, b, rad=0.24):
        """Arrow from bond a to bond b, bowed toward the ring centre.

        Each arrow runs between two adjacent bonds and has to travel around
        the vertex they share, so its arc curves the same way the ring does --
        away from the centre. The three then read as one circle drawn inside
        the ring. The sign that does this depends on which way round the pair
        is taken, so it is computed rather than fixed: a fixed sign bowed some
        arrows the wrong way, and pulling the ends inward while the belly
        swung out left the middle of the arrow closer to the bonds than its
        own endpoints.
        """
        pa, pb = inside(*a), inside(*b)
        mx, my = (pa[0] + pb[0]) / 2.0, (pa[1] + pb[1]) / 2.0
        perp = (-(pb[1] - pa[1]), pb[0] - pa[0])
        outward = (mx - cx, my - cy)
        sign = 1.0 if perp[0] * outward[0] + perp[1] * outward[1] > 0 else -1.0
        curved_arrow(axB, pa, pb, rad=sign * rad)

    ring_arrow((p_c1, p_c2), (p_c2, p_ortho))
    ring_arrow((p_ipso, p_ortho), (p_ipso, p_n1))
    ring_arrow((p_n1, p_n2), (p_n2, p_c1))

    # Reaction arrow
    axB.annotate("", xy=(7.35, 1.35), xytext=(5.55, 1.35),
                 arrowprops=dict(arrowstyle="-|>,head_length=0.65,head_width=0.38", lw=2.0, color="#1A1A1A"))
    axB.text(6.45, 1.52, "HCOOH / AcOH\n또는 ZnCl₂ (56 °C)", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#1A1A1A")
    axB.text(6.45, 1.18, "고리화·방향족화\n- NH₃", ha="center", va="top", fontsize=8.5, color="#374151")

    # Product: Exact planar Indole 6-5 bicycle (regular hexagon + regular pentagon!) + 2 wavy cuts
    px, py = 8.85, 1.35
    hp = [(px + L * math.cos(math.radians(a)), py + L * math.sin(math.radians(a))) for a in angs]
    for i in range(6):
        draw_bond(axB, hp[i], hp[(i + 1) % 6], order=2 if i in (0, 2, 4) else 1)
    draw_wavy_cut(axB, hp[2], pt_at(hp[2], 150, L * 0.78))

    # Exact regular pentagon fused to vertical edge hp[5] (bottom-right) -- hp[0] (top-right), side length = L!
    # Vertical edge length = L, center of edge = (hp[0].x, py). Pentagon circumradius R5 = L / (2 * sin(36°))
    R5 = L / (2 * math.sin(math.radians(36)))
    apothem5 = L / (2 * math.tan(math.radians(36)))
    cx5 = hp[0][0] + apothem5
    # Vertices of regular pentagon whose left vertical edge is (hp[0], hp[5]): angles 144°, 72°, 0°, -72°, -144°
    p_c3 = (cx5 + R5 * math.cos(math.radians(72)), py + R5 * math.sin(math.radians(72)))
    p_c2i = (cx5 + R5, py)
    p_nhi = (cx5 + R5 * math.cos(math.radians(-72)), py + R5 * math.sin(math.radians(-72)))
    draw_bond(axB, hp[0], p_c3, 1, color="#D55E00", lw=2.4)
    draw_bond(axB, p_c3, p_c2i, 2, color="#D55E00", lw=2.4)
    draw_bond(axB, p_c2i, p_nhi, 1, color="#D55E00", lw=2.4)
    draw_bond(axB, p_nhi, hp[5], 1, color="#D55E00", lw=2.4)
    draw_wavy_cut(axB, p_c3, pt_at(p_c3, 54, L * 0.78))
    draw_atom(axB, p_nhi, "NH", color="#D55E00", fontsize=9.8)

    plt.tight_layout(pad=0.35)
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)
    print("SAVED 120-DEG WAVY-CUT MECHANISM FIGURE:", out_path)


if __name__ == "__main__":
    main()
